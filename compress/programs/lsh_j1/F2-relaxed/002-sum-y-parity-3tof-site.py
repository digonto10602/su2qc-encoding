"""SUMMARY: relaxed wrap at 86 CX per transcoder (pre + post 172, core 812): site 0 runs first with a 3-Toffoli, 17-CX circuit that keeps its one-hot [Y=1] bit as garbage; sites 1-3 read N_p(c) = N_n(c - 1) from the finished previous site (the 22-CX, 4-Toffoli site of r01-F1-transcoder-001); three CX from sites 1-3 (their one-hot [Y=1] or [X=1] while it sits on a wire) turn the site-0 garbage into a corner-spin function, because sum_c [Y_c=1] = sum_c J_c mod 2. Non-exact rccx phases are removed by S/Sdg on recorded wire values (0 CX, 0 extra T).
DISCOVERY: On the 650 valid codes the span of the 24 LSH bits meets the span of (spin-network code, all functions of J_0..J_3) in 6 dimensions, not 5: sum_c [Y_c = 1] = sum_c Y_c = sum_c J_c (mod 2) is a corner-spin function. So the transcoder needs only 15 Toffoli steps, not 16: one site may keep [Y=1] (or [X=1]) on a garbage wire, needs only 3 Toffolis (17 CX, found by IDA* along the 3-step subspace paths with an exact last-layer table), and the other three sites XOR their own one-hot bit into that wire (3 CX); this also replaces the clearing CX of the first site (17 + 3 instead of 22 + 1).
DISCOVERY: A phase left by a bare or S-wrapped rccx needs no exactness condition if it lies in the Z/8-span of the wire values seen during pre plus functions of J: an exact Z/8 solve at emission time places S/Sdg/T on those wires (here only S/Sdg). Example: the per-site phase (-1)^([N_n=1][N_p=1]) equals i^(n1 - n2 + p1 - p2) times a corner-spin phase, so it costs no CX.
DISCOVERY: Search limits: a 2-CX gadget cannot give t ^= ab up to phases on any input set where all four (a, b) pairs occur, and numerical optimisation finds no 3-CX gadget for AND + CX (Peres-type) maps, so 3 CX per AND is the floor; the 3-Toffoli first site has no 16-CX circuit with <= 5 CX after its 2nd Toffoli, and the neighbour-reading site has no circuit <= 19 CX with <= 4 CX after its 3rd Toffoli (span-path IDA*, phases free).
"""
FAMILY = "F2-relaxed"
PARENT = "r01-F2-relaxed-001"

import numpy as np

from su2plaq.j1.wrap import oracle
from su2plaq.j1.wrap.builder import Builder

# Site programs on the thermometer wires of one 'in' site: x1 x2 = l_pn, y1 y2 = l_nv, z1 z2 = l_vp; p1 p2 = [N_p >= 1], [N_p = 2] read
# from the previous site; "~" = negated control.  ("cx", c, t) or ("tof", c1, c2, t): t ^= c1 c2.
# Site 0 (3 Toffolis, found by IDA* restricted to the 3-step subspace paths, exact last-layer table): ends with N_n, floor J on four
# wires, 2J mod 2 on one wire and [Y=1] + f(J) on y1 (made a function of J by the three contributions below).
SITE0 = [("cx", "x2", "x1"), ("cx", "y1", "z1"), ("cx", "y2", "z2"), ("cx", "z2", "z1"), ("cx", "y1", "y2"), ("cx", "y2", "x1"),
         ("tof", "~x1", "y1", "x2"), ("cx", "x2", "x1"), ("tof", "x2", "z2", "y1"), ("cx", "y1", "y2"), ("tof", "y1", "~z1", "z2")]
# rccx form of the site-0 Toffolis that are not exact as s . rccx . sdg: (swap controls, wrap in s/sdg, flip target)
SITE0_VARIANTS = [(1, 1, 0), (0, 0, 0)]
# Sites 1-3: the 22-CX, 4-Toffoli site of r01-F1-transcoder-001 (reads N_p from the previous site; every Toffoli exact as s.rccx.sdg).
SITE = [("cx", "x2", "x1"), ("cx", "y2", "z2"), ("tof", "~z1", "p2", "x2"), ("cx", "y1", "z1"), ("cx", "y2", "y1"),
        ("tof", "z2", "~p2", "y2"), ("cx", "z1", "z2"), ("tof", "~y1", "~z2", "z1"), ("cx", "x1", "y1"), ("cx", "z1", "x1"),
        ("tof", "~y1", "~z2", "x1"), ("cx", "p1", "x1"), ("cx", "x1", "y1"), ("cx", "y2", "z1")]

INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
PHASE_GATES = {1: ["t"], 2: ["s"], 3: ["s", "t"], 4: ["z"], 5: ["z", "t"], 6: ["sdg"], 7: ["tdg"]}


def site_wires(c, pw=(None, None)):
    return {"x1": 3 * c, "y1": 3 * c + 1, "z1": 3 * c + 2, "x2": 12 + 3 * c, "y2": 13 + 3 * c, "z2": 14 + 3 * c, "p1": pw[0], "p2": pw[1]}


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
        self.variants = None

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

    def tof(self, c1, c2, t, p1=0, p2=0):
        """t ^= (c1 ^ p1)(c2 ^ p2) with one rccx (3 CX): s . rccx . sdg when t is constant on {first control 1, second 0}
        (exact), else the next variant from self.variants (its phase is removed by fix_phase)."""
        a, b, tv = self.bit(c1) ^ p1, self.bit(c2) ^ p2, self.bit(t)
        for c, p in ((c1, p1), (c2, p2)):
            if p:
                self.g("x", c)
        for A_, B_, ca, cb in ((a, b, c1, c2), (b, a, c2, c1)):
            vals = set(tv[(A_ == 1) & (B_ == 0)].tolist())
            if len(vals) <= 1:
                fl = bool(vals) and vals.pop() == 1
                seq = [("s", t), ("rccx", ca, cb, t), ("sdg", t)]
                break
        else:
            sw, ws, fl = next(self.variants)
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

    def run(self, prog, wires):
        def w(n):
            return (wires[n[1:]], 1) if n.startswith("~") else (wires[n], 0)
        for op in prog:
            if op[0] == "cx":
                self.g("cx", w(op[1])[0], w(op[2])[0])
            else:
                (c1, p1), (c2, p2), (t, _) = w(op[1]), w(op[2]), w(op[3])
                self.tof(c1, c2, t, p1, p2)

    def link_wires(self, c):
        """the data wires that hold [N_c >= 1] and [N_c = 2] (either polarity)"""
        out = []
        for s in (c, 8 + c):
            want = (self.sn_codes >> s) & 1
            out.append(next(w for w in range(24) if np.array_equal(self.bit(w), want) or np.array_equal(self.bit(w) ^ 1, want)))
        return out

    def find_sn(self):
        """wire of every spin-network bit; an X where the polarity is inverted"""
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
    E.variants = iter(SITE0_VARIANTS)
    E.run(SITE0, W0)
    E.variants = None
    nw = {0: E.link_wires(0)}
    start = len(E.ops)
    for c in (1, 2, 3):
        E.run(SITE, site_wires(c, nw[c - 1]))
        nw[c] = E.link_wires(c)
    # site-0 wires that are neither spin-network bits nor functions of J: add values seen on sites 1-3 (fewest CX first)
    site0 = [w for k, w in W0.items() if k not in ("p1", "p2")]
    bad = [w for w in site0 if w not in nw[0] and not E.is_jfun(E.bit(w))]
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
