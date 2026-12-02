"""M13-G1, G2, G3, R1 — gate tests of the j_max = 1 spin-network compression milestone on the REAL archive
(prompts/501 §8, steps 13.8-13.11; docs/METHODS.md §9, §12.4, §14.10).

G1: the archive strict-loads and every entry and round file carries the current j_max = 1 hash; the archive best (archive key)
    and the HEADLINE (smallest robust key) re-evaluate from their program sources as valid at the three spec angle pairs with
    their stored keys; the headline's robust key is recomputed from its program (20 locked angle pairs) and three of its 20 T
    counts are recounted on rebuilt circuits; the headline is not worse than any round-0 seed (CX first).
G2: independent check of the headline (and of the archive best when different) at the nominal pair and at two angle pairs
    that no evaluation used (seed 20261110):
      (a) target built WITHOUT the project: plaquette operator from loop-number arithmetic (tests/acceptance/m14/_ref.py,
          locked equal to the 6j operator by M14-X1 and to the electric basis by M12-X1), class projectors and electric energies
          from tests/acceptance/m12/_ref.py, U = U_15 ... U_0 U_E;
      (b) the circuit run directly with `sparse_sim.run_batch` on the valid codes and compared here (own block extraction,
          own global phase, own operator norm; not `evaluate_j1`);
      (c) a second engine on the SAME inputs with the same comparison: the planner's independent term simulator
          (tests/acceptance/m13/_engine.py; no code shared with the project; validated against exact statevectors to
          1.1e-14 on random circuits over the full gate set, test G0 below).
    A circuit may READ outer qubits (controls and diagonal gates only; a gate that can change an outer qubit fails).  Then
    the inputs are one physical code per distinct (data code, read bits) combination, the comparison is per read-bit
    pattern (every physical outer block is a sub-block of one of these), and more than 5200 inputs (8 x 650: three read
    qubits) fail with a message: such a circuit also exceeds the 300 s evaluation budget (a planner decision, not a skip).
    No statevector engine applies: the circuits have 16 data qubits plus tens of ancillas (Aer would need 2^45 amplitudes).
G3: the loop ended by its stop rule; the stop state is consistent with the round files, the attempts log and the rule;
    budgets and lineage hold.
R1: results/j1/spinnet/m13-compressed.json: headline with T-bar, the three verdicts, the before/after table (general,
    general+polish, the external Qiskit level-3 row, archive best, headline), the stop record, provenance on a clean commit,
    and the split error of the target next to the counts.

Tolerances: total_error <= 1e-10 and Gauss residual <= 1e-10 (exact-angle rule, docs/METHODS.md §6); G2(b): operator norm
after one global phase + leak (Frobenius) + certified pruning bound <= 1e-10 (the evaluator's own rule; planner prototype:
see prompts/501 §10); G2(c): the same sum from the second engine <= 1e-10 (its pruning threshold is 1e-14 per amplitude).  All tests are `slow` and fail with `PENDING` until the loop has run."""
from __future__ import annotations

import functools
import hashlib
import json
import re

import numpy as np
import pytest
from scipy.linalg import expm

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m13 import _engine
from tests.acceptance.m14 import _ref as ref14

ENC, KIND = "spinnet_j1", "step"
NOMINAL = (0.37, 0.61)
TOL = 1e-10
HASH_AT_PLAN = "99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37"
ANGLE_SET_SEED, ANGLE_SET_N, ANGLE_RANGES = 20261107, 20, ((0.05, 2.0), (0.05, 1.2))
GENERALITY_SEED = 20261110                 # two angle pairs that no evaluation used (prompts/008 M2C-G4)
MAX_DIRECT_INPUTS = 8 * 650
STOP_REASONS = ("no_gain", "max_rounds", "max_sessions")
TABLE_ROWS = ("general", "general+polish", "qiskit_l3", "global_best", "headline")
DATA_MASK = (1 << 16) - 1
DIAGONAL = {"z", "s", "sdg", "t", "tdg", "p", "rz", "cz", "ccz", "cp"}
N_CONTROLS = {"cx": 1, "ccx": 2, "rccx": 2, "ch": 1, "crz": 1, "crx": 1}


# ---------------------------------------------------------------------------------------------------- helpers
def _j1(mod):
    return api("su2plaq.j1.compress." + mod)


