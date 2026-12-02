"""M14-T1, E1, E2, W1, B1, B2, S1, S2, V1 — transcoder and general circuits of the LSH encoding at j_max = 1 (prompts/502
§3.4-3.6, steps 14.4-14.7; docs/METHODS.md §14.11).

General circuit of this encoding = T^dagger C_sn T: the transcoder T (a reversible classical circuit, no rotation) maps
every LSH inner code to the spin-network inner code of the same label, placed on the 16 wires `SN_WIRE` of the LSH data
register; C_sn is the M12 spin-network circuit acting on those wires.  The electric layer alone is built natively.
Same step as M12: U_B(beta) U_E(alpha), U_B the ordered 16-class product (prompts/500 Q1), so the same 650 x 650 targets.

Verdicts: `su2plaq.j1.evaluate.evaluate_j1` with the LSH encoding object, method `inner_span` (650 inputs; exact for a
circuit that touches no outer qubit).  The circuit WITH the 24 outer qubits has 24 + 24 + 29 = 77 qubits, beyond the 62-bit
key of the sparse simulator, so it is never simulated: S2 proves instead that it is gate for gate the verified circuit and
touches no outer qubit.  Exact-angle rule (docs/METHODS.md §6): total_error <= 1e-10, Gauss <= 1e-10, ancilla weight <= 1e-20.
Planner prototype (scratch/planner/j1/shim2/proto/lsh_circuits.py at commit 26d3dc2): transcoder 252 CX, 260 fixed T,
1 ancilla; step 51 078 CX, 159 rotations, 66 680 fixed T, 53 qubits, total_error 2.1e-11, 14 s per verdict, peak RSS 0.44 GB.
Peak RSS of this file: < 1 GB per test."""
import functools

import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from tests.acceptance._api import api, op_norm_after_phase
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m14 import _ref

ALLOWED = {"x", "z", "h", "s", "sdg", "t", "tdg", "rz", "p", "cx", "cz", "ccx", "rccx", "ccz", "swap", "ch", "crz", "crx", "cp"}
ANGLES = ((0.37, 0.61), (0.91, 0.23), (1.70, 1.00))
DATA_MASK = (1 << 24) - 1


@functools.lru_cache(maxsize=None)
def _enc():
    return api("su2plaq.j1.lsh:LSHJ1")()


def _circ():
    return api("su2plaq.j1.lsh_circuits")


def _sn():
    return api("su2plaq.j1.spinnet_circuits")


def _ev(qc, target, **kw):
    return api("su2plaq.j1.evaluate:evaluate_j1")(qc, _enc(), target, **kw)


def _run(qc, codes):
    b = api("su2plaq.evaluate.sparse_sim:run_batch")(qc, np.asarray(codes, dtype=np.int64))
    return b


def _lm(qc):
    return api("su2plaq.metrics.logical:logical_metrics")(qc)


def _ops(qc):
    return {inst.operation.name for inst in qc.data}


def _skeleton(qc):
    return [(inst.operation.name, tuple(qc.find_bit(q).index for q in inst.qubits)) for inst in qc.data]


def _rot(qc):
    return [(inst.operation.name, tuple(qc.find_bit(q).index for q in inst.qubits), float(inst.operation.params[0]))
            for inst in qc.data if inst.operation.params]


def _touched(qc):
    return {qc.find_bit(q).index for inst in qc.data for q in inst.qubits}


def _good(v):
    return v.ok and v.certified and v.engine == "sparse" and v.method == "inner_span" and v.n_inputs == 650 \
        and v.outer_bits_read == 0 and v.total_error <= 1e-10 and v.leak_amplitude <= 1e-10 \
        and v.dirty_ancilla <= 1e-20 and v.gauss_residual <= 1e-10


def _images():
    """LSH inner codes (label order) and the spin-network pattern of the same labels on the wires SN_WIRE."""
    wire = tuple(_circ().SN_WIRE)
    assert len(wire) == 16 and len(set(wire)) == 16 and all(0 <= w < 24 for w in wire)
    labels = _enc().inner_labels()
    codes = np.array([_ref.code_of_label(lab) for lab in labels], dtype=np.int64)
    img = np.array([sum(b << wire[s] for s, b in enumerate(_ref.spinnet_image(lab))) for lab in labels], dtype=np.int64)
    return codes, img


