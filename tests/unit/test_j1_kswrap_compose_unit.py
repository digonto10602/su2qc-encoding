"""Unit tests of su2plaq.j1.kswrap.compose (prompts/505 steps 17.1-17.2): the composition verdict and the direct method on tiny circuits.

Mechanics only, with a dummy 17-qubit "core" (16 data qubits + one ancilla, 16 cx) and a hand-made core verdict: nothing here simulates
the 3 000-CX basis change (the locked tests of tests/acceptance/m17 do)."""
import cmath
import math
from types import SimpleNamespace

import numpy as np
import pytest
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.evaluate import sparse_sim as ss
from su2plaq.j1 import exact
from su2plaq.j1 import kslink_circuits as kc
from su2plaq.j1.kswrap import compose as C

SN = list(kc.SN_WIRE)
IDENT = np.eye(650)


def _dummy_core() -> QuantumCircuit:
    d, a = QuantumRegister(16, "d"), QuantumRegister(1, "a")
    qc = QuantumCircuit(d, a)
    for i in range(16):
        qc.cx(d[i], a[0])
    return qc


def _wrap(core, before=(), after=(), n_anc=1):
    qc = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(n_anc, "anc"))
    for op in before:
        getattr(qc, op[0])(*op[1:])
    qc.compose(core, qubits=SN + [24], inplace=True)
    for op in after:
        getattr(qc, op[0])(*op[1:])
    return qc


def _fake_core_verdict(ok=True, reason="ok", err=1e-13, phase=1.0 + 0j):
    return SimpleNamespace(ok=ok, reason=reason, total_error=err, phase=phase, seconds=0.0)


def _native_ue(alpha=0.37, defect=0.0, global_phase=0.0):
    qc = QuantumCircuit(QuantumRegister(24, "d"))
    for l in range(4):
        qc.p(-0.75 * alpha, 3 * l)
        qc.p(-1.25 * alpha, 12 + 3 * l)
    if defect:
        qc.p(defect, 0)
    qc.global_phase = global_phase
    return qc


VE = exact.inner_target("UE", alpha=0.37)


# ------------------------------------------------------------------------------------------------ finding the core
def test_find_split_with_barriers_and_overlap():
    core = _dummy_core()
    qc = _wrap(core, before=[("x", 0), ("x", 1)], after=[("x", 2)])
    qc.barrier()
    assert C.find_core_blocks(qc, core) == [(2, {**{i: SN[i] for i in range(16)}, 16: 24})]
    s = C.split_wrap(qc, core)
    assert s["start"] == 2 and s["stop"] == 18 and s["wires"] == SN and s["ancilla"] == [24]
    assert len(s["pre"].data) == 2 and len(s["post"].data) == 1 and s["pre"].num_qubits == 25
    # overlapping windows are all listed: a periodic core (cx a b, cx a b) in a chain of three equal gates
    two = QuantumCircuit(2)
    two.cx(0, 1)
    two.cx(0, 1)
    three = QuantumCircuit(2)
    for _ in range(3):
        three.cx(0, 1)
    assert [i for i, _ in C.find_core_blocks(three, two)] == [0, 1]
    assert C.count_core_blocks(three, QuantumCircuit(2)) == 0           # an empty core matches nothing
    # a core qubit map must be injective: cx(0,1) cx(1,0) is not found in cx(0,1) cx(0,1)
    swapped = QuantumCircuit(2)
    swapped.cx(0, 1)
    swapped.cx(1, 0)
    assert C.count_core_blocks(three, swapped) == 0


def test_split_wrap_keeps_global_phase_in_pre():
    core = _dummy_core()
    qc = _wrap(core)
    qc.global_phase = 0.7
    s = C.split_wrap(qc, core)
    assert s["pre"].global_phase == pytest.approx(0.7) and s["post"].global_phase == 0.0


# ------------------------------------------------------------------------------------------------ target
def test_target_matrix_identity_and_refusals():
    T = C.target_matrix(IDENT)
    assert T.shape == (C.N_CODES, C.N_CODES)
    assert abs(T - sp.identity(C.N_CODES, format="csr")).max() <= 1e-12        # T_ref is orthogonal on the 38 416 codes
    with pytest.raises(ValueError):
        C.target_matrix(IDENT[:649, :649])
    perm = np.eye(650)[::-1].copy()                                             # exchanges labels with different corner spins
    with pytest.raises(ValueError):
        C.target_matrix(perm)


