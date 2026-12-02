"""SUMMARY: Value-flag circuit per class: pivot ladder plus 0-4 in-place GF(2) parity checks make the class predicate an AND of 8 single-bit literals (link and corner literals shared across 4- and 2-class blocks); below the flag a DP-chosen tree of offset value flags (one RZZ(flag, pivot) per coupling value), splits and flag-conditioned Walsh multiplexors; every angle = beta x oracle coupling.
DISCOVERY: In post-ladder coordinates the pair set of every class is an affine GF(2) subspace of dimension log2(#pairs) that contains no valid unpaired code, so at most 2 parity checks (4 for classes 5 and 10) formed in place by CNOTs turn the class predicate into an AND of single-bit literals (class 5 tree: about 130 -> 60 CX).
DISCOVERY: With the checks every class flag needs at most 8 literals (4 link + up to 4 corner/check); link literals of links l, t are stable over 4-class blocks and of r over 2-class blocks, corner literals d7 (s 0-3), d15 (s 12-15), d6 (s 0,1 and 8,9), d14 (s 6,7 and 14,15) are shared too, so one AND hierarchy of flags is kept alive across classes.
DISCOVERY: Offset value flags (one RZZ on the flag with the branch's dominant coupling, corrections below it) are chosen by the CX+rotation DP in 11 of 16 classes; the step needs 410 rotations at 1320 CX (312 rotations at 1477 CX with a heavier rotation weight)."""
import numpy as np

from su2plaq.j1.compress import oracle
from su2plaq.j1.compress.builder import Builder

FAMILY = "F3-valueflags"
PARENT = None

