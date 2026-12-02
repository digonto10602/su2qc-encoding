"""SUMMARY: parent's flag tree and gated Gray-code multiplexor, but every relative-phase AND is emitted as H T CX(o) T+ CX(m) T CX(o) T+ H with the longer-lived input as outer control o and a commutation-aware cancellation pass merges the uncompute/recompute pairs at class boundaries (flag f under an unchanged B, B under an unchanged A, gating AND on a K coordinate untouched between classes: 4 CX instead of 6); gating plans by a DP over a dry-run of touched qubits with fewer rotations as tie-break; a once-computed AND of the pure corner literals lo0 = lo1 = 0 shared by classes 0 and 4; U_E coefficients fitted from oracle.electric_energies.
DISCOVERY: two relative-phase Toffolis on the same target t with the same outer control o, separated only by gates touching neither, collapse to H T CX(o,t) T+ CX(m,t) CX(m',t) T CX(o,t) T+ H (4 CX, 4 T instead of 6 CX, 8 T), i.e. t ^= o AND (m xor m'); so recomputing a flag node at a class boundary costs 4 CX whenever its outer input is unchanged, which pays for 8 f-boundaries, 4 B-boundaries and 11 gating boundaries here (1094 -> 1052 CX, T_fixed 632 -> 484).
DISCOVERY: the parent's flag tree is near-minimal in AND count: a branch-and-bound over all GF(2) forms constant on the class unions (A: 4 classes, B: 2, leaf: 1) gives 59 ANDs against 61, and even with every form constant on the 2-class hull an even class still needs 3 leaf forms (odd classes 2; classes 11 and 15 one), so further CX must come from merging rather than from fewer literals.
DISCOVERY: an AND of pure corner literals (lo_c = 0 at a (0,0) corner, hi_c = 0 at a (1,1) corner) is invariant under every class move because corner bits never move, so it can be computed once for the whole step and shared by non-adjacent classes; and the class-15 coupling is C(n_o) 2^(n_oJ) (2/3)^((n_J - n_oJ)/2) with n_o = #(o_c = 1) in {0, 2, 4}, n_J = #(J_c = 1), n_oJ = #(both), 19 distinct values.
"""
import itertools
from collections import defaultdict

import numpy as np

from su2plaq.j1.compress import oracle
from su2plaq.j1.compress.builder import Builder

FAMILY = "F1-flagmux"
PARENT = "r01-F1-flagmux-001"

B_, R_, T_, L_ = 0, 1, 2, 3                        # inner links b, r, t, l
CORN = [(L_, B_), (B_, R_), (R_, T_), (T_, L_)]   # corner c joins the links (p, n)
ZERO = 1e-12


def sig(s):
    return [(s >> i) & 1 for i in range(4)]


def mv(l, sl):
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


# ------------------------------------------------------------------------------------------------ peephole (commutation-aware cancellation)
DIAG1 = {"t", "tdg", "s", "sdg", "z", "rz", "p"}
INV = {("h", "h"), ("x", "x"), ("z", "z"), ("cx", "cx"), ("cz", "cz"), ("t", "tdg"), ("tdg", "t"), ("s", "sdg"), ("sdg", "s")}
MERGE = {("t", "t"): "s", ("tdg", "tdg"): "sdg", ("s", "s"): "z", ("sdg", "sdg"): "z"}


def is_diag(op):
    return op[0] in DIAG1 or op[0] == "cz"


def commute(g, p):
    if not set(g[1]) & set(p[1]):
        return True
    if is_diag(g) and is_diag(p):
        return True
    for a, b in ((g, p), (p, g)):
        if a[0] == "cx":
            c, t = a[1]
            if b[0] == "cx":
                return c != b[1][1] and t != b[1][0]
            if b[0] in DIAG1:
                return b[1][0] != t
            if b[0] == "x":
                return b[1][0] != c
            if b[0] == "cz":
                return t not in b[1]
            return False
    if g[0] == "x" and p[0] == "x":
        return True
    return False


def combine(g, p):
    if g[1] != p[1] and not (g[0] == "cz" and p[0] == "cz" and set(g[1]) == set(p[1])):
        return None
    if (p[0], g[0]) in INV:
        return "cancel"
    if (p[0], g[0]) in MERGE:
        return (MERGE[(p[0], g[0])], p[1], None)
    if p[0] == g[0] and p[0] in ("rz", "p"):
        return (p[0], p[1], p[2] + g[2])
    return None


