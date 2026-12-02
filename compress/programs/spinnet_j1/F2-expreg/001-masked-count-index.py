"""SUMMARY: per class a CX frame (pivot + corner-orientation parities, mixed-corner triangle literal Jlo^o), a shared three-level flag tree (8 literals, XOR-merged where never jointly violated), then an index register of flag-masked corner-type count bits (orientation-parity collapse; popcounts of J and J&o for class 15) and a sparse Walsh walk on the pivot: 215 rotations instead of 376+.
DISCOVERY: every class coupling is sign(o) * C_s * prod_c h_type(o_c, J_c) with universal corner factors per corner type (00, mixed, 11), o_c = m_p xor m_n, sign = -1 iff all four o_c are equal; so it depends on o only through per-type counts of o_c = 1 and the sign, and an index of masked count bits needs 4/6/13/25/19 rotations for the 8(uniform)/8(mixed)/16/32/128-pair classes instead of 9/9/17/33/129 (class 15: index (f, all-equal, all-one, popcount(J), popcount(J and o) mod 4)).
DISCOVERY: masking every index bit with the class flag (f and x, 6 CX per bit) sends all non-flagged codes to one pattern, so the flag costs one extra Walsh term (Z_f) instead of doubling the support; index bits may be any form equal on flagged codes modulo the class literals.
DISCOVERY: among the 650 valid codes these literal pairs are never violated together: lo_b with not-Jhi of an adjacent (1,1) corner (odd classes), lo_r with not-Jhi_2 (s_r = s_t = 1), lo_l with not-Jhi_3 (s_t = s_l = 1), and links l, t with corner (t,l) are never all violated when s_t != s_l; their XOR forms replace two literals by one (one rccx less per merge).
"""
FAMILY = "F2-expreg"
PARENT = None

import numpy as np

from su2plaq.j1.compress import oracle
from su2plaq.j1.compress.builder import Builder

