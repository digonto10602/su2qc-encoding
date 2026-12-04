"""M17-R1, R2, B1, E1..E5, A1, L1, L2 — machinery of the KS-link compression loop at j_max = 1: package `su2plaq.j1.kswrap`
(prompts/505 §4; steps 17.0, 17.3-17.6 of §5; docs/METHODS.md §14.14).

The loop compresses the KS-link step as a wrap  post . core . pre  around the pinned M13 core (the same core as the LSH loop of
M15); programs write pre and post and call `b.core(wires)`.  Every candidate is judged as a WHOLE step on all 38 416 inner codes
by the composition verdict (tests/acceptance/m17/test_j1_kswrap_compose.py).  These tests use a stand-in core (the general
spin-network program of the M13 seed) and small kinds (UE, one class factor).  The package must not edit, or register into,
any file hashed by M13 or by the LSH wrap loop of M15.
Peak RSS < 2 GB per test; build workers are subprocesses of about 0.3 GB each."""
import numpy as np
import pytest
from qiskit import QuantumCircuit

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m16 import _ref as ref16
from tests.acceptance.m17 import _progs
from tests.acceptance.m17._util import BASIS_CHANGE_CX, ENC, HASH_AT_PLAN, K, LSH_WRAP_HASH, M13_HASH, N_CODES, emit, lm, run, sha, spec, standin_core, write


def test_M17_R1_registry_and_spec():
    """The KS wrap registry knows `kslink_j1` (core encoding `spinnet_j1`, sparse-engine limit 62 qubits, loop kind step,
    nominal angles (0.37, 0.61)) and returns the M16 encoding object (24 data qubits, 38 416 inner codes); the spec carries
    the sha256 of the core program, which enters the spec hash; kind / sigma rules and `core_spec()` as in the M15 spec;
    default tolerances 1e-10 (error) and 1e-10 (certified Gauss bound)."""
    reg, S = K("registry"), K("spec")
    assert tuple(reg.names()) == (ENC,)
    i = reg.info(ENC)
    assert (i.core_encoding, i.max_qubits, i.loop_kind, tuple(i.nominal)) == ("spinnet_j1", 62, "step", (0.37, 0.61))
    assert set(i.kinds) == {"step", "UB", "UE", "class"}
    e = reg.get(ENC)
    assert (e.name, e.n_data, len(e.inner_codes())) == ("kslink_j1", 24, N_CODES) and reg.get(ENC) is e
    for other in ("spinnet_j1", "lsh_j1"):
        with pytest.raises(ValueError):
            reg.info(other)
    s1, s2 = S.default_spec(ENC, "step", core_sha256="a" * 64), S.default_spec(ENC, "step", core_sha256="b" * 64)
    assert (s1.encoding, s1.kind, s1.alpha, s1.beta, s1.sigma, s1.tol_err, s1.tol_gauss, s1.eps) == (ENC, "step", 0.37, 0.61, None, 1e-10, 1e-10, 1e-6)
    assert s1.sha256() != s2.sha256() and s1.sha256() == S.default_spec(ENC, "step", core_sha256="a" * 64).sha256()
    assert s1.with_angles(0.91, 0.23).core_sha256 == "a" * 64 and s1.peak_qubit_cap() == 62 and s1.support_cap == 5_000_000
    assert [tuple(p) for p in s1.alt_angles] == [(0.91, 0.23), (1.70, 1.00)]
    for bad in (dict(kind="nope"), dict(kind="class"), dict(kind="class", sigma=16), dict(kind="step", sigma=3)):
        with pytest.raises(ValueError):
            S.KSWrapSpec(encoding=ENC, alpha=0.37, beta=0.61, **bad)
    c = S.default_spec(ENC, "class", 5, core_sha256="a" * 64).with_angles(0.91, 0.23).core_spec()
    assert type(c) is api("su2plaq.j1.compress.spec:J1Spec") and (c.encoding, c.kind, c.sigma, c.alpha, c.beta) == ("spinnet_j1", "class", 5, 0.91, 0.23)