# Per class s: (pivot qubit, parity checks formed in place after the pivot ladder as (target bit, bit mask),
#               (shared literals of the 4-class block, of the 2-class block, of the class), tree below the class flag).  Tree nodes (structure only; every angle is solved at build time
# from oracle.class_pairs and spec.beta):
#   ("z",)                    no rotation on this branch (only zero-coupling codes or no valid code)
#   ("l",)                    value flag: all pairs of the branch have one coupling v -> exp(-i beta v a Z_p), 2 CX, 1 rotation
#   ("s", q, t0, t1)          split on data bit q (relative-phase Toffoli into a fresh ancilla; the q = 0 child reuses it via CX)
#   ("m", K, sup)             Walsh multiplexor on bits K conditioned on the node flag (terms Z_T Z_p and Z_a Z_T Z_p, T in sup)
#   ("a", K, pol, corr, sup)  Walsh multiplexor on b_j = a AND (K_j xor pol_j) (terms Z_T(b) Z_p, T in sup)
PLAN = {0: (3, (), (((7, 0),), ((6, 0),), ()), ('s', 4, ('s', 5, ('o', 1, ('s', 1, ('m', (0, 2), (0, 1, 2, 3)), ('z',))), ('z',)), ('z',))),
 1: (3, ((1, 50),), (((7, 0),), ((6, 0),), ()), ('s', 1, ('m', (2, 4, 5, 8), (0, 2, 5, 6, 7, 9, 11, 12, 14)), ('z',))),
 2: (9, ((0, 33), (2, 68)), (((7, 0),), (), ()),
     ('s', 0, ('s', 2, ('s', 4, ('m', (3, 5, 6), (0, 1, 2, 3, 4, 5, 6, 7)), ('z',)), ('z',)), ('z',))),
 3: (9, ((2, 68), (3, 280)), (((7, 0),), (), ()),
     ('s', 2,
      ('s', 3, ('s', 13, ('o', 3, ('a', (4, 5, 6, 8), 0, False, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15))), ('z',)), ('z',)),
      ('z',))),
 4: (10, ((1, 66), (3, 136)), ((), (), ()),
     ('s', 1, ('s', 3, ('s', 4, ('s', 5, ('m', (0, 6, 7), (0, 1, 2, 3, 4, 5, 6, 7)), ('z',)), ('z',)), ('z',)), ('z',))),
 5: (10, ((1, 66), (3, 136), (4, 400), (5, 352)), ((), (), ()),
     ('s', 1, ('s', 3, ('s', 4, ('s', 5, ('o', 69, ('s', 8, ('m', (6, 7), (0, 1, 2, 3)), ('z',))), ('z',)), ('z',)), ('z',)), ('z',))),
 6: (10, ((0, 545), (3, 136)), ((), ((14, 0),), ()),
     ('s', 0,
      ('s', 3, ('s', 4, ('o', 6, ('a', (5, 6, 7, 9), 0, False, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15))), ('z',)), ('z',)),
      ('z',))),
 7: (10, ((3, 136), (4, 400)), ((), ((14, 0),), ()),
     ('s', 3,
      ('s', 4,
       ('s', 13,
        ('s', 8, ('o', 7, ('a', (5, 6, 7, 9), 0, False, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15))),
         ('m', (5, 6, 9), (0, 1, 2, 3, 5, 6))),
        ('z',)),
       ('z',)),
      ('z',))),
 8: (11, ((0, 17), (2, 132)), ((), ((6, 0),), ()),
     ('s', 0, ('s', 2, ('s', 5, ('m', (1, 4, 7), (0, 1, 2, 3, 4, 5, 6, 7)), ('z',)), ('z',)), ('z',))),
 9: (11, ((1, 290), (2, 132)), ((), ((6, 0),), ()),
     ('s', 1,
      ('s', 2, ('s', 12, ('o', 9, ('a', (4, 5, 7, 8), 0, False, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15))), ('z',)), ('z',)),
      ('z',))),
 10: (11, ((0, 17), (2, 132), (5, 560), (6, 704)), ((), (), ()),
      ('s', 0, ('s', 2, ('s', 5, ('s', 6, ('o', 26, ('s', 9, ('m', (4, 7), (0, 1, 2, 3)), ('z',))), ('z',)), ('z',)), ('z',)), ('z',))),
 11: (11, ((2, 132), (6, 704)), ((), (), ()),
      ('s', 2,
       ('s', 6,
        ('s', 12,
         ('s', 13,
          ('s', 9, ('o', 11, ('a', (4, 5, 7, 8), 0, False, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15))),
           ('m', (4, 5, 8), (0, 1, 2, 3, 5, 6))),
          ('z',)),
         ('z',)),
        ('z',)),
       ('z',))),
 12: (10, ((0, 2065), (1, 66)), (((15, 0),), (), ()),
      ('s', 0,
       ('s', 1, ('s', 5, ('o', 12, ('a', (4, 6, 7, 11), 0, False, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15))), ('z',)),
        ('z',)),
       ('z',))),
 13: (10, ((1, 66), (5, 352)), (((15, 0),), (), ()),
      ('s', 1,
       ('s', 5,
        ('s', 12,
         ('s', 8, ('o', 13, ('a', (4, 6, 7, 11), 0, False, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15))),
          ('m', (4, 7, 11), (0, 1, 2, 3, 5, 6))),
         ('z',)),
        ('z',)),
       ('z',))),
 14: (9, ((0, 33), (4, 2096)), (((15, 0),), ((14, 0),), ()),
      ('s', 0,
       ('s', 4,
        ('s', 11, ('o', 14, ('a', (5, 6, 7, 10), 0, False, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15))),
         ('m', (6, 7, 10), (0, 1, 2, 3, 5, 6))),
        ('z',)),
       ('z',))),
 15: (9, (), (((15, 0),), ((14, 0),), ()),
      ('s', 12,
       ('s', 13,
        ('a', (4, 5, 6, 7, 8, 10, 11), 0, True,
         (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34,
          35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66,
          67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98,
          99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124,
          125, 126, 127)),
        ('z',)),
       ('z',)))}

# Re-synthesised CNOT blocks between consecutive classes of the step (inverse checks + inverse ladder of class s - 1, ladder +
# checks of class s; index 16 = after class 15).  Used only if the block realises the same GF(2) linear map.
BLOCKS = {2: ((3, 8), (3, 1), (9, 3), (9, 0), (6, 2), (5, 1), (5, 0), (4, 1), (3, 2)),
 4: ((10, 3), (10, 1), (10, 0), (9, 8), (9, 2), (7, 3), (6, 2), (6, 1), (4, 3), (8, 3)),
 6: ((9, 0), (10, 9), (8, 5), (8, 4), (10, 8), (10, 1), (7, 4), (6, 5), (6, 1), (5, 0)),
 10: ((11, 9), (11, 8), (11, 0), (7, 6), (5, 1), (4, 5), (4, 0), (9, 6), (9, 5), (8, 1)),
 12: ((9, 6), (11, 9), (11, 8), (11, 2), (11, 0), (10, 11), (10, 1), (7, 6), (7, 2), (4, 0), (6, 1)),
 14: ((8, 5), (10, 8), (10, 1), (9, 10), (9, 0), (6, 5), (6, 1), (10, 11), (11, 4), (5, 4), (5, 0))}


