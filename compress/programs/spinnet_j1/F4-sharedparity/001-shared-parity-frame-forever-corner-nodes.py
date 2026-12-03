"""SUMMARY: shared-parity datapath: one step-long data frame whose pivot is h_b = d[0] xor d[8] (= [j_b = 1/2], flipped by every move of every class) for all 16 classes, rows u_l = h_l xor h_b and the corner bits invariant under every move, link-literal rows d[8+l] / d[l] changed only when s_l toggles; corner literals written in invariant form (lo_c = 0, hi_c = 0, lo_c xor h_p xor h_n = 1 for both mixed types), so the AND of the two link-b corner literals is a forever node computed once and shared by non-adjacent classes (lo.lo: 0,4; lo.mu: 2,6; mu.lo: 8,12; mu.mu: 1,5,10,14) and the class flag is B AND L_b AND K (classes 0,1,4,5: B AND K with L_b in the walk index); A/B literal tree with XOR merges, region-masked index walks and merged relative-phase AND lowering adapted from F2-expreg-003; frame tweaks, stages, literal orders by coordinate descent, walk supports annealed; U_E fitted from oracle.electric_energies.
DISCOVERY: h_l = d[l] xor d[8+l] = [j_l = 1/2] flips under every move of every class (each class moves one bit of every link), so the corner bits and the parities h_l xor h_l' span an 11-dimensional register invariant for the whole step and o_c = h_p xor h_n is a pair coordinate of every class; on the class region the mixed-corner literal is lo_c xor h_p xor h_n = 1 for both mixed types, so all 12 corner literals are global invariants and a step-long frame with pivot h_b differs between classes only in the literal rows of the toggled links: frame CX 143 -> 108 (pre-merge) against F2-expreg-003.
DISCOVERY: flag cost against the AND-of-literals tree: ANDs of invariant corner literals commute with every class move, so the c0.c1 products (7 distinct over 16 classes) live across non-adjacent classes; 4 such nodes replace the three-literal X level of 10 classes and the flag needs 47 chain + 4 node AND pairs (51 pairs, 322 CX pre-merge with the node CX) instead of 58 (348); fewer than 2 X-level ANDs per class is blocked: a kept-alive L_b AND K node flips on exactly the K = 1 pairs of each opposite-s_b class, so keeping it needs a pivot-controlled AND (>= 6 CX) per intermediate class, more than recomputing it, and an XOR-updated single flag needs the same ANDs.
DISCOVERY: in the shared frame the coordinate descent moves link b's literal into the walk index for classes 0,1,4,5 (flag = B AND K; the K-node switch 0->1 and 4->5 merges at 4 CX), turns the class-14/15 row of link l into d[11] xor h_b (cheaper class-15 index and teardown) and finds 47 merged CX (F2-expreg-003: 28); stage + walk (528 CX pre-merge) is now the largest block, the flag tree (322) second.
"""
import itertools

import numpy as np

from su2plaq.j1.compress import oracle
from su2plaq.j1.compress.builder import Builder

FAMILY = "F4-sharedparity"
PARENT = None

CORNERS = ((3, 0), (0, 1), (1, 2), (2, 3))      # corner c joins inner links (p, n); links 0..3 = b, r, t, l
NREG = 32
MAXQ = 62
ZERO = 1e-12
# per class: X-level mode (K: link literal + forever corner node, M: XOR-merged literals), the multiplexor stage, an X
# literal moved into the walk index; found offline by coordinate descent on the total CX (then rotations) of the step
XMODE = ['K', 'K', 'K', 'M', 'K', 'K', 'K', 'M', 'K', 'M', 'K', 'M', 'K', 'M', 'K', 'M']
STAGE = ['gmux', 'gmux', 'gmux', 'gmux', 'gmux', 'gmux', 'gmux', 'pair2', 'gmux', 'gmux', 'gmux', 'pair2', 'gmux_lin', 'pair2', 'pair2', 'c15']
DROP = {0: 0, 1: 0, 4: 0, 5: 0}
# frame-row adjustments of the class frame (row q ^= row of src), forever node first in the X chain, gating plan rank,
# gated stages through the generic index walk, chain literal orders: found offline by coordinate descent
ADJ = {3: ((5, 1),), 4: ((1, 8),), 6: ((6, 1),), 7: ((3, 1),), 9: ((4, 3),), 10: ((1, 3),), 12: ((7, 3),), 14: ((11, 3), (9, 1)), 15: ((11, 3), (9, 1), (2, 9), (8, 11))}
XKFIRST = set()
GATE = {}
GIDX = set()
LITORDER = {7: (0, 0, 1), 3: (0, 0, 1)}
# walk orders (Walsh masks over the stage index) of the index stages, found offline by greedy light-term support selection
# and a 2-opt tour; the angles on them are solved at build time from the oracle couplings (checked exact, else re-searched)
WALKS = {0: [0, 8, 24, 16, 17, 21, 20, 6, 7, 3, 2], 1: [0, 16, 17, 19, 18, 26, 27, 25, 24, 8, 12, 13, 15, 14, 6, 7, 5, 4], 3: [0, 1, 5, 4, 6, 2, 10, 26, 24, 28, 20, 21, 17, 16, 18, 22, 30, 14, 12, 8], 4: [0, 1, 3, 2, 6, 4, 5, 7, 15, 11, 9, 13, 12, 14, 10, 8, 24, 16], 5: [0, 1, 3, 2, 6, 7, 5, 4, 20, 16, 24, 8], 6: [0, 1, 5, 4, 6, 2, 10, 26, 24, 28, 20, 21, 17, 16, 18, 22, 30, 14, 12, 8], 7: [0, 8, 10, 26, 18, 2, 34, 42, 40, 41, 33, 49, 48, 50, 58, 56, 60, 52, 36, 44, 12, 4, 20, 28, 24, 25, 17, 1], 9: [0, 1, 5, 4, 6, 2, 10, 26, 24, 28, 20, 21, 17, 16, 18, 22, 30, 14, 12, 8], 11: [0, 8, 10, 26, 18, 2, 34, 42, 40, 41, 33, 49, 48, 50, 58, 56, 60, 52, 36, 44, 12, 4, 20, 28, 24, 25, 17, 1], 13: [0, 8, 10, 26, 18, 2, 34, 42, 40, 41, 33, 49, 48, 50, 58, 56, 60, 52, 36, 44, 12, 4, 20, 28, 24, 25, 17, 1], 14: [0, 8, 10, 26, 18, 2, 34, 42, 40, 41, 33, 49, 48, 50, 58, 56, 60, 52, 36, 44, 12, 4, 20, 28, 24, 25, 17, 1], 15: [0, 16, 80, 81, 17, 1, 33, 32, 34, 38, 36, 20, 22, 18, 82, 66, 2, 10, 26, 24, 25, 9, 73, 65, 321, 257, 256, 320, 64, 72, 8]}


