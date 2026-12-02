"""Independent reference for the M14 (loop-string-hadron encoding at j_max = 1) acceptance tests (LOCKED; numpy only, no
project imports).

Model (docs/METHODS-lsh.md L1-L4, docs/METHODS.md §14.8a, §14.11): the point-split plaquette with the (inner | outer) pairing;
a trivalent site with legs (1, 2, 3) carries loop numbers l = (l_12, l_23, l_31), fluxes
    N_1 = l_31 + l_12,  N_2 = l_12 + l_23,  N_3 = l_23 + l_31,   spin of a leg = N / 2,
    l_12 = j_1 + j_2 - j_3,  l_23 = j_2 + j_3 - j_1,  l_31 = j_3 + j_1 - j_2
(Raychowdhury, Stryker, arXiv:1912.06133, Sec. V).  'in' site of corner c: legs (p(c), n(c), v) with (p, n) = (l, b), (b, r),
(r, t), (t, l); 'out' site: (outer 1, outer 2, v).  Truncation j_max = 1 = FLUX CAP N <= 2 on the two physical legs of every
site (Davoudi, Raychowdhury, Shaw, arXiv:2009.11802, Sec. III and III.D; arXiv:1912.06133 Sec. III.B); the virtual leg is
not capped (N_3 <= 4 follows).  Dressed ladder factors (the factorisation table of arXiv:1912.06133, quoted in METHODS-lsh L4),
S = l_12 + l_23 + l_31, legs (1, 2) = (p, n):
    L++ |l> = sqrt((l_12 + 1)(S + 2)) |l_12 + 1>           L-- |l> = sqrt(l_12 (S + 1)) |l_12 - 1>
    L+- |l> = -sqrt((l_31 + 1) l_23) |l_31 + 1, l_23 - 1>  L-+ |l> = -sqrt(l_31 (l_23 + 1)) |l_31 - 1, l_23 + 1>
    factor = <l'| (N_n + 1)^(-1/2) L (N_p + 1)^(-1/2) |l>,  N_p on |l>, N_n on |l'>.
Register (prompts/502 §3.2): thermometer code 0 -> 00, 1 -> 01, 2 -> 11 per loop number; data bit 3c + k = [l_k(c) >= 1],
data bit 12 + 3c + k = [l_k(c) = 2] for the 'in' site of corner c, k = 0, 1, 2 = (l_pn, l_nv, l_vp); the 'out' sites the same
24 bits higher, k = (l_12, l_2v, l_v1).  The low 12 bits of each register are the j_max = 1/2 LSH register.
Planner prototypes: scratch/planner/j1/lsh/proto_lsh_model.py, proto_lsh_circuit.py (2026-12-02; reports/research/404).
"""
from __future__ import annotations

import functools
import itertools
import math

import numpy as np

FLUX_CAP = 2
SIGMAS = ((+1, +1), (+1, -1), (-1, +1), (-1, -1))
CORNER_PN = ((3, 0), (0, 1), (1, 2), (2, 3))        # (p(c), n(c)): inner link indices b r t l = 0 1 2 3
CORNER_OUT = ((4, 5), (6, 7), (8, 9), (10, 11))     # outer links of corner c
# vertex-factor matrices of the loop U_b U_r U_t^dag U_l^dag (METHODS-lsh L4): entry (i, k) = (sign, sigma_p, sigma_n)
VERTEX = (
    (((+1, -1, +1), (-1, -1, -1)), ((+1, +1, +1), (+1, +1, -1))),      # c0 (l, b), type LL: [[ L-+, -L-- ], [ L++,  L+- ]]
    (((+1, +1, +1), (+1, +1, -1)), ((-1, -1, +1), (+1, -1, -1))),      # c1 (b, r), type RL: [[ L++,  L+- ], [-L-+,  L-- ]]
    (((+1, +1, -1), (-1, +1, +1)), ((+1, -1, -1), (+1, -1, +1))),      # c2 (r, t), type RR: [[ L+-, -L++ ], [ L--,  L-+ ]]
    (((-1, -1, -1), (-1, -1, +1)), ((+1, +1, -1), (-1, +1, +1))),      # c3 (t, l), type LR: [[-L--, -L-+ ], [ L+-, -L++ ]]
)
# Golden counts (planner, scratch/planner/j1/lsh/proto_lsh_model.json and proto_lsh_counts.json at commit 837ceae; 650 and 65 250 are
# the label counts of tests/acceptance/m12/_ref.py::COUNTS_J1; every number is recomputed inside the tests)
N_SITE_CODES, N_INNER, N_PHYSICAL = 14, 650, 65250
NV_HIST = {0: 3, 1: 4, 2: 4, 3: 2, 4: 1}             # valid site codes by virtual flux N_3


