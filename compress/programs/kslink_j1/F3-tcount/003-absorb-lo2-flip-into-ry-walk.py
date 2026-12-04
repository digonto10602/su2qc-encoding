"""SUMMARY: r02-F2-relaxed-002 without the slot-index [lo = 2] AND gadget (105 instead of 108 CX per corner, 1652 CX, 16 instead of 18 constant rotations per corner): the classical P1 flip of the single-state sector (2j_p, 2j_n, n) = (2, 1, 3) (s.xand.sdg + cz fix, 5 CX) is absorbed into the multiplexed reflection R_y(theta) Z as theta = pi there, and the Walsh series is refit (MILP with integer 4 pi shifts and per-component sign flips) on an 18-CZ closed walk over (x, t1, n0, n1, a2, b1, [n = 3], a1) with 8 rotations (angles pi a + (phi - pi/2) b, a in Z/8, b in {0, +-1/4}); corners in two waves (0, 2 then 1, 3) on separate scratch sets.
DISCOVERY: A classical X on the slot bit P1 that acts only on single-state sectors can be moved into the multiplexed reflection R_y(theta) Z as theta = +-pi on that sector; the sector signs (theta + 2 pi) are free only per connected component of the graph that links sectors sharing an output (J, kappa) key, which a union-find over the simulated corner computes; this turns the 5-CX [lo = 2] gadget into 2 extra CZ of the walk.
DISCOVERY: An X flip after the reflection on a two-state sector is not absorbable (it makes the block a rotation, det +1) unless the global Z becomes Z^c(v) with c affine in the walk wires; for the slot step P1 ^= L1 no affine c exists, because the sector pairs (1,2,2)/(2,1,2) and (1,2,1)/(2,1,1) differ only in a2 but need opposite c.
DISCOVERY: The CZ cost of a multiplexed R_y is a frame-set question: a closed walk of length L offers at most L frames (intermediate frames of multi-bit steps are free rotation sites) and feasibility of a frame set is a small MILP (real coefficients, integer 4 pi shifts, binary sign flips per component); none of the 16 step orders of F2's 16-CZ walk carries the (2,1,3) flip, adding the frame n0+n1+a2 does (18 CZ); a local search over 18-CZ walks with [n = 3] and a1 as extra walk wires then cuts the rotations from 12 to 8.
"""
FAMILY = "F3-tcount"
PARENT = "r02-F2-relaxed-002"

import math
from fractions import Fraction

from su2plaq.j1.kswrap import oracle
from su2plaq.j1.kswrap.builder import Builder

PHI = 2.0 * math.atan2(math.sqrt(1.0 / 3.0), math.sqrt(2.0 / 3.0))     # Clebsch-Gordan angle, cos(phi / 2) = sqrt(2 / 3)
DPH = PHI - math.pi / 2

# local wires of one corner: 0..8 = (a1, a2, b1, b2, P1, P2, N1, N2, frame Z); scratch 9..13
AP1, AP2, AN1, AN2, P1, P2, N1, N2, Z = range(9)
T, X, T1, Y, F3 = 9, 10, 11, 12, 13
N_SCRATCH = 5
_INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}

# main multiplexed R_y on P1: closed CZ walk over the live wires MUX_WIRES (toggle indices), and at each listed frame (bit mask over
# MUX_WIRES) one R_y(pi a + DPH b); frames with b = 0 and a a multiple of 1/4 are Clifford+T.
MUX_WIRES = [X, T1, N1, N2, AP2, AN1, T, AN2, Y, Z, AP1]
WALK = [5, 3, 4, 1, 4, 2, 5, 3, 1, 4, 1, 6, 4, 10, 6, 2, 1, 10]
COEF = {
    0: (Fraction(5, 4), Fraction(0, 1)),
    4: (Fraction(-1, 4), Fraction(0, 1)),
    6: (Fraction(3, 4), Fraction(0, 1)),
    14: (Fraction(3, 4), Fraction(0, 1)),
    20: (Fraction(3, 2), Fraction(-1, 4)),
    22: (Fraction(5, 4), Fraction(1, 4)),
    32: (Fraction(-3, 4), Fraction(0, 1)),
    40: (Fraction(1, 8), Fraction(0, 1)),
    42: (Fraction(-1, 4), Fraction(0, 1)),
    46: (Fraction(-9, 8), Fraction(0, 1)),
    56: (Fraction(1, 2), Fraction(-1, 4)),
    58: (Fraction(3, 2), Fraction(1, 4)),
    70: (Fraction(3, 2), Fraction(0, 1)),
    86: (Fraction(-3, 4), Fraction(0, 1)),
    1024: (Fraction(13, 8), Fraction(0, 1)),
    1026: (Fraction(1, 4), Fraction(0, 1)),
    1030: (Fraction(1, 8), Fraction(0, 1)),
}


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