CORNERS = ((3, 0), (0, 1), (1, 2), (2, 3))      # corner c joins inner links (p, n); links 0..3 = b, r, t, l
NREG = 32
MAXQ = 62
# Walsh supports (ordered walks, masks over the stage index list), found offline by greedy light-term selection + 2-opt
# on the emulated index tables; the angles on them are solved at build time from the oracle couplings (numpy lstsq).
SUPPORTS = {0: [0, 1, 2, 4], 1: [0, 1, 2, 4, 12, 8], 2: [0, 1, 2, 4, 12, 8], 3: [0, 1, 2, 6, 4, 12, 28, 20, 22, 18, 16, 24, 8], 4: [0, 1, 2, 4, 12, 8], 5: [0, 1, 2, 4], 6: [0, 1, 2, 6, 4, 12, 28, 20, 22, 18, 16, 24, 8], 7: [0, 1, 2, 6, 4, 12, 8, 24, 56, 48, 50, 54, 38, 46, 42, 40, 32, 36, 52, 60, 28, 20, 22, 18, 16], 8: [0, 1, 2, 4, 12, 8], 9: [0, 1, 2, 6, 4, 12, 28, 20, 22, 18, 16, 24, 8], 10: [0, 1, 2, 4], 11: [0, 1, 2, 6, 4, 12, 8, 24, 56, 48, 50, 54, 38, 46, 42, 40, 32, 36, 52, 60, 28, 20, 22, 18, 16], 12: [0, 1, 2, 6, 4, 12, 28, 20, 22, 18, 16, 24, 8], 13: [0, 1, 2, 6, 4, 12, 8, 24, 56, 48, 50, 54, 38, 46, 42, 40, 32, 36, 52, 60, 28, 20, 22, 18, 16], 14: [0, 1, 2, 6, 4, 12, 8, 24, 56, 48, 50, 54, 38, 46, 42, 40, 32, 36, 52, 60, 28, 20, 22, 18, 16], 15: [0, 1, 2, 10, 8, 24, 16, 18, 20, 4, 36, 32, 160, 128, 192, 208, 200, 72, 66, 64]}
MERGE = True
# per class: index into frame_candidates(sig), chosen offline by dynamic programming over the CX cost of the transitions
FRAME_CHOICE = [13, 14, 9, 9, 14, 16, 21, 16, 8, 10, 13, 30, 12, 8, 14, 2]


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
        self.groups = {}                         # key -> (qubit, ops)
        self.group_order = []

    # ancillas
    def alloc(self):
        q = min(self.free)
        self.free.remove(q)
        self.peak = max(self.peak, q + 1)
        return q

    def release(self, q):
        assert not self.vals[:, q].any(), f"ancilla {q} dirty"
        self.free.append(q)

    # gates (emulated: x, cx, rccx, ccx; raw: anything on the pivot during a walk)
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
        elif name in ("rccx", "ccx"):
            assert qs[2] >= 16
            v[:, qs[2]] ^= v[:, qs[0]] & v[:, qs[1]]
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

    # AND of literals (qubit, required value) into a fresh ancilla; returns (result, temps)
    def and_into(self, lits):
        lits = list(lits)
        assert len(lits) >= 2
        cur = None
        temps = []
        for i in range(1, len(lits)):
            a = lits[0] if cur is None else (cur, 1)
            bq = lits[i]
            t = self.alloc()
            for q, val in (a, bq):
                if not val:
                    self.g("x", (q,))
            self.g("rccx", (a[0], bq[0], t))
            for q, val in (a, bq):
                if not val:
                    self.g("x", (q,))
            if cur is not None:
                temps.append(cur)
            cur = t
        return cur, temps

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

    def and_into_any(self, lits):
        if len(lits) >= 2:
            return self.and_into(lits)
        raise ValueError("single literal group")

    # frame synthesis: CX network taking the current data frame to `target` (16 row forms)
    def set_frame(self, target):
        cur = list(self.frame)
        # A: target rows expressed in current rows.  Solve via inverse of current.
        inv = _gf2_inv(cur)
        A = [_gf2_vecmat(t, inv) for t in target]      # A[i] = coefficients over current qubits
        ops = _synth(A)
        for c, t in ops:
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
    return inv          # rows: e_i = sum_j inv[i]_j rows[j]


def _gf2_vecmat(t, inv):
    # t as a form over original bits; express in the current rows: coefficient vector c with t = sum c_j rows[j]
    out = 0
    for i in range(16):
        if (t >> i) & 1:
            out ^= inv[i]
    return out


def _synth(A):
    """CX list (c, t) [t ^= c] realising the linear map with new_row_i = sum_j A[i]_j old_row_j."""
    A = list(A)
    n = len(A)
    ident = [1 << i for i in range(n)]
    seq = []                                    # row ops reducing A to identity: A[i] ^= A[j]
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
    if A != ident:                              # Gauss-Jordan fallback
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
def mask_q(s_sig, l):
    return l + 8 * s_sig[l]


def lit_q(s_sig, l):
    """literal of link l: (qubit, required value)."""
    return (8 + l, 0) if s_sig[l] == 0 else (l, 1)


def corner_type(s_sig, c):
    p, n = CORNERS[c]
    return (s_sig[p], s_sig[n])


def corner_lit(s_sig, c):
    t = corner_type(s_sig, c)
    if t == (0, 0):
        return (4 + c, 0)
    if t == (1, 1):
        return (12 + c, 0)
    return (4 + c, 0)            # mixed: qubit holds Jlo xor o_c in the class frame


def literal_plan(sig):
    """flag literals per level (A: links l, t + corner 3; B: link r + corner 2; X: link b + corners 0, 1) as
    (qubit, required value), with XOR merges where the valid codes never violate the merged literals together
    (see DISCOVERY): returns (A, B, X, mods) where mods are (qubit, extra form) to XOR into the class frame."""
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
    if MERGE:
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
    """cheapest form equal to F on flagged codes: F xor (sum of literal forms); returns (cost, coef, pol)."""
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
    """(qubit, pol): a data qubit whose value equals that of form F xor pol on every flagged code (F modulo the class
    literals), CX-accumulating into a non-pinned member if needed."""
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