def site_flux(l) -> tuple:
    return l[2] + l[0], l[0] + l[1], l[1] + l[2]


def site_valid(l, cap: int = FLUX_CAP) -> bool:
    n1, n2, _ = site_flux(l)
    return min(l) >= 0 and n1 <= cap and n2 <= cap


VALID_SITES = tuple(l for l in itertools.product(range(2 * FLUX_CAP + 1), repeat=3) if site_valid(l))


def site_of_spins(j1: float, j2: float, j3: float) -> tuple:
    l = (j1 + j2 - j3, j2 + j3 - j1, j3 + j1 - j2)
    r = tuple(int(round(x)) for x in l)
    assert all(abs(a - b) < 1e-12 for a, b in zip(l, r)) and min(r) >= 0, (j1, j2, j3)
    return r


def ladder(l, sigma_p: int, sigma_n: int):
    """(l', dressed factor) or None when the factor vanishes (no truncation here)."""
    l12, l23, l31 = l
    S = l12 + l23 + l31
    if (sigma_p, sigma_n) == (+1, +1):
        new, amp = (l12 + 1, l23, l31), math.sqrt((l12 + 1) * (S + 2))
    elif (sigma_p, sigma_n) == (-1, -1):
        new, amp = (l12 - 1, l23, l31), math.sqrt(l12 * (S + 1))
    elif (sigma_p, sigma_n) == (+1, -1):
        new, amp = (l12, l23 - 1, l31 + 1), -math.sqrt((l31 + 1) * l23)
    else:
        new, amp = (l12, l23 + 1, l31 - 1), -math.sqrt(l31 * (l23 + 1))
    if min(new) < 0 or amp == 0.0:
        return None
    return new, amp / math.sqrt((new[0] + new[1] + 1) * (l31 + l12 + 1))


# ----------------------------------------------------------------------------------------------------------- register code
def site_bits(l) -> tuple:
    """(low 3 bits, high 3 bits) of the thermometer code of a site."""
    assert all(0 <= x <= 2 for x in l), l
    return sum(int(x >= 1) << k for k, x in enumerate(l)), sum(int(x == 2) << k for k, x in enumerate(l))


def pack(in_sites, out_sites=None) -> int:
    code = 0
    for c, l in enumerate(in_sites):
        lo, hi = site_bits(l)
        code |= lo << (3 * c) | hi << (12 + 3 * c)
    for c, l in enumerate(out_sites or ()):
        lo, hi = site_bits(l)
        code |= lo << (24 + 3 * c) | hi << (36 + 3 * c)
    return code


def unpack(code: int):
    """((4 'in' sites), (4 'out' sites)) as loop-number triples, or None when a two-bit field is 10 (not a thermometer code)."""
    out = []
    for base in (0, 24):
        sites = []
        for c in range(4):
            l = []
            for k in range(3):
                lo, hi = (code >> (base + 3 * c + k)) & 1, (code >> (base + 12 + 3 * c + k)) & 1
                if hi and not lo:
                    return None
                l.append(lo + hi)
            sites.append(tuple(l))
        out.append(tuple(sites))
    return tuple(out)


def label_sites(label):
    """Loop numbers of a route-B label ((j_0..j_3 [, j_4..j_11]), (J_0..J_3)): (in sites, out sites | None)."""
    j, J = label
    ins = tuple(site_of_spins(j[p], j[n], J[c]) for c, (p, n) in enumerate(CORNER_PN))
    outs = tuple(site_of_spins(j[a], j[b], J[c]) for c, (a, b) in enumerate(CORNER_OUT)) if len(j) == 12 else None
    return ins, outs


