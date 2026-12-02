"""M15-R1, R2, C1, C2, B1, E1, E2, E3, E4, E5, L1, L2 — machinery of the LSH compression loop at j_max = 1: package
`su2plaq.j1.wrap` (prompts/504 §§3-5, steps 15.1-15.5; docs/METHODS.md §14.13).

"Wrap" (the planner's label): a circuit of the form  post . core . pre  on the 24 LSH data qubits, where `core` is the
PINNED spin-network step circuit (the headline of the M13 loop) placed on 16 data wires chosen by the program, and pre /
post are what the program writes (for the reference wrap: the M14 transcoder and its inverse).  The verdict is the M12
block evaluator `evaluate_j1` with the LSH encoding on the 650 inner codes (method inner_span; the circuit carries no outer
register), so every candidate is checked as a WHOLE step, never as "a correct transcoder".
These tests run before the M13 gate with a stand-in core (the general spin-network program of the M13 seed) and small
kinds (UE, one class factor); the package must not edit or register into any file hashed by M13.
Peak RSS < 1 GB per test; the build workers are subprocesses of about 0.3 GB each."""
import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m15 import _progs
from tests.acceptance.m15._util import ENC, HASH_AT_PLAN, TRANSCODER_CX, W, lm, run, sha, spec, standin_core, write


def test_M15_R1_registry_and_spec(tmp_path):
    """The wrap registry knows `lsh_j1` (core encoding `spinnet_j1`, sparse-engine limit 62 qubits, loop kind step, nominal
    angles (0.37, 0.61)) and returns the M14 encoding object; `default_spec` carries the sha256 of the core program, which
    enters the spec hash (a different core is a different task); kind / sigma rules as in the M13 spec; `core_spec()` is
    the M13 spec of the same kind, angles and class for the core encoding."""
    reg, S = W("registry"), W("spec")
    assert ENC in reg.names()
    i = reg.info(ENC)
    assert (i.core_encoding, i.max_qubits, i.loop_kind, tuple(i.nominal)) == ("spinnet_j1", 62, "step", (0.37, 0.61))
    assert set(i.kinds) == {"step", "UB", "UE", "class"}
    e = reg.get(ENC)
    assert (e.name, e.n_data, len(e.inner_codes())) == ("lsh_j1", 24, 650) and reg.get(ENC) is e
    with pytest.raises(ValueError):
        reg.info("spinnet_j1")
    s1, s2 = S.default_spec(ENC, "step", core_sha256="a" * 64), S.default_spec(ENC, "step", core_sha256="b" * 64)
    assert (s1.encoding, s1.kind, s1.alpha, s1.beta, s1.sigma, s1.tol_err, s1.eps) == (ENC, "step", 0.37, 0.61, None, 1e-10, 1e-6)
    assert s1.sha256() != s2.sha256() and s1.sha256() == S.default_spec(ENC, "step", core_sha256="a" * 64).sha256()
    assert s1.with_angles(0.91, 0.23).core_sha256 == "a" * 64 and s1.peak_qubit_cap() == 62
    assert [tuple(p) for p in s1.alt_angles] == [(0.91, 0.23), (1.70, 1.00)]
    for bad in (dict(kind="nope"), dict(kind="class"), dict(kind="class", sigma=16), dict(kind="step", sigma=3)):
        with pytest.raises(ValueError):
            S.WrapSpec(encoding=ENC, alpha=0.37, beta=0.61, **bad)
    c = S.default_spec(ENC, "class", 5, core_sha256="a" * 64).with_angles(0.91, 0.23).core_spec()
    assert type(c) is api("su2plaq.j1.compress.spec:J1Spec") and (c.encoding, c.kind, c.sigma, c.alpha, c.beta) == ("spinnet_j1", "class", 5, 0.91, 0.23)


