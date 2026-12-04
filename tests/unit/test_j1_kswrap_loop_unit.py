"""Unit tests of su2plaq.j1.kswrap.loop and render (prompts/505 step 17.6): seed program, rounds in a TEMPORARY root with the stand-in core
(the general M13 spin-network program; kind UE as the test hook, a tiny native program standing in for the seed text so that no test simulates
the 3 000-CX wrap), stop rule, headline, robust record, briefs, CLI.

Nothing here writes into the real compress/ or results/: every function that writes gets `root=tmp_path` (the CLI `--root`); a test checks that
the real pin file is untouched."""
import hashlib
import json
import pathlib

import pytest

from su2plaq.compress import archive as A
from su2plaq.compress import provenance as P
from su2plaq.compress import robust as RB
from su2plaq.compress import synth
from su2plaq.j1.compress.seeds import GENERAL_PROGRAM
from su2plaq.j1.kswrap import core as KC
from su2plaq.j1.kswrap import loop as L
from su2plaq.j1.kswrap import oracle as KO
from su2plaq.j1.kswrap import registry as KR
from su2plaq.j1.kswrap import render as KRD

ENC = "kslink_j1"
BASE = {"cx": 2756, "t_sum": 478240, "rho": 0, "qubits": 46, "n_rot": 337, "t_fixed": 2730}
REAL_PIN = P.ROOT / KC.PIN_FILE
NATIVE = '''"""SUMMARY: {s}

"""
FAMILY = "{fam}"
PARENT = {parent}

from su2plaq.j1.kswrap.builder import Builder


def build(spec):
    b = Builder(spec)
    for l in range(4):
        b.p(-0.75 * spec.alpha, 3 * l)
        b.p(-1.25 * spec.alpha, 12 + 3 * l)
{extra}    return b
'''


def _native(s="native electric layer.", fam="seed", parent="None", extra=""):
    return NATIVE.format(s=s, fam=fam, parent=parent, extra=extra)


def _sha(text) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _w(**kw):
    return {**BASE, **kw}


def _root_with_core(tmp_path, text=GENERAL_PROGRAM):
    """A project root holding the stand-in core program and a pin file for it (robust key CX 812 = a made-up number, only the text is checked)."""
    f = tmp_path / "compress" / "programs" / "spinnet_j1" / "seed" / "000-general.py"
    f.parent.mkdir(parents=True)
    f.write_text(text)
    pin = {"encoding": ENC, "core_encoding": "spinnet_j1", "m13_tag": "milestone-13", "entry_id": "r00-seed-000", "robust_key": [812, 1, 0, 1, 1],
           "program_path": "compress/programs/spinnet_j1/seed/000-general.py", "program_sha256": _sha(text)}
    (tmp_path / "compress" / "specs").mkdir(parents=True)
    (tmp_path / "compress" / "specs" / "kslink_j1-core.json").write_text(json.dumps(pin))
    return f


@pytest.fixture(autouse=True)
def _real_pin_untouched():
    before = REAL_PIN.exists() and REAL_PIN.read_bytes()
    yield
    assert (REAL_PIN.exists() and REAL_PIN.read_bytes()) == before, "a test wrote the real KS-link pin file"


# ------------------------------------------------------------------------------------------------ constants, improves, summary
def test_constants_and_summary_numbers():
    assert (L.STOP_MAX_ROUNDS, L.STOP_NO_GAIN_ROUNDS, L.STOP_MAX_SESSIONS) == (4, 2, 10) and L.SEED_FAMILY == "seed" and L.SEED_LABELS == ("wrap-general",)
    assert L.BASIS_CHANGE_CX == 972 and L.stop_key(_w()) == (2756, 478240, 0, 46)
    s = L.summary_numbers(812, 2756, 2756)
    assert s == {"core_cx": 812, "wrapped_cx": 2756, "headline_cx": 2756, "native_gain_cx": 0, "overhead_cx": 1944}


