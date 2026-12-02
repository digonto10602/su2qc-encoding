"""Independent reference for the M12 (j_max = 1) acceptance tests (LOCKED; numpy / scipy / sympy only, no project imports).

Electric basis of one Kogut-Susskind link truncated at j_max = 1 (docs/METHODS.md §3, §14): states |j, m_L, m_R>,
j in {0, 1/2, 1}, m descending, 1 + 4 + 9 = 14 states, local index in the order (j ascending, m_L descending,
m_R descending).  Link operator (multiplication by D^{1/2}_{ab}(U), projected to j <= 1), colour index 0 <-> +1/2:
    <j' mL' mR'| U_ab |j mL mR> = sqrt((2j+1)/(2j'+1)) C(1/2 a, j mL | j' mL') C(1/2 b, j mR | j' mR'),
Clebsch-Gordan coefficients from sympy (exact, Condon-Shortley phase).  Generators L_a = -J_a^T on m_L (link starts at the
corner), R_a = +J_a on m_R (link ends at the corner).  Geometry (docs/METHODS.md §1): inner links b, r, t, l = 0..3,
outer links o_0..o_7 = 4..11; corner c has the ends CORNER_ENDS[c] = ((link, end), ...), the first two are the inner pair
in the order (p(c), n(c)) of the loop: c0 (l, b), c1 (b, r), c2 (r, t), c3 (t, l).
Plaquette  W = Tr(U_b U_r U_t^dag U_l^dag)  on the four inner links (14^4 = 38 416, link 0 least significant).
Planner prototypes: scratch/planner/j1/proto_counts.py, proto_ref.py (2026-12-02; reports/research/403).
"""
from __future__ import annotations

import functools
import itertools
import math

import numpy as np
import scipy.sparse as sp

SPINS = (0.0, 0.5, 1.0)
D = 14
N_INNER_ELECTRIC = D ** 4
# corner ends: (link, 'L' = link starts here / 'R' = link ends here); inner pair first, in loop order (p, n)
CORNER_INNER = (((3, "L"), (0, "L")), ((0, "R"), (1, "L")), ((1, "R"), (2, "R")), ((2, "L"), (3, "R")))
CORNER_OUTER = (((4, "R"), (5, "R")), ((6, "L"), (7, "R")), ((8, "L"), (9, "L")), ((10, "R"), (11, "L")))
CORNER_LINKS = ((0, 3, 4, 5), (0, 1, 6, 7), (1, 2, 8, 9), (2, 3, 10, 11))   # same sets, the order of the production tables

# Golden counts (planner, scratch/planner/j1/proto_counts.json and proto_ref.json, commit e40e917; the first and the fifth
# also in refs/su2_plaquette_truncations_encodings.md §5: 65,250 and 33,083,923; closed = 2 j_max + 1).
COUNTS_J1 = {"dim": 65250, "closed": 3, "link_strings": 23667, "ambiguous": 14640, "far_end_weighted": 33083923,
             "inner_labels": 650, "outer_patterns": 3281, "max_states_per_outer_pattern": 152}
COUNTS_HALF = {"dim": 433, "closed": 2, "link_strings": 256, "ambiguous": 95, "far_end_weighted": 17362,
               "inner_labels": 47, "outer_patterns": 128, "max_states_per_outer_pattern": 17}
COMPONENT_HIST_J1 = {1: 217, 2: 43, 3: 33, 4: 28, 5: 16, 6: 2, 7: 4, 8: 2}     # connected components of K_inner(1), by size
CLASS_PAIRS_J1 = {(0, 0, 0, 0): 8, (1, 0, 0, 0): 8, (0, 1, 0, 0): 8, (1, 1, 0, 0): 16, (0, 0, 1, 0): 8, (1, 0, 1, 0): 8,
                  (0, 1, 1, 0): 16, (1, 1, 1, 0): 32, (0, 0, 0, 1): 8, (1, 0, 0, 1): 16, (0, 1, 0, 1): 8, (1, 1, 0, 1): 32,
                  (0, 0, 1, 1): 16, (1, 0, 1, 1): 32, (0, 1, 1, 1): 32, (1, 1, 1, 1): 128}   # sigma = (s_b, s_r, s_t, s_l); total 376
