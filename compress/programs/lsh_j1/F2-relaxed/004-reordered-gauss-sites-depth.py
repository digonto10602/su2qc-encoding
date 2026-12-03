"""SUMMARY: pinned core between two 83-CX transcoders (978 CX, T_fixed 538) = the r03-F3-native-003 Gauss-law construction (17-CX self-contained 3-AND root site leaving [X=1], three 21-CX N_p-reading sites that finish their own N_n before the read, 3 taps for sum_c [Y_c=1] = sum_c J_c mod 2) with per-site op orders, double-pass gadget controls, root corner and chain direction re-chosen by an annealed search on the lowered depth (commuting op swaps only, every candidate re-verified classically, Z4 phase fix, CX 978 and T_fixed 538 kept): whole-step lowered depth 1379 instead of 1388; the F2 lead (absorb the 1-CX ([N>=1],[N=1]) -> thermometer conversion into the next site) is closed by exhaustive search.
DISCOVERY: The 1-CX conversion of the 20-CX site cannot be absorbed: exhaustive span-path IDA* (4 ANDs, all 8 wires writable, tap value required, parallel 8-thread run of the round-3 search) finds no ([N>=1],[N=1])-in -> thermometer-out site <= 21 CX and no ([N>=1],[N=1])-in -> ([N>=1],[N=1])-out site <= 20 CX (21 only by converting first), and a self-contained 3-AND site writing ([N>=1],[N=1]) needs 17 CX like the thermometer one; so every chain of these sites costs 17 + 3 x 21 + 3 taps = 83 CX per transcoder, and 978 is the floor of the 4-AND-per-site + taps skeleton.
DISCOVERY: Lowered depth profile of the pinned core (prepend / append 400 X on one wire): longest path from the input of link lo/hi 0..3 = 1250, 1262, 1279, 1282 (both bits), corner lo 1257-1268, corner hi 882-1115; into the output of every link and corner wire 1249-1282 (post-side slack <= 33 everywhere). The wrap depth is ~1282 + the pre finish + post start of the critical wires, and in the Gauss-law transcoder those are the link-high and non-root corner wires (pre finish 50-56 of 56 in r03-F3-native-003), which stay busy as gadget / CX controls after their last write, not by the write itself.
DISCOVERY: Op order alone is worth layers at fixed CX/T: annealing over commuting adjacent swaps inside each site, the double-pass control of each 1-control AND gadget, root corner and chain direction lowers the r03-F3-native-003 transcoder pair from 1388 to 1379 lowered layers (all 8 layouts were equal within 1 layer before re-ordering; after it the root sits on corner 3).
"""
FAMILY = "F2-relaxed"
PARENT = "r03-F3-native-003"

import itertools

import numpy as np

from su2plaq.j1.wrap import oracle
from su2plaq.j1.wrap.builder import Builder