@pytest.mark.parametrize("new,old,expected", [
    (_w(), None, True), (None, _w(), False), (None, None, False), (_w(), _w(), False),
    (_w(cx=2755, t_sum=10 ** 7), _w(), True),
    (_w(t_sum=BASE["t_sum"] - 20 * 337), _w(), False), (_w(t_sum=BASE["t_sum"] - 20 * 337 - 1), _w(), True),
    (_w(t_sum=BASE["t_sum"] + 5, qubits=45), _w(), True), (_w(rho=1), _w(), False),
    (_w(t_fixed=2700, t_sum=BASE["t_sum"] - 1), _w(), True), (_w(n_rot=336, t_sum=BASE["t_sum"] - 1), _w(), True),
])
def test_improves_table(new, old, expected):
    assert L.improves(new, old) is expected


# ------------------------------------------------------------------------------------------------ the seed program
def test_seed_program_is_the_reference_basis_change_core_inverse():
    from su2plaq.j1 import kslink_circuits as kc

    ns = {}
    exec(compile(L.SEED_PROGRAM, "seed", "exec"), ns)                                # the program text itself, not a copy of its gate list
    assert ns["FAMILY"] == "seed" and ns["PARENT"] is None
    ref = KO.reference_basis_change()
    ops = [tuple(op) for op in ref["ops"]]
    assert ops == [tuple(op) for op in kc.basis_change_ops(False)]
    inv = [tuple(op) for op in kc.basis_change_ops(True)]
    assert [tuple(op) for op in ns["inverse"](ops)] == inv                           # the program's inverse is the production inverse
    assert ns["inverse"](ns["inverse"](ops)) == ops


def test_seed_program_path_is_written_once_and_immutable(tmp_path):
    f = L.seed_program_path(tmp_path)
    assert f == tmp_path / "compress" / "programs" / ENC / "seed" / "000-wrap-general.py" and f.read_text() == L.SEED_PROGRAM
    assert L.seed_program_path(tmp_path) == f
    f.write_text(f.read_text() + "# changed\n")
    with pytest.raises(RuntimeError, match="immutable"):
        L.seed_program_path(tmp_path)


def test_core_file_pin_and_override(tmp_path):
    with pytest.raises(FileNotFoundError, match="missing"):
        L.core_file(tmp_path)
    f = _root_with_core(tmp_path)
    assert L.core_file(tmp_path) == f and L.spec("UE", None, tmp_path).core_sha256 == _sha(GENERAL_PROGRAM)
    other = tmp_path / "x.py"
    other.write_text("x")
    assert L.core_file(tmp_path, other) == other and L.spec("UE", None, tmp_path, other).core_sha256 == _sha("x")
    f.write_text("tampered")
    with pytest.raises(ValueError, match="sha256"):
        L.core_file(tmp_path)
    assert KC.pinned(tmp_path)["entry_id"] == "r00-seed-000"


