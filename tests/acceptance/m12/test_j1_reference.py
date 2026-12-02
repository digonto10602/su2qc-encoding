"""M12-C1..C3, X1..X4, G1 — exact reference at j_max = 1 (prompts/500 §4 steps 12.1-12.3; docs/METHODS.md §14.1-14.3).

Counts by three routes (production enumeration, the independent enumeration of `_ref`, the 3x3 transfer matrix), the
plaquette matrix K on the 650 inner labels against an independent electric-basis reference (14-dimensional links, sympy
Clebsch-Gordan coefficients), the closed sector, the 16-class split H_B = sum_sigma Pi_sigma H_B Pi_sigma and the targets.
Tolerances: 1e-10 for the agreement of two independent constructions (project rule, prompts/001 §1; measured 3.1e-15,
scratch/planner/j1/proto_ref.json), 1e-12 for identities inside one construction (measured <= 2e-15).
Peak RSS of this file: about 0.25 GB (planner prototype 217 MB); wall about 10 s per reference build."""
import functools

import numpy as np
import pytest
from scipy.linalg import expm
from scipy.sparse.csgraph import connected_components

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref


@functools.lru_cache(maxsize=None)
def _labels():
    return api("su2plaq.exact.spinnet:inner_labels")(1.0)


@functools.lru_cache(maxsize=None)
def _K():
    return np.asarray(api("su2plaq.exact.spinnet:K_inner")(1.0))


@functools.lru_cache(maxsize=None)
def _Kref():
    return _ref.K_reference(_labels())


@pytest.mark.parametrize("jmax,expected", [(0.5, _ref.COUNTS_HALF), (1.0, _ref.COUNTS_J1)])
def test_M12_C1_state_counts(jmax, expected):
    """`counts(jmax)` returns the eight counts of docs/METHODS.md §14.1; equal to the independent enumeration of `_ref`
    (corner fusion rule) and to the golden values (65 250 physical states, 3 closed, 23 667 link-spin strings, 14 640 of them
    with >= 2 states, 33 083 923 far-end weighted, 650 inner labels, 3281 outer spin patterns with support, at most 152
    states per outer pattern; at j_max = 1/2: 433 / 2 / 256 / 95 / 17 362 / 47 / 128 / 17)."""
    got = api("su2plaq.j1.exact:counts")(jmax)
    assert {k: int(got[k]) for k in expected} == expected
    assert _ref.enumerate_counts(jmax) == expected
    assert expected["closed"] == int(round(2 * jmax)) + 1


@pytest.mark.parametrize("jmax,dim", [(0.5, 433), (1.0, 65250)])
def test_M12_C2_transfer_matrix(jmax, dim):
    """The four corners form a ring: N_phys = Tr M^4, M[j_p, j_n] = sum over the outer pair of the corner fusion count
    (the form a Lean kernel `decide` can check at j_max = 1; M = [[3,4,4],[4,7,6],[4,6,8]])."""
    assert api("su2plaq.j1.exact:transfer_count")(jmax) == dim == _ref.transfer_count(jmax)


def test_M12_C3_inner_labels_and_blocks():
    """K = K_inner(1) on the 650 inner labels ((j_b, j_r, j_t, j_l), (J_0..J_3)): real symmetric; it changes every inner spin
    by 1/2 and no J; 217 dark labels; connected components by size {1: 217, 2: 43, 3: 33, 4: 28, 5: 16, 6: 2, 7: 4, 8: 2};
    operator norm 2 sqrt 2 (the closed chain 0 - 1/2 - 1 with couplings 2, 2)."""
    labels, K = _labels(), _K()
    assert len(labels) == 650 == len(set(labels)) and K.shape == (650, 650)
    assert not np.iscomplexobj(K) and np.abs(K - K.T).max() <= 1e-12
    for i, k in zip(*np.nonzero(np.abs(K) > 1e-12)):
        (ja, Ja), (jb, Jb) = labels[i], labels[k]
        assert Ja == Jb and all(abs(abs(x - y) - 0.5) < 1e-12 for x, y in zip(ja, jb))
    assert int((np.abs(K).sum(axis=0) < 1e-12).sum()) == 217
    n, comp = connected_components(np.abs(K) > 1e-12, directed=False)
    sizes = np.bincount(np.bincount(comp))
    assert {s: int(c) for s, c in enumerate(sizes) if c} == _ref.COMPONENT_HIST_J1 and n == 345
    assert abs(np.linalg.norm(K, 2) - 2 * np.sqrt(2)) <= 1e-12


