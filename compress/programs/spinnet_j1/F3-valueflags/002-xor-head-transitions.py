"""SUMMARY: F1-style flag tree (A: links l,t + corner 3 / B: link r + corner 2 / class: link b + corners 1,0, literal merges) and flag-gated Gray-code multiplexor on the pivot, plus XOR head transitions: between consecutive classes the head ancilla t = x AND l of the changed level moves to x AND m with one rccx on the single-bit form l xor m (head literal chosen by lookahead, formed in the old, parent or new frame), and commutation-aware CX/X blocks re-synthesised optimally by bidirectional BFS; every angle = beta x Walsh coefficient of the oracle couplings, U_E fitted to the oracle energies.
DISCOVERY: A flag ancilla t = x AND l moves to t = x AND m with ONE rccx(l xor m, x, t) (literal first control, parent second): the Margolus -1 phase (controls 1,0, target 1) never fires on t = x AND (.) and the i phase stays on t = 1, so it composes with plain rccx uncomputation; with lookahead ordering of the head literal, l xor m is one bit (3 CX instead of 6) at the 4 leaf transitions with s_l = 0 and two bits (5 CX) at the 4 with s_l = 1 and at 2 of 4 B transitions: 1094 -> 1076 CX.
DISCOVERY: The CX/X runs between flag levels (ladder undo/redo, literal forming) commute past rccx controls and can be merged into affine blocks on at most 7 data qubits; optimal re-synthesis by bidirectional BFS saves 6 CX (an A-level transition 8 -> 4 CX), giving 1070 CX; affine (non-coordinate) gating of the multiplexor saves no CX after peephole (class 15: the f-layer terms have a 4:2 bipartite imbalance, so 128 + 8 walk steps are optimal).
DISCOVERY: The flag literal sets are tight in this paradigm: with the F1 A/B regions no literal of any level can be dropped, a single B functional (with re-chosen leaf covers) saves one AND only in block (10,11), every leaf needs 3 affine functionals (2 for the merge classes; 1 only for classes 11, 15 with the full affine hull of the B block) and the 3-literal leaves of classes 0-2, 4-6, 8 have no one-AND (multiplicative complexity 1) form, so further CX savings need a flag that is not an AND of literals."""
import itertools

import numpy as np

from su2plaq.j1.compress import oracle
from su2plaq.j1.compress.builder import Builder

FAMILY = "F3-valueflags"
PARENT = "r01-F3-valueflags-001"

B_, R_, T_, L_ = 0, 1, 2, 3                        # inner links b, r, t, l
CORN = [(L_, B_), (B_, R_), (R_, T_), (T_, L_)]   # corner c joins the links (p, n)
ZERO = 1e-12
SELF_INV = {"x", "h", "cx", "rccx", "cz"}


def sig(s):
    return [(s >> i) & 1 for i in range(4)]


def mv(l, sl):
    return l + 8 * sl


def bit(x, i):
    return (x >> i) & 1


def par(x):
    return bin(x).count("1") & 1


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
        name, qs, par_ = op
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


# ------------------------------------------------------------------------------------------------ affine CX-block re-synthesis
def _lapply(M, c, t):
    M = list(M); M[t] ^= M[c]; return tuple(M)
def min_cx(target, n, maxd=9, cap=300000):
    """target: tuple of n row masks (over n local bits). returns list of (c,t) or None"""
    I = tuple(1 << i for i in range(n))
    if target == I: return []
    gens = [(c, t) for c in range(n) for t in range(n) if c != t]
    fw = {I: []}; bw = {target: []}
    ff, bf = [I], [target]
    for d in range(maxd):
        # expand smaller frontier
        if len(ff) <= len(bf):
            nf = []
            for M in ff:
                for g in gens:
                    N = _lapply(M, *g)
                    if N not in fw:
                        fw[N] = fw[M] + [g]; nf.append(N)
                        if N in bw:
                            return fw[N] + list(reversed(bw[N]))
            ff = nf
        else:
            nb = []
            for M in bf:
                for g in gens:
                    N = _lapply(M, *g)   # CX is self-inverse: M = g * N  -> N = g * M
                    if N not in bw:
                        bw[N] = bw[M] + [g]; nb.append(N)
                        if N in fw:
                            return fw[N] + list(reversed(bw[N]))
            bf = nb
        if len(fw) + len(bw) > cap: return None
    return None


