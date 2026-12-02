"""SUMMARY: per class: star ladder on link l (pair -> one pivot bit), class flag = AND of 8 literals kept in a 3-level rccx tree (A: s_t,s_l / B: s_r / f: s_b) with literal merges, Gray-code Rz multiplexor on the pivot over the k pair coordinates, gated by a_j = f AND (K_j xor c_j) on a subcube where the coupling restricted to K_G = c depends on few coordinates; U_E = 8 phase gates.
DISCOVERY: every class flag is exactly an AND of 8 literals, one per inner link (d[8+l]=0 if s_l=0, d[l]=1 if s_l=1) and one per corner (lo=0 for (0,0), hi=0 for (1,1), lo xor x_p xor x_n = const for a mixed corner, x = moving bit); on the 650 valid codes it selects exactly the paired codes and no literal is redundant; with a star ladder from link l the k = 3 + #(1,1)-corners pair coordinates (3 link parities + lo bits of (1,1) corners) take all 2^k patterns.
DISCOVERY: a (1,1)-corner literal hi_c=0 and an adjacent link literal d_q=1 (s_q=1) merge into the single literal hi_c xor d_q = 1 (d_q=0 forces J_c = j_other <= 1); at level A with s_t != s_l the three literals reduce to two functionals (d_q1 xor d_{8+q0} = 1 and lo_3 xor x_t xor x_l xor d_q1 = const); flag tree = 63 rccx pairs for 16 classes.
DISCOVERY: the pair multiplexor needs no full flag control: with a_j = f AND (K_j xor c_j) the unflagged states see K_G = c, so only the Walsh terms of theta(K_G=c, K_R) need an f factor; for classes 0,1,4,5,10 that restriction is constant (gating = 1 rccx pair + 2 CX), for class 15 it depends on 3 of 4 free coordinates (154 CX for 128 pairs).
"""
import itertools

import numpy as np

from su2plaq.j1.compress import oracle
from su2plaq.j1.compress.builder import Builder

FAMILY = "F1-flagmux"
PARENT = None

B_, R_, T_, L_ = 0, 1, 2, 3                        # inner links b, r, t, l
CORN = [(L_, B_), (B_, R_), (R_, T_), (T_, L_)]   # corner c joins the links (p, n)
ZERO = 1e-12                                       # structural zero of a Walsh coefficient of the (beta-free) coupling table
SELF_INV = {"x", "h", "cx", "rccx", "cz"}


def sig(s):
    return [(s >> i) & 1 for i in range(4)]


def mv(l, sl):
    """moving bit of link l in a class with s_l (d[l] if s_l = 0, d[8+l] if s_l = 1)."""
    return l + 8 * sl


def bit(x, i):
    return (x >> i) & 1


def walsh(tab):
    w = np.array(tab, dtype=float)
    h = 1
    while h < len(w):
        for i in range(0, len(w), 2 * h):
            a = w[i:i + h].copy()
            c = w[i + h:i + 2 * h].copy()
            w[i:i + h] = a + c
            w[i + h:i + 2 * h] = a - c
        h *= 2
    return w / len(w)


def gray(m):
    return [i ^ (i >> 1) for i in range(1 << m)]


def peephole(ops):
    """cancel adjacent identical self-inverse gates on the same qubits."""
    out, last = [], {}
    for op in ops:
        name, qs, par = op
        idx = [last.get(q) for q in qs]
        if name in SELF_INV and idx[0] is not None and all(i == idx[0] for i in idx):
            j = idx[0]
            o = out[j]
            if o is not None and o[0] == name and o[1] == qs:
                out[j] = None
                for q in qs:
                    k = j - 1
                    while k >= 0 and (out[k] is None or q not in out[k][1]):
                        k -= 1
                    if k >= 0:
                        last[q] = k
                    else:
                        last.pop(q, None)
                continue
        out.append(op)
        for q in qs:
            last[q] = len(out) - 1
    return [o for o in out if o is not None]


