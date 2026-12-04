"""SUMMARY: r03-F1-transcoder-003 (1548 CX, 92-CX corner, 14 synthesised rotations per corner) with the 3x3 block's doubly controlled R_y split around the main walk: the block's Clifford/Toffoli prefix (ch, cx, Toffoli, ch; it acts only on j_p = j_n = 1, n = 2 states, where the main multiplexor is the identity) moves in front of the main R_y walk, and the 4-rotation multiplexor over (F3, P1) is walked 0 -> F3 -> F3+P1 -> P1 -> 0 so its first two rotations touch only (P2, F3) and run in parallel with the 10-rotation walk on P1; same gates, CX, T and rotations, shorter Clifford+T critical path.
DISCOVERY: The 3x3 block cannot drop to 2 rotations at equal CX: a 2-rotation (marked) phi step needs a single-parity marker that is 1 exactly on the pair, and the only parities of the block-only wires are P2 and F3 + P2, so J = 2 and J = 0 leave on a P1 pair; a meet-in-the-middle search over cx/Toffoli on (P1, P2, N1, N2, Z, Y) shows the 10-CX kappa + floor-J stage exists only for the codes J2 = 00, J1 = 10 (J0 = 01 or 11), every other block output code needs >= 11 CX (the P2-marked codes >= 12), so the marked block costs >= 21 CX against 20.
DISCOVERY: The main R_y multiplexor needs 10 non-Clifford rotations on (X, T1, n0, n1, a2, b1) even with all 64 masks allowed (Z/32 elimination with component signs, greedy over the 16 feasible phi cosets): mod 8 the odd masks must realise g = [2-state sector] = X n0 + T1 n1, which is no single product of affine forms on the 27 contexts (any 12 available wires), and the mod-16 cubic terms forbid putting the phi-pair odd part on the phi coset; W = [n = 2 mod 4] admits 9 rotations but its support needs a 28-CZ walk.
"""
FAMILY = "F1-transcoder"
PARENT = "r03-F1-transcoder-003"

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


def ry_mux2_split(a, c0, c1, t):
    """ry_mux2 walked 0 -> c0 -> c0+c1 -> c1 -> 0: part 1 touches only (t, c0), part 2 starts with cz(c1, t)"""
    part1 = ry(a / 4, t) + [("cz", c0, t)] + ry(-a / 4, t)
    part2 = [("cz", c1, t)] + ry(-a / 4, t) + [("cz", c0, t)] + ry(a / 4, t) + [("cz", c1, t)]
    return part1, part2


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
    # 3x3 block (P1 P2 = 00, 10, 01 for k_p = 0, 1, 2): H on P2, swap 01 -> 11 -> ..., one doubly controlled R_y;
    # output J = 2, 1, 0 on 00, 10, 01 (J = 0 one-hot on P2)
    b3 = [("ch", F3, P2), ("cx", P2, P1), ("s", P2), ("rccx", P1, F3, P2), ("sdg", P2), ("ch", P2, P1)]
    m1, m2 = ry_mux2_split(A3, F3, P1, P2)
    # b3 prefix acts on block states only (main multiplexor angle 0 there), so it commutes with the main walk;
    # m1 touches only (P2, F3) and runs beside the walk on P1
    G = fl + f3 + [("z", P1)] + b3 + m1 + main_rotation() + m2 + [("s", P2)] + inverse(f3) + inverse(wc)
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