def test_M17_R2_hashes_are_isolated():
    """Nothing of M17 touches a hash that an existing archive records: the shared `provenance.code_hash()`, the M13 hash and
    the hash of the LSH wrap loop of M15 are the plan-time constants; neither of those two registries knows `kslink_j1`;
    none of their evaluator files lies in the `kswrap` package.  The KS wrap hash covers everything the M13 hash covers (the
    core is built and judged by that code), the three KS-link modules of M16 (register, reference basis change, Clebsch-Gordan
    frame table), `j1/wrap/core.py` (core build and pin rule, imported) and the eight `kswrap` modules that decide a verdict
    or a metric."""
    assert api("su2plaq.compress.provenance:code_hash")() == HASH_AT_PLAN
    jreg, wreg, kreg = api("su2plaq.j1.compress.registry"), api("su2plaq.j1.wrap.registry"), K("registry")
    assert jreg.code_hash("spinnet_j1") == M13_HASH and wreg.code_hash("lsh_j1") == LSH_WRAP_HASH
    assert ENC not in jreg.names() and ENC not in wreg.names()
    m13 = [p.resolve() for p in jreg.evaluator_files("spinnet_j1")]
    lsh = [p.resolve() for p in wreg.evaluator_files("lsh_j1")]
    assert not [p for p in m13 + lsh if "kswrap" in p.parts]
    mine = [p.resolve() for p in kreg.evaluator_files(ENC)]
    assert set(m13) <= set(mine) and len(mine) == len(set(mine)) and all(p.exists() for p in mine)
    names = {(p.parent.name, p.name) for p in mine}
    assert {("j1", "kslink.py"), ("j1", "kslink_circuits.py"), ("j1", "kslink_evaluate.py"), ("wrap", "core.py")} <= names
    assert {("kswrap", f) for f in ("registry.py", "spec.py", "core.py", "builder.py", "oracle.py", "compose.py", "evaluate.py", "robust.py")} <= names
    assert ("kswrap", "loop.py") not in names and ("kswrap", "render.py") not in names
    h = kreg.code_hash(ENC)
    assert len(h) == 64 and h not in (M13_HASH, LSH_WRAP_HASH, HASH_AT_PLAN)


def test_M17_B1_builder_and_core_macro(tmp_path):
    """`Builder(spec)`: 24 fixed qubits, register d, link registers (link l = wires 3l, 3l+1, 3l+2 and the same + 12) and
    corner registers (corner c = the four m-field wires (P1, P2, N1, N2) of its two inner ends), no outer register.
    `core(wires)` appends the installed core with its data qubit s on wires[s] — each a data qubit or a currently allocated
    ancilla — and its ancillas on fresh ancillas that are free again afterwards.  BuilderError: no core installed; a second
    call (a wrap calls the core at most once); fewer than 16 wires, a repeated wire, or an ancilla that is not allocated."""
    WB = K("builder")
    core = standin_core(tmp_path)
    sp = spec(core, "class", 0)
    b = WB.Builder(sp)
    assert b.reg("d") == list(range(24)) and b.n_fixed == 24 and b.reg("link2") == [6, 7, 8, 18, 19, 20]
    assert [b.reg(f"corner{c}") for c in range(4)] == [list(P + N) for P, N in ref16.CORNER_WIRES]
    with pytest.raises(WB.BuilderError):
        b.reg("o")
    with pytest.raises(WB.BuilderError):
        b.core(list(range(16)))
    qc = api("su2plaq.j1.spinnet_circuits").build_class(ref12.CLASS_ORDER[0], sp.beta)
    WB.set_core(sp, qc)
    for bad in (list(range(15)), [0] * 16, list(range(9, 25))):               # wire 24 is not allocated
        with pytest.raises(WB.BuilderError):
            WB.Builder(sp).core(bad)
    f = b.alloc(1, "frame")[0]
    assert f == 24
    wires = list(range(8, 23)) + [f]                                          # one core data qubit on an allocated ancilla
    b.core(wires)
    out = b.circuit()
    n_anc = qc.num_qubits - 16
    assert b.core_calls == 1 and out.num_qubits == 25 + n_anc and b.peak_qubits == 25 + n_anc
    m = {s: wires[s] for s in range(16)}
    m.update({16 + k: 25 + k for k in range(n_anc)})
    want = [(i.operation.name, tuple(m[qc.find_bit(q).index] for q in i.qubits)) for i in qc.data]
    assert [(i.operation.name, tuple(out.find_bit(q).index for q in i.qubits)) for i in out.data] == want
    assert sorted(b.alloc(n_anc)) == list(range(25, 25 + n_anc))             # the core's ancillas were freed
    with pytest.raises(WB.BuilderError):
        b.core(wires)                                                         # second call