def _gray_rank(m):
    r = 0
    while m:
        r ^= m
        m >>= 1
    return r


class _Emitter:
    def __init__(self, b, spec):
        self.b = b
        self.spec = spec
        self.beta = float(spec.beta)
        self.codes = [int(c) for c in oracle.codes(spec)]
        self.valid = set(self.codes)

    # ---------------------------------------------------------------- class function after the pivot ladder
    def class_function(self, s, p):
        mask_bits = [l + 8 * ((s >> l) & 1) for l in range(4)]
        M = sum(1 << q for q in mask_bits)
        lad = lambda x: x ^ ((M ^ (1 << p)) if (x >> p) & 1 else 0)
        F, paired = {}, set()
        for a, c, g in oracle.class_pairs(self.spec, s):
            if a ^ c != M:
                raise ValueError("pair is not a fixed XOR mask")
            r = lad(a) & ~(1 << p)
            F[r] = float(g)
            paired |= {a, c}
        for z in self.valid - paired:
            r = lad(z) & ~(1 << p)
            if r in F:
                raise ValueError("unpaired code collides with a pair after the ladder")
            F[r] = 0.0
        return F, mask_bits

    # ---------------------------------------------------------------- parity-network phase polynomial on p
    def phase_terms(self, terms, qubits, p):
        """terms: {mask over qubits: rz angle}; applies prod exp(-i angle/2 Z_mask Z_p), restores p."""
        b = self.b
        cur = 0
        for m in sorted(terms, key=_gray_rank):
            if m == 0:
                raise ValueError("constant term in parity network")
            d = cur ^ m
            for i, q in enumerate(qubits):
                if (d >> i) & 1:
                    b.cx(q, p)
            b.rz(terms[m], p)
            cur = m
        for i, q in enumerate(qubits):
            if (cur >> i) & 1:
                b.cx(q, p)

    def solve(self, tab, m, sup):
        N = 1 << m
        idx = sorted(tab)
        A = np.array([[(-1.0) ** bin(t & k).count("1") for t in sup] for k in idx])
        y = np.array([tab[k] for k in idx])
        c, *_ = np.linalg.lstsq(A, y, rcond=None)
        if len(idx) and np.abs(A @ c - y).max() > 1e-11:
            raise ValueError("Walsh support does not reproduce the couplings")
        return dict(zip(sup, c))

    # ---------------------------------------------------------------- tree
    def node(self, t, a, S, p):
        b, beta = self.b, self.beta
        kind = t[0]
        if kind == "z":
            if any(abs(v) > 1e-12 for v in S.values()):
                raise ValueError("zero branch holds a pair")
            return
        if kind == "l":
            v = next(iter(S.values()))
            if abs(v) < 1e-12 or any(abs(w - v) > 1e-12 for w in S.values()):
                raise ValueError("leaf is not a single non-zero value")
            self.const += beta * v
            self.phase_terms({1: -beta * v}, [a], p)
            return
        if kind == "o":
            v = S[t[1]]
            self.const += beta * v
            self.phase_terms({1: -beta * v}, [a], p)
            S2 = {r: (0.0 if abs(w - v) < 1e-12 else w - v) for r, w in S.items()}
            self.node(t[2], a, S2, p)
            return
        if kind == "s":
            q, t0, t1 = t[1], t[2], t[3]
            S1 = {r: v for r, v in S.items() if (r >> q) & 1}
            S0 = {r: v for r, v in S.items() if not (r >> q) & 1}
            if t0[0] != "z" and t1[0] != "z":
                c = b.alloc(1, "split")[0]
                b.rccx(a, q, c)
                self.node(t1, c, S1, p)
                b.cx(a, c)
                self.node(t0, c, S0, p)
                b.cx(a, c)
                b.rccx(a, q, c)
                b.free(c)
            elif t1[0] != "z":
                self.node(t0, None, S0, p)
                c = b.alloc(1, "and")[0]
                b.rccx(a, q, c)
                self.node(t1, c, S1, p)
                b.rccx(a, q, c)
                b.free(c)
            else:
                self.node(t1, None, S1, p)
                c = b.alloc(1, "and")[0]
                b.x(q)
                b.rccx(a, q, c)
                b.x(q)
                self.node(t0, c, S0, p)
                b.x(q)
                b.rccx(a, q, c)
                b.x(q)
                b.free(c)
            return
        K = list(t[1])
        m = len(K)
        tab = {}
        for r, v in S.items():
            k = sum(((r >> q) & 1) << i for i, q in enumerate(K))
            if k in tab and abs(tab[k] - v) > 1e-12:
                raise ValueError("multiplexor bits do not determine the coupling")
            tab[k] = v
        if kind == "m":
            sup = list(t[2])
            co = self.solve(tab, m, sup)
            terms = {}
            for T, cT in co.items():
                if abs(cT) < 1e-15:
                    continue
                if T:
                    terms[T] = terms.get(T, 0.0) + beta * cT
                else:
                    self.const += beta * cT
                terms[T | (1 << m)] = terms.get(T | (1 << m), 0.0) - beta * cT
            self.phase_terms(terms, K + [a], p)
            return
        if kind == "a":
            pol, corr, sup = t[2], t[3], list(t[4])
            tab2 = {k ^ pol: v for k, v in tab.items()}
            if not corr:
                if abs(tab2.get(0, 0.0)) > 1e-12:
                    raise ValueError("polarity pattern holds a pair")
                tab2[0] = 0.0
            co = self.solve(tab2, m, sup)
            bs = b.alloc(m, "amux")
            for i, q in enumerate(K):
                if (pol >> i) & 1:
                    b.x(q)
                b.rccx(a, q, bs[i])
                if (pol >> i) & 1:
                    b.x(q)
            terms = {}
            for T, cT in co.items():
                if abs(cT) < 1e-15:
                    continue
                if T:
                    terms[T] = 2 * beta * cT
                else:
                    self.const += 2 * beta * cT
            self.phase_terms(terms, bs, p)
            for i, q in reversed(list(enumerate(K))):
                if (pol >> i) & 1:
                    b.x(q)
                b.rccx(a, q, bs[i])
                if (pol >> i) & 1:
                    b.x(q)
            b.free(bs)
            if corr:
                phi0 = tab[pol]
                self.const += -2 * beta * phi0 + beta * phi0
                self.phase_terms({1: -beta * phi0}, [a], p)
            return
        raise ValueError(f"unknown node {kind!r}")