# ------------------------------------------------------------------------------------------------ rounds with the stand-in core (kind UE)
def test_seed_round_then_proposal_rounds_in_a_temporary_root(tmp_path, monkeypatch):
    core = _root_with_core(tmp_path)
    seed_text = _native("native electric layer (stands in for the seed text in this test).")
    monkeypatch.setattr(L, "SEED_PROGRAM", seed_text)
    # the stop state needs robust keys of the step; here it comes from fakes, the round machinery itself is real
    monkeypatch.setattr(L, "KIND", "UE")
    monkeypatch.setattr(L, "headline", lambda root=None, refresh=False, core=None, kind="UE": {
        "id": "r00-seed-000", "robust_key": (1, 1, 0, 1, 1), "ranking": [{"id": "r00-seed-000", "robust_key": (1, 1, 0, 1, 1), "round": 0}]})
    monkeypatch.setattr(L, "stop_record", lambda entry_id, root=None, core=None: {"id": entry_id, **_w()})
    info = L.seed_round(tmp_path, core=core, kind="UE")
    assert info["round"] == 0 and info["entries"] == ["r00-seed-000"] and info["n_valid"] == 1 and info["n_invalid"] == 0
    seed = tmp_path / "compress" / "programs" / ENC / "seed" / "000-wrap-general.py"
    assert seed.read_text() == seed_text
    rd = tmp_path / "results" / "compress" / ENC
    rec = json.loads((rd / "round-000.json").read_text())
    assert rec["encoding"] == ENC and rec["kind"] == "UE" and rec["core_sha256"] == _sha(GENERAL_PROGRAM) and 0.67 <= rec["split_error"]["value"] <= 0.68
    assert rec["evaluator_sha256"] == KR.code_hash(ENC) and rec["candidates"][0]["valid"] and rec["candidates"][0]["metrics"]["core_calls"] == 0
    assert rec["candidates"][0]["verdict"]["method"] == "direct" and rec["candidates"][0]["verdict"]["n_inputs"] == 38416
    arch = A.Archive.load(ENC, root=tmp_path, n_alt=2, strict=True)
    (e,) = arch.entries()
    assert (e.id, e.family, e.parent, e.valid) == ("r00-seed-000", "seed", None, True) and e.lean["status"] == "n_a"
    assert e.evaluator_sha256 == e.encoding_sha256 == KR.code_hash(ENC) and e.program_path == f"compress/programs/{ENC}/seed/000-wrap-general.py"
    assert e.spec_sha256 == L.spec("UE", None, tmp_path, core).sha256() and (rd / "feedback" / "r00-seed-000.json").exists()
    assert json.loads((rd / "stop.json").read_text())["rounds"][0]["round"] == 0
    # round 1: one new program of family F1; round 2 finds nothing new to evaluate (an identical program is skipped as seen)
    f1 = tmp_path / "compress" / "programs" / ENC / "F1" / "001-copy.py"
    f1.parent.mkdir(parents=True)
    f1.write_text(_native("another native layer.", "F1"))
    info1 = L.run_round(1, root=tmp_path, core=core, kind="UE")
    assert info1["entries"] == ["r01-F1-001"] and info1["n_valid"] == 1
    n_attempts = len((tmp_path / "compress" / "attempts" / f"{ENC}.jsonl").read_text().splitlines())
    info2 = L.run_round(2, root=tmp_path, core=core, kind="UE")
    assert info2["entries"] == [] and info2["n_valid"] == 0 and len((tmp_path / "compress" / "attempts" / f"{ENC}.jsonl").read_text().splitlines()) == n_attempts == 2
    dup = f1.parent / "002-dup.py"                                                   # same bytes as an archived program: seen, not evaluated again
    dup.write_text(f1.read_text())
    assert L.run_round(3, root=tmp_path, core=core, kind="UE")["entries"] == []
    # a program whose PARENT is not an entry of an earlier round is refused without evaluation
    f2 = f1.parent / "003-orphan.py"
    f2.write_text(_native("orphan.", "F1", parent='"r09-F1-001"'))
    info3 = L.run_round(4, root=tmp_path, core=core, kind="UE")
    assert info3["n_valid"] == 0 and info3["n_invalid"] == 1
    assert json.loads((rd / "round-004.json").read_text())["invalid"][0]["reason"] == "parent_unknown"


def test_dry_run_writes_nothing(tmp_path, monkeypatch):
    core = _root_with_core(tmp_path)
    monkeypatch.setattr(L, "SEED_PROGRAM", _native())
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    info = L.seed_round(tmp_path, dry_run=True, core=core, kind="UE")
    assert info["dry_run"] and info["n_valid"] == 1 and info["candidates"][0]["metrics"]["n_rot"] == 8
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*")) == before


# ------------------------------------------------------------------------------------------------ robust record
def test_robust_record_has_the_three_angle_rule_fields(tmp_path):
    core = _root_with_core(tmp_path)
    prog = tmp_path / "compress" / "programs" / ENC / "F1" / "001-const.py"
    prog.parent.mkdir(parents=True)
    # one extra rotation with a CONSTANT angle (like the Clebsch-Gordan angle): linear-or-constant holds, the generic linear rule would not
    prog.write_text(_native("native layer with one constant rotation.", "F1", extra="    b.rz(0.3, 0)\n"))
    rec = L.robust_metrics(prog, tmp_path, core, "UE")
    assert rec["angle_rule"] == "linear_or_constant" and rec["angle_linear_or_constant"] is True and rec["n_const"] == 1
    assert rec["skeleton_equal"] and len(rec["t_eps"]) == 20 and rec["t_sum"] == sum(rec["t_eps"]) and rec["core_calls"] == 0
    assert rec["robust_key"] == (0, rec["t_sum"], 0, rec["depth_sum"], 24) and rec["n_rot"] == 9
    with pytest.raises(ValueError, match="step, UB, UE"):
        L.robust_metrics(prog, tmp_path, core, "class")


