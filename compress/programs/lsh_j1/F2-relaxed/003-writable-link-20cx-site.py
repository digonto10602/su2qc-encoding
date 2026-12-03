"""SUMMARY: relaxed wrap at 83 CX per transcoder (pre + post 166, core 812): site 0 is a 17-CX, 3-Toffoli self-contained site that keeps [X=1] + f(J) as garbage (even number of one-hot link terms in the tap sum); sites 1-3 run a new 20-CX N_p-reading site found with all 8 wires writable (own 6 + the 2 link wires of the previous site), which leaves its link as ([N>=1], [N=1]) and exposes [X=1] at its first CX (the tap into the site-0 garbage), plus 1 CX back to thermometer form; stray rccx phases removed by a Z/8 solve on recorded wire values.
DISCOVERY: With all 8 wires writable (ext link wires included) and tails of any length, exhaustive span-path IDA* (4 ANDs) gives per-site minima: thermometer N_p in -> thermometer N_n out needs 21 CX when a tap-able value is required (none at 20 even with one extra clean ancilla); thermometer in -> ([N>=1],[N=1]) out reaches 20 CX, also with a tap-able [X=1]; one-hot ([N=1],[N=2]) in -> thermometer out needs >= 22 with a tap value. So the 20-CX site pays 1 CX to convert unless its reader absorbs the conversion; the one-hot reader cannot (>= 22), the ([N>=1],[N=1]) reader at 21 is still open (search stopped).
DISCOVERY: Self-contained 3-AND first site (garbage [Y=1] or [X=1] + f(J), cap-pruned IDA*): 17 CX for thermometer output, 16 CX for one-hot output ([N=1],[N=2]); a tap-able value for the Sigma_c [Y_c=1] trick must lie in [Y=1] + span(J, link functions) with an even total count of one-hot link terms, and the 21-CX F3 site exposes only [X=1] (= [Y=1] + one-hot link), so its site 0 must keep [X=1].
"""
FAMILY = "F2-relaxed"
PARENT = "r02-F2-relaxed-002"
# Site programs on the thermometer wires of one 'in' site (x1 x2 = l_pn, y1 y2 = l_nv, z1 z2 = l_vp) and the two wires p1 p2 that
# hold the previous link N_p(c) = N_n(c - 1) in the stated form; ALL eight wires are writable.  ("cx", c, t) or ("tof", c1, c2, t):
# t ^= c1 c2, "~" = negated control.  Variants per Toffoli: None (exact s.rccx.sdg if possible) or (swap, s-wrap, x-flip of target).
SITE0 = [('cx', 'x2', 'x1'), ('cx', 'y1', 'z1'), ('cx', 'z1', 'z2'), ('cx', 'y2', 'z2'), ('tof', '~x1', '~y1', 'x2'), ('cx', 'y2', 'y1'), ('tof', '~y1', '~z2', 'z1'), ('cx', 'x2', 'y1'), ('tof', 'y1', '~z1', 'y2'), ('cx', 'x1', 'y1'), ('cx', 'y2', 'z1')]
SITE0_VARIANTS = [None, None, (0, 1, 0)]
SITES = [
    (1, [('cx', 'x2', 'x1'), ('cx', 'y1', 'z1'), ('cx', 'x1', 'y1'), ('cx', 'y2', 'z2'), ('tof', 'y1', '~z1', 'x1'), ('cx', 'z2', 'z1'), ('tof', '~x1', 'y1', 'x2'), ('cx', 'y2', 'y1'), ('tof', 'z2', '~p2', 'y2'), ('tof', 'x1', '~z1', 'z2'), ('cx', 'x2', 'x1'), ('cx', 'p1', 'x2'), ('cx', 'x1', 'y1')], 0, [(0, 1, 0), (0, 1, 1), (1, 0, 1), None]),
    (2, [('cx', 'x2', 'x1'), ('cx', 'y1', 'z1'), ('cx', 'x1', 'y1'), ('cx', 'y2', 'z2'), ('tof', 'y1', '~z1', 'x1'), ('cx', 'z2', 'z1'), ('tof', '~x1', 'y1', 'x2'), ('cx', 'y2', 'y1'), ('tof', 'z2', '~p2', 'y2'), ('tof', 'x1', '~z1', 'z2'), ('cx', 'x2', 'x1'), ('cx', 'p1', 'x2'), ('cx', 'x1', 'y1')], 0, [None, None, None, None]),
    (3, [('cx', 'x2', 'x1'), ('cx', 'y1', 'z1'), ('cx', 'x1', 'y1'), ('cx', 'y2', 'z2'), ('tof', 'y1', '~z1', 'x1'), ('cx', 'z2', 'z1'), ('tof', '~x1', 'y1', 'x2'), ('cx', 'y2', 'y1'), ('tof', 'z2', '~p2', 'y2'), ('tof', 'x1', '~z1', 'z2'), ('cx', 'x2', 'x1'), ('cx', 'p1', 'x2'), ('cx', 'x1', 'y1')], 0, [(1, 0, 1), (0, 0, 0), (0, 1, 0), (0, 1, 0)]),
]


