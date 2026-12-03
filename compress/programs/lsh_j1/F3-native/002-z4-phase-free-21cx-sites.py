"""SUMMARY: pinned core between an 86-CX transcoder and its inverse (984 CX in total, headline 994): site 0 takes the self-contained 23-CX site of r01-F3-native-001, sites 1-3 a new 21-CX N_p-reading site (4 rccx gadgets, 7 CX, 2 clearing CX from p2 and the site's own n2) whose gadgets are not exact Toffolis; all stray phases are removed for free by S, Sdg and Z gates on intermediate wire values, solved over Z4 at emission time.
DISCOVERY: Relative phases of s.rccx.sdg gadgets cost no CX when they lie in the Z4 span of the wire values the circuit passes through (S, Z, Sdg on a value at the time it sits on a wire) plus functions of the corner spins; Z4 is strictly larger than GF(2): S(a) S(b) Sdg(a+b) = (-1)^{ab}.  Modulo the GF(2) span V, the reachable +-1 phases form a linear space (m(e) = (sum_k e_k h_k)/2 over the GF(2) kernel e is linear mod V), so the fix is plain linear algebra.
DISCOVERY: With phases free, any AND target is legal (no constancy condition on the target), which opens new site skeletons: a beam Dijkstra over the 4-AND subspace paths finds an N_p-reading site of 19 CX + 2 clearing CX = 21 (vs 22), whose residual phase is not in the GF(2) span but is in the Z4 span.
DISCOVERY: The sixth dimension of the global cap dim(S0 cap W) = 6 (why the global AND bound is 15, not 16) is G = sum_c [Y_c = 1] mod 2 = sum_c J_c mod 2, a linear function of the LSH bits that is a corner-spin function.
"""
FAMILY = "F3-native"
PARENT = "r01-F3-native-001"

import numpy as np

from su2plaq.j1.wrap import oracle
from su2plaq.j1.wrap.builder import Builder

INV = {"s": "sdg", "sdg": "s"}

# Site wires 0..5 = (x1, x2, y1, y2, z1, z2) of the 'in' site; 6, 7 = (p1, p2) = N_n of the previous site (read only).
# ("cx", c, t) or ("and", a, pa, b, pb, t): t ^= (a ^ pa)(b ^ pb) by s . rccx(a, b, t) . sdg (first control a, 3 CX).
# Self-contained site (r01-F3-native-001), the N_p copy on wire 3 cleared by the last site's n1 at the end.
SITE0 = [("cx", 0, 1), ("cx", 2, 3), ("cx", 5, 4), ("andf", 3, 0, 4, 1, 2, 1), ("cx", 2, 5), ("andf", 1, 0, 4, 0, 0, 1),
         ("cx", 0, 2), ("andf", 2, 1, 5, 1, 0, 0), ("cx", 3, 1), ("cx", 3, 4), ("cx", 2, 3), ("andf", 1, 0, 4, 0, 2, 0),
         ("cx", 0, 5), ("cx", 2, 1)]
SITE0_N = (2, 1)          # (n1, n2) wires after SITE0
# N_p-reading site, 21 CX: after it wire 0 = n1, 1 = n2, 3 = f2, 4 = f1, 5 and 2 = functions of 2J (wire 2 after the two clearing CX).
SITEP = [("cx", 0, 1), ("cx", 2, 1), ("cx", 2, 4), ("cx", 3, 5), ("and", 1, 0, 2, 0, 0), ("and", 1, 0, 4, 0, 2), ("cx", 3, 1),
         ("and", 5, 0, 7, 1, 3), ("cx", 0, 1), ("cx", 4, 5), ("and", 2, 1, 5, 1, 4), ("cx", 7, 2), ("cx", 1, 2)]
SITEP_N = (0, 1)


class Emitter:
    """Gate list on the 24 data wires with the classical image of the 650 valid codes and their phase (powers of i)."""

    def __init__(self, spec):
        self.st = np.array(oracle.codes(spec), dtype=np.int64)
        self.ph = np.zeros(len(self.st), dtype=np.int64)
        self.ops = []
        self.snaps = [self.st.copy()]          # wire values after each op (generators of the free phase fix)

    def bit(self, w):
        return (self.st >> w) & 1

    def apply(self, name, *w):
        b = self.bit
        if name == "x":
            self.st ^= 1 << w[0]
        elif name == "cx":
            self.st ^= b(w[0]) << w[1]
        elif name == "rccx":
            a, c, t = b(w[0]), b(w[1]), b(w[2])
            self.ph += a * c + 2 * a * t
            self.st ^= (a & c) << w[2]
        else:
            self.ph += {"z": 2, "s": 1, "sdg": 3}[name] * b(w[0])
        self.ph %= 4
        self.ops.append((name, *w))
        self.snaps.append(self.st.copy())

    def gadget(self, a, pa, b, pb, t, pt=0):
        flips = [q for q, p in ((a, pa), (b, pb), (t, pt)) if p]
        for q in flips:
            self.apply("x", q)
        self.apply("s", t)
        self.apply("rccx", a, b, t)
        self.apply("sdg", t)
        for q in flips:
            self.apply("x", q)

    def site(self, prog, W):
        for op in prog:
            if op[0] == "cx":
                self.apply("cx", W[op[1]], W[op[2]])
            elif op[0] == "and":
                self.gadget(W[op[1]], op[2], W[op[3]], op[4], W[op[5]])
            else:                                    # "andf": with an X pair around the target
                self.gadget(W[op[1]], op[2], W[op[3]], op[4], W[op[5]], op[6])