@pytest.mark.parametrize("kind,mode,method", [pytest.param("class", "full", "composition", marks=pytest.mark.slow), ("UE", "trial", "direct")])
def test_M17_E1_reference_wrap_is_exact(kind, mode, method, tmp_path):
    """The reference wrap (basis change, core, inverse basis change) of the stand-in core through the build worker: valid;
    for the class factor 0 in full mode at the nominal and the two alternate angle pairs with one skeleton, by composition;
    for the electric layer (whose core touches only the link wires) by the direct method.  Verdicts on all 38 416 inner codes,
    total_error <= 1e-10, certified Gauss bound <= 1e-10.  Exactly one core call; CX = CX(core) + 2 * 972 and 16 rotations
    more than the core (the Clebsch-Gordan angle, a constant); 972 is the production count of the M16 basis change."""
    core = standin_core(tmp_path)
    r = run(tmp_path, _progs.WRAP, core, kind, 0, mode)
    assert r.valid and r.reason == "ok" and r.skeleton_equal and len(r.verdicts_alt) == (2 if mode == "full" else 0)
    for v in [r.verdict] + list(r.verdicts_alt):
        assert v.ok and v.certified and v.method == method and v.n_inputs == N_CODES and v.outer_bits_read == 0
        assert v.total_error <= 1e-10 and v.gauss_residual <= 1e-10 and v.gauss_residual == pytest.approx(4 * v.total_error, abs=1e-18)
    sp = spec(core, kind, 0)
    c = K("core").core_circuits(core.read_bytes(), [sp])[0]
    lc = lm(c)
    assert lm(api("su2plaq.j1.kslink_circuits").basis_change())["cx"] == BASIS_CHANGE_CX
    assert r.metrics["core_calls"] == 1 and r.metrics["cx"] == lc["cx"] + 2 * BASIS_CHANGE_CX and r.metrics["n_rot"] == lc["n_rot"] + 16
    assert r.metrics["qubits"] <= 24 + 4 + 1 + max(13, c.num_qubits - 16) and r.program_sha256 == sha(tmp_path / "prog.py")


@pytest.mark.parametrize("name,valid,reason", [
    ("NO_INVERSE", False, None), ("WRONG_WIRES", False, None), ("COPY_CORNER", True, "ok"), ("COPY_LINK", False, None),
    ("TWO_CORES", False, "build"), ("BAD_IMPORT", False, "contract"), ("FORBIDDEN_PROJECT_IMPORT", False, "contract")])
def test_M17_E2_program_variants(name, valid, reason, tmp_path):
    """Programs, class factor 0 with the stand-in core, nominal angles, each judged as a whole circuit:
    - without the inverse basis change, or with two core wires exchanged: invalid (error > 1e-3);
    - a copy of a CORNER bit left on a spare ancilla while the core runs: valid; the same with a LINK bit: invalid;
    - a second core call: refused when the program is built (no verdict);
    - a program that imports `os`, or a project module other than `su2plaq.j1.kswrap.oracle` / `.builder`: contract error."""
    core = standin_core(tmp_path)
    r = run(tmp_path, getattr(_progs, name), core, "class", 0, "trial")
    assert r.valid is valid
    if reason == "build":
        assert r.reason in ("build_error", "contract") and r.verdict is None
    elif reason is not None:
        assert r.reason == reason
    if valid:
        assert r.verdict.total_error <= 1e-10 and r.verdict.method == "composition" and r.metrics["core_calls"] == 1
    elif reason is None:
        assert r.reason != "ok" and r.verdict is not None and (not r.verdict.ok) and r.verdict.total_error > 1e-3


