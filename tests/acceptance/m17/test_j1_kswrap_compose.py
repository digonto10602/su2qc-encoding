"""M17-C1, V1..V6 — the verdict of the KS-link compression loop at j_max = 1: `su2plaq.j1.kswrap.compose`
(prompts/505 §3; steps 17.1-17.2 of §5; docs/METHODS.md §14.14).

A KS-link wrap is a circuit  post . core . pre  on d[24] + ancillas (no outer register), `core` being one contiguous block
that is gate for gate the pinned spin-network circuit on 16 wires plus its own ancillas.  "Composition verdict" (the planner's
label): pre is simulated on ALL 38 416 inner codes, the core is judged once on the 650 spin-network codes, post is simulated
forward on the basis states that the ideal core can populate, and the product is compared with the target
T_ref^T (V (x) 1_M) T_ref:
    total_error = block + leak_pre + leak_post + core_error + dropped_pre + dropped_post   <= 1e-10,
    block = min(Frobenius norm, sqrt(||E||_1 ||E||_inf)) of E = P M - e^{i phi} Tgt      (two upper bounds of ||E||_2),
    gauss_residual = 4 * total_error                                                     <= 1e-10.
No assumption is made about what pre and post are: a wrap may leave any function of the conserved (J_c, M_c) on spare wires,
and post need not be the inverse of pre.  A circuit without a core block is simulated whole (method "direct").
The tests build circuits from the planner's own gate list of the basis change (`_progs.TRANSCODER_SRC`) and the M12 general
circuit of one class factor as the core; the independent references are those of tests/acceptance/m16/_ref.py.
Cost: one composition verdict simulates 2 x 38 416 inputs through about 1 000 CX: 15-40 s, peak RSS about 1.5 GB."""
import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m16 import _ref as ref16
from tests.acceptance.m16 import _util as util16
from tests.acceptance.m17 import _progs
from tests.acceptance.m17._util import K, N_CODES, assemble, class_core, class_target, emit, good, reference, spare_wire

T = _progs.basis_change_ops()
TI = _progs.inverse(T)
SN = list(_progs.SN_WIRE)
P1, J0 = SN[4], SN[0]                    # corner bit [floor J_0 >= 1]; link bit [j_b >= 1/2]
N1, F0 = _progs.KAPPA_WIRE[0][0], _progs.KAPPA_WIRE[0][2]      # two wires of kappa_0 = J_0 - M_0


def _sig(qc):
    return [(i.operation.name, tuple(float(x) for x in i.operation.params), tuple(qc.find_bit(q).index for q in i.qubits)) for i in qc.data]


def _ops_sig(ops):
    return [("rz", (float(op[1]),), (op[2],)) if op[0] == "rz" else (op[0], (), tuple(op[1:])) for op in ops]


def test_M17_C1_split_wrap():
    """`split_wrap(qc, core)` finds the one block of consecutive gates that is the core's gate list under an injective qubit
    map and returns the gates before and after it, the 16 wires of the core's data qubits and the wires of its ancillas.
    `count_core_blocks`: 1 for the reference wrap, 2 when the core is applied twice, 0 when one rotation angle of the block
    or one gate's qubits differ.  ValueError unless there is exactly one block, and for a core that leaves one of its data
    qubits untouched (the electric layer: its wire map is not defined)."""
    C = K("compose")
    core = class_core(0)
    qc = reference(core)
    assert C.count_core_blocks(qc, core) == 1
    s = C.split_wrap(qc, core)
    assert list(s["wires"]) == SN and s["start"] == len(T) and s["stop"] == len(T) + len(core.data)
    assert _sig(s["pre"]) == _ops_sig(T) and _sig(s["post"]) == _ops_sig(TI)
    assert s["pre"].num_qubits == s["post"].num_qubits == qc.num_qubits
    used = sorted({core.find_bit(q).index for i in core.data for q in i.qubits} - set(range(16)))
    assert list(s["ancilla"]) == [28 + (u - 16) for u in used] and not set(s["ancilla"]) & set(SN)
    twice = reference(core, core_twice=True)
    assert C.count_core_blocks(twice, core) == 2
    with pytest.raises(ValueError):
        C.split_wrap(twice, core)
    none = assemble(T, None, TI)
    assert C.count_core_blocks(none, core) == 0
    with pytest.raises(ValueError):
        C.split_wrap(none, core)
    other = api("su2plaq.j1.spinnet_circuits").build_class(ref12.CLASS_ORDER[0], 0.23)        # same skeleton, other angles
    assert C.count_core_blocks(reference(other), core) == 0
    k = next(i for i, inst in enumerate(core.data) if inst.operation.name == "cx")             # one cx with control and target exchanged
    moved = QuantumCircuit(*core.qregs)
    for i, inst in enumerate(core.data):
        moved.append(inst.operation, list(inst.qubits)[::-1] if i == k else list(inst.qubits))
    assert C.count_core_blocks(reference(moved), core) == 0
    ue = api("su2plaq.j1.spinnet_circuits").build_UE(0.37)                                    # touches the 8 link wires only
    with pytest.raises(ValueError):
        C.split_wrap(reference(ue), ue)