# class order of the magnetic layer: index s = s_b + 2 s_r + 4 s_t + 8 s_l ascending; class 0 acts first
CLASS_ORDER = tuple(sorted(itertools.product((0, 1), repeat=4), key=lambda s: s[0] + 2 * s[1] + 4 * s[2] + 8 * s[3]))


# ----------------------------------------------------------------------------------------------------------- link algebra
def m_values(j: float) -> list[float]:
    return [j - k for k in range(int(round(2 * j + 1)))]


STATES = [(j, mL, mR) for j in SPINS for mL in m_values(j) for mR in m_values(j)]
INDEX = {s: i for i, s in enumerate(STATES)}
J_OF = np.array([s[0] for s in STATES])


@functools.lru_cache(maxsize=None)
def cg(j1, m1, j2, m2, J, M) -> float:
    """<j1 m1 j2 m2 | J M> from sympy (exact), as a float."""
    from sympy import Rational
    from sympy.physics.wigner import clebsch_gordan
    r = lambda x: Rational(int(round(2 * x)), 2)
    return float(clebsch_gordan(r(j1), r(j2), r(J), r(m1), r(m2), r(M)))


def triangle(a: float, b: float, c: float) -> bool:
    return abs(a - b) - 1e-9 <= c <= a + b + 1e-9 and abs(round(a + b + c) - (a + b + c)) < 1e-9


def spin_matrices(j: float) -> list[np.ndarray]:
    d = int(round(2 * j + 1))
    m = np.array(m_values(j))
    Jp = np.zeros((d, d), dtype=complex)
    for k in range(1, d):
        Jp[k - 1, k] = math.sqrt(j * (j + 1) - m[k] * (m[k] + 1))
    return [(Jp + Jp.conj().T) / 2, (Jp - Jp.conj().T) / 2j, np.diag(m).astype(complex)]


@functools.lru_cache(maxsize=None)
def link_U():
    """U[a][b], 14 x 14, a, b in (0 -> +1/2, 1 -> -1/2)."""
    col = (0.5, -0.5)
    U = [[np.zeros((D, D)) for _ in range(2)] for _ in range(2)]
    for (j, mL, mR), k in INDEX.items():
        for jp in SPINS:
            if abs(abs(jp - j) - 0.5) > 1e-9:
                continue
            for a, ca in enumerate(col):
                for b, cb in enumerate(col):
                    key = (jp, mL + ca, mR + cb)
                    if key in INDEX:
                        U[a][b][INDEX[key], k] += math.sqrt((2 * j + 1) / (2 * jp + 1)) * cg(0.5, ca, j, mL, jp, mL + ca) * cg(0.5, cb, j, mR, jp, mR + cb)
    return U


@functools.lru_cache(maxsize=None)
def link_generators():
    """(L[a], R[a]) 14 x 14: L_a = -J_a^T on the m_L index, R_a = +J_a on the m_R index."""
    L = [np.zeros((D, D), dtype=complex) for _ in range(3)]
    R = [np.zeros((D, D), dtype=complex) for _ in range(3)]
    for j in SPINS:
        S = spin_matrices(j)
        mv = m_values(j)
        for a in range(3):
            La = -S[a].T
            for p, x in enumerate(mv):
                for q, y in enumerate(mv):
                    for z in mv:
                        L[a][INDEX[(j, y, z)], INDEX[(j, x, z)]] += La[q, p]
                        R[a][INDEX[(j, z, y)], INDEX[(j, z, x)]] += S[a][q, p]
    return L, R


@functools.lru_cache(maxsize=None)
def plaquette_W() -> sp.csr_matrix:
    """W = sum_{a b c e} U_b[a,b] U_r[b,c] (U_t[e,c])^dag (U_l[a,e])^dag as a sparse 38 416 x 38 416 matrix."""
    U = [[sp.csr_matrix(x) for x in row] for row in link_U()]
    W = sp.csr_matrix((D ** 4, D ** 4))
    for a, b, c, e in itertools.product(range(2), repeat=4):
        W = W + sp.kron(U[a][e].T, sp.kron(U[e][c].T, sp.kron(U[b][c], U[a][b], format="csr"), format="csr"), format="csr")
    return W.tocsr()