def test_M17_E3_native_program_and_core_checks(tmp_path):
    """A program need not use the core: the native electric layer on the 2j fields is valid for kind UE with 0 core calls
    (the metric counts calls of `Builder.core` reported by the build worker — this program's eight gates happen to be the
    gate list of the stand-in core's electric layer, which does not make them a call), 0 CX, 8 rotations and no ancilla,
    judged by the direct method on the 38 416 codes at the three angle pairs.
    `evaluate_program` refuses a core file whose sha256 is not the one in the spec (ValueError) and a mode other than trial /
    full (ValueError); a spec with `max_qubits` below the circuit's size gives reason `max_qubits`."""
    core = standin_core(tmp_path)
    r = run(tmp_path, _progs.NATIVE_UE, core, "UE", None, "full")
    assert r.valid and (r.metrics["core_calls"], r.metrics["qubits"], r.metrics["cx"], r.metrics["n_rot"]) == (0, 24, 0, 8)
    assert all(v.method == "direct" and v.n_inputs == N_CODES and v.total_error <= 1e-10 for v in [r.verdict] + list(r.verdicts_alt))
    other = write(tmp_path, "other-core.py", core.read_text() + "\n# changed\n")
    prog = write(tmp_path, "p.py", _progs.WRAP)
    with pytest.raises(ValueError):
        K("evaluate").evaluate_program(prog, spec(core, "UE"), "trial", core=other)
    with pytest.raises(ValueError):
        K("evaluate").evaluate_program(prog, spec(core, "UE"), "fast", core=core)
    r = run(tmp_path, _progs.WRAP, core, "class", 0, "trial", max_qubits=30)
    assert not r.valid and r.reason == "max_qubits"


def test_M17_E4_wrap_of_the_general_step_is_the_m16_circuit(tmp_path):
    """Kind step with the stand-in core (the general spin-network step): the reference wrap, built through the worker, has
    exactly the CX count, fixed T count and rotations of the M16 general KS-link step `kslink_circuits.build_step`
    (52 518 CX, 68 472 fixed T, 175 rotations), one core block and at most 57 qubits — the wrap machinery reproduces M16.
    (Counts only: the verdict of that circuit is the M16 result.)"""
    core = standin_core(tmp_path)
    sp = spec(core, "step")
    circuits, _, calls, cores = K("evaluate").build_circuits(_progs.WRAP.encode(), [sp], core.read_bytes())
    g, m = lm(api("su2plaq.j1.kslink_circuits").build_step(0.37, 0.61)), lm(circuits[0])
    assert (m["cx"], m["t_fixed"], m["n_rot"]) == (g["cx"], g["t_fixed"], g["n_rot"]) == (52518, 68472, 175)
    assert list(calls) == [1] and circuits[0].num_qubits <= 58 and cores[0].num_qubits - 16 <= 29
    assert K("compose").count_core_blocks(circuits[0], cores[0]) == 1


