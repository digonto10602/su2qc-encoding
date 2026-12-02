"""M14-C1, K1, X1, X2 — the loop-string-hadron (LSH) model at j_max = 1 (prompts/502 §3.1, steps 14.1-14.2; docs/METHODS.md
§14.8a, §14.11; docs/METHODS-lsh.md L2-L4).

C1: 14 valid site codes (flux cap N <= 2 on the two physical legs), 650 inner codes, the uniform cap on loop numbers is a
    different truncation.
K1: the ladder factors used at loop numbers up to 2 are derived in the Schwinger-boson Fock space of a site
    (tests/acceptance/m7/_ref.py), not assumed.
X1: the plaquette operator built from loop-number arithmetic alone equals the recoupling (6j) operator of route B entry by
    entry, which M12-X1 ties to the electric basis.
X2: the targets of the encoding (electric phase, 16 class factors, step) equal an independent construction in LSH variables.

Tolerances: 1e-12 for entries of real matrices built from square roots of small rationals and for Fock-space overlaps
(measured 1.8e-15 and <= 2e-15: three orders of headroom over float64 rounding of sums of at most 16 products of four
factors); 1e-10 for unitaries from matrix exponentials (project rule for two independent constructions, prompts/500 §6 T3;
measured <= 5e-15).  Peak RSS < 1 GB; run time about 30 s."""
import itertools
import math

import numpy as np
from scipy.linalg import expm

from tests.acceptance._api import api
from tests.acceptance.m7 import _ref as fock
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m14 import _ref

TOL = 1e-12
TOL_U = 1e-10


def _lsh():
    return api("su2plaq.j1.lsh")


def test_M14_C1_site_codes_and_counts():
    """Valid site codes = loop-number triples with N_1 <= 2 and N_2 <= 2: 14, in bijection with the spin triples
    (j_1, j_2, J), j_1, j_2 <= 1, that obey the triangle rule (3, 4, 4, 2, 1 of them at virtual flux 0..4).  Inner codes
    (four site-valid 'in' sites + Abelian Gauss law on the inner links): 650 = the number of inner labels.  A uniform cap
    l <= 1 on the loop numbers keeps only 82 of them and loses e.g. (j_p, j_n, J) = (1, 1, 0), whose loop numbers are
    (2, 0, 0); the flux cap N <= 1 gives the 47 codes of j_max = 1/2."""
    L = _lsh()
    assert L.FLUX_CAP == 2 and (L.N_DATA, L.N_OUTER) == (24, 24)
    assert set(map(tuple, L.VALID_SITES)) == set(_ref.VALID_SITES) and len(L.VALID_SITES) == _ref.N_SITE_CODES == 14
    spins = (0.0, 0.5, 1.0)
    triples = [(a, b, J) for a in spins for b in spins for J in (k / 2 for k in range(5)) if ref12.triangle(a, b, J)]
    assert len(triples) == 14
    sites = {tuple(L.site_loops(*t)) for t in triples}
    assert sites == set(_ref.VALID_SITES) and all(tuple(L.site_loops(*t)) == _ref.site_of_spins(*t) for t in triples)
    for l in itertools.product(range(4), repeat=3):
        assert bool(L.site_valid(l)) == (l in _ref.VALID_SITES), l
        assert tuple(L.site_flux(l)) == _ref.site_flux(l)
    hist = {}
    for l in _ref.VALID_SITES:
        hist[_ref.site_flux(l)[2]] = hist.get(_ref.site_flux(l)[2], 0) + 1
    assert hist == _ref.NV_HIST
    inner = _ref.inner_site_patterns()
    assert len(inner) == _ref.N_INNER == ref12.COUNTS_J1["inner_labels"]
    codes = np.asarray(L.inner_codes_sorted())
    assert codes.dtype.kind == "i" and codes.tolist() == sorted(_ref.pack(s) for s in inner)
    assert len(_ref.inner_site_patterns(lmax=1)) == 82 and len(_ref.inner_site_patterns(cap=1)) == 47
    assert _ref.site_of_spins(1.0, 1.0, 0.0) == (2, 0, 0)
    assert ((2, 0, 0),) * 4 in inner and ((2, 0, 0),) * 4 not in _ref.inner_site_patterns(lmax=1)