def test_M14_T1_transcoder():
    """`transcoder()` on register d[24] (+ ancillas): every one of the 650 LSH inner codes goes to ONE basis state — the
    spin-network code of the same label (bit l = [j_l >= 1/2], 4 + c = [floor J_c >= 1], 8 + l = [j_l = 1],
    12 + c = [floor J_c = 2], recomputed from the label) on the wires SN_WIRE, zeros on the eight spare data wires and on
    the ancillas — with one common phase (1e-12: a reversible classical circuit has amplitudes exactly 1; relative-phase
    Toffolis must cancel in pairs).  `transcoder(inverse=True)` undoes it.  No rotation gate, allowed gates only.
    Cost guard: CX <= 600 and at most 4 ancillas (prototype 252 CX, 1 ancilla; the guard keeps the transcoder below 2.5 %
    of the 50 574 CX of the step it wraps, so the 'general' row of this encoding stays a statement about the step)."""
    C = _circ()
    codes, img = _images()
    T, Ti = C.transcoder(), C.transcoder(inverse=True)
    for qc in (T, Ti):
        assert qc.qregs[0].name == "d" and qc.qregs[0].size == 24 and "o" not in [r.name for r in qc.qregs]
        assert _ops(qc) <= ALLOWED and not _rot(qc)
    assert len(set(img.tolist())) == 650
    b = _run(T, codes)
    assert len(b.keys) == 650 and sorted(b.cols.tolist()) == list(range(650))
    o = np.argsort(b.cols)
    assert np.array_equal(b.keys[o], img)                          # also: spare wires and ancillas are 0
    assert np.abs(b.amps[o] - b.amps[o][0]).max() <= 1e-12 and abs(abs(b.amps[0]) - 1) <= 1e-12
    b = _run(Ti, img)
    o = np.argsort(b.cols)
    assert len(b.keys) == 650 and np.array_equal(b.keys[o], codes) and np.abs(b.amps[o] - b.amps[o][0]).max() <= 1e-12
    lm = _lm(T)
    assert 0 < lm["cx"] <= 600 and lm["n_rot"] == 0 and T.num_qubits - 24 <= 4
    assert _lm(Ti)["cx"] == lm["cx"]
    To = C.transcoder(with_outer=True)
    assert [r.name for r in To.qregs][:2] == ["d", "o"] and To.qregs[1].size == 24 and not (_touched(To) & set(range(24, 48)))


@pytest.mark.parametrize("alpha", [0.37, 0.91])
def test_M14_E1_electric_layer(alpha):
    """Native `build_UE(alpha)`: register d[24] only, no ancilla, diagonal; exact against the 'UE' target.  Link n(c) has
    N = l_pn + l_nv and j (j + 1) = 3/4 (a_1 + b_1) + 5/4 (a_2 + b_2) + 1/2 a_1 b_1 on the thermometer bits of the two loop
    numbers (valid for N <= 2), i.e. 16 phase gates and 4 controlled phases.  Signs tested on single-link patterns:
    l_pn = 1 -> e^{-3 i alpha / 4};  l_pn = 2 -> e^{-2 i alpha};  l_pn = l_nv = 1 -> e^{-2 i alpha}.
    Cost guard CX <= 16, rotations <= 40 (prototype 8 and 28): the layer is built in LSH variables, not by wrapping
    (wrapping would cost two transcoders, 504 CX, for a diagonal layer)."""
    enc = _enc()
    qc = _circ().build_UE(alpha)
    assert [r.name for r in qc.qregs] == ["d"] and qc.num_qubits == 24 and _ops(qc) <= ALLOWED
    assert _good(_ev(qc, enc.inner_target("UE", alpha=alpha)))
    assert not _ev(qc, enc.inner_target("UE", alpha=-alpha)).ok
    lm = _lm(qc)
    assert lm["cx"] <= 16 and lm["n_rot"] <= 40 and lm["t_fixed"] == 0
    probe = np.array([0b1, (1 << 12) | 1, 0b11], dtype=np.int64)
    b = _run(qc, probe)
    o = np.argsort(b.cols)
    assert np.array_equal(b.keys[o], probe)
    want = np.exp(-1j * alpha * np.array([0.75, 2.0, 2.0]))
    assert np.abs(b.amps[o] - want).max() <= 1e-12
    with pytest.raises(ValueError):
        _circ().build_UE(alpha, include_outer_electric=True)        # needs with_outer=True


def test_M14_E2_outer_electric_row():
    """The separate outer row: `build_UE(alpha, with_outer=True, include_outer_electric=True)` on d[24] + o[24] is diagonal
    and multiplies each of the 65 250 physical codes by exp(-i alpha (E_inner + E_outer)), the electric energies read from
    the code in LSH variables (`_ref.electric_inner`, `_ref.electric_outer`: outer links at legs 1 and 2 of the 'out'
    sites).  Checked directly with the sparse simulator on every physical code (the block evaluator's `physical` assembly
    assumes the 16-bit spin-network register); amplitudes to 1e-12 (products of at most 56 unit phases)."""
    alpha = 0.37
    qc = _circ().build_UE(alpha, with_outer=True, include_outer_electric=True)
    assert [r.name for r in qc.qregs] == ["d", "o"] and qc.num_qubits == 48
    codes = _ref.physical_codes()
    assert codes.shape == (65250,)
    b = _run(qc, codes)
    o = np.argsort(b.cols)
    assert len(b.keys) == 65250 and np.array_equal(b.keys[o], codes)
    E = np.array([_ref.electric_inner(u[0]) + _ref.electric_outer(u[1]) for u in map(_ref.unpack, codes.tolist())])
    assert np.abs(b.amps[o] - np.exp(-1j * alpha * E)).max() <= 1e-12
    assert len(set(np.round(E, 9))) > 10
    inner_only = _circ().build_UE(alpha, with_outer=True)
    assert _touched(inner_only) <= set(range(24))