# ------------------------------------------------------------------------------------------------ synthetic archives: headline, briefs
def _entry(eid, family, rnd, cx, t, path, text, parent=None):
    m = {"cx": cx, "t_eps": t, "depth_ct": 10, "qubits": 40}
    v = {"ok": True, "certified": True, "total_error": 1e-12}
    return A.Entry(id=eid, program_path=path, program_sha256=_sha(text), parent=parent, family=family, round=rnd, valid=True, reason="ok",
                   key=tuple(synth.key(m)), cell=tuple(synth.cell(m, 8)), metrics_raw=m, metrics_polished=None, verdict_nominal=v, verdicts_alt=[v, v],
                   skeleton_equal=True, discoveries=[], summary=f"summary of {eid}", evaluator_sha256=KR.code_hash(ENC), spec_sha256="s", git_commit="abc1234",
                   versions={}, seeds={}, machine="m", wall_s=1.0, written_utc="2026-12-03T00:00:00Z", encoding_sha256=KR.code_hash(ENC), lean=dict(L.LEAN_NA))


def _archive(tmp_path, rows):
    arch = A.Archive(ENC, root=tmp_path, n_alt=2, strict=True)
    for eid, fam, rnd, cx, t in rows:
        path = f"compress/programs/{ENC}/{fam}/{eid[-3:]}-{'wrap-general' if fam == 'seed' else 'p'}.py"
        f = tmp_path / path
        f.parent.mkdir(parents=True, exist_ok=True)
        text = f'"""SUMMARY: {eid}\n"""\n'
        f.write_text(text)
        assert arch.insert(_entry(eid, fam, rnd, cx, t, path, text))
    arch.save()
    return arch