import numpy as np

from su2plaq.j1.wrap import oracle
from su2plaq.j1.wrap.builder import Builder

INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
PHASE_GATES = {1: ["t"], 2: ["s"], 3: ["s", "t"], 4: ["z"], 5: ["z", "t"], 6: ["sdg"], 7: ["tdg"]}


def _v2(x):
    x = int(x) % 8
    if x == 0:
        return 3
    k = 0
    while x % 2 == 0:
        x //= 2
        k += 1
    return k


def solve_z8(A, b):
    """A x = b (mod 8) by full pivoting on the 2-adic valuation; returns x or None."""
    A = np.array(A, dtype=np.int64) % 8
    b = np.array(b, dtype=np.int64) % 8
    m, n = A.shape
    M = np.concatenate([A, b[:, None]], axis=1)
    perm = list(range(n))
    piv = []
    r = 0
    while r < min(m, n):
        nz = np.argwhere(M[r:, r:n] % 8 != 0)
        if len(nz) == 0:
            break
        v, i, j = min(((_v2(M[r + i, r + j]), r + i, r + j) for i, j in nz), key=lambda t: t[0])
        M[[r, i]] = M[[i, r]]
        M[:, [r, j]] = M[:, [j, r]]
        perm[r], perm[j] = perm[j], perm[r]
        M[r] = (M[r] * pow(int(M[r, r]) >> v, -1, 8)) % 8
        for k in range(m):
            if k != r and M[k, r] % 8:
                M[k] = (M[k] - (int(M[k, r]) >> v) * M[r]) % 8
        piv.append(v)
        r += 1
    if np.any(M[r:, n] % 8):
        return None
    x = np.zeros(n, dtype=np.int64)
    for k in range(r):
        rhs = int(M[k, n])
        if rhs % (1 << piv[k]):
            return None
        x[perm[k]] = (rhs >> piv[k]) % 8
    if np.any((A @ x - b) % 8):
        return None
    return x