def test_M14_W1_wrap_spinnet():
    """`wrap_spinnet(C)` = T^dagger C T for any spin-network circuit C on d[16] (+ ancillas): the empty circuit gives the
    identity, the spin-network electric layer gives U_E, the spin-network class factor of sigma = 0000 (a circuit WITH
    ancillas) gives that class factor; a wrong core is rejected with error > 1e-3; a circuit that carries the 16-qubit
    spin-network outer register is refused (ValueError): the outer register of this encoding has 24 qubits."""
    C, SC, enc = _circ(), _sn(), _enc()
    empty = QuantumCircuit(QuantumRegister(16, "d"))
    assert _good(_ev(C.wrap_spinnet(empty), np.eye(650, dtype=complex)))
    w = C.wrap_spinnet(SC.build_UE(0.37))
    assert w.qregs[0].name == "d" and w.qregs[0].size == 24 and "o" not in [r.name for r in w.qregs]
    assert _good(_ev(w, enc.inner_target("UE", alpha=0.37)))
    bad = _ev(w, enc.inner_target("UE", alpha=0.91))
    assert not bad.ok and bad.block_error > 1e-3
    sigma = ref12.CLASS_ORDER[0]
    core = SC.build_class(sigma, 0.61)
    assert core.num_qubits > 16
    assert _good(_ev(C.wrap_spinnet(core), enc.inner_target("class", beta=0.61, sigma=sigma)))
    wo = C.wrap_spinnet(SC.build_UE(0.37), with_outer=True)
    assert [r.name for r in wo.qregs][:2] == ["d", "o"] and wo.qregs[1].size == 24 and not (_touched(wo) & set(range(24, 48)))
    with pytest.raises(ValueError):
        C.wrap_spinnet(SC.build_UE(0.37, with_outer=True))


@pytest.mark.parametrize("s", range(16))
def test_M14_B1_class_factor(s):
    """build_class(sigma, beta) = exp(-i beta H_sigma) exactly on the 650 LSH inner codes: direct 650 x 650 block from the
    sparse simulator (1e-10, leak weight <= 1e-12) and through the evaluator; allowed gates only; gate skeleton independent
    of beta and every rotation angle proportional to beta (ratio equal at two values to 1e-9); beta -> -beta rejected."""
    enc = _enc()
    sigma = ref12.CLASS_ORDER[s]
    q1, q2 = _circ().build_class(sigma, 0.61), _circ().build_class(sigma, 0.23)
    assert q1.qregs[0].name == "d" and q1.qregs[0].size == 24 and _ops(q1) <= ALLOWED
    assert _skeleton(q1) == _skeleton(q2)
    r1, r2 = _rot(q1), _rot(q2)
    assert len(r1) >= 1 and all(abs(a / 0.61 - b / 0.23) <= 1e-9 for (_, _, a), (_, _, b) in zip(r1, r2))
    codes = np.asarray(enc.inner_codes(), dtype=np.int64)
    batch = _run(q1, codes)
    M, leak = api("su2plaq.evaluate.sparse_sim:encoded_block")(batch, codes, 650, code_mask=DATA_MASK)
    V = enc.inner_target("class", beta=0.61, sigma=sigma)
    assert leak.max() <= 1e-12 and op_norm_after_phase(M, V) <= 1e-10
    assert _good(_ev(q1, V))
    assert not _ev(q1, enc.inner_target("class", beta=-0.61, sigma=sigma)).ok


@pytest.mark.parametrize("beta", [0.61, pytest.param(0.23, marks=pytest.mark.slow), pytest.param(1.0, marks=pytest.mark.slow)])
def test_M14_B2_magnetic_layer(beta):
    """build_UB(beta) = U_15 ... U_0 exactly on the 650 inner codes.  Rejected with error > 1e-3: the exact exponential
    exp(-i beta K) (split error 0.10 / 0.67 / 1.47 at beta = 0.23 / 0.61 / 1.0), the reversed class order, beta -> -beta."""
    enc = _enc()
    exact = api("su2plaq.j1.exact")
    qc = _circ().build_UB(beta)
    assert qc.qregs[0].name == "d" and qc.qregs[0].size == 24 and "o" not in [r.name for r in qc.qregs] and _ops(qc) <= ALLOWED
    assert _good(_ev(qc, enc.inner_target("UB", beta=beta)))
    rev = np.eye(650, dtype=complex)
    for sigma in reversed(ref12.CLASS_ORDER):
        rev = exact.inner_target("class", beta=beta, sigma=sigma) @ rev
    for wrong in (exact.inner_target("UBexact", beta=beta), exact.inner_target("UB", beta=-beta), rev):
        w = _ev(qc, wrong)
        assert not w.ok and w.block_error > 1e-3


