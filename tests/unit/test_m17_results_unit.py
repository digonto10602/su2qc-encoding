"""Pure helpers and the refusal rules of scripts/m17_results.py (step 17.10): standard error, verdict / metrics records, verification block, error split,
pin check, stop-state check (with the loop budget), general block, summary identities, record assembly, git-tree refusal, loop-state refusal, and
main() on a tmp git root with fakes for everything expensive (archive, evaluator, spec, headline, circuit build).  Synthetic inputs only: nothing is
read from or written to the real results/ or compress/.  The real file is checked by acceptance M17-G2..G4."""
import copy
import importlib.util
import json
import math
import pathlib
from types import SimpleNamespace as NS

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("m17_results", ROOT / "scripts" / "m17_results.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


EXTRA = {"core_error": 4.3e-13, "leak_pre": 0.0, "leak_post": 0.0, "dropped_pre": 1.8e-12, "dropped_post": 1.8e-12, "frobenius": 1.5e-11, "schur": 5.7e-13,
         "n_core_inputs": 650, "gauss": "bound_4x_total_error", "prune_fraction": 0.5, "n_mid": 38416, "n_rest": 625}


def _vd(**kw):
    d = dict(ok=True, certified=True, reason="ok", engine="sparse", method="composition", total_error=4.6e-12, block_error=5.7e-13, dropped_total=3.6e-12,
             leak_amplitude=0.0, span_leak=0.0, gauss_residual=1.84e-11, outer_bits_read=0, n_inputs=38416, phase=[-1.0, 2.5e-15], seconds=16.5,
             extra=dict(EXTRA))
    d.update(kw)
    return d


def _verdict(**kw):
    d = _vd(**kw)
    d["phase"] = complex(*d["phase"])
    return NS(**d)


# ---------------------------------------------------------------------------------------------------------------------- pure helpers
def test_sem_matches_numpy(mod):
    import numpy as np

    t = [10.0, 12.0, 15.0, 11.0, 9.0]
    assert abs(mod.sem(t) - np.std(t, ddof=1) / math.sqrt(5)) <= 1e-12
    with pytest.raises(ValueError):
        mod.sem([1.0])


def test_jsonable_handles_numpy_complex_and_nesting(mod):
    import numpy as np

    x = {"a": np.float64(1.5), "b": np.int64(3), "c": (1, 2j), "d": [np.bool_(True), None, "s"], 5: np.array(2.0)[()]}
    y = mod._jsonable(x)
    assert y == {"a": 1.5, "b": 3, "c": [1, [0.0, 2.0]], "d": [True, None, "s"], "5": 2.0}
    json.dumps(y)
    assert type(y["b"]) is int and type(y["a"]) is float


def test_verdict_record_requires_certified_and_dict_form_agrees(mod):
    r = mod.verdict_record(_verdict(), 0.37, 0.61)
    assert r["ok"] is True and (r["alpha"], r["beta"], r["total_error"], r["n_inputs"], r["method"]) == (0.37, 0.61, 4.6e-12, 38416, "composition")
    assert r["gauss_residual"] == 1.84e-11 and r["outer_bits_read"] == 0 and r["phase"] == [-1.0, 2.5e-15] and r["extra"]["n_mid"] == 38416
    json.dumps(r)
    assert mod.verdict_record(_verdict(certified=False), 0.1, 0.2)["ok"] is False
    assert mod.verdict_record(_verdict(ok=False), 0.1, 0.2)["ok"] is False
    assert mod.verdict_record_from_dict(_vd(), 0.37, 0.61) == r
    assert mod.verdict_record_from_dict({k: v for k, v in _vd().items() if k != "extra"}, 0.37, 0.61)["extra"] == {}


def test_verification_block_has_nominal_fields_and_alternates(mod):
    recs = [mod.verdict_record(_verdict(total_error=e), a, b) for e, (a, b) in zip((1e-12, 2e-12, 3e-12), ((0.37, 0.61), (0.91, 0.23), (1.7, 1.0)))]
    v = mod.verification_block(recs)
    for k in ("method", "total_error", "gauss_residual", "block_error", "extra", "alternates"):
        assert k in v
    assert v["total_error"] == 1e-12 and [x["total_error"] for x in v["alternates"]] == [2e-12, 3e-12] and v["alternates"][0]["beta"] == 0.23
    with pytest.raises(RuntimeError):
        mod.verification_block([])


def test_check_verdicts_refusals(mod):
    good = mod.verdict_record(_verdict(), 0.37, 0.61)
    mod.check_verdicts([good, good])
    for bad in ({"total_error": 2e-10}, {"gauss_residual": 1.1e-10}, {"n_inputs": 650}, {"method": "inner_span"}, {"outer_bits_read": 1}, {"ok": False},
                {"certified": False}):
        with pytest.raises(RuntimeError, match="failed its verification"):
            mod.check_verdicts([good, {**good, **bad}])
    mod.check_verdicts([{**good, "method": "direct"}])


def test_error_split_adds_up_to_the_total(mod):
    r = mod.verdict_record(_verdict(total_error=4.613e-12 + 0.0), 0.37, 0.61)
    s = mod.error_split([r])[0]
    assert (s["alpha"], s["beta"], s["method"]) == (0.37, 0.61, "composition")
    assert s["block"] == 5.7e-13 and s["core"] == 4.3e-13 and s["dropped_pre"] == 1.8e-12 and s["schur"] == 5.7e-13 and s["frobenius"] == 1.5e-11
    assert abs(s["block"] + s["leak_pre"] + s["leak_post"] + s["core"] + s["dropped_pre"] + s["dropped_post"] - 4.6e-12) <= 1e-24


def test_metrics_record_takes_the_schema_fields_and_requires_all(mod):
    m = {"cx": 1500.0, "qubits": 37, "n_rot": 12, "t_fixed": 520, "t_eps": 21936, "depth_ct": 9000, "extra": "dropped"}
    assert mod.metrics_record(m) == {"cx": 1500, "qubits": 37, "n_rot": 12, "t_fixed": 520, "t_eps": 21936, "depth_ct": 9000}
    del m["depth_ct"]
    with pytest.raises(KeyError):
        mod.metrics_record(m)


def test_check_pin(mod):
    pin = {"entry_id": "e", "robust_key": [5, 6, 0, 8, 40], "program_sha256": "ab" * 32}
    assert mod.check_pin(pin, dict(pin)) is pin
    with pytest.raises(RuntimeError, match="robust_key"):
        mod.check_pin(pin, {**pin, "robust_key": [4, 6, 0, 8, 40]})
    with pytest.raises(RuntimeError, match="new pin"):
        mod.check_pin(pin, {**pin, "extra": 1})


def _stop(n=3, last_id="h", key=(5, 6, 0, 8, 40), stop=True, reason="no_gain", sessions=5):
    rounds = [{"round": i, "headline_id": last_id if i == n - 1 else f"x{i}", "robust_key": list(key), "improved": i == 0, "record": {}} for i in range(n)]
    return {"rounds": rounds, "streak": 2, "sessions": sessions, "stop": stop, "reason": reason if stop else None}


def test_check_stop(mod):
    hl = {"id": "h", "robust_key": (5, 6, 0, 8, 40)}
    assert mod.check_stop(_stop(), [0, 1, 2], hl, False) == {"reason": "no_gain", "last_round": 2, "sessions": 5, "stop": True, "streak": 2, "rounds": 3}
    with pytest.raises(RuntimeError, match="round files"):
        mod.check_stop(_stop(), [0, 1], hl, False)
    with pytest.raises(RuntimeError, match="round files"):
        mod.check_stop(_stop(), [0, 2, 1, 3], hl, False)
    with pytest.raises(RuntimeError, match="stale"):
        mod.check_stop(_stop(last_id="other"), [0, 1, 2], hl, False)
    with pytest.raises(RuntimeError, match="stale"):
        mod.check_stop(_stop(), [0, 1, 2], {"id": "h", "robust_key": (4, 6, 0, 8, 40)}, False)
    with pytest.raises(RuntimeError, match="not ended"):
        mod.check_stop(_stop(stop=False), [0, 1, 2], hl, False)
    out = mod.check_stop(_stop(stop=False), [0, 1, 2], hl, True)
    assert out["stop"] is False and out["reason"] is None
    assert mod.check_stop(_stop(n=1, reason="max_rounds"), [0], hl, False)["last_round"] == 0


def test_check_stop_budget(mod):
    hl = {"id": "h", "robust_key": (5, 6, 0, 8, 40)}
    b = {"max_rounds": 4, "max_sessions": 10}
    assert mod.check_stop(_stop(n=5, sessions=10), [0, 1, 2, 3, 4], hl, False, b)["last_round"] == 4
    with pytest.raises(RuntimeError, match="beyond its budget"):
        mod.check_stop(_stop(n=6), [0, 1, 2, 3, 4, 5], hl, False, b)
    with pytest.raises(RuntimeError, match="beyond its budget"):
        mod.check_stop(_stop(sessions=11), [0, 1, 2], hl, False, b)


def _step(n_values=20):
    return {"encoding": "kslink_j1", "kind": "step",
            "metrics": {"logical": {"cx": 52518, "t_fixed": 68472, "n_rot": 175, "qubits": 57, "depth": 1},
                        "t_bar": {"values": [79000 + i for i in range(n_values)], "mean": 79448.4, "sem": 15.1}, "t_1e-6": {"t_total": 79548}},
            "extra": {"basis_change": {"cx": 972}}}


def test_general_block_reads_the_m16_record(mod):
    g = mod.general_block(_step(), 972)
    assert (g["cx"], g["t_bar"], g["t_bar_sem"], g["qubits"], g["t_nominal"], g["basis_change_cx"], g["t_fixed"], g["n_rot"]) == \
        (52518, 79448.4, 15.1, 57, 79548, 972, 68472, 175)
    assert g["source"] == "results/j1/kslink/step.json"
    assert mod.general_block(_step())["basis_change_cx"] is None
    with pytest.raises(RuntimeError, match="expected 20"):
        mod.general_block(_step(n_values=3))
    with pytest.raises(RuntimeError, match="not the kslink_j1"):
        mod.general_block({**_step(), "kind": "UE"})
    with pytest.raises(RuntimeError, match="not the kslink_j1"):
        mod.general_block({**_step(), "encoding": "lsh_j1"})


def test_check_summary_identities_and_refusals(mod):
    pin = {"robust_key": [812, 5, 0, 7, 40]}
    s = {"core_cx": 812, "wrapped_cx": 2756, "headline_cx": 1600, "native_gain_cx": 1156, "overhead_cx": 788}
    mod.check_summary(s, pin, 2756, 1600, 972)
    mod.check_summary({**s, "headline_cx": 2756}, pin, 2756, 2756, 972)
    with pytest.raises(RuntimeError, match="not the CX of the pinned"):
        mod.check_summary({**s, "core_cx": 811}, pin, 2756, 1600, 972)
    with pytest.raises(RuntimeError, match="basis change"):
        mod.check_summary(s, pin, 2755, 1600, 972)
    with pytest.raises(RuntimeError, match="exceeds the seed"):
        mod.check_summary(s, pin, 2756, 2757, 972)
    with pytest.raises(RuntimeError, match="below the pinned core"):
        mod.check_summary(s, pin, 2756, 811, 972)


def test_summary_numbers_are_the_loop_helper():
    from su2plaq.j1.kswrap import loop as L

    assert L.summary_numbers(812, 2756, 1600) == {"core_cx": 812, "wrapped_cx": 2756, "headline_cx": 1600, "native_gain_cx": 1156, "overhead_cx": 788}
    assert L.BASIS_CHANGE_CX == 972 and (L.STOP_MAX_ROUNDS, L.STOP_NO_GAIN_ROUNDS, L.STOP_MAX_SESSIONS) == (4, 2, 10)


def _record(mod, **over):
    seed = NS(id="r00-seed-000", program_path="compress/programs/kslink_j1/seed/000-wrap-general.py", key=(2756, 99, 9, 46))
    head = NS(id="h", family="F1", round=2, program_path="compress/programs/kslink_j1/F1/001-x.py", program_sha256="ab" * 32, key=(1500, 70, 9, 46))
    best = NS(id="b", key=(1490, 80, 9, 46))
    rank = lambda i, cx, t, ok=True: {"id": i, "robust_key": (cx, int(20 * t), 0 if ok else 1, 5, 46), "t_mean": t, "angle_linear_or_constant": ok, "n_const": 16}
    hl = {"id": "h", "robust_key": (1500, 1400, 0, 99, 46), "t_mean": 70.0, "split_error_nominal": 0.6748, "angle_set_sha256": "cd" * 32,
          "ranking": [rank("h", 1500, 70.0), rank("b", 1490, 80.0), rank("r00-seed-000", 2756, 500.0)]}
    st = _stop()
    recs = [mod.verdict_record(_verdict(), a, b) for a, b in ((0.37, 0.61), (0.91, 0.23), (1.7, 1.0))]
    kw = dict(spec=NS(alpha=0.37, beta=0.61, eps=1e-6, sha256=lambda: "ee" * 32), prov={"git_commit": "abc1234", "git_dirty": False},
              pin={"entry_id": "e", "robust_key": [812, 5, 0, 7, 40]}, hl=hl, head=head, best=best, seed=seed,
              rob_head={"t_eps": [68 + (i % 5) for i in range(20)], "core_calls": 1, "angle_rule": "linear_or_constant", "angle_linear_or_constant": True,
                        "n_const": 16},
              verification=recs, verification_basis="fresh_full_evaluation",
              head_metrics={"cx": 1500, "qubits": 46, "n_rot": 330, "t_fixed": 7, "t_eps": 73, "depth_ct": 99},
              stop_block=mod.check_stop(st, [0, 1, 2], {"id": "h", "robust_key": (5, 6, 0, 8, 40)}, True), st=st,
              general=mod.general_block(_step(), 972),
              summary={"core_cx": 812, "wrapped_cx": 2756, "headline_cx": 1500, "native_gain_cx": 1256, "overhead_cx": 688},
              evaluator_sha256="e" * 64, shared_sha256="f" * 64, best_verified=True, seed_verified=True)
    kw.update(over)
    return kw


def test_build_record_schema_and_values(mod):
    kw = _record(mod)
    rec = mod.build_record(**kw)
    json.dumps(rec)
    assert set(rec) == {"encoding", "kind", "jmax", "provenance", "core", "evaluator_sha256", "shared_evaluator_sha256", "angle_set_sha256", "spec_sha256",
                        "params", "headline", "archive_best", "seed", "summary", "split_error_nominal", "stop", "round_history", "general", "reduction",
                        "extra"}
    assert rec["encoding"] == "kslink_j1" and rec["kind"] == "step" and rec["jmax"] == 1.0 and rec["core"] == kw["pin"]
    H = rec["headline"]
    assert (H["id"], H["program_sha256"], H["robust_key"], H["t_mean"]) == ("h", "ab" * 32, [1500, 1400, 0, 99, 46], 70.0)
    assert set(H) == {"id", "family", "round", "program_path", "program_sha256", "robust_key", "t_mean", "t_mean_sem", "metrics", "t_eps_per_pair",
                      "angle_rule", "n_const", "core_calls", "verification", "verification_basis", "synthesis"}
    assert set(H["metrics"]) == {"cx", "qubits", "n_rot", "t_fixed", "t_eps", "depth_ct"} and H["metrics"]["cx"] == H["robust_key"][0]
    assert H["metrics"]["qubits"] == H["robust_key"][4] and H["angle_rule"] == "linear_or_constant" and H["n_const"] == 16 and H["core_calls"] == 1
    assert abs(H["t_mean_sem"] - mod.sem(kw["rob_head"]["t_eps"])) <= 1e-15 and len(H["verification"]["alternates"]) == 2 and len(H["t_eps_per_pair"]) == 20
    assert H["verification"]["method"] == "composition" and H["verification"]["total_error"] == 4.6e-12 and H["verification"]["extra"]["n_mid"] == 38416
    assert H["synthesis"]["bound"] == 330 * 1e-6
    assert rec["summary"] == kw["summary"] and rec["split_error_nominal"] == 0.6748
    assert rec["stop"] == {"reason": "no_gain", "last_round": 2, "sessions": 5, "stop": True, "streak": 2, "rounds": 3}
    assert rec["general"]["cx"] == 52518 and rec["general"]["t_bar"] == 79448.4 and rec["general"]["basis_change_cx"] == 972
    assert rec["seed"]["cx"] == 2756 and rec["archive_best"] == {"id": "b", "key": [1490, 80, 9, 46], "verified": True}
    assert abs(rec["reduction"]["cx_vs_general"] - (1 - 1500 / 52518)) <= 1e-12 and abs(rec["reduction"]["t_bar_vs_general"] - (1 - 70.0 / 79448.4)) <= 1e-12
    assert len(rec["extra"]["error_split"]) == 3 and rec["extra"]["error_split"][1]["beta"] == 0.23


def test_build_record_refusals(mod):
    kw = _record(mod)
    kw["rob_head"] = {"t_eps": [1, 2, 3]}
    with pytest.raises(RuntimeError, match="20 measured"):
        mod.build_record(**kw)
    with pytest.raises(RuntimeError, match="do not match its robust key"):
        mod.build_record(**_record(mod, head_metrics={"cx": 1501, "qubits": 46, "n_rot": 10, "t_fixed": 7, "t_eps": 73, "depth_ct": 99}))
    with pytest.raises(RuntimeError, match="robust CX differs"):
        mod.build_record(**_record(mod, seed=NS(id="r00-seed-000", program_path="p", key=(2755, 99, 9, 46))))
    base = _record(mod)
    bad = copy.deepcopy(base["rob_head"])
    bad["angle_linear_or_constant"] = False                                                        # rho = 0 in the key, rule record says no
    with pytest.raises(RuntimeError, match="rho of the robust key"):
        mod.build_record(**{**base, "rob_head": bad})
    bad = {**base["rob_head"], "angle_rule": "linear"}
    with pytest.raises(RuntimeError, match="angle rule"):
        mod.build_record(**{**base, "rob_head": bad})


# ---------------------------------------------------------------------------------------------------- refusals: git tree, loop state
def _git(root, *args):
    import subprocess

    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", *args], cwd=root, check=True,
                   capture_output=True)


