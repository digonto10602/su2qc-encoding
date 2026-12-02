"""Loop-string-hadron (LSH) encoding at j_max = 1 (prompts/502 §3.1-3.3, steps 14.1-14.3; docs/METHODS.md §14.8(a), §14.11;
docs/METHODS-lsh.md L1-L4).

A trivalent site with legs (1, 2, 3) carries loop numbers l = (l_12, l_23, l_31) and fluxes
    N_1 = l_31 + l_12,  N_2 = l_12 + l_23,  N_3 = l_23 + l_31,   j_i = N_i / 2.
Truncation j_max = 1: flux cap N_1, N_2 <= 2 on the two physical legs of a site (the virtual leg is not capped).
Register (thermometer code per loop number, 24 data qubits + 24 outer qubits):
    d[3c + k]      = [l_k(c) >= 1],     d[12 + 3c + k] = [l_k(c) = 2],      k = 0, 1, 2 = (l_pn, l_nv, l_vp) of the 'in' site of corner c
    o[...]  the same on the 'out' sites with k = (l_12, l_2v, l_v1); a 48-bit physical code has the outer register at bits 24..47.
The plaquette operator K_lsh is built from loop-number arithmetic only (`su2plaq.lsh.operators.ladder_amplitude`, `VERTEX`); the
6j-symbol route (`su2plaq.exact.spinnet`) is used by this module only for the label order and the target matrices."""
from __future__ import annotations

import functools
import itertools

import numpy as np

from su2plaq.encodings.base import Layout
from su2plaq.exact import spinnet as sn
from su2plaq.j1 import exact
from su2plaq.lsh.operators import CORNER_OUT, CORNER_PN, VERTEX, ladder_amplitude

FLUX_CAP = 2
N_DATA = 24
N_OUTER = 24
_NCORNER = 4


def site_flux(l) -> tuple:
    """(N_1, N_2, N_3) of loop numbers l = (l_12, l_23, l_31)."""
    l12, l23, l31 = (int(x) for x in l)
    return l31 + l12, l12 + l23, l23 + l31


def site_valid(l) -> bool:
    """Non-negative loop numbers with N_1 <= 2 and N_2 <= 2 (flux cap on the two physical legs)."""
    l = tuple(int(x) for x in l)
    n1, n2, _ = site_flux(l)
    return min(l) >= 0 and n1 <= FLUX_CAP and n2 <= FLUX_CAP


VALID_SITES = tuple(l for l in itertools.product(range(2 * FLUX_CAP + 1), repeat=3) if site_valid(l))


def site_loops(j1: float, j2: float, j3: float) -> tuple:
    """Loop numbers (l_12, l_23, l_31) = (j1 + j2 - j3, j2 + j3 - j1, j3 + j1 - j2) of a spin triple (legs 1, 2, 3)."""
    l = (j1 + j2 - j3, j2 + j3 - j1, j3 + j1 - j2)
    r = tuple(int(round(x)) for x in l)
    if any(abs(a - b) > 1e-9 for a, b in zip(l, r)) or min(r) < 0:
        raise ValueError(f"spins {(j1, j2, j3)} violate the triangle rule (loop numbers {l})")
    return r


# --------------------------------------------------------------------------------------------------------- register code
def _site_bits(l) -> tuple:
    """(low, high) 3-bit thermometer parts of a site: low bit k = [l_k >= 1], high bit k = [l_k = 2]."""
    lo = hi = 0
    for k, x in enumerate(l):
        if not 0 <= x <= 2:
            raise ValueError(f"loop number {x} outside 0..2")
        lo |= int(x >= 1) << k
        hi |= int(x == 2) << k
    return lo, hi


def _pack_sites(sites, base: int = 0) -> int:
    code = 0
    for c, l in enumerate(sites):
        lo, hi = _site_bits(l)
        code |= lo << (base + 3 * c) | hi << (base + 12 + 3 * c)
    return code


def _unpack_sites(code: int, base: int = 0):
    """Four loop-number triples of the register at bit offset `base`, or None if a two-bit field is 10 (not a thermometer code)."""
    sites = []
    for c in range(_NCORNER):
        l = []
        for k in range(3):
            lo, hi = (code >> (base + 3 * c + k)) & 1, (code >> (base + 12 + 3 * c + k)) & 1
            if hi and not lo:
                return None
            l.append(lo + hi)
        sites.append(tuple(l))
    return tuple(sites)


def _label_sites(label):
    """(in sites, out sites or None) of a route-B label ((j_0..j_3 [, j_4..j_11]), (J_0..J_3))."""
    j, J = label
    ins = tuple(site_loops(j[p], j[n], J[c]) for c, (p, n) in enumerate(CORNER_PN))
    outs = None
    if len(j) == 12:
        outs = tuple(site_loops(j[a], j[b], J[c]) for c, (a, b) in enumerate(CORNER_OUT))
    return ins, outs


def _agl_inner(ins) -> bool:
    """Abelian Gauss law on the four inner links: N_n(c) = N_p(c + 1)."""
    return all(site_flux(ins[c])[1] == site_flux(ins[(c + 1) % _NCORNER])[0] for c in range(_NCORNER))


