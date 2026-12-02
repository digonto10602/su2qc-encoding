"""M13-A1, K1, K2, K3, B1 — archive, robust key, headline, stop rule and briefs of the j_max = 1 loop (prompts/501 §5-§7,
steps 13.5-13.6; docs/METHODS.md §9, §12.4, §14.10; docs/METHODS-lsh.md L14 for the stop rule).

What a valid compression result is, independent of any particular gate count:
  * archive entry = the shared `compress.archive.Entry` with both hash stamps equal to the j_max = 1 code hash, the program
    file's sha256, the spec hash, three verdicts, measured metrics and the Lean field 'n_a';
  * archive key (CX, T_eps at the nominal pair, depth_CT, qubits);
  * HEADLINE = the valid entry with the smallest robust key (CX, sum of T_eps over the 20 locked angle pairs, rho,
    sum of depth_CT, qubits), rho = 0 when every rotation angle is c_alpha alpha + c_beta beta without a constant term;
    T-bar = that sum / 20 (prompts/008 §6; `compress.robust.ANGLE_SET`, seed 20261107);
  * the split error of the target, ||U_B - exp(-i beta H_B)||_2 = 0.675 at beta = 0.61, accompanies every round file and
    every headline (prompts/500 Q1).
The machinery is exercised here on the electric layer (kind 'UE', programs of tests/acceptance/m13/_progs.py) in a temporary
root: seconds per evaluation instead of a minute.  Peak RSS < 1 GB per process (measured 0.60 GB)."""
import hashlib
import json

import numpy as np
import pytest
from qiskit import QuantumCircuit

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m13 import _progs

ENC = "spinnet_j1"
HASH_AT_PLAN = "99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37"
ANGLE_SET_SEED, ANGLE_SET_N, ANGLE_RANGES = 20261107, 20, ((0.05, 2.0), (0.05, 1.2))


def _j1(mod):
    return api("su2plaq.j1.compress." + mod)


def _put(root, family, text, num=1):
    f = root / "compress" / "programs" / ENC / family / f"{num:03d}-test.py"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    return f


def _angle_set():
    rng = np.random.default_rng(ANGLE_SET_SEED)
    a = rng.uniform(*ANGLE_RANGES[0], ANGLE_SET_N)
    b = rng.uniform(*ANGLE_RANGES[1], ANGLE_SET_N)
    return [(float(x), float(y)) for x, y in zip(a, b)]


def _ue_circuit(alpha, offset=False):
    qc = QuantumCircuit(32)
    for l in range(4):
        for q, c in ((l, -0.75), (8 + l, -1.25)):
            if offset:
                qc.p(c * alpha - np.pi / 4, q)
                qc.t(q)
            else:
                qc.p(c * alpha, q)
    return qc


