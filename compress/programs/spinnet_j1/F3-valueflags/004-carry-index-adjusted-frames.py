"""SUMMARY: r03-F3-003's value-aware merged AND pairs on F2-002's per-class frames, shared literal flag tree and region-masked index stages, plus F2-003's three frame-row adjustments (classes 4, 12, 14) and its explicit relative-phase AND lowering (H T CX T+ CX T CX T+ H, negated controls as X on the target, T/T+ and H-H cancelled between consecutive ANDs on one ancilla: T_fixed 608 -> 486), and a class-15 index without the bit-2 AND of popcount(J): the carries c01 = J0 J1 and c23 = J2 J3 (temporaries of bit 1) enter the walk index raw, telling J = 1111 from J = 0000 and enlarging the don't-care set, the support re-annealed to 36 terms in a 36-CX tour (971 CX); angles = beta x least-squares Walsh weights of the oracle couplings, U_E fitted to the oracle energies.
DISCOVERY: the class-15 AND z = c01 AND c23 (bit 2 of popcount(J), needed only to tell J = 1111 from J = 0000 when two corner orientations are 1) is redundant once the bit-1 carries c01, c23 enter the walk index raw: the 10-bit index (f, e, o0, parity J, bit 1 of popcount(J), c01, c23, bit 1 of popcount(J xor o), d01, d23) has 109 valid patterns and an annealed support of 36 terms in a 36-CX tour (was 30 terms in 32 CX), so one AND (6 CX) costs only 4 walk CX (net -2, +6 rotations); keeping the cross ANDs raw instead of XOR-combining them into the popcount bits gives tours of 44 / 44 / 58 CX (w raw / w2 raw / both) against 4 / 4 / 8 CX saved, and a basis-switching DP on the 36-tour finds no cheaper switch point, while removing any further class-15 AND (e, d01, d23 or a cross term) leaves >= 108 patterns and greedy supports of 69-75 terms.
DISCOVERY: F3-003's value-aware merges and F2-003's frame-row adjustments (row 13 ^= row 0 in class 4, 7 ^= 2 in class 12, 10 ^= 8 in class 14) compose (976 -> 973 CX), and lowering every rccx explicitly lets T/T+ and H-H cancel between consecutive ANDs on one target (T_fixed 608 -> 494 at equal CX); on that circuit a single-move coordinate descent over frames, chain orders, stages, dropped literals, flex modes and any added frame-row adjustment, and annealing over the same moves, find nothing below 973, the m4 head merges cannot become m3 by an equal-length BFS re-synthesis of their pure-CX windows, and dropping the e AND of the 32-pair index or the fv AND of the 16-pair index needs 38-term (vs 28) and 32-term (vs 20) supports.
DISCOVERY: a relative-phase 3-control AND (rc3x) for the X chains does not pay: a merged rc3x uncompute/recompute pair with a shared outer control still carries the outer blocks H T CX(o) T+ H at both ends, 10 CX, exactly the rccx chain's uncompute (3) + merged head (4) + recompute (3), so an X boundary stays at 16 CX (977 CX with rc3x in all X chains); an affine literal y common to two consecutive classes (y AND n1 = n2 in both) exists only at the B and A boundaries, with weight 5 and 3 frame rows away from each class frame.
"""
import itertools

import numpy as np

from su2plaq.j1.compress import oracle
from su2plaq.j1.compress.builder import Builder

FAMILY = "F3-valueflags"
PARENT = "r03-F3-valueflags-003"

