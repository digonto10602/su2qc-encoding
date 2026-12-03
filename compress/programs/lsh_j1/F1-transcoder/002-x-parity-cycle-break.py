"""SUMMARY: LSH -> spin-network transcoder at 86 CX instead of 91 (pre + post 172 instead of 182), with 15 Toffolis instead of 16: site 0 no longer breaks the Gauss-law cycle with a 25-CX two-pass circuit; it runs a 17-CX, 3-Toffoli circuit that reads no neighbour and leaves [X_0 = 1] on one wire. Sites 1-3 keep the parent's 22-CX Gauss-law circuit and each spends 1 CX to add a parity that it already holds mid-circuit ([X_1 = 1], [Y_2 = 1], [Y_3 = 1]) to that wire, which then holds sum_c J_c mod 2 plus functions of the J_c: corner-spin garbage that post = pre^-1 restores.
DISCOVERY: On the 650 valid codes span(24 input bits) and span(spin-network bits, all corner-spin functions) meet in 6 dimensions, not 5: besides the constant and the link parities it holds sum_c [Y_c = 1] = sum_c J_c mod 2 (sum_c Y_c = sum_c J_c by the Gauss law), so 15 Toffolis suffice. A site that reads no neighbour then needs only 3 if it leaves [X = 1] (= [Y = 1] + [N_n = 1]) instead of an N_p bit: (N_n, floor J, 2J mod 2, [X = 1]) is injective on its 14 triples; 17 CX by a phase-tracked beam search.
DISCOVERY: Relaxing the sign of the s.rccx.sdg gadgets (fix by Z on any function a wire ever held) gives 21-CX Gauss-law sites, but their leftover sign is (-1)^([N_p >= 1][N_n >= 1]) modulo Z-fixable terms, whose sum around the plaquette is not a corner-spin function (only the one-hot [N = 1] products are), so each still needs a CZ: 22.
"""
FAMILY = "F1-transcoder"
PARENT = "r01-F1-transcoder-001"

import numpy as np

from su2plaq.j1.wrap import oracle
from su2plaq.j1.wrap.builder import Builder

NEG = "~"
INV = {"s": "sdg", "sdg": "s"}

# Site 0 (reads no neighbour): site wire index 0..5 = (x1, x2, y1, y2, z1, z2).  ("x" | "z", i), ("cx", c, t) or ("tof", a, pa, b, pb, t, var):
# Toffoli on (a ^ pa)(b ^ pb) into t as s . rccx . sdg, var bit 0: b is the first rccx control, bit 1: t flipped around the gadget.  On the 14
# valid triples the three gadgets leave the sign (-1)^(y1 + y2 + z1) of the input (times a function of J_0); the three leading Z gates remove
# it.  17 CX, 3 Toffolis.  Afterwards (up to a NOT on each wire): x1 = [X = 1], x2 = [N_n >= 1], y1 = [N_n = 2], y2 = [floor J >= 1],
# z1 = [floor J = 2], z2 = a function of J_0; the two closing X gates make (x2, y1) the thermometer code of N_n that site 1 reads.
SITE0 = [("z", 2), ("z", 3), ("z", 4), ("cx", 1, 0), ("cx", 4, 5), ("tof", 0, 1, 2, 1, 1, 0), ("cx", 2, 5), ("cx", 3, 2),
         ("tof", 2, 1, 5, 0, 4, 0), ("cx", 1, 2), ("cx", 3, 5), ("tof", 2, 0, 4, 0, 3, 0), ("cx", 0, 2), ("cx", 3, 4), ("x", 1), ("x", 2)]
# Sites 1..3: the parent's 22-CX circuit reading N_p(c) = N_n(c - 1) on (p1, p2).  Afterwards N_n on (x1, y1), floor J on (y2, NOT z1),
# x2 = 0, z2 = a function of J_c.  One extra CX per site ("tap") adds a parity of the site to the [X_0 = 1] wire of site 0: [X_1 = 1]
# (on x1 after gate 1) for site 1, [Y_c = 1] (on y1 after gate 5) for sites 2, 3.  Mod 2 and up to corner-spin functions,
# [X_c = 1] = [Y_c = 1] + [N_n(c) = 1] = [Y_c = 1] + [N_n(c - 1) = 1], so the wire ends as sum_c Y_c = sum_c J_c (mod 2) plus
# functions of the J_c: corner-spin garbage.
STEP_FULL = [("cx", "x2", "x1"), ("cx", "y2", "z2"), ("tof", "~z1", "p2", "x2"), ("cx", "y1", "z1"), ("cx", "y2", "y1"),
             ("tof", "z2", "~p2", "y2"), ("cx", "z1", "z2"), ("tof", "~y1", "~z2", "z1"), ("cx", "x1", "y1"), ("cx", "z1", "x1"),
             ("tof", "~y1", "~z2", "x1"), ("cx", "p1", "x1"), ("cx", "x1", "y1"), ("cx", "y2", "z1")]
TAP = {1: (1, "x1"), 2: (5, "y1"), 3: (5, "y1")}         # site: (after how many gates of STEP_FULL, from which wire)


