"""Pure helpers of scripts/m13_results.py (step 13.11): standard error, table rows, reductions, stop-state check, record assembly.

Synthetic inputs only (no archive, no evaluation).  The real file is checked by acceptance M13-R1 (slow)."""
import importlib.util
import json
import math
import pathlib
from types import SimpleNamespace as NS

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("m13_results", ROOT / "scripts" / "m13_results.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _verdict(**kw):
    d = dict(ok=True, certified=True, reason="ok", engine="sparse", method="inner_span", total_error=1e-12, block_error=1e-13,
             dropped_total=9e-13, leak_amplitude=0.0, span_leak=0.0, gauss_residual=0.0, n_inputs=650, seconds=1.5)
    d.update(kw)
    return NS(**d)


def _rank(i, cx, t_mean, linear=True):
    return {"id": i, "robust_key": (cx, int(20 * t_mean), 0 if linear else 1, 5, 40), "t_mean": t_mean, "cx": cx, "qubits": 40, "n_rot": 10,
            "t_fixed": 7, "t_nominal": int(t_mean) + 3, "angle_linear": linear, "offset_class": "linear"}


def _entry(i, cx, t_nom, family="F", rnd=1):
    return NS(id=i, family=family, round=rnd, program_path=f"compress/programs/x/{i}.py", program_sha256="ab" * 32, key=(cx, t_nom, 9, 40))


def test_sem_matches_numpy(mod):
    import numpy as np

    t = [10.0, 12.0, 15.0, 11.0, 9.0]
    assert abs(mod.sem(t) - np.std(t, ddof=1) / math.sqrt(5)) <= 1e-12
    with pytest.raises(ValueError):
        mod.sem([1.0])


def test_verdict_record_requires_certified_and_copies_fields(mod):
    r = mod.verdict_record(_verdict(), 0.37, 0.61)
    assert r["ok"] is True and (r["alpha"], r["beta"], r["total_error"], r["gauss_residual"], r["n_inputs"]) == (0.37, 0.61, 1e-12, 0.0, 650)
    assert mod.verdict_record(_verdict(certified=False), 0.1, 0.2)["ok"] is False
    assert mod.verdict_record(_verdict(ok=False), 0.1, 0.2)["ok"] is False
    d = {k: getattr(_verdict(), k) for k in vars(_verdict())}
    assert mod.verdict_record_from_dict(d, 0.37, 0.61) == mod.verdict_record(_verdict(), 0.37, 0.61)


def test_external_row_has_no_t_bar_and_no_id(mod):
    ext = {"source": "qiskit_l3", "window": 32, "seed": 1, "archived": False, "verified": False, "reason": "eval_budget",
           "metrics": {"cx": 100, "t_fixed": 20, "n_rot": 30, "qubits": 61, "t_eps": 1234.5, "measured": False}}
    r = mod.external_row(ext)
    assert (r["id"], r["archived"], r["verified"], r["t_bar"]) == (None, False, False, None)
    assert (r["cx"], r["t_fixed"], r["n_rot"], r["qubits"], r["t_nominal"], r["t_nominal_kind"]) == (100, 20, 30, 61, 1234.5, "estimate")


def test_reductions(mod):
    t = {"general": {"cx": 1000, "t_bar": 400.0}, "headline": {"cx": 250, "t_bar": 100.0}}
    r = mod.reductions(t)
    assert abs(r["cx_vs_general"] - 0.75) <= 1e-15 and abs(r["t_bar_vs_general"] - 0.75) <= 1e-15


def _stop(n=3, last_id="h", key=(5, 6, 0, 8, 40), stop=True):
    rounds = [{"round": i, "headline_id": "h" if i == n - 1 else f"x{i}", "robust_key": list(key), "improved": i == 0, "record": {}} for i in range(n)]
    rounds[-1]["headline_id"] = last_id
    return {"rounds": rounds, "streak": 2, "sessions": 9, "stop": stop, "reason": "no_gain" if stop else None}


def test_check_stop(mod):
    hl = {"id": "h", "robust_key": (5, 6, 0, 8, 40)}
    assert mod.check_stop(_stop(), [0, 1, 2], hl, False) == {"stop": True, "reason": "no_gain", "streak": 2, "sessions": 9, "rounds": 3}
    with pytest.raises(RuntimeError, match="round files"):
        mod.check_stop(_stop(), [0, 1], hl, False)
    with pytest.raises(RuntimeError, match="stale"):
        mod.check_stop(_stop(last_id="other"), [0, 1, 2], hl, False)
    with pytest.raises(RuntimeError, match="not ended"):
        mod.check_stop(_stop(stop=False), [0, 1, 2], hl, False)
    assert mod.check_stop(_stop(stop=False), [0, 1, 2], hl, True)["stop"] is False


def _record(mod, verification_ok=True, ext=True):
    gen, pol, best, head = _entry("r00-seed-000", 1000, 900, "seed", 0), _entry("r00-seed-010", 800, 700, "seed", 0), _entry("b", 120, 90), _entry("h", 130, 80)
    hl = {"id": "h", "robust_key": (130, 1600, 0, 99, 40), "t_mean": 80.0, "archive_best": "b", "split_error_nominal": 0.6748, "angle_set_sha256": "cd" * 32,
          "ranking": [_rank("h", 130, 80.0), _rank("b", 120, 90.0), _rank("r00-seed-000", 1000, 900.0), _rank("r00-seed-010", 800, 700.0)]}
    round0 = {"candidates": [{"label": "general", "id": "r00-seed-000"}, {"label": "general+polish", "id": "r00-seed-010"}],
              "external": [{"source": "qiskit_l3", "verified": True, "metrics": {"cx": 700, "t_fixed": 5, "n_rot": 9, "qubits": 61, "t_eps": 2.5e3, "measured": False}}] if ext else []}
    spec = NS(alpha=0.37, beta=0.61, eps=1e-6)
    ver = [mod.verdict_record(_verdict(), a, b) for a, b in ((0.37, 0.61), (0.91, 0.23), (1.7, 1.0))]
    ver[1]["ok"] = verification_ok
    st = _stop()
    return dict(spec=spec, prov={"git_commit": "abc1234", "git_dirty": False}, hl=hl, best=best, head=head, seed_entries={"general": gen, "general+polish": pol},
                rob_head={"t_eps": [78 + (i % 5) for i in range(20)]}, verification=ver, verification_basis="fresh_full_evaluation", round0=round0,
                stop_block=mod.check_stop(st, [0, 1, 2], {"id": "h", "robust_key": (5, 6, 0, 8, 40)}, True), st=st, evaluator_sha256="e" * 64,
                shared_sha256="f" * 64, best_verified=True, seeds_verified={"general": True, "general+polish": True})


def test_build_record_schema_and_values(mod):
    kw = _record(mod)
    rec = mod.build_record(**kw)
    json.dumps(rec)                                                         # serialisable
    assert [r["label"] for r in rec["table"]] == list(mod.TABLE_ROWS)
    H = rec["headline"]
    assert (H["id"], H["cx"], H["t_fixed"], H["n_rot"], H["qubits"], H["t_nominal"]) == ("h", 130, 7, 10, 40, 80)
    assert H["t_bar"] == 80.0 and abs(H["t_bar_sem"] - mod.sem(kw["rob_head"]["t_eps"])) <= 1e-15 and len(H["verification"]) == 3
    assert H["synthesis"] == {"simulated": False, "bound": 10 * 1e-6, "note": H["synthesis"]["note"]}
    assert rec["archive_best"] == {"id": "b", "key": [120, 90, 9, 40]}
    assert rec["params"] == {"alpha": 0.37, "beta": 0.61, "eps": 1e-6} and rec["jmax"] == 1.0 and rec["extra"]["split_error_nominal"] == 0.6748
    T = {r["label"]: r for r in rec["table"]}
    assert T["general"]["id"] == "r00-seed-000" and T["general"]["t_bar"] == 900.0 and T["qiskit_l3"]["id"] is None and T["qiskit_l3"]["t_bar"] is None
    assert T["headline"]["verified"] is True and T["headline"]["cx"] == 130 and T["global_best"]["id"] == "b"
    assert abs(rec["reduction"]["cx_vs_general"] - (1 - 130 / 1000)) <= 1e-12 and abs(rec["reduction"]["t_bar_vs_general"] - (1 - 80 / 900)) <= 1e-12
    assert rec["stop"] == {"stop": True, "reason": "no_gain", "streak": 2, "sessions": 9, "rounds": 3}


def test_build_record_marks_failed_verification_and_rejects_bad_inputs(mod):
    rec = mod.build_record(**_record(mod, verification_ok=False))
    assert {r["label"]: r for r in rec["table"]}["headline"]["verified"] is False
    with pytest.raises(RuntimeError, match="external"):
        mod.build_record(**_record(mod, ext=False))
    kw = _record(mod)
    kw["rob_head"] = {"t_eps": [1, 2, 3]}
    with pytest.raises(RuntimeError, match="20"):
        mod.build_record(**kw)
    kw = _record(mod)
    kw["seed_entries"] = {"general": _entry("wrong", 1, 1), "general+polish": kw["seed_entries"]["general+polish"]}
    with pytest.raises(RuntimeError, match="not the round-0"):
        mod.build_record(**kw)