CORNERS = ((3, 0), (0, 1), (1, 2), (2, 3))      # corner c joins inner links (p, n); links 0..3 = b, r, t, l
NREG = 32
MAXQ = 62
ZERO = 1e-12
# per class: index into frame_candidates(sig), the multiplexor stage, an f-level literal moved into the walk index and a
# relaxed-frame mode;
# found offline by coordinate descent on the total CX (then rotations) of the emulated step
FRAME_CHOICE = [15, 10, 36, 19, 48, 16, 21, 16, 15, 38, 14, 30, 12, 8, 14, 13]
STAGE = ['gmux', 'gmux', 'gmux', 'pair1', 'gmux', 'gmux', 'pair1', 'pair2', 'gmux', 'pair1', 'gmux', 'pair2', 'gmux_lin', 'pair2', 'pair2', 'c15']
DROP = {5: 0, 4: 0}
# frame-row adjustments (row q ^= row src of the class frame), taken from F2-expreg-003
ADJ = {4: ((13, 0),), 12: ((7, 2),), 14: ((10, 8),)}
FLEX = [0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
# walk orders (Walsh masks over the stage index) of the index stages, found offline by greedy light-term support selection
# and a 2-opt tour (classes 7, 11, 13, 14, 15: by annealing the support over the don't-care index patterns); the angles on them are solved at build time from the oracle couplings (checked exact, else re-searched)
WALKS = {3: [0, 1, 5, 4, 6, 2, 10, 26, 24, 28, 20, 21, 17, 16, 18, 22, 30, 14, 12, 8], 4: [0, 1, 3, 2, 6, 4, 5, 7, 15, 11, 9, 13, 12, 14, 10, 8, 24, 16], 5: [0, 1, 3, 2, 6, 7, 5, 4, 20, 16, 24, 8], 6: [0, 1, 5, 4, 6, 2, 10, 26, 24, 28, 20, 21, 17, 16, 18, 22, 30, 14, 12, 8], 7: [0, 1, 17, 49, 33, 41, 45, 47, 39, 55, 23, 31, 30, 26, 24, 56, 60, 62, 54, 52, 20, 4, 12, 8, 10, 42, 34, 2], 9: [0, 1, 5, 4, 6, 2, 10, 26, 24, 28, 20, 21, 17, 16, 18, 22, 30, 14, 12, 8], 11: [0, 1, 17, 49, 33, 41, 45, 47, 39, 7, 23, 31, 30, 62, 58, 56, 24, 8, 10, 26, 18, 50, 48, 52, 36, 44, 12, 4], 13: [0, 2, 18, 50, 34, 42, 10, 26, 58, 56, 40, 41, 33, 49, 48, 52, 20, 28, 60, 44, 36, 4, 12, 8, 24, 25, 17, 1], 14: [0, 8, 12, 44, 60, 28, 20, 4, 36, 52, 48, 49, 17, 25, 24, 26, 10, 42, 34, 2, 18, 50, 58, 56, 40, 41, 33, 1], 15: [0, 512, 640, 128, 130, 386, 258, 2, 34, 35, 51, 50, 18, 146, 147, 145, 129, 385, 257, 1, 33, 49, 17, 25, 9, 11, 139, 138, 136, 8, 24, 16, 20, 22, 6, 4]}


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

    def alloc(self):
        q = min(self.free)
        self.free.remove(q)
        self.peak = max(self.peak, q + 1)
        return q

    def release(self, q):
        assert not self.vals[:, q].any(), f"ancilla {q} dirty"
        self.free.append(q)

    def g(self, name, qs, params=()):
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
            pa, pb = (int(x) for x in params) if params else (0, 0)
            v[:, qs[2]] ^= (v[:, qs[0]] ^ pa) & (v[:, qs[1]] ^ pb)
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
            self.g("rccx", (bq[0], a[0], t), (1 - bq[1], 1 - a[1]))
            if cur is not None:
                temps.append(cur)
            cur = t
        return cur, temps

    def and_pair(self, a, lit):
        """rccx of ancilla a (value 1) and literal (q, val) into a fresh ancilla."""
        t = self.alloc()
        q, val = lit
        self.g("rccx", (q, a, t), (1 - val, 0))
        return t

    def set_frame(self, target):
        """CX network taking the current data frame (16 row forms) to `target`."""
        inv = _gf2_inv(list(self.frame))
        A = [_gf2_vecmat(t, inv) for t in target]
        for c, t in _synth(A):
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


def lit_q(sig, l):
    """link literal: (qubit, required value)."""
    return (8 + l, 0) if sig[l] == 0 else (l, 1)


def corner_type(sig, c):
    p, n = CORNERS[c]
    return (sig[p], sig[n])


def corner_lit(sig, c):
    t = corner_type(sig, c)
    if t == (1, 1):
        return (12 + c, 0)
    return (4 + c, 0)            # (0,0): Jlo = 0; mixed: the qubit holds Jlo xor o_c in the class frame


def literal_plan(sig):
    """flag literals per level (A: links l, t + corner 3; B: link r + corner 2; X: link b + corners 0, 1) as (qubit,
    required value), XOR-merged where the valid codes never violate the merged literals together; returns (A, B, X, mods),
    mods = (qubit, extra form) XORed into the class frame."""
    b, r, t, l = range(4)
    A = [lit_q(sig, l), lit_q(sig, t), corner_lit(sig, 3)]
    B = [lit_q(sig, r), corner_lit(sig, 2)]
    X = [lit_q(sig, b), corner_lit(sig, 0), corner_lit(sig, 1)]
    mods = []

    def merge(lst, i, j):
        (qi, vi), (qj, vj) = lst[i], lst[j]
        mods.append((qj, 1 << qi))
        out = [x for k, x in enumerate(lst) if k not in (i, j)]
        return out + [(qj, vi ^ vj)]
    if sig[b] == 1 and sig[r] == 1:                 # X: lo_b and not Jhi_1 never both violated
        X = merge(X, 0, 2)
    elif sig[b] == 1 and sig[l] == 1:               # X: lo_b and not Jhi_0
        X = merge(X, 0, 1)
    if sig[r] == 1 and sig[t] == 1:                 # B: lo_r and not Jhi_2
        B = merge(B, 0, 1)
    if sig[t] == 1 and sig[l] == 1:                 # A: lo_l and not Jhi_3
        A = merge(A, 0, 2)
    elif sig[t] != sig[l]:                          # A: never all three violated -> two XOR forms
        (q0, v0), (q1, v1), (q2, v2) = A
        mods.append((q1, 1 << q0))
        mods.append((q2, 1 << q1))
        A = [(q1, v0 ^ v1), (q2, v1 ^ v2)]
    return A, B, X, mods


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


def frame_candidates(sig):
    """64 class frames: pivot link P, a spanning tree of the links (mask rows m_y xor m_parent(y)), mixed-corner literal rows
    Jlo_c xor m_p xor m_n and the literal merges."""
    m = [1 << mask_q(sig, l) for l in range(4)]
    out = []
    for P in (3, 0, 1, 2):
        others = [y for y in range(4) if y != P]
        for parts in itertools.product(*[[z for z in range(4) if z != y] for y in others]):
            par = dict(zip(others, parts))
            ok = True
            for y in others:
                seen, z = set(), y
                while z != P:
                    if z in seen:
                        ok = False
                        break
                    seen.add(z)
                    z = par[z]
                if not ok:
                    break
            if not ok:
                continue
            F = [1 << q for q in range(16)]
            for y in others:
                F[mask_q(sig, y)] = m[y] ^ m[par[y]]
            for c in range(4):
                t = corner_type(sig, c)
                if t[0] != t[1]:
                    p_, n_ = CORNERS[c]
                    F[4 + c] = (1 << (4 + c)) ^ m[p_] ^ m[n_]
            for q, extra in literal_plan(sig)[3]:
                F[q] ^= extra
            out.append((P, F))
    return out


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


def class_K(sig, P):
    """pair coordinates: mask rows of the non-pivot links and Jlo of the (1,1) corners."""
    return [mask_q(sig, y) for y in range(4) if y != P] + [4 + c for c in range(4) if corner_type(sig, c) == (1, 1)]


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
def plan_gating(th, k):
    best = None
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
                key = ((1 << k) + 6 * gg + max(2, 1 << len(D)), (1 << k) + (1 << len(D)), gg)
                if best is None or key < best[0]:
                    best = (key, list(Gs), list(c), R, [R[j] for j in D])
    return best[1:]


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
        G.g("rccx", (f, K[i], a), (0, ci))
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
    if G.extra_raw:
        return stage_gmux_index(G, s, sig, f, beta, P)
    p = mask_q(sig, P)
    K = class_K(sig, P)
    k = len(K)
    th = coupling_table(G, s, p, K)
    plan = plan_gating(th, k)
    _gated_emit(G, f, p, K, k, plan, _gated_tab(th, k, plan), beta)


def stage_gmux_lin(G, s, sig, f, beta, P):
    """gated multiplexor after an optional CX inside the pair coordinates (a linear change of the gated basis)."""
    if G.extra_raw:
        return stage_gmux_index(G, s, sig, f, beta, P)
    p = mask_q(sig, P)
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
        live = [i for i, S in enumerate(order) if S != 0]          # the walk passes mask 0 anyway; try it without a rotation
        w0, *_ = np.linalg.lstsq(A[:, live], y, rcond=None)
        w1 = np.zeros(len(order))
        w1[live] = w0
        if np.abs(A @ w1 - y).max() > 1e-11:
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
    p = mask_q(sig, P)
    K = class_K(sig, P)
    th = coupling_table(G, s, p, K)
    Gs, c, R, Dk = plan_gating(th, len(K))
    G.start()
    A = []
    for i, ci in zip(Gs, c):
        a = G.alloc()
        G.g("rccx", (f, K[i], a), (0, ci))
        A.append(a)
    rec = G.stop()
    index_walk(G, s, p, [K[i] for i in R] + A + [f] + list(G.extra_raw), beta)
    G.undo(rec)
    for a in reversed(A):
        G.release(a)


def _index_stage(recipe):
    def stage(G, s, sig, f, beta, P):
        p = mask_q(sig, P)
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
    pin = {mask_q(sig, P), 4 + cs}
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
    pin = {mask_q(sig, P), 4 + c1, 4 + c2}
    qv, pv = materialize(G, o[c1] ^ o[c2], pin)
    fv = G.and_pair(f, (qv, pv))
    qe, pe = materialize(G, o[c1] ^ o[d], pin)
    e = G.and_pair(fv, (qe, pe))
    qc, pc = materialize(G, o[c1], pin)
    return [f, fv, e, qc, 4 + c1, 4 + c2], [fv, e]


def recipe_c15(G, s, sig, f, P):
    """class 15: e' = f AND [all o equal] (masked), o0 raw, popcount(J) as (parity, bit 1) plus its pair carries c01, c23
    (they tell J = 1111 from J = 0000, so no bit-2 AND), popcount(J xor o) as bit 1 and its pair carries d01, d23; both
    counts formed raw and in place on the corner lo bits."""
    o = oforms(sig)
    pin = {mask_q(sig, P)}
    qu, pu = materialize(G, o[0] ^ o[1], pin)
    qw, pw = materialize(G, o[1] ^ o[2], pin)
    q0, p0 = materialize(G, o[0], pin)
    e, et = G.and_into([(f, 1), (qu, pu), (qw, pw)])
    anc = et + [e]
    x = [4, 5, 6, 7]
    c01, c23, w = G.alloc(), G.alloc(), G.alloc()
    anc += [c01, c23, w]
    G.g("rccx", (x[0], x[1], c01))             # c01 = J0 J1
    G.g("cx", (x[0], x[1]))
    G.g("rccx", (x[2], x[3], c23))             # c23 = J2 J3
    G.g("cx", (x[2], x[3]))
    G.g("rccx", (x[1], x[3], w))               # w = (J0 ^ J1)(J2 ^ J3)
    G.g("cx", (x[1], x[3]))                    # x3 = parity of J
    G.g("cx", (c01, w))
    G.g("cx", (c23, w))                        # w = bit 1 of popcount(J)
    # y_c = J_c xor o_c in place: x0 -> y0, x1 -> y0 ^ y1, x2 -> y2; x3 keeps the parity (= parity of y)
    J = [1 << (4 + c) for c in range(4)]
    xor_into(G, x[0], (J[0] ^ o[0]) ^ G.frame[x[0]])
    xor_into(G, x[1], (J[0] ^ J[1] ^ o[0] ^ o[1]) ^ G.frame[x[1]])
    xor_into(G, x[2], (J[2] ^ o[2]) ^ G.frame[x[2]])
    d01, d23, w2 = G.alloc(), G.alloc(), G.alloc()
    anc += [d01, d23, w2]
    G.g("rccx", (x[0], x[1], d01), (0, 1))     # y0 y1 = x0 and not(x1)
    G.g("cx", (x[1], x[3]))                    # x3 = y2 ^ y3
    G.g("rccx", (x[1], x[3], w2))
    G.g("rccx", (x[2], x[3], d23), (0, 1))     # y2 y3 = x2 and not(y2 ^ y3)
    G.g("cx", (x[1], x[3]))
    G.g("cx", (d01, w2))
    G.g("cx", (d23, w2))                       # w2 = bit 1 of popcount(y)
    # popcount(J) = 4 is told apart by the carries c01, c23 themselves (no bit-2 AND)
    return [f, e, q0, x[3], w, c01, c23, w2, d01, d23], anc


def recipe_mix8(G, s, sig, f, P):
    """8-pair classes with two mixed corners d1, d2 and two (0,0) corners: masked fv = f AND [o_d1 = o_d2] (outside it the
    coupling is constant); raw o_d1 and o_c of a (0,0) corner."""
    o = oforms(sig)
    mixed, c11, c00 = corner_kinds(sig)
    d1, d2 = mixed
    pin = {mask_q(sig, P)}
    qv, pv = materialize(G, o[d1] ^ o[d2], pin)
    fv = G.and_pair(f, (qv, pv))
    qd, pd = materialize(G, o[d1], pin)
    qc, pc = materialize(G, o[c00[0]], pin)
    return [f, fv, qd, qc], [fv]


def recipe_uni8(G, s, sig, f, P):
    """8-pair classes with four corners of one type: masked fv = f AND [o_0 = o_1]; raw o_0, o_2."""
    o = oforms(sig)
    pin = {mask_q(sig, P)}
    qv, pv = materialize(G, o[0] ^ o[1], pin)
    fv = G.and_pair(f, (qv, pv))
    qd, pd = materialize(G, o[0], pin)
    qc, pc = materialize(G, o[2], pin)
    return [f, fv, qd, qc], [fv]


STAGES = {"gmux": stage_gmux, "gmux_lin": stage_gmux_lin, "pair1": _index_stage(recipe_pair1),
          "pair2": _index_stage(recipe_pair2), "c15": _index_stage(recipe_c15), "mix8": _index_stage(recipe_mix8),
          "uni8": _index_stage(recipe_uni8)}


def _rowval(codes, row):
    out = np.zeros(len(codes), dtype=np.int64)
    for q in range(16):
        if (row >> q) & 1:
            out ^= (codes >> q) & 1
    return out


def _frame_ok(G, s, T, K):
    if len(set(T)) != 16:
        return False
    try:
        _gf2_inv(T)
    except StopIteration:
        return False
    codes = np.array([a for a, b, v in oracle.class_pairs(G.spec, s)], dtype=np.int64)
    pats = np.zeros(len(codes), dtype=np.int64)
    for i, q in enumerate(K):
        pats |= _rowval(codes, T[q]) << i
    return len(set(pats.tolist())) == len(codes)


def flex_frame(G, s, sig, P, F, mode):
    """relaxed target frame: the rows of the unused corner hi bits (mode >= 1) and of the non-pivot mask qubits (mode 2)
    keep their current value if pair invariant (else current xor pivot row) while the frame stays invertible and the pair
    coordinates still take all patterns on the paired codes."""
    T = list(F)
    M = 0
    for l in range(4):
        M |= 1 << mask_q(sig, l)
    p = mask_q(sig, P)
    flex = [12 + c for c in range(4) if corner_type(sig, c) != (1, 1)]
    if mode >= 2:
        flex = [mask_q(sig, y) for y in range(4) if y != P] + flex
    K = class_K(sig, P)
    for q in flex:
        cur = G.frame[q]
        cand = cur if bin(cur & M).count("1") % 2 == 0 else cur ^ T[p]
        old = T[q]
        T[q] = cand
        if not _frame_ok(G, s, T, K):
            T[q] = old
    return T


# ----------------------------------------------------------------------------------------------- class factor
# chain order per class (index into the permutations of the A, B and class literal lists); coordinate descent under the
# merge-aware CX count
ORDER = [(0, 0, 0), (0, 0, 0), (0, 0, 2), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 2), (0, 0, 0), (0, 0, 4), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 4), (0, 0, 0), (0, 0, 0), (0, 0, 0)]