class Emitter:
    """Gate list on the 24 data wires with the classical image (and the Z2 phase) of the 650 valid codes."""

    def __init__(self, spec):
        self.st = np.array(oracle.codes(spec), dtype=np.int64)
        self.ph = np.zeros(len(self.st), dtype=np.int64)
        self.ops = []

    def bit(self, w):
        return (self.st >> w) & 1

    def x(self, w):
        self.ops.append(("x", w))
        self.st ^= (1 << w)

    def z(self, w):
        self.ops.append(("z", w))
        self.ph ^= self.bit(w)

    def cx(self, c, t, p=0):
        if p:
            self.ops.append(("x", c))
        self.ops.append(("cx", c, t))
        if p:
            self.ops.append(("x", c))
        self.st ^= (self.bit(c) ^ p) << t

    def tofv(self, a, pa, b, pb, t, var):
        """s . rccx . sdg with the controls' polarities and the variant given: CCX times (-1)^(q0 ~q1 t) (tracked in self.ph)."""
        A = self.bit(a) ^ pa
        B = self.bit(b) ^ pb
        pt = (var >> 1) & 1
        T = self.bit(t) ^ pt
        q0, q1, Q0, Q1 = (b, a, B, A) if var & 1 else (a, b, A, B)
        self.ph ^= Q0 & (1 - Q1) & T
        flips = [w for w, p in ((a, pa), (b, pb), (t, pt)) if p]
        self.ops += [("x", w) for w in flips] + [("s", t), ("rccx", q0, q1, t), ("sdg", t)] + [("x", w) for w in flips]
        self.st ^= (A & B) << t

    def tof(self, c1, c2, t, p1=0, p2=0):
        """Exact Toffoli on the current valid states (parent's rule): s . rccx . sdg with the control order (and a flip of t) for which
        the sign case never occurs; else cz-assisted rccx; else ccx."""
        a = self.bit(c1) ^ p1
        b = self.bit(c2) ^ p2
        tv = self.bit(t)
        ab = a & b
        if not ab.any():
            return
        neg = [c for c, p in ((c1, p1), (c2, p2)) if p]
        for c in neg:
            self.ops.append(("x", c))
        if np.array_equal(ab, a) or np.array_equal(ab, b):
            self.ops.append(("cx", c1 if np.array_equal(ab, a) else c2, t))
        else:
            for A, B, ca, cb in ((a, b, c1, c2), (b, a, c2, c1)):
                vals = set(tv[(A == 1) & (B == 0)].tolist())
                if len(vals) <= 1:
                    seq = [("s", t), ("rccx", ca, cb, t), ("sdg", t)]
                    if vals and vals.pop():
                        seq = [("x", t)] + seq + [("x", t)]
                    self.ops += seq
                    break
            else:
                vals = set(tv[ab == 1].tolist())
                if len(vals) == 1:
                    seq = [("s", t), ("cz", c1, t), ("rccx", c1, c2, t), ("sdg", t)]
                    if vals.pop():
                        seq = [("x", t)] + seq + [("x", t)]
                    self.ops += seq
                else:
                    self.ops.append(("ccx", c1, c2, t))
        for c in neg:
            self.ops.append(("x", c))
        self.st ^= ab << t

    def run_full(self, wires, tap, where):
        def w(n):
            return (wires[n[1:]], 1) if n.startswith(NEG) else (wires[n], 0)
        for k, op in enumerate(STEP_FULL):
            if k == where[0]:
                self.cx(wires[where[1]], tap)
            if op[0] == "cx":
                (c, p), (t, _) = w(op[1]), w(op[2])
                self.cx(c, t, p)
            else:
                (c1, p1), (c2, p2), (t, _) = w(op[1]), w(op[2]), w(op[3])
                self.tof(c1, c2, t, p1, p2)


def site_wires(c):
    return [3 * c, 12 + 3 * c, 3 * c + 1, 12 + 3 * c + 1, 3 * c + 2, 12 + 3 * c + 2]


def transcoder(spec):
    """Gate list of pre and the 16 core wires.  Checks on all 650 valid codes: the core wires hold oracle.core_codes, every other data wire
    and the phase are functions of the corner spins only, so post = pre^-1 restores them after the core."""
    E = Emitter(spec)
    W0 = site_wires(0)
    for op in SITE0:
        if op[0] in ("x", "z"):
            getattr(E, op[0])(W0[op[1]])
        elif op[0] == "cx":
            E.cx(W0[op[1]], W0[op[2]])
        else:
            _, a, pa, b, pb, t, var = op
            E.tofv(W0[a], pa, W0[b], pb, W0[t], var)
    nw = {0: (W0[1], W0[2])}                              # N_n(0) = (x2, y1) of site 0
    tap = W0[0]                                           # [X_0 = 1]
    for c in (1, 2, 3):
        W = site_wires(c)
        wires = {"x1": W[0], "x2": W[1], "y1": W[2], "y2": W[3], "z1": W[4], "z2": W[5], "p1": nw[c - 1][0], "p2": nw[c - 1][1]}
        E.run_full(wires, tap, TAP[c])
        nw[c] = (W[0], W[2])
    cc = np.array(oracle.core_codes(spec), dtype=np.int64)
    sn = []
    for s in range(16):
        want = (cc >> s) & 1
        for wv in range(24):
            if wv in sn:
                continue
            v = E.bit(wv)
            if np.array_equal(v, want):
                sn.append(wv)
                break
            if np.array_equal(v ^ 1, want):
                E.x(wv)
                sn.append(wv)
                break
        else:
            raise RuntimeError(f"spin-network bit {s} not found on any data wire")
    J = [tuple(r) for r in np.array(oracle.corner_spins(spec)).tolist()]
    for wv in range(24):
        if wv in sn:
            continue
        seen = {}
        for k, val in zip(J, E.bit(wv).tolist()):
            if seen.setdefault(k, val) != val:
                raise RuntimeError(f"data wire {wv} depends on a link spin")
    seen = {}
    for k, val in zip(J, E.ph.tolist()):
        if seen.setdefault(k, val) != val:
            raise RuntimeError("the phase of pre depends on a link spin")
    return E.ops, sn


def build(spec):
    ops, sn = transcoder(spec)
    b = Builder(spec)
    for name, *w in ops:
        getattr(b, name)(*w)
    b.core(sn)
    for name, *w in reversed(ops):
        getattr(b, INV.get(name, name))(*w)
    return b