def _repo(path, dirty=False):
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-q")
    (path / "tracked.txt").write_text("a\n")
    _git(path, "add", "tracked.txt")
    _git(path, "commit", "-q", "-m", "init")
    if dirty:
        (path / "tracked.txt").write_text("b\n")
    return path


def test_root_git_state_and_check_clean(mod, tmp_path):
    clean = mod.root_git_state(_repo(tmp_path / "clean"))
    assert clean["git_dirty"] is False and len(clean["git_commit"]) >= 7
    assert mod.check_clean(dict(clean), False)["gate_record"] is True
    dirty = mod.root_git_state(_repo(tmp_path / "dirty", dirty=True))
    assert dirty["git_dirty"] is True
    with pytest.raises(RuntimeError, match="dirty"):
        mod.check_clean(dict(dirty), False)
    p = mod.check_clean(dict(dirty), True)
    assert p["git_dirty"] is True and p["gate_record"] is False and p["dirty_allowed"] is True
    (tmp_path / "clean" / "untracked.txt").write_text("x\n")                      # untracked files do not make a tree dirty
    assert mod.root_git_state(tmp_path / "clean")["git_dirty"] is False
    unknown = mod.root_git_state(tmp_path / "nogit")                               # not a git tree (tmp_path is outside any repository)
    assert unknown["git_dirty"] is None
    with pytest.raises(RuntimeError, match="not a git tree"):
        mod.check_clean(dict(unknown), False)
    assert mod.check_clean({**clean, "dry_run": True}, False)["gate_record"] is False          # a dry run is never a gate record


