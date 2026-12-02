"""M16-T1, T2, E1, E2, W1, B1, B2, B3, S1, S2, S3, S4, S5 — basis change and general circuits of the KS link basis at
j_max = 1 (prompts/503 §3.2-3.5, steps 16.3-16.7; docs/METHODS.md §14.12).

General circuit = T^dagger C T: T (`basis_change()`, registers d[24], f[4], a[n]) is the Clebsch-Gordan change of basis at
the four corners, from the electric states |j, m_L, m_R>^4 to the frame codes of (j; J_c, M_c) defined in `_ref`; C is the
M12 spin-network label circuit on the 16 frame wires SN_WIRE; the 12 wires KAPPA_WIRE (the M quantum numbers) are not
touched by C.  Same step as M12: U_B(beta) U_E(alpha), U_B the ordered 16-class product.

Three independent kinds of evidence:
 (a) T against the sympy Clebsch-Gordan frame on ALL 38 416 inner codes (T1);
 (b) the layered verdict `evaluate_kslink` on all 38 416 inner states (bound 2 err(T) + err(C)), for every class factor,
     the magnetic layer and the step (B1, B2, S1);
 (c) direct simulation of the whole circuit on seeded inner states against the electric-basis reference (`expm_multiply`
     with the sparse plaquette of M12: no label basis, no Clebsch-Gordan table, no layering) (B3, S3, S4), and the Gauss
     law measured with the independent generators on evolved physical states (S5).
The circuit WITH the 32 outer qubits has 24 + 32 + 4 + 29 = 89 qubits and is never simulated: S2 proves that it is gate for
gate the verified circuit and touches no outer qubit.  Exact-angle rule (docs/METHODS.md §6): total_error <= 1e-10.
Planner prototype (scratch/planner/j1/shim16/proto/, commit d2d413f): T 972 CX, 8 fixed-angle rotations, 1156 fixed T,
13 scratch qubits; step 52 518 CX, 175 rotations, 68 472 fixed T, 57 qubits, total_error 3.1e-11 (basis 4.9e-12, core
2.1e-11).  Peak RSS < 1 GB per test."""
import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m16 import _ref
from tests.acceptance.m16 import _util as U
from tests.acceptance.m16.test_j1_kslink_codec import OPEN

INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}


def _is_linear_or_constant(circs, pairs):
    """Rotation angles of one skeleton at several angle pairs: each is either c_alpha alpha + c_beta beta (fitted on the
    first two pairs, reproduced on the others to 1e-9) or the same number at every pair.  Returns the number of constants."""
    th = np.array([[x for _, _, x in U.rot(q)] for q in circs])
    assert th.shape[1] >= 1
    const = np.ptp(th, axis=0) <= 1e-12
    coef = np.linalg.solve(np.array(pairs[:2]), th[:2][:, ~const])
    for k in range(2, len(pairs)):
        assert np.abs(np.array(pairs[k]) @ coef - th[k][~const]).max() <= 1e-9
    return int(const.sum())


def test_M16_T1_basis_change_on_all_inner_codes():
    """`basis_change()` on registers d[24], f[4], a[n <= 29]: on EVERY one of the 38 416 inner codes (frame and scratch
    qubits |0>) the output is the column of T_ref on the frame codes of `_ref` with one common phase, scratch qubits clean.
    Per column 1e-12 (about 250 gates act on a corner, each exact up to 1e-16; measured 4.3e-14); Frobenius norm over all
    columns <= 2e-11 and simulator dropped weight <= 2e-11 (measured 7.6e-12 and 1.8e-12; the composition bound needs
    2 err(T) + err(core) <= 1e-10 with err(core) = 2.1e-11, i.e. err(T) <= 3.9e-11); weight outside the frame codes
    <= 1e-24 per column.  Wire tables as locked in `_ref`.  Allowed gates only.
    Cost guard: CX <= 1500, at most 16 rotations (prototype 972 and 8: two per corner): the pair T, T^dagger then stays
    below 6 % of the 50 574 CX of the label circuit it wraps, so the 'general' row of this encoding is a statement about
    the same step as the other two encodings; scratch <= 29 keeps the wrapped step at the 57 qubits of 24 + 4 + 29."""
    C = U.circ()
    assert tuple(C.SN_WIRE) == _ref.SN_WIRE and tuple(tuple(k) for k in C.KAPPA_WIRE) == _ref.KAPPA_WIRE
    assert abs(C.PHI - 2 * _ref.HALF_PHI) <= 1e-15
    qc = C.basis_change()
    names = [n for n, _ in U.regs(qc)]
    assert U.regs(qc)[:2] == [("d", 24), ("f", 4)] and names in (["d", "f"], ["d", "f", "a"]) and U.ops(qc) <= U.ALLOWED
    assert qc.num_qubits - 28 <= U.MAX_SCRATCH
    G, leak2, dropped = U.basis_change_table(qc)
    T = U.frame().T
    ov = G.conj().multiply(T).sum()
    E = (G - (ov / abs(ov)) * T).tocsc()
    col2 = np.asarray(abs(E).power(2).sum(axis=0)).ravel() + leak2
    assert leak2.max() <= 1e-24
    assert np.sqrt(col2.max()) <= 1e-12 and np.sqrt(col2.sum()) <= 2e-11 and dropped <= 2e-11
    lm = U.lm(qc)
    assert 0 < lm["cx"] <= 1500 and lm["n_rot"] <= 16