def _perm(lst, k):
    perms = list(itertools.permutations(range(len(lst))))
    return [lst[i] for i in perms[k % len(perms)]]


def pure_x(sig):
    """X-level literals that are pure corner literals (lo = 0 at a (0,0) corner, hi = 0 at a (1,1) corner): functions of the
    corner bits alone, which no class moves, so their AND can be kept alive between non-adjacent classes."""
    X = literal_plan(sig)[2]
    out = []
    for q, v in X:
        if v == 0 and 4 <= q < 8 and corner_type(sig, q - 4) == (0, 0):
            out.append((q, v))
        elif v == 0 and 12 <= q < 16 and corner_type(sig, q - 12) == (1, 1):
            out.append((q, v))
    return tuple(out)


def plan_shared(classes):
    groups = {}
    for s in classes:
        pl = pure_x(oracle.class_order()[s])
        if len(pl) == 2 and DROP.get(s) != 1 and DROP.get(s) != 2:
            groups.setdefault(pl, []).append(s)
    out = {}
    for pl, mem in groups.items():
        if len(mem) >= 2:
            for s in mem:
                out[s] = (pl, list(pl), s == mem[-1])
    return out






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
    plan = literal_plan(sig)
    oa, ob, ox = ORDER[s]
    plan = (_perm(plan[0], oa), _perm(plan[1], ob), plan[2], plan[3])
    P, F = frame_candidates(sig)[FRAME_CHOICE[s]]
    if FLEX[s]:
        F = flex_frame(G, s, sig, P, F, FLEX[s])
    F = list(F)
    for q, src in ADJ.get(s, ()):
        F[q] ^= F[src]
    G.set_frame(F)
    if keyA not in G.groups:
        G.start()
        q, temps = G.and_into(plan[0])
        G.groups[keyA] = (q, G.stop(), temps)
        G.group_order.append(keyA)
    if keyB not in G.groups:
        G.start()
        q, temps = G.and_into([(G.groups[keyA][0], 1)] + plan[1])
        G.groups[keyB] = (q, G.stop(), temps)
        G.group_order.append(keyB)
    xl = list(plan[2])
    G.extra_raw = []
    if DROP.get(s) is not None and len(xl) >= 2:
        q_, v_ = xl.pop(DROP[s])
        G.extra_raw = [q_]
    sh = G.shared.get(s)
    if sh is not None:
        key, lits, last = sh
        for q, v in lits:
            assert G.frame[q] == 1 << q, "shared pure literal needs an identity row"
        if key not in G.persist:
            Q = G.alloc()
            G.g("rccx", (lits[0][0], lits[1][0], Q), (1 - lits[0][1], 1 - lits[1][1]))
            G.persist[key] = Q
        xl = [x for x in xl if x not in lits] + [(G.persist[key], 1)]
    xl = _perm(xl, ox)
    G.start()
    f, ftemps = G.and_into([(G.groups[keyB][0], 1)] + xl)
    frec = G.stop()
    assert G.extra_raw or np.array_equal(G.vals[:, f].astype(bool), _pairset(G, s)), "class flag wrong"
    G.litforms = [(F[q], v) for q, v in plan[0] + plan[1] + xl + (list(sh[1]) if sh is not None else []) if q < 16]
    STAGES[STAGE[s]](G, s, sig, f, beta, P)
    G.undo(frec)
    G.release(f)
    for x in reversed(ftemps):
        G.release(x)
    if sh is not None and sh[2]:
        key, lits, _ = sh
        for q, v in lits:
            assert G.frame[q] == 1 << q
        Q = G.persist.pop(key)
        G.g("rccx", (lits[0][0], lits[1][0], Q), (1 - lits[0][1], 1 - lits[1][1]))
        G.release(Q)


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