def test_M17_E5_oracle(tmp_path):
    """What a proposer program may ask: the 650 labels, the 16-bit code the core expects for each (recomputed here), the
    conserved corner spins, the 650 x 650 target; the 38 416 KS codes; the 14 link states with their 6-bit codes; the wire
    tables of the register; the Clebsch-Gordan table of each corner in register variables (2j_p, k_p, 2j_n, k_n, 2J, J - M,
    amplitude), equal to the independent table of tests/acceptance/m16/_ref.py including the left-end signs; and the
    reference basis change as a gate list (972 CX) with its wire tables."""
    O = K("oracle")
    core = standin_core(tmp_path)
    sp = spec(core, "class", 3)
    e = K("registry").get(ENC)
    labs = O.labels(sp)
    assert list(labs) == list(e.inner_labels()) and len(labs) == 650
    assert np.array_equal(O.core_codes(sp), np.array([ref12.inner_code(lab) for lab in labs]))
    assert np.array_equal(O.corner_spins(sp), np.array([[int(round(2 * J)) for J in lab[1]] for lab in labs]))
    assert np.array_equal(O.target(sp), api("su2plaq.j1.exact:inner_target")("class", beta=0.61, sigma=ref12.CLASS_ORDER[3]))
    assert np.array_equal(O.codes(sp), ref16.inner_codes()) and len(O.codes(sp)) == N_CODES
    ls = O.link_states()
    assert [(j, mL, mR) for j, mL, mR, _ in ls] == [tuple(float(x) for x in s) for s in ref12.STATES]
    assert [c for *_, c in ls] == list(ref16.LINK_CODES)
    g = O.corner_geometry()
    assert tuple(map(tuple, g["corner_inner"])) == tuple(map(tuple, ref16.CORNER_INNER)) and tuple(g["j_wires"]) == tuple(ref16.J_WIRES)
    assert tuple(g["corner_wires"]) == tuple(ref16.CORNER_WIRES) == _progs.CORNER_WIRES and tuple(g["sign_wires"]) == _progs.SIGN_WIRES
    for c in range(4):
        (lp, ep), (ln, en) = ref16.CORNER_INNER[c]
        want = {}
        for (jp, jn), rows in ref16.corner_table(c).items():
            for mp, mn, J, M, a in rows:
                kp = jp + mp if ep == "L" else jp - mp                # k_L = j + m_L, k_R = j - m_R
                kn = jn + mn if en == "L" else jn - mn
                want[(int(2 * jp), int(round(kp)), int(2 * jn), int(round(kn)), int(2 * J), int(round(J - M)))] = a
        got = {tuple(int(x) for x in row[:6]): float(row[6]) for row in O.corner_cg(c)}
        assert set(got) == set(want) and max(abs(got[k] - want[k]) for k in want) <= 1e-12
    rt = O.reference_basis_change()
    assert tuple(rt["sn_wire"]) == tuple(ref16.SN_WIRE) == _progs.SN_WIRE and tuple(map(tuple, rt["kappa_wire"])) == tuple(ref16.KAPPA_WIRE) == _progs.KAPPA_WIRE
    assert (rt["n_frame"], rt["n_scratch"]) == (4, 13) and abs(rt["phi"] - 2 * ref16.HALF_PHI) <= 1e-15 and abs(rt["phi"] - _progs.PHI) <= 1e-15
    qc = QuantumCircuit(24 + 4 + 13)
    emit(qc, [tuple(op) for op in rt["ops"]])
    m = lm(qc)
    assert m["cx"] == BASIS_CHANGE_CX and m["n_rot"] == 8
    mine = QuantumCircuit(24 + 4 + 13)
    emit(mine, _progs.basis_change_ops())
    assert lm(mine)["cx"] == BASIS_CHANGE_CX                               # the planner's gate list has the production count


def test_M17_A1_angle_rule_linear_or_constant():
    """rho of the KS-link loop (decision Q3 of prompts/503): `robust.linear_or_constant(circuits, pairs)` is true iff every
    gate parameter is c_a alpha + c_b beta (residual <= 1e-9 over the 20 locked pairs and the nominal pair) OR the same
    number at all pairs (spread <= 1e-12); it returns the number of constant non-zero parameters.  The Clebsch-Gordan angle
    is a constant, so the generic test of the other loops (`compress.robust.generic_angle_linear`, no constant allowed)
    fails every KS-link circuit; a parameter with a linear part AND a constant, or a product alpha * beta, fails both."""
    RB, KR = api("su2plaq.compress.robust"), K("robust")
    pairs = [*RB.ANGLE_SET, (0.37, 0.61)]
    assert len(pairs) == 21 and KR.CONST_TOL == 1e-12

    def circuits(f):
        out = []
        for a, b in pairs:
            qc = QuantumCircuit(2)
            for k, th in enumerate(f(a, b)):
                qc.rz(th, k % 2)
            out.append(qc)
        return out

    ok = circuits(lambda a, b: [0.75 * a, -2 * b, _progs.PHI / 2, -_progs.PHI / 2, 0.0, a - 3 * b])
    assert KR.linear_or_constant(ok, pairs)[::2] == (True, 2) and KR.linear_or_constant(ok, pairs)[1] == "ok"
    assert RB.generic_angle_linear(ok, pairs)[0] is False
    assert KR.linear_or_constant(circuits(lambda a, b: [0.75 * a, 1.25 * a + b]), pairs)[::2] == (True, 0)
    for f in (lambda a, b: [a + 0.3], lambda a, b: [a * b], lambda a, b: [0.5, b + 1e-6]):
        assert KR.linear_or_constant(circuits(f), pairs)[0] is False
    assert KR.linear_or_constant([QuantumCircuit(1) for _ in pairs], pairs)[::2] == (True, 0)