def form_cost(frame, F, litforms=()):
    return _equiv(frame, F, list(litforms))[0] - 1


def frame_candidates(sig):
    m = [1 << mask_q(sig, l) for l in range(4)]
    out = []
    for P in (3, 0, 1, 2):
        others = [y for y in range(4) if y != P]
        for parts in _products([[z for z in range(4) if z != y] for y in others]):
            par = dict(zip(others, parts))
            ok = True
            for y in others:                       # tree check: follow parents to P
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


def _products(lists):
    if not lists:
        yield ()
        return
    for x in lists[0]:
        for rest in _products(lists[1:]):
            yield (x,) + rest


def choose_frame(G, sig, req):
    best = None
    for P, F in frame_candidates(sig):
        inv = _gf2_inv(G.frame)
        A = [_gf2_vecmat(t, inv) for t in F]
        pl = literal_plan(sig)
        lf = [(F[q], v) for q, v in pl[0] + pl[1] + pl[2]]
        c = len(_synth(A)) + 2 * sum(form_cost(F, r, lf) for r in req)
        if best is None or c < best[0]:
            best = (c, P, F)
    return best[1], best[2]


def oforms(sig):
    m = [1 << mask_q(sig, l) for l in range(4)]
    return [m[p] ^ m[n] for p, n in CORNERS]


# ----------------------------------------------------------------------------------------------- walk
def gray_order(k):
    return [i ^ (i >> 1) for i in range(1 << k)]


def solve_mux(G, s, p, idx, supp, beta):
    """angles on support `supp` (masks over idx) reproducing 2 beta g on the pairs of class s and 0 on all other valid codes."""
    pairs = oracle.class_pairs(G.spec, s)
    pos = {int(c): k for k, c in enumerate(G.codes)}
    need = np.zeros(len(G.codes))
    for a, b, v in pairs:
        need[pos[a]] = need[pos[b]] = 2.0 * beta * v
        diff = np.nonzero(G.vals[pos[a]] != G.vals[pos[b]])[0]
        assert list(diff) == [p], (s, a, b, diff)
    pats = np.zeros(len(G.codes), dtype=np.int64)
    for i, q in enumerate(idx):
        pats |= G.vals[:, q].astype(np.int64) << i
    table = {}
    for k in range(len(G.codes)):
        P = int(pats[k])
        if P in table:
            assert abs(table[P] - need[k]) < 1e-12, (s, P, table[P], need[k])
        else:
            table[P] = need[k]
    P = sorted(table)
    A = np.array([[(-1.0) ** bin(x & S).count("1") for S in supp] for x in P])
    y = np.array([table[x] for x in P])
    w, *_ = np.linalg.lstsq(A, y, rcond=None)
    assert np.abs(A @ w - y).max() < 1e-11, ("mux residual", s, np.abs(A @ w - y).max())
    return list(w), table


# ----------------------------------------------------------------------------------------------- stages
def gray_walk_ordered(G, p, idx, order, w):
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


def run_mux(G, s, p, idx, supp, beta):
    """angles solved for the unit coupling scale (beta = 1/2: angle = coupling) and multiplied by 2 beta, so the set of
    non-zero terms (the skeleton) does not depend on the angle pair."""
    w1, table = solve_mux(G, s, p, idx, supp, 0.5)
    G.last = (idx, table)
    w = [2.0 * beta * x if abs(x) > 1e-9 else 0.0 for x in w1]
    gray_walk_ordered(G, p, idx, supp, w)