CAP = 300000

def qtype(op, q):
    name, qs = op[0], op[1]
    if name == 'cx':
        return 'Z' if q == qs[0] else 'X'
    if name == 'x':
        return 'X'
    if name in ('rz', 'p', 'z', 's', 'sdg', 't', 'tdg', 'cz'):
        return 'Z'
    if name == 'rccx':
        return 'Z' if q in qs[:2] else 'O'
    return 'O'

def commute(a, b):
    for q in set(a[1]) & set(b[1]):
        ta, tb = qtype(a, q), qtype(b, q)
        if ta == 'O' or tb == 'O' or ta != tb:
            return False
    return True

def optimize(ops, nd=16, maxq=7):
    ops = list(ops)
    inwin = [False] * len(ops)
    open_ = set()
    for n, o in enumerate(ops):
        if o[0] == 'h':
            q = o[1][0]
            if q in open_: open_.discard(q)
            else: open_.add(q)
            continue
        if open_ and o[0] == 'cx' and o[1][1] in open_:
            inwin[n] = True
    out = []
    i = 0
    used = [False] * len(ops)
    total_save = 0
    for i in range(len(ops)):
        if used[i]:
            continue
        o = ops[i]
        if not (o[0] == 'cx' and o[1][0] < nd and o[1][1] < nd) or inwin[i]:
            out.append(o); used[i] = True; continue
        block = [i]; skipped = []
        qs = set(o[1])
        j = i + 1
        while j < len(ops):
            p = ops[j]
            if used[j]:
                j += 1; continue
            isaff = ((p[0] == 'cx' and p[1][0] < nd and p[1][1] < nd) or (p[0] == 'x' and p[1][0] < nd)) and not inwin[j]
            if isaff and all(commute(p, ops[k]) for k in skipped) and len(qs | set(p[1])) <= maxq:
                block.append(j); qs |= set(p[1])
            else:
                skipped.append(j)
                # stop when the skipped gate blocks all block qubits
                if not isaff and not any(commute(p, ops[k]) for k in block) and len(skipped) > 40:
                    break
                if len(skipped) > 60:
                    break
            j += 1
        for k in block: used[k] = True
        bl = [ops[k] for k in block]
        qsl = sorted(qs); loc = {q: n for n, q in enumerate(qsl)}
        M = [1 << n for n in range(len(qsl))]; bvec = 0
        for p in bl:
            if p[0] == 'cx':
                c, t = loc[p[1][0]], loc[p[1][1]]
                M[t] ^= M[c]; bvec ^= ((bvec >> c) & 1) << t
            else:
                bvec ^= 1 << loc[p[1][0]]
        ncx = sum(1 for p in bl if p[0] == 'cx')
        sol = min_cx(tuple(M), len(qsl), cap=CAP) if ncx >= 2 else None
        if sol is not None and len(sol) < ncx:
            total_save += ncx - len(sol)
            new = [('cx', (qsl[c], qsl[t]), None) for c, t in sol]
            new += [('x', (qsl[n],), None) for n in range(len(qsl)) if (bvec >> n) & 1]
            out.extend(new)
        else:
            out.extend(bl)
    return out, total_save


