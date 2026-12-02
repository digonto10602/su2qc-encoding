"""SUMMARY: F2-expreg r02's class frames, shared three-level literal flag chain and region-masked index multiplexors re-emitted with F1's merged relative-phase ANDs: every rccx becomes H T CX(o) T+ CX(m) T CX(o) T+ H with the outer control o chosen per ancilla by a DP over its uncompute/recompute sequence, the leaf chains of classes 10 and 14 start with one relative-phase 3-control AND (rc3x, outer = B node, uncomputed by its dagger), a commutation-aware cancellation pass plus the identity CX(a,t) CX(q,a) CX(a,t) = CX(q,a) CX(q,t) merges the class boundaries; one step-long AND of the pure corner literals lo0 = lo1 = 0; chain literal orders by coordinate descent on the emitted CX count; U_E fitted from oracle.electric_energies.
DISCOVERY: re-emitting F2-002's 83 rccx pairs as relative-phase ANDs whose outer control is chosen per ancilla by a DP over its compute/uncompute sequence (gain 2 when the outer is unchanged between an uncompute and the next recompute, 1 when one CX changes it) merges the boundaries 1028 -> 1004 CX, the identity CX(a,t) CX(q,a) CX(a,t) = CX(q,a) CX(q,t) after the merge gives 994, re-searched literal orders, the corner AND and two rc3x leaves 984; F2's frames, stages and dropped literals stay optimal under the merged cost (single-class and neighbouring-pair frame searches find nothing).
DISCOVERY: rc3x (qiskit RC3X, 6 CX) is symmetric in its two inner controls, but its relative phase depends on which control is outer and it is not self-inverse, so the uncompute must be its dagger with the same outer; an uncompute/recompute pair with an unchanged outer cancels both H T CX T+ H blocks (12 -> 8 CX, 6 if the first inner control is unchanged too), which beats the rccx chain (4 + 6) only in the 4-input leaf chains of classes 10 and 14.
DISCOVERY: two walls: consecutive class walks can never share one H sandwich on the pivot (every non-pivot frame row must be invariant under the class flip set, so a transition that avoids the pivot would need 15 independent rows in a 14-dimensional space), and a leaf node C shared by classes s, s+1 with one affine literal per class does not exist (no affine form is 1 on the union of the two pair sets yet non-constant on the B region, and the pair set of s is not affinely separable from that of s+1 inside the union).
"""
import bisect
import itertools
from collections import defaultdict

import numpy as np

from su2plaq.j1.compress import oracle
from su2plaq.j1.compress.builder import Builder

FAMILY = "F1-flagmux"
PARENT = "r02-F1-flagmux-002"

