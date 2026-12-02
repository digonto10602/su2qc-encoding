"""Unit tests of su2plaq.j1.compress.loop (prompts/501 steps 13.4-13.7): stop rule, entry stamps, seeds and program source, briefs, CLI.

Small inputs only (class factors, the electric layer, synthetic round files); no test evaluates the whole step."""
import hashlib
import json

import pytest

from su2plaq.j1 import exact
from su2plaq.j1 import spinnet_circuits as SC
from su2plaq.j1.compress import evaluate as JE
from su2plaq.j1.compress import loop as L
from su2plaq.j1.compress import registry
from su2plaq.j1.compress import spec as JS

ENC = "spinnet_j1"
BASE = {"cx": 40000, "t_sum": 1_000_000, "rho": 0, "qubits": 61, "n_rot": 159, "t_fixed": 50000}
BAND = L.N_ANGLE_PAIRS * L.T_NOISE_PER_ROTATION * BASE["n_rot"]


def _w(**kw):
    return {**BASE, **kw}


# ------------------------------------------------------------------------------------------------ improves / stop_key
@pytest.mark.parametrize("new,old,expected", [
    (_w(), None, True),
    (None, _w(), False),
    (None, None, False),
    (_w(), _w(), False),
    (_w(cx=39999), _w(), True),
    (_w(cx=40001, t_sum=1), _w(), False),
    (_w(t_sum=1_000_000 - BAND), _w(), False),                  # in the band: tie, equal rho and qubits
    (_w(t_sum=1_000_000 - BAND - 1), _w(), True),               # just outside
    (_w(t_sum=1_000_000 + BAND), _w(), False),                  # a tie is not a gain even when T is larger ...
    (_w(t_sum=1_000_000 + BAND, qubits=60), _w(), True),        # ... unless the tie-break (rho, qubits) improves
    (_w(t_sum=1_000_000 - BAND, rho=1), _w(), False),
    (_w(t_sum=1_000_000 + 7, rho=0), _w(rho=1), True),
    (_w(t_sum=1_000_000 - BAND - 1, rho=1), _w(rho=0), True),   # outside the band plain lexicographic order wins over rho
    (_w(t_sum=999_999, n_rot=158), _w(), True),                 # different rotation count: no band
    (_w(t_sum=1_000_001, n_rot=158), _w(), False),
    (_w(t_sum=999_000, t_fixed=49_000), _w(), True),
    (_w(t_sum=1_000_001, t_fixed=49_000), _w(), False),
])
def test_improves_table(new, old, expected):
    assert L.improves(new, old) is expected


def test_stop_key_is_cx_t_rho_qubits():
    assert L.stop_key(BASE) == (40000, 1_000_000, 0, 61)
    assert L.stop_key({**BASE, "cx": "7", "t_sum": 3.0}) == (7, 3, 0, 61)


# ------------------------------------------------------------------------------------------------ stop state
def _fake_rounds(tmp_path, monkeypatch, records, sessions=()):
    """Round files 0..n-1 (empty), headline records per round, optional attempts log (round, family) and ideation file."""
    rdir = tmp_path / "results" / "compress" / ENC
    rdir.mkdir(parents=True)
    for r in range(len(records)):
        (rdir / f"round-{r:03d}.json").write_text("{}")
    it = iter(records)
    cur = {}

    def fake_headline(kind, root=None, refresh=False, encoding=ENC):
        cur["n"] = cur.get("n", -1) + 1
        cur["rec"] = next(it)
        rk = (cur["rec"]["cx"], cur["rec"]["t_sum"], cur["rec"]["rho"], 0, cur["rec"]["qubits"])
        return {"id": cur["rec"]["id"], "robust_key": rk, "ranking": [{"id": cur["rec"]["id"], "robust_key": rk, "round": cur["n"]}]}

    monkeypatch.setattr(L, "headline", fake_headline)
    monkeypatch.setattr(L, "stop_record", lambda entry_id, root=None: dict(cur["rec"]))
    if sessions:
        att = tmp_path / "compress" / "attempts"
        att.mkdir(parents=True)
        (att / f"{ENC}.jsonl").write_text("".join(json.dumps({"round": r, "family": f}) + "\n" for r, f in sessions))


def _rec(i, **kw):
    return {"id": f"e{i}", **_w(), **kw}