class Pool:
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
        self.rows = [1 << i for i in range(16)]       # data bit i holds parity(rows[i] & x) of the input code x

    def add(self, name, qs, par_=None):
        self.ops.append((name, tuple(qs), par_))
        if name == "cx" and qs[0] < 16 and qs[1] < 16:
            self.rows[qs[1]] ^= self.rows[qs[0]]

    def emit(self):
        ops, _ = optimize(peephole(self.ops))
        for name, qs, p in peephole(ops):
            if p is None:
                getattr(self.b, name)(*qs)
            else:
                getattr(self.b, name)(p, *qs)

    def pair_parity(self, s, bits):
        vals = {sum(bit(x, i) for i in bits) % 2 for a, b, g in oracle.class_pairs(self.spec, s) for x in (a, b)}
        assert len(vals) == 1, (s, bits, vals)
        return vals.pop()

    def express(self, w, rows=None):
        """set of current data bits whose XOR equals the original-coordinate form w (GF(2) solve)."""
        rows = self.rows if rows is None else rows
        piv = {}
        for i in range(16):
            v, comb = rows[i], 1 << i
            for p in sorted(piv, reverse=True):
                if (v >> p) & 1:
                    v ^= piv[p][0]
                    comb ^= piv[p][1]
            if v:
                p = v.bit_length() - 1
                piv[p] = (v, comb)
        comb = 0
        for p in sorted(piv, reverse=True):
            if (w >> p) & 1:
                w ^= piv[p][0]
                comb ^= piv[p][1]
        assert w == 0
        return [i for i in range(16) if (comb >> i) & 1]


# ------------------------------------------------------------------------------------------------ literals (F1 tree with merges)
def link_lit(l, sl):
    return (8 + l, 0) if sl == 0 else (l, 1)


def level_lits(cx, s, sg, links, corners, rec):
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
                    rec.append(("cx", (q, 12 + c)))
                    lit = (12 + c, 1)
                    del linklits[q]
                    break
        else:
            rec += [("cx", (mv(q, sg[q]), 4 + c)) for q in (p, n) if q != L_]
            lit = (4 + c, cx.pair_parity(s, (4 + c, mv(p, sg[p]), mv(n, sg[n]))))
        out.append(lit)
    return list(linklits.values()) + out


def mixed_a_lits(cx, s, sg, rec):
    q1 = T_ if sg[2] == 1 else L_
    q0 = L_ if q1 == T_ else T_
    lo = 4 + 3
    rec.append(("cx", (mv(T_, sg[2]), lo)))
    rec.append(("cx", (q1, lo)))
    rec.append(("cx", (8 + q0, q1)))
    return [(q1, 1), (lo, cx.pair_parity(s, (lo, mv(T_, sg[2]), mv(L_, sg[3]), q1)))]


def level_def(cx, s, lev):
    """(linear ops, literals) of tree level lev (0 = A: links l, t, corner 3; 1 = B: link r, corner 2; 2 = class: link b, corners 1, 0)."""
    sg = sig(s)
    xl = mv(L_, sg[3])
    if lev == 0:
        rec = [("cx", (xl, mv(T_, sg[2])))]
        lits = mixed_a_lits(cx, s, sg, rec) if sg[2] != sg[3] else level_lits(cx, s, sg, [L_, T_], [3], rec)
    elif lev == 1:
        rec = [("cx", (xl, mv(R_, sg[1])))]
        lits = level_lits(cx, s, sg, [R_], [2], rec)
    else:
        rec = [("cx", (xl, mv(B_, sg[0])))]
        lits = level_lits(cx, s, sg, [B_], [1, 0], rec)
    return rec, lits


# ------------------------------------------------------------------------------------------------ multiplexor (F1)
def kcoords(sg):
    return [mv(q, sg[q]) for q in (B_, R_, T_)] + [4 + c for c, (p, n) in enumerate(CORN) if sg[p] == 1 and sg[n] == 1]


def class_table(spec, s, sg):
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
    spec = cx.spec
    xl = mv(L_, sg[3])
    K, th = class_table(spec, s, sg)
    k = len(K)
    G, c, R, Dk = plan_gating(th, k)
    order = R + G
    tab = np.zeros(1 << (k + 1))
    for m in range(1 << (k + 1)):
        kk = [0] * k
        k0 = [0] * k
        for pos, idx in enumerate(order):
            kk[idx] = k0[idx] = (m >> pos) & 1
        for idx, ci in zip(G, c):
            kk[idx] ^= ci
            k0[idx] = ci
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
    if Dpos:
        top = Dpos[-1]
        seq += [fb | sum(1 << Dpos[i] for i in range(len(Dpos)) if (gc >> i) & 1) for gc in gray(len(Dpos))]
        seq.append(1 << top)
        perm = list(range(k))
        perm[top], perm[k - 1] = perm[k - 1], perm[top]
        cube = [sum(1 << perm[i] for i in range(k) if (v >> i) & 1) for v in gray(k)]
        assert cube[-1] == 1 << top
        seq += list(reversed(cube))[1:]
    else:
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