def _index(ids, best):
    return {"n_entries": len(ids), "families": {"seed": {"best": ids[0]}}, "elites": {"1,2": best}, "best": best}


def test_check_loop_state(mod):
    ids = ["r00-seed-000", "r01-F1-001", "r01-F2-001"]
    rows = [("r00-seed-000", 0), ("r01-F1-001", 1), ("r01-F2-001", 1)]
    idx = _index(ids, "r01-F1-001")
    mod.check_loop_state(1, ids, rows, [0, 1, 1, 1], idx)
    with pytest.raises(RuntimeError, match="later than the last round 1"):
        mod.check_loop_state(1, ids, rows + [("r02-F1-001", 2)], [1], idx)
    with pytest.raises(RuntimeError, match="attempts from round 2"):
        mod.check_loop_state(1, ids, rows, [0, 1, 2], idx)
    with pytest.raises(RuntimeError, match="differ from the round files"):                # an entry of an old round not listed in its round file
        mod.check_loop_state(1, ids[:2], rows, [1], idx)
    with pytest.raises(RuntimeError, match="differ from the round files"):                # a recorded entry missing from the archive
        mod.check_loop_state(1, ids + ["r01-F3-001"], rows, [1], idx)
    with pytest.raises(RuntimeError, match="index.json"):
        mod.check_loop_state(1, ids, rows, [1], {**idx, "n_entries": 2})
    with pytest.raises(RuntimeError, match="index.json"):
        mod.check_loop_state(1, ids, rows, [1], {**idx, "best": "r02-F1-001"})