def test_M16_T2_inverse_and_outer_register():
    """`basis_change(inverse=True)` is the gate-for-gate inverse of `basis_change()` (reversed order, every gate replaced
    by its inverse, rotation angles negated): the composition bound uses that the circuit's T^dagger is exactly the
    inverse of its T.  On 256 seeded frame codes it returns one inner-code column of T_ref^T each (1e-12).  With
    `with_outer=True` the registers are d[24], o[32], f[4], a[n], no gate touches an outer qubit and the gate list is
    the same after removing the 32 idle wires."""
    C = U.circ()
    T, Ti = C.basis_change(), C.basis_change(inverse=True)
    assert U.regs(Ti) == U.regs(T)
    fwd = [(inst.operation.name, tuple(T.find_bit(q).index for q in inst.qubits), tuple(float(x) for x in inst.operation.params)) for inst in T.data]
    bwd = [(inst.operation.name, tuple(Ti.find_bit(q).index for q in inst.qubits), tuple(float(x) for x in inst.operation.params)) for inst in Ti.data]
    assert bwd == [(INV.get(n, n), q, tuple(-x for x in p)) for n, q, p in reversed(fwd)]
    assert {n for n, _, _ in fwd} <= {"x", "z", "h", "s", "sdg", "t", "tdg", "rz", "p", "cx", "cz", "ccx", "rccx", "ccz", "swap", "ch"}
    fr = U.frame()
    rng = np.random.default_rng(20261104 + 162)
    rows = np.sort(rng.choice(fr.n, size=256, replace=False))
    b = U.run(Ti, fr.row_code[rows])
    codes = _ref.inner_codes()
    order = np.argsort(codes)
    pos = np.minimum(np.searchsorted(codes[order], b.keys), 38415)
    assert np.array_equal(codes[order][pos], b.keys)                 # every output is an inner code, f and a clean
    M = np.zeros((38416, 256), dtype=complex)
    np.add.at(M, (order[pos], b.cols), b.amps)
    want = fr.T[rows].T.toarray()
    ov = np.vdot(want, M)
    assert np.abs(M - (ov / abs(ov)) * want).max() <= 1e-12
    To = C.basis_change(with_outer=True)
    assert U.regs(To)[:3] == [("d", 24), ("o", 32), ("f", 4)] and not (U.touched(To) & set(range(24, 56)))
    shift = lambda i: i if i < 24 else i - 32
    assert [(n, tuple(shift(i) for i in q)) for n, q in U.skeleton(To)] == U.skeleton(T)


