"""Independent references for the KS link basis at j_max = 1 (M16; prompts/503; docs/METHODS.md §14.12).  LOCKED.

Nothing here imports the project.  Built on the electric-basis algebra of `tests/acceptance/m12/_ref.py` (link states
|j, m_L, m_R>, generators L_a = -J_a^T on m_L and R_a = +J_a on m_R, the sparse plaquette W, Clebsch-Gordan coefficients
from sympy).

Register (the definition of the encoding `kslink_j1`).  Inner link l = b, r, t, l = 0..3 has three two-qubit fields in the
thermometer code (0 -> 00, 1 -> 01, 2 -> 11; low bit first):
    field 0: 2 j,   field 1: k_L = j + m_L,   field 2: k_R = j - m_R,
low bit of field f on data wire 3 l + f, high bit on 12 + 3 l + f.  Outer link k = 0..7 (link 4 + k) has the two fields
(2 j, k_near) on outer wires 2 k + f and 16 + 2 k + f; its far end sits at the first m value (+j).  A full code is
data | outer << 24 (56 bits).  The codec carries no sign.

Frame (the basis reached by the basis change T; labels (j; J_c, M_c)).  Each end has a standard angular-momentum basis
|j, mu>: mu = m_R for an 'R' end, and |j, mu> = (-1)^(j + mu) |j, m_L = -mu> for an 'L' end (so that the end's own Gauss
generators act on |j, mu> by the standard spin matrices).  Corner c couples its two inner ends in loop order (p(c), n(c))
with Condon-Shortley coefficients:
    |(j_p j_n) J M> = sum <j_p mu_p, j_n mu_n | J M> |j_p mu_p> |j_n mu_n>.
Frame code of (j; J, M): the four j fields unchanged; the m field of the p end of corner c (wires P1, P2) holds the
thermometer code of floor(J_c) (this is the spin-network corner label of docs/METHODS.md §14.4); the m field of the n end
(N1, N2) and one extra frame qubit f[c] (frame wire 24 + c) hold kappa_c = J_c - M_c in binary, least significant first.
The code of M depends on (J, M) only, never on the link spins: the plaquette changes j at fixed (J, M)."""
from __future__ import annotations

import functools
import itertools
import math

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import expm_multiply

from tests.acceptance.m12 import _ref as R

N_DATA, N_OUTER, N_FRAME, D = 24, 32, 4, 14
N_KEYS = D ** 4                                   # 38 416 inner electric states
HALF_PHI = math.atan2(math.sqrt(1 / 3), math.sqrt(2 / 3))   # cos(HALF_PHI) = sqrt(2/3) = <1/2 1/2, 1 0 | 3/2 1/2>
CORNER_INNER, CORNER_OUTER = R.CORNER_INNER, R.CORNER_OUTER
OUTER_END = {link: end for pair in CORNER_OUTER for link, end in pair}


def thermo(k: int) -> int:
    return (0, 1, 3)[k]


def link_code(j: float, mL: float, mR: float) -> int:
    """6-bit code: bit f = low bit of field f, bit 3 + f = high bit."""
    code = 0
    for f, v in enumerate((int(round(2 * j)), int(round(j + mL)), int(round(j - mR)))):
        code |= (thermo(v) & 1) << f | (thermo(v) >> 1) << (3 + f)
    return code


LINK_CODES = tuple(link_code(*s) for s in R.STATES)          # local index (LinkSpace order) -> 6-bit code


def field_wires(link: int, end: str) -> tuple:
    f = 1 if end == "L" else 2
    return 3 * link + f, 12 + 3 * link + f


J_WIRES = tuple([3 * l for l in range(4)] + [12 + 3 * l for l in range(4)])
CORNER_WIRES = tuple((field_wires(*CORNER_INNER[c][0]), field_wires(*CORNER_INNER[c][1])) for c in range(4))   # ((P1, P2), (N1, N2))
SN_WIRE = tuple([3 * l for l in range(4)] + [CORNER_WIRES[c][0][0] for c in range(4)]
                + [12 + 3 * l for l in range(4)] + [CORNER_WIRES[c][0][1] for c in range(4)])
KAPPA_WIRE = tuple((CORNER_WIRES[c][1][0], CORNER_WIRES[c][1][1], N_DATA + c) for c in range(4))


def spread_inner(link: int, c6: int) -> int:
    return sum(((c6 >> f) & 1) << (3 * link + f) | ((c6 >> (3 + f)) & 1) << (12 + 3 * link + f) for f in range(3))