def test_check_entries_current(mod):
    e = lambda **k: NS(**{**dict(id="e", valid=True, evaluator_sha256="h", encoding_sha256="h", spec_sha256="s"), **k})
    mod.check_entries_current([e(), e(id="f")], "h", "s")
    for bad in (e(valid=False), e(evaluator_sha256="old"), e(encoding_sha256="old"), e(spec_sha256="old")):
        with pytest.raises(RuntimeError, match="invalid or stale"):
            mod.check_entries_current([e(), bad], "h", "s")
    with pytest.raises(RuntimeError, match="invalid or stale"):
        mod.check_entries_current([e()], "h2", "s")


# ---------------------------------------------------------------------------------------------------- main(): fixture with fakes
HEAD_SHA, SEED_SHA = "ab" * 32, "cd" * 32
PAIRS = [(0.37, 0.61), (0.91, 0.23), (1.7, 1.0)]


def _entry(i, rnd, fam, path, sha, key, cx):
    return NS(id=i, round=rnd, family=fam, program_path=path, program_sha256=sha, key=key, valid=True, evaluator_sha256="H" * 64,
              encoding_sha256="H" * 64, spec_sha256="S" * 64, verdict_nominal=_vd(), verdicts_alt=[_vd(), _vd()],
              metrics_raw={"cx": cx, "qubits": 46, "n_rot": 330, "t_fixed": 7, "t_eps": 73, "depth_ct": 99})