class Emitter:
    """Gate list on the 24 data wires with the classical image and the Z/8 phase (units of pi/4) of every valid code."""

    def __init__(self, spec):
        self.st = np.array(oracle.codes(spec), dtype=np.int64)
        self.ph = np.zeros(len(self.st), dtype=np.int64)
        self.sn_codes = np.array(oracle.core_codes(spec), dtype=np.int64)
        keys = {}
        cls = np.array([keys.setdefault(tuple(r), len(keys)) for r in np.array(oracle.corner_spins(spec)).tolist()])
        first = {}
        for k, c in enumerate(cls.tolist()):
            first.setdefault(c, k)
        self.rep = np.array([first[c] for c in cls.tolist()])      # representative state with the same corner spins
        self.ops = []
        self.hist = [(w, -1, self.bit(w)) for w in range(24)]       # (wire, index of the op after which the value holds, value)

    def bit(self, w):
        return (self.st >> w) & 1

    def is_jfun(self, v):
        v = np.asarray(v)
        return bool(np.array_equal(v, v[self.rep]))

    def g(self, name, *q):
        self.ops.append((name,) + tuple(q))
        B = self.bit
        if name == "x":
            self.st ^= 1 << q[0]
        elif name == "cx":
            self.st ^= B(q[0]) << q[1]
        elif name in ("z", "s", "sdg", "t", "tdg"):
            self.ph += {"z": 4, "s": 2, "sdg": 6, "t": 1, "tdg": 7}[name] * B(q[0])
        elif name == "rccx":                                       # qiskit RCCX = CCX . diag(i^(ab) (-1)^(a t)) on the input
            a, b, t = B(q[0]), B(q[1]), B(q[2])
            self.ph += 2 * (a & b & (1 - t)) + 6 * (a & b & t) + 4 * (a & (1 - b) & t)
            self.st ^= (a & b) << q[2]
        else:
            raise ValueError(name)
        self.ph %= 8
        if name in ("x", "cx", "rccx"):
            self.hist.append((q[-1], len(self.ops) - 1, self.bit(q[-1])))

    def tof(self, c1, c2, t, p1, p2, variant):
        """t ^= (c1 ^ p1)(c2 ^ p2) with one rccx (3 CX).  variant None: s . rccx . sdg with the control order that makes it exact when
        the target is constant on {first control 1, second 0}, else plain s-wrapped; (swap, wrap, flip) otherwise."""
        a, b, tv = self.bit(c1) ^ p1, self.bit(c2) ^ p2, self.bit(t)
        for c, p in ((c1, p1), (c2, p2)):
            if p:
                self.g("x", c)
        fl = 0
        if variant is None:
            seq = [("s", t), ("rccx", c1, c2, t), ("sdg", t)]
            for A_, B_, ca, cb in ((a, b, c1, c2), (b, a, c2, c1)):
                vals = set(tv[(A_ == 1) & (B_ == 0)].tolist())
                if len(vals) <= 1:
                    fl = bool(vals) and vals.pop() == 1
                    seq = [("s", t), ("rccx", ca, cb, t), ("sdg", t)]
                    break
        else:
            sw, ws, fl = variant
            seq = [("rccx", c2, c1, t) if sw else ("rccx", c1, c2, t)]
            if ws:
                seq = [("s", t)] + seq + [("sdg", t)]
        if fl:
            seq = [("x", t)] + seq + [("x", t)]
        for op in seq:
            self.g(*op)
        for c, p in ((c1, p1), (c2, p2)):
            if p:
                self.g("x", c)

    def run(self, prog, wires, variants):
        k = 0
        for op in prog:
            if op[0] == "cx":
                self.g("cx", wires[op[1]], wires[op[2]])
            else:
                def w(n):
                    return (wires[n[1:]], 1) if n.startswith("~") else (wires[n], 0)
                (c1, q1), (c2, q2), (t, _) = w(op[1]), w(op[2]), w(op[3])
                self.tof(c1, c2, t, q1, q2, variants[k] if variants else None)
                k += 1

    def locate(self, wants):
        """data wires that hold the given 0/1 functions (either polarity)"""
        out = []
        for want in wants:
            out.append(next(w for w in range(24) if w not in out and (np.array_equal(self.bit(w), want) or np.array_equal(self.bit(w) ^ 1, want))))
        return out

    def locate_fix(self, wants):
        """locate, then an X on every wire that holds the complement"""
        out = self.locate(wants)
        for w, want in zip(out, wants):
            if not np.array_equal(self.bit(w), want):
                self.g("x", w)
        return out

    def link(self, c, form):
        """link c (= N_n(c)) as a pair of 0/1 functions: form 0 ([N>=1],[N=2]), 1 ([N>=1],[N=1]), 2 ([N=1],[N=2])"""
        lo, hi = (self.sn_codes >> c) & 1, (self.sn_codes >> (8 + c)) & 1
        return [(lo, hi), (lo, lo ^ hi), (lo ^ hi, hi)][form]

    def find_sn(self):
        sn = []
        for s in range(16):
            want = (self.sn_codes >> s) & 1
            for wv in range(24):
                if wv in sn:
                    continue
                if np.array_equal(self.bit(wv), want):
                    sn.append(wv)
                    break
                if np.array_equal(self.bit(wv) ^ 1, want):
                    self.g("x", wv)
                    sn.append(wv)
                    break
            else:
                raise RuntimeError(f"spin-network bit {s} not found on any data wire")
        return sn

    def fix_phase(self):
        """Cancel the phase up to a function of the corner spins with diagonal gates on recorded wire values (Z/8 linear solve)."""
        def diff(v):
            v = np.asarray(v, dtype=np.int64)
            return (v - v[self.rep]) % 8
        target = (-diff(self.ph)) % 8
        if not target.any():
            return
        seen = {}
        for w, i, v in self.hist:
            seen[v.tobytes()] = (w, i, v)
        cands = list(seen.values())
        x = solve_z8(np.array([diff(v) for (_, _, v) in cands]).T, target)
        if x is None:
            raise RuntimeError("phase is not removable with diagonal gates")
        ins = {}
        for (w, i, v), c in zip(cands, x.tolist()):
            if c % 8:
                ins.setdefault(i, []).extend((gname, w) for gname in PHASE_GATES[c % 8])
                self.ph = (self.ph + c * v) % 8
        new = list(ins.get(-1, []))
        for k, op in enumerate(self.ops):
            new.append(op)
            new += ins.get(k, [])
        self.ops = new

    def verify(self, sn):
        for s, wv in enumerate(sn):
            if not np.array_equal(self.bit(wv), (self.sn_codes >> s) & 1):
                raise RuntimeError(f"spin-network bit {s} wrong")
        for wv in range(24):
            if wv not in sn and not self.is_jfun(self.bit(wv)):
                raise RuntimeError(f"data wire {wv} depends on a link spin")
        if not self.is_jfun(self.ph):
            raise RuntimeError("phase depends on a link spin")