def test_M13_A1_K2_round_archive_and_headline(tmp_path):
    """One round (number 1, kind 'UE') over five programs in a temporary root: the linear one (T1), the constant-offset one
    (T2), the one with two wasted CX (T3), a wrong one (T5) and a correct one whose PARENT names no archive entry (T7).
    A1: three valid entries, two rejections recorded with their reasons (the orphan as 'parent_unknown', without an
        evaluation: PARENT must be None or an archive entry of an earlier round); every entry strict-loads and carries
        evaluator_sha256 = encoding_sha256 = `registry.code_hash('spinnet_j1')`, the sha256 of its (existing) program file,
        the spec hash, key = (CX, T_eps, depth_CT, qubits) of its measured metrics, two alternate verdicts, Lean 'n_a'; the
        archive best (archive key) has 0 CX; the round file carries the j_max = 1 hash, the unchanged shared hash, the split
        error of the target, the statement that no synthesised circuit was simulated with its bound N_rot * eps; feedback
        files, the attempts log and the evaluation cache exist; a second round finds nothing new.
    K2: `headline('UE')`: the ranking lists the three entries in ascending robust key, each key equal to a fresh
        `robust_metrics` of the program file; the headline is its first row and has 0 CX; rho = 0 for T1 and 1 for T2;
        T-bar = sum / 20; the split error accompanies the headline; the robust cache is keyed by the j_max = 1 hash."""
    L, reg, S = _j1("loop"), _j1("registry"), _j1("spec")
    A = api("su2plaq.compress.archive")
    files = {"T1": _put(tmp_path, "T1", _progs.UE_LINEAR), "T2": _put(tmp_path, "T2", _progs.UE_OFFSET),
             "T3": _put(tmp_path, "T3", _progs.UE_CX), "T5": _put(tmp_path, "T5", _progs.UE_WRONG),
             "T7": _put(tmp_path, "T7", _progs.UE_ORPHAN)}
    info = L.run_round(1, root=tmp_path, proposals=[str(f) for f in files.values()], kind="UE")
    assert (info["round"], info["n_valid"], info["n_invalid"]) == (1, 3, 2) and len(info["entries"]) == 3
    sp = S.default_spec(ENC, "UE")
    h = reg.code_hash(ENC)
    arch = A.Archive.load(ENC, root=tmp_path, n_alt=2, strict=True)
    entries = {e.family: e for e in arch.entries()}
    assert arch.rejected == [] and set(entries) == {"T1", "T2", "T3"} and sorted(e.id for e in entries.values()) == sorted(info["entries"])
    for fam, e in entries.items():
        assert e.valid and e.reason == "ok" and e.round == 1 and e.mode == "full" and e.skeleton_equal and len(e.verdicts_alt) == 2
        assert e.evaluator_sha256 == h == e.encoding_sha256 and e.spec_sha256 == sp.sha256()
        assert (tmp_path / e.program_path) == files[fam] and e.program_sha256 == hashlib.sha256(files[fam].read_bytes()).hexdigest()
        m = e.metrics_raw
        assert m["measured"] and tuple(e.key) == (m["cx"], m["t_eps"], m["depth_ct"], m["qubits"]) and m["qubits"] == 32
        assert e.lean["status"] == "n_a" and e.verdict_nominal["ok"] and all(v["ok"] for v in e.verdicts_alt)
    assert entries["T1"].key[0] == 0 == entries["T2"].key[0] and entries["T3"].key[0] == 2 and entries["T2"].metrics_raw["t_fixed"] == 8
    assert arch.best().key[0] == 0 and list(info["best_key"]) == list(arch.best().key)
    rdir = tmp_path / "results" / "compress" / ENC
    d = json.loads((rdir / "round-001.json").read_text())
    assert (d["encoding"], d["kind"], d["jmax"], d["round"]) == (ENC, "UE", 1.0, 1)
    assert d["evaluator_sha256"] == h == d["encoding_sha256"] and d["shared_evaluator_sha256"] == HASH_AT_PLAN and d["spec_sha256"] == sp.sha256()
    assert d["split_error"]["beta"] == 0.61 and 0.67 <= d["split_error"]["value"] <= 0.68
    sv = d["synthesis_verification"]
    assert sv["ok"] is None and abs(sv["bound"] - arch.best().metrics_raw["n_rot"] * 1e-6) <= 1e-12
    assert len(d["candidates"]) == 5 and len(d["invalid"]) == 2 and d["external"] == []
    reasons = {c["family"]: c["reason"] for c in d["candidates"] if not c["valid"]}
    assert set(reasons) == {"T5", "T7"} and reasons["T7"] == "parent_unknown" and reasons["T5"] not in ("ok", "parent_unknown")
    assert len(d["provenance"]["git_commit"]) >= 7
    bad_ids = {x["id"] for x in d["invalid"]}
    for i in [*info["entries"], *bad_ids]:
        fb = json.loads((rdir / "feedback" / f"{i}.json").read_text())
        assert fb["valid"] == (i not in bad_ids)
    att = [json.loads(x) for x in (tmp_path / "compress" / "attempts" / f"{ENC}.jsonl").read_text().splitlines()]
    assert len(att) == 5 and sum(a["valid"] for a in att) == 3 and {a["program_sha256"] for a in att} == \
        {hashlib.sha256(f.read_bytes()).hexdigest() for f in files.values()}
    assert len(list((tmp_path / "compress" / "cache" / h).glob("*.json"))) == 4          # the orphan was not evaluated
    again = L.run_round(2, root=tmp_path, kind="UE")
    assert again["entries"] == [] and again["n_invalid"] == 0 and len(A.Archive.load(ENC, root=tmp_path, n_alt=2, strict=True).entries()) == 3

    hl = L.headline("UE", root=tmp_path)
    rows = hl["ranking"]
    assert [tuple(r["robust_key"]) for r in rows] == sorted(tuple(r["robust_key"]) for r in rows) and len(rows) == 3
    by_id = {e.id: e for e in entries.values()}
    for r in rows:
        fresh = L.robust_metrics("UE", by_id[r["id"]].program_path, root=tmp_path)
        assert tuple(fresh["robust_key"]) == tuple(r["robust_key"]) and abs(r["t_mean"] - r["robust_key"][1] / 20) <= 1e-9
    rho = {by_id[r["id"]].family: r["robust_key"][2] for r in rows}
    assert rho == {"T1": 0, "T2": 1, "T3": 0}
    assert hl["id"] == rows[0]["id"] and tuple(hl["robust_key"]) == tuple(rows[0]["robust_key"]) and hl["robust_key"][0] == 0
    assert by_id[hl["id"]].family in ("T1", "T2") and rows[-1]["id"] == entries["T3"].id
    assert abs(hl["t_mean"] - hl["robust_key"][1] / 20) <= 1e-9 and hl["archive_best"] == arch.best().id and hl["unrankable"] == []
    assert 0.67 <= hl["split_error_nominal"] <= 0.68
    cache = json.loads((rdir / "robust-UE.json").read_text())
    assert cache["evaluator_sha256"] == h and set(cache["entries"]) == set(by_id) and cache["angle_set"]["seed"] == ANGLE_SET_SEED