@pytest.fixture
def world(mod, tmp_path, monkeypatch):
    """A tmp git repo holding the loop files of a two-round loop (stop true), and fakes for everything that is expensive (archive, evaluator, spec,
    headline, circuit build).  Returns an object with the root path and the entries."""
    root = _repo(tmp_path / "root")
    rdir = root / "results" / "compress" / "kslink_j1"
    rdir.mkdir(parents=True)
    ids = [["r00-seed-000"], ["r01-F1-001", "r01-F2-001"]]
    for r, e in enumerate(ids):
        (rdir / f"round-{r:03d}.json").write_text(json.dumps({"round": r, "entries": e}))
    head_key = [1500, 20 * 70, 0, 99, 46]
    st = {"rounds": [{"round": 0, "headline_id": "r00-seed-000", "robust_key": [2756, 20 * 80, 0, 99, 46], "improved": True, "record": {}},
                     {"round": 1, "headline_id": "r01-F1-001", "robust_key": head_key, "improved": True, "record": {}}],
          "streak": 0, "sessions": 2, "stop": True, "reason": "max_rounds", "split_error_nominal": 0.67}
    (rdir / "stop.json").write_text(json.dumps(st))
    (rdir / "robust.json").write_text(json.dumps({"entries": {"r01-F1-001": {"t_eps": [70 + i % 3 for i in range(20)], "core_calls": 1,
                                                                             "angle_rule": "linear_or_constant", "angle_linear_or_constant": True,
                                                                             "n_const": 16}}}))
    out = root / "results" / "j1" / "kslink"
    out.mkdir(parents=True)
    (out / "step.json").write_text(json.dumps(_step()))
    (root / "compress" / "attempts").mkdir(parents=True)
    (root / "compress" / "attempts" / "kslink_j1.jsonl").write_text("".join(json.dumps({"round": r}) + "\n" for r in (0, 1, 1)))
    (root / "compress" / "archive" / "kslink_j1").mkdir(parents=True)
    (root / "compress" / "archive" / "kslink_j1" / "index.json").write_text(json.dumps(_index(ids[0] + ids[1], "r01-F1-001")))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "loop files")

    seed = _entry("r00-seed-000", 0, "seed", "compress/programs/kslink_j1/seed/000-wrap-general.py", SEED_SHA, (2756, 5, 5, 46), 2756)
    head = _entry("r01-F1-001", 1, "F1", "compress/programs/kslink_j1/F1/001.py", HEAD_SHA, (1500, 5, 5, 46), 1500)
    other = _entry("r01-F2-001", 1, "F2", "compress/programs/kslink_j1/F2/001.py", "ef" * 32, (1550, 5, 5, 46), 1550)
    ents = [seed, head, other]
    w = NS(root=root, rdir=rdir, ents=ents, head=head, eval_sha=HEAD_SHA, valid=True, verdict_over={}, n_eval=0)
    rank = lambda e, t: {"id": e.id, "robust_key": [e.key[0], 20 * t, 0, 99, 46], "t_mean": float(t), "angle_linear_or_constant": True, "n_const": 16}
    hl = {"id": "r01-F1-001", "robust_key": tuple(head_key), "t_mean": 70.0, "archive_best": "r01-F1-001", "unrankable": [], "split_error_nominal": 0.67,
          "angle_set_sha256": "aa" * 32, "ranking": [rank(head, 70), rank(other, 75), rank(seed, 80)]}

    from su2plaq.compress import archive as A
    from su2plaq.compress import robust as RB            # noqa: F401  (imported by main; real constants)
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1.kswrap import core as CORE
    from su2plaq.j1.kswrap import evaluate as WE
    from su2plaq.j1.kswrap import loop as L
    from su2plaq.j1.kswrap import registry
    from su2plaq.metrics import logical

    pin = {"entry_id": "m13", "robust_key": [812, 5, 0, 7, 40], "is_m13_headline": True}
    sp = NS(alpha=0.37, beta=0.61, eps=1e-6, tol_err=1e-10, alt_angles=PAIRS[1:], trial_seed=7, sha256=lambda: "S" * 64)
    fake_arch = NS(entries=lambda: ents, best=lambda: head)
    monkeypatch.setattr(CORE, "pinned", lambda root=None: dict(pin))
    monkeypatch.setattr(CORE, "choose", lambda root=None: dict(pin))
    monkeypatch.setattr(L, "core_file", lambda root=None, core=None: "corefile")
    monkeypatch.setattr(L, "spec", lambda *a, **k: sp)
    monkeypatch.setattr(L, "headline", lambda root=None, core=None, **k: hl)
    monkeypatch.setattr(A.Archive, "load", classmethod(lambda cls, *a, **k: fake_arch))
    monkeypatch.setattr(registry, "code_hash", lambda name: "H" * 64)
    monkeypatch.setattr(registry, "info", lambda name: NS(nominal=PAIRS[0]))
    monkeypatch.setattr(kc, "build_step", lambda *a, **k: None)
    monkeypatch.setattr(logical, "logical_metrics", lambda c: {"cx": 52518})

    def evaluate_program(path, spec, mode, core=None):
        w.n_eval += 1
        v = lambda: NS(**{**_vd(), "phase": complex(-1.0, 2.5e-15), **w.verdict_over})
        return NS(program_sha256=w.eval_sha if str(path).endswith("F1/001.py") else "ef" * 32, verdict=v(), verdicts_alt=[v(), v()], valid=w.valid, skeleton_equal=True, reason="ok" if w.valid else "error",
                  message="", wall_s=0.1, metrics={"cx": 1500, "qubits": 46, "n_rot": 330, "t_fixed": 7, "t_eps": 73, "depth_ct": 99})
    monkeypatch.setattr(WE, "evaluate_program", evaluate_program)
    return w