# Site programs on the site wires 0..5 = (x1, x2, y1, y2, z1, z2) of the 'in' site of corner c; 6, 7 = (p1, p2) = N_n(c - 1) read from
# the previous site.  ("cx", c, t) or ("and", u, pu, vs, pv, t): t ^= (u ^ pu)(XOR(vs) ^ pv) by the gadget
# H T CX(u) Tdg CX(vs...) T CX(u) Tdg H on t (2 + len(vs) CX, 4 T; phase i^(AB) (-1)^(A t) with A = XOR(vs) ^ pv, B = u ^ pu).
SITE0 = [('cx', 3, 5), ('cx', 1, 0), ('cx', 5, 4), ('cx', 2, 4), ('and', 0, 1, [2], 1, 1), ('cx', 3, 2), ('and', 4, 1, [2], 0, 5), ('cx', 1, 2), ('and', 5, 0, [2], 0, 3), ('cx', 3, 5), ('cx', 0, 2), ('x', 2), ('x', 1)]
SITE0_N = (1, 2)
SITEP = [('cx', 2, 4), ('cx', 1, 0), ('cx', 2, 0), ('and', 4, 0, [0], 0, 2), ('cx', 3, 5), ('and', 0, 1, [2], 0, 1), ('cx', 1, 0), ('cx', 3, 1), ('cx', 5, 4), ('and', 1, 0, [5], 0, 3), ('and', 4, 1, [2], 0, 5), ('cx', 7, 2), ('cx', 1, 2)]
SITEP_N = (0, 1)
SITEPS = [[('cx', 2, 4), ('cx', 1, 0), ('cx', 2, 0), ('and', 4, 0, [0], 0, 2), ('cx', 3, 5), ('and', 0, 1, [2], 0, 1), ('cx', 1, 0), ('cx', 3, 1), ('cx', 5, 4), ('and', 1, 0, [5], 0, 3), ('and', 4, 1, [2], 0, 5), ('cx', 7, 2), ('cx', 1, 2)], [('cx', 2, 4), ('cx', 1, 0), ('cx', 2, 0), ('cx', 3, 5), ('and', 4, 0, [0], 0, 2), ('and', 0, 1, [2], 0, 1), ('cx', 5, 4), ('cx', 1, 0), ('cx', 3, 1), ('and', 1, 0, [5], 0, 3), ('and', 4, 1, [2], 0, 5), ('cx', 7, 2), ('cx', 1, 2)], [('cx', 1, 0), ('cx', 3, 5), ('cx', 2, 4), ('cx', 2, 0), ('and', 4, 0, [0], 0, 2), ('and', 0, 1, [2], 0, 1), ('cx', 1, 0), ('cx', 5, 4), ('cx', 3, 1), ('and', 1, 0, [5], 0, 3), ('and', 4, 1, [2], 0, 5), ('cx', 1, 2), ('cx', 7, 2)]]
ROOT = 3
DIRECTION = 1
INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
PH = {"z": 4, "s": 2, "sdg": 6, "t": 1, "tdg": 7}


class Emitter:
    """Primitive gate list on the 24 data wires with the classical image of the 650 valid codes and their phase (units of pi/4)."""

    def __init__(self, spec):
        self.st = np.array(oracle.codes(spec), dtype=np.int64)
        self.ph = np.zeros(len(self.st), dtype=np.int64)
        self.ops = []
        self.hist = [(w, -1, self.bit(w)) for w in range(24)]      # (wire, op index after which the value holds, value)

    def bit(self, w):
        return (self.st >> w) & 1

    def g(self, name, *q):
        self.ops.append((name,) + tuple(q))
        if name == "x":
            self.st ^= 1 << q[0]
        elif name == "cx":
            self.st ^= self.bit(q[0]) << q[1]
        elif name in PH:
            self.ph = (self.ph + PH[name] * self.bit(q[0])) % 8
        else:
            raise ValueError(name)
        if name in ("x", "cx"):
            self.hist.append((q[-1], len(self.ops) - 1, self.bit(q[-1])))

    def gadget(self, u, pu, vs, pv, t):
        flips = ([u] if pu else []) + ([vs[0]] if pv else [])
        for q in flips:
            self.g("x", q)
        U = self.bit(u)
        A = np.zeros_like(U)
        for v in vs:
            A ^= self.bit(v)
        tv = self.bit(t)
        self.ops += [("h", t), ("t", t), ("cx", u, t), ("tdg", t)] + [("cx", v, t) for v in vs] + [("t", t), ("cx", u, t), ("tdg", t), ("h", t)]
        self.ph = (self.ph + 2 * (A & U) + 4 * (A & tv)) % 8
        self.st ^= (U & A) << t
        self.hist.append((t, len(self.ops) - 1, self.bit(t)))
        for q in flips:
            self.g("x", q)

    def site(self, prog, wires):
        for op in prog:
            if op[0] == "cx":
                self.g("cx", wires[op[1]], wires[op[2]])
            elif op[0] == "x":
                self.g("x", wires[op[1]])
            else:
                _, u, pu, vs, pv, t = op
                self.gadget(wires[u], pu, [wires[v] for v in vs], pv, wires[t])


def _v2(x, mod):
    x = int(x) % mod
    if x == 0:
        return mod.bit_length() - 1
    k = 0
    while x % 2 == 0:
        x //= 2
        k += 1
    return k