@pytest.mark.parametrize("s", [0, pytest.param(15, marks=pytest.mark.slow)])
def test_M17_V1_reference_wrap(s):
    """The reference wrap (basis change, general circuit of the class factor s, inverse basis change) is exact on all 38 416
    inner codes: method composition, total_error <= 1e-10 with total = block + leak_pre + leak_post + core_error +
    dropped_pre + dropped_post, block = min(Frobenius, sqrt(1-norm x inf-norm)), no leak, core_error = the `evaluate_j1`
    verdict of the core on the 650 codes, certified Gauss bound 4 x total <= 1e-10; 38 416 basis states between core and
    post and 625 = 5^4 patterns of the wires outside the core (the kappa register).  The same circuit against the target at
    -beta is rejected with an error of order one."""
    C = K("compose")
    core, V = class_core(s), class_target(s)
    qc = reference(core)
    cv = api("su2plaq.j1.evaluate:evaluate_j1")(core, api("su2plaq.j1.spinnet:SpinNetJ1")(), V, method="inner_span")
    v = C.evaluate_wrap(qc, core, V, cv)
    assert good(v), (v.reason, v.total_error, v.extra)
    x = v.extra
    assert x["core_error"] == pytest.approx(float(cv.total_error), abs=1e-18) and x["leak_pre"] <= 1e-12 and x["leak_post"] <= 1e-12
    assert x["n_mid"] == N_CODES and x["n_rest"] == 625
    assert x["dropped_pre"] <= 2e-11 and x["dropped_post"] <= 2e-11
    bad = C.evaluate_wrap(qc, core, class_target(s, beta=-0.61))
    assert not bad.ok and bad.total_error > 1e-3


def test_M17_V2_bound_is_honest_and_independent_reference():
    """The composition bound against a direct simulation and a reference that share nothing with it: the whole reference
    wrap of the class factor (1,1,1,1) run on 48 seeded inner codes (36 inside the class support, 12 outside), compared with
    exp(-i beta H_sigma) applied by scipy `expm_multiply` to the electric-basis class Hamiltonian (no label basis, no
    Clebsch-Gordan table, no core/pre/post split).  With the verdict's own global phase:
    || M - phase V ||_2 + leak <= total_error + 1e-12."""
    s = 15
    core, V = class_core(s), class_target(s)
    qc = reference(core)
    v = K("compose").evaluate_wrap(qc, core, V)
    assert good(v)
    keys = util16.sample_keys_in_class(20261203, ref12.CLASS_ORDER[s], 36, 12)
    M, leak = util16.columns(qc, keys)
    R = ref16.reference_columns("class", keys, beta=0.61, sigma=ref12.CLASS_ORDER[s])
    err = float(np.linalg.norm(M - v.phase * R, 2))
    assert err + leak <= v.total_error + 1e-12, (err, leak, v.total_error)
    assert float(np.linalg.norm(M - R, 2)) <= 1e-10               # the wrap carries no global phase either


def _anc(core):
    return K("compose").split_wrap(reference(core), core)["ancilla"][0]