# ----------------------------------------------------------------------------------------------- generator with emulator
class Gen:
    """records gates and emulates the classical ones (x, cx, rccx) on all 650 valid codes: frames, flags, index tables and
    ancilla cleanliness are checked at build time; the pivot walk (h, cx onto the pivot, rz) is recorded raw."""
    def __init__(self, spec):
        self.spec = spec
        self.codes = np.asarray(oracle.codes(spec), dtype=np.int64)
        n = len(self.codes)
        self.vals = np.zeros((n, MAXQ), dtype=np.uint8)
        for q in range(16):
            self.vals[:, q] = (self.codes >> q) & 1
        self.frame = [1 << q for q in range(16)]
        self.ops = []
        self.recs = []
        self.free = list(range(NREG, MAXQ))
        self.peak = NREG
        self.groups = {}
        self.group_order = []
        self.extra_raw = []
        self.litforms = []
        self.ntag = 0

    def alloc(self):
        q = min(self.free)
        self.free.remove(q)
        self.peak = max(self.peak, q + 1)
        return q

    def release(self, q):
        assert not self.vals[:, q].any(), f"ancilla {q} dirty"
        self.free.append(q)

    def andg(self, a, na, b, nb, t):
        """t ^= (a xor na) AND (b xor nb), a relative-phase Toffoli with a tag shared by its compute and uncompute."""
        self.ntag += 1
        self.g("rccx", (a, b, t), (self.ntag, na, nb))

    def g(self, name, qs, params=()):
        if name == "rccx" and len(params) == 0:
            self.ntag += 1
            params = (self.ntag, 0, 0)
        op = (name, tuple(float(p) for p in params), tuple(int(q) for q in qs))
        self.ops.append(op)
        for r in self.recs:
            r.append(op)
        v = self.vals
        if name == "x":
            v[:, qs[0]] ^= 1
        elif name == "cx":
            c, t = qs
            v[:, t] ^= v[:, c]
            if t < 16:
                assert c < 16
                self.frame[t] ^= self.frame[c]
        elif name == "rccx":
            assert qs[2] >= 16
            v[:, qs[2]] ^= (v[:, qs[0]] ^ int(params[1])) & (v[:, qs[1]] ^ int(params[2]))
        else:
            raise ValueError(name)

    def raw(self, name, qs, params=()):
        self.ops.append((name, tuple(float(p) for p in params), tuple(int(q) for q in qs)))

    def start(self):
        self.recs.append([])

    def stop(self):
        return self.recs.pop()

    def undo(self, rec):
        for name, params, qs in reversed(rec):
            self.g(name, qs, params)

    def and_into(self, lits):
        """AND of literals (qubit, required value) into a fresh ancilla by an rccx chain; returns (result, temps)."""
        lits = list(lits)
        assert len(lits) >= 2
        cur = None
        temps = []
        for i in range(1, len(lits)):
            a = lits[0] if cur is None else (cur, 1)
            bq = lits[i]
            t = self.alloc()
            self.andg(a[0], 1 - a[1], bq[0], 1 - bq[1], t)
            if cur is not None:
                temps.append(cur)
            cur = t
        return cur, temps

    def and_pair(self, a, lit):
        """rccx of ancilla a (value 1) and literal (q, val) into a fresh ancilla."""
        t = self.alloc()
        q, val = lit
        self.andg(a, 0, q, 1 - val, t)
        return t

    def set_frame(self, target):
        """CX network taking the current data frame (16 row forms) to `target` (best of greedy / randomised greedy on the
        transition matrix, its inverse and transposes; a beam search offline finds no shorter transition)."""
        inv = _gf2_inv(list(self.frame))
        A = [_gf2_vecmat(t, inv) for t in target]
        if A == [1 << q for q in range(16)]:
            return
        seq = _synth_best(A)
        for c, t in seq:
            self.g("cx", (c, t))
        assert self.frame == list(target), "frame synthesis failed"


def _gf2_inv(rows):
    n = len(rows)
    a = list(rows)
    inv = [1 << i for i in range(n)]
    for col in range(n):
        piv = next(r for r in range(col, n) if (a[r] >> col) & 1)
        a[col], a[piv] = a[piv], a[col]
        inv[col], inv[piv] = inv[piv], inv[col]
        for r in range(n):
            if r != col and (a[r] >> col) & 1:
                a[r] ^= a[col]
                inv[r] ^= inv[col]
    return inv


def _gf2_vecmat(t, inv):
    """coefficients of the form t over the current frame rows."""
    out = 0
    for i in range(16):
        if (t >> i) & 1:
            out ^= inv[i]
    return out


def _synth_rand(A, rng, temp):
    """randomised greedy row reduction (A[i] ^= A[j] on rows that differ from the identity), Gauss-Jordan completion."""
    A = list(A)
    n = len(A)
    seq = []
    while True:
        act = [i for i in range(n) if A[i] != 1 << i]
        if not act:
            return [(j, i) for (i, j) in reversed(seq)]
        cands = []
        for i in act:
            wi = bin(A[i]).count("1")
            for j in range(n):
                if i != j:
                    d = bin(A[i] ^ A[j]).count("1") - wi
                    if d < 0 or (d == 0 and rng.random() < temp):
                        cands.append((d, i, j))
        if not cands:
            break
        cands.sort(key=lambda x: x[0])
        best = cands[0][0]
        pool = [c for c in cands if c[0] == best]
        if rng.random() < temp and len(cands) > len(pool):
            pool = cands[:len(pool) + 2]
        _, i, j = pool[int(rng.integers(len(pool)))]
        A[i] ^= A[j]
        seq.append((i, j))
        if len(seq) > 60:
            break
    for col in range(n):
        if not (A[col] >> col) & 1:
            j = next(r for r in range(col + 1, n) if (A[r] >> col) & 1)
            A[col] ^= A[j]
            seq.append((col, j))
        for r in range(n):
            if r != col and (A[r] >> col) & 1:
                A[r] ^= A[col]
                seq.append((r, col))
    assert A == [1 << i for i in range(n)]
    return [(j, i) for (i, j) in reversed(seq)]


def _transpose(A):
    n = len(A)
    return [sum(((A[j] >> i) & 1) << j for j in range(n)) for i in range(n)]


def _apply_seq(seq, n):
    """matrix of the CX list (c, t) [t ^= c] as new_row_i = sum_j A[i]_j old_row_j."""
    A = [1 << i for i in range(n)]
    for c, t in seq:
        A[t] ^= A[c]
    return A


