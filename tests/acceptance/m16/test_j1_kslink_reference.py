"""M16-X1, X2, X3, X4 — the Clebsch-Gordan frame of the KS link basis at j_max = 1 and the identity behind the layered
verification (prompts/503 §3.2-3.3, step 16.1; docs/METHODS.md §14.12).

T_ref: the orthogonal 38 416 x 38 416 matrix from the inner electric states |j, m_L, m_R>^4 to the coupled states
|j; J_c, M_c> (`_ref.Frame`, built from sympy Clebsch-Gordan coefficients; conventions in `_ref`).  Claims locked here:
  X1  T_ref is orthogonal and its 38 416 rows are the states (label, M) with distinct frame codes;
  X2  T_ref W T_ref^T = P (x) 1_M entry by entry, with the production label operator K = -(P + P^T) (P = P^T): the
      electric plaquette of `tests/acceptance/m12/_ref.py` IS the 6j operator of route B in this frame, with no sign matrix
      (M12-X1 fixed K only up to a diagonal sign matrix D — audit note N7 of reports/audits/312; this test removes the D);
  X3  for each of the 16 classes, T_ref^T (H_sigma (x) 1_M) T_ref = Pi_sigma H_B Pi_sigma in the electric basis, with the
      production class Hamiltonians: so the target of a KS-link circuit is T_ref^T (V (x) 1) T_ref for the 650 x 650
      targets V of M12, and the ordered class product means the same thing in both bases;
  X4  the inner Gauss generators act on the frame states as the standard spin-J matrices on M (the frame is the
      decomposition of the corner into irreducible representations; G^z_c = M_c).
Tolerances 1e-12: products of at most four Clebsch-Gordan coefficients and sums of at most 81 terms in double precision
(measured by the planner: X1 2.3e-15, X2 2.7e-15, X3 2.8e-16, X4 7.1e-15).  Peak RSS about 0.4 GB; the file takes about 40 s."""
import numpy as np
import scipy.sparse as sp

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m16 import _ref
from tests.acceptance.m16._util import frame, labels


def test_M16_X1_frame_is_orthogonal_and_complete():
    """650 labels; sum over labels of prod_c (2 J_c + 1) = 38 416 = 14^4 frame states; T_ref T_ref^T = 1 and
    T_ref^T T_ref = 1 (1e-12); 344 047 non-zero entries, at most 81 per column (3^4: two j = 1 ends at every corner);
    frame codes distinct, 28 bits, and the j fields of a frame code are those of every electric state it contains."""
    fr = frame()
    L = labels()
    assert len(L) == 650 and fr.n == _ref.N_KEYS == 38416
    assert sum(int(round(np.prod([2 * J + 1 for J in lab[1]]))) for lab in L) == 38416
    T = fr.T
    assert abs(T @ T.T - sp.identity(fr.n)).max() <= 1e-12 and abs(T.T @ T - sp.identity(fr.n)).max() <= 1e-12
    assert T.nnz == 344047 and int(np.diff(T.tocsc().indptr).max()) == 81
    assert len(np.unique(fr.row_code)) == 38416 and int(fr.row_code.max()) < 1 << 28
    jmask = sum(1 << w for w in _ref.J_WIRES)
    coo = T.tocoo()
    assert np.array_equal(fr.row_code[coo.row] & jmask, _ref.inner_codes()[coo.col] & jmask)
    codes = _ref.inner_codes()
    assert len(np.unique(codes)) == 38416 and int(codes.max()) < 1 << 24


def test_M16_X2_plaquette_is_the_label_operator_in_the_frame():
    """T_ref W T_ref^T = (-K / 2) (x) 1_M, entry by entry (1e-12), K the production `exact.spinnet.K_inner(1.0)`; W is
    symmetric (1e-14) so H_B = -(W + W^T) = T_ref^T (K (x) 1_M) T_ref."""
    fr = frame()
    K = np.asarray(api("su2plaq.exact.spinnet:K_inner")(1.0))
    assert K.shape == (650, 650) and np.abs(K - K.T).max() <= 1e-14
    W = ref12.plaquette_W()
    assert abs(W - W.T).max() <= 1e-14
    A = (fr.T @ W @ fr.T.T).tocsr()
    assert abs(A - fr.lift(-K / 2)).max() <= 1e-12
    assert abs(fr.T.T @ fr.lift(K) @ fr.T - _ref.electric_HB()).max() <= 1e-12


