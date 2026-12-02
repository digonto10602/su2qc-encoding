"""M16-V1, V2, V3, V4 — the layered evaluator of KS-link circuits, `su2plaq.j1.kslink_evaluate` (prompts/503 §3.4,
step 16.5; docs/METHODS.md §14.12).

Verdict for a circuit of the form T^dagger C T against T_ref^T (V (x) 1_M) T_ref on all 38 416 inner electric states:
    total_error = 2 basis_error + core_error <= tol_err = 1e-10,
basis_error = `basis_change_error()["error"]`, an upper bound for || (T - e^{i phi} T_ref) P ||_2 over all inner codes
(P = inner codes with frame and scratch qubits |0>), core_error = `evaluate_j1(...).total_error` of C on the 650
spin-network codes.  The bound holds because (i) the circuit's last layer is gate for gate the inverse of its first
layer, (ii) C touches only the wires SN_WIRE and scratch qubits — never an M wire —, both checked by `split_layers`.
Proof in docs/METHODS.md §14.12.  Peak RSS < 1 GB per test."""
import numpy as np
import pytest
from qiskit import QuantumCircuit

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m16 import _ref
from tests.acceptance.m16 import _util as U


def _mod():
    return api("su2plaq.j1.kslink_evaluate")


def _insert(qc, position, name, wire):
    """A copy of qc with one extra single-qubit gate before instruction number `position`."""
    out = QuantumCircuit(*qc.qregs)
    out.global_phase = qc.global_phase
    for i, inst in enumerate(qc.data):
        if i == position:
            getattr(out, name)(wire)
        out.append(inst.operation, inst.qubits)
    if position >= len(qc.data):
        getattr(out, name)(wire)
    return out


def test_M16_V1_basis_change_error_is_an_upper_bound():
    """`basis_change_error()` -> {'error', 'block', 'off', 'leak', 'dropped', 'frobenius', 'n_inputs', ...} for the
    production basis change: n_inputs = 38 416, error = block + off + leak + dropped <= 2e-11 (as M16-T1), and it IS an
    upper bound of the operator norm of E = (T - e^{i phi} T_ref) P recomputed here from the independent frame: it is not
    smaller than the largest column norm of E nor than a 40-step power-iteration estimate of ||E||_2 (both are lower
    bounds of the true norm).  `block` is the largest Frobenius norm of E over the 81 spin sectors (T keeps the j fields,
    so E is block diagonal in them up to `off`)."""
    be = _mod().basis_change_error()
    assert be["n_inputs"] == 38416 and abs(be["error"] - (be["block"] + be["off"] + be["leak"] + be["dropped"])) <= 1e-18
    assert 0 < be["error"] <= 2e-11 and be["leak"] <= 1e-12 and be["off"] <= 1e-12
    G, leak2, dropped = U.basis_change_table(U.circ().basis_change())
    T = U.frame().T
    ov = G.conj().multiply(T).sum()
    E = (G - (ov / abs(ov)) * T).tocsr()
    col = np.sqrt(np.asarray(abs(E).power(2).sum(axis=0)).ravel() + leak2)
    x = np.random.default_rng(20261104 + 167).standard_normal(38416)
    for _ in range(40):
        y = E.conj().T @ (E @ x)
        x = y / np.linalg.norm(y)
    est = float(np.linalg.norm(E @ x))
    assert col.max() <= be["error"] and est <= be["error"]
    assert be["frobenius"] >= 0.5 * np.sqrt(float(abs(E).power(2).sum()))


def test_M16_V2_basis_change_error_rejects_a_wrong_basis_change():
    """`basis_change_error(qc)` for a given circuit on d[24], f[4], scratch: a missing left-end sign (one extra `z` on the
    k_L wire of link b after T) gives error > 0.5; one extra phase of 1e-6 on d[0] gives an error in (5e-7, 1e-4) (true
    norm 9e-7 after the trace phase; the sector-Frobenius bound may overestimate by up to sqrt(729) = 27; measured 2.5e-5); one `x` on a
    scratch qubit gives error > 0.5 (dirty scratch = leak); a circuit with an outer register is refused (ValueError)."""
    f = _mod().basis_change_error
    T = U.circ().basis_change()
    assert T.num_qubits > 28
    q1 = T.copy()
    q1.z(1)
    assert f(q1)["error"] > 0.5
    q2 = T.copy()
    q2.p(1e-6, 0)
    assert 5e-7 < f(q2)["error"] < 1e-4
    q3 = T.copy()
    q3.x(T.num_qubits - 1)
    r = f(q3)
    assert r["error"] > 0.5 and r["leak"] > 0.5
    with pytest.raises(ValueError):
        f(U.circ().basis_change(with_outer=True))