def site_wires(c):
    return {"x1": 3 * c, "y1": 3 * c + 1, "z1": 3 * c + 2, "x2": 12 + 3 * c, "y2": 13 + 3 * c, "z2": 14 + 3 * c}


def _subsets(n, k, start=0):
    if k == 0:
        yield ()
        return
    for i in range(start, n - k + 1):
        for rest in _subsets(n, k - 1, i + 1):
            yield (i,) + rest


def pre(spec):
    """Gate list of pre (classically checked on the 650 valid codes) and the 16 core wires."""
    E = Emitter(spec)
    W0 = site_wires(0)
    E.run(SITE0, W0, SITE0_VARIANTS)
    start = len(E.ops)
    for c, prog, form, var in SITES:
        wires = dict(site_wires(c))
        wires["p1"], wires["p2"] = E.locate_fix(E.link(c - 1, form))
        E.run(prog, wires, var)
    # site-0 wires that are neither spin-network bits nor functions of J: add values seen on sites 1-3 (fewest CX first)
    site0 = list(W0.values())
    sn0 = E.locate(E.link(0, 0))
    bad = [w for w in site0 if w not in sn0 and not E.is_jfun(E.bit(w))]
    cands = {}
    for w, i, v in E.hist:
        if i >= start and w not in site0:
            cands.setdefault(v.tobytes(), (w, i, v))
    cands = list(cands.values())
    plan = []
    for gw in bad:
        hit = None
        for k in range(1, 5):
            for S in _subsets(len(cands), k):
                v = E.bit(gw).copy()
                for j in S:
                    v ^= cands[j][2]
                if E.is_jfun(v):
                    hit = S
                    break
            if hit:
                break
        if hit is None:
            raise RuntimeError(f"no contribution set for wire {gw}")
        plan += [(cands[j][1], cands[j][0], gw) for j in hit]
    ins = {}
    for i, w, gw in plan:
        ins.setdefault(i, []).append(("cx", w, gw))
    ops = []
    for k, op in enumerate(E.ops):
        ops.append(op)
        ops += ins.get(k, [])
    F = Emitter(spec)
    for op in ops:
        F.g(*op)
    sn = F.find_sn()
    F.fix_phase()
    F.verify(sn)
    return F.ops, sn


def build(spec):
    ops, sn = pre(spec)
    b = Builder(spec)
    for name, *w in ops:
        getattr(b, name)(*w)
    b.core(sn)
    for name, *w in reversed(ops):
        getattr(b, INV.get(name, name))(*w)
    return b
