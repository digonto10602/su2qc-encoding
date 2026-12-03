"""SUMMARY: exact LSH -> spin-network transcoder at 91 CX instead of 252 (and its inverse after the core, again 91). Sites 1-3 each take one 22-CX, 4-Toffoli circuit that reads N_p(c) = N_n(c - 1) from the finished previous site (Gauss law). Site 0 breaks the cycle: N_n = X + Y first (7 CX), then the X and Z pairs (18 CX) once N_n(3) exists. Every Toffoli is s . rccx . sdg (3 CX, 4 T), exact on the valid codes. All circuits were found by a beam search guided by the span of the wire functions.
DISCOVERY: On the 650 valid codes, every Toffoli of the M14 transcoder has a target that is constant whenever exactly one control fires (after choosing which control is the rccx q0). Then s(t) . rccx . sdg(t) is an exact Toffoli on those inputs (3 CX, 4 T), which alone takes the transcoder from 252 to 168 CX.
DISCOVERY: Per site, on the 14 valid (X, Y, Z) triples with N_p read from the previous site, the span of the wire functions needs at least 4 Toffoli steps (BFS over subspaces). A beam search over (at most 2 CX + 1 Toffoli) steps restricted to minimal paths of such subspaces reaches 22 CX (4 x 3 + 10); the X-and-Z part alone needs at least 3 steps and costs 18.
DISCOVERY: The finished N_n need not stay on the Y pair. The 22-CX site leaves N_n on (x1, y1), floor J on (y2, NOT z1), |0> on x2 and a function of J_c on z2 (allowed garbage), so the next site reads N_p from (x1, y1) of the previous site. No ancilla is needed.
"""
FAMILY = "F1-transcoder"
PARENT = None

import numpy as np

from su2plaq.j1.wrap import oracle
from su2plaq.j1.wrap.builder import Builder

NEG = "~"
INV = {"s": "sdg", "sdg": "s"}

# Site program in thermometer bits: x1 x2 = l_pn, y1 y2 = l_nv, z1 z2 = l_vp of the 'in' site; n1 n2 = N_n of this site (on the
# y pair after STEP_N); p1 p2 = N_p = N_n(c - 1) on the y pair of the previous site (Abelian Gauss law).  "~" = negated control.
STEP_N = [("tof", "x1", "y1", "y2"), ("tof", "x1", "~y2", "y1"), ("cx", "x2", "y2")]          # Y <- X + Y (= N_n)
STEP_XZ = [("cx", "z2", "z1"), ("cx", "z1", "x1"), ("tof", "n1", "p1", "z1"), ("tof", "~z1", "~n2", "z2"),
           ("tof", "~x1", "z2", "z1"), ("cx", "z2", "x1"), ("cx", "z2", "x2"), ("tof", "x2", "~n2", "z2"),
           ("cx", "n1", "x2"), ("cx", "n2", "x2")]                                              # (X, Z) -> (0, floor J)
# Whole site in one go (22 CX, 4 Toffolis, the minimum): N_n -> (x1, y1), floor J -> (z1 negated, y2), x2 -> |0>, z2 -> a function of J.
STEP_FULL = [("cx", "x2", "x1"), ("cx", "y2", "z2"), ("tof", "~z1", "p2", "x2"), ("cx", "y1", "z1"), ("cx", "y2", "y1"),
             ("tof", "z2", "~p2", "y2"), ("cx", "z1", "z2"), ("tof", "~y1", "~z2", "z1"), ("cx", "x1", "y1"), ("cx", "z1", "x1"),
             ("tof", "~y1", "~z2", "x1"), ("cx", "p1", "x1"), ("cx", "x1", "y1"), ("cx", "y2", "z1")]


class Emitter:
    """Gate list on the 24 data wires with the classical image of the 650 valid codes (the inputs on which pre must be exact)."""

    def __init__(self, spec):
        self.st = np.array(oracle.codes(spec), dtype=np.int64)
        self.ops = []

    def bit(self, w):
        return (self.st >> w) & 1

    def x(self, w):
        self.ops.append(("x", w))
        self.st ^= (1 << w)

    def cx(self, c, t, p=0):
        if p:
            self.ops.append(("x", c))
        self.ops.append(("cx", c, t))
        if p:
            self.ops.append(("x", c))
        self.st ^= (self.bit(c) ^ p) << t

    def tof(self, c1, c2, t, p1=0, p2=0):
        """Exact Toffoli on the current valid states.  rccx(a, b, t) = CCX . diag(i^(ab) (-1)^(at)) on the input; if t is constant
        on {a = 1, b = 0} (after an X on t when that constant is 1), the phase is i^(t_out - t_in) and s(t) before, sdg(t) after
        remove it: 3 CX.  Else, with t constant on {a = b = 1}, cz(a, t) first leaves i^(ab) -> same fix: 4 CX.  Else ccx."""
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

    def run(self, prog, wires):
        def w(n):
            return (wires[n[1:]], 1) if n.startswith(NEG) else (wires[n], 0)
        for op in prog:
            if op[0] == "cx":
                (c, p), (t, _) = w(op[1]), w(op[2])
                self.cx(c, t, p)
            else:
                (c1, p1), (c2, p2), (t, _) = w(op[1]), w(op[2]), w(op[3])
                self.tof(c1, c2, t, p1, p2)


def site_wires(c, n_wires, p_wires):
    w = {"x1": 3 * c, "y1": 3 * c + 1, "z1": 3 * c + 2, "x2": 12 + 3 * c, "y2": 12 + 3 * c + 1, "z2": 12 + 3 * c + 2}
    w.update(n1=n_wires[0], n2=n_wires[1], p1=p_wires[0], p2=p_wires[1])
    return w


def transcoder(spec):
    """Gate list of pre and the 16 core wires.  Checks on all 650 valid codes: the core wires hold oracle.core_codes, every other
    data wire is a function of the corner spins only (|0> or a function of J_c), so post = pre^-1 restores it after the core."""
    E = Emitter(spec)
    nw = {0: (1, 13)}                                    # site 0: N_n first on its own Y pair (breaks the Gauss-law cycle)
    E.run(STEP_N, site_wires(0, nw[0], (None, None)))
    for c in (1, 2, 3):                                  # sites 1..3: whole-site circuit reading N_p(c) = N_n(c - 1)
        E.run(STEP_FULL, site_wires(c, (None, None), nw[c - 1]))
        nw[c] = (3 * c, 3 * c + 1)
    E.run(STEP_XZ, site_wires(0, nw[0], nw[3]))          # site 0: rest, reading N_p(0) = N_n(3)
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