def _link_lit(s, l):
    return (l, 1) if (s >> l) & 1 else (8 + l, 0)


def _ladder(s, p):
    return [(p, l + 8 * ((s >> l) & 1)) for l in range(4) if l + 8 * ((s >> l) & 1) != p]


def _checks(rows):
    """In-place parity checks: bit t <- parity of the bits of mask h (h contains t and no other target)."""
    return [(j, t) for t, h in rows for j in range(16) if (h >> j) & 1 and j != t]


def _apply_rows(r, rows):
    out = r
    for t, h in rows:
        out = (out & ~(1 << t)) | ((bin(r & h).count("1") & 1) << t)
    return out


def _linmap(cxs):
    M = [1 << i for i in range(16)]
    for c, t in cxs:
        M[t] ^= M[c]
    return M


def _block(spec, i, cxs):
    short = _cancel(cxs)
    if spec.kind in ("step", "UB") and i in BLOCKS and _linmap(BLOCKS[i]) == _linmap(cxs) and len(BLOCKS[i]) < len(short):
        return list(BLOCKS[i])
    return short


def _cancel(cxs):
    """Peephole: remove pairs of equal CX that commute with every CX between them."""
    out = list(cxs)
    changed = True
    while changed:
        changed = False
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                if out[j] == out[i]:
                    del out[j], out[i]
                    changed = True
                    break
                ci, ti = out[i]
                cj, tj = out[j]
                if ci == tj or ti == cj:
                    break
            if changed:
                break
    return out