def test_M14_K1_ladder_factors_from_prepotentials():
    """For each of the 14 valid site codes and the four sign pairs, the dressed ladder factor of `_ref.ladder` (the formula
    of the module docstring) equals <l'| (N_n + 1)^(-1/2) L^{sigma_p sigma_n} (N_p + 1)^(-1/2) |l> computed with
    Schwinger-boson operators in the Fock space of the site (56 cases; the loop states involved are orthonormal), and the
    production function `su2plaq.lsh.operators.ladder_amplitude` returns the same."""
    prod = api("su2plaq.lsh.operators:ladder_amplitude")
    states = set(_ref.VALID_SITES)
    for l in _ref.VALID_SITES:
        for s in _ref.SIGMAS:
            r = _ref.ladder(l, *s)
            if r is not None:
                states.add(tuple(r[0]))
    states = sorted(states)
    assert all(max(_ref.site_flux(l)) <= fock.NMAX for l in states)
    G = np.array([[fock.loop_state(x) @ fock.loop_state(y) for y in states] for x in states])
    assert np.abs(G - np.eye(len(states))).max() <= TOL
    n = 0
    for l in _ref.VALID_SITES:
        for sp_, sn_ in _ref.SIGMAS:
            out = fock.dressed_ladder(sp_, sn_) @ fock.loop_state(l)
            r, p = _ref.ladder(l, sp_, sn_), prod(l, sp_, sn_)
            if r is None:
                assert p is None and np.abs(out).max() <= TOL, (l, sp_, sn_)
            else:
                assert p is not None and tuple(p[0]) == tuple(r[0]) and abs(p[1] - r[1]) <= TOL, (l, sp_, sn_)
                assert np.abs(out - r[1] * fock.loop_state(tuple(r[0]))).max() <= TOL, (l, sp_, sn_)
            n += 1
    assert n == 56


def test_M14_X1_plaquette_from_loop_arithmetic():
    """K_LSH = -(P + P^T) on the 650 inner codes, P from the four vertex factors with every term that leaves the flux cap
    dropped: the production `j1.lsh.K_lsh()` (ascending code order) equals the independent `_ref.plaquette()` and, reordered
    through the codec, `exact.spinnet.K_inner(1.0)` ENTRY BY ENTRY (no sign gauge, as at j_max = 1/2: METHODS-lsh L4).
    752 non-zero entries, 217 dark codes, operator norm 2 sqrt 2."""
    L = _lsh()
    codes, K = _ref.plaquette()
    assert np.asarray(L.inner_codes_sorted()).tolist() == codes.tolist()
    Kp = np.asarray(L.K_lsh())
    assert Kp.shape == (650, 650) and np.abs(Kp - Kp.T).max() <= TOL and np.abs(Kp - K).max() <= TOL
    labels = api("su2plaq.exact.spinnet:inner_labels")(1.0)
    lc = np.array([_ref.code_of_label(lab) for lab in labels])
    assert sorted(lc.tolist()) == codes.tolist()
    o = np.argsort(lc)
    K6 = np.asarray(api("su2plaq.exact.spinnet:K_inner")(1.0))[np.ix_(o, o)]
    assert np.abs(K - K6).max() <= TOL
    assert int((np.abs(K) > TOL).sum()) == 752 and int((np.abs(K).sum(axis=0) <= TOL).sum()) == 217
    assert abs(np.linalg.norm(K, 2) - 2 * math.sqrt(2)) <= TOL_U


def test_M14_X2_targets_in_lsh_variables(seed):
    """Targets of the encoding (label order of `exact.spinnet.inner_labels(1.0)`) against a construction that uses LSH
    variables only: electric phase exp(-i alpha sum_c j_n (j_n + 1)) with j_n = N_2 / 2 of the 'in' sites; class projector
    of sigma from the same fluxes (link n(c) = c has spin in {sigma_c / 2, (sigma_c + 1) / 2}); class factor
    exp(-i beta Pi K_LSH Pi); U_B = product in class order, class 0 first; step = U_B U_E.  Three class factors (0, 6, 15),
    U_E and the step at one seeded angle pair."""
    enc = _lsh().LSHJ1()
    rng = np.random.default_rng(seed)
    alpha, beta = float(rng.uniform(0.2, 1.5)), float(rng.uniform(0.2, 1.0))
    labels = enc.inner_labels()
    sites = [_ref.label_sites(lab)[0] for lab in labels]
    codes, K = _ref.plaquette()
    pos = {int(c): i for i, c in enumerate(codes)}
    idx = [pos[_ref.pack(s)] for s in sites]
    K = K[np.ix_(idx, idx)]
    UE = np.diag(np.exp(-1j * alpha * np.array([_ref.electric_inner(s) for s in sites])))
    Nn = np.array([[_ref.site_flux(l)[1] for l in s] for s in sites])            # column c = flux of inner link c
    factors = []
    for sigma in ref12.CLASS_ORDER:
        p = np.all((Nn == np.array(sigma)) | (Nn == np.array(sigma) + 1), axis=1).astype(float)
        factors.append(expm(-1j * beta * (p[:, None] * K * p[None, :])))
    assert np.abs(enc.inner_target("UE", alpha=alpha) - UE).max() <= TOL_U
    for s in (0, 6, 15):
        assert np.abs(enc.inner_target("class", beta=beta, sigma=ref12.CLASS_ORDER[s]) - factors[s]).max() <= TOL_U, s
    UB = np.eye(650, dtype=complex)
    for F in factors:
        UB = F @ UB
    assert np.abs(enc.inner_target("UB", beta=beta) - UB).max() <= TOL_U
    assert np.abs(enc.inner_target("step", alpha=alpha, beta=beta) - UB @ UE).max() <= TOL_U