def solve_mod(A, b, mod):
    """A x = b over Z/mod (a power of 2) by a Smith-type diagonalisation (row and column operations); x or None."""
    M = np.array(A, dtype=np.int64) % mod
    b = np.array(b, dtype=np.int64) % mod
    m, n = M.shape
    C = np.eye(n, dtype=np.int64)
    piv = []
    r = 0
    while r < min(m, n):
        sub = M[r:, r:]
        nz = np.argwhere(sub != 0)
        if len(nz) == 0:
            break
        v, i, j = min(((_v2(sub[i, j], mod), r + i, r + j) for i, j in nz), key=lambda t: t[0])
        M[[r, i]] = M[[i, r]]
        b[[r, i]] = b[[i, r]]
        M[:, [r, j]] = M[:, [j, r]]
        C[:, [r, j]] = C[:, [j, r]]
        u = pow(int(M[r, r]) >> v, -1, mod)
        M[r] = (M[r] * u) % mod
        b[r] = (b[r] * u) % mod
        for k in range(r + 1, m):
            if M[k, r]:
                f = int(M[k, r]) >> v
                M[k] = (M[k] - f * M[r]) % mod
                b[k] = (b[k] - f * b[r]) % mod
        for jj in range(r + 1, n):
            if M[r, jj]:
                f = int(M[r, jj]) >> v
                M[:, jj] = (M[:, jj] - f * M[:, r]) % mod
                C[:, jj] = (C[:, jj] - f * C[:, r]) % mod
        piv.append(v)
        r += 1
    if np.any(b[r:] % mod):
        return None
    y = np.zeros(n, dtype=np.int64)
    for k in range(r):
        if int(b[k]) % (1 << piv[k]):
            return None
        y[k] = (int(b[k]) >> piv[k]) % mod
    return (C @ y) % mod