# ------------------------------------------------------------------------------------------------ affine-gated multiplexor
def _pc(x):
    return bin(x).count("1")


def _tour_len(t):
    return sum(_pc(t[i] ^ t[(i + 1) % len(t)]) for i in range(len(t)))


def _or_opt(t):
    n = len(t)
    improved = True
    while improved:
        improved = False
        base = _tour_len(t)
        for L in (1, 2, 3):
            for i in range(1, n - L + 1):
                seg = t[i:i + L]
                rest = t[:i] + t[i + L:]
                for j in range(len(rest)):
                    for sg_ in (seg, seg[::-1]):
                        cand = rest[:j + 1] + sg_ + rest[j + 1:]
                        if _tour_len(cand) < base:
                            t = cand
                            improved = True
                            break
                    if improved:
                        break
                if improved:
                    break
            if improved:
                break
    return t


def _rref(k, g):
    out = []
    for piv in itertools.combinations(range(k), g):
        nonp = [j for j in range(k) if j not in piv]
        for bits in itertools.product(range(1 << len(nonp)), repeat=g):
            rows = [(1 << p) | sum(1 << nonp[i] for i in range(len(nonp)) if (b >> i) & 1) for p, b in zip(piv, bits)]
            out.append((list(piv), rows))
    return out


def affine_plan(th, k, maxg=1):
    """gating by affine functionals of the pair coordinates: rows (RREF, pivots), constants c; returns the cheapest
    (cost, piv, rows, c, R, terms, tour) with the exact walk length of a closed tour through all Walsh terms."""
    tab = [th[tuple((m >> i) & 1 for i in range(k))] for m in range(1 << k)]
    best = None
    for g in range(0, min(k, maxg) + 1):
        for piv, rows in _rref(k, g):
            R = [j for j in range(k) if j not in piv]
            form = sum(2 * (_pc(r) - 1) for r in rows)
            for c in range(1 << g):
                def kof(mR, a):
                    Kv = sum(((mR >> i) & 1) << R[i] for i in range(len(R)))
                    for i, (p, r) in enumerate(zip(piv, rows)):
                        Kv |= (((a >> i) & 1) ^ ((c >> i) & 1) ^ par(Kv & r & ~(1 << p))) << p
                    return Kv
                nb = k + 1
                full = np.zeros(1 << nb)
                for m in range(1 << nb):
                    mR, a, fb = m & ((1 << len(R)) - 1), (m >> len(R)) & ((1 << g) - 1), (m >> k) & 1
                    full[m] = tab[kof(mR, a)] - (1 - fb) * tab[kof(mR, 0)]
                w = walsh(full)
                terms = [S for S in range(1 << nb) if abs(w[S]) > ZERO]
                lb = len(terms) + 6 * g + form
                if best is not None and lb >= best[0]:
                    continue
                cube = [S for S in terms if not (S >> k) & 1]
                fterms = [S for S in terms if (S >> k) & 1]
                t = [v for v in gray(k)]
                assert set(cube) <= set(t)
                for z in fterms:
                    bi, bc = None, None
                    for i in range(len(t)):
                        u, v = t[i], t[(i + 1) % len(t)]
                        cc = _pc(u ^ z) + _pc(z ^ v) - _pc(u ^ v)
                        if bc is None or cc < bc:
                            bi, bc = i, cc
                    t.insert(bi + 1, z)
                t = _or_opt(t)
                i0 = t.index(0)
                t = t[i0:] + t[:i0]
                cost = _tour_len(t) + 6 * g + form
                if best is None or cost < best[0]:
                    best = (cost, piv, rows, c, R, {S: w[S] for S in terms}, t)
    return best


