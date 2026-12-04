"""SUMMARY: relaxed-frame wrap with a 92-CX corner (F2-002: 108): F2's reflection + one multiplexed R_y on P1, but the slot stage is ONE Toffoli (P2 ^= L not P1, L = n2 + n1 + b2 W with W = [n = 2 mod 4] shared with the 3x3 flag F3 = Y W) and the R_y walk (16 CZ over X, T1, n0, n1, a2, b1) absorbs every single state left at P1 = 1 (angle +-pi) and the flipped lo = 1 pairs (angle theta - pi); the 3x3 block is ch(F3,P2) cx Toffoli ch(P2,P1) + one doubly controlled R_y (10 CX, found by exhaustive search) with J = 0 left one-hot on P2, so kappa = n - P1 - 2 P2 and the floor-J code need one Toffoli + 2 CX (no relabel); corners in two parallel waves; 1548 CX total.
DISCOVERY: In the slot stage only the k_p = 2 states of lo >= 1 contexts must move (P2 ^= L not P1, one Toffoli): the lo >= 1 pairs then sit on P1 in flipped order, which the reflection stage absorbs as R_y(theta - pi) once the Toffoli's own relative phase supplies the (-1)^(L k_p1) sign (s/sdg around rccx plus a Z on the L wire), and every single state left at P1 = 1 is absorbed as R_y(+-pi); F2's [lo = 2] gadget (6 CX) disappears and the walk stays at 16 CZ.
DISCOVERY: W = [n = 2 mod 4] = n1 not n0 (one rccx) instead of T = [n = 3] makes both L = n2 + n1 + b2 W and F3 = Y W single 3-CX Toffolis (4 CX less per corner than with T), and the one-hot cx(P2, P1) at the end of the slot stage cancels against the one at the start of the 3x3 block (P2 = 1 only on the 3x3 slot k_p = 2).
DISCOVERY: The 3x3 block (inputs 00, 10, 01) needs 10 CX at least over {ch(F3,.), ch(P2,P1), cx(P2,P1), cz, F3-Toffoli, single/doubly controlled R_y} (bidirectional search, main-stage Z fixed); its cheapest form leaves J = 0 on 01 (one-hot), and that one-hot code is exactly what the 5-CX floor-J code P2 ^= Y P1; P1 ^= P2; P2 ^= Y expects, so the F2/F1 relabel (4 CX) and one Toffoli of the J code vanish.
"""
FAMILY = "F1-transcoder"
PARENT = "r02-F2-relaxed-002"          # brief parent r02-F1-transcoder-002; corner rebuilt on F2-002's reflection stage

import math

import numpy as np

from su2plaq.j1.kswrap import oracle
from su2plaq.j1.kswrap.builder import Builder

PHI = 2.0 * math.atan2(math.sqrt(1.0 / 3.0), math.sqrt(2.0 / 3.0))     # Clebsch-Gordan angle, cos(phi / 2) = sqrt(2 / 3)
A3 = math.pi - PHI                 # 3x3 block rotation angle

# local wires of one corner: 0..8 = (a1, a2, b1, b2, P1, P2, N1, N2, frame Z); scratch 9..13
AP1, AP2, AN1, AN2, P1, P2, N1, N2, Z = range(9)
W, X, T1, Y, F3 = 9, 10, 11, 12, 13
N_SCRATCH = 5
_INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}


def inverse(ops):
    return [("rz", -op[1], op[2]) if op[0] == "rz" else (_INV.get(op[0], op[0]),) + tuple(op[1:]) for op in reversed(ops)]


def neg(w, ops):
    return [("x", w)] + ops + [("x", w)]


def tof3(a, b, t):
    return [("s", t), ("rccx", a, b, t), ("sdg", t)]


def ry(theta, q):
    return [("sdg", q), ("h", q), ("rz", theta, q), ("h", q), ("s", q)]


def mux(terms, wires, t):
    """prod over terms of R_y(w (-1)^(parity of the masked wires)) on t: Z-frame walk with cz (terms in walk order)"""
    ops, cur = [], 0
    for m, w in terms:
        d = cur ^ m
        ops += [("cz", wires[i], t) for i in range(len(wires)) if d >> i & 1]
        ops += ry(w, t)
        cur = m
    ops += [("cz", wires[i], t) for i in range(len(wires)) if cur >> i & 1]
    return ops


# ---- main multiplexed R_y on P1: angle per context (2 j_p, 2 j_n, n); a closed CZ walk, weights by least squares
TH = {0: (0, 0), 1: (1, 0), 2: (1, 1)}
TARGET = {(1, 0, 1): math.pi, (2, 0, 1): math.pi, (1, 1, 2): -math.pi, (1, 2, 3): -math.pi,   # single states left at P1 = 1
          (1, 1, 1): math.pi / 2, (2, 2, 1): math.pi / 2, (2, 2, 3): -math.pi / 2,
          (1, 2, 1): PHI, (1, 2, 2): math.pi - PHI, (2, 1, 1): math.pi - PHI, (2, 1, 2): PHI - math.pi}
MAIN_WIRES = (X, T1, N1, N2, AP2, AN1)
MAIN_WALK = (3, 5, 0, 4, 1, 2, 3, 1, 3, 4, 1, 0, 3, 5, 1, 2)


def main_key(p, q, n):
    a1, a2 = TH[p]
    b1, b2 = TH[q]
    x = a1 & b1
    return (x, x & (a2 ^ b2), n & 1, n >> 1 & 1, a2, b1)