def _out(w):
    return w.root / "results" / "j1" / "kslink" / "compressed.json"


def test_main_clean_tree_writes_gate_record(mod, world):
    rec = mod.main(["--root", str(world.root)])
    on_disk = json.loads(_out(world).read_text())
    for r in (rec, on_disk):
        assert r["provenance"]["git_dirty"] is False and r["provenance"]["gate_record"] is True and "dry_run" not in r["provenance"]
        assert r["headline"]["id"] == "r01-F1-001" and r["headline"]["verification_basis"] == "fresh_full_evaluation"
        assert r["summary"]["core_cx"] == 812 and r["summary"]["wrapped_cx"] == 2756 and r["summary"]["native_gain_cx"] == 1256 and r["stop"]["last_round"] == 1
        assert r["headline"]["verification"]["method"] == "composition" and len(r["headline"]["verification"]["alternates"]) == 2
        assert r["general"]["cx"] == 52518 and r["general"]["basis_change_cx"] == 972 and r["reduction"]["cx_vs_general"] == pytest.approx(1 - 1500 / 52518)
    assert world.n_eval == 1                                                     # headline == archive best: one fresh evaluation


def test_main_second_evaluation_when_best_differs(mod, world, monkeypatch):
    """The archive best is another entry than the headline: both are evaluated fresh (the headline's record is what is written)."""
    from su2plaq.compress import archive as A
    from su2plaq.j1.kswrap import loop as L

    ents = world.ents
    monkeypatch.setattr(A.Archive, "load", classmethod(lambda cls, *a, **k: NS(entries=lambda: ents, best=lambda: ents[2])))
    monkeypatch.setattr(L, "headline", lambda root=None, core=None, **k: {
        "id": "r01-F1-001", "robust_key": (1500, 1400, 0, 99, 46), "t_mean": 70.0, "archive_best": "r01-F2-001", "unrankable": [],
        "split_error_nominal": 0.67, "angle_set_sha256": "aa" * 32,
        "ranking": [{"id": e.id, "robust_key": [e.key[0], 1400, 0, 99, 46], "t_mean": 70.0, "angle_linear_or_constant": True, "n_const": 16} for e in ents]})
    rec = mod.main(["--root", str(world.root)])
    assert world.n_eval == 2 and rec["archive_best"]["id"] == "r01-F2-001" and rec["archive_best"]["verified"] is True and rec["headline"]["id"] == "r01-F1-001"