def test_M13_K1_robust_metrics(tmp_path):
    """`robust_metrics(kind, program, root)`: the program is rebuilt at the 20 pairs of the locked angle set (regenerated
    here: default_rng(20261107), alpha in (0.05, 2.0), beta in (0.05, 1.2)) and at the nominal pair; T_eps and depth_CT
    per pair, their sums, T-bar; the T counts at pairs 0, 7 and 19 equal `j1.metrics.t_count` of the same eight phases
    written by hand; rho = 0 for angle-linear rotations and 1 when an angle has a constant term (the T2 program: exact at
    every angle, each phase shifted by -pi/4 and compensated by a T gate); a skeleton that changes over the angle set has
    no robust key; kind 'class' is not a loop kind (ValueError)."""
    L = _j1("loop")
    RB = api("su2plaq.compress.robust")
    t_count = api("su2plaq.j1.metrics:t_count")
    pairs = _angle_set()
    assert [tuple(p) for p in RB.ANGLE_SET] == pairs
    lin, off, skel = _put(tmp_path, "T1", _progs.UE_LINEAR), _put(tmp_path, "T2", _progs.UE_OFFSET), _put(tmp_path, "T4", _progs.UE_SKELETON)
    r = L.robust_metrics("UE", lin, root=tmp_path)
    assert r["skeleton_equal"] and r["angle_linear"] and len(r["t_eps"]) == 20 == len(r["depth_ct"])
    assert r["t_sum"] == sum(r["t_eps"]) and r["depth_sum"] == sum(r["depth_ct"]) and abs(r["t_mean"] - r["t_sum"] / 20) <= 1e-9
    assert (r["cx"], r["n_rot"], r["t_fixed"], r["qubits"]) == (0, 8, 0, 32)
    assert tuple(r["robust_key"]) == (0, r["t_sum"], 0, r["depth_sum"], 32)
    assert r["program_sha256"] == hashlib.sha256(lin.read_bytes()).hexdigest() and r["angle_set_sha256"] == RB.angle_set_sha256()
    for i in (0, 7, 19):
        assert r["t_eps"][i] == t_count(_ue_circuit(pairs[i][0]), 1e-6)["t_total"], i
    o = L.robust_metrics("UE", off, root=tmp_path)
    assert o["skeleton_equal"] and not o["angle_linear"] and o["robust_key"][2] == 1 and o["t_fixed"] == 8 and o["cx"] == 0
    assert o["t_eps"][7] == t_count(_ue_circuit(pairs[7][0], offset=True), 1e-6)["t_total"]
    k = L.robust_metrics("UE", skel, root=tmp_path)
    assert k["skeleton_equal"] is False and k["robust_key"] is None
    with pytest.raises(ValueError):
        L.robust_metrics("class", lin, root=tmp_path)


