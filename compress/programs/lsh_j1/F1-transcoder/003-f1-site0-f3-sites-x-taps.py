"""SUMMARY: LSH -> spin-network transcoder at 83 CX instead of 86 (pre + post 166 instead of 172): site 0 is the 17-CX, 3-Toffoli self-contained site of r02-F1-transcoder-002 that leaves [X_0 = 1] on one wire, sites 1-3 are the 21-CX N_p-reading site of r02-F3-native-002, and each of them spends 1 CX to add its [X_c = 1] (on its x2 wire right after its first CX) to the [X_0 = 1] wire, which ends as sum_c J_c mod 2 plus corner-spin functions; every stray phase of the s.rccx.sdg gadgets is removed by S / Z / Sdg on intermediate wire values solved over Z4 at emission time (0 CX).
DISCOVERY: With the F1 site 0 and the F3 21-CX site, the [X_c = 1] tap exists: modulo corner-spin functions it appears in site c only on its x2 wire right after the first CX (an exhaustive search over all (time, wire) values of sites 1-3 gives exactly one tap triple), so it cannot ride on an existing CX of the site.
DISCOVERY: The linear "sink" CX of this transcoder (3 taps into the [X_0 = 1] wire, 2 clearing CX into each of the three site-garbage wires) are minimal for these site circuits: modulo corner-spin functions the tap wire needs 3 contributions and each garbage wire 2 from values that exist after its last use; no sink-to-sink CX helps (every sum of requirements containing the tap wire has weight >= 4, sums of garbage requirements weight 2), so 83 CX is the floor of this skeleton and further gains need new site circuits.
"""
FAMILY = "F1-transcoder"
PARENT = "r02-F1-transcoder-002"

import numpy as np

from su2plaq.j1.wrap import oracle
from su2plaq.j1.wrap.builder import Builder

INV = {"s": "sdg", "sdg": "s"}

# Site wires 0..5 = (x1, x2, y1, y2, z1, z2) of the 'in' site; 6, 7 = (p1, p2) = N_n of the previous site (read only).
# ("cx", c, t), ("x", w), ("and", a, pa, b, pb, t[, pt]): t ^= (a ^ pa)(b ^ pb) by s . rccx(a, b, t) . sdg (first control a, 3 CX), with
# X gates around the flipped wires.  Phases of the gadgets are not tracked per gadget; they are removed globally by phase_fix.
# Site 0 (r02-F1-transcoder-002, reads no neighbour, 17 CX, 3 ANDs): afterwards x1 = [X_0 = 1], (x2, y1) = thermometer code of N_n(0),
# y2, z1 = floor J_0 (up to NOT), z2 = a function of J_0.
SITE0 = [("cx", 1, 0), ("cx", 4, 5), ("and", 0, 1, 2, 1, 1, 0), ("cx", 2, 5), ("cx", 3, 2), ("and", 2, 1, 5, 0, 4, 0), ("cx", 1, 2),
         ("cx", 3, 5), ("and", 2, 0, 4, 0, 3, 0), ("cx", 0, 2), ("cx", 3, 4), ("x", 1), ("x", 2)]
SITE0_N = (1, 2)          # (n1, n2) wires of site 0
SITE0_TAP = 0             # the [X_0 = 1] wire
# N_p-reading site (r02-F3-native-002), 21 CX: afterwards wire 0 = n1, 1 = n2, 3 = f2, 4 = f1, 5 and 2 = functions of 2J.
SITEP = [("cx", 0, 1), ("cx", 2, 1), ("cx", 2, 4), ("cx", 3, 5), ("and", 1, 0, 2, 0, 0), ("and", 1, 0, 4, 0, 2), ("cx", 3, 1),
         ("and", 5, 0, 7, 1, 3), ("cx", 0, 1), ("cx", 4, 5), ("and", 2, 1, 5, 1, 4), ("cx", 7, 2), ("cx", 1, 2)]
SITEP_N = (0, 1)
# Tap of sites 1-3: after the first op of SITEP wire 1 holds [X_c = 1] = [X_c >= 1] + [X_c = 2]; one CX adds it to the site-0 tap wire.
# Mod 2 and up to corner-spin functions, [X_c = 1] = [Y_c = 1] + [N_n(c) = 1] and [N_n(c) = 1] = [N_p(c + 1) = 1], so the four one-hot X
# bits sum to sum_c [Y_c = 1] + sum_c [N_v(c) = 1] = sum_c J_c + (corner-spin functions) (mod 2).
TAP = (1, 1)              # (after how many ops of SITEP, from which site wire)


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

    def site(self, prog, W, tap=None):
        for k, op in enumerate(prog):
            if tap is not None and k == TAP[0]:
                self.apply("cx", W[TAP[1]], tap)
            if op[0] == "cx":
                self.apply("cx", W[op[1]], W[op[2]])
            elif op[0] == "x":
                self.apply("x", W[op[1]])
            else:
                self.gadget(W[op[1]], op[2], W[op[3]], op[4], W[op[5]], *op[6:])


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
    """Gate list of pre and the 16 core wires.  Checks on all 650 valid codes: the core wires hold oracle.core_codes, every other data wire
    is a function of the corner spins, and phase_fix leaves a phase that is a function of the corner spins only."""
    E = Emitter(spec)
    W = {c: [3 * c, 12 + 3 * c, 3 * c + 1, 13 + 3 * c, 3 * c + 2, 14 + 3 * c] for c in range(4)}
    E.site(SITE0, W[0])
    nw = {0: (W[0][SITE0_N[0]], W[0][SITE0_N[1]])}
    tap = W[0][SITE0_TAP]
    for c in (1, 2, 3):
        E.site(SITEP, W[c] + list(nw[c - 1]), tap)
        nw[c] = (W[c][SITEP_N[0]], W[c][SITEP_N[1]])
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