def peephole_pass(ops):
    out, perq, changed = [], defaultdict(list), False
    for g in ops:
        qs = g[1]
        ptr = {q: len(perq[q]) - 1 for q in qs}
        done = False
        while True:
            best = -1
            for q in qs:
                i = ptr[q]
                lst = perq[q]
                while i >= 0 and out[lst[i]] is None:
                    i -= 1
                ptr[q] = i
                if i >= 0 and lst[i] > best:
                    best = lst[i]
            if best < 0:
                break
            p = out[best]
            for q in qs:
                if ptr[q] >= 0 and perq[q][ptr[q]] == best:
                    ptr[q] -= 1
            r = combine(g, p)
            if r is not None:
                out[best] = None if r == "cancel" else r
                changed = done = True
                break
            if not commute(g, p):
                break
        if not done:
            out.append(g)
            for q in qs:
                perq[q].append(len(out) - 1)
    return [o for o in out if o is not None], changed


def peephole(ops):
    changed = True
    while changed:
        ops, changed = peephole_pass(ops)
    return ops


INVNAME = {"t": "tdg", "tdg": "t", "s": "sdg", "sdg": "s"}


def inverse_seq(seq):
    out = []
    for name, qs, par in reversed(seq):
        if name in ("rz", "p"):
            out.append((name, qs, -par))
        else:
            out.append((INVNAME.get(name, name), qs, par))
    return out


# ------------------------------------------------------------------------------------------------ context
class Ctx:
    def __init__(self, spec, b):
        self.spec, self.b = spec, b
        self.ops = []
        self.free_ = []
        self.slots = {}

    def alloc(self):
        if self.free_:
            self.free_.sort()
            return self.free_.pop(0)
        return self.b.alloc(1)[0]

    def free(self, q):
        self.free_.append(q)

    def slot(self, key):
        """a fixed ancilla per role (same qubit for every value of the role, so that consecutive AND pairs merge)."""
        if key not in self.slots:
            self.slots[key] = self.b.alloc(1)[0]
        return self.slots[key]

    def add(self, name, qs, par=None, rec=None):
        (self.ops if rec is None else rec).append((name, tuple(qs), par))

    def AND(self, m, o, t, cm=0, co=0, rec=None):
        """t ^= (parity(m) xor cm) AND (o xor co), relative-phase Toffoli: H T CX(o) T+ CX(m) T CX(o) T+ H; a negated control is an
        X on the target after its CX.  Self-inverse; two such gates on the same target with the same outer control o merge (4 CX)."""
        ms = m if isinstance(m, (list, tuple)) else [m]
        r = self.ops if rec is None else rec
        r += [("h", (t,), None), ("t", (t,), None), ("cx", (o, t), None)]
        if co:
            r.append(("x", (t,), None))
        r.append(("tdg", (t,), None))
        r += [("cx", (q, t), None) for q in ms]
        if cm:
            r.append(("x", (t,), None))
        r += [("t", (t,), None), ("cx", (o, t), None)]
        if co:
            r.append(("x", (t,), None))
        r += [("tdg", (t,), None), ("h", (t,), None)]

    def emit(self):
        for name, qs, par in peephole(self.ops):
            if par is None:
                getattr(self.b, name)(*qs)
            else:
                getattr(self.b, name)(par, *qs)

    def pair_parity(self, s, bits):
        vals = {sum(bit(x, i) for i in bits) % 2 for a, b, g in oracle.class_pairs(self.spec, s) for x in (a, b)}
        assert len(vals) == 1, (s, bits, vals)
        return vals.pop()

    def and_lits(self, lits, rec, temps):
        """AND of literals [(qubit, value)] -> (qubit, negation) usable as a control; single literal is returned as is."""
        if len(lits) == 1:
            q, v = lits[0]
            return q, 1 - v
        q0, v0 = lits[0]
        cur, ccur = q0, 1 - v0
        for q, v in lits[1:]:
            t = self.alloc()
            temps.append(t)
            self.AND(cur, q, t, cm=ccur, co=1 - v, rec=rec)
            cur, ccur = t, 0
        return cur, ccur