def test_M13_K3_stop_rule():
    """Stop rule (the rule of docs/METHODS-lsh.md L14, prompts/401 §4): at most 8 rounds, stop after 3 consecutive rounds
    without gain, at most 20 proposer sessions.  'Gain' compares the headline records lexicographically by
    (CX, sum T, rho, qubits), except that at equal CX, rotation count and fixed T a difference of sum T of at most
    20 * N_rot (one T gate per rotation and angle pair: the scatter of the synthesiser's word length, not a circuit
    property) is a tie, decided by (rho, qubits)."""
    L = _j1("loop")
    assert (L.STOP_MAX_ROUNDS, L.STOP_NO_GAIN_ROUNDS, L.STOP_MAX_SESSIONS) == (8, 3, 20)
    assert (L.T_NOISE_PER_ROTATION, L.N_ANGLE_PAIRS) == (1, 20) and L.SEED_LABELS == ("general", "general+polish")
    assert L.EXTERNAL_LABELS == ("qiskit_l3",) and (L.L3_SEED, L.L3_WINDOW) == (12345, 32) and (L.ENC, L.KIND) == (ENC, "step")
    base = {"cx": 40000, "t_sum": 1_000_000, "rho": 0, "qubits": 61, "n_rot": 159, "t_fixed": 50000}
    w = lambda **kw: {**base, **kw}
    band = 20 * 159
    assert L.improves(base, None) and not L.improves(None, base) and not L.improves(base, base)
    assert L.improves(w(cx=39999, t_sum=2_000_000, qubits=62), base) and not L.improves(w(cx=40001, t_sum=1), base)
    assert not L.improves(w(t_sum=1_000_000 - band), base)                   # inside the band: a tie
    assert L.improves(w(t_sum=1_000_000 - band - 1), base)                   # outside the band
    assert L.improves(w(t_sum=1_000_000 + band, qubits=60), base)            # tie in T, fewer qubits
    assert L.improves(w(t_sum=1_000_000 + 5), w(rho=1)) and not L.improves(w(rho=1, t_sum=1_000_000 - 5), base)
    assert L.improves(w(t_sum=999_000, t_fixed=49_000), base)                # different fixed T: plain comparison
    assert not L.improves(w(t_sum=1_000_001, t_fixed=49_000), base)
    assert L.stop_key(base) == (40000, 1_000_000, 0, 61)


def test_M13_B1_briefs_structure_and_seed_program(tmp_path):
    """Proposer-facing files in a fresh root: the ideation brief points to the task specification and the structure facts
    and to NO earlier solution (no seed, no archive path); the round brief of a new family names the candidate and oracle
    commands, the output path `compress/programs/spinnet_j1/<family>/001-<slug>.py`, the headline rule, the memory rule and
    the fixed class order; the structure file lists the 650 valid codes and, per class, the locked pair counts; the
    specification file is the rendered spec; the general seed program is written once and never rewritten."""
    L = _j1("loop")
    idea = L.make_ideation_brief(tmp_path)
    assert idea == tmp_path / "compress" / "briefs" / ENC / "ideation.md"
    text = idea.read_text()
    spec_file = tmp_path / "compress" / "specs" / f"{ENC}-step.md"
    assert spec_file.read_text() == L.spec().render()
    for needle in (f"compress/specs/{ENC}-step.md", f"compress/ideation/{ENC}.md", "scratch/proposer/", "tools/run-capped", "order"):
        assert needle in text, needle
    assert "000-general" not in text and "compress/archive" not in text and "compress/programs" not in text
    sf = L.write_structure(tmp_path)
    facts = {f["name"]: f["value"] for f in json.loads(sf.read_text())["facts"]}
    assert facts["valid_data_codes"] == 650 and facts["classes"] == 16
    for s, sigma in enumerate(ref12.CLASS_ORDER):
        assert facts[f"class_{s:02d}"]["pairs"] == ref12.CLASS_PAIRS_J1[sigma] and tuple(facts[f"class_{s:02d}"]["sigma"]) == sigma
        assert 1 <= facts[f"class_{s:02d}"]["moduli"] <= facts[f"class_{s:02d}"]["signed_values"] <= 18
    seed = L.general_program_path(tmp_path)
    before = seed.read_bytes()
    assert L.general_program_path(tmp_path).read_bytes() == before
    brief = L.make_brief(1, "F1", tmp_path)
    assert brief == tmp_path / "compress" / "briefs" / ENC / "round-001-F1.md"
    text = brief.read_text()
    for needle in ("su2plaq.j1.compress.loop candidate", "su2plaq.j1.compress.oracle", f"compress/programs/{ENC}/F1/001-", "Headline rule",
                   "tools/run-capped", "--kind class --sigma", "SUMMARY:", "fixed order", f"compress/specs/{ENC}-step.md"):
        assert needle in text, needle