def rz_ops(theta, q):
    k = theta / (math.pi / 4)
    if abs(k - round(k)) < 1e-12:
        seq = {0: [], 1: ["t"], 2: ["s"], 3: ["s", "t"], 4: ["z"], 5: ["z", "t"], 6: ["sdg"], 7: ["tdg"]}[round(k) % 8]
        return [(g, q) for g in seq]
    return [("rz", theta, q)]


def ry(theta, q):
    return [("sdg", q), ("h", q)] + rz_ops(theta, q) + [("h", q), ("s", q)]


def mux(terms, wires, t):
    ops, cur = [], 0
    for m, w in terms:
        d = cur ^ m
        ops += [("cz", wires[i], t) for i in range(len(wires)) if d >> i & 1]
        ops += ry(w, t)
        cur = m
    ops += [("cz", wires[i], t) for i in range(len(wires)) if cur >> i & 1]
    return ops


def walk_mux(t):
    ops, cur, done = [], 0, set()

    def put():
        if cur in COEF and cur not in done:
            a, b = COEF[cur]
            ops.extend(ry(math.pi * float(a) + DPH * float(b), t))
            done.add(cur)
    put()
    for i in WALK:
        ops.append(("cz", MUX_WIRES[i], t))
        cur ^= 1 << i
        put()
    assert cur == 0 and done == set(COEF)
    return ops


def corner():
    # A: adder.  N1 N2 Z = n = k_p + k_n binary, P one-hot ([k_p = 1], [k_p = 2]).
    A = [("rccx", P2, N2, Z), ("sdg", Z), ("cx", N2, N1),
         ("cx", P2, P1), ("s", N2), ("rccx", N1, P1, N2), ("sdg", N2),
         ("cx", P2, N2), ("cx", P1, N1)]
    # N: slot index, P <- thermometer(k_p - lo) except on the single-state sectors (j_n = 0, n >= 1) and (2j_p, 2j_n, n) = (2, 1, 3),
    # whose classical P1 flip is left to the multiplexed R_y below (angle +-pi there).  T = [n = 3] stays.
    tcomp = [("rccx", N1, N2, T)]
    l1 = [("cx", N2, Z)] + xand(AN2, [T, N2], Z)
    mid = neg(P1, [("s", P2), ("rccx", Z, P1, P2), ("sdg", P2)]) + [("cx", P2, P1), ("cx", Z, P1)]
    l2 = [("cx", Z, P1)]                                                           # [lo = 2] on (2, 2, 4) only
    N = tcomp + l1 + mid + inverse(l1) + l2
    # link flags (kept live through C): AN2 <- u = a2 ^ b2;  X = a1 b1, T1 = X u (phi blocks), Y = a2 b2.
    fl = [("cx", AP2, AN2)] + tof3(AP1, AN1, X) + tof3(X, AN2, T1) + neg(AN2, tof3(AP2, AN2, Y))
    f3 = xand(Y, [N2, T], F3)                                                      # F3 = [j_p = j_n = 1][n = 2]
    h2 = 1.5 * math.pi
    r3a = [("cx", P2, P1)] + mux([(1, -h2 / 4), (3, -h2 / 4), (2, h2 / 4)], [F3, P1], P2) + ry(h2 / 4, P2)
    rot = [("z", P1)] + walk_mux(P1)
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


ORDER = (0, 2, 1, 3)           # opposite corners share no wire: (0, 2) run in parallel on separate scratch, then (1, 3)


def pre_ops(frame, scr_a, scr_b):
    geo = oracle.corner_geometry()
    ops = [("z", w) for w in geo["sign_wires"]]
    tmpl = corner()
    for c in ORDER:
        (lp, _), (ln, _) = geo["corner_inner"][c]
        (p1, p2), (n1, n2) = geo["corner_wires"][c]
        scr = scr_a if c in (0, 1) else scr_b
        wmap = [3 * lp, 12 + 3 * lp, 3 * ln, 12 + 3 * ln, p1, p2, n1, n2, frame[c]] + list(scr)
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
    sa = b.alloc(N_SCRATCH, "scratch_a")
    sb = b.alloc(N_SCRATCH, "scratch_b")
    emit(b, pre_ops(frame, sa, sb))
    b.free(sa)
    b.free(sb)
    b.core(oracle.reference_basis_change()["sn_wire"])
    sa = b.alloc(N_SCRATCH, "scratch_a")
    sb = b.alloc(N_SCRATCH, "scratch_b")
    emit(b, inverse(pre_ops(frame, sa, sb)))
    b.free(sa)
    b.free(sb)
    b.free(frame)
    return b