def _electric(b, spec):
    """U_E = exp(-i alpha E) with E linear in the data bits on the valid codes (fit from the oracle energies)."""
    codes = [int(c) for c in oracle.codes(spec)]
    E = np.asarray(oracle.electric_energies(spec), float)
    qs = [l for l in range(4)] + [8 + l for l in range(4)]
    A = np.array([[1.0] + [float((c >> q) & 1) for q in qs] for c in codes])
    w, *_ = np.linalg.lstsq(A, E, rcond=None)
    if np.abs(A @ w - E).max() > 1e-12:
        raise ValueError("electric energy is not linear in the link bits")
    for q, wq in zip(qs, w[1:]):
        if abs(wq) > 1e-15:
            b.p(-float(spec.alpha) * wq, q)


def build(spec) -> Builder:
    b = Builder(spec)
    em = _Emitter(b, spec)
    if spec.kind == "step":
        _electric(b, spec)
        classes = list(range(16))
    elif spec.kind == "class":
        classes = [int(spec.sigma)]
    elif spec.kind == "UE":
        _electric(b, spec)
        return b
    elif spec.kind == "UB":
        classes = list(range(16))
    else:
        raise ValueError(spec.kind)
    pending = []           # inverse ladder of the previous class, merged with the next ladder
    held = []              # shared flag levels kept across classes: [(key, ancillas, and-pairs)]
    for s in classes:
        p, rows, (e4, e2, e1), tree = PLAN[s]
        lit = {l: _link_lit(s, l) for l in range(4)}
        lv = [(lit[3], lit[2]) + tuple(e4), (lit[1],) + tuple(e2)]
        want = [tuple(lv[0]), tuple(lv[0]) + tuple(lv[1])]
        # drop stale shared levels (their literal bits never move during the classes that share them)
        while held and [h[0] for h in held] != want[:len(held)]:
            _uncompute_level(b, held.pop())
        for c, t in _block(spec, s, pending + _ladder(s, p) + _checks(rows)):
            b.cx(c, t)
        pending = []
        # new shared levels (literals of class s are not mask bits of class s, so the ladder left them unchanged)
        while len(held) < 2:
            i = len(held)
            held.append(_compute_level(b, want[i], held[-1][1][-1] if held else None, lv[i]))
        own = _compute_level(b, None, held[-1][1][-1], (lit[0],) + tuple(e1))
        F0, _ = em.class_function(s, p)
        F = {_apply_rows(r, rows): v for r, v in F0.items()}
        if len(F) != len(F0):
            raise ValueError("check transform is not injective on the codes")
        allv = list(lit.values()) + list(e4) + list(e2) + list(e1)
        S = {r: v for r, v in F.items() if all(((r >> q) & 1) == val for q, val in allv)}
        if any(v != 0.0 for r, v in F.items() if r not in S):
            raise ValueError("a pair fails the class literals")
        b.h(p)
        em.const = 0.0
        em.node(tree, own[1][-1], S, p)
        if em.const != 0.0:
            b.rz(em.const, p)
        b.h(p)
        _uncompute_level(b, own)
        pending = list(reversed(_checks(rows))) + list(reversed(_ladder(s, p)))
    while held:
        _uncompute_level(b, held.pop())
    for c, t in _block(spec, 16, pending):
        b.cx(c, t)
    return b


def _compute_level(b, key, top, lits):
    """Chain of relative-phase Toffolis: AND of `top` (ancilla or None) and the literals, one fresh ancilla per step."""
    xs = ([top] if top is not None else []) + list(lits)
    anc, pairs = [], []
    cur = xs[0]
    for y in xs[1:]:
        t = b.alloc(1, "flag")[0]
        _and(b, cur, y, t)
        anc.append(t)
        pairs.append((cur, y))
        cur = t
    return (key, anc, pairs)


def _uncompute_level(b, level):
    _, anc, pairs = level
    for t, (x, y) in reversed(list(zip(anc, pairs))):
        _and(b, x, y, t)
        b.free(t)


def _and(b, x, y, t):
    """t ^= x AND y (relative-phase Toffoli, self-inverse); x, y each an ancilla qubit (int) or a data literal (q, val)."""
    flips = [v[0] for v in (x, y) if isinstance(v, tuple) and not v[1]]
    qx = x[0] if isinstance(x, tuple) else x
    qy = y[0] if isinstance(y, tuple) else y
    for q in flips:
        b.x(q)
    b.rccx(qx, qy, t)
    for q in flips:
        b.x(q)
