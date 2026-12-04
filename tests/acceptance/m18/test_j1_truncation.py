"""M18-X1..X4 — what raising the truncation from j_max = 1/2 to j_max = 1 changes in the spectrum of one plaquette
(prompts/506 §3.2, step 18.1; docs/METHODS.md §14.15).  Production module: `su2plaq.crosscheck.truncation`.

X1  exact identity: the j_max = 1/2 plaquette operator is a principal block of the j_max = 1 operator (same labels, same matrix
    elements), every physical state of the small truncation is a physical state of the large one, and the coupling of the block to
    the new states ("leak") is the one the identity (P K (1-P)) ((1-P) K P) = P K^2 P - (P K P)^2 gives.
X2  consequence (Cauchy interlacing): lambda_k(H_1) <= lambda_k(H_1/2) <= lambda_{k + 64 817}(H_1) for the 433 levels, at three
    couplings; the lowest levels are the closed-sector ones; trace sum rule against an enumeration that shares nothing with the
    project; the 433 levels equal the Kogut-Susskind levels of the M11 cross-check (`crosscheck.ks`).
X3  analytic limit: the closed sector (no flux on the outer links) without truncation is a Mathieu problem,
    E_k = (g^2 / 8) (b_{2k+2}(16 / g^4) - 4); the truncated ground level decreases monotonically to it.
X4  refusals: arguments outside the built range raise ValueError (never a silent answer).

Tolerances: 1e-12 for algebra of real matrices with entries of order one (measured 0.0 and 4e-15), 1e-10 for two constructions of
one operator and for the Mathieu value (project rule, prompts/001 §1; measured <= 4e-15, and <= 5e-16 between scipy's characteristic
values and the j_max = 20 matrix), 1e-8 relative for sums of 65 250 levels (measured: equal to the last bit).  Not slow: 5 s single process, 0.4 GB."""
from __future__ import annotations

import numpy as np
import pytest

from tests.acceptance._api import api
from tests.acceptance.m18._util import ALG, G2S, T, TOL, closed_matrix, electric_sum, mathieu_level

N_HALF, N_ONE = 433, 65250


def test_M18_X1_half_truncation_is_a_principal_block():
    tr = T()
    in_h, Kh, gh = tr.physical_blocks(0.5)
    in_1, K1, g1 = tr.physical_blocks(1.0)
    Kh, K1 = np.asarray(Kh, dtype=float), np.asarray(K1, dtype=float)
    assert (len(in_h), len(in_1)) == (47, 650) and Kh.shape == (47, 47) and K1.shape == (650, 650)
    assert np.abs(K1 - K1.T).max() <= ALG and np.abs(Kh - Kh.T).max() <= ALG
    assert np.abs(K1 - np.asarray(api("su2plaq.exact.spinnet:K_inner")(1.0))).max() <= ALG       # the operator locked by M12-X1
    for groups, n_pat, n_phys, biggest in ((gh, 128, N_HALF, 17), (g1, 3281, N_ONE, 152)):      # METHODS §14.1
        sizes = [len(v) for v in groups.values()]
        assert (len(groups), sum(sizes), max(sizes)) == (n_pat, n_phys, biggest)
        assert all(len(o) == 8 and len(set(np.asarray(v).tolist())) == len(v) for o, v in groups.items())
    e = tr.embedding(0.5, 1.0)
    S = np.asarray(e["index"], dtype=int)
    assert [in_1[i] for i in S] == list(in_h)
    assert set(S.tolist()) == {i for i, lab in enumerate(in_1) if max(lab[0]) <= 0.5}             # exactly the labels with all inner spins <= 1/2
    assert (e["n_small"], e["n_big"], e["n_phys_small"], e["n_phys_big"]) == (47, 650, N_HALF, N_ONE)
    assert 0.0 <= e["residual"] <= ALG and np.abs(K1[np.ix_(S, S)] - Kh).max() <= ALG
    assert e["physical_subset"] is True
    for o, idx in gh.items():                                                                    # the same statement, checked here
        assert o in g1 and set(S[np.asarray(idx)].tolist()) <= set(np.asarray(g1[o]).tolist()), o
    G = (K1 @ K1)[np.ix_(S, S)] - Kh @ Kh                                                        # = (P K (1-P)) ((1-P) K P), positive semi-definite
    ev = np.linalg.eigvalsh(0.5 * (G + G.T))
    assert ev[0] >= -TOL and abs(e["leak"] ** 2 - ev[-1]) <= TOL
    assert 0.5 < e["leak"] <= 2.0 * np.sqrt(2.0) + TOL                                            # non-trivial; a block of K cannot exceed ||K|| = 2 sqrt 2