def test_M15_R2_hashes_are_isolated():
    """Nothing of M15 touches a hash that an existing archive records: the shared `provenance.code_hash()` is the plan-time
    constant; the M13 registry does not know `lsh_j1` and none of its evaluator files lies in the wrap package or is the LSH
    module (the M13 archive cannot go stale through M15); the wrap hash covers everything the M13 hash covers (the core is
    built and judged by that code) plus the LSH encoding and the six wrap modules that decide a verdict or a metric."""
    assert api("su2plaq.compress.provenance:code_hash")() == HASH_AT_PLAN
    jreg, wreg = api("su2plaq.j1.compress.registry"), W("registry")
    assert ENC not in jreg.names()
    m13 = [p.resolve() for p in jreg.evaluator_files("spinnet_j1")]
    assert not [p for p in m13 if "wrap" in p.parts or p.name in ("lsh.py", "lsh_circuits.py")]
    mine = [p.resolve() for p in wreg.evaluator_files(ENC)]
    assert set(m13) <= set(mine) and len(mine) == len(set(mine))
    names = {(p.parent.name, p.name) for p in mine}
    assert ("j1", "lsh.py") in names
    assert {("wrap", f) for f in ("registry.py", "spec.py", "core.py", "builder.py", "oracle.py", "evaluate.py")} <= names
    h = wreg.code_hash(ENC)
    assert len(h) == 64 and h != jreg.code_hash("spinnet_j1") and h != HASH_AT_PLAN


def test_M15_C1_strip_outer():
    """`core.strip_outer(qc)`: a spin-network circuit on d[16], o[16], ancillas that touches no outer qubit becomes the
    same gate list on d[16] + a[n] (equal, gate for gate and angle for angle, to the circuit built without the outer
    register); a circuit with one gate on an outer qubit — even as a control only — is refused (ValueError: the outer
    register of another encoding is a different register, an outer-reading core cannot be wrapped); so is a circuit
    without d[16]."""
    SC, strip = api("su2plaq.j1.spinnet_circuits"), W("core").strip_outer
    sigma = ref12.CLASS_ORDER[0]
    with_o, without = SC.build_class(sigma, 0.61, with_outer=True), SC.build_class(sigma, 0.61)
    got = strip(with_o)
    assert got.qregs[0].name == "d" and got.qregs[0].size == 16 and "o" not in [r.name for r in got.qregs]
    sig = lambda q: [(i.operation.name, tuple(q.find_bit(b).index for b in i.qubits), tuple(float(x) for x in i.operation.params)) for i in q.data]
    assert sig(got) == sig(without) and got.num_qubits == without.num_qubits
    bad = with_o.copy()
    bad.cz(16, 0)
    with pytest.raises(ValueError):
        strip(bad)
    with pytest.raises(ValueError):
        strip(QuantumCircuit(QuantumRegister(24, "d")))


def test_M15_C2_core_circuits_through_the_m13_worker(tmp_path):
    """`core.core_circuits(source, specs)` builds the core program with the M13 build worker (the frozen module, imported)
    at the wrap specs and strips the outer register: for the stand-in core and the class factor 0 at two angle pairs the
    results are exact spin-network circuits for that class factor (M12 evaluator, 650 codes, total_error <= 1e-10) with
    one skeleton and different angles."""
    core = standin_core(tmp_path)
    sp = spec(core, "class", 0)
    specs = [sp, sp.with_angles(0.91, 0.23)]
    circs = W("core").core_circuits(core.read_bytes(), specs)
    assert len(circs) == 2 and all(c.qregs[0].size == 16 and "o" not in [r.name for r in c.qregs] for c in circs)
    ev, SN = api("su2plaq.j1.evaluate:evaluate_j1"), api("su2plaq.j1.spinnet:SpinNetJ1")()
    for c, s in zip(circs, specs):
        v = ev(c, SN, api("su2plaq.j1.exact:inner_target")("class", beta=s.beta, sigma=ref12.CLASS_ORDER[0]))
        assert v.ok and v.total_error <= 1e-10 and v.method == "inner_span"
    sk = lambda q: [(i.operation.name, tuple(q.find_bit(b).index for b in i.qubits)) for i in q.data]
    assert sk(circs[0]) == sk(circs[1])
    assert W("core").sha256(core.read_bytes()) == sha(core)


