"""Pure helpers of scripts/m15_results.py (step 15.9): standard error, verdict / metrics records, pin check, stop-state check, general block,
summary identities, record assembly.  Synthetic inputs only (no archive, no evaluation).  The real file is checked by acceptance M15-G2..G4."""
import importlib.util
import json
import math
import pathlib
from types import SimpleNamespace as NS

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("m15_results", ROOT / "scripts" / "m15_results.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _verdict(**kw):
    d = dict(ok=True, certified=True, reason="ok", engine="sparse", method="inner_span", total_error=1e-12, block_error=1e-13,
             dropped_total=9e-13, leak_amplitude=0.0, span_leak=0.0, gauss_residual=0.0, n_inputs=650, seconds=1.5)
    d.update(kw)
    return NS(**d)


def test_sem_matches_numpy(mod):
    import numpy as np

    t = [10.0, 12.0, 15.0, 11.0, 9.0]
    assert abs(mod.sem(t) - np.std(t, ddof=1) / math.sqrt(5)) <= 1e-12
    with pytest.raises(ValueError):
        mod.sem([1.0])


def test_verdict_record_requires_certified_and_dict_form_agrees(mod):
    r = mod.verdict_record(_verdict(), 0.37, 0.61)
    assert r["ok"] is True and (r["alpha"], r["beta"], r["total_error"], r["n_inputs"], r["method"]) == (0.37, 0.61, 1e-12, 650, "inner_span")
    assert mod.verdict_record(_verdict(certified=False), 0.1, 0.2)["ok"] is False
    assert mod.verdict_record(_verdict(ok=False), 0.1, 0.2)["ok"] is False
    d = dict(vars(_verdict()))
    assert mod.verdict_record_from_dict(d, 0.37, 0.61) == r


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


def _stop(n=3, last_id="h", key=(5, 6, 0, 8, 40), stop=True, reason="no_gain"):
    rounds = [{"round": i, "headline_id": last_id if i == n - 1 else f"x{i}", "robust_key": list(key), "improved": i == 0, "record": {}} for i in range(n)]
    return {"rounds": rounds, "streak": 2, "sessions": 5, "stop": stop, "reason": reason if stop else None}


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


def _step(n_values=20):
    return {"encoding": "lsh_j1", "kind": "step",
            "metrics": {"logical": {"cx": 51078, "t_fixed": 66680, "n_rot": 159, "qubits": 53, "depth": 1},
                        "t_bar": {"values": [76000 + i for i in range(n_values)], "mean": 76696.4, "sem": 15.1},
                        "t_1e-6": {"t_total": 76796}},
            "extra": {"transcoder": {"cx": 252}}}


def test_general_block_reads_the_m14_record(mod):
    g = mod.general_block(_step(), 252)
    assert (g["cx"], g["t_bar"], g["t_bar_sem"], g["qubits"], g["t_nominal"], g["transcoder_cx"]) == (51078, 76696.4, 15.1, 53, 76796, 252)
    assert g["source"] == "results/j1/lsh/step.json"
    with pytest.raises(RuntimeError, match="expected 20"):
        mod.general_block(_step(n_values=3))
    with pytest.raises(RuntimeError, match="not the lsh_j1"):
        mod.general_block({**_step(), "kind": "UE"})


def test_check_summary_identities_and_refusals(mod):
    pin = {"robust_key": [1000, 5, 0, 7, 40]}
    s = {"core_cx": 1000, "wrapped_cx": 1504, "headline_cx": 1300, "native_gain_cx": 204, "overhead_cx": 300}
    mod.check_summary(s, pin, 1504, 1300, 252)
    with pytest.raises(RuntimeError, match="not the CX of the pinned"):
        mod.check_summary({**s, "core_cx": 999}, pin, 1504, 1300, 252)
    with pytest.raises(RuntimeError, match="transcoder"):
        mod.check_summary(s, pin, 1503, 1300, 252)
    with pytest.raises(RuntimeError, match="exceeds the seed"):
        mod.check_summary(s, pin, 1504, 1505, 252)
    with pytest.raises(RuntimeError, match="below the pinned core"):
        mod.check_summary(s, pin, 1504, 999, 252)


def test_summary_numbers_are_the_loop_helper(mod):
    from su2plaq.j1.wrap import loop as L

    assert L.summary_numbers(1000, 1504, 1300) == {"core_cx": 1000, "wrapped_cx": 1504, "headline_cx": 1300, "native_gain_cx": 204, "overhead_cx": 300}


def _record(mod, **over):
    seed = NS(id="r00-seed-000", program_path="compress/programs/lsh_j1/seed/000-wrap-general.py", key=(1504, 99, 9, 40))
    head = NS(id="h", family="F1", round=2, program_path="compress/programs/lsh_j1/F1/001-x.py", program_sha256="ab" * 32, key=(1300, 70, 9, 40))
    best = NS(id="b", key=(1290, 80, 9, 40))
    rank = lambda i, cx, t, lin=True: {"id": i, "robust_key": (cx, int(20 * t), 0 if lin else 1, 5, 40), "t_mean": t, "angle_linear": lin, "offset_class": "linear"}
    hl = {"id": "h", "robust_key": (1300, 1400, 0, 99, 40), "t_mean": 70.0, "split_error_nominal": 0.6748, "angle_set_sha256": "cd" * 32,
          "ranking": [rank("h", 1300, 70.0), rank("b", 1290, 80.0), rank("r00-seed-000", 1504, 500.0)]}
    st = _stop()
    kw = dict(spec=NS(alpha=0.37, beta=0.61, eps=1e-6, sha256=lambda: "ee" * 32), prov={"git_commit": "abc1234", "git_dirty": False},
              pin={"entry_id": "e", "robust_key": [1000, 5, 0, 7, 40]}, hl=hl, head=head, best=best, seed=seed,
              rob_head={"t_eps": [68 + (i % 5) for i in range(20)], "core_calls": 1},
              verification=[mod.verdict_record(_verdict(), a, b) for a, b in ((0.37, 0.61), (0.91, 0.23), (1.7, 1.0))],
              verification_basis="fresh_full_evaluation",
              head_metrics={"cx": 1300, "qubits": 40, "n_rot": 10, "t_fixed": 7, "t_eps": 73, "depth_ct": 99},
              stop_block=mod.check_stop(st, [0, 1, 2], {"id": "h", "robust_key": (5, 6, 0, 8, 40)}, True), st=st,
              general=mod.general_block(_step(), 252),
              summary={"core_cx": 1000, "wrapped_cx": 1504, "headline_cx": 1300, "native_gain_cx": 204, "overhead_cx": 300},
              evaluator_sha256="e" * 64, shared_sha256="f" * 64, best_verified=True, seed_verified=True)
    kw.update(over)
    return kw


def test_build_record_schema_and_values(mod):
    kw = _record(mod)
    rec = mod.build_record(**kw)
    json.dumps(rec)
    for k in ("encoding", "kind", "jmax", "provenance", "core", "headline", "summary", "split_error_nominal", "stop", "general"):
        assert k in rec
    assert rec["encoding"] == "lsh_j1" and rec["kind"] == "step" and rec["jmax"] == 1.0 and rec["core"] == kw["pin"]
    H = rec["headline"]
    assert (H["id"], H["program_sha256"], H["robust_key"], H["t_mean"]) == ("h", "ab" * 32, [1300, 1400, 0, 99, 40], 70.0)
    assert set(H["metrics"]) == {"cx", "qubits", "n_rot", "t_fixed", "t_eps", "depth_ct"} and H["metrics"]["cx"] == H["robust_key"][0]
    assert abs(H["t_mean_sem"] - mod.sem(kw["rob_head"]["t_eps"])) <= 1e-15 and len(H["verification"]) == 3 and len(H["t_eps_per_pair"]) == 20
    assert H["synthesis"]["bound"] == 10 * 1e-6
    assert rec["summary"] == kw["summary"] and rec["split_error_nominal"] == 0.6748
    assert rec["stop"] == {"reason": "no_gain", "last_round": 2, "sessions": 5, "stop": True, "streak": 2, "rounds": 3}
    assert rec["general"]["cx"] == 51078 and rec["general"]["t_bar"] == 76696.4
    assert rec["seed"]["cx"] == 1504 and rec["archive_best"] == {"id": "b", "key": [1290, 80, 9, 40], "verified": True}
    assert abs(rec["reduction"]["cx_vs_general"] - (1 - 1300 / 51078)) <= 1e-12 and abs(rec["reduction"]["t_bar_vs_general"] - (1 - 70.0 / 76696.4)) <= 1e-12


def test_build_record_refusals(mod):
    kw = _record(mod)
    kw["rob_head"] = {"t_eps": [1, 2, 3]}
    with pytest.raises(RuntimeError, match="20 measured"):
        mod.build_record(**kw)
    with pytest.raises(RuntimeError, match="do not match its robust key"):
        mod.build_record(**_record(mod, head_metrics={"cx": 1301, "qubits": 40, "n_rot": 10, "t_fixed": 7, "t_eps": 73, "depth_ct": 99}))
    with pytest.raises(RuntimeError, match="robust CX differs"):
        mod.build_record(**_record(mod, seed=NS(id="r00-seed-000", program_path="p", key=(1503, 99, 9, 40))))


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


def _vd(**kw):
    d = dict(ok=True, certified=True, reason="ok", engine="sparse", method="inner_span", total_error=1e-12, block_error=1e-13, dropped_total=9e-13,
             leak_amplitude=0.0, span_leak=0.0, gauss_residual=0.0, n_inputs=650, seconds=1.5)
    d.update(kw)
    return d


def _entry(i, rnd, fam, path, sha, key, cx):
    return NS(id=i, round=rnd, family=fam, program_path=path, program_sha256=sha, key=key, valid=True, evaluator_sha256="H" * 64,
              encoding_sha256="H" * 64, spec_sha256="S" * 64, verdict_nominal=_vd(), verdicts_alt=[_vd(), _vd()],
              metrics_raw={"cx": cx, "qubits": 42, "n_rot": 10, "t_fixed": 7, "t_eps": 73, "depth_ct": 99})


@pytest.fixture
def world(mod, tmp_path, monkeypatch):
    """A tmp git repo holding the loop files of a two-round loop (stop true), and fakes for everything that is expensive (archive, evaluator,
    spec, headline, circuit build).  Returns an object with the root path and the entries."""
    root = _repo(tmp_path / "root")
    rdir = root / "results" / "compress" / "lsh_j1"
    rdir.mkdir(parents=True)
    ids = [["r00-seed-000"], ["r01-F1-001", "r01-F2-001"]]
    for r, e in enumerate(ids):
        (rdir / f"round-{r:03d}.json").write_text(json.dumps({"round": r, "entries": e}))
    head_key = [900, 20 * 70, 0, 99, 42]
    st = {"rounds": [{"round": 0, "headline_id": "r00-seed-000", "robust_key": [1304, 20 * 80, 0, 99, 42], "improved": True, "record": {}},
                     {"round": 1, "headline_id": "r01-F1-001", "robust_key": head_key, "improved": True, "record": {}}],
          "streak": 0, "sessions": 2, "stop": True, "reason": "max_rounds", "split_error_nominal": 0.67}
    (rdir / "stop.json").write_text(json.dumps(st))
    (rdir / "robust.json").write_text(json.dumps({"entries": {"r01-F1-001": {"t_eps": [70 + i % 3 for i in range(20)], "core_calls": 1}}}))
    out = root / "results" / "j1" / "lsh"
    out.mkdir(parents=True)
    (out / "step.json").write_text(json.dumps(_step()))
    (root / "compress" / "attempts").mkdir(parents=True)
    (root / "compress" / "attempts" / "lsh_j1.jsonl").write_text("".join(json.dumps({"round": r}) + "\n" for r in (0, 1, 1)))
    (root / "compress" / "archive" / "lsh_j1").mkdir(parents=True)
    (root / "compress" / "archive" / "lsh_j1" / "index.json").write_text(json.dumps(_index(ids[0] + ids[1], "r01-F1-001")))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "loop files")

    seed = _entry("r00-seed-000", 0, "seed", "compress/programs/lsh_j1/seed/000-wrap-general.py", SEED_SHA, (1304, 5, 5, 42), 1304)
    head = _entry("r01-F1-001", 1, "F1", "compress/programs/lsh_j1/F1/001.py", HEAD_SHA, (900, 5, 5, 42), 900)
    other = _entry("r01-F2-001", 1, "F2", "compress/programs/lsh_j1/F2/001.py", "ef" * 32, (950, 5, 5, 42), 950)
    ents = [seed, head, other]
    w = NS(root=root, rdir=rdir, ents=ents, head=head, eval_sha=HEAD_SHA)
    rank = lambda e, t: {"id": e.id, "robust_key": [e.key[0], 20 * t, 0, 99, 42], "t_mean": float(t), "angle_linear": True, "offset_class": "linear"}
    hl = {"id": "r01-F1-001", "robust_key": tuple(head_key), "t_mean": 70.0, "archive_best": "r01-F1-001", "unrankable": [], "split_error_nominal": 0.67,
          "angle_set_sha256": "aa" * 32, "ranking": [rank(head, 70), rank(other, 75), rank(seed, 80)]}

    from su2plaq.compress import archive as A
    from su2plaq.compress import robust as RB            # noqa: F401  (imported by main; real constants)
    from su2plaq.j1 import lsh_circuits as lc
    from su2plaq.j1.wrap import core as CORE
    from su2plaq.j1.wrap import evaluate as WE
    from su2plaq.j1.wrap import loop as L
    from su2plaq.j1.wrap import registry
    from su2plaq.metrics import logical

    pin = {"entry_id": "m13", "robust_key": [800, 5, 0, 7, 40], "is_m13_headline": True}
    sp = NS(alpha=0.37, beta=0.61, eps=1e-6, alt_angles=PAIRS[1:], trial_seed=7, sha256=lambda: "S" * 64)
    fake_arch = NS(entries=lambda: ents, best=lambda: head)
    monkeypatch.setattr(CORE, "pinned", lambda root=None: dict(pin))
    monkeypatch.setattr(CORE, "choose", lambda root=None: dict(pin))
    monkeypatch.setattr(L, "core_file", lambda root=None, core=None: "corefile")
    monkeypatch.setattr(L, "spec", lambda *a, **k: sp)
    monkeypatch.setattr(L, "headline", lambda root=None, core=None: hl)
    monkeypatch.setattr(A.Archive, "load", classmethod(lambda cls, *a, **k: fake_arch))
    monkeypatch.setattr(registry, "code_hash", lambda name: "H" * 64)
    monkeypatch.setattr(registry, "info", lambda name: NS(nominal=PAIRS[0]))
    monkeypatch.setattr(lc, "build_step", lambda *a, **k: None)
    monkeypatch.setattr(logical, "logical_metrics", lambda c: {"cx": 51078})

    def evaluate_program(path, spec, mode, core=None):
        v = lambda: NS(**_vd())
        return NS(program_sha256=w.eval_sha, verdict=v(), verdicts_alt=[v(), v()], valid=True, reason="ok", message="", wall_s=0.1,
                  metrics={"cx": 900, "qubits": 42, "n_rot": 10, "t_fixed": 7, "t_eps": 73, "depth_ct": 99})
    monkeypatch.setattr(WE, "evaluate_program", evaluate_program)
    return w