@pytest.mark.parametrize("g2", G2S)
def test_M18_X2_levels_interlace_and_sum_rule(g2):
    tr = T()
    lh, l1 = np.asarray(tr.physical_levels(0.5, g2)), np.asarray(tr.physical_levels(1.0, g2))
    assert lh.shape == (N_HALF,) and l1.shape == (N_ONE,)
    assert np.all(np.diff(lh) >= 0) and np.all(np.diff(l1) >= 0)
    assert (lh - l1[:N_HALF]).min() >= -TOL                                                      # lambda_k(H_1) <= lambda_k(H_1/2)
    assert (l1[N_ONE - N_HALF:] - lh).min() >= -TOL                                              # lambda_k(H_1/2) <= lambda_{k + N - n}(H_1)
    assert abs(lh[0] - (0.75 * g2 - np.sqrt(0.5625 * g2 ** 2 + 4.0 / g2 ** 2))) <= TOL           # closed sector, 2 x 2 (Report 11)
    assert abs(l1[0] - np.linalg.eigvalsh(closed_matrix(1.0, g2))[0]) <= TOL                     # closed sector, 3 x 3 (METHODS §14.2)
    assert l1[0] < lh[0] - 1e-6                                                                  # the larger space lowers the ground level
    for jmax, lv in ((0.5, lh), (1.0, l1)):                                                      # Tr H = (g2/2) Tr H_E (H_B has no diagonal)
        n, es = electric_sum(jmax)
        assert n == len(lv) and abs(lv.sum() - 0.5 * g2 * es) <= 1e-8 * (1.0 + abs(0.5 * g2 * es))
    n, es_in = electric_sum(1.0, inner_only=True)
    li = np.asarray(tr.physical_levels(1.0, g2, include_outer_electric=False))
    assert li.shape == (N_ONE,) and abs(li.sum() - 0.5 * g2 * es_in) <= 1e-8 * (1.0 + abs(0.5 * g2 * es_in))
    ks = np.linalg.eigvalsh(np.asarray(api("su2plaq.crosscheck.ks:ks_hamiltonian")("twelve", g2, include_outer_electric=True)))
    assert np.abs(lh - ks).max() <= TOL                                                          # the levels of the M11 cross-check


@pytest.mark.parametrize("g2", G2S)
def test_M18_X3_closed_sector_reaches_the_mathieu_value(g2):
    tr = T()
    for jmax in (0.5, 1.0):
        assert np.abs(np.asarray(tr.closed_levels(jmax, g2)) - np.linalg.eigvalsh(closed_matrix(jmax, g2))).max() <= ALG
        assert abs(tr.physical_levels(jmax, g2)[0] - tr.closed_levels(jmax, g2)[0]) <= TOL       # the ground state has no outer flux
    big = np.linalg.eigvalsh(closed_matrix(20.0, g2))                                            # 41 loop states, written out here
    ex0, ex1 = mathieu_level(g2, 0), mathieu_level(g2, 1)
    assert abs(big[0] - ex0) <= TOL and abs(big[1] - ex1) <= TOL
    assert abs(tr.closed_exact(g2) - ex0) <= ALG and abs(tr.closed_exact(g2, 1) - ex1) <= ALG * max(1.0, abs(ex1))
    assert abs(tr.closed_levels(20.0, g2)[0] - ex0) <= TOL
    e0 = [float(tr.closed_levels(k / 2.0, g2)[0]) for k in range(0, 9)]                          # j_max = 0, 1/2, ..., 4
    assert e0[0] == 0.0 and all(b <= a + ALG for a, b in zip(e0, e0[1:])) and e0[-1] >= ex0 - TOL   # variational: from above
    err_half, err_one = e0[1] - ex0, e0[2] - ex0
    assert 0.0 < err_one <= 0.5 * err_half                                                       # measured ratios 0.274, 0.084, 0.0081


def test_M18_X4_refusals():
    tr = T()
    for bad in (lambda: tr.physical_levels(1.5, 1.0), lambda: tr.physical_blocks(2.0), lambda: tr.physical_levels(1.0, 0.0),
                lambda: tr.physical_levels(1.0, -1.0), lambda: tr.closed_levels(0.75, 1.0), lambda: tr.closed_levels(-0.5, 1.0),
                lambda: tr.closed_levels(1.0, float("nan")), lambda: tr.closed_exact(0.0), lambda: tr.closed_exact(1.0, -1)):
        with pytest.raises(ValueError):
            bad()
    assert np.asarray(tr.closed_levels(0.0, 1.0)).tolist() == [0.0]