def test_M16_V3_split_layers():
    """`split_layers(qc)` returns the label circuit C of qc = T^dagger C T on registers d[16] (+ a): for a wrapped class
    factor it is gate for gate (names, wires through SN_WIRE, angles) the spin-network circuit that was wrapped.
    ValueError when the form is violated: no basis change at all (the native electric layer); one gate inserted into the
    first layer; the last layer cut by one gate; a gate of C on an M wire (KAPPA_WIRE of corner 0) or on a frame
    qubit; a gate of C on an outer qubit."""
    C, SC, split = U.circ(), U.sn(), _mod().split_layers
    core = SC.build_class(ref12.CLASS_ORDER[0], 0.61)
    qc = C.wrap_core(core)
    got = split(qc)
    assert got.qregs[0].name == "d" and got.qregs[0].size == 16
    sig = lambda q: [(i.operation.name, tuple(q.find_bit(b).index for b in i.qubits), tuple(float(x) for x in i.operation.params)) for i in q.data]
    assert sig(got) == sig(core)
    nT = len(C.basis_change().data)
    wires, scratch = U.frame_wires(qc)
    with pytest.raises(ValueError):
        split(C.build_UE(0.37))
    with pytest.raises(ValueError):
        split(_insert(qc, 5, "z", wires[0]))
    cut = QuantumCircuit(*qc.qregs)
    for inst in qc.data[:-1]:
        cut.append(inst.operation, inst.qubits)
    with pytest.raises(ValueError):
        split(cut)
    for w in (_ref.KAPPA_WIRE[0][0], _ref.KAPPA_WIRE[0][1], _ref.KAPPA_WIRE[0][2]):
        with pytest.raises(ValueError):
            split(_insert(qc, nT, "z", wires[w]))
    qo = C.wrap_core(core, with_outer=True)
    assert sig(split(qo)) == sig(core)
    with pytest.raises(ValueError):
        split(_insert(qo, nT, "z", 24))                    # o[0]


def test_M16_V4_evaluator_is_discriminating():
    """`evaluate_kslink` rejects what it must and reports what it measured:
    - a wrapped electric layer is accepted (method "layered"), n_inputs 38 416, n_core_inputs 650, total = 2 basis + core;
    - one extra phase of 1e-6 on a j wire inside the core: not ok, total_error in (1e-7, 2e-6) (the operator-norm error of
      a single phase theta on one bit after the best global phase is 2 sin(theta / 4) = 5e-7);
    - an `x` left on a scratch qubit inside the core: not ok;
    - a diagonal gate on an m wire in a circuit without basis change (a phase that depends on a magnetic quantum number
      breaks gauge invariance): ValueError — such a circuit is neither j-diagonal nor layered;
    - a target that is not 650 x 650: ValueError;
    - the verdict of a native electric layer has method "j_diagonal" and no basis error."""
    C, SC = U.circ(), U.sn()
    V = U.exact_target("UE", alpha=0.37)
    core = SC.build_UE(0.37)
    v = U.ev(C.wrap_core(core), V)
    assert U.good(v) and v.basis_error == _mod().basis_change_error()["error"]
    assert v.tolerances["tol_err"] == 1e-10
    c1 = core.copy()
    c1.p(1e-6, 0)
    w = U.ev(C.wrap_core(c1), V)
    assert not w.ok and 1e-7 < w.total_error < 2e-6
    c2 = SC.build_class(ref12.CLASS_ORDER[0], 0.61)
    Vc = U.exact_target("class", beta=0.61, sigma=ref12.CLASS_ORDER[0])
    assert U.good(U.ev(C.wrap_core(c2), Vc))
    c3 = c2.copy()
    c3.x(c2.num_qubits - 1)
    assert not U.ev(C.wrap_core(c3), Vc).ok
    native = C.build_UE(0.37)
    assert U.good(U.ev(native, V), method="j_diagonal")
    n1 = native.copy()
    n1.z(1)
    with pytest.raises(ValueError):
        U.ev(n1, V)
    with pytest.raises(ValueError):
        U.ev(native, np.eye(38416 // 14, dtype=complex))
    n2 = native.copy()
    n2.p(1e-6, 0)
    w = U.ev(n2, V)
    assert not w.ok and w.method == "j_diagonal" and 1e-7 < w.total_error < 2e-6