def test_M17_L1_stop_rule_and_summary_numbers():
    """Stop constants: at most 4 rounds, stop after 2 rounds without a gain, at most 10 proposer sessions (the budget of the
    LSH wrap loop of M15; prompts/505 §2.7).  `improves` is the M13 / M15 rule: lexicographic (CX, sum of T over the 20 angle
    pairs, rho, qubits), a sum-T difference of at most 20 * N_rot at equal CX, N_rot and T_fixed counted as a tie.
    `summary_numbers`: the three numbers of the report and their differences; the seed is core + 2 * 972 CX."""
    L = K("loop")
    assert (L.STOP_MAX_ROUNDS, L.STOP_NO_GAIN_ROUNDS, L.STOP_MAX_SESSIONS) == (4, 2, 10) and L.BASIS_CHANGE_CX == BASIS_CHANGE_CX
    old = {"cx": 2756, "t_sum": 478240, "rho": 0, "qubits": 46, "n_rot": 337, "t_fixed": 2730}
    assert L.improves(old, None) and not L.improves(None, old) and not L.improves(dict(old), old)
    assert L.improves({**old, "cx": 2755, "t_sum": 10 ** 7}, old)
    assert not L.improves({**old, "t_sum": old["t_sum"] - 20 * 337}, old)                 # inside the synthesis noise
    assert L.improves({**old, "t_sum": old["t_sum"] - 20 * 337 - 1}, old)
    assert L.improves({**old, "t_sum": old["t_sum"] + 5, "qubits": 45}, old) and not L.improves({**old, "rho": 1}, old)
    assert L.improves({**old, "t_fixed": 2700, "t_sum": old["t_sum"] - 1}, old)
    s = L.summary_numbers(812, 2756, 1500)
    assert s == {"core_cx": 812, "wrapped_cx": 2756, "headline_cx": 1500, "native_gain_cx": 1256, "overhead_cx": 688}


def test_M17_L2_seed_program(tmp_path):
    """`loop.SEED_PROGRAM` (written to compress/programs/kslink_j1/seed/000-wrap-general.py by the seed round): family
    `seed`, no parent, passes the program contract, calls the core once, and is valid for the class factor 0 with the
    stand-in core, with the CX count of the reference wrap and no more qubits."""
    L = K("loop")
    assert L.SEED_FAMILY == "seed" and tuple(L.SEED_LABELS) == ("wrap-general",)
    h = K("evaluate").scan_source(L.SEED_PROGRAM)
    assert h["family"] == "seed" and h["parent"] is None and h["summary"]
    core = standin_core(tmp_path)
    sp = spec(core, "class", 0)
    circuits, _, calls, cores = K("evaluate").build_circuits(L.SEED_PROGRAM.encode(), [sp], core.read_bytes())
    ref = K("evaluate").build_circuits(_progs.WRAP.encode(), [sp], core.read_bytes())[0][0]
    assert list(calls) == [1] and lm(circuits[0])["cx"] == lm(ref)["cx"] == lm(cores[0])["cx"] + 2 * BASIS_CHANGE_CX
    assert circuits[0].num_qubits <= ref.num_qubits
    r = run(tmp_path, L.SEED_PROGRAM, core, "class", 0, "trial")
    assert r.valid and r.verdict.total_error <= 1e-10 and r.verdict.method == "composition" and r.metrics["core_calls"] == 1