def test_M15_B1_builder_and_core_macro(tmp_path):
    """`Builder(spec)`: 24 fixed qubits, register d and the four site registers (site c = the six qubits of the 'in' site
    of corner c: 3c, 3c+1, 3c+2 and the same + 12), no outer register; `core(wires)` appends the installed core with its
    data qubit s on wires[s] and its ancillas on fresh ancillas that are free again afterwards; BuilderError without an
    installed core, for fewer than 16 wires, a repeated wire, or a wire that is not a data qubit."""
    WB = W("builder")
    core = standin_core(tmp_path)
    sp = spec(core, "class", 0)
    b = WB.Builder(sp)
    assert b.reg("d") == list(range(24)) and b.n_fixed == 24 and b.reg("site2") == [6, 7, 8, 18, 19, 20]
    with pytest.raises(WB.BuilderError):
        b.reg("o")
    with pytest.raises(WB.BuilderError):
        b.core(list(range(16)))
    qc = api("su2plaq.j1.spinnet_circuits").build_class(ref12.CLASS_ORDER[0], sp.beta)
    WB.set_core(sp, qc)
    wires = list(range(8, 24))
    b.core(wires)
    out = b.circuit()
    n_anc = qc.num_qubits - 16
    assert b.core_calls == 1 and out.num_qubits == 24 + n_anc and b.peak_qubits == 24 + n_anc
    m = {s: wires[s] for s in range(16)}
    m.update({16 + k: 24 + k for k in range(n_anc)})
    want = [(i.operation.name, tuple(m[qc.find_bit(q).index] for q in i.qubits)) for i in qc.data]
    assert [(i.operation.name, tuple(out.find_bit(q).index for q in i.qubits)) for i in out.data] == want
    assert sorted(b.alloc(n_anc)) == list(range(24, 24 + n_anc))             # the core's ancillas were freed
    for bad in (list(range(15)), [0] * 16, list(range(9, 25))):
        with pytest.raises(WB.BuilderError):
            b.core(bad)


@pytest.mark.parametrize("kind", ["UE", "class"])
def test_M15_E1_reference_wrap_is_exact(kind, tmp_path):
    """The reference wrap (M14 transcoder, core, inverse) of the stand-in core, full mode: valid at the nominal and the two
    alternate angle pairs with one skeleton, verdict on the 650 LSH inner codes by method inner_span with
    total_error <= 1e-10, no outer bit read; exactly one core call; CX = CX(core) + 2 * 252 and the same rotations as the
    core (the transcoder is a classical circuit); the transcoder count 252 is the M14 production value."""
    core = standin_core(tmp_path)
    r = run(tmp_path, _progs.WRAP, core, kind, 0, "full")
    assert r.valid and r.reason == "ok" and r.skeleton_equal and len(r.verdicts_alt) == 2
    for v in [r.verdict] + list(r.verdicts_alt):
        assert v.ok and v.certified and v.method == "inner_span" and v.n_inputs == 650 and v.outer_bits_read == 0 and v.total_error <= 1e-10
    sp = spec(core, kind, 0)
    c = W("core").core_circuits(core.read_bytes(), [sp])[0]
    lc = lm(c)
    assert lm(api("su2plaq.j1.lsh_circuits").transcoder())["cx"] == TRANSCODER_CX
    assert r.metrics["core_calls"] == 1 and r.metrics["cx"] == lc["cx"] + 2 * TRANSCODER_CX and r.metrics["n_rot"] == lc["n_rot"]
    assert r.metrics["qubits"] <= 24 + 1 + (c.num_qubits - 16) and r.program_sha256 == sha(tmp_path / "prog.py")


@pytest.mark.parametrize("name,valid,reason", [
    ("NO_INVERSE", False, None), ("WRONG_WIRES", False, None), ("TWO_CORES", False, None),
    ("COPY_CORNER", True, "ok"), ("COPY_LINK", False, None),
    ("BAD_IMPORT", False, "contract"), ("FORBIDDEN_PROJECT_IMPORT", False, "contract")])
