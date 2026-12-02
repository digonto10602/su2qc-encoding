"""M12-E1, B1, B2, S1, S2 — general circuits of the spin-network encoding at j_max = 1 (prompts/500 §4 steps 12.6-12.8;
docs/METHODS.md §14.3-14.5).  Step = U_B(beta) U_E(alpha) with U_B the ordered product of the 16 class factors
exp(-i beta H_sigma) (arXiv:2506.10945 Eq. (7) structure), each a set of commuting two-level rotations.
Exact-angle rule (docs/METHODS.md §6): total_error <= 1e-10, Gauss <= 1e-10, ancilla weight <= 1e-20.
Planner prototype (scratch/planner/j1/proto_circuit.py, commit e40e917): 50 574 CX, 159 rotations, 66 160 fixed T,
29 ancillas, error 3.2e-12 (block) + 1.7e-11 (certified pruning bound), 5 s per verdict, peak RSS 0.29 GB.
Peak RSS of this file: < 1 GB per test."""
import functools

import numpy as np
import pytest

from tests.acceptance._api import api, op_norm_after_phase
from tests.acceptance.m12 import _ref

ALLOWED = {"x", "z", "h", "s", "sdg", "t", "tdg", "rz", "p", "cx", "cz", "ccx", "rccx", "ccz", "swap", "ch", "crz", "crx", "cp"}
ANGLES = ((0.37, 0.61), (0.91, 0.23), (1.70, 1.00))
LINK_QUBITS = {0, 1, 2, 3, 8, 9, 10, 11}


@functools.lru_cache(maxsize=None)
def _enc():
    return api("su2plaq.j1.spinnet:SpinNetJ1")()


def _circ():
    return api("su2plaq.j1.spinnet_circuits")


def _ev(qc, target, **kw):
    return api("su2plaq.j1.evaluate:evaluate_j1")(qc, _enc(), target, **kw)


def _ops(qc):
    return {inst.operation.name for inst in qc.data}


def _skeleton(qc):
    return [(inst.operation.name, tuple(qc.find_bit(q).index for q in inst.qubits)) for inst in qc.data]


def _rot(qc):
    return [(inst.operation.name, qc.find_bit(inst.qubits[0]).index, float(inst.operation.params[0]))
            for inst in qc.data if inst.operation.name in ("p", "rz")]


def _good(v):
    return v.ok and v.certified and v.engine == "sparse" and v.total_error <= 1e-10 and v.leak_amplitude <= 1e-10 \
        and v.dirty_ancilla <= 1e-20 and v.gauss_residual <= 1e-10


@pytest.mark.parametrize("alpha", [0.37, 0.91])
def test_M12_E1_electric_layer(alpha):
    """build_UE(alpha): register d[16] only, eight phase rotations and nothing else, on the link qubits {0..3, 8..11};
    exact against the 'UE' target; single-link phases e^{-3 i alpha/4} (j_b = 1/2, code 0x0001) and e^{-2 i alpha}
    (j_b = 1, code 0x0101) — the signs are tested, not assumed; 0 CX, 8 rotations, no fixed T."""
    enc = _enc()
    qc = _circ().build_UE(alpha)
    assert [r.name for r in qc.qregs] == ["d"] and qc.num_qubits == 16
    rots = _rot(qc)
    assert len(rots) == len(qc.data) == 8 and {q for _, q, _ in rots} == LINK_QUBITS
    assert _good(_ev(qc, enc.inner_target("UE", alpha=alpha)))
    lm = api("su2plaq.metrics.logical:logical_metrics")(qc)
    assert lm["cx"] == 0 and lm["n_rot"] == 8 and lm["t_fixed"] == 0 and lm["ancilla"] == 0
    b = api("su2plaq.evaluate.sparse_sim:run_batch")(qc, np.array([0x0001, 0x0101], dtype=np.int64))
    amp = {int(k): a for k, a in zip(b.keys, b.amps)}
    assert abs(amp[0x0001] - np.exp(-0.75j * alpha)) <= 1e-12 and abs(amp[0x0101] - np.exp(-2j * alpha)) <= 1e-12
    with pytest.raises(ValueError):
        _circ().build_UE(alpha, include_outer_electric=True)        # needs with_outer=True


@pytest.mark.slow
def test_M12_E2_outer_electric_row():
    """The separate outer row: with_outer + include_outer_electric adds 16 phase rotations on o[16] (24 in total); exact on
    all 65 250 states against the inner 'UE' target times exp(-i alpha H_E^outer) (`outer_electric_alpha`); all 16 outer
    qubits are read, one block group per supported outer pattern (3281)."""
    enc = _enc()
    qc = _circ().build_UE(0.37, with_outer=True, include_outer_electric=True)
    assert [r.name for r in qc.qregs][:2] == ["d", "o"] and len(_rot(qc)) == 24
    v = _ev(qc, enc.inner_target("UE", alpha=0.37), method="physical", outer_electric_alpha=0.37)
    assert _good(v) and v.n_inputs == 65250 and v.outer_bits_read == 16 and v.n_blocks == 3281
    assert not _ev(qc, enc.inner_target("UE", alpha=0.37), method="physical").ok