@functools.lru_cache(maxsize=None)
def inner_codes() -> np.ndarray:
    """24-bit data code of every inner electric state, index = key = sum_l s_l 14^l."""
    out = np.zeros(N_KEYS, dtype=np.int64)
    k = np.arange(N_KEYS)
    for l in range(4):
        out |= np.array([spread_inner(l, c) for c in LINK_CODES], dtype=np.int64)[(k // D ** l) % D]
    return out


def outer_code(local: int, end: str) -> int:
    """Bits (on the 32 outer wires, before spreading) of the outer-link state with local index `local`, near end `end`:
    returns the 4-bit pattern (bit 0 / 2: low / high of 2 j; bit 1 / 3: low / high of k_near), or -1 if the far end is
    not at its first m value."""
    j, mL, mR = R.STATES[local]
    near, far = (mL, mR) if end == "L" else (mR, mL)
    if abs(far - j) > 1e-9:
        return -1
    a = thermo(int(round(2 * j)))
    k = thermo(int(round(j + near)) if end == "L" else int(round(j - near)))
    return (a & 1) | (k & 1) << 1 | (a >> 1) << 2 | (k >> 1) << 3


def full_codes(keys) -> np.ndarray:
    """56-bit codes of 12-link electric keys sum_i s_i 14^i (i = 0..11); ValueError if a far end is not at +j."""
    keys = np.asarray(keys, dtype=np.int64)
    codes = inner_codes()[keys % N_KEYS].copy()
    for k in range(8):
        s = (keys // D ** (4 + k)) % D
        lut = np.array([outer_code(i, OUTER_END[4 + k]) for i in range(D)], dtype=np.int64)
        c4 = lut[s]
        if (c4 < 0).any():
            raise ValueError("far end of an outer link not at its first m value")
        codes |= ((c4 & 1) << (2 * k) | ((c4 >> 1) & 1) << (2 * k + 1) | ((c4 >> 2) & 1) << (16 + 2 * k) | ((c4 >> 3) & 1) << (17 + 2 * k)) << N_DATA
    return codes


def full_keys(codes) -> np.ndarray:
    """Inverse of `full_codes` (12-link keys of 56-bit codes); -1 where a code is not a code word."""
    codes = np.asarray(codes, dtype=np.int64)
    inv6 = np.full(64, -1, dtype=np.int64)
    for i, c in enumerate(LINK_CODES):
        inv6[c] = i
    keys = np.zeros(len(codes), dtype=np.int64)
    bad = np.zeros(len(codes), dtype=bool)
    for l in range(4):
        c6 = sum(((codes >> (3 * l + f)) & 1) << f | ((codes >> (12 + 3 * l + f)) & 1) << (3 + f) for f in range(3))
        s = inv6[c6]
        bad |= s < 0
        keys += np.where(s < 0, 0, s) * D ** l
    o = codes >> N_DATA
    for k in range(8):
        inv4 = np.full(16, -1, dtype=np.int64)
        for i in range(D):
            c = outer_code(i, OUTER_END[4 + k])
            if c >= 0:
                inv4[c] = i
        c4 = ((o >> (2 * k)) & 1) | ((o >> (2 * k + 1)) & 1) << 1 | ((o >> (16 + 2 * k)) & 1) << 2 | ((o >> (17 + 2 * k)) & 1) << 3
        s = inv4[c4]
        bad |= s < 0
        keys += np.where(s < 0, 0, s) * D ** (4 + k)
    keys[bad] = -1
    return keys


EJ_INNER = np.array([sum(float(R.J_OF[(k // D ** l) % D]) * (float(R.J_OF[(k // D ** l) % D]) + 1) for l in range(4)) for k in range(N_KEYS)])


def electric_energy(keys) -> np.ndarray:
    """sum over all twelve links of j (j + 1) for 12-link keys."""
    keys = np.asarray(keys, dtype=np.int64)
    return sum(R.J_OF[(keys // D ** i) % D] * (R.J_OF[(keys // D ** i) % D] + 1) for i in range(12))


# ------------------------------------------------------------------------------------------------ Clebsch-Gordan frame
def _std(j: float, end: str, mu: float):
    """Electric m label and sign of the standard state |j, mu> of an end."""
    return (mu, 1.0) if end == "R" else (-mu, (-1.0) ** int(round(j + mu)))


@functools.lru_cache(maxsize=None)
def corner_table(c: int) -> dict:
    """(j_p, j_n) -> list of (m_p, m_n, J, M, amplitude): <m_p m_n | (j_p j_n) J M> in the electric m labels of the two ends."""
    (lp, ep), (ln, en) = CORNER_INNER[c]
    out = {}
    for jp in R.SPINS:
        for jn in R.SPINS:
            rows = []
            for J in [x / 2 for x in range(5)]:
                if not R.triangle(jp, jn, J):
                    continue
                for M in R.m_values(J):
                    for mup in R.m_values(jp):
                        mun = M - mup
                        if abs(mun) > jn + 1e-9:
                            continue
                        a = R.cg(jp, mup, jn, mun, J, M)
                        if abs(a) < 1e-14:
                            continue
                        (mp, s1), (mn, s2) = _std(jp, ep, mup), _std(jn, en, mun)
                        rows.append((mp, mn, J, M, a * s1 * s2))
            out[(jp, jn)] = rows
    return out


def frame_code(js, Js, Ms) -> int:
    """28-bit frame code (frame wires 0..27) of the state (j; J, M)."""
    code = 0
    for l, j in enumerate(js):
        t = thermo(int(round(2 * j)))
        code |= (t & 1) << (3 * l) | (t >> 1) << (12 + 3 * l)
    for c in range(4):
        (P1, P2), _ = CORNER_WIRES[c]
        t = thermo(int(math.floor(Js[c] + 1e-9)))
        kap = int(round(Js[c] - Ms[c]))
        code |= (t & 1) << P1 | (t >> 1) << P2 | sum(((kap >> b) & 1) << KAPPA_WIRE[c][b] for b in range(3))
    return code


class Frame:
    """T_ref (rows = frame states (label, M), columns = electric keys) and the row tables."""

    def __init__(self, labels):
        index = {lab: i for i, lab in enumerate(labels)}
        row_of, rows, cols, vals = {}, [], [], []
        for js in itertools.product(R.SPINS, repeat=4):
            per = [corner_table(c)[(js[CORNER_INNER[c][0][0]], js[CORNER_INNER[c][1][0]])] for c in range(4)]
            for combo in itertools.product(*per):
                m, amp = {}, 1.0
                for c, (mp, mn, J, M, a) in enumerate(combo):
                    (lp, ep), (ln, en) = CORNER_INNER[c]
                    m[(lp, ep)], m[(ln, en)] = mp, mn
                    amp *= a
                key = sum(R.INDEX[(js[l], m[(l, "L")], m[(l, "R")])] * D ** l for l in range(4))
                f = (index[(js, tuple(x[2] for x in combo))], tuple(x[3] for x in combo))
                rows.append(row_of.setdefault(f, len(row_of)))
                cols.append(key)
                vals.append(amp)
        self.labels = labels
        self.row_of = row_of                                   # (label index, (M_0..M_3)) -> row
        self.n = len(row_of)
        self.T = sp.csr_matrix((vals, (rows, cols)), shape=(self.n, N_KEYS))
        self.row_label = np.zeros(self.n, dtype=np.int64)
        self.row_code = np.zeros(self.n, dtype=np.int64)
        for (a, Ms), r in row_of.items():
            self.row_label[r] = a
            self.row_code[r] = frame_code(labels[a][0], labels[a][1], Ms)

    def lift(self, H) -> sp.csr_matrix:
        """H (x) 1_M on the frame states for a 650 x 650 label operator H that conserves the corner spins J_c."""
        H = np.asarray(H)
        Ms_of = {}
        for (a, Ms), r in self.row_of.items():
            Ms_of.setdefault(a, []).append((Ms, r))
        rows, cols, vals = [], [], []
        for a, b in zip(*np.nonzero(np.abs(H) > 0)):
            if self.labels[a][1] != self.labels[b][1]:
                raise ValueError("label operator changes a corner spin")
            for Ms, r in Ms_of[int(a)]:
                rows.append(r)
                cols.append(self.row_of[(int(b), Ms)])
                vals.append(H[a, b])
        return sp.csr_matrix((vals, (rows, cols)), shape=(self.n, self.n))


@functools.lru_cache(maxsize=None)
def _frame_cached(labels):
    return Frame(labels)


def frame(labels) -> Frame:
    return _frame_cached(tuple(labels))


# ------------------------------------------------------------------------------------------- electric-basis references
@functools.lru_cache(maxsize=None)
def electric_HB() -> sp.csr_matrix:
    W = R.plaquette_W()
    return (-(W + W.T)).tocsr()


@functools.lru_cache(maxsize=None)
def electric_class_H(sigma) -> sp.csr_matrix:
    P = R.spin_projector_inner(sigma)
    return (P @ electric_HB() @ P).tocsr()


def reference_columns(kind: str, keys, alpha=None, beta=None, sigma=None) -> np.ndarray:
    """Columns `keys` of the target in the electric basis (dense 38 416 x len(keys)), by Krylov/Taylor action of the sparse
    exponentials (scipy `expm_multiply`, Al-Mohy and Higham 2011): 'class' exp(-i beta H_sigma), 'UB' the ordered class
    product (class 0000 first), 'UE' the electric phases, 'step' U_B U_E.  No label basis, no Clebsch-Gordan table."""
    keys = np.asarray(keys, dtype=np.int64)
    V = np.zeros((N_KEYS, len(keys)), dtype=complex)
    V[keys, np.arange(len(keys))] = 1.0
    if kind in ("UE", "step"):
        V = np.exp(-1j * alpha * EJ_INNER)[:, None] * V
    if kind != "UE":
        for s in ([tuple(sigma)] if kind == "class" else R.CLASS_ORDER):
            V = expm_multiply(-1j * beta * electric_class_H(tuple(s)), V)
    return V


def closed_states():
    """The three closed-loop states chi_0, chi_1/2, chi_1 in the inner electric basis: chi_0 = |0000>, chi_1/2 = W chi_0,
    chi_1 = W chi_1/2 - chi_0 (Tr U chi_j = chi_{j-1/2} + chi_{j+1/2}); dense, orthonormal (asserted)."""
    W = R.plaquette_W()
    x0 = np.zeros(N_KEYS)
    x0[0] = 1.0
    xh = W @ x0
    x1 = W @ xh - x0
    X = np.stack([x0, xh, x1], axis=1)
    assert np.abs(X.T @ X - np.eye(3)).max() < 1e-12
    return X