def _spec():
    return _j1("spec").default_spec(ENC, KIND)


def _archive(root):
    if not (root / "compress" / "archive" / ENC).exists():
        pytest.fail(f"PENDING: compress/archive/{ENC} missing (prompts/501 step 13.8: round 0)", pytrace=False)
    arch = api("su2plaq.compress.archive").Archive.load(ENC, root=root, n_alt=2, strict=True)
    assert arch.entries() and arch.rejected == []
    return arch


def _best_and_head(root):
    arch = _archive(root)
    hl = _j1("loop").headline(KIND, root=root)
    by = {e.id: e for e in arch.entries()}
    return arch, arch.best(), by[hl["id"]], hl


def _angle_set():
    rng = np.random.default_rng(ANGLE_SET_SEED)
    a = rng.uniform(*ANGLE_RANGES[0], ANGLE_SET_N)
    b = rng.uniform(*ANGLE_RANGES[1], ANGLE_SET_N)
    return [(float(x), float(y)) for x, y in zip(a, b)]


def _generality_pairs():
    rng = np.random.default_rng(GENERALITY_SEED)
    a = rng.uniform(*ANGLE_RANGES[0], 2)
    b = rng.uniform(*ANGLE_RANGES[1], 2)
    return [(float(x), float(y)) for x, y in zip(a, b)]


def _rebuild(root, entry, specs):
    JE = _j1("evaluate")
    circuits, _ = JE.build_circuits((root / entry.program_path).read_bytes(), list(specs), JE.BUILD_TIMEOUT_S)
    return circuits


@functools.lru_cache(maxsize=1)
def _model():
    """(labels, 16-bit spin-network codes, K) on the 650 inner states, enumerated and built in LSH variables only."""
    sites = ref14.inner_site_patterns()
    lsh_codes, K = ref14.plaquette()
    pos = {int(c): i for i, c in enumerate(lsh_codes)}
    idx = [pos[ref14.pack(s)] for s in sites]
    labels = [(tuple(ref14.site_flux(l)[1] / 2 for l in s), tuple(ref14.site_flux(l)[2] / 2 for l in s)) for s in sites]
    codes = np.array([ref12.inner_code(lab) for lab in labels], dtype=np.int64)
    assert len(set(codes.tolist())) == 650
    return labels, codes, K[np.ix_(idx, idx)]


@functools.lru_cache(maxsize=8)
def independent_target(alpha: float, beta: float) -> np.ndarray:
    labels, _, K = _model()
    V = np.diag(np.exp(-1j * alpha * ref12.electric_diagonal(labels)))
    for sigma in ref12.CLASS_ORDER:
        p = ref12.class_projector(labels, sigma)
        V = expm(-1j * beta * (p[:, None] * K * p[None, :])) @ V
    return V


@functools.lru_cache(maxsize=1)
def physical_full_codes() -> np.ndarray:
    """The 65 250 physical 32-bit spin-network codes, from the LSH-variable enumeration of the physical states."""
    out = []
    for c in ref14.physical_codes().tolist():
        ins, outs = ref14.unpack(c)
        js = tuple(ref14.site_flux(l)[1] / 2 for l in ins) + tuple(n / 2 for l in outs for n in ref14.site_flux(l)[:2])
        out.append(ref12.full_code((js, tuple(ref14.site_flux(l)[2] / 2 for l in ins))))
    out = np.array(sorted(out), dtype=np.int64)
    assert len(np.unique(out)) == 65250
    return out


def outer_reads(qc) -> list:
    """Outer qubits (16..31) that a gate uses; AssertionError when a gate could change one."""
    assert [r.name for r in qc.qregs][:2] == ["d", "o"] and qc.qregs[0].size == 16 and qc.qregs[1].size == 16 and qc.num_qubits <= 62
    read = set()
    for inst in qc.data:
        name = inst.operation.name
        qs = [qc.find_bit(q).index for q in inst.qubits]
        outer = [q for q in qs if 16 <= q < 32]
        if outer:
            ok = name in DIAGONAL or (name in N_CONTROLS and all(q in qs[:N_CONTROLS[name]] for q in outer))
            assert ok, f"gate {name} on qubits {qs} can change an outer qubit"
            read |= set(outer)
    return sorted(read)