def code_of_label(label) -> int:
    return pack(*label_sites(label))


# ----------------------------------------------------------------------------------------------------------- enumeration (LSH variables only)
@functools.lru_cache(maxsize=None)
def inner_site_patterns(cap: int = FLUX_CAP, lmax: int | None = None) -> tuple:
    """Four 'in' sites, each site-valid, with the Abelian Gauss law N_n(c) = N_p(c + 1) on the four inner links.
    `lmax`: additionally cap every loop number (the uniform cap that is NOT the j_max truncation)."""
    sites = [l for l in itertools.product(range(2 * cap + 1), repeat=3) if site_valid(l, cap) and (lmax is None or max(l) <= lmax)]
    return tuple(ss for ss in itertools.product(sites, repeat=4)
                 if all(site_flux(ss[c])[1] == site_flux(ss[(c + 1) % 4])[0] for c in range(4)))


def physical_codes() -> np.ndarray:
    """All 48-bit codes that are site-valid and obey the Abelian Gauss law on the inner and the virtual links (sorted)."""
    by_nv = {}
    for l in VALID_SITES:
        by_nv.setdefault(site_flux(l)[2], []).append(l)
    out = [pack(ss, oo) for ss in inner_site_patterns() for oo in itertools.product(*[by_nv.get(site_flux(s)[2], []) for s in ss])]
    return np.array(sorted(out), dtype=np.int64)


def is_physical(code: int) -> bool:
    u = unpack(int(code)) if 0 <= int(code) < 1 << 48 else None
    if u is None:
        return False
    ins, outs = u
    return (all(site_valid(l) for l in ins + outs)
            and all(site_flux(ins[c])[1] == site_flux(ins[(c + 1) % 4])[0] for c in range(4))
            and all(site_flux(ins[c])[2] == site_flux(outs[c])[2] for c in range(4)))


# ----------------------------------------------------------------------------------------------------------- plaquette operator
@functools.lru_cache(maxsize=1)
def plaquette():
    """(inner codes ascending, K) with K = -(P + P^T), P[new, old] = <new| Tr(U_b U_r U_t^dag U_l^dag) |old> from the vertex
    factors; a term that leaves the flux cap is dropped (the j_max truncation)."""
    S = inner_site_patterns()
    pos = {s: i for i, s in enumerate(S)}
    P = np.zeros((len(S), len(S)))
    for col, sites in enumerate(S):
        for idx in itertools.product(range(2), repeat=4):
            amp, new = 1.0, []
            for c in range(4):
                sgn, sp_, sn_ = VERTEX[c][idx[c]][idx[(c + 1) % 4]]
                r = ladder(sites[c], sp_, sn_)
                if r is None:
                    amp = 0.0
                    break
                amp *= sgn * r[1]
                new.append(r[0])
            if amp != 0.0 and tuple(new) in pos:
                P[pos[tuple(new)], col] += amp
    codes = np.array([pack(s) for s in S], dtype=np.int64)
    o = np.argsort(codes)
    P = P[np.ix_(o, o)]
    return codes[o], -(P + P.T)


def electric_inner(sites) -> float:
    """sum over the four inner links of j (j + 1), each link read at the n-leg of its 'in' site."""
    return sum((site_flux(l)[1] / 2) * (site_flux(l)[1] / 2 + 1) for l in sites)


def electric_outer(sites) -> float:
    """sum over the eight outer links of j (j + 1), read at the legs 1 and 2 of the 'out' sites."""
    return sum((n / 2) * (n / 2 + 1) for l in sites for n in site_flux(l)[:2])


def spinnet_image(label) -> int:
    """Data pattern after the transcoder (prompts/502 §3.4): spin-network bit s of the label (tests/acceptance/m12/_ref.py::inner_code:
    bit l = [j_l >= 1/2], 4 + c = [floor J_c >= 1], 8 + l = [j_l = 1], 12 + c = [floor J_c = 2]) as a list of 16 bits."""
    js, Js = label[0][:4], label[1]
    bits = [int(j >= 0.5) for j in js] + [int(math.floor(J + 1e-9) >= 1) for J in Js] + [int(j == 1.0) for j in js] + [int(math.floor(J + 1e-9) == 2) for J in Js]
    return bits