def as_int(v):
    return int("".join(map(str, np.asarray(v)[::-1].tolist())), 2) if len(v) else 0


def gf2_solve(gens, target):
    """gens: list of ints (GF(2) vectors).  Returns (set of indices summing to target or None, kernel basis as index-sets)."""
    piv = {}
    kern = []
    for k, g in enumerate(gens):
        r, tag = g, 1 << k
        for h in sorted(piv, reverse=True):
            if r >> h & 1:
                r ^= piv[h][0]
                tag ^= piv[h][1]
        if r:
            piv[r.bit_length() - 1] = (r, tag)
        else:
            kern.append(tag)
    r, tag = target, 0
    for h in sorted(piv, reverse=True):
        if r >> h & 1:
            r ^= piv[h][0]
            tag ^= piv[h][1]
    return (tag if r == 0 else None), kern


def phase_fix(E, spec):
    """S / Z / Sdg gates on (time, wire) values whose phases sum (mod 4) to minus the residual phase, up to a function of the corner
    spins.  Generators h_k: the distinct wire values over time, the corner-spin sector indicators and the constant.  Solve
    sum_k c_k h_k = -ph (mod 4) with c = a + 2b: a solves it mod 2 up to the kernel, the kernel acts linearly modulo span(h)."""
    n = len(E.st)
    J = [tuple(r) for r in np.array(oracle.corner_spins(spec)).tolist()]
    sectors = {}
    for i, k in enumerate(J):
        sectors.setdefault(k, []).append(i)
    vecs, tags, seen = [], [], set()
    for t, s in enumerate(E.snaps):
        for q in range(24):
            v = (s >> q) & 1
            key = as_int(v)
            if key not in seen:
                seen.add(key)
                vecs.append(v)
                tags.append((t, q))
    for idx in sectors.values():
        v = np.zeros(n, dtype=np.int64)
        v[idx] = 1
        vecs.append(v)
        tags.append(None)
    vecs.append(np.ones(n, dtype=np.int64))
    tags.append(None)
    H = np.array(vecs, dtype=np.int64)
    gens = [as_int(v) for v in vecs]
    T = (-E.ph) % 4
    a_tag, kern = gf2_solve(gens, as_int(T % 2))
    if a_tag is None:
        raise RuntimeError("phase not removable mod 2")
    vec = lambda tag: np.array([(tag >> k) & 1 for k in range(len(gens))], dtype=np.int64)
    a = vec(a_tag)
    half = lambda av: as_int(((T - av @ H) // 2) % 2)
    r0 = half(a)
    ms = [as_int(((vec(e) @ H) // 2) % 2) for e in kern]
    # need XOR of chosen m(e_i) = r0 modulo span(gens): solve over gens + ms
    sel, _ = gf2_solve(ms + gens, r0)
    if sel is None:
        raise RuntimeError("phase not removable mod 4")
    for i, e in enumerate(kern):
        if sel >> i & 1:
            a ^= vec(e)
    b_tag, _ = gf2_solve(gens, half(a))
    assert b_tag is not None
    c = (a + 2 * vec(b_tag)) % 4
    tot = (E.ph + c @ H) % 4
    for idx in sectors.values():
        assert len(set(tot[idx].tolist())) == 1
    add = {}
    for k, ck in enumerate(c.tolist()):
        if ck and tags[k] is not None:
            t, q = tags[k]
            add.setdefault(t, []).append(({1: "s", 2: "z", 3: "sdg"}[ck], q))
    ops = []
    for t in range(len(E.ops) + 1):
        ops += add.get(t, [])
        if t < len(E.ops):
            ops.append(E.ops[t])
    return ops


def transcoder(spec):
    E = Emitter(spec)
    W = {c: [3 * c, 12 + 3 * c, 3 * c + 1, 13 + 3 * c, 3 * c + 2, 14 + 3 * c] for c in range(4)}
    E.site(SITE0, W[0])
    nw = {0: (W[0][SITE0_N[0]], W[0][SITE0_N[1]])}
    for c in (1, 2, 3):
        E.site(SITEP, W[c] + list(nw[c - 1]))
        nw[c] = (W[c][SITEP_N[0]], W[c][SITEP_N[1]])
    E.apply("cx", nw[3][0], W[0][3])                       # site 0: N_p low bit cleared with N_n(3) low bit (Gauss law)
    cc = np.array(oracle.core_codes(spec), dtype=np.int64)
    sn = []
    for s in range(16):
        want = (cc >> s) & 1
        for wv in range(24):
            if wv in sn:
                continue
            v = E.bit(wv)
            if np.array_equal(v, want) or np.array_equal(v ^ 1, want):
                if not np.array_equal(v, want):
                    E.apply("x", wv)
                sn.append(wv)
                break
        else:
            raise RuntimeError(f"spin-network bit {s} not found")
    J = [tuple(r) for r in np.array(oracle.corner_spins(spec)).tolist()]
    for wv in range(24):
        if wv in sn:
            continue
        seen = {}
        if not all(seen.setdefault(k, v) == v for k, v in zip(J, E.bit(wv).tolist())):
            raise RuntimeError(f"data wire {wv} depends on a link spin")
    return phase_fix(E, spec), sn


def build(spec):
    ops, sn = transcoder(spec)
    b = Builder(spec)
    for name, *w in ops:
        getattr(b, name)(*w)
    b.core(sn)
    for name, *w in reversed(ops):
        getattr(b, INV.get(name, name))(*w)
    return b