class Plan:
    def __init__(self, spec):
        self.spec = spec
        self.cc = np.array(oracle.core_codes(spec), dtype=np.int64)
        keys = [tuple(r) for r in np.array(oracle.corner_spins(spec)).tolist()]
        first = {}
        for i, k in enumerate(keys):
            first.setdefault(k, i)
        self.rep = np.array([first[k] for k in keys])        # a state with the same corner spins

    def red(self, v):
        return v ^ v[self.rep]

    def isj(self, v):
        return not self.red(np.asarray(v)).any()

    def rdiff(self, v):
        return (np.asarray(v, dtype=np.int64) - np.asarray(v, dtype=np.int64)[self.rep]) % 8

    def find_sn(self, E):
        sn, xs = [], []
        for s in range(16):
            want = (self.cc >> s) & 1
            for wv in range(24):
                if wv in sn:
                    continue
                v = E.bit(wv)
                if np.array_equal(v, want) or np.array_equal(v ^ 1, want):
                    sn.append(wv)
                    if not np.array_equal(v, want):
                        xs.append(wv)
                    break
            else:
                raise RuntimeError(f"spin-network bit {s} not found")
        return sn, xs

    def taps(self, E, g, after):
        """fewest values held by some wire at a time >= `after` whose XOR equals wire g modulo functions of the corner spins"""
        tgt = self.red(E.bit(g))
        if not tgt.any():
            return []
        nxt, end = {}, {}
        for k in range(len(E.hist) - 1, -1, -1):
            w, i, v = E.hist[k]
            end[k] = nxt.get(w, 10 ** 9)
            nxt[w] = i
        d = {}
        for k, (w, i, v) in enumerate(E.hist):
            if end[k] > after and w != g:
                d.setdefault(self.red(v).tobytes(), (w, max(i, after), self.red(v)))
        vals = list(d.values())
        dd = {a[2].tobytes(): a for a in vals}
        for n in (1, 2, 3, 4):
            for S in itertools.combinations(vals, n - 1):
                rest = tgt.copy()
                for a in S:
                    rest ^= a[2]
                c = dd.get(rest.tobytes())
                if c is not None and all(c is not a for a in S):
                    return list(S) + [c]
        raise RuntimeError(f"no taps for wire {g}")

    def build_ops(self):
        E = Emitter(self.spec)
        if DIRECTION == 1:          # site c reads N_p(c) = N_n(c - 1) and computes N_n(c)
            W = {c: [3 * c, 12 + 3 * c, 3 * c + 1, 13 + 3 * c, 3 * c + 2, 14 + 3 * c] for c in range(4)}
        else:                       # mirror (Y <-> Z, N_n <-> N_p): site c reads N_n(c) = N_p(c + 1) and computes N_p(c)
            W = {c: [3 * c, 12 + 3 * c, 3 * c + 2, 14 + 3 * c, 3 * c + 1, 13 + 3 * c] for c in range(4)}
        order = [(ROOT + DIRECTION * k) % 4 for k in range(4)]
        E.site(SITE0, W[order[0]])
        prev = [W[order[0]][SITE0_N[0]], W[order[0]][SITE0_N[1]]]
        for k, c in enumerate(order[1:]):
            E.site(SITEPS[k], W[c] + prev)
            prev = [W[c][SITEP_N[0]], W[c][SITEP_N[1]]]
        sn, _ = self.find_sn(E)
        ins = {}
        for g in [w for w in range(24) if w not in sn and not self.isj(E.bit(w))]:
            last = max(i for i, op in enumerate(E.ops) if g in op[1:])
            if any(op[0] == "h" for op in E.ops[:last + 1]) and sum(op[0] == "h" for op in E.ops[:last + 1]) % 2:
                last = next(i for i in range(last + 1, len(E.ops)) if E.ops[i][0] == "h")      # not inside a gadget
            for (w, i, _v) in self.taps(E, g, last):
                ins.setdefault(i, []).append(("cx", w, g))
        ops = []
        for k, op in enumerate(E.ops):
            ops.append(op)
            ops += ins.get(k, [])
        return self.replay(ops)

    def replay(self, ops):
        F = Emitter(self.spec)
        k = 0
        while k < len(ops):
            op = ops[k]
            if op[0] == "h":
                j = k + 1
                while ops[j][0] != "h":
                    j += 1
                cxs = [o for o in ops[k:j + 1] if o[0] == "cx"]
                t, u, vs = op[1], cxs[0][1], [o[1] for o in cxs[1:-1]]
                F.gadget(u, 0, vs, 0, t)             # negated controls are separate x ops in `ops`
                k = j + 1
                continue
            F.g(*op)
            k += 1
        sn, xs = self.find_sn(F)
        for w in xs:
            F.g("x", w)
        for s, wv in enumerate(sn):
            assert np.array_equal(F.bit(wv), (self.cc >> s) & 1)
        for wv in range(24):
            if wv not in sn and not self.isj(F.bit(wv)):
                raise RuntimeError(f"data wire {wv} depends on a link spin")
        return self.fix_phase(F), sn

    def fix_phase(self, E):
        """S / Z / Sdg on recorded wire values that cancel the phase up to a function of the corner spins (exact solve over Z/4 of
        the half-phase; T only if that fails)."""
        target = (-self.rdiff(E.ph)) % 8
        if not target.any():
            return E.ops
        seen = {}
        for w, i, v in E.hist:
            seen.setdefault(v.tobytes(), (w, i, v))
        cands = list(seen.values())
        A = np.array([self.rdiff(v) for (_, _, v) in cands]).T
        x = None
        if not (target % 2).any():
            x4 = solve_mod(A % 4, (target // 2) % 4, 4)
            if x4 is not None:
                x = 2 * x4
        if x is None:
            x = solve_mod(A, target, 8)
        if x is None or ((A @ x - target) % 8).any():
            raise RuntimeError("phase not removable")
        G = {1: ["t"], 2: ["s"], 3: ["s", "t"], 4: ["z"], 5: ["z", "t"], 6: ["sdg"], 7: ["tdg"]}
        ins = {}
        for (w, i, v), c in zip(cands, x.tolist()):
            if c % 8:
                ins.setdefault(i, []).extend((gn, w) for gn in G[c % 8])
        new = list(ins.get(-1, []))
        for k, op in enumerate(E.ops):
            new.append(op)
            new += ins.get(k, [])
        return new


def build(spec):
    ops, sn = Plan(spec).build_ops()
    b = Builder(spec)
    for name, *w in ops:
        getattr(b, name)(*w)
    b.core(sn)
    for name, *w in reversed(ops):
        getattr(b, INV.get(name, name))(*w)
    return b