def _synth_best(A, tries=300, seed=1):
    """best of greedy / randomised greedy on A, A^-1, A^T, A^-T (a circuit for A^-1 reversed realises A; a circuit for
    A^T with control and target exchanged and reversed realises A)."""
    n = len(A)
    Ainv = _gf2_inv(A)
    variants = [(A, lambda s: s), (Ainv, lambda s: list(reversed(s))),
                (_transpose(A), lambda s: [(t, c) for c, t in reversed(s)]),
                (_transpose(Ainv), lambda s: [(t, c) for c, t in s])]
    best = None
    rng = np.random.default_rng(seed)
    for M, conv in variants:
        cands = [_synth(M)] + [_synth_rand(M, rng, 0.0 if k < 10 else 0.2) for k in range(tries // 4)]
        for s in cands:
            s2 = conv(s)
            if best is None or len(s2) < len(best):
                if _apply_seq(s2, n) == list(A):
                    best = s2
    return best


def _synth(A):
    """CX list (c, t) [t ^= c] realising the linear map with new_row_i = sum_j A[i]_j old_row_j (greedy, then Gauss-Jordan)."""
    A = list(A)
    n = len(A)
    ident = [1 << i for i in range(n)]
    seq = []
    while A != ident:
        best = None
        for i in range(n):
            if A[i] == ident[i]:
                continue
            wi = bin(A[i]).count("1")
            for j in range(n):
                if i != j:
                    d = bin(A[i] ^ A[j]).count("1") - wi
                    if best is None or d < best[0]:
                        best = (d, i, j)
        if best[0] >= 0:
            break
        _, i, j = best
        A[i] ^= A[j]
        seq.append((i, j))
    if A != ident:
        for col in range(n):
            if not (A[col] >> col) & 1:
                j = next(r for r in range(col + 1, n) if (A[r] >> col) & 1)
                A[col] ^= A[j]
                seq.append((col, j))
            for r in range(n):
                if r != col and (A[r] >> col) & 1:
                    A[r] ^= A[col]
                    seq.append((r, col))
        assert A == ident
    return [(j, i) for (i, j) in reversed(seq)]


# ----------------------------------------------------------------------------------------------- class geometry
def mask_q(sig, l):
    """moving bit of link l in the class with spins sig."""
    return l + 8 * sig[l]


def corner_type(sig, c):
    p, n = CORNERS[c]
    return (sig[p], sig[n])


def _equiv(frame, F, litforms):
    """cheapest form equal to F on flagged codes: F xor (sum of literal forms); returns (cost, coef, pol, form)."""
    inv = _gf2_inv(frame)
    best = None
    n = len(litforms)
    for S in range(1 << n):
        G_ = F
        pol = 0
        for i in range(n):
            if (S >> i) & 1:
                G_ ^= litforms[i][0]
                pol ^= litforms[i][1]
        coef = _gf2_vecmat(G_, inv)
        c = bin(coef).count("1")
        if best is None or c < best[0]:
            best = (c, coef, pol, G_)
    return best


def materialize(G, F, pinned):
    """(qubit, pol): a data qubit whose value equals form F xor pol on every flagged code (F modulo the class literals),
    CX-accumulating into a non-pinned member if needed (recorded by the caller and undone)."""
    c, coef, pol, F2 = _equiv(G.frame, F, G.litforms)
    T = [q for q in range(16) if (coef >> q) & 1]
    if len(T) == 1:
        pinned.add(T[0])
        return T[0], pol
    cand = [q for q in T if q not in pinned]
    assert cand, "materialize: all members pinned"
    q = cand[0]
    for t in T:
        if t != q:
            G.g("cx", (t, q))
    assert G.frame[q] == F2
    pinned.add(q)
    return q, pol


def xor_into(G, q, form):
    """qubit q ^= form (a GF(2) form over the raw data bits) by CX from the current frame rows."""
    if form == 0:
        return
    coef = _gf2_vecmat(form, _gf2_inv(G.frame))
    assert not (coef >> q) & 1, "xor_into: form needs the target itself"
    for t in range(16):
        if (coef >> t) & 1:
            G.g("cx", (t, q))


def oforms(sig):
    """orientation forms o_c = m_p xor m_n of the four corners (pair invariant)."""
    m = [1 << mask_q(sig, l) for l in range(4)]
    return [m[p] ^ m[n] for p, n in CORNERS]


def corner_kinds(sig):
    ty = [corner_type(sig, c) for c in range(4)]
    mixed = [c for c in range(4) if ty[c][0] != ty[c][1]]
    c11 = [c for c in range(4) if ty[c] == (1, 1)]
    c00 = [c for c in range(4) if ty[c] == (0, 0)]
    return mixed, c11, c00


PIV = 0


def class_K(sig, P=None):
    """pair coordinates in the shared-parity frame: u_1, u_2, u_3 (link-spin parities relative to link b) and Jlo of the
    (1,1) corners."""
    return [1, 2, 3] + [4 + c for c in range(4) if corner_type(sig, c) == (1, 1)]


def h_row(l):
    """h_l = [j_l = 1/2] = d[l] xor d[8+l] on valid codes: flips under every class move (one bit of every link moves)."""
    return (1 << l) | (1 << (8 + l))


def pframe(sig):
    """shared-parity frame of class sig: q0 = h_b (pivot, flips on every pair), q1..q3 = u_l = h_l xor h_b (invariant under
    every move of every class), corner bits raw (invariant forever), q(8+l) = the link literal row d[8+l] (s_l = 0) or d[l]
    (s_l = 1), invariant in the class; consecutive classes differ only in the literal rows of the toggled links."""
    F = [1 << q for q in range(16)]
    F[0] = h_row(0)
    for l in (1, 2, 3):
        F[l] = h_row(l) ^ h_row(0)
    for l in range(4):
        F[8 + l] = (1 << (8 + l)) if sig[l] == 0 else (1 << l)
    return F


def orow(c):
    """frame rows (qubits) whose XOR is the invariant orientation form h_p xor h_n of corner c."""
    return [y for y in CORNERS[c] if y != 0]


def corner_desc(sig, c):
    t = corner_type(sig, c)
    return (c, "lo" if t == (0, 0) else ("hi" if t == (1, 1) else "mu"))


def raw_litforms(sig):
    """the 8 class literals as raw GF(2) forms with their required values (corner literals in invariant form:
    lo_c = 0, hi_c = 0, lo_c xor h_p xor h_n = 1)."""
    out = []
    for l in range(4):
        out.append(((1 << (8 + l)), 0) if sig[l] == 0 else ((1 << l), 1))
    for c in range(4):
        c_, kind = corner_desc(sig, c)
        if kind == "lo":
            out.append((1 << (4 + c), 0))
        elif kind == "hi":
            out.append((1 << (12 + c), 0))
        else:
            p, n = CORNERS[c]
            out.append(((1 << (4 + c)) ^ h_row(p) ^ h_row(n), 1))
    return out


def plan_P(sig, s):
    """class frame (shared-parity frame + literal rows) and the flag literals per level; X level either the link literal
    plus a forever corner node (mode K) or XOR-merged literals (mode M)."""
    F = pframe(sig)
    F0 = list(F)
    b, r, t, l = range(4)

    def link(y):
        return (8 + y, sig[y])

    def corner(c):
        ty = corner_type(sig, c)
        if ty == (0, 0):
            return (4 + c, 0)
        if ty == (1, 1):
            return (12 + c, 0)
        for y in orow(c):
            F[4 + c] ^= F0[y]
        return (4 + c, 1)
    A = [link(l), link(t), corner(3)]
    if sig[t] == 1 and sig[l] == 1:
        F[15] ^= F[11]
        A = [link(t), (15, 1)]
    elif sig[t] != sig[l]:
        (q0, v0), (q1, v1), (q2, v2) = A
        r1 = F[q1]
        F[q1] ^= F[q0]
        F[q2] ^= r1
        A = [(q1, v0 ^ v1), (q2, v1 ^ v2)]
    B = [link(r), corner(2)]
    if sig[r] == 1 and sig[t] == 1:
        F[14] ^= F[9]
        B = [(14, 1)]
    kal = None
    if XMODE[s] == "K":
        X = [link(b)]
        kal = (corner_desc(sig, 0), corner_desc(sig, 1))
    else:
        if sig[b] == 1 and sig[r] == 1:
            F[13] ^= F[8]
            X = [corner(0), (13, 1)]
        elif sig[b] == 1 and sig[l] == 1:
            F[12] ^= F[8]
            X = [corner(1), (12, 1)]
        else:
            X = [link(b), corner(0), corner(1)]
    return F, A, B, X, kal


# ----------------------------------------------------------------------------------------------- walks
def _popc(x):
    return bin(x).count("1")


def _walsh(tab):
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


def _gray(m):
    return [i ^ (i >> 1) for i in range(1 << m)]


def walk(G, p, idx, order, w):
    """H, parity walk over the masks `order` (CX from the index qubits onto the pivot, Rz where the angle is non-zero), H."""
    G.raw("h", (p,))
    cur = 0
    for S, ang in zip(order, w):
        d = S ^ cur
        for i in range(len(idx)):
            if (d >> i) & 1:
                G.raw("cx", (idx[i], p))
        cur = S
        if ang != 0.0:
            G.raw("rz", (p,), (ang,))
    for i in range(len(idx)):
        if (cur >> i) & 1:
            G.raw("cx", (idx[i], p))
    G.raw("h", (p,))


# ---- gated Gray multiplexor (F1 idea): a_j = f AND (K_j xor c_j); unflagged codes see K_G = c
def plan_gating(th, k, pick=0):
    """gating plan of the gated multiplexor: the `pick`-th cheapest (CX, rotations) plan (pick > 0 trades a little CX for a
    gating coordinate whose AND merges with the neighbouring class)."""
    allp = []
    for gg in range(k + 1):
        for Gs in itertools.combinations(range(k), gg):
            R = [i for i in range(k) if i not in Gs]
            for c in itertools.product((0, 1), repeat=gg):
                tab = []
                for m in range(1 << len(R)):
                    v = [0] * k
                    for i, ci in zip(Gs, c):
                        v[i] = ci
                    for j, i in enumerate(R):
                        v[i] = (m >> j) & 1
                    tab.append(th[tuple(v)])
                D = [j for j in range(len(R)) if any(abs(tab[m] - tab[m ^ (1 << j)]) > ZERO for m in range(1 << len(R)))]
                key = ((1 << k) + 6 * gg + max(2, 1 << len(D)), (1 << k) + (1 << len(D)), gg, tuple(Gs), tuple(c))
                allp.append((key, list(Gs), list(c), R, [R[j] for j in D]))
    allp.sort(key=lambda x: x[0])
    return allp[min(pick, len(allp) - 1)][1:]


def coupling_table(G, s, p, K):
    """beta-free coupling of class s on the pair-coordinate patterns (all 2^k occur; pairs differ only on the pivot)."""
    pos = {int(c): i for i, c in enumerate(G.codes)}
    th = {}
    for a, b, v in oracle.class_pairs(G.spec, s):
        ia, ib = pos[a], pos[b]
        diff = np.nonzero(G.vals[ia, :NREG] != G.vals[ib, :NREG])[0]
        assert list(diff) == [p], (s, diff)
        ka = tuple(int(G.vals[ia, q]) for q in K)
        assert ka not in th
        th[ka] = float(v)
    assert len(th) == 1 << len(K), (s, len(th))
    return th


def _gated_tab(th, k, plan):
    Gs, c, R, Dk = plan
    order = R + Gs
    tab = np.zeros(1 << (k + 1))
    for m in range(1 << (k + 1)):
        kk = [0] * k
        k0 = [0] * k
        for pos_, i in enumerate(order):
            kk[i] = k0[i] = (m >> pos_) & 1
        for i, ci in zip(Gs, c):
            kk[i] ^= ci
            k0[i] = ci
        tab[m] = th[tuple(kk)] - (1 - ((m >> k) & 1)) * th[tuple(k0)]
    return tab


def _gated_emit(G, f, p, K, k, plan, tab, beta, pre=None):
    Gs, c, R, Dk = plan
    w = _walsh(tab)
    coef = {S: 2.0 * beta * w[S] for S in range(len(w)) if abs(w[S]) > ZERO}
    G.start()
    if pre is not None:
        G.g("cx", (K[pre[0]], K[pre[1]]))
    A = []
    for i, ci in zip(Gs, c):
        a = G.alloc()
        G.andg(f, 0, K[i], ci, a)
        A.append(a)
    rec = G.stop()
    var = [K[i] for i in R] + A + [f]
    fb = 1 << k
    seq = [0]
    Dpos = [R.index(i) for i in Dk]
    if Dpos:                         # f-terms over D, step out to {top}, Hamiltonian Gray path of the k-cube back to 0
        top = Dpos[-1]
        seq += [fb | sum(1 << Dpos[i] for i in range(len(Dpos)) if (gc >> i) & 1) for gc in _gray(len(Dpos))]
        seq.append(1 << top)
        perm = list(range(k))
        perm[top], perm[k - 1] = perm[k - 1], perm[top]
        cube = [sum(1 << perm[i] for i in range(k) if (v >> i) & 1) for v in _gray(k)]
        assert cube[-1] == 1 << top
        seq += list(reversed(cube))[1:]
    else:                            # single f-term, then the Gray cycle of the k-cube
        seq += [fb, 0] + _gray(k)[1:] + [0]
    G.raw("h", (p,))
    seen, cur = set(), 0
    for S in seq:
        if S != cur:
            d = S ^ cur
            assert d & (d - 1) == 0
            G.raw("cx", (var[d.bit_length() - 1], p))
            cur = S
        if S not in seen:
            seen.add(S)
            if S in coef:
                G.raw("rz", (p,), (coef[S],))
    assert cur == 0 and set(coef) <= seen
    G.raw("h", (p,))
    G.undo(rec)
    for a in reversed(A):
        G.release(a)


def stage_gmux(G, s, sig, f, beta, P):
    """gated Gray multiplexor on the pair coordinates (exp(-i beta g X_p) on flagged codes, identity elsewhere)."""
    if G.extra_raw or s in GIDX:
        return stage_gmux_index(G, s, sig, f, beta, P)
    p = PIV
    K = class_K(sig, P)
    k = len(K)
    th = coupling_table(G, s, p, K)
    plan = plan_gating(th, k, GATE.get(s, 0))
    _gated_emit(G, f, p, K, k, plan, _gated_tab(th, k, plan), beta)


def stage_gmux_lin(G, s, sig, f, beta, P):
    """gated multiplexor after an optional CX inside the pair coordinates (a linear change of the gated basis)."""
    if G.extra_raw:
        return stage_gmux_index(G, s, sig, f, beta, P)
    p = PIV
    K = class_K(sig, P)
    k = len(K)
    th0 = coupling_table(G, s, p, K)
    best = None
    for pre in [None] + [(i, j) for i in range(k) for j in range(k) if i != j]:
        th = th0
        if pre is not None:
            th = {}
            for key, v in th0.items():
                kk = list(key)
                kk[pre[1]] ^= kk[pre[0]]
                th[tuple(kk)] = v
        plan = plan_gating(th, k)
        tab = _gated_tab(th, k, plan)
        nrot = int(np.sum(np.abs(_walsh(tab)) > ZERO))
        cx = (1 << k) + 6 * len(plan[0]) + max(2, 1 << len(plan[3])) + (0 if pre is None else 2)
        if best is None or (cx, nrot) < best[0]:
            best = ((cx, nrot), pre, plan, tab)
    _, pre, plan, tab = best
    _gated_emit(G, f, p, K, k, plan, tab, beta, pre)


# ---- index stages: index bits (flag-masked region bits + raw coordinates), table from the emulator, sparse Walsh support
def find_support(points, values, nbits, tol=1e-10):
    """greedy light-first Walsh support reproducing `values` on `points` exactly, then pruned."""
    y = np.array(values, dtype=float)
    cands = sorted(range(1 << nbits), key=lambda S: (_popc(S), S))
    sel = []
    M = np.zeros((len(points), 0))
    rank = 0
    for S in cands:
        col = np.array([(-1.0) ** _popc(int(x) & S) for x in points])
        M2 = np.column_stack([M, col])
        r2 = np.linalg.matrix_rank(M2, tol=1e-9)
        if r2 > rank:
            M, rank, sel = M2, r2, sel + [S]
            w, *_ = np.linalg.lstsq(M, y, rcond=None)
            if np.abs(M @ w - y).max() < tol:
                break
    changed = True
    while changed:
        changed = False
        for i in sorted(range(len(sel)), key=lambda i: -_popc(sel[i])):
            Mt = np.delete(M, i, axis=1)
            w, *_ = np.linalg.lstsq(Mt, y, rcond=None)
            if np.abs(Mt @ w - y).max() < tol:
                sel = sel[:i] + sel[i + 1:]
                M = Mt
                changed = True
                break
    return sel


def _walk_cost(order):
    cur, c = 0, 0
    for S in order:
        c += _popc(cur ^ S)
        cur = S
    return c + _popc(cur)


def order_walk(sel):
    """nearest-neighbour tour from 0 through the support, improved by 2-opt (CX = Hamming steps)."""
    rest = [S for S in sel if S != 0]
    order = [0] if 0 in sel else []
    cur = 0
    while rest:
        nxt = min(rest, key=lambda S: (_popc(S ^ cur), S))
        order.append(nxt)
        rest.remove(nxt)
        cur = nxt
    best = _walk_cost(order)
    improved = True
    while improved:
        improved = False
        for i in range(len(order)):
            for j in range(i + 2, len(order) + 1):
                t = order[:i] + order[i:j][::-1] + order[j:]
                c = _walk_cost(t)
                if c < best:
                    order, best, improved = t, c, True
    return order


def index_table(G, s, p, idx):
    """index pattern -> beta-free coupling on every valid code (0 off the class); asserts that the index determines it."""
    pos = {int(c): k for k, c in enumerate(G.codes)}
    need = np.zeros(len(G.codes))
    for a, b, v in oracle.class_pairs(G.spec, s):
        need[pos[a]] = need[pos[b]] = v
        diff = np.nonzero(G.vals[pos[a], :NREG] != G.vals[pos[b], :NREG])[0]
        assert list(diff) == [p], (s, a, b, diff)
    pats = np.zeros(len(G.codes), dtype=np.int64)
    for i, q in enumerate(idx):
        pats |= G.vals[:, q].astype(np.int64) << i
    table = {}
    for k in range(len(G.codes)):
        P_ = int(pats[k])
        if P_ in table:
            assert abs(table[P_] - need[k]) < 1e-12, ("index does not determine the coupling", s, P_)
        else:
            table[P_] = need[k]
    return table


def index_walk(G, s, p, idx, beta):
    table = index_table(G, s, p, idx)
    pts = sorted(table)
    y = np.array([table[x] for x in pts])
    order = WALKS.get(s)
    w1 = None
    if order is not None and max(order) < (1 << len(idx)):
        A = np.array([[(-1.0) ** _popc(x & S) for S in order] for x in pts])
        w1, *_ = np.linalg.lstsq(A, y, rcond=None)
        if np.abs(A @ w1 - y).max() > 1e-11:
            w1 = None
    if w1 is None:
        order = order_walk(find_support(pts, list(y), len(idx)))
        A = np.array([[(-1.0) ** _popc(x & S) for S in order] for x in pts])
        w1, *_ = np.linalg.lstsq(A, y, rcond=None)
    assert np.abs(A @ w1 - y).max() < 1e-11
    G.walks[s] = list(order)
    w = [2.0 * beta * x if abs(x) > 1e-9 else 0.0 for x in w1]       # skeleton fixed by the beta-free table
    walk(G, p, idx, order, w)


def stage_gmux_index(G, s, sig, f, beta, P):
    """gated index (F1 gating plan) plus the dropped literal's qubit, generic sparse support."""
    p = PIV
    K = class_K(sig, P)
    th = coupling_table(G, s, p, K)
    Gs, c, R, Dk = plan_gating(th, len(K), GATE.get(s, 0))
    G.start()
    A = []
    for i, ci in zip(Gs, c):
        a = G.alloc()
        G.andg(f, 0, K[i], ci, a)
        A.append(a)
    rec = G.stop()
    index_walk(G, s, p, [K[i] for i in R] + A + [f] + list(G.extra_raw), beta)
    G.undo(rec)
    for a in reversed(A):
        G.release(a)


def _index_stage(recipe):
    def stage(G, s, sig, f, beta, P):
        p = PIV
        G.start()
        idx, anc = recipe(G, s, sig, f, P)
        rec = G.stop()
        index_walk(G, s, p, idx + list(G.extra_raw), beta)
        G.undo(rec)
        for q in sorted(set(anc), reverse=True):
            G.release(q)
    return stage


def recipe_pair1(G, s, sig, f, P):
    """16-pair classes ((1,1) corner c*, mixed corners d1, d2): masked fv = f AND [o_d1 = o_d2]; raw o_c*, o_d1, Jlo_c*."""
    o = oforms(sig)
    mixed, c11, c00 = corner_kinds(sig)
    cs = c11[0]
    d1, d2 = mixed
    pin = {PIV, 4 + cs}
    qv, pv = materialize(G, o[d1] ^ o[d2], pin)
    fv = G.and_pair(f, (qv, pv))
    qc, pc = materialize(G, o[cs], pin)
    qd, pd = materialize(G, o[d1], pin)
    return [f, fv, qc, qd, 4 + cs], [fv]


def recipe_pair2(G, s, sig, f, P):
    """32-pair classes (adjacent (1,1) corners c1, c2; mixed d, d'): masked fv = f AND [o_c1 = o_c2], e = fv AND
    [o_c1 = o_d] (all orientations equal); raw o_c1, Jlo_c1, Jlo_c2."""
    o = oforms(sig)
    mixed, c11, c00 = corner_kinds(sig)
    c1, c2 = c11
    d = mixed[0]
    pin = {PIV, 4 + c1, 4 + c2}
    qv, pv = materialize(G, o[c1] ^ o[c2], pin)
    fv = G.and_pair(f, (qv, pv))
    qe, pe = materialize(G, o[c1] ^ o[d], pin)
    e = G.and_pair(fv, (qe, pe))
    qc, pc = materialize(G, o[c1], pin)
    return [f, fv, e, qc, 4 + c1, 4 + c2], [fv, e]


def recipe_c15(G, s, sig, f, P):
    """class 15: e' = f AND [all o equal] (masked), o0 raw, popcount(J) = (parity, bit 1, bit 2) and of popcount(J xor o)
    bit 1 and the two pair carries, both counts raw and in place on the corner lo bits."""
    o = oforms(sig)
    pin = {PIV}
    qu, pu = materialize(G, o[0] ^ o[1], pin)
    qw, pw = materialize(G, o[1] ^ o[2], pin)
    q0, p0 = materialize(G, o[0], pin)
    e, et = G.and_into([(f, 1), (qu, pu), (qw, pw)])
    anc = et + [e]
    x = [4, 5, 6, 7]
    c01, c23, w, z = G.alloc(), G.alloc(), G.alloc(), G.alloc()
    anc += [c01, c23, w, z]
    G.g("rccx", (x[0], x[1], c01))
    G.g("cx", (x[0], x[1]))
    G.g("rccx", (x[2], x[3], c23))
    G.g("cx", (x[2], x[3]))
    G.g("rccx", (x[1], x[3], w))
    G.g("cx", (x[1], x[3]))                    # x3 = parity of J
    G.g("cx", (c01, w))
    G.g("cx", (c23, w))                        # w = bit 1 of popcount(J)
    G.g("rccx", (c01, c23, z))                 # z = bit 2
    # y_c = J_c xor o_c in place: x0 -> y0, x1 -> y0 ^ y1, x2 -> y2; x3 keeps the parity (= parity of y)
    J = [1 << (4 + c) for c in range(4)]
    xor_into(G, x[0], (J[0] ^ o[0]) ^ G.frame[x[0]])
    xor_into(G, x[1], (J[0] ^ J[1] ^ o[0] ^ o[1]) ^ G.frame[x[1]])
    xor_into(G, x[2], (J[2] ^ o[2]) ^ G.frame[x[2]])
    d01, d23, w2 = G.alloc(), G.alloc(), G.alloc()
    anc += [d01, d23, w2]
    G.andg(x[0], 0, x[1], 1, d01)              # y0 y1 = x0 and not(x1)
    G.g("cx", (x[1], x[3]))                    # x3 = y2 ^ y3
    G.g("rccx", (x[1], x[3], w2))
    G.andg(x[2], 0, x[3], 1, d23)              # y2 y3 = x2 and not(y2 ^ y3)
    G.g("cx", (x[1], x[3]))
    G.g("cx", (d01, w2))
    G.g("cx", (d23, w2))                       # w2 = bit 1 of popcount(y)
    return [f, e, q0, x[3], w, z, w2, d01, d23], anc


def recipe_mix8(G, s, sig, f, P):
    """8-pair classes with two mixed corners d1, d2 and two (0,0) corners: masked fv = f AND [o_d1 = o_d2] (outside it the
    coupling is constant); raw o_d1 and o_c of a (0,0) corner."""
    o = oforms(sig)
    mixed, c11, c00 = corner_kinds(sig)
    d1, d2 = mixed
    pin = {PIV}
    qv, pv = materialize(G, o[d1] ^ o[d2], pin)
    fv = G.and_pair(f, (qv, pv))
    qd, pd = materialize(G, o[d1], pin)
    qc, pc = materialize(G, o[c00[0]], pin)
    return [f, fv, qd, qc], [fv]


def recipe_uni8(G, s, sig, f, P):
    """8-pair classes with four corners of one type: masked fv = f AND [o_0 = o_1]; raw o_0, o_2."""
    o = oforms(sig)
    pin = {PIV}
    qv, pv = materialize(G, o[0] ^ o[1], pin)
    fv = G.and_pair(f, (qv, pv))
    qd, pd = materialize(G, o[0], pin)
    qc, pc = materialize(G, o[2], pin)
    return [f, fv, qd, qc], [fv]


STAGES = {"gmux": stage_gmux, "gmux_lin": stage_gmux_lin, "pair1": _index_stage(recipe_pair1),
          "pair2": _index_stage(recipe_pair2), "c15": _index_stage(recipe_c15), "mix8": _index_stage(recipe_mix8),
          "uni8": _index_stage(recipe_uni8)}


# ----------------------------------------------------------------------------------------------- class factor
def kalpha_uses():
    uses = {}
    for s in range(16):
        if XMODE[s] == "K":
            sig = oracle.class_order()[s]
            key = (corner_desc(sig, 0), corner_desc(sig, 1))
            uses.setdefault(key, []).append(s)
    return uses


def kalpha_compute(G, key):
    """forever corner node: AND of two invariant corner literals (lo_c = 0, hi_c = 0, lo_c xor u-parity = 1), computed
    once and kept alive over all classes that use it (it commutes with every class move)."""
    G.start()
    cxs = []
    lits = []
    for c, kind in key:
        q = (12 + c) if kind == "hi" else (4 + c)
        assert G.frame[q] == 1 << q, ("kalpha needs a raw corner row", key)
        if kind == "mu":
            for y in orow(c):
                assert G.frame[y] == h_row(y) ^ h_row(0)
                G.g("cx", (y, q))
                cxs.append((y, q))
        lits.append((q, 1 if kind == "mu" else 0))
    u, temps = G.and_into(lits)
    for y, q in reversed(cxs):
        G.g("cx", (y, q))
    return u, G.stop(), temps


def class_factor(G, s, beta):
    sig = oracle.class_order()[s]
    b, r, t, l = range(4)
    keyA = ("A", sig[t], sig[l])
    keyB = ("B", sig[r], sig[t], sig[l])
    for key in reversed(list(G.group_order)):
        if key not in (keyA, keyB):
            q, rec, temps = G.groups.pop(key)
            G.group_order.remove(key)
            G.undo(rec)
            G.release(q)
            for x in reversed(temps):
                G.release(x)
    F, A, B, X, kal = plan_P(sig, s)
    for q, src in ADJ.get(s, ()):
        F[q] ^= F[src]
    G.set_frame(F)
    if keyA not in G.groups:
        G.start()
        q, temps = G.and_into(_perm(A, LITORDER.get(s, (0, 0, 0))[0]))
        G.groups[keyA] = (q, G.stop(), temps)
        G.group_order.append(keyA)
    if keyB not in G.groups:
        G.start()
        q, temps = G.and_into([(G.groups[keyA][0], 1)] + _perm(B, LITORDER.get(s, (0, 0, 0))[1]))
        G.groups[keyB] = (q, G.stop(), temps)
        G.group_order.append(keyB)
    xl = _perm(list(X), LITORDER.get(s, (0, 0, 0))[2])
    if kal is not None:
        if kal not in G.kalpha:
            G.kalpha[kal] = kalpha_compute(G, kal)
        xl = ([(G.kalpha[kal][0], 1)] + xl) if s in XKFIRST else (xl + [(G.kalpha[kal][0], 1)])
    G.extra_raw = []
    if DROP.get(s) is not None and len(xl) >= 2 and DROP[s] < len(xl) and xl[DROP[s]][0] < NREG:
        q_, v_ = xl.pop(DROP[s])
        G.extra_raw = [q_]
    G.start()
    f, ftemps = G.and_into([(G.groups[keyB][0], 1)] + xl)
    frec = G.stop()
    assert G.extra_raw or np.array_equal(G.vals[:, f].astype(bool), _pairset(G, s)), ("class flag wrong", s)
    G.litforms = raw_litforms(sig)
    STAGES[STAGE[s]](G, s, sig, f, beta, PIV)
    G.undo(frec)
    G.release(f)
    for x in reversed(ftemps):
        G.release(x)
    for key, uses in G.kuses.items():
        live = [c for c in uses if c in G.classes]
        if key in G.kalpha and s == max(live):
            u, rec, temps = G.kalpha.pop(key)
            G.undo(rec)
            G.release(u)
            for x in reversed(temps):
                G.release(x)


_PS = {}


def _pairset(G, s):
    """indicator of the codes paired by class s (the exact class flag)."""
    if s not in _PS:
        pos = {int(c): i for i, c in enumerate(G.codes)}
        v = np.zeros(len(G.codes), dtype=bool)
        for a, b, g in oracle.class_pairs(G.spec, s):
            v[pos[a]] = v[pos[b]] = True
        _PS[s] = v
    return _PS[s]


def _perm(lst, k):
    """the k-th permutation (itertools order) of a literal list: the AND chain order."""
    perms = list(itertools.permutations(lst))
    return list(perms[k % len(perms)])


def finish(G):
    for key in reversed(list(G.group_order)):
        q, rec, temps = G.groups.pop(key)
        G.undo(rec)
        G.release(q)
        for x in reversed(temps):
            G.release(x)
    G.group_order = []
    G.set_frame([1 << q for q in range(16)])


# ----------------------------------------------------------------------------------------------- peephole
_SELFINV = {"x", "cx", "rccx", "h", "cz"}


def _roles(op):
    name, _, qs = op
    if name == "cx":
        return {qs[0]: "z", qs[1]: "x"}
    if name == "x":
        return {qs[0]: "x"}
    if name in ("rz", "p", "z", "s", "sdg", "t", "tdg"):
        return {qs[0]: "z"}
    if name == "rccx":
        return {qs[0]: "z", qs[1]: "z", qs[2]: "o"}
    if name == "cz":
        return {qs[0]: "z", qs[1]: "z"}
    return {q: "o" for q in qs}


def _commute(r1, r2):
    for q in r1.keys() & r2.keys():
        a, b = r1[q], r2[q]
        if a == "o" or b == "o" or a != b:
            return False
    return True


def peephole(ops, window=400):
    """cancel equal self-inverse gates separated only by gates that commute with them (role check per qubit)."""
    out = []
    roles = []
    for op in ops:
        r = _roles(op)
        cancelled = False
        if op[0] in _SELFINV:
            j = len(out) - 1
            steps = 0
            while j >= 0 and steps < window:
                if out[j] is not None:
                    if out[j] == op:
                        out[j] = None
                        roles[j] = None
                        cancelled = True
                        break
                    if not _commute(roles[j], r):
                        break
                j -= 1
                steps += 1
        if not cancelled:
            out.append(op)
            roles.append(r)
    return [o for o in out if o is not None]


# ----------------------------------------------------------------------------------------------- build
def electric(G, alpha):
    """U_E: j(j+1) is linear in the link bits on the valid codes (fit from the oracle energies) -> 8 phase gates."""
    E = np.asarray(oracle.electric_energies(G.spec), dtype=float)
    qs = (0, 1, 2, 3, 8, 9, 10, 11)
    X = np.array([[(int(c) >> q) & 1 for q in qs] for c in G.codes], dtype=float)
    coef, *_ = np.linalg.lstsq(X, E, rcond=None)
    assert np.abs(X @ coef - E).max() < 1e-12
    for q, cf in zip(qs, coef):
        G.raw("p", (q,), (-alpha * cf,))


def build(spec):
    ops, peak = build_ops(spec)
    b = Builder(spec)
    if peak > NREG:
        b.alloc(peak - NREG)
    for name, qs, par in ops:
        if par is None:
            getattr(b, name)(*qs)
        else:
            getattr(b, name)(par, *qs)
    return b


def build_ops(spec):
    G = Gen(spec)
    G.walks = {}
    alpha, beta = float(spec.alpha), float(spec.beta)
    if spec.kind in ("step", "UE"):
        electric(G, alpha)
    if spec.kind in ("step", "UB"):
        classes = range(16)
    elif spec.kind == "class":
        classes = [spec.sigma]
    else:
        classes = []
    G.classes = list(classes)
    G.forever = {}
    G.kalpha = {}
    G.kuses = kalpha_uses()
    for s in classes:
        class_factor(G, s, beta)
    finish(G)
    assert not G.vals[:, NREG:].any()
    return lower(peephole(G.ops)), G.peak


# ----------------------------------------------------------------------------------------------- relative-phase ANDs, merged
# every rccx becomes H T CX(o,t) T+ CX(m,t) T CX(o,t) T+ H (a negated control: X on t after its CX); two such ANDs in a row on
# the same target with the same unmodified outer control o collapse to t ^= o AND (m xor m') (4 CX instead of 6)
def _modifies(op, q):
    name, _, qs = op
    if name in ("cx", "rccx"):
        return qs[-1] == q
    if name in ("rz", "p", "z", "s", "sdg", "t", "tdg", "cz"):
        return False
    return q in qs


def _zstring_back(ops, i, j, q):
    """does the gate run ops[i+1 .. j-1] conjugate Z_q to +Z_q (its value is returned unchanged, possibly via other qubits)?"""
    S = {q}
    sign = 0
    for k in range(i + 1, j):
        name, par, qs = ops[k]
        if name == "cx":
            if qs[1] in S:
                S ^= {qs[0]}
        elif name == "x":
            if qs[0] in S:
                sign ^= 1
        elif name in ("rz", "p", "z", "s", "sdg", "t", "tdg", "cz"):
            pass
        elif name == "rccx":
            if qs[2] in S:
                return False
        else:
            if S & set(qs):
                return False
    return S == {q} and sign == 0


def merge_edges(ops):
    """(i, j, q): consecutive ANDs (op positions) on one target, nothing else touching it in between, sharing control q with
    the same negation, the gates in between returning Z_q to itself; choosing q as outer control of both lets them merge."""
    last_touch = {}
    edges = []
    for j, op in enumerate(ops):
        name, par, qs = op
        if name == "rccx":
            t = qs[2]
            i = last_touch.get(t)
            if i is not None and ops[i][0] == "rccx" and ops[i][2][2] == t and ops[i][1][0] != par[0]:
                pi, qi = ops[i][1], ops[i][2]
                ci = {qi[0]: pi[1], qi[1]: pi[2]}
                cj = {qs[0]: par[1], qs[1]: par[2]}
                for q in ci.keys() & cj.keys():
                    if ci[q] == cj[q] and _zstring_back(ops, i, j, q):
                        edges.append((i, j, q))
        for q in qs:
            last_touch[q] = j
    return edges


def choose_roles(ops, edges, prefer=None):
    """outer control per AND tag maximising the satisfied merge edges (coordinate descent from the first-come assignment)."""
    ctrl = {}
    for name, par, qs in ops:
        if name == "rccx":
            ctrl[par[0]] = (qs[0], qs[1])
    tagof = lambda i: ops[i][1][0]
    te = [(tagof(i), tagof(j), q) for i, j, q in edges]
    role = dict(prefer or {})
    for x, y, q in te:
        role.setdefault(x, q)
        role.setdefault(y, q)
    inc = {}
    for e in te:
        inc.setdefault(e[0], []).append(e)
        inc.setdefault(e[1], []).append(e)

    def score(tag, q):
        return sum(1 for x, y, qq in inc.get(tag, []) if qq == q and role.get(y if x == tag else x) == q)
    changed = True
    while changed:
        changed = False
        for tag in inc:
            cur = role.get(tag)
            for q in ctrl[tag]:
                if score(tag, q) > score(tag, cur):
                    role[tag] = q
                    changed = True
                    cur = q
    for tag, (x, y) in ctrl.items():
        role.setdefault(tag, x)
    return role


def _forms(ops):
    """GF(2) form (bit 0 = constant, bit q+1 = input bit q, higher bits = fresh AND outputs) of every qubit before each op;
    returns per op position the forms of the data/outer qubits and whether a walk is open there."""
    F = {q: 1 << (q + 1) for q in range(NREG)}
    fresh = 200
    out = []
    inwalk = set()
    for name, par, qs in ops:
        out.append((dict(F), bool(inwalk)))
        if name == "cx":
            F[qs[1]] = F.get(qs[1], 0) ^ F.get(qs[0], 0)
        elif name == "x":
            F[qs[0]] = F.get(qs[0], 0) ^ 1
        elif name == "rccx":
            fresh += 1
            F[qs[2]] = 1 << fresh
        elif name == "h":
            inwalk ^= {qs[0]}
    out.append((dict(F), bool(inwalk)))
    return out


def plan_merges(ops, edges, role):
    """satisfied edges as merged windows; a window whose two m-controls are data qubits gets its combined m-part
    t ^= m_i(at i) xor m_j(at j) re-expressed at the best walk-free point of the window (one CX if some data qubit holds it)."""
    tagof = lambda i: ops[i][1][0]
    pairs = [(i, j, q) for i, j, q in edges if role[tagof(i)] == q and role[tagof(j)] == q]
    start = {i: (i, j, q) for i, j, q in pairs}
    end = {j: (i, j, q) for i, j, q in pairs}
    forms = _forms(ops)
    moved = {}                       # pair (i, j) -> (tau, [qubits], const)
    for i, j, q in pairs:
        if i in end or j in start:
            continue
        mi, ni = _mpart(ops[i], q)
        mj, nj = _mpart(ops[j], q)
        Fi = forms[i][0].get(mi)
        Fj = forms[j][0].get(mj)
        if mi >= NREG or mj >= NREG:
            continue
        Ft = Fi ^ Fj ^ (ni ^ nj)
        best = None
        if Ft >> 1 == 0:
            best = (i + 1, [], Ft & 1)
        else:
            for tau in range(i + 1, j + 1):
                fm, w = forms[tau]
                if w:
                    continue
                if any(forms[k][1] for k in range(i + 1, tau)) or any(forms[k][1] for k in range(tau, j)):
                    continue
                for qq in range(NREG):
                    if (fm[qq] ^ Ft) >> 1 == 0:
                        best = (tau, [qq], (fm[qq] ^ Ft) & 1)
                        break
                if best:
                    break
        if best is not None:
            moved[(i, j)] = best
    return start, end, moved


def _mpart(op, q):
    name, par, qs = op
    tag, na, nb = par
    if qs[0] == q:
        return qs[1], int(nb)
    return qs[0], int(na)


def translate(ops, role, plan):
    start, end, moved = plan
    ins = {}
    for (i, j), (tau, qq, c) in moved.items():
        t = ops[i][2][2]
        ins.setdefault(tau, []).append([("cx", (x, t), None) for x in qq] + ([("x", (t,), None)] if c else []))
    out = []
    for p, (name, par, qs) in enumerate(ops):
        for blk in ins.get(p, []):
            out += blk
        if name != "rccx":
            out.append((name, qs, par[0] if par else None))
            continue
        tag, na, nb = par
        na, nb = int(na), int(nb)
        a, b, t = qs
        if role[tag] == a:
            o, co, m, cm = a, na, b, nb
        else:
            o, co, m, cm = b, nb, a, na
        if p not in end:
            out += [("h", (t,), None), ("t", (t,), None), ("cx", (o, t), None)]
            if co:
                out.append(("x", (t,), None))
            out.append(("tdg", (t,), None))
        skip = (p in start and (p, start[p][1]) in moved) or (p in end and (end[p][0], p) in moved)
        if not skip:
            out.append(("cx", (m, t), None))
            if cm:
                out.append(("x", (t,), None))
        if p not in start:
            out += [("t", (t,), None), ("cx", (o, t), None)]
            if co:
                out.append(("x", (t,), None))
            out += [("tdg", (t,), None), ("h", (t,), None)]
    for blk in ins.get(len(ops), []):
        out += blk
    return out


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
    out, perq, changed = [], {}, False
    for g in ops:
        qs = g[1]
        ptr = {q: len(perq.setdefault(q, [])) - 1 for q in qs}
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


def peephole2(ops):
    changed = True
    while changed:
        ops, changed = peephole_pass(ops)
    return ops


def sandwich_pass(ops, window=80):
    """CX(a,t) M CX(a,t) where M commutes with CX(a,t) except X(a) gates and at most one CX(q,a): push the first CX through M
    (X(a) leaves X(t), CX(q,a) leaves CX(q,t)) and cancel it with the second (2 CX less, 1 with a CX(q,a))."""
    ops = list(ops)
    n = len(ops)
    changed = False
    ins = {}
    for j in range(n):
        g = ops[j]
        if g is None or g[0] != "cx":
            continue
        a, t = g[1]
        k = j - 1
        steps = 0
        xs, cxs = [], []
        found = -1
        while k >= 0 and steps < window:
            p = ops[k]
            if p is not None:
                if p == g:
                    found = k
                    break
                if p[0] == "x" and p[1][0] == a:
                    xs.append(k)
                elif p[0] == "cx" and p[1][1] == a and p[1][0] != t:
                    cxs.append(k)
                    if len(cxs) > 1:
                        break
                elif not commute(g, p):
                    break
            k -= 1
            steps += 1
        if found < 0 or (not xs and not cxs) or len(cxs) > 1 or any(x in ins for x in xs + cxs):
            continue
        ops[found] = None
        ops[j] = None
        for x in xs:
            ins[x] = ("x", (t,), None)
        for x in cxs:
            ins[x] = ("cx", (ops[x][1][0], t), None)
        changed = True
        break
    out = []
    for k, o in enumerate(ops):
        if o is not None:
            out.append(o)
            if k in ins:
                out.append(ins[k])
    return out, changed


def lower(ops):
    edges = merge_edges(ops)
    role = choose_roles(ops, edges)
    ops = peephole2(translate(ops, role, plan_merges(ops, edges, role)))
    while True:
        ops2, ch = sandwich_pass(ops)
        if not ch:
            return ops
        ops = peephole2(ops2)
