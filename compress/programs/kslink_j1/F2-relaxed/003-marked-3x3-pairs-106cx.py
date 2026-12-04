"""SUMMARY: r02-F2-relaxed-002 with a rotation-light 3x3 block: the two doubly controlled R_y of the j_p = j_n = 1, n = 2 block (8 non-Clifford rz, 13 CX) become AND-moves that put each 2-state stage of the block on P1 with the single marker P2 (P2 = 1 only inside the block), so its Hadamard step is ry(-pi/4) cz(P2, P1) ry(pi/4) (2 T, no synthesis) and its Clebsch-Gordan step is ry(-t) cz(P2, P1) ry(t), t = (pi - phi)/2 (2 rz); 3 exact Toffolis + 2 CZ = 11 CX, 12 instead of 18 synthesised rotations per corner, 106 CX per corner (1660 total, 417 rotations).
DISCOVERY: Inside the 3x3 CG block an AND move P2 ^= F3 not(P1) makes P2 the exact indicator of the pair to be rotated (P2 = 0 on every other sector), so a controlled reflection R_y(a) Z needs only R_y(a/2) cz(P2, P1) R_y(-a/2): the Hadamard-type step costs 2 T and 1 CZ instead of four 3pi/8 rotations, and the phi step 2 rz instead of 4; the -1 that s.rccx.sdg leaves on (q0 = 1, q1 = 0, t = 1) is chosen by the control order and cancels the column signs that the multiplexor's global Z puts on slots 1, 2.
DISCOVERY: For the P1 multiplexor (angle = (pi/8) k + (phi/4) d per Walsh mask, exact mod 4 pi) a rotation-free mask needs k even and d = 0; the phi part needs a 4-mask flat (the phi-pair indicator T1 (n0 + n1) is a product) and the pi/2 part an odd-k flat for [H-pair] = (X + T1) n0, two distinct 2-flats share at most 2 masks, so at least 6 rotations; solving the congruences over Z/32 (Smith-type elimination, k = 8 terms free as Z gates on the mask wires) found no fit below 10 on (X, T1, N1, N2, a2, b1) at the 16-CZ walk, and 8 only with T = [n = 3] added at 22-26 CZ.
"""
FAMILY = "F2-relaxed"
PARENT = "r02-F2-relaxed-002"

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
    # every 2x2 block: Z then R_y(theta); theta multiplexed over (X, T1, N1, N2, a2, b1); theta = -pi on the j_n = 0 states (P = 10)
    q8, e4 = math.pi / 8, (math.pi / 2 - PHI) / 4
    terms = [(32, -2 * q8), (56, e4), (58, -e4), (46, -q8), (44, 3 * q8), (12, 2 * q8), (4, -q8), (20, e4), (22, -e4), (7, q8), (1, -q8)]
    rot = [("z", P1)] + ry(-q8, P1) + mux(terms, [X, T1, N1, N2, AP2, AN1], P1)
    # 3x3 block (slots 00, 10, 11 on (P1, P2)): slot 0 -> 01, H-reflection on P1 where P2 = 1, (sym, slot 1) -> (01, 11),
    # R_y(pi - phi) Z on P1 where P2 = 1, 01 -> 00.  Control order of the Toffolis chosen so their -1 fixes the Z of rot.
    t = (math.pi - PHI) / 2
    b33 = neg(P1, tof3(F3, P1, P2))
    b33 += ry(-math.pi / 4, P1) + [("cz", P2, P1)] + ry(math.pi / 4, P1)
    b33 += tof3(F3, P1, P2)
    b33 += ry(-t, P1) + [("cz", P2, P1)] + ry(t, P1)
    b33 += neg(P1, tof3(F3, P1, P2))
    G = fl + f3 + rot + b33 + inverse(f3) + inverse(tcomp)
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