def test_M12_X1_electric_reference_matches_recoupling():
    """Independent dense reference (electric basis, 14^4 = 38 416 inner space, W = Tr U_b U_r U_t^dag U_l^dag from sympy
    Clebsch-Gordan coefficients) against the production recoupling (6j) matrix: on the 650 highest-weight inner-label states
    -(Psi^T W Psi + h.c.) = D K D with a diagonal sign matrix D (basis-sign gauge), residual <= 1e-10; spectra agree to
    1e-10; the label states are orthonormal (1e-12); W is Hermitian (1e-12) and does not leave their span (1e-10:
    Wigner-Eckart, W commutes with the inner Gauss generators and conserves J_c, M_c)."""
    ref, K = _Kref(), _K()
    assert ref["herm"] <= 1e-12 and np.abs(ref["gram"] - np.eye(650)).max() <= 1e-12 and ref["leak"] <= 1e-10
    d, res = _ref.sign_gauge(ref["K"], K)
    assert set(np.unique(d)) <= {-1.0, 1.0} and res <= 1e-10
    assert np.abs(np.sort(np.linalg.eigvalsh(ref["K"])) - np.sort(np.linalg.eigvalsh(K))).max() <= 1e-10


@pytest.mark.parametrize("g2", [0.5, 1.0, 2.0])
def test_M12_X2_closed_sector(g2):
    """Closed sector (outer links at j = 0): three states, all inner links at j = 0, 1/2, 1.  In the electric reference the
    Krylov space of W from the electric vacuum closes after three vectors with Lanczos coefficients (0; 1, 1): Tr U chi_j =
    chi_{j-1/2} + chi_{j+1/2} cut at j = 1.  Hence H = g^2/2 diag(0, 3, 8) - (2/g^2) [[0,1,0],[1,0,1],[0,1,0]] up to basis
    signs; the production closed block has the same moduli and the same spectrum (1e-12); eigenvalues of H_B: 0, +-2 sqrt 2."""
    labels, K = _labels(), _K()
    idx = {lab: i for i, lab in enumerate(labels)}
    cl = [idx[((j,) * 4, (0.0,) * 4)] for j in _ref.SPINS]
    Kc = K[np.ix_(cl, cl)]
    assert np.abs(np.abs(Kc) - 2 * np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])).max() <= 1e-12
    assert np.abs(np.abs(K[cl]).sum(axis=1) - np.abs(Kc).sum(axis=1)).max() <= 1e-12   # the closed block is a component of K
    HE = np.diag([0.0, 3.0, 8.0])
    exact = 0.5 * g2 * HE - (2 / g2) * np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
    assert np.abs(np.linalg.eigvalsh(0.5 * g2 * HE + Kc / g2) - np.linalg.eigvalsh(exact)).max() <= 1e-12
    assert np.abs(np.linalg.eigvalsh(Kc) - np.array([-2 * np.sqrt(2), 0, 2 * np.sqrt(2)])).max() <= 1e-12
    # independent: Lanczos of the electric W from the electric vacuum (key 0)
    W = _ref.plaquette_W()
    v0 = np.zeros(_ref.N_INNER_ELECTRIC)
    v0[0] = 1.0
    v1 = W @ v0
    b1 = np.linalg.norm(v1)
    w2 = W @ (v1 / b1) - b1 * v0
    b2 = np.linalg.norm(w2)
    w3 = W @ (w2 / b2) - b2 * (v1 / b1)
    assert abs(b1 - 1) <= 1e-12 and abs(b2 - 1) <= 1e-12 and np.linalg.norm(w3) <= 1e-12 and abs(v0 @ v1) <= 1e-12