def _inputs(qc):
    """(input codes, inner index of each, read-bit pattern of each, read qubits)."""
    _, codes, _ = _model()
    read = outer_reads(qc)
    if not read:
        return codes.copy(), np.arange(650), np.zeros(650, dtype=np.int64), read
    phys = physical_full_codes()
    mask = np.int64(sum(1 << q for q in read))
    _, first = np.unique((phys & DATA_MASK) | (phys & mask), return_index=True)
    inputs = phys[first]
    assert len(inputs) <= MAX_DIRECT_INPUTS, \
        f"{len(read)} outer qubits are read: {len(inputs)} inputs exceed {MAX_DIRECT_INPUTS} (planner decision, prompts/501 §10)"
    pos = {int(c): k for k, c in enumerate(codes)}
    return inputs, np.array([pos[int(x) & DATA_MASK] for x in inputs]), inputs & mask, read


def _columns(keys, cols, amps, inputs):
    """M[650, n_inputs] of the amplitudes on (valid data code, input's outer bits, ancillas 0), and the leaked weight per input."""
    _, codes, _ = _model()
    keys, cols = np.asarray(keys, dtype=np.int64), np.asarray(cols, dtype=np.int64)
    order = np.argsort(codes)
    srt = codes[order]
    data = keys & DATA_MASK
    p = np.minimum(np.searchsorted(srt, data), 649)
    ok = (srt[p] == data) & ((keys & ~np.int64(DATA_MASK)) == (inputs[cols] & ~np.int64(DATA_MASK)))
    M = np.zeros((650, len(inputs)), dtype=np.complex128)
    np.add.at(M, (order[p[ok]], cols[ok]), amps[ok])
    leak = np.zeros(len(inputs))
    np.add.at(leak, cols[~ok], np.abs(amps[~ok]) ** 2)
    return M, leak


def _compare(keys, cols, amps, dropped: float, inputs, inner, pattern, V) -> dict:
    """Own comparison: block of the valid codes, one global phase, operator norm per read-bit pattern, leaked weight."""
    M, leak = _columns(keys, cols, amps, inputs)
    W = V[:, inner]
    ov = np.vdot(W, M)
    ph = ov / abs(ov) if abs(ov) > 1e-300 else 1.0
    err = max(float(np.linalg.norm(M[:, pattern == r] - ph * W[:, pattern == r], 2)) for r in np.unique(pattern))
    out = {"error": err, "leak": float(np.sqrt(leak.sum())), "dropped": float(dropped), "n_inputs": len(inputs)}
    out["total"] = out["error"] + out["leak"] + out["dropped"]
    return out


def direct_check(qc, alpha: float, beta: float, V=None) -> dict:
    """G2(a, b): the project's sparse simulator, the independent target, the comparison of this file.
    -> {"error", "leak", "dropped", "total", "n_inputs", "read"}."""
    V = independent_target(alpha, beta) if V is None else V
    inputs, inner, pattern, read = _inputs(qc)
    b = api("su2plaq.evaluate.sparse_sim:run_batch")(qc, inputs)
    return {**_compare(b.keys, b.cols, b.amps, b.dropped_total, inputs, inner, pattern, V), "read": read}


def engine_check(qc, alpha: float, beta: float, V=None) -> dict:
    """G2(c): the same inputs and comparison with the independent term simulator of tests/acceptance/m13/_engine.py
    (dropped = L2 norm over the inputs of its per-input bounds)."""
    V = independent_target(alpha, beta) if V is None else V
    inputs, inner, pattern, read = _inputs(qc)
    r = _engine.simulate(qc, [int(x) for x in inputs])
    return {**_compare(r["keys"].astype(np.int64), r["cols"], r["amps"], float(np.linalg.norm(r["dropped"])), inputs, inner, pattern, V),
            "read": read, "max_terms": r["max_terms"]}