# ----------------------------------------------------------------------------------------------- merged AND pairs
_ZR = ("rz", "p", "z", "s", "sdg", "t", "tdg", "cz")


def _role(op, q):
    n, _, qs = op
    if n == "cx":
        return "z" if q == qs[0] else "x"
    if n in _ZR:
        return "z"
    if n == "rccx":
        return "z" if q in qs[:2] else "o"
    return "o"


def _pol(op):
    return (int(op[1][0]), int(op[1][1])) if op[1] else (0, 0)


def _simulate(ops, codes, nq):
    """classical value (bitmask over the valid codes) of every qubit, as a step history hist[q] = [(first op index, value)];
    pivot walks (h on a data qubit ... h) are skipped: between classes the reachable states are the images of the valid
    codes under the classical gates alone (a walk only mixes a code with its partner, on which every flag agrees)."""
    ALL = (1 << len(codes)) - 1
    val = [0] * nq
    for q in range(16):
        val[q] = sum(1 << k for k, c in enumerate(codes) if (c >> q) & 1)
    hist = [[(0, val[q])] for q in range(nq)]
    inwalk = set()
    for i, op in enumerate(ops):
        n, _, qs = op
        if n == "h" and qs[0] < 16:
            inwalk ^= {qs[0]}
            continue
        if inwalk and any(q in inwalk for q in qs):
            assert (n == "cx" and qs[1] in inwalk and qs[0] not in inwalk) or (n == "rz" and qs[0] in inwalk), (i, op)
            continue
        if n == "x":
            t = qs[0]
            val[t] ^= ALL
        elif n == "cx":
            t = qs[1]
            val[t] ^= val[qs[0]]
        elif n == "rccx":
            pa, pb = _pol(op)
            t = qs[2]
            val[t] ^= (val[qs[0]] ^ (ALL if pa else 0)) & (val[qs[1]] ^ (ALL if pb else 0))
        else:
            assert n in _ZR, op
            continue
        hist[t].append((i + 1, val[t]))
    return hist, ALL