def test_M15_E2_whole_step_verdict_decides(name, valid, reason, tmp_path):
    """Every candidate is judged as a whole circuit (class factor 0 with the stand-in core, nominal angles):
    - without the inverse transcoder, with two core wires exchanged, or with the core applied twice: invalid;
    - a copy of a CORNER bit left on a spare wire while the core runs: valid — the corner spins J_c are conserved by every
      class factor, so garbage that is a function of them is restored unchanged (the freedom a wrap program has beyond an
      exact transcoder);
    - the same with a LINK bit: invalid — the core changes link spins, the copy no longer matches;
    - a program that imports `os`, or a project module other than `su2plaq.j1.wrap.oracle` / `.builder`: contract error
      (no circuit is built)."""
    core = standin_core(tmp_path)
    r = run(tmp_path, getattr(_progs, name), core, "class", 0, "trial")
    assert r.valid is valid
    if reason is not None:
        assert r.reason == reason
    if valid:
        assert r.verdict.total_error <= 1e-10 and r.metrics["core_calls"] == 1
    elif reason is None:
        assert r.reason != "ok" and r.verdict is not None and (not r.verdict.ok)
        assert r.verdict.total_error > 1e-3


def test_M15_E3_native_program_and_core_checks(tmp_path):
    """A program need not use the core: the native electric layer in loop numbers is valid for kind UE with 0 core calls,
    no ancilla and 4 controlled phases (cost: 8 CX).  `evaluate_program` refuses a core file whose sha256 is not the one
    in the spec (ValueError) and a mode other than trial / full (ValueError); a spec with `max_qubits` below the circuit's
    size gives reason `max_qubits`; the M13 seed 'general+polish' gate list (which addresses the outer register) is not
    needed anywhere."""
    core = standin_core(tmp_path)
    r = run(tmp_path, _progs.NATIVE_UE, core, "UE", None, "full")
    assert r.valid and r.metrics["core_calls"] == 0 and r.metrics["qubits"] == 24 and r.metrics["cx"] == 8
    assert all(v.total_error <= 1e-10 for v in [r.verdict] + list(r.verdicts_alt))
    other = write(tmp_path, "other-core.py", core.read_text() + "\n# changed\n")
    prog = write(tmp_path, "p.py", _progs.WRAP)
    with pytest.raises(ValueError):
        W("evaluate").evaluate_program(prog, spec(core, "UE"), "trial", core=other)
    with pytest.raises(ValueError):
        W("evaluate").evaluate_program(prog, spec(core, "UE"), "fast", core=core)
    r = run(tmp_path, _progs.WRAP, core, "class", 0, "trial", max_qubits=30)
    assert not r.valid and r.reason == "max_qubits"


@pytest.mark.slow
def test_M15_E4_wrap_of_the_general_step_equals_m14(tmp_path):
    """Kind step with the stand-in core (the general spin-network step, 50 574 CX): the reference wrap is valid at the
    nominal pair (total_error <= 1e-10) and has exactly the CX count, fixed T count and rotations of the M14 general LSH
    step `lsh_circuits.build_step` — the wrap machinery reproduces M14 (51 078 CX)."""
    core = standin_core(tmp_path)
    r = run(tmp_path, _progs.WRAP, core, "step", None, "trial")
    assert r.valid and r.verdict.total_error <= 1e-10
    g = lm(api("su2plaq.j1.lsh_circuits").build_step(0.37, 0.61))
    assert (r.metrics["cx"], r.metrics["t_fixed"], r.metrics["n_rot"]) == (g["cx"], g["t_fixed"], g["n_rot"])