class Pool:
    """Clean ancillas: indices taken from the Builder once and reused here (gates are emitted after the peephole pass)."""

    def __init__(self, b):
        self.b, self.free_ = b, []

    def alloc(self):
        if self.free_:
            self.free_.sort()
            return self.free_.pop(0)
        return self.b.alloc(1)[0]

    def free(self, q):
        self.free_.append(q)


class Ctx:
    def __init__(self, spec, b):
        self.spec, self.b = spec, b
        self.ops = []
        self.pool = Pool(b)

    def add(self, name, qs, par=None):
        self.ops.append((name, tuple(qs), par))

    def emit(self):
        for name, qs, par in peephole(self.ops):
            if par is None:
                getattr(self.b, name)(*qs)
            else:
                getattr(self.b, name)(par, *qs)

    def pair_parity(self, s, bits):
        """value of the parity of `bits` on the paired codes of class s (asserted constant)."""
        vals = {sum(bit(x, i) for i in bits) % 2 for a, b, g in oracle.class_pairs(self.spec, s) for x in (a, b)}
        assert len(vals) == 1, (s, bits, vals)
        return vals.pop()

    def and_chain(self, lits, target, rec):
        """target = AND of literals [(qubit, value)] by an rccx chain on clean ancillas; gates go to rec (undone in reverse)."""
        anc, cur = [], None
        neg = [q for q, v in lits if v == 0]
        rec += [("x", (q,), None) for q in neg]
        qs = [q for q, v in lits]
        for i in range(1, len(qs)):
            t = target if i == len(qs) - 1 else self.pool.alloc()
            if t != target:
                anc.append(t)
            rec.append(("rccx", (qs[0] if i == 1 else cur, qs[i], t), None))
            cur = t
        rec += [("x", (q,), None) for q in neg]
        return anc


# ------------------------------------------------------------------------------------------------ literals of the flag tree
def link_lit(l, sl):
    return (8 + l, 0) if sl == 0 else (l, 1)


def level_lits(cx, s, sg, links, corners, rec):
    """Literals of one tree level (ladder basis: x_q' = x_q xor x_l).  Mixed corner: lo_c xor x_p xor x_n = const, formed in lo_c by
    CX from the ladder bits.  A (1,1) corner literal hi_c = 0 merges with the literal d_q = 1 of an adjacent link q (s_q = 1) of the
    same level into hi_c xor d_q = 1."""
    linklits = {q: link_lit(q, sg[q]) for q in links}
    out = []
    for c in corners:
        p, n = CORN[c]
        if sg[p] == 0 and sg[n] == 0:
            lit = (4 + c, 0)
        elif sg[p] == 1 and sg[n] == 1:
            lit = (12 + c, 0)
            for q in CORN[c]:
                if q in linklits and sg[q] == 1:
                    rec.append(("cx", (q, 12 + c), None))
                    lit = (12 + c, 1)
                    del linklits[q]
                    break
        else:
            rec += [("cx", (mv(q, sg[q]), 4 + c), None) for q in (p, n) if q != L_]
            lit = (4 + c, cx.pair_parity(s, (4 + c, mv(p, sg[p]), mv(n, sg[n]))))
        out.append(lit)
    return list(linklits.values()) + out


def mixed_a_lits(cx, s, sg, rec):
    """Level A with s_t != s_l: q1 = the link with s = 1, q0 = the other; d_q1 = 1 and d_{8+q0} = 0 merge into d_q1 xor d_{8+q0} = 1,
    corner 3 becomes lo_3 xor x_t xor x_l xor d_q1 = const."""
    q1 = T_ if sg[2] == 1 else L_
    q0 = L_ if q1 == T_ else T_
    lo = 4 + 3
    rec.append(("cx", (mv(T_, sg[2]), lo), None))
    rec.append(("cx", (q1, lo), None))
    rec.append(("cx", (8 + q0, q1), None))
    return [(q1, 1), (lo, cx.pair_parity(s, (lo, mv(T_, sg[2]), mv(L_, sg[3]), q1)))]