# ---------------------------------------------------------------------------------------------------- checks (parametrised by root)
def check_g1(root):
    L, JE, reg = _j1("loop"), _j1("evaluate"), _j1("registry")
    arch, best, head, hl = _best_and_head(root)
    sp = _spec()
    h = reg.code_hash(ENC)
    assert api("su2plaq.compress.provenance:code_hash")() == HASH_AT_PLAN
    for e in arch.entries():
        assert e.valid and e.evaluator_sha256 == h == e.encoding_sha256 and e.spec_sha256 == sp.sha256(), e.id
        f = root / e.program_path
        assert f.exists() and hashlib.sha256(f.read_bytes()).hexdigest() == e.program_sha256, e.id
        assert e.lean["status"] == "n_a" and e.metrics_raw["qubits"] <= 62 and len(e.verdicts_alt) == 2
    rdir = root / "results" / "compress" / ENC
    rounds = sorted(rdir.glob("round-[0-9][0-9][0-9].json"))
    assert rounds and rounds[0].name == "round-000.json"
    for rf in rounds:
        d = json.loads(rf.read_text())
        assert d["evaluator_sha256"] == h == d["encoding_sha256"] and d["shared_evaluator_sha256"] == HASH_AT_PLAN, rf.name
        assert d["spec_sha256"] == sp.sha256() and d["kind"] == KIND and d["jmax"] == 1.0, rf.name
        assert d["split_error"]["beta"] == sp.beta and 0.67 <= d["split_error"]["value"] <= 0.68, rf.name
    assert hl["unrankable"] == [] and hl["archive_best"] == best.id and hl["id"] == hl["ranking"][0]["id"]
    for e in {best.id: best, head.id: head}.values():
        r = JE.evaluate_program(root / e.program_path, sp, "full")
        assert r.valid and r.skeleton_equal and len(r.verdicts_alt) == 2, (e.id, r.reason, r.message)
        assert max(v.total_error for v in [r.verdict, *r.verdicts_alt]) <= TOL and max(v.gauss_residual for v in [r.verdict, *r.verdicts_alt]) <= TOL
        m = r.metrics
        assert (m["cx"], m["t_eps"], m["depth_ct"], m["qubits"]) == tuple(int(x) for x in e.key), e.id
    fresh = L.robust_metrics(KIND, head.program_path, root=root)
    assert tuple(fresh["robust_key"]) == tuple(hl["robust_key"]) and abs(hl["t_mean"] - fresh["t_sum"] / 20) <= 1e-9
    assert fresh["skeleton_equal"] and len(fresh["t_eps"]) == 20
    pairs = _angle_set()
    t_count = api("su2plaq.j1.metrics:t_count")
    for i, qc in zip((0, 7, 19), _rebuild(root, head, [sp.with_angles(*pairs[i]) for i in (0, 7, 19)])):
        assert t_count(qc, 1e-6)["t_total"] == fresh["t_eps"][i], i
    d0 = json.loads(rounds[0].read_text())
    seeds = [c for c in d0["candidates"] if c["valid"]]
    assert [c["label"] for c in d0["candidates"]] == list(L.SEED_LABELS) and len(seeds) == len(L.SEED_LABELS)
    rank = {r["id"]: r for r in hl["ranking"]}
    for c in seeds:
        assert tuple(hl["robust_key"]) <= tuple(rank[c["id"]]["robust_key"]) and hl["robust_key"][0] <= c["metrics"]["cx"], c["label"]
    return {"headline": head.id, "best": best.id, "robust_key": tuple(hl["robust_key"]), "t_bar": hl["t_mean"]}


def check_g2(root):
    arch, best, head, hl = _best_and_head(root)
    sp = _spec()
    pairs = [NOMINAL, *_generality_pairs()]
    assert not (set(pairs[1:]) & (set(_angle_set()) | {tuple(p) for p in sp.alt_angles}))
    out = {}
    for e in {best.id: best, head.id: head}.values():
        circuits = _rebuild(root, e, [sp.with_angles(a, b) for a, b in pairs])
        for (a, b), qc in zip(pairs, circuits):
            d = direct_check(qc, a, b)
            assert d["total"] <= TOL, (e.id, a, b, d)
            out[(e.id, a, b)] = d
            g = engine_check(qc, a, b)
            assert g["total"] <= TOL and g["n_inputs"] == d["n_inputs"] >= 650, (e.id, a, b, g)
            out[(e.id, a, b, "engine")] = g
    return out