def mux_affine(cx, s, sg, f, plan):
    spec = cx.spec
    xl = mv(L_, sg[3])
    K, th = class_table(spec, s, sg)
    k = len(K)
    cost, piv, rows, c, R, terms, tour = plan
    g = len(rows)
    A = []
    for i, (p, r) in enumerate(zip(piv, rows)):
        for j in range(k):
            if j != p and (r >> j) & 1:
                cx.add("cx", (K[j], K[p]))
        a = cx.pool.alloc()
        _and(cx, f, (K[p], 1 ^ ((c >> i) & 1)), a)
        for j in reversed(range(k)):
            if j != p and (r >> j) & 1:
                cx.add("cx", (K[j], K[p]))
        A.append(a)
    var = [K[i] for i in R] + A + [f]
    cx.add("h", (xl,))
    cur = 0
    seen = set()
    for S in tour[1:] + [0]:
        d = S ^ cur
        for i in range(len(var)):
            if (d >> i) & 1:
                cx.add("cx", (var[i], xl))
        cur = S
        if S not in seen:
            seen.add(S)
            if S in terms and S != 0:
                cx.add("rz", (xl,), 2.0 * spec.beta * terms[S])
    if 0 in terms:
        cx.add("rz", (xl,), 2.0 * spec.beta * terms[0])
    assert cur == 0 and set(terms) <= seen | {0}
    cx.add("h", (xl,))
    for i in reversed(range(g)):
        p, r = piv[i], rows[i]
        for j in range(k):
            if j != p and (r >> j) & 1:
                cx.add("cx", (K[j], K[p]))
        _and(cx, f, (K[p], 1 ^ ((c >> i) & 1)), A[i])
        for j in reversed(range(k)):
            if j != p and (r >> j) & 1:
                cx.add("cx", (K[j], K[p]))
        cx.pool.free(A[i])


def mux_best(cx, s, sg, f):
    K, th = class_table(cx.spec, s, sg)
    k = len(K)
    G, c, R, Dk = plan_gating(th, k)
    f1cost = (1 << k) + 6 * len(G) + max(2, 1 << len(Dk))
    if k <= 5:
        plan = affine_plan(th, k)
        if (plan[0], len(plan[5])) < (f1cost, (1 << k) + (1 << len(Dk)) + 1):
            return mux_affine(cx, s, sg, f, plan)
    return mux(cx, s, sg, f)


# ------------------------------------------------------------------------------------------------ flag tree with XOR transitions
def sim_rows(rows, lin):
    r = list(rows)
    for name, qs in lin:
        assert name == "cx"
        r[qs[1]] ^= r[qs[0]]
    return r


class Level:
    def __init__(self, key, lin, chain, forms, anc, top):
        self.key, self.lin, self.chain, self.forms, self.anc, self.top = key, lin, chain, forms, anc, top


def _and(cx, x, lit, t):
    """t ^= x AND lit (x an ancilla or a literal (q, v)); rccx(lit, x, t): its -1 phase sits on lit=1, x=0, t=1, which never
    occurs on t = x AND (.), so a head ancilla can be moved between literals with one rccx (XOR transition)."""
    neg = [l[0] for l in (x, lit) if isinstance(l, tuple) and l[1] == 0]
    for q in neg:
        cx.add("x", (q,))
    qx = x[0] if isinstance(x, tuple) else x
    cx.add("rccx", (lit[0], qx, t))
    for q in neg:
        cx.add("x", (q,))


def _frames(rows, path):
    out = [list(rows)]
    for op in path:
        out.append(sim_rows(out[-1], [op]))
    return out


def xor_cost(cx, fo, fn, rows):
    w = fo[0] ^ fn[0]
    if w == 0:
        return 99, []
    bits = cx.express(w, rows)
    return 3 + 2 * (len(bits) - 1), bits