def embed_inner(op: np.ndarray, link: int) -> sp.csr_matrix:
    """op on inner link `link` (0..3) as a sparse operator on the 14^4 inner space."""
    mats = [sp.identity(D, format="csr")] * 4
    mats[link] = sp.csr_matrix(op)
    return sp.kron(mats[3], sp.kron(mats[2], sp.kron(mats[1], mats[0], format="csr"), format="csr"), format="csr")


def inner_gauss(c: int, a: int) -> sp.csr_matrix:
    """Inner part of the Gauss generator G^a_c (the two inner ends of corner c) on the 14^4 inner space."""
    L, R = link_generators()
    return sum(embed_inner((L if end == "L" else R)[a], link) for link, end in CORNER_INNER[c])


def spin_projector_inner(sigma) -> sp.csr_matrix:
    """Pi_sigma on the 14^4 inner space: link l carries j in {sigma_l / 2, sigma_l / 2 + 1/2}."""
    diags = [np.isin(J_OF, (s / 2, s / 2 + 0.5)).astype(float) for s in sigma]
    return sp.diags(np.kron(diags[3], np.kron(diags[2], np.kron(diags[1], diags[0]))), format="csr")


# ---------------------------------------------------------------------------------------- inner-label states (electric)
@functools.lru_cache(maxsize=None)
def pair_vector(ja: float, ea: str, jb: float, eb: str, J: float) -> np.ndarray:
    """Highest-weight state (Casimir J(J+1), G^z = +J) of the two ends (ja, ea), (jb, eb) under their Gauss generators;
    (2ja+1) x (2jb+1) array over the two m indices; phase: first non-zero component positive."""
    da, db = int(round(2 * ja + 1)), int(round(2 * jb + 1))
    gen = lambda j, e: [(-S.T if e == "L" else S) for S in spin_matrices(j)]
    Ga, Gb = gen(ja, ea), gen(jb, eb)
    G = [np.kron(Ga[a], np.eye(db)) + np.kron(np.eye(da), Gb[a]) for a in range(3)]
    A = sum(g @ g for g in G) - J * (J + 1) * np.eye(da * db)
    B = G[2] - J * np.eye(da * db)
    w, v = np.linalg.eigh(A.conj().T @ A + B.conj().T @ B)
    assert w[0] < 1e-10 and (len(w) == 1 or w[1] > 1e-6), "pair state not unique"
    vec = v[:, 0]
    p = int(np.argmax(np.abs(vec) > 1e-9))
    vec = vec * (abs(vec[p]) / vec[p])
    assert np.abs(vec.imag).max() < 1e-12
    return vec.real.reshape(da, db)


def inner_label_state(label) -> tuple[np.ndarray, np.ndarray]:
    """|(j_b, j_r, j_t, j_l); J_0..J_3, M_c = +J_c> in the 14^4 electric basis: product over the corners of pair vectors
    (every link end belongs to exactly one corner).  Returns (keys, amps)."""
    js, Js = label
    v = [pair_vector(js[CORNER_INNER[c][0][0]], CORNER_INNER[c][0][1], js[CORNER_INNER[c][1][0]], CORNER_INNER[c][1][1], Js[c])
         for c in range(4)]
    # indices: link b (a, A) = (m_L, m_R), r (b, B), t (c, C), l (d, E);  c0 (l.L, b.L), c1 (b.R, r.L), c2 (r.R, t.R), c3 (t.L, l.R)
    T = np.einsum("da,Ab,BC,cE->aAbBcCdE", v[0], v[1], v[2], v[3])
    nz = np.argwhere(np.abs(T) > 1e-14)
    dims = [int(round(2 * j + 1)) for j in js]
    off = [INDEX[(j, m_values(j)[0], m_values(j)[0])] for j in js]
    keys = np.zeros(len(nz), dtype=np.int64)
    for l in range(4):
        keys += (off[l] + nz[:, 2 * l] * dims[l] + nz[:, 2 * l + 1]) * D ** l
    return keys, T[tuple(nz.T)]