def check_g3(root, require_stop: bool = True):
    L = _j1("loop")
    arch, best, head, hl = _best_and_head(root)
    rdir = root / "results" / "compress" / ENC
    if not (rdir / "stop.json").exists():
        pytest.fail("PENDING: results/compress/spinnet_j1/stop.json missing (prompts/501 step 13.9)", pytrace=False)
    st = json.loads((rdir / "stop.json").read_text())
    rounds = sorted(int(f.stem.split("-")[1]) for f in rdir.glob("round-[0-9][0-9][0-9].json"))
    assert [x["round"] for x in st["rounds"]] == rounds == list(range(len(rounds))) and rounds[-1] <= L.STOP_MAX_ROUNDS
    last, streak = None, 0
    for x in st["rounds"]:
        imp = L.improves(x["record"], last)
        assert imp == x["improved"], x["round"]
        last, streak = (x["record"], 0) if imp else (last, streak + 1)
    assert streak == st["streak"]
    assert st["rounds"][-1]["headline_id"] == hl["id"] and tuple(st["rounds"][-1]["robust_key"]) == tuple(hl["robust_key"])
    att_file = root / "compress" / "attempts" / f"{ENC}.jsonl"
    att = [json.loads(x) for x in att_file.read_text().splitlines() if x.strip()]
    ideation = (root / "compress" / "ideation" / f"{ENC}.md").exists()
    sessions = len({(a["round"], a["family"]) for a in att if a["round"] >= 1}) + int(ideation)
    assert sessions == st["sessions"] <= L.STOP_MAX_SESSIONS and 0.67 <= st["split_error_nominal"] <= 0.68
    if require_stop:
        assert st["stop"] is True and st["reason"] in STOP_REASONS, "the loop has not ended by its stop rule (prompts/501 §7)"
        assert {"no_gain": streak >= L.STOP_NO_GAIN_ROUNDS, "max_rounds": rounds[-1] >= L.STOP_MAX_ROUNDS,
                "max_sessions": sessions >= L.STOP_MAX_SESSIONS}[st["reason"]]
    ids = {a["id"]: a for a in att}
    assert len(ids) == len(att) and len({a["program_sha256"] for a in att}) == len(att)       # one evaluation per program text
    for e in arch.entries():
        assert e.id in ids and ids[e.id]["valid"]
        if e.round == 0:
            assert e.family == "seed" and e.parent is None
            continue
        assert ideation and re.fullmatch(rf"compress/programs/{ENC}/{re.escape(e.family)}/\d{{3}}-[a-z0-9_-]+\.py", e.program_path), e.program_path
        assert e.family != "seed" and (e.parent is None or (e.parent in ids and ids[e.parent]["round"] < e.round)), (e.id, e.parent)
    for r in rounds:
        d = json.loads((rdir / f"round-{r:03d}.json").read_text())
        assert all(c["wall_s"] <= 900.0 for c in d["candidates"] if c["valid"]), r    # 300 + 2 x 120 s verdicts, 120 s build, metrics
    return st