# ------------------------------------------------------------------------------------------------ Schur test
@pytest.mark.parametrize("seed", range(6))
def test_schur_bound_is_an_upper_bound_of_the_two_norm(seed):
    rng = np.random.default_rng(seed)
    n = 60
    E = sp.random(n, n, density=0.08, random_state=rng, format="csr", dtype=np.complex128)
    E = E + 1j * sp.random(n, n, density=0.08, random_state=rng, format="csr")
    two = float(np.linalg.norm(E.toarray(), 2))
    fro, schur = C._norm_bounds(E.tocsr())
    assert two <= fro + 1e-12 and two <= schur + 1e-12
    assert fro == pytest.approx(float(spla.norm(E, "fro")), abs=1e-12)
    assert schur == pytest.approx(math.sqrt(spla.norm(E, 1) * spla.norm(E, np.inf)), abs=1e-12)
    assert C._norm_bounds(sp.csr_matrix((n, n), dtype=complex)) == (0.0, 0.0)


# ------------------------------------------------------------------------------------------------ chunk halving
def _branching():
    qc = QuantumCircuit(8)
    qc.h(0)                                     # every input branches into two amplitudes
    return qc


def test_run_chunks_halves_on_a_small_cap_and_matches_the_big_cap():
    qc, inputs = _branching(), np.arange(256, dtype=np.int64)
    ref = C._run_chunks(qc, inputs, 10 ** 6, 256)
    small = C._run_chunks(qc, inputs, 300, 256)           # 256 inputs x 2 amplitudes = 512 > 300: halves to 128
    def key(r):
        return np.lexsort((r[0], r[1]))

    for x, y in zip(ref[:3], small[:3]):
        assert np.allclose(x[key(ref)], y[key(small)], atol=1e-15)
    assert ref[3] == small[3] == 0.0
    with pytest.raises(ss.SimCapExceeded):                # 64 inputs x 2 = 128 > 100 at MIN_CHUNK
        C._run_chunks(qc, inputs, 100, 256)
    assert C._run_chunks(qc, inputs[:0], 100, 256)[0].size == 0


def test_direct_survives_a_small_cap_by_halving_and_reports_unsimulable():
    qc = _native_ue()
    v = C.evaluate_direct(qc, VE, cap=100)                # 4 096 inputs > cap: halves down to 64 inputs of one amplitude each
    ref = C.evaluate_direct(qc, VE)
    assert v.ok and v.total_error == pytest.approx(ref.total_error, abs=1e-18)
    u = C.evaluate_direct(qc, VE, cap=10)                 # even 64 inputs exceed the cap: a verdict, not an exception
    assert not u.ok and u.reason == "unsimulable" and u.total_error == math.inf and u.n_inputs == 0


# ------------------------------------------------------------------------------------------------ direct method: reasons and phase
def test_direct_reasons_error_gauss_leak_pruning_and_phase():
    ok = C.evaluate_direct(_native_ue(), VE)
    assert ok.ok and ok.reason == "ok" and ok.method == "direct" and ok.certified and ok.n_inputs == C.N_CODES
    assert ok.total_error <= 1e-12 and ok.gauss_residual == pytest.approx(4 * ok.total_error, abs=1e-18)
    assert ok.extra["n_core_inputs"] == 0 and ok.extra["core_error"] == 0.0 and ok.extra["dropped_pre"] == 0.0
    wrong = C.evaluate_direct(_native_ue(alpha=0.41), VE)
    assert not wrong.ok and wrong.reason == "error" and wrong.total_error > 1e-3
    small = C.evaluate_direct(_native_ue(defect=5e-12), VE)               # defect of 5e-12: ok at the default tolerances ...
    assert small.ok and 1e-13 < small.total_error < 1e-10
    g = C.evaluate_direct(_native_ue(defect=5e-12), VE, tol_gauss=1e-12)  # ... and rejected by a tighter Gauss tolerance only
    assert not g.ok and g.reason == "gauss" and g.total_error == small.total_error
    pr = C.evaluate_direct(_native_ue(), VE, prune_fraction=-1.0)         # dropped (0) > -1 x tol_err: the safety net trips first
    assert not pr.ok and pr.reason == "pruning_bound"
    leaky = _native_ue()
    leaky.x(0)                                                            # x on a data qubit leaves the code space for most codes
    lk = C.evaluate_direct(leaky, VE)
    assert not lk.ok and lk.reason in ("leak", "error") and lk.total_error > 1e-3
    ph = C.evaluate_direct(_native_ue(global_phase=0.3), VE)
    assert ph.ok and abs(ph.phase - cmath.exp(0.3j)) <= 1e-12 and abs(abs(ph.phase) - 1) <= 1e-12