def label_matrix(labels) -> sp.csr_matrix:
    rows, cols, vals = [], [], []
    for k, lab in enumerate(labels):
        kk, aa = inner_label_state(lab)
        rows.append(kk)
        cols.append(np.full(len(kk), k))
        vals.append(aa)
    return sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(D ** 4, len(labels)))


def K_reference(labels) -> dict:
    """Electric-basis reference of H_B = -(W + W^dag) on the inner labels: {'K', 'gram', 'leak', 'herm'}."""
    W = plaquette_W()
    Psi = label_matrix(labels)
    WP = W @ Psi
    A = (Psi.T @ WP).toarray()
    norms = np.asarray(WP.multiply(WP).sum(axis=0)).ravel()
    return {"K": -(A + A.T), "gram": (Psi.T @ Psi).toarray(), "leak": float(np.abs(norms - (A ** 2).sum(axis=0)).max()),
            "herm": float(abs(W - W.T).max())}


def sign_gauge(A: np.ndarray, B: np.ndarray, tol: float = 1e-9) -> tuple[np.ndarray, float]:
    """Signs d (+-1) with A = diag(d) B diag(d), propagated along a spanning forest of the non-zero pattern of B;
    returns (d, max |A - D B D|)."""
    n = len(B)
    d = np.zeros(n)
    for root in range(n):
        if d[root]:
            continue
        d[root] = 1.0
        stack = [root]
        while stack:
            i = stack.pop()
            for j in np.flatnonzero(np.abs(B[i]) > tol):
                if not d[j]:
                    d[j] = d[i] * (1.0 if A[i, j] * B[i, j] > 0 else -1.0)
                    stack.append(j)
    return d, float(np.abs(A - d[:, None] * B * d[None, :]).max())


# ------------------------------------------------------------------------------------------------- counting (independent)
def enumerate_counts(jmax: float) -> dict:
    """Corner-fusion count over all link-spin assignments: n_c = |T(j_a, j_b) ∩ T(j_1, j_2)|, J <= 2 j_max."""
    spins = [k / 2 for k in range(int(round(2 * jmax)) + 1)]
    Jv = [k / 2 for k in range(int(round(4 * jmax)) + 1)]
    T = {(a, b): frozenset(J for J in Jv if triangle(a, b, J)) for a in spins for b in spins}
    nc = {(a, b, x, y): len(T[(a, b)] & T[(x, y)]) for a in spins for b in spins for x in spins for y in spins}
    out = {"dim": 0, "closed": 0, "link_strings": 0, "ambiguous": 0, "far_end_weighted": 0}
    per_outer: dict = {}
    for j in itertools.product(spins, repeat=12):
        n = 1
        for links in CORNER_LINKS:
            n *= nc[tuple(j[i] for i in links)]
            if not n:
                break
        if not n:
            continue
        out["dim"] += n
        out["link_strings"] += 1
        out["ambiguous"] += n > 1
        out["closed"] += n if not any(j[4:]) else 0
        out["far_end_weighted"] += n * int(round(np.prod([2 * x + 1 for x in j[4:]])))
        per_outer[j[4:]] = per_outer.get(j[4:], 0) + n
    out["inner_labels"] = sum(int(np.prod([len(T[(j[p[0][0]], j[p[1][0]])]) for p in CORNER_INNER]))
                              for j in itertools.product(spins, repeat=4))
    out["outer_patterns"] = len(per_outer)
    out["max_states_per_outer_pattern"] = max(per_outer.values())
    return out


def transfer_count(jmax: float) -> int:
    """Tr M^4 with M[j_p, j_n] = sum over the outer pair of |T(j_p, j_n) ∩ T(j_1, j_2)| (the four corners form a ring)."""
    spins = [k / 2 for k in range(int(round(2 * jmax)) + 1)]
    Jv = [k / 2 for k in range(int(round(4 * jmax)) + 1)]
    M = np.array([[sum(sum(1 for J in Jv if triangle(a, b, J) and triangle(x, y, J)) for x in spins for y in spins)
                   for b in spins] for a in spins], dtype=object)
    P = M.dot(M)
    return int(np.trace(P.dot(P)))


