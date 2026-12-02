"""KS link basis register at j_max = 1 (encoding `kslink_j1`; prompts/503 §2, §5; docs/METHODS.md §14.12).

Every link keeps the 14 states |j, m_L, m_R>, j in {0, 1/2, 1} (Kogut-Susskind electric basis).  Inner link l = b, r, t, l = 0..3
has three two-qubit fields in the thermometer code (0 -> 00, 1 -> 01, 2 -> 11, low bit first):
    field 0: 2 j;   field 1: k_L = j + m_L;   field 2: k_R = j - m_R.
k counts the lowering steps from the highest weight of the end's own Gauss generator (L_a = -J_a^T on m_L, R_a = +J_a on m_R).
The low bit of field f of link l sits on data wire d[3 l + f], the high bit on d[12 + 3 l + f] (24 data qubits).  Outer link
k = 0..7 (link 4 + k) has the fields (2 j, k_near) on o[2 k + f] and o[16 + 2 k + f]; its far end is fixed at the first m value
(+j).  A full code is the data code in bits 0-23 and the outer code in bits 24-55.  The codec carries no sign: a code word is
the electric basis state of `LinkSpace(1.0)` with the same (j, m_L, m_R).  The 14^4 = 38 416 inner electric states are all code
words (no gauge condition exists on the inner links alone); a physical state is a superposition of 56-bit codes."""
from __future__ import annotations

import functools

import numpy as np

from su2plaq.encodings.base import Layout
from su2plaq.exact import spinnet as sn
from su2plaq.j1 import exact
from su2plaq.su2.algebra import LinkSpace

N_DATA, N_OUTER, N_FRAME, D_LINK = 24, 32, 4, 14
# (link, end) of the two inner ends of corner c in loop order (p(c), n(c)); 'L' = the link starts at the corner (index m_L),
# 'R' = it ends there (index m_R).  Same geometry as tests/acceptance/m12/_ref.py.
CORNER_INNER = (((3, "L"), (0, "L")), ((0, "R"), (1, "L")), ((1, "R"), (2, "R")), ((2, "L"), (3, "R")))
CORNER_OUTER = (((4, "R"), (5, "R")), ((6, "L"), (7, "R")), ((8, "L"), (9, "L")), ((10, "R"), (11, "L")))
OUTER_END = {link: end for pair in CORNER_OUTER for link, end in pair}
_THERMO = (0, 1, 3)


def _thermo(k: int) -> int:
    if k not in (0, 1, 2):
        raise ValueError(f"thermometer value {k} outside 0..2")
    return _THERMO[k]


def _int_value(x: float, what: str) -> int:
    n = int(round(x))
    if abs(x - n) > 1e-9:
        raise ValueError(f"not a link state: {what} = {x} is not an integer")
    return n


def link_code(j, mL, mR) -> int:
    """6-bit code of |j, m_L, m_R>: bit f = low bit of field f, bit 3 + f = high bit (field 0: 2 j, 1: j + m_L, 2: j - m_R).
    ValueError if (j, m_L, m_R) is not a state of the j <= 1 link space."""
    vals = (_int_value(2 * j, "2 j"), _int_value(j + mL, "j + m_L"), _int_value(j - mR, "j - m_R"))
    if vals[0] not in (0, 1, 2) or any(not 0 <= v <= vals[0] for v in vals[1:]):
        raise ValueError(f"not a link state: {(j, mL, mR)}")
    code = 0
    for f, v in enumerate(vals):
        t = _thermo(v)
        code |= (t & 1) << f | (t >> 1) << (3 + f)
    return code


@functools.lru_cache(maxsize=None)
def _link_table() -> tuple:
    """6-bit codes in the local state order of `LinkSpace(1.0)`."""
    return tuple(link_code(*s) for s in LinkSpace(1.0).states)


def link_state(code: int):
    """(j, m_L, m_R) of a 6-bit link code, or None for the 50 patterns that are not link states."""
    table = _link_table()
    return LinkSpace(1.0).states[table.index(code)] if code in table else None


def _spread_inner(link: int, c6: int) -> int:
    return sum(((c6 >> f) & 1) << (3 * link + f) | ((c6 >> (3 + f)) & 1) << (12 + 3 * link + f) for f in range(3))