# ------------------------------------------------------------------------------------------------ multiplexor
def kcoords(sg):
    """pair coordinates in the ladder basis: link parities x_b', x_r', x_t' and the lo bits of the (1,1) corners."""
    return [mv(q, sg[q]) for q in (B_, R_, T_)] + [4 + c for c, (p, n) in enumerate(CORN) if sg[p] == 1 and sg[n] == 1]


def class_table(spec, s, sg):
    """coupling g(K) of class s on the pair coordinates (all 2^k patterns occur)."""
    xl = mv(L_, sg[3])
    K = kcoords(sg)
    lad = (mv(B_, sg[0]), mv(R_, sg[1]), mv(T_, sg[2]))

    def kval(x):
        return tuple(bit(x, q) ^ (bit(x, xl) if q in lad else 0) for q in K)

    th = {}
    for x, y, g in oracle.class_pairs(spec, s):
        kx = kval(x)
        assert kx == kval(y) and bit(x, xl) != bit(y, xl) and kx not in th
        th[kx] = g
    assert len(th) == 1 << len(K), (s, len(th))
    return K, th


def plan_gating(th, k):
    """gated coordinates G with values c and the coordinates D of K_R that theta(K_G = c, K_R) depends on; minimises
    CX = 2^k + 6|G| + max(2, 2^|D|), then the number of rotations."""
    best = None
    for gg in range(k + 1):
        for G in itertools.combinations(range(k), gg):
            R = [i for i in range(k) if i not in G]
            for c in itertools.product((0, 1), repeat=gg):
                tab = []
                for m in range(1 << len(R)):
                    v = [0] * k
                    for i, ci in zip(G, c):
                        v[i] = ci
                    for j, i in enumerate(R):
                        v[i] = (m >> j) & 1
                    tab.append(th[tuple(v)])
                D = [j for j in range(len(R)) if any(abs(tab[m] - tab[m ^ (1 << j)]) > ZERO for m in range(1 << len(R)))]
                key = ((1 << k) + 6 * gg + max(2, 1 << len(D)), (1 << k) + (1 << len(D)), gg)
                if best is None or key < best[0]:
                    best = (key, list(G), list(c), R, [R[j] for j in D])
    return best[1:]


def mux(cx, s, sg, f):
    """exp(-i beta g(K) X_pivot) on flagged states (f = 1), identity on f = 0: H, gated Gray-code Rz walk, H."""
    spec = cx.spec
    xl = mv(L_, sg[3])
    K, th = class_table(spec, s, sg)
    k = len(K)
    G, c, R, Dk = plan_gating(th, k)
    order = R + G                    # table bits 0..k-1, bit k = f
    tab = np.zeros(1 << (k + 1))
    for m in range(1 << (k + 1)):
        kk = [0] * k
        k0 = [0] * k
        for pos, idx in enumerate(order):
            kk[idx] = k0[idx] = (m >> pos) & 1
        for idx, ci in zip(G, c):
            kk[idx] ^= ci            # variable a_j = f AND (K_j xor c_j)
            k0[idx] = ci             # f = 0 sees a_j = 0, i.e. K_G = c
        tab[m] = th[tuple(kk)] - (1 - ((m >> k) & 1)) * th[tuple(k0)]
    w = walsh(tab)
    coef = {S: 2.0 * spec.beta * w[S] for S in range(len(w)) if abs(w[S]) > ZERO}
    A = []
    for idx, ci in zip(G, c):
        a = cx.pool.alloc()
        if ci:
            cx.add("x", (K[idx],))
        cx.add("rccx", (f, K[idx], a))
        if ci:
            cx.add("x", (K[idx],))
        A.append(a)
    var = [K[i] for i in R] + A + [f]
    fb = 1 << k
    seq = [0]
    Dpos = [R.index(i) for i in Dk]
    if Dpos:                         # f-terms over D, step out to {top}, Hamiltonian Gray path of the k-cube back to 0
        top = Dpos[-1]
        seq += [fb | sum(1 << Dpos[i] for i in range(len(Dpos)) if (gc >> i) & 1) for gc in gray(len(Dpos))]
        seq.append(1 << top)
        perm = list(range(k))
        perm[top], perm[k - 1] = perm[k - 1], perm[top]
        cube = [sum(1 << perm[i] for i in range(k) if (v >> i) & 1) for v in gray(k)]
        assert cube[-1] == 1 << top
        seq += list(reversed(cube))[1:]
    else:                            # single f-term, then the Gray cycle of the k-cube
        seq += [fb, 0] + gray(k)[1:] + [0]
    cx.add("h", (xl,))
    seen, cur = set(), 0
    for S in seq:
        if S != cur:
            d = S ^ cur
            assert d & (d - 1) == 0
            cx.add("cx", (var[d.bit_length() - 1], xl))
            cur = S
        if S not in seen:
            seen.add(S)
            if S in coef:
                cx.add("rz", (xl,), coef[S])
    assert cur == 0 and set(coef) <= seen
    cx.add("h", (xl,))
    for (idx, ci), a in reversed(list(zip(zip(G, c), A))):
        if ci:
            cx.add("x", (K[idx],))
        cx.add("rccx", (f, K[idx], a))
        if ci:
            cx.add("x", (K[idx],))
        cx.pool.free(a)