# ------------------------------------------------------------------------------------------------- codes (thermometer)
def inner_code(label) -> int:
    """16-bit data code of an inner label (docs/METHODS.md §14.4): bit l = [j_l >= 1/2], bit 4+c = [floor(J_c) >= 1],
    bit 8+l = [j_l = 1], bit 12+c = [floor(J_c) = 2]."""
    js, Js = label[0][:4], label[1]
    code = 0
    for l, j in enumerate(js):
        code |= int(j >= 0.5) << l | int(j == 1.0) << (8 + l)
    for c, J in enumerate(Js):
        f = int(math.floor(J + 1e-9))
        code |= int(f >= 1) << (4 + c) | int(f == 2) << (12 + c)
    return code


def full_code(label) -> int:
    """32-bit code of a full label: inner code + outer bits 16+k = [j_{o_k} >= 1/2], 24+k = [j_{o_k} = 1]."""
    code = inner_code(label)
    for k, j in enumerate(label[0][4:]):
        code |= int(j >= 0.5) << (16 + k) | int(j == 1.0) << (24 + k)
    return code


def class_projector(labels, sigma) -> np.ndarray:
    """Diagonal 0/1 vector of Pi_sigma on a list of inner labels."""
    return np.array([all(lab[0][l] in (sigma[l] / 2, sigma[l] / 2 + 0.5) for l in range(4)) for lab in labels], dtype=float)


def electric_diagonal(labels) -> np.ndarray:
    """sum over the four inner links of j (j + 1)."""
    return np.array([sum(j * (j + 1) for j in lab[0][:4]) for lab in labels])


# ------------------------------------------------------------------------------- 12-link electric vectors (keys base 14)
def apply_link(keys, amps, link: int, M: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(M on the local index of `link`) applied to a COO vector over key = sum_i s_i 14^i; coalesced."""
    keys = np.asarray(keys, dtype=np.int64)
    amps = np.asarray(amps, dtype=np.complex128)
    p = D ** link
    s = (keys // p) % D
    ok, oa = [], []
    for r, c in zip(*np.nonzero(np.abs(M) > 0)):
        sel = s == c
        if sel.any():
            ok.append(keys[sel] + (int(r) - int(c)) * p)
            oa.append(M[r, c] * amps[sel])
    if not ok:
        return np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.complex128)
    return coalesce(np.concatenate(ok), np.concatenate(oa))


def coalesce(keys, amps) -> tuple[np.ndarray, np.ndarray]:
    uk, inv = np.unique(keys, return_inverse=True)
    ua = np.zeros(len(uk), dtype=np.complex128)
    np.add.at(ua, inv, amps)
    return uk, ua


def gauss_residual(keys, amps) -> float:
    """max over corners c and a = x, y, z of || G^a_c psi ||, G^a_c = sum over the four ends (L for 'L', R for 'R')."""
    L, R = link_generators()
    worst = 0.0
    for c in range(4):
        for a in range(3):
            parts = [apply_link(keys, amps, link, (L if end == "L" else R)[a]) for link, end in CORNER_INNER[c] + CORNER_OUTER[c]]
            _, v = coalesce(np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts]))
            worst = max(worst, float(np.linalg.norm(v)))
    return worst


def apply_W(keys, amps) -> tuple[np.ndarray, np.ndarray]:
    """(W (x) 1_outer) on a 12-link COO vector, term by term."""
    U = link_U()
    ok, oa = [], []
    for a, b, c, e in itertools.product(range(2), repeat=4):
        k, v = apply_link(keys, amps, 3, U[a][e].T)
        k, v = apply_link(k, v, 2, U[e][c].T)
        k, v = apply_link(k, v, 1, U[b][c])
        k, v = apply_link(k, v, 0, U[a][b])
        ok.append(k)
        oa.append(v)
    return coalesce(np.concatenate(ok), np.concatenate(oa))


def overlap(k1, a1, k2, a2) -> complex:
    """<1|2> of two COO vectors."""
    common, i1, i2 = np.intersect1d(k1, k2, return_indices=True)
    return complex(np.vdot(np.asarray(a1)[i1], np.asarray(a2)[i2]))