def _at(h, i):
    lo, hi = 0, len(h) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if h[mid][0] <= i:
            lo = mid
        else:
            hi = mid - 1
    return h[lo][1]


def _window(h, i, j):
    out = []
    for k, (s0, v) in enumerate(h):
        e = h[k + 1][0] if k + 1 < len(h) else 1 << 60
        lo, hi = max(s0, i + 1), min(e, j + 1)
        if lo < hi:
            out.append((lo, v))
    return out


def _pairs(ops, hist, ALL, nq):
    """same-target rccx pairs (i, j) with a control c shared (qubit and polarity) and only Z-type use of c in between; the
    product is t ^= c AND (m_i xor m'_j) on the reachable states, so its cost is 0 (identity), 1 (controlled-Y), 3 (one
    middle CX from a qubit that holds m xor m' on c = 1 somewhere in between) or 4."""
    n = len(ops)
    out = []
    walkpos = set()
    inw = set()
    for k, op in enumerate(ops):
        if op[0] == "h" and op[2][0] < 16:
            inw ^= {op[2][0]}
        if inw:
            walkpos.add(k)
    for i in range(n):
        if ops[i][0] != "rccx":
            continue
        a, b, t = ops[i][2]
        pi = _pol(ops[i])
        bad = {a: False, b: False}
        j = i + 1
        while j < n:
            o = ops[j]
            if t in o[2]:
                break
            for c in (a, b):
                if c in o[2] and _role(o, c) != "z":
                    bad[c] = True
            if bad[a] and bad[b]:
                j = n
                break
            j += 1
        if j >= n or ops[j][0] != "rccx" or ops[j][2][2] != t:
            continue
        a2, b2, _ = ops[j][2]
        pj = _pol(ops[j])
        best = None
        for ci, c in enumerate((a, b)):
            if bad[c] or c not in (a2, b2):
                continue
            cj = (a2, b2).index(c)
            if pi[ci] != pj[cj]:
                continue
            pc = pi[ci]
            m, pm = (a, b)[1 - ci], pi[1 - ci]
            m2, pm2 = (a2, b2)[1 - cj], pj[1 - cj]
            vc = _at(hist[c], i) ^ (ALL if pc else 0)
            vm = _at(hist[m], i) ^ (ALL if pm else 0)
            vm2 = _at(hist[m2], j) ^ (ALL if pm2 else 0)
            t0, tj = _at(hist[t], i), _at(hist[t], j)
            if t0 & ~vc & ALL or t0 & (vc ^ vm) or tj & (vc ^ vm2):
                continue                    # orientation not free or t not of the form c AND m: keep both gates
            P = (vm ^ vm2) & vc
            if P == 0:
                cand = (0, ("del", i, j, c, pc, t, None))
            elif P == vc:
                cand = (1, ("cy", i, j, c, pc, t, None))
            else:
                cand = (4, ("m4", i, j, c, pc, t, ((m, pm), (m2, pm2))))
                for q in range(nq):
                    if q == t or 16 <= q < 32:
                        continue
                    hit = None
                    for tau, v in _window(hist[q], i, j):
                        if tau - 1 in walkpos or tau in walkpos:
                            continue
                        if v & vc == P:
                            hit = (tau, q, 0)
                        elif (v ^ ALL) & vc == P:
                            hit = (tau, q, 1)
                        if hit:
                            break
                    if hit:
                        cand = (3, ("m3", i, j, c, pc, t, (hit, ((m, pm), (m2, pm2)))))
                        break
            if best is None or cand[0] < best[0]:
                best = cand
        if best is not None:
            out.append(best[1])
    return out