# ------------------------------------------------------------------------------------------------ literals (as in the parent)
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
    q1 = T_ if sg[2] == 1 else L_
    q0 = L_ if q1 == T_ else T_
    lo = 4 + 3
    rec.append(("cx", (mv(T_, sg[2]), lo), None))
    rec.append(("cx", (q1, lo), None))
    rec.append(("cx", (8 + q0, q1), None))
    return [(q1, 1), (lo, cx.pair_parity(s, (lo, mv(T_, sg[2]), mv(L_, sg[3]), q1)))]


# ------------------------------------------------------------------------------------------------ multiplexor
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


def plan_walsh(th, k, G, c, R):
    """Walsh spectrum of the angle table over (K_R, a_G, f): theta(K) for f = 1 (a_j = K_j xor c_j), 0 for f = 0 (a = 0, K_G = c)."""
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
    return walsh(tab)


def gating_plans(th, k, slack=16):
    """all (cost, G, c, R, D) with cost = 2^k + 6|G| + max(2, 2^|D|) within `slack` of the best: G gated coordinates with values c, D the
    coordinates of K_R that theta(K_G = c, K_R) depends on."""
    out = []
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
                cost = (1 << k) + 6 * gg + max(2, 1 << len(D))
                out.append((cost, list(G), list(c), R, [R[j] for j in D]))
    best = min(o[0] for o in out)
    out = [o for o in out if o[0] <= best + slack]
    return [((cost, int(np.sum(np.abs(plan_walsh(th, k, G, c, R)) > ZERO))), G, c, R, D) for cost, G, c, R, D in out]


def choose_plans(spec, classes, touched):
    """DP over the class sequence: a gated coordinate that stays untouched until the next class gating the same qubit lets the two
    relative-phase ANDs on its ancilla merge (2 CX less)."""
    cand = {}
    for s in classes:
        sg = sig(s)
        K, th = class_table(spec, s, sg)
        cand[s] = (K, gating_plans(th, len(K)))
    states = {frozenset(): ((0, 0), [])}
    for i, s in enumerate(classes):
        K, plans = cand[s]
        new = {}
        for st, (tot, path) in states.items():
            for pi, (cost, G, c, R, D) in enumerate(plans):
                gq = {K[j] for j in G}
                val = (tot[0] + cost[0] - 2 * len(gq & st), tot[1] + cost[1])
                nxt = st | gq
                if i + 1 < len(classes) and classes[i + 1] == s + 1:
                    nxt = frozenset(q for q in nxt if q not in touched[s])
                else:
                    nxt = frozenset()
                if nxt not in new or val < new[nxt][0]:
                    new[nxt] = (val, path + [pi])
        states = new
    tot, path = min(states.values(), key=lambda v: v[0])
    return {s: cand[s][1][pi][1:] for s, pi in zip(classes, path)}


def mux(cx, s, sg, f, plan):
    spec = cx.spec
    xl = mv(L_, sg[3])
    K, th = class_table(spec, s, sg)
    k = len(K)
    G, c, R, Dk = plan
    w = plan_walsh(th, k, G, c, R)
    coef = {S: 2.0 * spec.beta * w[S] for S in range(len(w)) if abs(w[S]) > ZERO}
    A = []
    for idx, ci in zip(G, c):
        a = cx.slot(("gate", K[idx]))
        cx.AND(f, K[idx], a, co=ci)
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
        cx.AND(f, K[idx], a, co=ci)


# ------------------------------------------------------------------------------------------------ magnetic layer
def touched_between(spec, classes):
    """dry run of the flag tree with a marker instead of each multiplexor: the data qubits changed between consecutive markers (CX
    targets and single-qubit gates); a gated coordinate outside this set keeps its value, so its two gating ANDs merge."""
    from su2plaq.j1.compress.builder import Builder as _B
    dry = Ctx(spec, _B(spec))
    emit_ub(dry, classes, plans={s: None for s in classes})
    out, cur, s0 = {}, set(), None
    for op in dry.ops:
        if op[0] == "mark":
            if s0 is not None:
                out[s0] = cur
            s0, cur = op[2], set()
        elif op[0] == "cx":
            cur.add(op[1][1])
        else:
            cur.update(op[1])
    out[s0] = cur
    return out