def test_verdict_reason_order_on_synthetic_numbers():
    kw = dict(block=0.0, fro=0.0, schur=0.0, leak_pre=0.0, leak_post=0.0, core_error=0.0, d_pre=0.0, d_post=0.0, phase=1.0, extra={})

    def reason(**over):
        return C._verdict(0.0, "composition", 1e-10, 1e-10, 0.5, **{**kw, **over}).reason

    assert reason() == "ok"
    assert reason(d_pre=3e-11, d_post=3e-11) == "pruning_bound"                  # 6e-11 > 0.5 x 1e-10, also with the leak and the error too big
    assert reason(d_pre=3e-11, d_post=3e-11, leak_pre=1.0) == "pruning_bound"
    assert reason(leak_pre=2e-10) == "leak" and reason(leak_post=2e-10, block=1.0) == "leak"
    assert reason(block=2e-10) == "error"
    assert reason(block=3e-11) == "gauss"                                        # total 3e-11 <= 1e-10 but 4 x 3e-11 > 1e-10
    v = C._verdict(0.0, "composition", 1e-10, 1e-10, 0.5, **{**kw, "block": 1e-11, "leak_pre": 1e-12, "leak_post": 2e-12, "core_error": 3e-12,
                                                              "d_pre": 4e-12, "d_post": 5e-12})
    assert v.total_error == pytest.approx(1e-11 + 1e-12 + 2e-12 + 3e-12 + 4e-12 + 5e-12, abs=1e-26)
    assert v.gauss_residual == pytest.approx(4 * v.total_error, abs=1e-26) and v.op_norm_error == v.total_error
    assert v.dropped_total == pytest.approx(9e-12, abs=1e-26) and v.leak_amplitude == pytest.approx(3e-12, abs=1e-26)
    assert v.ok and v.certified and v.engine == "sparse" and v.span_leak == 0.0


# ------------------------------------------------------------------------------------------------ composition: empty mid, phase, core reason, MAX_MID
def test_composition_empty_mid_set_is_a_verdict_not_an_exception():
    core = _dummy_core()
    qc = _wrap(core, before=[("x", 24)])                   # the core ancilla is dirty for every code: nothing survives Pi
    phase = cmath.exp(0.2j)
    v = C.evaluate_wrap(qc, core, IDENT, _fake_core_verdict(phase=phase))
    assert v.method == "composition" and v.extra["n_mid"] == 0 and v.extra["n_rest"] == 0
    assert v.extra["leak_pre"] == pytest.approx(math.sqrt(C.N_CODES), abs=1e-9)            # all of A leaks
    assert v.extra["leak_post"] == 0.0 and not v.ok and v.reason == "leak"
    assert v.total_error == pytest.approx(v.block_error + v.extra["leak_pre"] + v.extra["core_error"], rel=1e-12)
    assert abs(v.phase - phase) <= 1e-15                    # phase = core phase x fitted phase (1 for a vanishing overlap)


def test_composition_core_reason_and_max_mid(monkeypatch):
    core = _dummy_core()
    qc = _wrap(core)
    bad = C.evaluate_wrap(qc, core, IDENT, _fake_core_verdict(ok=False, reason="error"))
    assert not bad.ok and bad.reason == "core:error" and bad.method == "composition"
    assert bad.total_error == math.inf and bad.block_error == math.inf and bad.gauss_residual == math.inf and bad.n_inputs == 0
    v = C.evaluate_wrap(qc, core, IDENT, _fake_core_verdict())
    n_mid = v.extra["n_mid"]
    assert 0 < n_mid < C.N_CODES                           # the codes whose SN wires hold a valid label (vacuum etc.)
    assert v.extra["n_core_inputs"] == 650 and v.extra["dropped_pre"] == 0.0 and v.extra["dropped_post"] == 0.0
    assert v.extra["leak_pre"] > 1.0                       # most codes carry no valid label on the 16 wires
    monkeypatch.setattr(C, "MAX_MID", n_mid - 1)
    u = C.evaluate_wrap(qc, core, IDENT, _fake_core_verdict())
    assert not u.ok and u.reason == "unsimulable" and u.total_error == math.inf and u.n_inputs == 0


def test_composition_refusals_and_direct_fallback():
    core = _dummy_core()
    qc = _wrap(core)
    twice = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(1, "anc"))
    for _ in range(2):
        twice.compose(core, qubits=SN + [24], inplace=True)
    with pytest.raises(ValueError):
        C.evaluate_wrap(twice, core, IDENT, _fake_core_verdict())
    with pytest.raises(ValueError):
        C.evaluate_wrap(QuantumCircuit(QuantumRegister(16, "d")), None, IDENT)
    with pytest.raises(ValueError):
        C.evaluate_wrap(QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(8, "o")), None, IDENT)
    with pytest.raises(ValueError):
        C.evaluate_wrap(QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(39, "anc")), None, IDENT)
    # a core that leaves one of its data qubits untouched has no wire map: the direct method is used
    d, a = QuantumRegister(16, "d"), QuantumRegister(1, "a")
    partial = QuantumCircuit(d, a)
    for i in range(15):
        partial.cx(d[i], a[0])
    wrapped = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(1, "anc"))
    wrapped.compose(partial, qubits=SN + [24], inplace=True)
    assert C.count_core_blocks(wrapped, partial) == 1
    with pytest.raises(ValueError):
        C.split_wrap(wrapped, partial)
    assert C.evaluate_wrap(wrapped, partial, IDENT).method == "direct"
    assert C.evaluate_wrap(qc, None, IDENT).method == "direct"