def _gather_inner(code: int, link: int) -> int:
    return sum(((code >> (3 * link + f)) & 1) << f | ((code >> (12 + 3 * link + f)) & 1) << (3 + f) for f in range(3))


def outer_code(j: float, m_near: float, end: str) -> int:
    """4-bit code of an outer link: bit 0 / 2 = low / high bit of 2 j, bit 1 / 3 = low / high bit of k_near
    (k_near = j + m_L for an 'L' near end, j - m_R for an 'R' near end)."""
    a = _thermo(_int_value(2 * j, "2 j"))
    k = _thermo(_int_value(j + m_near if end == "L" else j - m_near, "k_near"))
    return (a & 1) | (k & 1) << 1 | (a >> 1) << 2 | (k >> 1) << 3


def _spread_outer(k: int, c4: int) -> int:
    return (c4 & 1) << (2 * k) | ((c4 >> 1) & 1) << (2 * k + 1) | ((c4 >> 2) & 1) << (16 + 2 * k) | ((c4 >> 3) & 1) << (17 + 2 * k)


class KSLinkJ1:
    name, jmax, n_data, n_outer = "kslink_j1", 1.0, N_DATA, N_OUTER

    def __init__(self):
        self._codes = None

    def inner_labels(self):
        return sn.inner_labels(1.0)

    def full_labels(self):
        return sn.labels(None, 1.0)

    def inner_target(self, kind, alpha=None, beta=None, sigma=None):
        return exact.inner_target(kind, alpha, beta, sigma)

    def inner_codes(self) -> np.ndarray:
        """The 14^4 = 38 416 data codes, index = electric key sum_l s_l 14^l (s_l = local index in `LinkSpace(1.0)`)."""
        if self._codes is None:
            table = _link_table()
            per = [np.array([_spread_inner(l, c) for c in table], dtype=np.int64) for l in range(4)]
            # key = s_0 + 14 s_1 + 14^2 s_2 + 14^3 s_3: link 3 is the slowest index, link 0 the fastest
            self._codes = (per[3][:, None, None, None] | per[2][None, :, None, None]
                           | per[1][None, None, :, None] | per[0][None, None, None, :]).ravel()
        return self._codes.copy()

    def key_of_code(self, code: int):
        """Electric key of a 24-bit data code; None if any of the four link fields is not one of the 14 link codes."""
        table = _link_table()
        key = 0
        for l in range(4):
            c6 = _gather_inner(code, l)
            if c6 not in table:
                return None
            key += table.index(c6) * D_LINK ** l
        return key

    def physical_vector(self, label):
        """(codes, amps) of the physical state `label` (an element of `full_labels()`) on the 56-qubit register: a
        superposition of inner codes entangled with the outer register; codes int64 sorted ascending, amps complex128."""
        keys, amps = exact.physical_state(label, 1.0)
        states = LinkSpace(1.0).states
        codes = self.inner_codes()[keys % D_LINK ** 4]
        rest = keys // D_LINK ** 4
        for k in range(8):
            s = rest % D_LINK
            rest = rest // D_LINK
            end = OUTER_END[4 + k]
            lut = np.full(D_LINK, -1, dtype=np.int64)
            for i, (j, mL, mR) in enumerate(states):
                near, far = (mL, mR) if end == "L" else (mR, mL)
                if abs(far - j) < 1e-9:
                    lut[i] = _spread_outer(k, outer_code(j, near, end))
            if (lut[s] < 0).any():
                raise ValueError("far end of an outer link is not at its first m value")
            codes = codes | (lut[s] << N_DATA)
        order = np.argsort(codes)
        return codes[order], np.asarray(amps)[order].astype(np.complex128)

    def layout_of(self, qc) -> Layout:
        regs = {r.name: [qc.find_bit(q).index for q in r] for r in qc.qregs}
        if "d" not in regs or len(regs["d"]) != N_DATA:
            raise ValueError("register d[24] required")
        outer = regs.get("o", [])
        if outer and len(outer) != N_OUTER:
            raise ValueError("register o must have 32 qubits")
        used = set(regs["d"]) | set(outer)
        return Layout(regs["d"], outer, [q for q in range(qc.num_qubits) if q not in used])