class Tree:
    def __init__(self, cx):
        self.cx = cx
        self.levels = []

    def parent(self):
        return self.levels[-1].chain[-1][2] if self.levels else None

    def _chain(self, head, lits, t0=None):
        cx = self.cx
        chain, anc = [], []
        cur = head
        for i, y in enumerate(lits):
            t = t0 if (i == 0 and t0 is not None) else cx.pool.alloc()
            if not (i == 0 and t0 is not None):
                _and(cx, cur, y, t)
            chain.append((cur, y, t))
            anc.append(t)
            cur = t
        return chain, anc

    def best_head(self, lits, forms, rows_here, lin, nxt, top):
        """order of the literals so that the head pairs cheaply with a literal of the next level `nxt` = (lin2, lits2)."""
        n = len(lits)
        if nxt is None:
            return list(range(n))
        lin2, lits2 = nxt
        frames = _frames(rows_here, list(reversed(lin)) + list(lin2))
        rows_new = frames[-1]
        forms2 = [(rows_new[q], v) for q, v in lits2]
        best = None
        if not top:
            for i in range(n):
                for j in range(len(lits2)):
                    for rows in frames:
                        c, _ = xor_cost(self.cx, forms[i], forms2[j], rows)
                        if best is None or c < best[0]:
                            best = (c, [i] + [m for m in range(n) if m != i])
        else:
            for i0 in range(n):
                if forms[i0] not in forms2:
                    continue
                for i1 in range(n):
                    if i1 == i0:
                        continue
                    for j in range(len(lits2)):
                        if forms2[j] == forms[i0]:
                            continue
                        for rows in frames:
                            if len(self.cx.express(forms[i0][0], rows)) != 1:
                                continue
                            c, _ = xor_cost(self.cx, forms[i1], forms2[j], rows)
                            if best is None or c < best[0]:
                                best = (c, [i0, i1] + [m for m in range(n) if m not in (i0, i1)])
        return list(range(n)) if best is None else best[1]

    def push(self, key, lin, lits, nxt=None):
        cx = self.cx
        top = not self.levels
        for op in lin:
            cx.add(*op)
        forms = [(cx.rows[q], v) for q, v in lits]
        order = self.best_head(lits, forms, list(cx.rows), lin, nxt, top)
        lits = [lits[m] for m in order]
        forms = [forms[m] for m in order]
        if top:
            chain, anc = self._chain(lits[0], lits[1:])
        else:
            chain, anc = self._chain(self.parent_of_new(), lits)
        self.levels.append(Level(key, lin, chain, forms, anc, top))

    def parent_of_new(self):
        return self.levels[-1].chain[-1][2]

    def pop(self):
        cx = self.cx
        lv = self.levels.pop()
        for (x, y, t) in reversed(lv.chain):
            _and(cx, x, y, t)
        for a in lv.anc:
            cx.pool.free(a)
        for op in reversed(lv.lin):
            cx.add(*op)

    def transition(self, key, lin, lits, nxt=None):
        """replace the top level by a new one with the same parent; the head ancilla moves with one rccx on the XOR of the old
        and new head literals (formed at the cheapest point of the CX path between the two frames) when that beats recomputing."""
        cx = self.cx
        old = self.levels[-1]
        path = list(reversed(old.lin)) + list(lin)
        frames = _frames(list(cx.rows), path)
        rows_new = frames[-1]
        forms_new = [(rows_new[q], v) for q, v in lits]
        ends = (0, len(old.lin), len(path))
        best = None
        if not old.top:
            fo = old.forms[0]
            for j in range(len(lits)):
                for pos, rows in enumerate(frames):
                    c, bits = xor_cost(cx, fo, forms_new[j], rows)
                    c = c + (0.5 if pos not in ends else 0)
                    if best is None or c < best[0]:
                        best = (c, pos, j, bits, None)
        else:
            fx, fo = old.forms[0], old.forms[1]
            for i in range(len(lits)):
                if forms_new[i] != fx:
                    continue
                for j in range(len(lits)):
                    if j == i:
                        continue
                    for pos, rows in enumerate(frames):
                        xb = cx.express(fx[0], rows)
                        if len(xb) != 1:
                            continue
                        c, bits = xor_cost(cx, fo, forms_new[j], rows)
                        c = c + (0.5 if pos not in ends else 0)
                        if best is None or c < best[0]:
                            best = (c, pos, j, bits, (i, xb[0]))
        if best is None or best[0] >= 6:
            self.pop()
            self.push(key, lin, lits, nxt)
            return
        c, pos, j, bits, topi = best
        for (x, y, t) in reversed(old.chain[1:]):
            _and(cx, x, y, t)
        for (x, y, t) in old.chain[1:]:
            cx.pool.free(t)
        t0 = old.chain[0][2]
        fo = old.forms[0] if not old.top else old.forms[1]
        fn = forms_new[j]
        for op in path[:pos]:
            cx.add(*op)
        xnew = (topi[1], forms_new[topi[0]][1]) if old.top else old.chain[0][0]
        cval = fo[1] ^ fn[1]
        q = bits[0]
        for b2 in bits[1:]:
            cx.add("cx", (b2, q))
        _and(cx, xnew, (q, 1 ^ cval), t0)
        for b2 in reversed(bits[1:]):
            cx.add("cx", (b2, q))
        for op in path[pos:]:
            cx.add(*op)
        assert cx.rows == rows_new
        if old.top:
            i = topi[0]
            xq = cx.express(forms_new[i][0])
            assert len(xq) == 1
            order = [i, j] + [m for m in range(len(lits)) if m not in (i, j)]
        else:
            order = [j] + [m for m in range(len(lits)) if m != j]
        lits = [lits[m] for m in order]
        forms = [forms_new[m] for m in order]
        self.levels.pop()
        if old.top:
            chain, anc = self._chain(lits[0], lits[1:], t0=t0)
        else:
            chain, anc = self._chain(xnew, lits, t0=t0)
        self.levels.append(Level(key, lin, chain, forms, anc, old.top))


