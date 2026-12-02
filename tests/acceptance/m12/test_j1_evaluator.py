"""M12-V1..V3 — block evaluator for j_max = 1 (prompts/500 §4 step 12.5; docs/METHODS.md §14.6).

`evaluate_j1(qc, enc, target)` judges a circuit against a 650 x 650 inner target without ever forming a
65 250 x 65 250 matrix (68 GB): the physical operator is block-diagonal in the outer pattern and every block is the
restriction of the inner target to the inner labels admissible for that pattern.  Same quantities and tolerances as
docs/METHODS.md §6: total_error = block_error + dropped_total + leak_amplitude + span_leak <= 1e-10, one global phase.
The Gauss residual is the label-space one, max_k ||(1 - Pi_phys) U psi_k|| (§14.6).  Trivial hand-made circuits only, so
this file needs no circuit builder.  Peak RSS < 0.5 GB; the `physical` runs take a few seconds each."""
import functools

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref


@functools.lru_cache(maxsize=None)
def _enc():
    return api("su2plaq.j1.spinnet:SpinNetJ1")()


def _ev(qc, target, **kw):
    return api("su2plaq.j1.evaluate:evaluate_j1")(qc, _enc(), target, **kw)


def _regs(outer=False, anc=0):
    regs = [QuantumRegister(16, "d")] + ([QuantumRegister(16, "o")] if outer else []) + ([QuantumRegister(anc, "a")] if anc else [])
    return QuantumCircuit(*regs)


def _electric(qc, alpha):
    for l in range(4):
        qc.p(-0.75 * alpha, l)          # j >= 1/2: 3/4
        qc.p(-1.25 * alpha, 8 + l)      # j = 1: 2 = 3/4 + 5/4


EYE = np.eye(650, dtype=complex)


def test_M12_V1_accepts_identity_and_electric_phases():
    """The empty circuit against the identity and eight hand-placed phase gates against exp(-i alpha H_E^inner) are accepted
    by both methods: `inner_span` (no outer register: the 650 inner codes, exact for an outer-blind circuit because every
    block is a restriction of the inner target) and `physical` (outer register present: all 65 250 states, one block group
    because no outer qubit is read).  All error terms are at rounding level; the verdict is certified on the sparse engine."""
    labels = _enc().inner_labels()
    v = _ev(_regs(), EYE)
    assert v.ok and v.method == "inner_span" and v.n_inputs == 650 and v.engine == "sparse" and v.certified
    assert v.total_error <= 1e-12 and v.gauss_residual <= 1e-12 and v.outer_bits_read == 0
    assert v.tolerances == {"tol_err": 1e-10, "tol_gauss": 1e-10}
    for alpha in (0.37, 0.91):
        UE = np.diag(np.exp(-1j * alpha * _ref.electric_diagonal(labels)))
        qc = _regs()
        _electric(qc, alpha)
        v = _ev(qc, UE)
        assert v.ok and v.total_error <= 1e-10 and v.leak_amplitude <= 1e-12 and v.span_leak <= 1e-12
        assert not _ev(qc, EYE).ok
    qo = _regs(outer=True, anc=2)
    _electric(qo, 0.37)
    v = _ev(qo, np.diag(np.exp(-0.37j * _ref.electric_diagonal(labels))), method="physical")
    assert v.ok and v.method == "physical" and v.n_inputs == 65250 and v.outer_bits_read == 0 and v.n_blocks == 1
    assert v.total_error <= 1e-10 and v.gauss_residual <= 1e-10 and v.dirty_ancilla <= 1e-20
    assert abs(v.total_error - (v.op_norm_error + v.span_leak)) <= 1e-15
    assert abs(v.op_norm_error - (v.block_error + v.dropped_total + v.leak_amplitude)) <= 1e-15


def test_M12_V2_rejections():
    """Wrong circuits are rejected for the right reason (delta = 1e-6 unless stated; every measured term must exceed
    1e-7 = 1000 x tol, and the verdict must be not-ok):
    (a) X on an ancilla: leak amplitude 1;  (b) a phase 1e-6 on one link qubit: block error about 5e-7;
    (c) CX from a data qubit to an outer qubit: `writes_outer`;
    (d) ry(2 delta) on a corner high bit: amplitude delta on an invalid thermometer pattern (leak);
    (e) ry(2 delta) on link bit b with the outer register: amplitude delta on a valid inner code that is inadmissible for
        the outer pattern (span leak; the label-space Gauss residual sees it at first order);
    (f) CZ(outer, data): a phase that depends on the outer pattern (one global phase only) — block error 2, one outer
        bit read, two block groups;  (g) Z on an outer qubit: the same, with no data qubit touched."""
    qa = _regs(anc=1)
    qa.x(16)
    v = _ev(qa, EYE)
    assert not v.ok and v.leak_amplitude > 0.99 and v.total_error > 0.99
    qb = _regs()
    qb.p(1e-6, 0)
    v = _ev(qb, EYE)
    assert not v.ok and v.reason == "error" and 1e-7 < v.block_error < 2e-6
    qc = _regs(outer=True)
    qc.cx(0, 16)
    v = _ev(qc, EYE)
    assert not v.ok and v.reason == "writes_outer"
    qd = _regs()
    qd.ry(2e-6, 12)
    v = _ev(qd, EYE)
    assert not v.ok and 1e-7 < v.leak_amplitude < 2e-6
    qe = _regs(outer=True)
    qe.ry(2e-6, 0)
    v = _ev(qe, EYE, method="physical")
    assert not v.ok and 1e-7 < v.span_leak < 2e-6 and 1e-7 < v.gauss_residual < 2e-6
    qf = _regs(outer=True)
    qf.cz(16, 0)
    v = _ev(qf, EYE)
    assert not v.ok and v.method == "physical" and v.outer_bits_read == 1 and v.n_blocks == 2 and v.block_error > 1.9
    qg = _regs(outer=True)
    qg.z(16)
    v = _ev(qg, EYE)
    assert not v.ok and v.outer_bits_read == 1 and v.block_error > 1.9


def test_M12_V3_interface_and_prune_cap():
    """`PRUNE_FRACTION_J1 == 0.5` (the safety-net cap on the certified pruning bound for j_max = 1 circuits, prompts/500 §6
    T2; the bound itself is always inside the judged error); a target of the wrong shape, an unknown method and
    `method='inner_span'` on a circuit that reads an outer qubit raise ValueError; `tol_err` is honoured (a 1e-6 phase passes
    at tol_err = 1e-5 with tolerances recorded)."""
    import pytest
    mod = api("su2plaq.j1.evaluate")
    assert mod.PRUNE_FRACTION_J1 == 0.5
    with pytest.raises(ValueError):
        _ev(_regs(), np.eye(649, dtype=complex))
    with pytest.raises(ValueError):
        _ev(_regs(), EYE, method="nonsense")
    qf = _regs(outer=True)
    qf.cz(16, 0)
    with pytest.raises(ValueError):
        _ev(qf, EYE, method="inner_span")
    qb = _regs()
    qb.p(1e-6, 0)
    v = _ev(qb, EYE, tol_err=1e-5, tol_gauss=1e-5)
    assert v.ok and v.tolerances == {"tol_err": 1e-5, "tol_gauss": 1e-5}