VARIANTS = {
    # name: (gates after T, gates before T^dagger, core wires or None, valid)
    "COPY_CORNER": (lambda c: [("cx", P1, spare_wire(c))], lambda c: [("cx", P1, spare_wire(c))], None, True),
    "PHASE_CORNER": (lambda c: [("s", P1)], lambda c: [("sdg", P1)], None, True),
    "RECODE_M_BY_J": (lambda c: [("ccx", P1, N1, F0)], lambda c: [("ccx", P1, N1, F0)], None, True),
    "HADAMARD_ON_M": (lambda c: [("h", N1)], lambda c: [("h", N1)], None, True),
    "POST_NOT_GATEWISE_INVERSE": (lambda c: [("cx", P1, spare_wire(c))], lambda c: [("x", spare_wire(c)), ("cx", P1, spare_wire(c)), ("x", spare_wire(c))], None, True),
    "COPY_LINK": (lambda c: [("cx", J0, spare_wire(c))], lambda c: [("cx", J0, spare_wire(c))], None, False),
    "PHASE_LINK": (lambda c: [("s", J0)], lambda c: [("sdg", J0)], None, False),
    "RECODE_M_BY_LINK": (lambda c: [("cx", J0, N1)], lambda c: [("cx", J0, N1)], None, False),
    "PHASE_M_NOT_UNDONE": (lambda c: [("z", N1)], lambda c: [], None, False),
    "WRONG_WIRES": (lambda c: [], lambda c: [], [SN[4], SN[1], SN[2], SN[3], SN[0]] + SN[5:], False),
    "DIRTY_CORE_ANCILLA": (lambda c: [("x", _anc(c))], lambda c: [("x", _anc(c))], None, False),
}


@pytest.mark.parametrize("name", sorted(VARIANTS))
def test_M17_V3_whole_step_verdict_decides(name):
    """Class factor (0,0,0,0), reference wrap with one change.  VALID (total_error <= 1e-10) — the freedom of a wrap beyond an
    exact transcoder, all consequences of "the core conserves every J_c and never touches a wire outside its 16 + ancillas":
    a copy of a corner bit kept on a spare wire; a phase S on a corner wire undone after the core; the kappa register
    recoded by a gate controlled on a corner bit; a Hadamard on a kappa wire (superposed garbage: more than 38 416 basis
    states between core and post); a post-circuit that undoes the pre-circuit with a different gate list (x cx x instead of cx).
    INVALID (not ok, error > 1e-3): the same copy / phase / recoding with a LINK bit (the core changes link spins); a phase
    on a kappa wire that is not undone (an M-dependent phase is not a global phase); a link wire and a corner wire of the
    core exchanged; a core ancilla that is not clean when the core starts (reported through leak_pre)."""
    after, before, wires, valid = VARIANTS[name]
    core, V = class_core(0), class_target(0)
    qc = assemble(T + after(core), core, before(core) + TI, wires=wires, n_spare=1)
    v = K("compose").evaluate_wrap(qc, core, V)
    if valid:
        assert good(v), (v.reason, v.total_error, v.extra)
        if name == "HADAMARD_ON_M":
            assert v.extra["n_mid"] > N_CODES
    else:
        assert not v.ok and v.reason != "ok" and v.total_error > 1e-3
        if name == "DIRTY_CORE_ANCILLA":
            assert v.extra["leak_pre"] > 1e-3 and v.reason == "leak"


def test_M17_V4_small_defect_is_resolved():
    """A phase p(1e-6) on one data qubit after the reference wrap of class (0,0,0,0): not ok, and the bound reads the
    defect within the stated window: block_error in (1e-7, 1e-5).  Exact operator-norm distance: between 5e-7 and 1e-6
    (depending on where the fitted global phase falls); the bound sqrt(||E||_1 ||E||_inf) can overestimate it by at most
    sqrt(||Tgt||_1 ||Tgt||_inf) = 4.10 for this target (measured on the prototype: 2.07e-6; Frobenius 5.0e-5, which is why
    the bound is the smaller of the two)."""
    core, V = class_core(0), class_target(0)
    qc = assemble(T, core, TI + [("p", 1e-6, 0)])
    v = K("compose").evaluate_wrap(qc, core, V)
    assert not v.ok and v.reason == "error"
    assert 1e-7 < v.block_error < 1e-5 and v.extra["leak_pre"] <= 1e-12 and v.extra["leak_post"] <= 1e-12