def emit_ub(cx, classes):
    tree = Tree(cx)

    def ldef(s, lev):
        sg = sig(s)
        keys = [(sg[2], sg[3]), (sg[1], sg[2], sg[3]), s]
        lin, lits = level_def(cx, s, lev)
        return keys, (lin, lits)

    for idx, s in enumerate(classes):
        sg = sig(s)
        keys = [(sg[2], sg[3]), (sg[1], sg[2], sg[3]), s]
        keep = 0
        while keep < len(tree.levels) and tree.levels[keep].key == keys[keep]:
            keep += 1
        while len(tree.levels) > keep + 1:
            tree.pop()
        for lev in range(keep, 3):
            _, (lin, lits) = ldef(s, lev)
            nxt = None
            for s2 in classes[idx + 1:]:
                k2, d2 = ldef(s2, lev)
                if k2[lev] != keys[lev]:
                    if k2[:lev] == keys[:lev]:
                        nxt = d2
                    break
            if len(tree.levels) == lev + 1:
                tree.transition(keys[lev], lin, lits, nxt)
            else:
                tree.push(keys[lev], lin, lits, nxt)
        mux_best(cx, s, sg, tree.parent())
    while tree.levels:
        tree.pop()


def electric(cx):
    """U_E = exp(-i alpha E): E = sum_l j_l (j_l + 1) is linear in the link bits on the valid codes; weights fitted to the oracle."""
    spec = cx.spec
    codes = [int(c) for c in oracle.codes(spec)]
    E = np.asarray(oracle.electric_energies(spec), float)
    qs = list(range(4)) + list(range(8, 12))
    A = np.array([[1.0] + [float(bit(c, q)) for q in qs] for c in codes])
    w, *_ = np.linalg.lstsq(A, E, rcond=None)
    if np.abs(A @ w - E).max() > 1e-12:
        raise ValueError("electric energy is not linear in the link bits")
    for q, wq in zip(qs, w[1:]):
        if abs(wq) > 1e-15:
            cx.add("p", (q,), -float(spec.alpha) * float(wq))


def build(spec) -> Builder:
    b = Builder(spec)
    cx = Ctx(spec, b)
    if spec.kind in ("step", "UE"):
        electric(cx)
    if spec.kind in ("step", "UB"):
        emit_ub(cx, list(range(16)))
    elif spec.kind == "class":
        emit_ub(cx, [int(spec.sigma)])
    cx.emit()
    return b