# ---- stages: compute an index register (recorded), multiplex R_X on the pivot, uncompute
def stage_dense(G, s, sig, f, beta, P):
    """masked dense multiplexor: a_j = f and K_j for the pair coordinates K (o-forms on the mask qubits, J of (1,1) corners)."""
    p = mask_q(sig, P)
    K = [mask_q(sig, y) for y in range(4) if y != P]
    K += [4 + c for c in range(4) if corner_type(sig, c) == (1, 1)]
    G.start()
    a = []
    for q in K:
        t = G.alloc()
        G.g("rccx", (f, q, t))
        a.append(t)
    rec = G.stop()
    idx = a + [f]
    k = len(a)
    run_mux(G, s, p, idx, gray_order(k) + [1 << k], beta)
    G.undo(rec)
    for t in reversed(a):
        G.release(t)


def stage_uniform(G, s, sig, f, beta, P):
    """8-pair classes whose four corners have one type (0, 5, 10): the coupling takes 3 values, set by
    e = [all corner orientations equal] and o0 -> index (f, e', t') with e' = f and e, t' = e' and o0; 4 rotations."""
    p = mask_q(sig, P)
    o = oforms(sig)
    G.start()
    pin = {p}
    qu, pu = materialize(G, o[0] ^ o[1], pin)
    qw, pw = materialize(G, o[1] ^ o[2], pin)
    q0, p0 = materialize(G, o[0], pin)
    e, et = G.and_into([(f, 1), (qu, pu), (qw, pw)])
    tt = G.and_pair(e, (q0, 1 ^ p0))
    rec = G.stop()
    idx = [f, e, tt]
    run_mux(G, s, p, idx, SUPPORTS.get(s, [0, 1, 2, 4]), beta)
    G.undo(rec)
    for x in [tt, e] + et[::-1]:
        G.release(x)


def popcount4(G, x, full=True):
    """in-place weight of the four ancilla bits x: (bit0, bit1[, bit2]) qubits and the added ancillas (full=False: mod 4)."""
    c01, c23, w = G.alloc(), G.alloc(), G.alloc()
    G.g("rccx", (x[0], x[1], c01))
    G.g("cx", (x[0], x[1]))
    G.g("rccx", (x[2], x[3], c23))
    G.g("cx", (x[2], x[3]))
    G.g("rccx", (x[1], x[3], w))
    G.g("cx", (x[1], x[3]))
    G.g("cx", (c01, w))
    G.g("cx", (c23, w))
    if not full:
        return [x[3], w], [c01, c23, w]
    z = G.alloc()
    G.g("rccx", (c01, c23, z))
    return [x[3], w, z], [c01, c23, w, z]


def stage_c15(G, s, sig, f, beta, P):
    """class 15 (all corners (1,1)): coupling = sign * 2 * 6^(-n1/2) * (2/3)^(nJ0/2) * 2^nJ1, a function of the corner type
    (e, t) and the counts nJ = #J_c, nJ1 = #(J_c and o_c) -> index (f, e', t', nJ, nJ1 mod 4), 19 rotations."""
    p = mask_q(sig, P)
    o = oforms(sig)
    G.start()
    anc = []
    a = []
    for c in range(4):
        t = G.alloc(); anc.append(t); a.append(t)
        G.g("rccx", (f, 4 + c, t))
    bb = []
    pin = {p}
    for c in range(4):
        q, pq = materialize(G, o[c], pin)
        t = G.and_pair(a[c], (q, 1 ^ pq)); anc.append(t); bb.append(t)
        pin.discard(q)
    pin = {p}
    qu, pu = materialize(G, o[0] ^ o[1], pin)
    qw, pw = materialize(G, o[1] ^ o[2], pin)
    q0, p0 = materialize(G, o[0], pin)
    e, et = G.and_into([(f, 1), (qu, pu), (qw, pw)])
    anc += et + [e]
    tt = G.and_pair(e, (q0, 1 ^ p0)); anc.append(tt)
    ca, an = popcount4(G, a)
    cb, bn = popcount4(G, bb, full=False)
    anc += an + bn
    rec = G.stop()
    idx = [f, e, tt] + ca + cb
    run_mux(G, s, p, idx, SUPPORTS.get(s, list(range(1 << len(idx)))), beta)
    G.undo(rec)
    for x in sorted(set(anc), reverse=True):
        G.release(x)