def check_r1(root, allow_dirty: bool = False):
    L, reg = _j1("loop"), _j1("registry")
    p = root / "results" / "j1" / "spinnet" / "m13-compressed.json"
    if not p.exists():
        pytest.fail("PENDING: results/j1/spinnet/m13-compressed.json missing (prompts/501 step 13.11)", pytrace=False)
    arch, best, head, hl = _best_and_head(root)
    d = json.loads(p.read_text())
    sp = _spec()
    assert (d["encoding"], d["kind"], d["jmax"]) == (ENC, KIND, 1.0) and d["params"] == {"alpha": sp.alpha, "beta": sp.beta, "eps": sp.eps}
    assert len(d["provenance"]["git_commit"]) >= 7 and (allow_dirty or d["provenance"]["git_dirty"] is False)
    assert d["evaluator_sha256"] == reg.code_hash(ENC) and d["shared_evaluator_sha256"] == HASH_AT_PLAN
    assert d["angle_set_sha256"] == hl["angle_set_sha256"]
    assert 0.67 <= d["extra"]["split_error_nominal"] <= 0.68 and abs(d["extra"]["split_error_nominal"] - hl["split_error_nominal"]) <= 1e-12
    rdir = root / "results" / "compress" / ENC
    rob = json.loads((rdir / "robust.json").read_text())["entries"]
    rank = {r["id"]: r for r in hl["ranking"]}
    H = d["headline"]
    assert H["id"] == head.id and H["program_path"] == head.program_path and H["program_sha256"] == head.program_sha256
    assert tuple(H["robust_key"]) == tuple(hl["robust_key"]) and abs(H["t_bar"] - hl["t_mean"]) <= 1e-9
    t = np.array(rob[head.id]["t_eps"], dtype=float)
    assert len(t) == 20 and abs(H["t_bar"] - t.mean()) <= 1e-9 and abs(H["t_bar_sem"] - t.std(ddof=1) / np.sqrt(20)) <= 1e-9
    row = rank[head.id]
    assert (H["cx"], H["t_fixed"], H["n_rot"], H["qubits"]) == (row["cx"], row["t_fixed"], row["n_rot"], row["qubits"])
    assert H["t_nominal"] == int(head.key[1]) and H["angle_linear"] == row["angle_linear"]
    ver = H["verification"]
    assert [(v["alpha"], v["beta"]) for v in ver] == [(sp.alpha, sp.beta), *[tuple(x) for x in sp.alt_angles]]
    assert all(v["ok"] and v["total_error"] <= TOL and v["gauss_residual"] <= TOL for v in ver)
    assert H["synthesis"]["simulated"] is False and abs(H["synthesis"]["bound"] - H["n_rot"] * sp.eps) <= 1e-12
    assert d["archive_best"]["id"] == best.id and tuple(d["archive_best"]["key"]) == tuple(int(x) for x in best.key)
    d0 = json.loads((rdir / "round-000.json").read_text())
    seed_id = {c["label"]: c["id"] for c in d0["candidates"]}
    ext = {x["source"]: x for x in d0["external"]}
    assert "qiskit_l3" in ext and ext["qiskit_l3"]["archived"] is False and ext["qiskit_l3"]["verified"] in (True, False)
    table = {r["label"]: r for r in d["table"]}
    assert tuple(r["label"] for r in d["table"])[:len(TABLE_ROWS)] == TABLE_ROWS
    for label, eid in (("general", seed_id["general"]), ("general+polish", seed_id["general+polish"]), ("global_best", best.id),
                       ("headline", head.id)):
        r = table[label]
        assert r["id"] == eid and r["archived"] is True and r["verified"] is True, label
        assert (r["cx"], r["t_fixed"], r["n_rot"], r["qubits"]) == tuple(rank[eid][k] for k in ("cx", "t_fixed", "n_rot", "qubits")), label
        assert abs(r["t_bar"] - rank[eid]["t_mean"]) <= 1e-9 and r["t_nominal"] == rank[eid]["t_nominal"], label
    qc = api("su2plaq.j1.spinnet_circuits").build_step(sp.alpha, sp.beta, with_outer=True)
    assert table["general"]["cx"] == api("su2plaq.metrics.logical:logical_metrics")(qc)["cx"]
    r = table["qiskit_l3"]
    m = ext["qiskit_l3"]["metrics"]
    assert r["id"] is None and r["archived"] is False and r["verified"] == ext["qiskit_l3"]["verified"]
    assert (r["cx"], r["t_fixed"], r["n_rot"], r["qubits"]) == (m["cx"], m["t_fixed"], m["n_rot"], m["qubits"]) and r["t_bar"] is None
    assert table["headline"]["cx"] <= min(table["general"]["cx"], table["general+polish"]["cx"])
    red = d["reduction"]
    assert abs(red["cx_vs_general"] - (1 - table["headline"]["cx"] / table["general"]["cx"])) <= 1e-12
    assert abs(red["t_bar_vs_general"] - (1 - table["headline"]["t_bar"] / table["general"]["t_bar"])) <= 1e-12
    st = json.loads((rdir / "stop.json").read_text())
    assert d["stop"] == {k: st[k] for k in ("stop", "reason", "streak", "sessions")} | {"rounds": len(st["rounds"])}
    return d


# ---------------------------------------------------------------------------------------------------- tests
@pytest.mark.slow
def test_M13_G1_archive_best_and_headline(root):
    check_g1(root)


@pytest.mark.slow
def test_M13_G2_independent_target_and_second_engine(root):
    check_g2(root)


@pytest.mark.slow
def test_M13_G3_stop_rule_budgets_lineage(root):
    check_g3(root)