@pytest.mark.parametrize("alpha", [0.37, 0.91])
def test_M16_E1_electric_layer(alpha):
    """Native `build_UE(alpha)`: register d[24] only, diagonal, no CX, at most 8 phase gates (sum_l j_l (j_l + 1) is
    3/4 on the low and 5/4 on the high thermometer bit of each 2j field; the basis change is not needed because T leaves
    the j fields alone).  Checked directly on all 38 416 inner codes (each code multiplied by exp(-i alpha E), 1e-12) and
    by the evaluator (method "j_diagonal", no basis-change error); alpha -> -alpha rejected."""
    qc = U.circ().build_UE(alpha)
    assert U.regs(qc) == [("d", 24)] and U.ops(qc) <= U.ALLOWED
    lm = U.lm(qc)
    assert lm["cx"] == 0 and 0 < lm["n_rot"] <= 8 and lm["t_fixed"] == 0
    codes = _ref.inner_codes()
    b = U.run(qc, codes)
    o = np.argsort(b.cols)
    assert len(b.keys) == 38416 and np.array_equal(b.keys[o], codes)
    assert np.abs(b.amps[o] - np.exp(-1j * alpha * _ref.EJ_INNER)).max() <= 1e-12
    assert U.good(U.ev(qc, U.exact_target("UE", alpha=alpha)), method="j_diagonal")
    assert not U.ev(qc, U.exact_target("UE", alpha=-alpha)).ok
    with pytest.raises(ValueError):
        U.circ().build_UE(alpha, include_outer_electric=True)        # needs with_outer=True


def test_M16_E2_outer_electric_row(seed):
    """`build_UE(alpha, with_outer=True, include_outer_electric=True)` on d[24] + o[32]: diagonal; every 56-bit code of
    the physical states of 3 open-flux and 6 seeded labels (codes computed by `_ref.full_codes` from the M12 electric
    states) is multiplied by exp(-i alpha sum over all twelve links of j (j + 1)) (1e-12).  Without the flag no gate
    touches an outer qubit."""
    alpha = 0.37
    qc = U.circ().build_UE(alpha, with_outer=True, include_outer_electric=True)
    assert U.regs(qc) == [("d", 24), ("o", 32)]
    full = U.enc().full_labels()
    rng = np.random.default_rng(seed + 163)
    pick = [full[i] for i in sorted(rng.choice(len(full), size=6, replace=False))]
    physical_state = api("su2plaq.j1.exact:physical_state")
    energies = set()
    for lab in list(OPEN) + pick:
        keys = np.asarray(physical_state(lab)[0], dtype=np.int64)
        codes = _ref.full_codes(keys)
        b = U.run(qc, codes)
        o = np.argsort(b.cols)
        assert len(b.keys) == len(codes) and np.array_equal(b.keys[o], codes)
        E = _ref.electric_energy(keys)
        assert np.abs(b.amps[o] - np.exp(-1j * alpha * E)).max() <= 1e-12
        energies.add(round(float(E[0]), 9))
    assert len(energies) >= 5
    assert U.touched(U.circ().build_UE(alpha, with_outer=True)) <= set(range(24))


def test_M16_W1_wrap_core(seed):
    """`wrap_core(C)` = T^dagger C T for a spin-network circuit C on d[16] (+ ancillas), its data qubit s placed on frame
    wire SN_WIRE[s]: the empty circuit gives the identity and the spin-network electric layer gives U_E, both by the
    layered verdict and by direct simulation of the whole wrapped circuit on 64 seeded inner codes against the electric
    reference (1e-10); a spin-network class factor (a circuit WITH ancillas) gives that class factor; a wrong core is
    rejected with error > 1e-3; a core that carries the spin-network outer register is refused (ValueError)."""
    C, SC = U.circ(), U.sn()
    keys = U.sample_keys(seed + 164, 64)
    w0 = C.wrap_core(QuantumCircuit(QuantumRegister(16, "d")))
    assert U.regs(w0)[:2] == [("d", 24), ("f", 4)] and "o" not in [n for n, _ in U.regs(w0)]
    assert U.good(U.ev(w0, np.eye(650, dtype=complex)))
    M, leak = U.columns(w0, keys)
    assert leak <= 1e-10 and U.phase_error(M, _ref.reference_columns("UE", keys, alpha=0.0)) <= 1e-10
    w = C.wrap_core(SC.build_UE(0.37))
    assert U.good(U.ev(w, U.exact_target("UE", alpha=0.37)))
    M, leak = U.columns(w, keys)
    assert leak <= 1e-10 and U.phase_error(M, _ref.reference_columns("UE", keys, alpha=0.37)) <= 1e-10
    bad = U.ev(w, U.exact_target("UE", alpha=0.91))
    assert not bad.ok and bad.core_error > 1e-3
    sigma = ref12.CLASS_ORDER[0]
    core = SC.build_class(sigma, 0.61)
    assert core.num_qubits > 16
    assert U.good(U.ev(C.wrap_core(core), U.exact_target("class", beta=0.61, sigma=sigma)))
    wo = C.wrap_core(SC.build_UE(0.37), with_outer=True)
    assert U.regs(wo)[:3] == [("d", 24), ("o", 32), ("f", 4)] and not (U.touched(wo) & set(range(24, 56)))
    with pytest.raises(ValueError):
        C.wrap_core(SC.build_UE(0.37, with_outer=True))