def _types(sig):
    ty = [corner_type(sig, c) for c in range(4)]
    mixed = [c for c in range(4) if ty[c][0] != ty[c][1]]
    c11 = [c for c in range(4) if ty[c] == (1, 1)]
    c00 = [c for c in range(4) if ty[c] == (0, 0)]
    return mixed, c11, c00


def stage_collapsed(G, s, sig, f, beta, P):
    """index of the corner-type counts: the coupling depends on the orientations o_c only through the number of o = 1
    corners of each type (and the sign = all equal), and on J_c of (1,1) corners weighted by o_c.  Pairs of corners of one
    type whose orientations differ are collapsed with one masked parity bit fv = f and not(o_x xor o_y)."""
    p = mask_q(sig, P)
    o = oforms(sig)
    mixed, c11, c00 = _types(sig)
    G.start()
    pin = {p}
    anc = []
    if len(c11) == 0:                      # classes 1, 2, 4, 8: adjacent mixed pair (d, d'), adjacent 00 pair (c, c')
        d, d2 = mixed
        cc = c00[0]
        qv, pv = materialize(G, o[d] ^ o[d2], pin)
        fv = G.and_pair(f, (qv, pv)); anc.append(fv)
        qd, pd = materialize(G, o[d], pin)
        y = G.and_pair(fv, (qd, 1 ^ pd)); anc.append(y)
        qc, pc = materialize(G, o[cc], pin)
        z = G.and_pair(fv, (qc, 1 ^ pc)); anc.append(z)
        idx = [f, fv, y, z]
    elif len(c11) == 1:                    # classes 3, 6, 9, 12: mixed corners opposite, (1,1) corner c*, 00 corner opposite
        d, d2 = mixed
        cs = c11[0]
        qv, pv = materialize(G, o[d] ^ o[d2], pin)
        fv = G.and_pair(f, (qv, pv)); anc.append(fv)
        qs, ps = materialize(G, o[cs], pin)
        x1 = G.and_pair(f, (qs, 1 ^ ps)); anc.append(x1)
        qd, pd = materialize(G, o[d], pin)
        z = G.and_pair(fv, (qd, 1 ^ pd)); anc.append(z)
        jj = G.alloc(); anc.append(jj); G.g("rccx", (f, 4 + cs, jj))
        idx = [f, fv, x1, z, jj]
    else:                                  # classes 7, 11, 13, 14: adjacent (1,1) pair (c, c'), adjacent mixed pair (d, d')
        c1, c2 = c11
        d = mixed[0]
        qv, pv = materialize(G, o[c1] ^ o[c2], pin)
        fv = G.and_pair(f, (qv, pv)); anc.append(fv)
        qc, pc = materialize(G, o[c1], pin)
        y = G.and_pair(f, (qc, 1 ^ pc)); anc.append(y)
        qd, pd = materialize(G, o[d], pin)
        z = G.and_pair(fv, (qd, 1 ^ pd)); anc.append(z)
        j1 = G.alloc(); anc.append(j1); G.g("rccx", (f, 4 + c1, j1))
        j2 = G.alloc(); anc.append(j2); G.g("rccx", (f, 4 + c2, j2))
        idx = [f, fv, y, z, j1, j2]
    rec = G.stop()
    supp = SUPPORTS.get(s)
    if supp is None:
        supp = list(range(1 << len(idx)))
    run_mux(G, s, p, idx, supp, beta)
    G.undo(rec)
    for x in sorted(set(anc), reverse=True):
        G.release(x)


STAGES = {"dense": stage_dense, "c15": stage_c15, "uniform": stage_uniform, "collapsed": stage_collapsed}
STAGE = {15: "c15", 0: "uniform", 5: "uniform", 10: "uniform", **{c: "collapsed" for c in (1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14)}}