def test_main_dry_run_reuse_archive_verdicts(mod, world):
    rec = mod.main(["--root", str(world.root), "--reuse-archive-verdicts"])
    assert world.n_eval == 0
    assert rec["headline"]["verification_basis"] == "archive_verdicts" and rec["provenance"]["dry_run"] is True and rec["provenance"]["gate_record"] is False
    assert rec["headline"]["verification"]["extra"]["n_mid"] == 38416 and rec["headline"]["metrics"]["cx"] == 1500


def test_main_dirty_tree_refused_unless_allowed(mod, world):
    (world.root / "tracked.txt").write_text("changed\n")
    with pytest.raises(RuntimeError, match="dirty"):
        mod.main(["--root", str(world.root)])
    assert not _out(world).exists()
    rec = mod.main(["--root", str(world.root), "--allow-dirty"])
    on_disk = json.loads(_out(world).read_text())
    for r in (rec, on_disk):
        assert r["provenance"]["git_dirty"] is True and r["provenance"]["gate_record"] is False and r["provenance"]["dirty_allowed"] is True
        assert "--allow-dirty" in r["provenance"]["command"]


def test_main_refuses_a_loop_that_has_not_stopped(mod, world):
    st = json.loads((world.rdir / "stop.json").read_text())
    st["stop"], st["reason"] = False, None
    (world.rdir / "stop.json").write_text(json.dumps(st))
    with pytest.raises(RuntimeError, match="not ended"):
        mod.main(["--root", str(world.root), "--allow-dirty"])
    rec = mod.main(["--root", str(world.root), "--allow-dirty", "--allow-running"])
    assert rec["stop"]["stop"] is False and rec["provenance"]["gate_record"] is False and rec["provenance"]["dry_run"] is True