def _fake_robust(table, calls):
    def fake(program_path, root=None, core=None, kind="step"):
        sha = hashlib.sha256(pathlib.Path(program_path).read_bytes()).hexdigest()
        cx, tsum, rho, dsum, q = table[pathlib.Path(program_path).name[:3]]
        calls.append(sha)
        return {"program_sha256": sha, "angle_set_sha256": RB.angle_set_sha256(), "skeleton_equal": True, "t_eps": [tsum // 20] * 20, "depth_ct": [dsum // 20] * 20,
                "t_sum": tsum, "depth_sum": dsum, "t_mean": tsum / 20, "cx": cx, "qubits": q, "n_rot": 5, "t_fixed": 7, "angle_rule": "linear_or_constant",
                "angle_linear_or_constant": rho == 0, "n_const": 16, "export_status": "ok", "core_calls": 1,
                "robust_key": None if tsum < 0 else (cx, tsum, rho, dsum, q)}
    return fake


def test_headline_is_the_smallest_robust_key_and_the_cache_is_keyed_by_core(tmp_path, monkeypatch):
    core = _root_with_core(tmp_path)
    # archive order by the nominal key differs from the robust order: e2 has the best nominal T but the worse robust sum
    _archive(tmp_path, [("r00-seed-000", "seed", 0, 2756, 23912), ("r01-F1-001", "F1", 1, 2500, 21000), ("r01-F2-002", "F2", 1, 2500, 20000),
                        ("r02-F1-003", "F1", 2, 2400, 30000)])
    table = {"000": (2756, 477_000, 0, 100, 46), "001": (2500, 420_000, 0, 100, 46), "002": (2500, 430_000, 0, 100, 46), "003": (2400, 440_000, 1, 100, 46)}
    calls = []
    monkeypatch.setattr(L, "robust_metrics", _fake_robust(table, calls))
    h = L.headline(tmp_path, core=core, kind="UE")
    assert h["id"] == "r02-F1-003" and h["robust_key"] == (2400, 440_000, 1, 100, 46) and h["archive_best"] == "r02-F1-003"
    assert [r["id"] for r in h["ranking"]] == ["r02-F1-003", "r01-F1-001", "r01-F2-002", "r00-seed-000"] and 0.67 <= h["split_error_nominal"] <= 0.68
    assert h["ranking"][0]["angle_linear_or_constant"] is False and h["ranking"][1]["n_const"] == 16
    cache = json.loads((tmp_path / "results" / "compress" / ENC / "robust-UE.json").read_text())
    assert cache["evaluator_sha256"] == KR.code_hash(ENC) == cache["encoding_sha256"] and cache["core_sha256"] == _sha(GENERAL_PROGRAM)
    assert set(cache["entries"]) == {r["id"] for r in h["ranking"]}
    n = len(calls)
    assert L.headline(tmp_path, core=core, kind="UE")["id"] == "r02-F1-003" and len(calls) == n               # served from the cache
    other = tmp_path / "other-core.py"
    other.write_text("another core")
    assert L.headline(tmp_path, core=other, kind="UE")["id"] == "r02-F1-003" and len(calls) == 2 * n            # another core: no cache
    assert L.headline(tmp_path, core=core, kind="UE", refresh=True)["id"] == "r02-F1-003" and len(calls) == 3 * n


def test_headline_marks_unrankable(tmp_path, monkeypatch):
    core = _root_with_core(tmp_path)
    _archive(tmp_path, [("r00-seed-000", "seed", 0, 2756, 23912), ("r01-F1-001", "F1", 1, 2500, 21000)])
    monkeypatch.setattr(L, "robust_metrics", _fake_robust({"000": (2756, 477_000, 0, 100, 46), "001": (2500, -1, 0, 100, 46)}, []))
    h = L.headline(tmp_path, core=core, kind="UE")
    assert h["id"] == "r00-seed-000" and h["unrankable"] == ["r01-F1-001"]


def _fake_rounds(tmp_path, monkeypatch, records, sessions=()):
    rdir = tmp_path / "results" / "compress" / ENC
    rdir.mkdir(parents=True)
    for r in range(len(records)):
        (rdir / f"round-{r:03d}.json").write_text("{}")
    it, cur = iter(records), {}

    def fake_headline(root=None, refresh=False, core=None, kind="step"):
        cur["n"] = cur.get("n", -1) + 1
        cur["rec"] = next(it)
        rk = (cur["rec"]["cx"], cur["rec"]["t_sum"], cur["rec"]["rho"], 0, cur["rec"]["qubits"])
        return {"id": cur["rec"]["id"], "robust_key": rk, "ranking": [{"id": cur["rec"]["id"], "robust_key": rk, "round": cur["n"]}]}

    monkeypatch.setattr(L, "headline", fake_headline)
    monkeypatch.setattr(L, "stop_record", lambda entry_id, root=None, core=None: dict(cur["rec"]))
    if sessions:
        att = tmp_path / "compress" / "attempts"
        att.mkdir(parents=True)
        (att / f"{ENC}.jsonl").write_text("".join(json.dumps({"round": r, "family": f}) + "\n" for r, f in sessions))


def _rec(i, **kw):
    return {"id": f"e{i}", **_w(), **kw}


def test_stop_state_no_gain(tmp_path, monkeypatch):
    _fake_rounds(tmp_path, monkeypatch, [_rec(0), _rec(1, cx=2700), _rec(2, cx=2700), _rec(3, cx=2700)])
    st = L.stop_state(tmp_path)
    assert [x["improved"] for x in st["rounds"]] == [True, True, False, False]
    assert (st["streak"], st["stop"], st["reason"], st["sessions"]) == (2, True, "no_gain", 0) and 0.67 <= st["split_error_nominal"] <= 0.68
    assert json.loads((tmp_path / "results" / "compress" / ENC / "stop.json").read_text())["reason"] == "no_gain"


def test_stop_state_running_and_incremental(tmp_path, monkeypatch):
    _fake_rounds(tmp_path, monkeypatch, [_rec(0), _rec(1)])
    st = L.stop_state(tmp_path)
    assert [x["improved"] for x in st["rounds"]] == [True, False] and st["streak"] == 1 and not st["stop"] and st["reason"] is None
    assert L.stop_state(tmp_path)["rounds"] == st["rounds"]


def test_stop_state_max_rounds_and_max_sessions(tmp_path, monkeypatch):
    _fake_rounds(tmp_path, monkeypatch, [_rec(r, cx=2756 - 10 * r) for r in range(L.STOP_MAX_ROUNDS + 1)])
    st = L.stop_state(tmp_path)
    assert st["stop"] and st["reason"] == "max_rounds" and st["streak"] == 0
    root2 = tmp_path / "b"
    sess = [(1 + k // 3, f"F{k % 3}") for k in range(L.STOP_MAX_SESSIONS)] + [(1, "F0")]      # a repeated (round, family) counts once
    _fake_rounds(root2, monkeypatch, [_rec(0), _rec(1, cx=2700)], sessions=sess)
    st = L.stop_state(root2)
    assert st["sessions"] == L.STOP_MAX_SESSIONS and st["stop"] and st["reason"] == "max_sessions"
    _fake_rounds(tmp_path / "c", monkeypatch, [_rec(0), _rec(1, cx=2700)], sessions=sess[:-2])
    assert not L.stop_state(tmp_path / "c")["stop"]


def test_brief_has_register_rule_and_three_numbers(tmp_path):
    _root_with_core(tmp_path)
    _archive(tmp_path, [("r00-seed-000", "seed", 0, 2756, 23912), ("r01-F1-001", "F1", 1, 2400, 21000)])
    f = L.make_brief(2, "F2", tmp_path)
    assert f == tmp_path / "compress" / "briefs" / ENC / "round-002-F2.md"
    t = f.read_text()
    assert "none: write a fresh program" in t and "compress/programs/kslink_j1/F2/001-<slug>.py" in t and "`r01-F1-001`" in t
    assert "d[0..23]" in t and "corner0" in t and "link0" in t                            # the register description
    assert "ALLOWED" in t and "NOT ALLOWED" in t and "LINK spin" in t and "Schur" in t     # section 3.4 of the plan
    assert "Headline rule" in t and "linear in (alpha, beta) OR the same constant" in t and "Evaluation cost" in t
    assert "core 812, wrapped core = seed 2756, best archived 2400" in t and "native_gain_cx = 356, overhead_cx = 1588" in t
    assert (tmp_path / "compress" / "specs" / "kslink_j1-step.md").read_text().startswith("# Task specification: `kslink_j1` / `step`")
    t1 = L.make_brief(3, "F1", tmp_path).read_text()                                      # with a parent: the family best
    assert "## Parent\n- program: `compress/programs/kslink_j1/F1/001-p.py`" in t1
    (tmp_path / "compress" / "specs" / "kslink_j1-core.json").unlink()
    with pytest.raises(FileNotFoundError):
        L.make_brief(4, "F1", tmp_path)


def test_register_and_spec_text_numbers_come_from_the_code():
    sp = L.default_spec(ENC, "step", core_sha256="a" * 64)
    t = KRD.register_text(sp)
    rb = KO.reference_basis_change()
    assert str(list(rb["sn_wire"])) in t and f"{len(rb['ops'])} gates" in t and "972 CX" in t and "38416" in t and "link_states" in t
    assert str([list(w) for w in rb["kappa_wire"]]) in t
    s = KRD.spec_text(sp)
    assert "0.6748" in s and "(0.91, 0.23), (1.7, 1)" in s and "62 qubits" in s and "WHOLE step" in s and "T_{\\rm ref}" in s
    with pytest.raises(ValueError):
        KRD.register_text(type("S", (), {"encoding": "spinnet_j1"})())


def test_cli_pin_refuses_without_the_m13_tag_and_brief_and_candidate(tmp_path, capsys):
    # always with --root on a temporary directory: a bare `pin` would write the real pin file of the project
    with pytest.raises((RuntimeError, FileNotFoundError)):             # no git tag milestone-13 there
        L.main(["pin", "--root", str(tmp_path)])
    assert not (tmp_path / "compress" / "specs" / "kslink_j1-core.json").exists()
    core = _root_with_core(tmp_path)
    _archive(tmp_path, [("r00-seed-000", "seed", 0, 2756, 23912)])
    assert L.main(["brief", "1", "F1", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.strip().endswith("round-001-F1.md")
    prog = tmp_path / "native.py"
    prog.write_text(_native("native layer for the CLI test."))
    assert L.main(["candidate", str(prog), "--kind", "UE", "--trial", "--root", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("valid: ok") and "method direct" in out and "core calls 0" in out and "inputs 38416" in out
    assert core.exists()