@pytest.mark.slow
def test_M13_R1_results_file(root):
    check_r1(root)


def test_M13_G0_gate_helpers_on_the_general_circuit():
    """The helpers of G2 are themselves tested (not slow) on the production general circuit of ONE class factor (s = 9), where
    the answer is known.  Both checks (project simulator and second engine, each with the independent class target and
    this file's comparison) accept it (<= 1e-10, 650 inputs) and reject beta -> -beta (> 1e-3).  The independent enumeration
    of the 65 250 physical codes equals the production one.  A circuit that reads the outer qubit o[0] through a control is
    run on one physical code per distinct (data code, o[0]) combination and accepted; a phase that depends on o[0] is
    rejected; an ancilla left set when o[0] = 1 shows as leak; a gate that could flip an outer qubit is refused.  The second
    engine itself is compared with exact statevectors on 10 seeded random 7-qubit circuits over the whole gate set (1e-12)."""
    SC = api("su2plaq.j1.spinnet_circuits")
    labels, codes, K = _model()
    s, beta = 9, 0.61
    sigma = ref12.CLASS_ORDER[s]
    p = ref12.class_projector(labels, sigma)
    V = expm(-1j * beta * (p[:, None] * K * p[None, :]))
    enc = api("su2plaq.j1.spinnet:SpinNetJ1")()
    assert sorted(np.asarray(enc.inner_codes()).tolist()) == sorted(codes.tolist())
    assert np.array_equal(np.sort(np.asarray(enc.physical_codes(), dtype=np.int64)), physical_full_codes())

    good, bad = SC.build_class(sigma, beta, with_outer=True), SC.build_class(sigma, -beta, with_outer=True)
    for check in (direct_check, engine_check):
        d = check(good, 0.0, beta, V)
        assert d["total"] <= TOL and d["n_inputs"] == 650 and d["read"] == [], (check.__name__, d)
        assert check(bad, 0.0, beta, V)["error"] > 1e-3
    anc = good.num_qubits - 1
    reader = good.copy()
    reader.cx(16, anc)
    reader.cx(16, anc)                                    # reads o[0], changes nothing
    wrong = good.copy()
    wrong.cp(1e-3, 16, 0)                                 # a phase that depends on an outer qubit
    dirty = good.copy()
    dirty.cx(16, anc)                                     # leaves an ancilla set when o[0] = 1
    for check in (direct_check, engine_check):
        d = check(reader, 0.0, beta, V)
        assert d["total"] <= TOL and d["read"] == [16] and 650 < d["n_inputs"] <= 1300, (check.__name__, d)
        assert check(wrong, 0.0, beta, V)["error"] > 1e-4
        assert check(dirty, 0.0, beta, V)["leak"] > 0.5
    writer = good.copy()
    writer.cx(0, 16)
    with pytest.raises(AssertionError):
        outer_reads(writer)
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Statevector

    rng = np.random.default_rng(20261113)
    one = ("x", "z", "h", "s", "sdg", "t", "tdg")
    for _ in range(10):
        qc = QuantumCircuit(7, global_phase=float(rng.uniform(0, 6)))
        for _ in range(100):
            g = str(rng.choice(one + ("rz", "p", "cx", "cz", "swap", "ch", "crz", "crx", "cp", "ccx", "rccx", "ccz")))
            q = [int(x) for x in rng.choice(7, size=3, replace=False)]
            th = float(rng.uniform(-3, 3))
            if g in one:
                getattr(qc, g)(q[0])
            elif g in ("rz", "p"):
                getattr(qc, g)(th, q[0])
            elif g in ("cx", "cz", "swap", "ch"):
                getattr(qc, g)(q[0], q[1])
            elif g in ("crz", "crx", "cp"):
                getattr(qc, g)(th, q[0], q[1])
            else:
                getattr(qc, g)(*q)
        ins = [int(x) for x in rng.choice(128, size=5, replace=False)]
        r = _engine.simulate(qc, ins)
        for c, x in enumerate(ins):
            out = np.zeros(128, dtype=complex)
            sel = r["cols"] == c
            out[r["keys"][sel].astype(np.int64)] = r["amps"][sel]
            assert np.linalg.norm(out - Statevector.from_int(x, 128).evolve(qc).data) <= 1e-12