def test_M16_X3_class_hamiltonians_lift_to_the_electric_basis():
    """For all 16 classes (order of `CLASS_ORDER`, class index s = sigma_b + 2 sigma_r + 4 sigma_t + 8 sigma_l):
    T_ref^T (H_sigma (x) 1_M) T_ref = Pi_sigma H_B Pi_sigma (1e-12) with the production `j1.exact.class_hamiltonians`;
    the 16 lifted terms sum to H_B."""
    fr = frame()
    Hs = api("su2plaq.j1.exact:class_hamiltonians")(1.0)
    assert len(Hs) == 16
    total = sp.csr_matrix((fr.n, fr.n))
    for s, sigma in enumerate(ref12.CLASS_ORDER):
        assert s == sigma[0] + 2 * sigma[1] + 4 * sigma[2] + 8 * sigma[3]
        E = (fr.T.T @ fr.lift(np.asarray(Hs[s])) @ fr.T).tocsr()
        assert abs(E - _ref.electric_class_H(sigma)).max() <= 1e-12, sigma
        total = total + E
    assert abs(total - _ref.electric_HB()).max() <= 1e-12


def test_M16_X4_gauss_generators_are_spin_matrices_on_M():
    """For every corner c: T_ref G^z_c T_ref^T is diagonal with entries M_c, and T_ref (G_c . G_c) T_ref^T is diagonal
    with entries J_c (J_c + 1) (inner part of the Gauss generator, `ref12.inner_gauss`), both to 1e-12; the raising
    operator G^x + i G^y maps (J, M) to (J, M + 1) with the Condon-Shortley matrix element sqrt(J (J + 1) - M (M + 1)) > 0;
    the second half of that convention, <j_1 j_1, j_2 (J - j_1) | J J> > 0, holds for the 14 triples (j_1, j_2, J)."""
    triples = [(a, b, J) for a in ref12.SPINS for b in ref12.SPINS for J in [x / 2 for x in range(5)] if ref12.triangle(a, b, J)]
    assert len(triples) == 14 and all(ref12.cg(a, a, b, J - a, J, J) > 0 for a, b, J in triples)
    fr = frame()
    L = labels()
    Jrow = np.array([L[a][1] for a in fr.row_label])                        # (rows, 4)
    Mrow = np.zeros((fr.n, 4))
    for (a, Ms), r in fr.row_of.items():
        Mrow[r] = Ms
    for c in range(4):
        G = [ref12.inner_gauss(c, a) for a in range(3)]
        Gz = (fr.T @ G[2] @ fr.T.T).tocsr()
        assert abs(Gz - sp.diags(Mrow[:, c])).max() <= 1e-12
        C2 = (fr.T @ sum(g @ g for g in G) @ fr.T.T).tocsr()
        assert abs(C2 - sp.diags(Jrow[:, c] * (Jrow[:, c] + 1))).max() <= 1e-12
        Gp = (fr.T @ (G[0] + 1j * G[1]) @ fr.T.T).tocoo()
        keep = np.abs(Gp.data) > 1e-12
        r, q, v = Gp.row[keep], Gp.col[keep], Gp.data[keep]
        assert np.array_equal(fr.row_label[r], fr.row_label[q])
        other = [x for x in range(4) if x != c]
        assert np.abs(Mrow[r][:, other] - Mrow[q][:, other]).max() == 0 and np.all(Mrow[r, c] == Mrow[q, c] + 1)
        want = np.sqrt(Jrow[q, c] * (Jrow[q, c] + 1) - Mrow[q, c] * (Mrow[q, c] + 1))
        assert np.abs(v - want).max() <= 1e-12
        assert len(v) == int((Mrow[:, c] < Jrow[:, c] - 1e-9).sum())