def test_main_refuses_stale_pin(mod, world, monkeypatch):
    from su2plaq.j1.kswrap import core as CORE

    monkeypatch.setattr(CORE, "choose", lambda root=None: {"entry_id": "m13", "robust_key": [811, 5, 0, 7, 40], "is_m13_headline": True})
    with pytest.raises(RuntimeError, match="new pin"):
        mod.main(["--root", str(world.root)])
    assert not _out(world).exists()


def test_main_refuses_stale_stop_json(mod, world):
    st = json.loads((world.rdir / "stop.json").read_text())
    st["rounds"][-1]["headline_id"] = "r01-F2-001"
    (world.rdir / "stop.json").write_text(json.dumps(st))
    with pytest.raises(RuntimeError, match="stale"):
        mod.main(["--root", str(world.root), "--allow-dirty"])
    assert not _out(world).exists()


def test_main_refuses_tampered_program_in_fresh_mode(mod, world):
    world.eval_sha = "00" * 32                                                     # the file on disk no longer hashes to the archived sha256
    with pytest.raises(RuntimeError, match="differs from the archived sha256"):
        mod.main(["--root", str(world.root)])
    assert not _out(world).exists()


def test_main_refuses_a_failed_fresh_verification(mod, world):
    world.verdict_over = {"total_error": 3e-10, "ok": False, "reason": "error"}
    with pytest.raises(RuntimeError, match="failed its verification"):
        mod.main(["--root", str(world.root)])
    world.verdict_over = {"gauss_residual": 2e-10}                                 # ok flag true but the certified Gauss bound is violated
    with pytest.raises(RuntimeError, match="failed its verification"):
        mod.main(["--root", str(world.root)])
    world.verdict_over = {}
    world.valid = False
    with pytest.raises(RuntimeError, match="not valid"):
        mod.main(["--root", str(world.root)])
    assert not _out(world).exists()


def test_main_refuses_evaluator_hash_drift(mod, world):
    world.ents[2].evaluator_sha256 = "old" * 21 + "x"
    with pytest.raises(RuntimeError, match="invalid or stale"):
        mod.main(["--root", str(world.root)])
    world.ents[2].evaluator_sha256 = "H" * 64
    world.ents[2].spec_sha256 = "old"
    with pytest.raises(RuntimeError, match="invalid or stale"):
        mod.main(["--root", str(world.root)])
    assert not _out(world).exists()


def test_main_refuses_a_wrong_general_record(mod, world, monkeypatch):
    from su2plaq.metrics import logical

    with monkeypatch.context() as m:
        m.setattr(logical, "logical_metrics", lambda c: {"cx": 52519})
        with pytest.raises(RuntimeError, match="stale M16 record"):
            mod.main(["--root", str(world.root)])
    step = _step()
    step["extra"]["basis_change"]["cx"] = 973
    (world.root / "results" / "j1" / "kslink" / "step.json").write_text(json.dumps(step))
    with pytest.raises(RuntimeError, match="basis change"):
        mod.main(["--root", str(world.root), "--allow-dirty"])
    assert not _out(world).exists()


def test_main_refuses_entries_beyond_the_recorded_rounds(mod, world):
    (world.root / "compress" / "attempts" / "kslink_j1.jsonl").write_text("".join(json.dumps({"round": r}) + "\n" for r in (0, 1, 2)))
    with pytest.raises(RuntimeError, match="attempts from round 2"):
        mod.main(["--root", str(world.root), "--allow-dirty"])                     # the attempts file is tracked: the tree is dirty now
    (world.root / "compress" / "attempts" / "kslink_j1.jsonl").write_text('{"round": 1}\n')
    world.ents.append(_entry("r02-F1-001", 2, "F1", "p", "11" * 32, (1450, 5, 5, 46), 1450))      # an entry of a later round in the archive
    with pytest.raises(RuntimeError, match="later than the last round 1"):
        mod.main(["--root", str(world.root), "--allow-dirty"])
    world.ents.pop()
    world.ents.append(_entry("r01-F3-001", 1, "F3", "p", "22" * 32, (1450, 5, 5, 46), 1450))      # a round-1 entry no round file lists
    with pytest.raises(RuntimeError, match="differ from the round files"):
        mod.main(["--root", str(world.root), "--allow-dirty"])
    assert not _out(world).exists()