CORNERS = ((3, 0), (0, 1), (1, 2), (2, 3))      # corner c joins inner links (p, n); links 0..3 = b, r, t, l
NREG = 32
DAGGER = {"rc3x": "rc3xdg", "rc3xdg": "rc3x"}
MAXQ = 62
ZERO = 1e-12
# per class: index into frame_candidates(sig), the multiplexor stage, an f-level literal moved into the walk index and a
# relaxed-frame mode;
# found offline by coordinate descent on the total CX (then rotations) of the emulated step
FRAME_CHOICE = [15, 10, 36, 19, 48, 16, 21, 16, 15, 38, 14, 30, 12, 8, 14, 13]
STAGE = ['gmux', 'gmux', 'gmux', 'pair1', 'gmux', 'gmux', 'pair1', 'pair2', 'gmux', 'pair1', 'gmux', 'pair2', 'gmux_lin', 'pair2', 'pair2', 'c15']
DROP = {5: 0, 4: 0}
FLEX = [0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
# walk orders (Walsh masks over the stage index) of the index stages, found offline by greedy light-term support selection
# and a 2-opt tour; the angles on them are solved at build time from the oracle couplings (checked exact, else re-searched)
WALKS = {3: [0, 1, 5, 4, 6, 2, 10, 26, 24, 28, 20, 21, 17, 16, 18, 22, 30, 14, 12, 8], 4: [0, 1, 3, 2, 6, 4, 5, 7, 15, 11, 9, 13, 12, 14, 10, 8, 24, 16], 5: [0, 1, 3, 2, 6, 7, 5, 4, 20, 16, 24, 8], 6: [0, 1, 5, 4, 6, 2, 10, 26, 24, 28, 20, 21, 17, 16, 18, 22, 30, 14, 12, 8], 7: [0, 1, 17, 25, 24, 56, 36, 52, 60, 28, 20, 4, 12, 44, 40, 41, 33, 49, 48, 50, 34, 42, 58, 26, 18, 2, 10, 8], 9: [0, 1, 5, 4, 6, 2, 10, 26, 24, 28, 20, 21, 17, 16, 18, 22, 30, 14, 12, 8], 11: [0, 1, 17, 25, 24, 56, 36, 52, 60, 28, 20, 4, 12, 44, 40, 41, 33, 49, 48, 50, 34, 42, 58, 26, 18, 2, 10, 8], 13: [0, 1, 17, 25, 24, 56, 36, 52, 60, 28, 20, 4, 12, 44, 40, 41, 33, 49, 48, 50, 34, 42, 58, 26, 18, 2, 10, 8], 14: [0, 1, 17, 25, 24, 56, 36, 52, 60, 28, 20, 4, 12, 44, 40, 41, 33, 49, 48, 50, 34, 42, 58, 26, 18, 2, 10, 8], 15: [0, 1, 9, 8, 10, 2, 6, 4, 12, 14, 26, 24, 25, 17, 16, 18, 22, 20, 36, 32, 33, 34, 38, 66, 64, 65, 73, 72, 80, 81, 193, 129, 128, 192]}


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
            v[:, qs[2]] ^= v[:, qs[0]] & v[:, qs[1]]
        elif name in ("rc3x", "rc3xdg"):
            assert qs[3] >= 16
            v[:, qs[3]] ^= v[:, qs[0]] & v[:, qs[1]] & v[:, qs[2]]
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
            self.g(DAGGER.get(name, name), qs, params)

    def and_into(self, lits, use3=None):
        """AND of literals (qubit, required value) into a fresh ancilla by a chain of relative-phase ANDs: use3 is the
        list of step sizes (1: rccx(cur, next), 2: rc3x(next, next', outer cur)); default all 1; returns (result, temps)."""
        lits = list(lits)
        assert len(lits) >= 2
        steps = list(use3) if use3 else [1] * (len(lits) - 1)
        if sum(steps) != len(lits) - 1:
            steps = [1] * (len(lits) - 1)
        cur = lits[0]
        temps = []
        k = 1
        for st in steps:
            t = self.alloc()
            if st == 1:
                ins = (cur, lits[k])
                name = "rccx"
            else:
                ins = (lits[k], lits[k + 1], cur)
                name = "rc3x"
            k += st
            for q, val in ins:
                if not val:
                    self.g("x", (q,))
            self.g(name, tuple(q for q, val in ins) + (t,))
            for q, val in ins:
                if not val:
                    self.g("x", (q,))
            if cur is not lits[0]:
                temps.append(cur[0])
            cur = (t, 1)
        return cur[0], temps

    def and_pair(self, a, lit):
        """rccx of ancilla a (value 1) and literal (q, val) into a fresh ancilla."""
        t = self.alloc()
        q, val = lit
        if not val:
            self.g("x", (q,))
        self.g("rccx", (a, q, t))
        if not val:
            self.g("x", (q,))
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
        if ci:
            G.g("x", (K[i],))
        G.g("rccx", (f, K[i], a))
        if ci:
            G.g("x", (K[i],))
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
        if ci:
            G.g("x", (K[i],))
        G.g("rccx", (f, K[i], a))
        if ci:
            G.g("x", (K[i],))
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
    """class 15: e' = f AND [all o equal] (masked), o0 raw, popcount(J) = (parity, bit 1, bit 2) and of popcount(J xor o)
    bit 1 and the two pair carries, both counts raw and in place on the corner lo bits."""
    o = oforms(sig)
    pin = {mask_q(sig, P)}
    qu, pu = materialize(G, o[0] ^ o[1], pin)
    qw, pw = materialize(G, o[1] ^ o[2], pin)
    q0, p0 = materialize(G, o[0], pin)
    e, et = G.and_into([(f, 1), (qu, pu), (qw, pw)], use3=USE3.get(("E", 15)))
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
    G.g("x", (x[1],))
    G.g("rccx", (x[0], x[1], d01))             # y0 y1 = x0 and not(x1)
    G.g("x", (x[1],))
    G.g("cx", (x[1], x[3]))                    # x3 = y2 ^ y3
    G.g("rccx", (x[1], x[3], w2))
    G.g("x", (x[3],))
    G.g("rccx", (x[2], x[3], d23))             # y2 y3 = x2 and not(y2 ^ y3)
    G.g("x", (x[3],))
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
PERM = {('X', 3): [0, 2, 1], ('X', 7): [0, 2, 1], ('X', 8): [0, 3, 1, 2], ('X', 12): [0, 3, 1, 2]}
LENS = {}
FOREVER = [(4, 0), (5, 0)]      # pure corner literals lo_0 = lo_1 = 0 (corner bits never move): one AND for the whole step
USE_FOREVER = True
USE3 = {("X", 10): (2, 1), ("X", 14): (2, 1)}


def _perm(key, lits):
    LENS[key] = len(lits)
    p = PERM.get(key)
    if p is None or len(p) != len(lits):
        return lits
    return [lits[i] for i in p]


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
    P, F = frame_candidates(sig)[FRAME_CHOICE[s]]
    if FLEX[s]:
        F = flex_frame(G, s, sig, P, F, FLEX[s])
    G.set_frame(F)
    if keyA not in G.groups:
        G.start()
        q, temps = G.and_into(_perm(("A", keyA), list(plan[0])), use3=USE3.get(("A", keyA)))
        G.groups[keyA] = (q, G.stop(), temps)
        G.group_order.append(keyA)
    if keyB not in G.groups:
        G.start()
        q, temps = G.and_into(_perm(("B", keyB), [(G.groups[keyA][0], 1)] + plan[1]), use3=USE3.get(("B", keyB)))
        G.groups[keyB] = (q, G.stop(), temps)
        G.group_order.append(keyB)
    xl = list(plan[2])
    G.extra_raw = []
    if DROP.get(s) is not None and len(xl) >= 2:
        q_, v_ = xl.pop(DROP[s])
        G.extra_raw = [q_]
    xl_full = list(xl)
    if G.forever is not None and all(x in xl for x in FOREVER) and all(G.frame[q] == 1 << q for q, _ in FOREVER):
        xl = [x for x in xl if x not in FOREVER] + [(G.forever, 1)]
    G.start()
    f, ftemps = G.and_into(_perm(("X", s), [(G.groups[keyB][0], 1)] + xl), use3=USE3.get(("X", s)))
    frec = G.stop()
    G.litforms = [(F[q], v) for q, v in plan[0] + plan[1] + xl_full]
    STAGES[STAGE[s]](G, s, sig, f, beta, P)
    G.undo(frec)
    G.release(f)
    for x in reversed(ftemps):
        G.release(x)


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
    if name in ("rc3x", "rc3xdg"):
        return {qs[0]: "z", qs[1]: "z", qs[2]: "z", qs[3]: "o"}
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
        if op[0] in _SELFINV or op[0] in DAGGER:
            inv = (DAGGER.get(op[0], op[0]), op[1], op[2])
            j = len(out) - 1
            steps = 0
            while j >= 0 and steps < window:
                if out[j] is not None:
                    if out[j] == inv:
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


# ----------------------------------------------------------------------------------------------- relative-phase ANDs
import bisect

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


def rpeep_pass(ops):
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


def rpeep(ops):
    changed = True
    while changed:
        ops, changed = rpeep_pass(ops)
    return ops


def parse(ops):
    """ops (name, params, qs) -> items: ['g', (name, qs, par)] or ['and', controls, negations, target] for rccx / rc3x with
    the negating X gates around them absorbed."""
    items = []
    i, n = 0, len(ops)
    while i < n:
        name, params, qs = ops[i]
        if name in ("rccx", "rc3x", "rc3xdg"):
            items.append(["and", list(qs[:-1]), [0] * (len(qs) - 1), qs[-1], name == "rc3xdg"])
            i += 1
            continue
        if name == "x":
            j = i
            pre = []
            while j < n and ops[j][0] == "x" and len(pre) < 3:
                pre.append(ops[j][2][0])
                j += 1
            if j < n and ops[j][0] in ("rccx", "rc3x", "rc3xdg"):
                ctl = list(ops[j][2][:-1])
                k = j + 1
                post = []
                while k < n and ops[k][0] == "x" and len(post) < len(pre):
                    post.append(ops[k][2][0])
                    k += 1
                if sorted(pre) == sorted(post) and set(pre) <= set(ctl) and len(set(pre)) == len(pre):
                    items.append(["and", ctl, [int(c in pre) for c in ctl], ops[j][2][-1], ops[j][0] == "rc3xdg"])
                    i = k
                    continue
        items.append(["g", (name, tuple(qs), params[0] if params else None)])
        i += 1
    return items


def _perms(k):
    """orders of the controls: k = 2 -> (inner m, outer o); k = 3 -> (c1, c2, c3) with c3 the outer control."""
    if k == 2:
        return [(0, 1), (1, 0)]
    return [(0, 1, 2), (1, 0, 2)]          # the rc3x phase depends on which control is outer: keep it


def choose_outer(items):
    """per target: DP over the sequence of ANDs choosing the control order so that an uncompute followed by a recompute
    on the same target with a common outer control merges (rccx pair 6 -> 4 CX, rc3x pair 12 -> 8, 6 with a common
    first inner control, mixed 9 -> 7; 1 CX less if the outer is written by one CX in between)."""
    writes = defaultdict(list)
    for idx, it in enumerate(items):
        if it[0] == "g":
            name, qs, par = it[1]
            if name == "cx":
                writes[qs[1]].append((idx, True))
            elif name in ("x", "h"):
                writes[qs[0]].append((idx, False))
        else:
            writes[it[3]].append((idx, False))
    wpos = {q: [w[0] for w in lst] for q, lst in writes.items()}

    def nwrites(q, i, j):
        lst = wpos.get(q, [])
        a = bisect.bisect_right(lst, i)
        b = bisect.bisect_left(lst, j)
        if b - a == 0:
            return 0
        if b - a == 1 and writes[q][a][1]:
            return 1
        return 9

    def gain(it_i, pi, it_j, pj, i, j):
        ci = [it_i[1][x] for x in pi]
        cj = [it_j[1][x] for x in pj]
        if ci[-1] != cj[-1]:
            return 0
        wo = nwrites(ci[-1], i, j)
        if wo == 9:
            return 0
        if wo == 1:
            return 1
        if len(ci) == 2 and len(cj) == 2:
            if ci[0] == cj[0]:
                wm = nwrites(ci[0], i, j)
                return 6 if wm == 0 else (3 if wm == 1 else 2)
            return 2
        if len(ci) == 3 and len(cj) == 3:
            g = 4
            if ci[0] == cj[0] and nwrites(ci[0], i, j) == 0:
                g += 2
            return g
        return 2

    bytarget = defaultdict(list)
    for idx, it in enumerate(items):
        if it[0] == "and":
            bytarget[it[3]].append(idx)
    for t, lst in bytarget.items():
        best = {p: (0, [p]) for p in _perms(len(items[lst[0]][1]))}
        for k in range(1, len(lst)):
            i, j = lst[k - 1], lst[k]
            between_t = any((items[x][0] == "g" and t in items[x][1][1]) or (items[x][0] == "and" and (t in items[x][1] or t == items[x][3]))
                            for x in range(i + 1, j))
            nb = {}
            for pj in _perms(len(items[j][1])):
                cand = []
                for pi, (val, path) in best.items():
                    g = 0 if between_t else gain(items[i], pi, items[j], pj, i, j)
                    cand.append((val + g, path + [pj]))
                nb[pj] = max(cand, key=lambda v: v[0])
            best = nb
        choice = max(best.values(), key=lambda v: v[0])[1]
        for idx, p in zip(lst, choice):
            it = items[idx]
            it[1] = [it[1][x] for x in p]
            it[2] = [it[2][x] for x in p]
    return items


def _cxn(out, c, t, neg):
    out.append(("cx", (c, t), None))
    if neg:
        out.append(("x", (t,), None))


def expand(items):
    out = []
    for it in items:
        if it[0] == "g":
            out.append(it[1])
            continue
        _, ctl, neg, t, dag = it
        if len(ctl) == 2:
            (m, o), (cm, co) = ctl, neg
            out += [("h", (t,), None), ("t", (t,), None)]
            _cxn(out, o, t, co)
            out.append(("tdg", (t,), None))
            _cxn(out, m, t, cm)
            out.append(("t", (t,), None))
            _cxn(out, o, t, co)
            out += [("tdg", (t,), None), ("h", (t,), None)]
        elif dag:
            (c1, c2, c3), (n1, n2, n3) = ctl, neg
            out += [("h", (t,), None), ("t", (t,), None)]
            _cxn(out, c3, t, n3)
            out += [("tdg", (t,), None), ("h", (t,), None), ("t", (t,), None)]
            _cxn(out, c2, t, n2)
            out.append(("tdg", (t,), None))
            _cxn(out, c1, t, n1)
            out.append(("t", (t,), None))
            _cxn(out, c2, t, n2)
            out.append(("tdg", (t,), None))
            _cxn(out, c1, t, n1)
            out += [("h", (t,), None), ("t", (t,), None)]
            _cxn(out, c3, t, n3)
            out += [("tdg", (t,), None), ("h", (t,), None)]
        else:
            (c1, c2, c3), (n1, n2, n3) = ctl, neg
            out += [("h", (t,), None), ("t", (t,), None)]
            _cxn(out, c3, t, n3)
            out += [("tdg", (t,), None), ("h", (t,), None)]
            _cxn(out, c1, t, n1)
            out.append(("t", (t,), None))
            _cxn(out, c2, t, n2)
            out.append(("tdg", (t,), None))
            _cxn(out, c1, t, n1)
            out.append(("t", (t,), None))
            _cxn(out, c2, t, n2)
            out += [("tdg", (t,), None), ("h", (t,), None), ("t", (t,), None)]
            _cxn(out, c3, t, n3)
            out += [("tdg", (t,), None), ("h", (t,), None)]
    return out


def process(ops):
    return optimize(expand(choose_outer(parse(ops))))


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


def optimize(ops):
    ops = rpeep(ops)
    while True:
        ops2, ch = sandwich_pass(ops)
        if not ch:
            return ops
        ops = rpeep(ops2)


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
    G.forever = None
    if USE_FOREVER and len(classes) > 1:
        G.start()
        G.forever, _ = G.and_into(FOREVER)
        frec = G.stop()
    for s in classes:
        class_factor(G, s, beta)
    finish(G)
    if G.forever is not None:
        G.undo(frec)
        G.release(G.forever)
    assert not G.vals[:, NREG:].any()
    ops = peephole(G.ops)
    b = Builder(spec)
    if G.peak > NREG:
        b.alloc(G.peak - NREG)
    for name, qs, par in process(ops):
        if par is None:
            getattr(b, name)(*qs)
        else:
            getattr(b, name)(par, *qs)
    return b