@functools.lru_cache(maxsize=1)
def _inner_patterns() -> tuple:
    """All 'in'-site quadruples that are site-valid and obey the AGL on the inner links, in lexicographic order."""
    by_np = {}
    for l in VALID_SITES:
        by_np.setdefault(site_flux(l)[0], []).append(l)
    out = []
    for s0 in VALID_SITES:
        for s1 in by_np.get(site_flux(s0)[1], []):
            for s2 in by_np.get(site_flux(s1)[1], []):
                for s3 in by_np.get(site_flux(s2)[1], []):
                    if site_flux(s3)[1] == site_flux(s0)[0]:
                        out.append((s0, s1, s2, s3))
    return tuple(out)


@functools.lru_cache(maxsize=1)
def _inner_codes_sorted() -> np.ndarray:
    return np.array(sorted(_pack_sites(s) for s in _inner_patterns()), dtype=np.int64)


def inner_codes_sorted() -> np.ndarray:
    """The 650 24-bit data codes (four site-valid 'in' sites with the AGL on the inner links), ascending, int64."""
    return _inner_codes_sorted().copy()


def is_physical_code(code: int) -> bool:
    """48-bit code: thermometer rule on every loop number, site validity of the 8 sites, AGL on the four inner and the four
    virtual links (the outer links carry no Gauss law)."""
    code = int(code)
    if not 0 <= code < 1 << (N_DATA + N_OUTER):
        return False
    ins, outs = _unpack_sites(code, 0), _unpack_sites(code, N_DATA)
    if ins is None or outs is None:
        return False
    return (all(site_valid(l) for l in ins + outs) and _agl_inner(ins)
            and all(site_flux(ins[c])[2] == site_flux(outs[c])[2] for c in range(_NCORNER)))


# --------------------------------------------------------------------------------------------------------- plaquette operator
@functools.lru_cache(maxsize=1)
def _K_lsh() -> np.ndarray:
    pats = _inner_patterns()
    codes = np.array([_pack_sites(s) for s in pats], dtype=np.int64)
    order = np.argsort(codes)
    pats = [pats[i] for i in order]
    pos = {s: i for i, s in enumerate(pats)}
    P = np.zeros((len(pats), len(pats)))
    for col, sites in enumerate(pats):
        for idx in itertools.product(range(2), repeat=_NCORNER):
            amp, new = 1.0, []
            for c in range(_NCORNER):
                sgn, sp_, sn_ = VERTEX[c][idx[c]][idx[(c + 1) % _NCORNER]]
                r = ladder_amplitude(sites[c], sp_, sn_)
                if r is None:
                    amp = 0.0
                    break
                amp *= sgn * r[1]
                new.append(tuple(r[0]))
            if amp != 0.0 and tuple(new) in pos:     # a term that leaves the flux cap is dropped (j_max truncation)
                P[pos[tuple(new)], col] += amp
    return -(P + P.T)


def K_lsh() -> np.ndarray:
    """K_LSH = -(P + P^T) on the 650 inner codes in the order of `inner_codes_sorted()`, from loop-number arithmetic only."""
    return _K_lsh().copy()


# --------------------------------------------------------------------------------------------------------- encoding object
class LSHJ1:
    """Encoding object `lsh_j1`, duck-typed like `su2plaq.j1.spinnet.SpinNetJ1`: label order of `exact.spinnet`."""
    name, jmax, n_data, n_outer = "lsh_j1", 1.0, N_DATA, N_OUTER

    def __init__(self):
        self._labels = sn.inner_labels(1.0)
        self._codes = np.array([self.code_of_label(l) for l in self._labels], dtype=np.int64)
        self._inv = {int(c): l for c, l in zip(self._codes, self._labels)}
        self._phys = None

    def inner_labels(self):
        return list(self._labels)

    def inner_codes(self):
        return self._codes.copy()

    def code_of_label(self, label) -> int:
        ins, outs = _label_sites(label)
        code = _pack_sites(ins)
        if outs is not None:
            code |= _pack_sites(outs, N_DATA)
        return code

    def label_of_code(self, code):
        return self._inv.get(int(code))

    def full_labels(self):
        return sn.labels(None, 1.0)

    def physical_codes(self):
        if self._phys is None:
            self._phys = np.array([self.code_of_label(l) for l in self.full_labels()], dtype=np.int64)
        return self._phys.copy()

    def inner_target(self, kind, alpha=None, beta=None, sigma=None):
        return exact.inner_target(kind, alpha, beta, sigma)

    def layout_of(self, qc) -> Layout:
        regs = {r.name: [qc.find_bit(q).index for q in r] for r in qc.qregs}
        if "d" not in regs or len(regs["d"]) != N_DATA:
            raise ValueError(f"register d[{N_DATA}] required")
        outer = regs.get("o", [])
        if outer and len(outer) != N_OUTER:
            raise ValueError(f"register o must have {N_OUTER} qubits")
        used = set(regs["d"]) | set(outer)
        return Layout(regs["d"], outer, [q for q in range(qc.num_qubits) if q not in used])