def test_M17_V5_direct_method():
    """A circuit without a core block is simulated whole on the 38 416 codes (method "direct"): the native electric layer
    (8 phases on the 2j wires) is exact for the UE target and wrong (error > 1e-3) for another alpha; the electric layer of
    the spin-network register wrapped by the basis change — its 8 gates do not touch the corner wires, so no wire map
    exists and the evaluator must fall back to the direct method — is exact as well, and an M-dependent phase that is not
    undone is rejected by the direct method too."""
    C = K("compose")
    VE = api("su2plaq.j1.exact:inner_target")("UE", alpha=0.37)
    nat = QuantumCircuit(QuantumRegister(24, "d"))
    for l in range(4):
        nat.p(-0.75 * 0.37, 3 * l)
        nat.p(-1.25 * 0.37, 12 + 3 * l)
    v = C.evaluate_wrap(nat, None, VE)
    assert good(v, "direct") and v.extra["core_error"] == 0.0 and v.extra["leak_pre"] == 0.0 and v.extra["dropped_pre"] == 0.0
    bad = C.evaluate_wrap(nat, None, api("su2plaq.j1.exact:inner_target")("UE", alpha=0.41))
    assert not bad.ok and bad.method == "direct" and bad.total_error > 1e-3
    ue = api("su2plaq.j1.spinnet_circuits").build_UE(0.37)
    w = C.evaluate_wrap(reference(ue), ue, VE)
    assert good(w, "direct")
    w2 = C.evaluate_wrap(assemble(T + [("z", N1)], ue, TI), ue, VE)
    assert not w2.ok and w2.method == "direct" and w2.total_error > 1e-3


@pytest.mark.slow
def test_M17_V6_direct_equals_composition_on_all_codes():
    """The two methods on the same circuit and all 38 416 codes: the reference wrap of class (0,0,0,0) judged by composition
    and, with `core=None`, by the direct simulation of its 3 048 CX: both valid, and the two fitted global phases agree
    within the sum of the two totals (each verdict bounds the distance of the same operator U P to its phase times the
    target, and the target has 2-norm 1).  About 2 minutes."""
    C = K("compose")
    core, V = class_core(0), class_target(0)
    qc = reference(core)
    a, b = C.evaluate_wrap(qc, core, V), C.evaluate_wrap(qc, None, V)
    assert good(a) and good(b, "direct")
    assert abs(abs(a.phase) - 1) <= 1e-12 and abs(abs(b.phase) - 1) <= 1e-12
    assert abs(a.phase - b.phase) <= a.total_error + b.total_error


def test_M17_V7_refusals():
    """ValueError, not a verdict: a circuit with an outer register, or whose first register is not d[24]; a target that is
    not 650 x 650; a target that changes a corner spin J_c (V (x) 1_M is then not defined on the frame; audit 315 N3); a
    circuit with two core blocks.  `target_matrix` applies the same two target checks and returns the 38 416 x 38 416 sparse
    target, which equals the independent reference T^T (V (x) 1) T of tests/acceptance/m16/_ref.py to 1e-12."""
    C = K("compose")
    core, V = class_core(0), class_target(0)
    qc = reference(core)
    with_o = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(32, "o"))
    wrong_d = QuantumCircuit(QuantumRegister(16, "d"), QuantumRegister(8, "anc"))
    for circ in (with_o, wrong_d):
        with pytest.raises(ValueError):
            C.evaluate_wrap(circ, None, V)
    with pytest.raises(ValueError):
        C.evaluate_wrap(qc, core, V[:649, :649])
    labels = util16.labels()
    a = 0
    b = next(k for k in range(650) if labels[k][1] != labels[a][1])
    perm = np.eye(650)
    perm[[a, b]] = perm[[b, a]]
    for f in (lambda: C.evaluate_wrap(qc, core, perm), lambda: C.target_matrix(perm), lambda: C.target_matrix(V[:10, :10])):
        with pytest.raises(ValueError):
            f()
    with pytest.raises(ValueError):
        C.evaluate_wrap(reference(core, core_twice=True), core, V)
    fr = util16.frame()
    want = (fr.T.T @ fr.lift(V) @ fr.T).tocsr()
    got = C.target_matrix(V)
    assert got.shape == (N_CODES, N_CODES) and abs(got - want).max() <= 1e-12