def stage_req(name, sig):
    o = oforms(sig)
    if name == "uniform":
        return [o[0] ^ o[1], o[1] ^ o[2], o[0]]
    if name == "c15":
        return o + [o[0] ^ o[1], o[1] ^ o[2]]
    if name == "collapsed":
        mixed, c11, c00 = _types(sig)
        if len(c11) == 0:
            return [o[mixed[0]] ^ o[mixed[1]], o[mixed[0]], o[c00[0]]]
        if len(c11) == 1:
            return [o[mixed[0]] ^ o[mixed[1]], o[c11[0]], o[mixed[0]]]
        return [o[c11[0]] ^ o[c11[1]], o[c11[0]], o[mixed[0]]]
    return []


# ----------------------------------------------------------------------------------------------- class factor
def class_factor(G, s, beta):
    sig = oracle.class_order()[s]
    b, r, t, l = range(4)
    keyA = ("A", sig[t], sig[l])
    keyB = ("B", sig[r], sig[t], sig[l])
    need = [keyA, keyB]
    for key in reversed(list(G.group_order)):
        if key not in need:
            q, rec, temps = G.groups.pop(key)
            G.group_order.remove(key)
            G.undo(rec)
            G.release(q)
            for x in reversed(temps):
                G.release(x)
    name = STAGE.get(s, "dense")
    plan = literal_plan(sig)
    if FRAME_CHOICE is not None:
        P, F = frame_candidates(sig)[FRAME_CHOICE[s]]
    else:
        P, F = choose_frame(G, sig, stage_req(name, sig))
    G.set_frame(F)
    if keyA not in G.groups:
        G.start()
        q, temps = G.and_into_any(plan[0])
        G.groups[keyA] = (q, G.stop(), temps)
        G.group_order.append(keyA)
    if keyB not in G.groups:
        G.start()
        q, temps = G.and_into([(G.groups[keyA][0], 1)] + plan[1])
        G.groups[keyB] = (q, G.stop(), temps)
        G.group_order.append(keyB)
    G.start()
    f, ftemps = G.and_into([(G.groups[keyB][0], 1)] + plan[2])
    frec = G.stop()
    G.litforms = [(F[q], v) for q, v in plan[0] + plan[1] + plan[2]]
    STAGES[name](G, s, sig, f, beta, P)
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
_SELFINV = {"x", "cx", "rccx", "ccx", "h", "cz"}


def _roles(op):
    name, _, qs = op
    if name == "cx":
        return {qs[0]: "z", qs[1]: "x"}
    if name == "x":
        return {qs[0]: "x"}
    if name in ("rz", "p", "z", "s", "sdg", "t", "tdg"):
        return {qs[0]: "z"}
    if name in ("rccx", "ccx"):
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
    E = np.asarray(oracle.electric_energies(G.spec), dtype=float)
    X = np.array([[(int(c) >> q) & 1 for q in (0, 1, 2, 3, 8, 9, 10, 11)] for c in G.codes], dtype=float)
    coef, *_ = np.linalg.lstsq(X, E, rcond=None)
    assert np.abs(X @ coef - E).max() < 1e-12
    for q, cf in zip((0, 1, 2, 3, 8, 9, 10, 11), coef):
        G.raw("p", (q,), (-alpha * cf,))


def build(spec):
    G = Gen(spec)
    alpha, beta = float(spec.alpha), float(spec.beta)
    if spec.kind in ("step", "UE"):
        electric(G, alpha)
    if spec.kind in ("step", "UB"):
        classes = range(16)
    elif spec.kind == "class":
        classes = [spec.sigma]
    else:
        classes = []
    for s in classes:
        class_factor(G, s, beta)
    finish(G)
    assert not G.vals[:, NREG:].any()
    ops = peephole(G.ops)
    b = Builder(spec)
    if G.peak > NREG:
        b.alloc(G.peak - NREG)
    for name, params, qs in ops:
        getattr(b, name)(*params, *qs)
    return b
