"""SUMMARY: relaxed-frame corner transform at 108 CX (F3's 124): the four 2-state rotation blocks become ONE multiplexed R_y on P1 after a global Z (every 2x2 CG block is a reflection R_y(theta) Z), its angle a sparse 11-term Walsh series over the live link flags (X = a1 b1, T1 = X (a2+b2), N1, N2, a2, b1) walked with 16 CZ; theta = -pi on the j_n = 0 sectors absorbs the j_n = 0 branch of the slot index; the 3x3 block is two doubly controlled R_y (4 CZ each) plus one AND move; frame code keeps kappa = n - delta and reads [floor J_max >= 1] = X + u + T1 (3 CX) from the live flags.
DISCOVERY: In the slot basis with the left-end signs applied, every two-state Clebsch-Gordan sector of a j <= 1 corner is a reflection [[c, s], [s, -c]] = R_y(theta) Z with theta in {pi/2, phi, pi - phi}; one unconditional Z plus a uniformly controlled R_y replaces all sector flags (K, FT, FH, FB), and an angle of -pi on single-state sectors (a classical X with the right sign) can absorb part of a preceding classical correction (here the j_n = 0 slot-index gadget, 3 CX).
DISCOVERY: The relaxed (Schur) frame does not remove the frame-code stage: (delta, n) is link-dependent, so kappa = J - M must be formed from link data before the core; kappa = n - delta (5 CX) stayed the cheapest, and garbage = gamma(M) on the F bits only moves cost into the code stage.
DISCOVERY: A multiplexed R_y over 5-6 binary flags is a sparse Walsh-fit problem: minimise support by exact enumeration/MILP (here 9-11 terms), then order the terms by a Gray-type walk; merging an extra control (P2 of the 3x3 block) into the same multiplexor cost more (20 CZ) than two separate small ones (14 + 4).
"""
FAMILY = "F2-relaxed"
PARENT = "r01-F2-relaxed-001"

import math

from su2plaq.j1.kswrap import oracle
from su2plaq.j1.kswrap.builder import Builder

PHI = 2.0 * math.atan2(math.sqrt(1.0 / 3.0), math.sqrt(2.0 / 3.0))     # Clebsch-Gordan angle, cos(phi / 2) = sqrt(2 / 3)

# local wires of one corner: 0..8 = (a1, a2, b1, b2, P1, P2, N1, N2, frame Z); scratch 9..14
AP1, AP2, AN1, AN2, P1, P2, N1, N2, Z = range(9)
T, X, T1, Y, F3 = 9, 10, 11, 12, 13
N_SCRATCH = 5
_INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}


def inverse(ops):
    return [("rz", -op[1], op[2]) if op[0] == "rz" else (_INV.get(op[0], op[0]),) + tuple(op[1:]) for op in reversed(ops)]


def gadget(us, vs, t):
    return ([("h", t), ("t", t)] + [("cx", u, t) for u in us] + [("tdg", t)] + [("cx", v, t) for v in vs]
            + [("t", t)] + [("cx", u, t) for u in us] + [("tdg", t), ("h", t)])


def xand(u, vs, t):
    return gadget([u], vs, t)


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


def corner():
    # A: adder (r01-F3-tcount-001): N1 N2 Z = n = k_p + k_n binary, P one-hot ([k_p = 1], [k_p = 2]).
    A = [("rccx", P2, N2, Z), ("sdg", Z), ("cx", N2, N1),
         ("cx", P2, P1), ("s", N2), ("rccx", N1, P1, N2), ("sdg", N2),
         ("cx", P2, N2), ("cx", P1, N1)]
    # N: slot index (r01-F3-tcount-001), P <- thermometer(k_p - lo); T = [n = 3] stays.
    tcomp = [("rccx", N1, N2, T)]
    l1 = [("cx", N2, Z)] + xand(AN2, [T, N2], Z)
    mid = neg(P1, [("s", P2), ("rccx", Z, P1, P2), ("sdg", P2)]) + [("cx", P2, P1), ("cx", Z, P1)]
    l2 = [("cx", Z, P1)] + [("s", P1)] + xand(T, [AN1, AN2], P1) + [("sdg", P1)] + [("z", P1), ("cz", P1, AN2)]
    N = tcomp + l1 + mid + inverse(l1) + l2
    # link flags (kept live through C): AN2 <- u = a2 ^ b2;  X = a1 b1, T1 = X u (phi blocks), Y = a2 b2.
    fl = [("cx", AP2, AN2)] + tof3(AP1, AN1, X) + tof3(X, AN2, T1) + neg(AN2, tof3(AP2, AN2, Y))
    f3 = xand(Y, [N2, T], F3)                                                     # F3 = [j_p = j_n = 1][n = 2]
    # 3x3 block: k2 -> 01, Hadamard-type R_y on P2 for (F3, not P1)
    h2 = 1.5 * math.pi
    r3a = [("cx", P2, P1)] + mux([(1, -h2 / 4), (3, -h2 / 4), (2, h2 / 4)], [F3, P1], P2) + ry(h2 / 4, P2)
    # every 2x2 block: Z then R_y(theta); theta multiplexed over (X, T1, N1, N2, a2, b1); theta = -pi on the j_n = 0 states (P = 10)
    q8, e4 = math.pi / 8, (math.pi / 2 - PHI) / 4
    terms = [(32, -2 * q8), (56, e4), (58, -e4), (46, -q8), (44, 3 * q8), (12, 2 * q8), (4, -q8), (20, e4), (22, -e4), (7, q8), (1, -q8)]
    rot = [("z", P1)] + ry(-q8, P1) + mux(terms, [X, T1, N1, N2, AP2, AN1], P1)
    # 3x3 block: phi-type R_y on P1 for (F3, not P2), then relabel
    p3 = PHI - math.pi
    r3b = mux([(1, -p3 / 4), (3, -p3 / 4), (2, p3 / 4)], [F3, P2], P1) + ry(p3 / 4, P1)
    r3b += [("cx", P2, P1), ("s", P2), ("rccx", P1, F3, P2), ("sdg", P2)]
    G = fl + f3 + r3a + rot + r3b + inverse(f3) + inverse(tcomp)
    # C: kappa = n - delta; P <- floor(J) code with Y; P1 ^= [floor J_max >= 1] = X ^ u ^ T1
    C = [("cx", P1, N1), ("s", N2), ("rccx", N1, P1, N2), ("cx", P2, N1),
         ("cx", P2, P1), ("sdg", P2), ("rccx", Y, P1, P2), ("sdg", P2), ("cx", P2, P1), ("cx", Y, P2),
         ("cx", X, P1), ("cx", AN2, P1), ("cx", T1, P1)]
    C += inverse(fl)
    return A + N + G + C


def pre_ops(frame, scratch):
    geo = oracle.corner_geometry()
    ops = [("z", w) for w in geo["sign_wires"]]
    tmpl = corner()
    for c in range(4):
        (lp, _), (ln, _) = geo["corner_inner"][c]
        (p1, p2), (n1, n2) = geo["corner_wires"][c]
        wmap = [3 * lp, 12 + 3 * lp, 3 * ln, 12 + 3 * ln, p1, p2, n1, n2, frame[c]] + list(scratch)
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
    scratch = b.alloc(N_SCRATCH, "scratch")
    emit(b, pre_ops(frame, scratch))
    b.free(scratch)
    b.core(oracle.reference_basis_change()["sn_wire"])
    scratch = b.alloc(N_SCRATCH, "scratch")
    emit(b, inverse(pre_ops(frame, scratch)))
    b.free(scratch)
    b.free(frame)
    return b