def _out(w):
    return w.root / "results" / "j1" / "lsh" / "compressed.json"


def test_main_clean_tree_writes_gate_record(mod, world):
    rec = mod.main(["--root", str(world.root)])
    on_disk = json.loads(_out(world).read_text())
    for r in (rec, on_disk):
        assert r["provenance"]["git_dirty"] is False and r["provenance"]["gate_record"] is True and "dry_run" not in r["provenance"]
        assert r["headline"]["id"] == "r01-F1-001" and r["headline"]["verification_basis"] == "fresh_full_evaluation"
        assert r["summary"]["core_cx"] == 800 and r["stop"]["last_round"] == 1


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


def test_main_refuses_tampered_program_in_fresh_mode(mod, world):
    world.eval_sha = "00" * 32                                                     # the file on disk no longer hashes to the archived sha256
    with pytest.raises(RuntimeError, match="differs from the archived sha256"):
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


def test_main_refuses_entries_beyond_the_recorded_rounds(mod, world):
    (world.root / "compress" / "attempts" / "lsh_j1.jsonl").write_text("".join(json.dumps({"round": r}) + "\n" for r in (0, 1, 2)))
    with pytest.raises(RuntimeError, match="attempts from round 2"):
        mod.main(["--root", str(world.root), "--allow-dirty"])                     # the attempts file is tracked: the tree is dirty now
    (world.root / "compress" / "attempts" / "lsh_j1.jsonl").write_text('{"round": 1}\n')
    world.ents.append(_entry("r02-F1-001", 2, "F1", "p", "11" * 32, (850, 5, 5, 42), 850))      # an entry of a later round in the archive
    with pytest.raises(RuntimeError, match="later than the last round 1"):
        mod.main(["--root", str(world.root), "--allow-dirty"])
    world.ents.pop()
    world.ents.append(_entry("r01-F3-001", 1, "F3", "p", "22" * 32, (850, 5, 5, 42), 850))      # a round-1 entry no round file lists
    with pytest.raises(RuntimeError, match="differ from the round files"):
        mod.main(["--root", str(world.root), "--allow-dirty"])
    assert not _out(world).exists()