@pytest.mark.parametrize("s", range(16))
def test_M16_B1_class_factor(s):
    """build_class(sigma, beta) = exp(-i beta Pi_sigma H_B Pi_sigma) on all 38 416 inner electric states, by the layered
    verdict (total_error <= 1e-10; the target identity is M16-X3); allowed gates only; gate skeleton independent of beta;
    every rotation angle either proportional to beta or a constant of the basis change (at most 32 constants: 16 per T);
    beta -> -beta rejected."""
    sigma = ref12.CLASS_ORDER[s]
    q1, q2 = U.circ().build_class(sigma, 0.61), U.circ().build_class(sigma, 0.23)
    assert U.regs(q1)[:2] == [("d", 24), ("f", 4)] and U.ops(q1) <= U.ALLOWED and q1.num_qubits <= 62
    assert U.skeleton(q1) == U.skeleton(q2)
    r1, r2 = U.rot(q1), U.rot(q2)
    const = [abs(a - b) <= 1e-12 for (_, _, a), (_, _, b) in zip(r1, r2)]
    assert sum(const) <= 32 and len(const) > sum(const)
    assert all(c or abs(a / 0.61 - b / 0.23) <= 1e-9 for c, (_, _, a), (_, _, b) in zip(const, r1, r2))
    assert U.good(U.ev(q1, U.exact_target("class", beta=0.61, sigma=sigma)))
    assert not U.ev(q1, U.exact_target("class", beta=-0.61, sigma=sigma)).ok


@pytest.mark.parametrize("beta", [0.61, pytest.param(0.23, marks=pytest.mark.slow), pytest.param(1.0, marks=pytest.mark.slow)])
def test_M16_B2_magnetic_layer(beta):
    """build_UB(beta) = U_15 ... U_0 on all inner electric states (layered verdict).  Rejected with core error > 1e-3: the
    exact exponential exp(-i beta K) (split error 0.10 / 0.67 / 1.47 at beta = 0.23 / 0.61 / 1.0), the reversed class
    order, beta -> -beta."""
    exact = api("su2plaq.j1.exact")
    qc = U.circ().build_UB(beta)
    assert U.regs(qc)[:2] == [("d", 24), ("f", 4)] and "o" not in [n for n, _ in U.regs(qc)] and U.ops(qc) <= U.ALLOWED
    assert U.good(U.ev(qc, exact.inner_target("UB", beta=beta)))
    rev = np.eye(650, dtype=complex)
    for sigma in reversed(ref12.CLASS_ORDER):
        rev = exact.inner_target("class", beta=beta, sigma=sigma) @ rev
    for wrong in (exact.inner_target("UBexact", beta=beta), exact.inner_target("UB", beta=-beta), rev):
        w = U.ev(qc, wrong)
        assert not w.ok and w.core_error > 1e-3


@pytest.mark.parametrize("s", [0, 13, 15])
def test_M16_B3_class_factor_direct(s, seed):
    """Direct simulation of the whole class circuit (57 qubits) on 28 seeded inner codes — 24 inside the support of
    Pi_sigma, 4 outside, where the factor must be the identity — against expm_multiply(-i beta Pi_sigma H_B Pi_sigma) in
    the electric basis: 2-norm error after one common phase <= 1e-10, leak <= 1e-10 (measured at most 1.2e-12 each); the reference
    with beta -> -beta differs by more than 1e-3.  Classes 0000, 1011 (three raised links) and 1111 (128 pairs)."""
    sigma = ref12.CLASS_ORDER[s]
    keys = U.sample_keys_in_class(seed + 165 + s, sigma, 24, 4)
    M, leak = U.columns(U.circ().build_class(sigma, 0.61), keys)
    V = _ref.reference_columns("class", keys, beta=0.61, sigma=sigma)
    ident = np.zeros_like(V)
    ident[keys, np.arange(len(keys))] = 1.0
    assert np.linalg.norm(V - ident, 2) > 0.1                                    # the sample is not all dark
    assert leak <= 1e-10 and U.phase_error(M, V) <= 1e-10
    assert U.phase_error(M, _ref.reference_columns("class", keys, beta=-0.61, sigma=sigma)) > 1e-3