@pytest.mark.parametrize("s", range(16))
def test_M12_B1_class_factor(s):
    """build_class(sigma, beta) = exp(-i beta H_sigma) exactly on the 650 inner codes (direct 650 x 650 block from the sparse
    simulator, 1e-10, leak weight <= 1e-12) and through the evaluator; allowed gates only; the gate skeleton does not depend
    on beta and every rotation angle is proportional to beta (ratio equal at two values of beta to 1e-9): the couplings are
    numbers in Q(sqrt 2, sqrt 3) times beta, there is no constant term."""
    enc = _enc()
    sigma = _ref.CLASS_ORDER[s]
    q1, q2 = _circ().build_class(sigma, 0.61), _circ().build_class(sigma, 0.23)
    assert q1.qregs[0].name == "d" and q1.qregs[0].size == 16 and _ops(q1) <= ALLOWED
    assert _skeleton(q1) == _skeleton(q2)
    r1, r2 = _rot(q1), _rot(q2)
    assert len(r1) >= 1 and all(abs(a / 0.61 - b / 0.23) <= 1e-9 for (_, _, a), (_, _, b) in zip(r1, r2))
    codes = np.asarray(enc.inner_codes(), dtype=np.int64)
    batch = api("su2plaq.evaluate.sparse_sim:run_batch")(q1, codes)
    M, leak = api("su2plaq.evaluate.sparse_sim:encoded_block")(batch, codes, 650, code_mask=(1 << 16) - 1)
    V = enc.inner_target("class", beta=0.61, sigma=sigma)
    assert leak.max() <= 1e-12 and op_norm_after_phase(M, V) <= 1e-10
    assert _good(_ev(q1, V))
    assert not _ev(q1, enc.inner_target("class", beta=-0.61, sigma=sigma)).ok


@pytest.mark.parametrize("beta", [0.61, pytest.param(0.23, marks=pytest.mark.slow), pytest.param(1.0, marks=pytest.mark.slow)])
def test_M12_B2_magnetic_layer(beta):
    """build_UB(beta) = U_15 ... U_0 exactly on the 650 inner codes (all 65 250 states, because the circuit reads no outer
    qubit).  Rejected with error > 1e-3: the exact exponential exp(-i beta K) (the split error is 0.10 / 0.67 / 1.47 at
    beta = 0.23 / 0.61 / 1.0), the reversed class order, and beta -> -beta (this last one pins the sign convention of the
    codec, it is not a physics check: docs/METHODS-spinnet.md §2).  Cost sanity: at most 2.2 x the planner's prototype
    (50 574 CX, 159 rotations) and at most 30 ancillas (62-qubit simulator limit with the 16 outer qubits)."""
    enc = _enc()
    exact = api("su2plaq.j1.exact")
    qc = _circ().build_UB(beta)
    assert qc.qregs[0].name == "d" and "o" not in [r.name for r in qc.qregs] and _ops(qc) <= ALLOWED
    v = _ev(qc, enc.inner_target("UB", beta=beta))
    assert _good(v) and v.method == "inner_span" and v.n_inputs == 650 and v.outer_bits_read == 0
    for wrong in (enc.inner_target("UBexact", beta=beta), enc.inner_target("UB", beta=-beta)):
        w = _ev(qc, wrong)
        assert not w.ok and w.block_error > 1e-3
    rev = np.eye(650, dtype=complex)
    for sigma in reversed(_ref.CLASS_ORDER):
        rev = exact.inner_target("class", beta=beta, sigma=sigma) @ rev
    w = _ev(qc, rev)
    assert not w.ok and w.block_error > 1e-3
    lm = api("su2plaq.metrics.logical:logical_metrics")(qc)
    assert lm["cx"] <= 111_000 and 16 <= lm["n_rot"] <= 350 and lm["ancilla"] <= 30 and lm["qubits"] == 16 + lm["ancilla"]


def test_M12_S1_step_three_angle_pairs():
    """build_step(alpha, beta) = U_B(beta) U_E(alpha) (electric layer first) at the nominal pair and the two alternates with
    one gate skeleton; every rotation angle is c_alpha alpha + c_beta beta with constant coefficients and no constant term
    (fitted on two pairs, reproduced on the third to 1e-9).  The reversed product U_E U_B is rejected (error > 1e-3)."""
    enc = _enc()
    circs = [_circ().build_step(a, b) for a, b in ANGLES]
    assert all(_skeleton(q) == _skeleton(circs[0]) for q in circs) and _ops(circs[0]) <= ALLOWED
    for (a, b), qc in zip(ANGLES, circs):
        assert _good(_ev(qc, enc.inner_target("step", alpha=a, beta=b))), (a, b)
    th = np.array([[x for _, _, x in _rot(q)] for q in circs])              # (3 pairs, n_rot)
    coef = np.linalg.solve(np.array(ANGLES[:2]), th[:2])                     # (c_alpha, c_beta) per rotation
    assert np.abs(np.array(ANGLES[2]) @ coef - th[2]).max() <= 1e-9
    a, b = ANGLES[0]
    w = _ev(circs[0], enc.inner_target("UE", alpha=a) @ enc.inner_target("UB", beta=b))
    assert not w.ok and w.block_error > 1e-3


def test_M12_S2_all_physical_states_with_outer_register():
    """The step circuit with the 16 outer qubits present, explicit `physical` assembly over all 65 250 states in 3281 outer
    blocks: accepted; no outer qubit is read or touched; registers d, o, then ancillas; label-space Gauss residual <= 1e-10."""
    enc = _enc()
    a, b = ANGLES[0]
    qc = _circ().build_step(a, b, with_outer=True)
    assert [r.name for r in qc.qregs][:2] == ["d", "o"] and qc.qregs[1].size == 16 and qc.num_qubits <= 62
    v = _ev(qc, enc.inner_target("step", alpha=a, beta=b), method="physical")
    assert _good(v) and v.method == "physical" and v.n_inputs == 65250 and v.outer_bits_read == 0 and v.n_blocks == 1
    touched = {qc.find_bit(q).index for inst in qc.data for q in inst.qubits}
    assert not (touched & set(range(16, 32)))
    lay = enc.layout_of(qc)
    assert lay.data == list(range(16)) and lay.outer == list(range(16, 32)) and lay.ancilla == list(range(32, qc.num_qubits))