def test_M15_E5_oracle(tmp_path):
    """What a proposer program may ask: the 650 labels and LSH codes (those of the M14 encoding), the 16-bit code the core
    expects for each label (the M12 spin-network code, recomputed here from the label), the conserved corner spins 2 J_c,
    the 650 x 650 target of the spec, and the reference transcoder as a gate list with its wire tables (252 CX)."""
    O = W("oracle")
    core = standin_core(tmp_path)
    sp = spec(core, "class", 3)
    e = W("registry").get(ENC)
    labs = O.labels(sp)
    assert list(labs) == list(e.inner_labels()) and np.array_equal(O.codes(sp), np.asarray(e.inner_codes()))
    assert np.array_equal(O.core_codes(sp), np.array([ref12.inner_code(lab) for lab in labs]))
    assert np.array_equal(O.corner_spins(sp), np.array([[int(round(2 * J)) for J in lab[1]] for lab in labs]))
    V = api("su2plaq.j1.exact:inner_target")("class", beta=0.61, sigma=ref12.CLASS_ORDER[3])
    assert np.array_equal(O.target(sp), V)
    rt = O.reference_transcoder()
    LC = api("su2plaq.j1.lsh_circuits")
    assert tuple(rt["sn_wire"]) == tuple(LC.SN_WIRE) and len(rt["spare"]) == 8 and not set(rt["spare"]) & set(rt["sn_wire"])
    cost = {"cx": 1, "ccx": 6, "rccx": 3, "x": 0}
    assert sum(cost[op[0]] for op in rt["ops"]) == TRANSCODER_CX


def test_M15_L1_stop_rule_and_summary_numbers():
    """Stop constants of this loop: at most 4 rounds, stop after 2 rounds without a gain, at most 10 proposer sessions
    (half of M13's 8 / 3 / 20: the part of the circuit that is open here, the two transcoders, is a third of the CX count;
    prompts/504 §5).  `improves` is the M13 rule: lexicographic (CX, sum of T over the 20 angle pairs, rho, qubits), with
    a sum-T difference of at most 20 * N_rot at equal CX, N_rot and T_fixed counted as a tie.  `summary_numbers`: the
    three numbers of the report and their differences."""
    L = W("loop")
    assert (L.STOP_MAX_ROUNDS, L.STOP_NO_GAIN_ROUNDS, L.STOP_MAX_SESSIONS) == (4, 2, 10)
    old = {"cx": 1532, "t_sum": 438720, "rho": 0, "qubits": 37, "n_rot": 330, "t_fixed": 1184}
    assert L.improves(old, None) and not L.improves(None, old) and not L.improves(dict(old), old)
    assert L.improves({**old, "cx": 1531, "t_sum": 10 ** 7}, old)
    assert not L.improves({**old, "t_sum": old["t_sum"] - 20 * 330}, old)                 # inside the synthesis noise
    assert L.improves({**old, "t_sum": old["t_sum"] - 20 * 330 - 1}, old)
    assert L.improves({**old, "t_sum": old["t_sum"] + 5, "qubits": 36}, old) and not L.improves({**old, "rho": 1}, old)
    assert L.improves({**old, "t_fixed": 1100, "t_sum": old["t_sum"] - 1}, old)
    s = L.summary_numbers(1028, 1532, 1400)
    assert s == {"core_cx": 1028, "wrapped_cx": 1532, "headline_cx": 1400, "native_gain_cx": 132, "overhead_cx": 372}


def test_M15_L2_seed_program(tmp_path):
    """`loop.SEED_PROGRAM` (written to compress/programs/lsh_j1/seed/000-wrap-general.py by the seed round): family
    `seed`, no parent, passes the program contract, calls the core once, and is valid for the class factor 0 with the
    stand-in core with the CX count of the reference wrap and no more qubits than 24 + 1 + (core ancillas)."""
    L = W("loop")
    assert L.SEED_FAMILY == "seed" and tuple(L.SEED_LABELS) == ("wrap-general",)
    h = W("evaluate").scan_source(L.SEED_PROGRAM)
    assert h["family"] == "seed" and h["parent"] is None and h["summary"]
    core = standin_core(tmp_path)
    r = run(tmp_path, L.SEED_PROGRAM, core, "class", 0, "trial")
    ref = run(tmp_path, _progs.WRAP, core, "class", 0, "trial")
    assert r.valid and r.verdict.total_error <= 1e-10 and r.metrics["core_calls"] == 1
    assert r.metrics["cx"] == ref.metrics["cx"] and r.metrics["qubits"] <= ref.metrics["qubits"]