@pytest.mark.parametrize("pair", [0, pytest.param(1, marks=pytest.mark.slow), pytest.param(2, marks=pytest.mark.slow)])
def test_M16_S1_step(pair):
    """build_step(alpha, beta) = U_B(beta) U_E(alpha) (electric layer first) on all inner electric states (layered
    verdict), at the nominal pair and (slow) the two alternates; the reversed product U_E U_B is rejected."""
    a, b = U.ANGLES[pair]
    qc = U.circ().build_step(a, b)
    assert U.ops(qc) <= U.ALLOWED and qc.num_qubits <= 62
    assert U.good(U.ev(qc, U.exact_target("step", alpha=a, beta=b))), (a, b)
    w = U.ev(qc, U.exact_target("UE", alpha=a) @ U.exact_target("UB", beta=b))
    assert not w.ok and w.core_error > 1e-3


def test_M16_S2_skeleton_angles_and_outer_register():
    """One gate skeleton at the three angle pairs; every rotation angle is c_alpha alpha + c_beta beta with constant
    coefficients and no constant term, or a constant of the basis change (the same number at every pair; at most 32).
    With the outer register: registers d[24], o[32], f[4], then scratch; no gate touches an outer qubit; after removing the
    32 idle outer wires the gate list is identical to the verified circuit, and the evaluator returns the same verdict
    for it without simulating 89 qubits."""
    circs = [U.circ().build_step(a, b) for a, b in U.ANGLES]
    assert all(U.skeleton(q) == U.skeleton(circs[0]) for q in circs)
    n_const = _is_linear_or_constant(circs, U.ANGLES)
    assert n_const <= 32 and n_const == 2 * U.lm(U.circ().basis_change())["n_rot"]
    a, b = U.ANGLES[0]
    qo = U.circ().build_step(a, b, with_outer=True)
    assert U.regs(qo)[:3] == [("d", 24), ("o", 32), ("f", 4)] and not (U.touched(qo) & set(range(24, 56)))
    shift = lambda i: i if i < 24 else i - 32
    assert [(n, tuple(shift(i) for i in q)) for n, q in U.skeleton(qo)] == U.skeleton(circs[0])
    assert [x for _, _, x in U.rot(qo)] == [x for _, _, x in U.rot(circs[0])]
    lay = U.enc().layout_of(qo)
    assert lay.data == list(range(24)) and lay.outer == list(range(24, 56)) and lay.ancilla == list(range(56, qo.num_qubits))
    v, vo = U.ev(circs[0], U.exact_target("step", alpha=a, beta=b)), U.ev(qo, U.exact_target("step", alpha=a, beta=b))
    assert U.good(vo) and vo.total_error == v.total_error


def test_M16_S3_closed_sector_analytic():
    """Analytic check on the closed-loop states chi_0, chi_1/2, chi_1 (outer links at j = 0): only the classes 0000 and
    1111 act on them, as exp(2 i beta X_{0,1/2}) and exp(2 i beta X_{1/2,1}), and E = 0, 3, 8, so with c = cos 2 beta,
    s = sin 2 beta
        step chi_0   = c chi_0 + i s c chi_1/2 - s^2 chi_1,
        step chi_1/2 = e^{-3 i alpha} (i s chi_0 + c^2 chi_1/2 + i s c chi_1).
    chi_0 is one inner code, chi_1/2 = W chi_0 a superposition of 16; the whole circuit is simulated on these 17 codes; both
    images agree with the formulas with ONE common phase (1e-10, measured 3.2e-12; this also fixes the relative phase of the electric and the
    magnetic layer).  Measured Gauss law on the evolved vacuum: || G^a_c step chi_0 || <= 1e-10 for all c, a with the
    independent inner generators (the outer links carry j = 0, so these are the full Gauss generators)."""
    a, b = U.ANGLES[0]
    X = _ref.closed_states()
    keys = np.flatnonzero(np.abs(X[:, 1]) > 1e-12)
    assert len(keys) == 16 and 0 not in keys
    M, leak = U.columns(U.circ().build_step(a, b), np.concatenate([[0], keys]))
    assert leak <= 1e-10
    got = np.stack([M[:, 0], M[:, 1:] @ X[keys, 1]], axis=1)
    c, s = np.cos(2 * b), np.sin(2 * b)
    want = np.stack([c * X[:, 0] + 1j * s * c * X[:, 1] - s * s * X[:, 2],
                     np.exp(-3j * a) * (1j * s * X[:, 0] + c * c * X[:, 1] + 1j * s * c * X[:, 2])], axis=1)
    assert U.phase_error(got, want) <= 1e-10
    for corner in range(4):
        for g in range(3):
            assert np.linalg.norm(ref12.inner_gauss(corner, g) @ got[:, 0]) <= 1e-10