def test_M12_X3_class_split():
    """`class_hamiltonians(1.0)`: 16 real symmetric matrices H_sigma = Pi_sigma K Pi_sigma in `CLASS_ORDER` (index
    s_b + 2 s_r + 4 s_t + 8 s_l ascending), Pi_sigma = links with j_l in {sigma_l/2, sigma_l/2 + 1/2}; their sum is K exactly
    (every transition moves each link between adjacent spins); each is a matching (at most one non-zero per column), with
    376 pairs in total, per class as in `_ref.CLASS_PAIRS_J1`; no two classes commute (120 pairs)."""
    exact = api("su2plaq.j1.exact")
    labels, K = _labels(), _K()
    assert tuple(tuple(s) for s in exact.CLASS_ORDER) == _ref.CLASS_ORDER
    Hs = [np.asarray(h) for h in exact.class_hamiltonians(1.0)]
    assert len(Hs) == 16 and np.abs(sum(Hs) - K).max() <= 1e-12
    for sigma, H in zip(_ref.CLASS_ORDER, Hs):
        p = _ref.class_projector(labels, sigma)
        assert np.abs(H - p[:, None] * K * p[None, :]).max() <= 1e-12 and np.abs(H - H.T).max() <= 1e-12
        nz = np.abs(H) > 1e-12
        assert nz.sum(axis=0).max() == 1 and int(nz.sum()) // 2 == _ref.CLASS_PAIRS_J1[sigma]
    for a in range(16):
        for b in range(a + 1, 16):
            assert np.linalg.norm(Hs[a] @ Hs[b] - Hs[b] @ Hs[a]) > 1e-6, (a, b)


def test_M12_X4_targets():
    """`inner_target(kind, alpha, beta, sigma)` on the 650 inner labels: 'UE' = exp(-i alpha sum_l j_l (j_l + 1));
    'class' = exp(-i beta H_sigma); 'UB' = U_15 ... U_1 U_0 (class 0 acts first); 'UBexact' = exp(-i beta K) (reference
    only); 'step' = UB UE (first order; no second-order step is defined at j_max = 1).  All unitary to 1e-12.  The split
    error ||UB - UBexact||_2 is second order in beta: slope in [1.9, 2.1] between beta = 0.05 and 0.025 (measured 1.9994),
    0.6748 at beta = 0.61 (asserted in [0.67, 0.68]; scratch/planner/j1/proto_ref.json)."""
    exact = api("su2plaq.j1.exact")
    labels, K = _labels(), _K()
    Hs = [np.asarray(h) for h in exact.class_hamiltonians(1.0)]
    a, b = 0.37, 0.61
    UE = exact.inner_target("UE", alpha=a)
    assert np.abs(UE - np.diag(np.exp(-1j * a * _ref.electric_diagonal(labels)))).max() <= 1e-12
    prod = np.eye(650, dtype=complex)
    for sigma, H in zip(_ref.CLASS_ORDER, Hs):
        Us = exact.inner_target("class", beta=b, sigma=sigma)
        assert np.abs(Us - expm(-1j * b * H)).max() <= 1e-12
        prod = Us @ prod
    UB = exact.inner_target("UB", beta=b)
    assert np.abs(UB - prod).max() <= 1e-12 and np.abs(UB.conj().T @ UB - np.eye(650)).max() <= 1e-12
    assert np.abs(exact.inner_target("UBexact", beta=b) - expm(-1j * b * K)).max() <= 1e-12
    assert np.abs(exact.inner_target("step", alpha=a, beta=b) - UB @ UE).max() <= 1e-12
    err = {x: np.linalg.norm(exact.inner_target("UB", beta=x) - expm(-1j * x * K), 2) for x in (0.61, 0.05, 0.025)}
    assert 0.67 <= err[0.61] <= 0.68 and 1.9 <= np.log2(err[0.05] / err[0.025]) <= 2.1
    with pytest.raises(ValueError):
        exact.inner_target("nonsense", alpha=a, beta=b)
    with pytest.raises(ValueError):
        exact.inner_target("class", beta=b)                       # sigma is required


def test_M12_G1_plaquette_terms_are_gauge_invariant():
    """Reference lock (green from the start): on the 14^4 inner space the truncated plaquette W and every class term
    Pi_sigma W Pi_sigma commute with the inner part of the Gauss generators G^a_c (max entry <= 1e-12; the outer ends
    commute trivially), and sum_sigma Pi_sigma W Pi_sigma = W.  W is checked for a = x, y, z; the class terms for a = x, z
    (G^y = -i [G^z, G^x], so the Jacobi identity gives a = y)."""
    W = _ref.plaquette_W()
    terms = []
    for sigma in _ref.CLASS_ORDER:
        P = _ref.spin_projector_inner(sigma)
        terms.append(P @ W @ P)
    assert abs(sum(terms) - W).max() <= 1e-12
    for c in range(4):
        for a in range(3):
            G = _ref.inner_gauss(c, a)
            for X in ([W] + terms if a != 1 else [W]):
                C = G @ X - X @ G
                assert (abs(C).max() if C.nnz else 0.0) <= 1e-12, (c, a)