# ------------------------------------------------------------------------------------------------ magnetic layer
def emit_ub(cx, classes):
    levels = []                      # stack of (key, recorded gates, ancillas; the last ancilla is the level's AND)

    def push(key, rec, anc):
        cx.ops.extend(rec)
        levels.append((key, rec, anc))

    def pop():
        key, rec, anc = levels.pop()
        cx.ops.extend(reversed(rec))
        for a in reversed(anc):
            cx.pool.free(a)

    for s in classes:
        sg = sig(s)
        keys = [(sg[2], sg[3]), (sg[1], sg[2], sg[3]), s]
        keep = 0
        while keep < len(levels) and levels[keep][0] == keys[keep]:
            keep += 1
        while len(levels) > keep:
            pop()
        xl = mv(L_, sg[3])                                   # pivot: moving bit of link l
        if not levels:                                       # level A (s_t, s_l): ladder t, links l and t, corner 3
            rec = [("cx", (xl, mv(T_, sg[2])), None)]
            lits = mixed_a_lits(cx, s, sg, rec) if sg[2] != sg[3] else level_lits(cx, s, sg, [L_, T_], [3], rec)
            a = cx.pool.alloc()
            push(keys[0], rec, cx.and_chain(lits, a, rec) + [a])
        if len(levels) == 1:                                 # level B (s_r, s_t, s_l): ladder r, link r, corner 2
            rec = [("cx", (xl, mv(R_, sg[1])), None)]
            lits = [(levels[0][2][-1], 1)] + level_lits(cx, s, sg, [R_], [2], rec)
            a = cx.pool.alloc()
            push(keys[1], rec, cx.and_chain(lits, a, rec) + [a])
        rec = [("cx", (xl, mv(B_, sg[0])), None)]            # class level: ladder b, link b, corners 1 and 0
        lits = [(levels[1][2][-1], 1)] + level_lits(cx, s, sg, [B_], [1, 0], rec)
        f = cx.pool.alloc()
        push(keys[2], rec, cx.and_chain(lits, f, rec) + [f])
        mux(cx, s, sg, f)
    while levels:
        pop()


def build(spec) -> Builder:
    b = Builder(spec)
    cx = Ctx(spec, b)
    if spec.kind in ("step", "UE"):                          # j(j+1) = 3/4 d[l] + 5/4 d[8+l] on valid codes
        for l in range(4):
            cx.add("p", (l,), -0.75 * spec.alpha)
            cx.add("p", (8 + l,), -1.25 * spec.alpha)
    if spec.kind in ("step", "UB"):
        emit_ub(cx, list(range(16)))
    elif spec.kind == "class":
        emit_ub(cx, [spec.sigma])
    cx.emit()
    return b