def main_rotation():
    pts = {}
    for p in range(3):
        for q in range(3):
            for n in range(p + q + 1):
                k, t = main_key(p, q, n), TARGET.get((p, q, n), 0.0)
                assert abs(pts.get(k, t) - t) < 1e-12          # no two contexts with one key and two angles
                pts[k] = t
    v, verts = 0, [0]
    for b in MAIN_WALK:
        v ^= 1 << b
        verts.append(v)
    verts = sorted(set(verts))
    keys = list(pts)
    A = np.array([[(-1) ** bin(m & sum(bit << i for i, bit in enumerate(k))).count("1") for m in verts] for k in keys], float)
    th = np.array([pts[k] for k in keys])
    w, *_ = np.linalg.lstsq(A, th, rcond=None)
    assert np.abs(A @ w - th).max() < 1e-9
    wt = dict(zip(verts, w))
    ops, v = (ry(wt[0], P1) if abs(wt[0]) > 1e-12 else []), 0
    for b in MAIN_WALK:
        ops.append(("cz", MAIN_WIRES[b], P1))
        v ^= 1 << b
        if v and abs(wt[v]) > 1e-12:
            ops += ry(wt[v], P1)
    assert v == 0
    return ops


def ry_mux2(a, c0, c1, t):
    """R_y(a) on t when c0 = 1 and c1 = 0, identity otherwise (4 CZ)"""
    return mux([(1, -a / 4), (3, -a / 4), (2, a / 4)], [c0, c1], t) + ry(a / 4, t)


def corner():
    # A: adder.  N1 N2 Z = n = k_p + k_n (binary), P one-hot ([k_p = 1], [k_p = 2]).
    A = [("rccx", P2, N2, Z), ("sdg", Z), ("cx", N2, N1),
         ("cx", P2, P1), ("s", N2), ("rccx", N1, P1, N2), ("sdg", N2),
         ("cx", P2, N2), ("cx", P1, N1)]
    # S: slot stage.  W = [n = 2 mod 4]; Z <- L = n2 + n1 + b2 W; P2 ^= L not P1 (one Toffoli): every two-state
    # block is then a P1 pair with P2 = 0, P2 = 1 only on slot k_p = 2 of the 3x3 block, single states keep P2 = 0.
    wc = neg(N1, [("rccx", N1, N2, W)])
    l1 = [("cx", N2, Z), ("rccx", AN2, W, Z)]
    mid = [("x", P1), ("sdg", P2), ("rccx", Z, P1, P2), ("s", P2), ("x", P1), ("z", Z)]
    S = wc + l1 + mid + inverse(l1)
    # G: link flags (u = a2 + b2 on AN2, X = a1 b1, T1 = X u, Y = a2 b2), F3 = Y W (the 3x3 block)
    fl = [("cx", AP2, AN2)] + tof3(AP1, AN1, X) + tof3(X, AN2, T1) + neg(AN2, tof3(AP2, AN2, Y))
    f3 = [("rccx", Y, W, F3)]
    rot = [("z", P1)] + main_rotation()                                       # every 2x2 block: R_y(theta) Z on P1
    # 3x3 block (P1 P2 = 00, 10, 01 for k_p = 0, 1, 2): H on P2, swap 01 -> 11 -> ..., one doubly controlled R_y;
    # output J = 2, 1, 0 on 00, 10, 01 (J = 0 one-hot on P2)
    b3 = [("ch", F3, P2), ("cx", P2, P1), ("s", P2), ("rccx", P1, F3, P2), ("sdg", P2), ("ch", P2, P1)]
    b3 += ry_mux2(A3, F3, P1, P2) + [("s", P2)]
    G = fl + f3 + rot + b3 + inverse(f3) + inverse(wc)
    # C: kappa = n - delta (delta = P1 + 2 P2); J code: P2 ^= Y P1, P1 ^= P2, P2 ^= Y; P1 ^= [floor J_max >= 1] = X + u + T1
    C = [("cx", P1, N1), ("s", N2), ("rccx", N1, P1, N2), ("cx", P2, N2)]
    C += [("s", P2), ("rccx", Y, P1, P2), ("sdg", P2), ("cx", P2, P1), ("cx", Y, P2)]
    C += [("cx", X, P1), ("cx", AN2, P1), ("cx", T1, P1)]
    C += inverse(fl)
    return A + S + G + C


ORDER = (0, 2, 1, 3)           # opposite corners share no wire: (0, 2) run in parallel, then (1, 3)


def pre_ops(frame, scr):
    geo = oracle.corner_geometry()
    ops = [("z", w) for w in geo["sign_wires"]]
    tmpl = corner()
    smap = {0: scr[0:5], 2: scr[5:10], 1: scr[0:5], 3: scr[5:10]}
    for c in ORDER:
        (lp, _), (ln, _) = geo["corner_inner"][c]
        (p1, p2), (n1, n2) = geo["corner_wires"][c]
        wmap = [3 * lp, 12 + 3 * lp, 3 * ln, 12 + 3 * ln, p1, p2, n1, n2, frame[c]] + list(smap[c])
        for op in tmpl:
            ops.append(("rz", op[1], wmap[op[2]]) if op[0] == "rz" else (op[0],) + tuple(wmap[w] for w in op[1:]))
    return ops


def emit(b, ops):
    for op in ops:
        if op[0] == "rz":
            b.rz(op[1], op[2])
        else:
            getattr(b, op[0])(*op[1:])


def build(spec):
    b = Builder(spec)
    frame = b.alloc(4, "frame")
    scratch = b.alloc(2 * N_SCRATCH, "scratch")
    emit(b, pre_ops(frame, scratch))
    b.free(scratch)
    b.core(oracle.reference_basis_change()["sn_wire"])
    scratch = b.alloc(2 * N_SCRATCH, "scratch")
    emit(b, inverse(pre_ops(frame, scratch)))
    b.free(scratch)
    b.free(frame)
    return b