def emit_ub(cx, classes, plans=None):
    levels = []                      # stack of (key, recorded gates, temps)

    def push(key, rec, temps):
        cx.ops.extend(rec)
        levels.append((key, rec, temps))

    def pop():
        key, rec, temps = levels.pop()
        cx.ops.extend(inverse_seq(rec))
        for a in reversed(temps):
            cx.free(a)

    nodeq = [cx.slot(("node", i)) for i in range(3)]
    if plans is None:
        plans = choose_plans(cx.spec, classes, touched_between(cx.spec, classes))
    # forever nodes: ANDs of pure corner literals (corner bits never move) shared by two or more classes, computed once
    uses = defaultdict(int)
    for s in classes:
        sg = sig(s)
        rec = []
        uses[pure_key(level_lits(cx, s, sg, [B_], [1, 0], rec), rec)] += 1
    forever = {}
    for pk, n in uses.items():
        if pk is not None and n >= 2:
            forever[pk] = cx.slot(("forever", pk))
            (q0, v0), (q1, v1) = pk
            cx.AND(q0, q1, forever[pk], cm=1 - v0, co=1 - v1)
    for s in classes:
        sg = sig(s)
        keys = [(sg[2], sg[3]), (sg[1], sg[2], sg[3]), s]
        keep = 0
        while keep < len(levels) and levels[keep][0] == keys[keep]:
            keep += 1
        while len(levels) > keep:
            pop()
        xl = mv(L_, sg[3])
        if not levels:                                       # level A
            rec = [("cx", (xl, mv(T_, sg[2])), None)]
            lits = mixed_a_lits(cx, s, sg, rec) if sg[2] != sg[3] else level_lits(cx, s, sg, [L_, T_], [3], rec)
            temps = []
            u, cu = cx.and_lits(lits[:-1], rec, temps)
            q, v = lits[-1]
            cx.AND(u, q, nodeq[0], cm=cu, co=1 - v, rec=rec)
            push(keys[0], rec, temps)
        if len(levels) == 1:                                 # level B
            rec = [("cx", (xl, mv(R_, sg[1])), None)]
            lits = level_lits(cx, s, sg, [R_], [2], rec)
            temps = []
            u, cu = cx.and_lits(lits, rec, temps)
            cx.AND(u, nodeq[0], nodeq[1], cm=cu, rec=rec)
            push(keys[1], rec, temps)
        rec = [("cx", (xl, mv(B_, sg[0])), None)]            # class level
        lits = level_lits(cx, s, sg, [B_], [1, 0], rec)
        pk = pure_key(lits, rec)
        if pk in forever:
            lits = [l for l in lits if l not in pk] + [(forever[pk], 1)]
        temps = []
        u, cu = cx.and_lits(lits, rec, temps)
        cx.AND(u, nodeq[1], nodeq[2], cm=cu, rec=rec)
        push(keys[2], rec, temps)
        if plans[s] is None:
            cx.ops.append(("mark", (), s))
        else:
            mux(cx, s, sg, nodeq[2], plans[s])
    while levels:
        pop()
    for pk, q in forever.items():
        (q0, v0), (q1, v1) = pk
        cx.AND(q0, q1, q, cm=1 - v0, co=1 - v1)


def pure_key(lits, rec):
    """the pair of pure corner literals (raw corner bits, untouched by the level's CX) of a class level, or None."""
    touched = {qs[1] for name, qs, par in rec if name == "cx"}
    pure = tuple(sorted(l for l in lits if (4 <= l[0] < 8 or 12 <= l[0] < 16) and l[0] not in touched))
    return pure if len(pure) == 2 else None


def electric_coeffs(spec):
    """E = sum_l (c_lo d[l] + c_hi d[8+l]) fitted exactly on the valid codes from oracle.electric_energies."""
    E = np.asarray(oracle.electric_energies(spec), dtype=float)
    C = oracle.codes(spec)
    cols = list(range(4)) + list(range(8, 12))
    X = np.array([[bit(int(c), i) for i in cols] + [1] for c in C], dtype=float)
    co = np.linalg.lstsq(X, E, rcond=None)[0]
    assert np.abs(X @ co - E).max() < 1e-12
    return dict(zip(cols, co[:-1]))


def build(spec) -> Builder:
    b = Builder(spec)
    cx = Ctx(spec, b)
    if spec.kind in ("step", "UE"):
        for q, c in electric_coeffs(spec).items():
            cx.add("p", (q,), -c * spec.alpha)
    if spec.kind in ("step", "UB"):
        emit_ub(cx, list(range(16)))
    elif spec.kind == "class":
        emit_ub(cx, [spec.sigma])
    cx.emit()
    return b