def merge_pass(ops, codes, nq):
    ops = list(ops)
    stats = {"del": 0, "cy": 0, "m3": 0, "m4": 0}
    while True:
        hist, ALL = _simulate(ops, codes, nq)
        plan = _pairs(ops, hist, ALL, nq)
        kill = set()
        for p in plan:
            if p[0] == "del" and p[1] not in kill and p[2] not in kill:
                kill |= {p[1], p[2]}
                stats["del"] += 1
        if not kill:
            break
        ops = [o for k, o in enumerate(ops) if k not in kill]
    sel, used = [], set()
    for p in plan:
        if p[1] in used or p[2] in used:
            continue
        used |= {p[1], p[2]}
        sel.append(p)
    busy = {}                                   # target -> windows in which it is not a classical bit
    for p in sel:
        busy.setdefault(p[5], []).append((p[1], p[2]))
    rep, ins = {}, {}
    for kind, i, j, c, pc, t, extra in sel:
        if kind == "m3":
            (tau, q, neg), mm = extra
            if any(i2 < tau <= j2 for i2, j2 in busy.get(q, [])):
                kind, extra = "m4", mm             # the middle qubit is itself mid-merge there: keep two middle CX
        xt = [("x", (), (t,))] if pc else []
        head = [("h", (), (t,)), ("t", (), (t,)), ("cx", (), (c, t))] + xt + [("tdg", (), (t,))]
        tail = [("t", (), (t,)), ("cx", (), (c, t))] + xt + [("tdg", (), (t,)), ("h", (), (t,))]
        if kind == "cy":
            rep[i] = [("sdg", (), (t,)), ("cx", (), (c, t))] + xt + [("s", (), (t,))]
            rep[j] = []
        elif kind == "m3":
            (tau, q, neg), _ = extra
            rep[i], rep[j] = head, tail
            ins.setdefault(tau, []).extend([("cx", (), (q, t))] + ([("x", (), (t,))] if neg else []))
        else:
            (m, pm), (m2, pm2) = extra
            rep[i] = head + [("cx", (), (m, t))] + ([("x", (), (t,))] if pm else [])
            rep[j] = [("cx", (), (m2, t))] + ([("x", (), (t,))] if pm2 else []) + tail
        stats[kind] += 1
    out = []
    for k, o in enumerate(ops):
        out.extend(ins.get(k, []))
        out.extend(rep.get(k, [o]))
    return out, stats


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