def test_stop_state_no_gain_streak(tmp_path, monkeypatch):
    recs = [_rec(0), _rec(1, cx=39000), _rec(2, cx=39000), _rec(3, cx=39000), _rec(4, cx=39000)]
    _fake_rounds(tmp_path, monkeypatch, recs)
    st = L.stop_state(tmp_path)
    assert [x["improved"] for x in st["rounds"]] == [True, True, False, False, False]
    assert (st["streak"], st["stop"], st["reason"], st["sessions"]) == (3, True, "no_gain", 0) and 0.67 <= st["split_error_nominal"] <= 0.68
    assert json.loads((tmp_path / "results" / "compress" / ENC / "stop.json").read_text())["reason"] == "no_gain"


def test_stop_state_incremental_and_running(tmp_path, monkeypatch):
    _fake_rounds(tmp_path, monkeypatch, [_rec(0), _rec(1)])
    st = L.stop_state(tmp_path)
    assert [x["improved"] for x in st["rounds"]] == [True, False] and st["streak"] == 1 and not st["stop"] and st["reason"] is None
    assert L.stop_state(tmp_path)["rounds"] == st["rounds"]          # rounds already recorded are not recomputed


def test_stop_state_max_rounds_and_sessions(tmp_path, monkeypatch):
    recs = [_rec(r, cx=40000 - 100 * r) for r in range(L.STOP_MAX_ROUNDS + 1)]
    _fake_rounds(tmp_path, monkeypatch, recs)
    st = L.stop_state(tmp_path)
    assert st["stop"] and st["reason"] == "max_rounds" and st["streak"] == 0
    root2 = tmp_path / "b"
    sess = [(1 + k // 4, f"F{k % 4}") for k in range(L.STOP_MAX_SESSIONS - 1)] + [(1, "F0")]      # a repeated (round, family) counts once
    _fake_rounds(root2, monkeypatch, [_rec(0), _rec(1, cx=39000)], sessions=sess)
    (root2 / "compress" / "ideation").mkdir(parents=True)
    (root2 / "compress" / "ideation" / f"{ENC}.md").write_text("ideas")
    st = L.stop_state(root2)
    assert st["sessions"] == L.STOP_MAX_SESSIONS and st["stop"] and st["reason"] == "max_sessions"


# ------------------------------------------------------------------------------------------------ seeds, polish, program source
def test_general_program_is_written_once(tmp_path):
    f = L.general_program_path(tmp_path)
    assert f == tmp_path / "compress" / "programs" / ENC / "seed" / "000-general.py"
    assert f.read_text() == L.seeds.GENERAL_PROGRAM and JE.scan_source(f.read_text())["family"] == "seed"
    f.write_text(f.read_text() + "# touched\n")
    assert L.general_program_path(tmp_path).read_text().endswith("# touched\n")


def _gates(qc):
    return [(i.operation.name, tuple(round(float(x), 12) for x in i.operation.params), tuple(qc.find_bit(q).index for q in i.qubits)) for i in qc.data]


def test_program_source_round_trip_on_a_class_circuit():
    sp = JS.default_spec(ENC, "class", 0)
    fn = lambda s: SC.build_class(exact.CLASS_ORDER[0], s.beta, with_outer=True)
    src = L.program_source(fn, sp, summary="class 0 gate list.", family="seedtest", parent=None)
    hdr = JE.scan_source(src)
    assert hdr["family"] == "seedtest" and hdr["parent"] is None and hdr["summary"] == "class 0 gate list."
    ns = {}
    exec(compile(src, "<program>", "exec"), ns)
    for a, b in ((0.37, 0.61), (0.91, 0.23), (1.3, 0.4)):
        s2 = sp.with_angles(a, b)
        assert _gates(ns["build"](s2).circuit()) == _gates(fn(s2))


def test_program_source_rejects_angle_dependent_skeleton_and_constants():
    sp = JS.default_spec(ENC, "UE")

    def skel(s):
        qc = SC.build_UE(s.alpha, with_outer=True)
        if s.alpha > 0.5:
            qc.x(0)
        return qc

    with pytest.raises(ValueError):
        L.program_source(skel, sp, summary="x")

    def const(s):
        qc = SC.build_UE(s.alpha, with_outer=True)
        qc.p(0.3, 0)
        return qc

    with pytest.raises(ValueError):
        L.program_source(const, sp, summary="x")


def test_polished_never_adds_gates_and_logs_counts():
    sp = JS.default_spec(ENC, "class", 3)
    qc0 = L.general_circuit(sp)
    qc1, log = L.polished(sp)
    assert qc1.num_qubits == qc0.num_qubits and len(qc1.data) <= len(qc0.data) and len(log) == 2 and "cancel" in log[0] and "merge" in log[1]
    n = lambda qc: sum(1 for i in qc.data if i.operation.name == "cx")
    assert n(qc1) <= n(qc0)


def test_seed_candidates_in_a_fresh_root_writes_both_programs(tmp_path, monkeypatch):
    calls = []

    def fake_source(fn, sp, *, summary, family="seed", parent=None):
        calls.append(summary)
        return '"""SUMMARY: stub\n\n"""\nFAMILY = "seed"\nPARENT = None\n\ndef build(spec):\n    return None\n'

    monkeypatch.setattr(L, "program_source", fake_source)
    sp = JS.default_spec(ENC, "step")
    out = L.seed_candidates(sp, tmp_path)
    assert [x[0] for x in out] == list(L.SEED_LABELS)
    assert out[0][1] == tmp_path / "compress" / "programs" / ENC / "seed" / "000-general.py" and out[1][1].name == "010-general_polish.py"
    assert all(p.exists() for _, p in out) and len(calls) == 1
    L.seed_candidates(sp, tmp_path)
    assert len(calls) == 1                                           # written once


def test_general_circuit_kinds_match_production():
    for kind in ("UE", "UB", "step", "class"):
        sp = JS.default_spec(ENC, kind, 5 if kind == "class" else None)
        qc = L.general_circuit(sp)
        assert [r.name for r in qc.qregs][:2] == ["d", "o"]
    assert len(L.general_circuit(JS.default_spec(ENC, "UE")).data) == 8


# ------------------------------------------------------------------------------------------------ entries
def test_entry_for_stamps_hashes_and_lean(tmp_path):
    sp = JS.default_spec(ENC, "UE")
    alts = [SC.build_UE(a, with_outer=True) for a, _ in sp.alt_angles]
    r = JE.evaluate_circuit(SC.build_UE(sp.alpha, with_outer=True), sp, "full", alt_circuits=alts, program_sha256="ab" * 32, summary="s")
    assert r.valid
    e = L.entry_for(r, program_path="compress/programs/x.py", family="F", round=3, parent=None)
    h = registry.code_hash(ENC)
    assert e.evaluator_sha256 == h == e.encoding_sha256 and e.lean["status"] == "n_a" and e.round == 3 and e.family == "F"
    assert tuple(e.key) == (e.metrics_raw["cx"], e.metrics_raw["t_eps"], e.metrics_raw["depth_ct"], e.metrics_raw["qubits"])


def test_invalid_metrics_is_not_valid(monkeypatch):
    """A circuit whose cost cannot be computed (lowering raises ValueError) is rejected with reason 'metrics', not archived as valid."""
    import su2plaq.compress.metrics as M

    def boom(qc, spec, measured=False):
        raise ValueError("cannot lower")

    monkeypatch.setattr(M, "metrics", boom)
    sp = JS.default_spec(ENC, "UE")
    r = JE.evaluate_circuit(SC.build_UE(sp.alpha, with_outer=True), sp, "trial")
    assert not r.valid and r.reason == "metrics" and "cannot lower" in r.message and r.metrics is None and r.verdict.ok


# ------------------------------------------------------------------------------------------------ files and CLI
def test_headline_and_robust_metrics_refuse_class_kind(tmp_path):
    with pytest.raises(ValueError):
        L.robust_metrics("class", tmp_path / "none.py", root=tmp_path)


def test_cli_files_and_stop_state(tmp_path, capsys):
    assert L.main(["ideation", "--root", str(tmp_path)]) == 0 and (tmp_path / "compress" / "briefs" / ENC / "ideation.md").exists()
    assert L.main(["structure", "--root", str(tmp_path)]) == 0 and (tmp_path / "compress" / "specs" / f"{ENC}-structure.json").exists()
    assert L.main(["brief", "--round", "1", "--family", "F1", "--root", str(tmp_path)]) == 0
    text = (tmp_path / "compress" / "briefs" / ENC / "round-001-F1.md").read_text()
    assert "fresh program for this family" in text and "(none yet)" in text and "001-<slug>.py" in text
    capsys.readouterr()
    assert L.main(["stop-state", "--root", str(tmp_path)]) == 0
    st = json.loads(capsys.readouterr().out)
    assert st["rounds"] == [] and st["stop"] is False and st["sessions"] == 0          # the brief is not a session; the proposer writes the ideation file


# ------------------------------------------------------------------------------------------------ chunked builds, resume
def test_build_chunked_splits_keeps_order_and_budget(monkeypatch):
    calls = []

    def fake(source, specs, timeout):
        calls.append((len(specs), timeout))
        return [s.alpha for s in specs], [[] for _ in specs]

    monkeypatch.setattr(JE, "build_circuits", fake)
    specs = [JS.default_spec(ENC, "UE").with_angles(0.1 * k, 0.5) for k in range(21)]
    out = L.build_chunked(b"src", specs)
    assert out == [s.alpha for s in specs] and [n for n, _ in calls] == [3] * 7
    assert {t for _, t in calls} == {JE.BUILD_TIMEOUT_S}                     # the per-call budget is the unchanged build rule
    calls.clear()
    assert L.build_chunked(b"src", specs[:7], chunk=1) == [s.alpha for s in specs[:7]] and len(calls) == 7
    assert L.build_chunked(b"src", []) == []


def test_build_chunked_timeout_names_the_chunk(monkeypatch):
    import subprocess

    def slow(source, specs, timeout):
        raise subprocess.TimeoutExpired("w", timeout)

    monkeypatch.setattr(JE, "build_circuits", slow)
    specs = [JS.default_spec(ENC, "UE")] * 4
    with pytest.raises(RuntimeError, match=r"specs 0\.\.2 exceeded the build budget of 120 s"):
        L.build_chunked(b"src", specs)


def test_robust_metrics_builds_21_circuits_in_chunks(tmp_path, monkeypatch):
    sizes = []

    def fake(source, specs, timeout):
        sizes.append(len(specs))
        return [SC.build_UE(s.alpha, with_outer=True) for s in specs], [[] for _ in specs]

    monkeypatch.setattr(JE, "build_circuits", fake)
    f = tmp_path / "p.py"
    f.write_text("# program text is irrelevant here: the builds are faked\n")
    r = L.robust_metrics("UE", f, root=tmp_path)
    assert sizes == [3] * 7 and len(r["t_eps"]) == 20 and r["skeleton_equal"] and r["angle_linear"] and r["robust_key"][2] == 0
    assert r["program_sha256"] == hashlib.sha256(f.read_bytes()).hexdigest()


def test_run_round_resume_keeps_the_round_file_and_finishes_the_state(tmp_path, monkeypatch):
    rdir = tmp_path / "results" / "compress" / ENC
    rdir.mkdir(parents=True)
    old = {"round": 2, "n_valid": 3, "n_invalid": 0, "best_key": [1, 2, 3, 4], "entries": ["a", "b", "c"], "candidates": [{"label": "x"}] * 3}
    (rdir / "round-002.json").write_text(json.dumps(old))
    seen = []
    monkeypatch.setattr(L, "stop_state", lambda root=None: seen.append(root))
    info = L.run_round(2, root=tmp_path)
    assert info == {k: old[k] for k in ("round", "n_valid", "n_invalid", "best_key", "entries")} and seen == [tmp_path]
    assert json.loads((rdir / "round-002.json").read_text()) == old                 # not overwritten by an empty round
    L.run_round(3, root=tmp_path)                                                   # a new number writes its own (empty) round file
    assert json.loads((rdir / "round-003.json").read_text())["candidates"] == [] and len(seen) == 2


def test_stop_state_resume_uses_only_entries_up_to_the_round(tmp_path, monkeypatch):
    rdir = tmp_path / "results" / "compress" / ENC
    rdir.mkdir(parents=True)
    for r in (0, 1):
        (rdir / f"round-{r:03d}.json").write_text("{}")
    rows = [{"id": "late", "robust_key": (30000, 1, 0, 0, 61), "round": 1}, {"id": "early", "robust_key": (40000, 1, 0, 0, 61), "round": 0}]
    recs = {"late": _rec(1, id="late", cx=30000), "early": _rec(0, id="early")}
    monkeypatch.setattr(L, "headline", lambda *a, **k: {"id": "late", "robust_key": rows[0]["robust_key"], "ranking": rows})
    monkeypatch.setattr(L, "stop_record", lambda entry_id, root=None: dict(recs[entry_id]))
    st = L.stop_state(tmp_path)
    assert [x["headline_id"] for x in st["rounds"]] == ["early", "late"] and [x["improved"] for x in st["rounds"]] == [True, True]