@pytest.mark.parametrize("pair", [0, pytest.param(1, marks=pytest.mark.slow), pytest.param(2, marks=pytest.mark.slow)])
def test_M14_S1_step(pair):
    """build_step(alpha, beta) = U_B(beta) U_E(alpha) (electric layer first) exactly, at the nominal pair and (slow) the two
    alternates; the reversed product U_E U_B is rejected (error > 1e-3)."""
    enc = _enc()
    a, b = ANGLES[pair]
    qc = _circ().build_step(a, b)
    assert _ops(qc) <= ALLOWED and qc.num_qubits <= 62
    assert _good(_ev(qc, enc.inner_target("step", alpha=a, beta=b))), (a, b)
    w = _ev(qc, enc.inner_target("UE", alpha=a) @ enc.inner_target("UB", beta=b))
    assert not w.ok and w.block_error > 1e-3


def test_M14_S2_skeleton_angles_and_outer_register():
    """One gate skeleton at the three angle pairs; every rotation angle is c_alpha alpha + c_beta beta with constant
    coefficients and no constant term (fitted on two pairs, reproduced on the third to 1e-9).  With the outer register:
    registers d[24], o[24], then ancillas; no gate touches an outer qubit; after removing the 24 idle outer wires the gate
    list is identical to the verified circuit without the register (so the 650-input verdict of S1 is a verdict on all
    65 250 physical states: every outer block is a restriction of the inner target, docs/METHODS.md §14.6)."""
    circs = [_circ().build_step(a, b) for a, b in ANGLES]
    assert all(_skeleton(q) == _skeleton(circs[0]) for q in circs)
    th = np.array([[x for _, _, x in _rot(q)] for q in circs])              # (3 pairs, n_rot)
    assert th.shape[1] >= 1
    coef = np.linalg.solve(np.array(ANGLES[:2]), th[:2])                     # (c_alpha, c_beta) per rotation
    assert np.abs(np.array(ANGLES[2]) @ coef - th[2]).max() <= 1e-9
    a, b = ANGLES[0]
    qo = _circ().build_step(a, b, with_outer=True)
    assert [r.name for r in qo.qregs][:2] == ["d", "o"] and qo.qregs[0].size == 24 and qo.qregs[1].size == 24
    assert not (_touched(qo) & set(range(24, 48)))
    shift = lambda i: i if i < 24 else i - 24
    assert [(n, tuple(shift(i) for i in q)) for n, q in _skeleton(qo)] == _skeleton(circs[0])
    assert [x for _, _, x in _rot(qo)] == [x for _, _, x in _rot(circs[0])]
    lay = _enc().layout_of(qo)
    assert lay.data == list(range(24)) and lay.outer == list(range(24, 48)) and lay.ancilla == list(range(48, qo.num_qubits))


def test_M14_V1_evaluator_is_discriminating_for_this_encoding():
    """The M12 block evaluator, used unmodified with the LSH encoding object, rejects what it must: the transcoder alone
    (leaves the code space); a wrapped electric layer followed by one extra phase of 1e-6 on d[0] (error in (1e-7, 2e-6):
    after the best global phase the operator-norm error of a single phase theta on one bit is 2 sin(theta / 4) = 5e-7);
    an ancilla left in |1>; a bit flip on a spare wire (not a code word)."""
    C, enc = _circ(), _enc()
    V = enc.inner_target("UE", alpha=0.37)
    assert not _ev(C.transcoder(), np.eye(650, dtype=complex)).ok
    qc = C.wrap_spinnet(_sn().build_UE(0.37))
    assert _good(_ev(qc, V))
    q1 = qc.copy()
    q1.p(1e-6, 0)
    v = _ev(q1, V)
    assert not v.ok and 1e-7 < v.total_error < 2e-6
    assert qc.num_qubits > 24
    q2 = qc.copy()
    q2.x(qc.num_qubits - 1)
    assert not _ev(q2, V).ok
    spare = sorted(set(range(24)) - set(C.SN_WIRE))
    native = C.build_UE(0.37)
    q3 = native.copy()
    q3.x(spare[0])
    assert _good(_ev(native, V)) and not _ev(q3, V).ok