def lower_explicit(ops):
    """rccx (polarities on the controls) -> H T CX(o,t) T+ CX(m,t) T CX(o,t) T+ H with a negated control as X on t after
    its CX; ops in (name, qs, param) form for peephole2."""
    out = []
    for name, params, qs in ops:
        if name != "rccx":
            out.append((name, qs, params[0] if params else None))
            continue
        pa, pb = _pol((name, params, qs))
        a, b, t = qs
        o, co, m, cm = b, pb, a, pa
        out += [("h", (t,), None), ("t", (t,), None), ("cx", (o, t), None)] + ([("x", (t,), None)] if co else [])
        out += [("tdg", (t,), None), ("cx", (m, t), None)] + ([("x", (t,), None)] if cm else [])
        out += [("t", (t,), None), ("cx", (o, t), None)] + ([("x", (t,), None)] if co else []) + [("tdg", (t,), None), ("h", (t,), None)]
    return out


STATS = {}          # merge statistics of the last build (diagnostic only)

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
    G.shared = plan_shared(list(classes))
    G.persist = {}
    for s in classes:
        class_factor(G, s, beta)
    finish(G)
    assert not G.vals[:, NREG:].any()
    ops = peephole(G.ops)
    ops, st = merge_pass(ops, [int(c) for c in G.codes], G.peak)
    STATS.update(st)
    ops = peephole2(lower_explicit(ops))
    b = Builder(spec)
    if G.peak > NREG:
        b.alloc(G.peak - NREG)
    for name, qs, par in ops:
        if par is None:
            getattr(b, name)(*qs)
        else:
            getattr(b, name)(par, *qs)
    return b