@pytest.mark.parametrize("pair", [0, pytest.param(1, marks=pytest.mark.slow)])
def test_M16_S4_step_direct_and_bound_is_honest(pair, seed):
    """Direct simulation of the whole step circuit on 48 seeded inner codes against the electric-basis reference
    (U_E phases, then 16 x expm_multiply): 2-norm error after one common phase <= 1e-10 (measured 1.5e-11), leak <= 1e-10;
    it does not exceed the evaluator's bound total_error (+ 1e-12 for the reference itself): the layered bound is an upper
    bound on what is measured.  The reference with beta -> -beta differs by more than 1e-3."""
    a, b = U.ANGLES[pair]
    keys = U.sample_keys(seed + 166, 48)
    qc = U.circ().build_step(a, b)
    M, leak = U.columns(qc, keys)
    err = U.phase_error(M, _ref.reference_columns("step", keys, alpha=a, beta=b))
    assert leak <= 1e-10 and err <= 1e-10
    v = U.ev(qc, U.exact_target("step", alpha=a, beta=b))
    assert U.good(v) and err <= v.total_error + 1e-12
    assert U.phase_error(M, _ref.reference_columns("step", keys, alpha=a, beta=-b)) > 1e-3


@pytest.mark.parametrize("which", [0, 1, 2])
def test_M16_S5_gauss_law_measured_on_evolved_open_flux_states(which):
    """The Gauss law after one step, measured (not bounded) on a physical state with flux on the outer links: the M12
    electric state of the label is split into its distinct inner components, the whole step circuit is simulated on those
    inner codes, the evolved 12-link state is reassembled (the circuit acts as the identity on the outer links) and
    max_{c,a} ||G^a_c psi|| <= 1e-10 with the independent generators of all four ends of every corner (the project's
    Gauss tolerance; ||G^a_c|| <= 4; measured 3e-14 to 8e-13); the norm is 1 to 1e-10.  Control: one extra `z` on the k_L wire of
    link b (a phase that depends on a magnetic quantum number) gives a residual > 1e-3."""
    lab = OPEN[which]
    a, b = U.ANGLES[0]
    keys, amps = api("su2plaq.j1.exact:physical_state")(lab)
    keys, amps = np.asarray(keys, dtype=np.int64), np.asarray(amps, dtype=np.complex128)
    assert ref12.gauss_residual(keys, amps) <= 1e-10
    inner, outer = keys % _ref.N_KEYS, keys // _ref.N_KEYS
    assert outer.max() > 0
    u, inv = np.unique(inner, return_inverse=True)
    assert len(u) <= 81

    def evolve(qc):
        M, leak = U.columns(qc, u)
        ok, oa = [], []
        for i in range(len(keys)):
            col = M[:, inv[i]]
            nz = np.flatnonzero(np.abs(col) > 1e-15)
            ok.append(nz + outer[i] * _ref.N_KEYS)
            oa.append(col[nz] * amps[i])
        k, v = ref12.coalesce(np.concatenate(ok), np.concatenate(oa))
        return k, v, leak

    qc = U.circ().build_step(a, b)
    k, v, leak = evolve(qc)
    assert leak <= 1e-10 and abs(np.linalg.norm(v) - 1) <= 1e-10 and len(k) > len(keys)
    assert ref12.gauss_residual(k, v) <= 1e-10
    bad = qc.copy()
    bad.z(1)
    k, v, _ = evolve(bad)
    assert ref12.gauss_residual(k, v) > 1e-3
