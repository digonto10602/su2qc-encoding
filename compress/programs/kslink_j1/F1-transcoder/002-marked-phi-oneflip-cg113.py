"""SUMMARY: reference wrap (exact CG frame, kappa = J - M, gate-for-gate inverse post, 2 constant CG rz per corner) with a 113-CX corner (F3-001: 124): F3's adder, a slot stage with ONE exact AND for [lo>=1]+[lo=2] (25 instead of 29 CX), every 2x2 block as ry(2 eps Delta') H with the Phi blocks marked into P2 so H and the eps rotation are single-wire controlled with linear orientation a2+n0 (no FB/FT/FH flags), type flags x=a1b1, K=xd, M=a2b2 live into the frame code ([s>=1] = d + x + K with 2 CX); 1716 CX total.
DISCOVERY: The slot stage needs no separate [lo=2] step: after P2 ^= L1' not P1 and P1 ^= P2 (F3's one-hot trick), one exact AND P1 ^= (L1' + not b1)(n0 + b1 + b2) gives thermometer(k_p - lo), because parity(lo) = n0 + b1 + b2 whenever lo >= 1 and the not-b1 term repairs L1' at (j_n = 0, k_p = 1).
DISCOVERY: Every 2x2 CG block is ry(2 eps Delta') H with eps in {0, +1, -1} and Delta' = phi/2 - pi/4; XOR-marking the Phi blocks into P2 (P2 ^= K (n0 + n1), K = [{j_p, j_n} = {1/2, 1}]) makes both their Hadamard and the eps rotation controlled by the single wire P2 (two ry(Delta') with Z^P2 and Z^(a2 + n0) conjugation), which removes F3's fT, fB and fH flags; the H-type control [j_p = j_n][n odd] is one CCZ inside the same ry(pi/4) sandwich.
DISCOVERY: Keeping x = a1 b1, K = x d (d = a2 + b2) and M = a2 b2 live to the end of the frame code gives [floor J_max >= 1] = d + x + K (2 CX into P1), and the 3x3 block's J = 0 sign is a free Z on P2 right after its unmap (P2 = 1 only there).
"""
FAMILY = "F1-transcoder"
PARENT = "r01-F1-transcoder-001"

import math

from su2plaq.j1.kswrap import oracle
from su2plaq.j1.kswrap.builder import Builder

PHI_HALF = math.atan2(math.sqrt(1.0 / 3.0), math.sqrt(2.0 / 3.0))
DELTA = PHI_HALF - math.pi / 4
AP1, AP2, AN1, AN2, P1, P2, N1, N2, Z = range(9)
T, X, K, M, F3 = 9, 10, 11, 12, 13
N_SCRATCH = 5
_INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}


def inverse(ops):
    return [("rz", -op[1], op[2]) if op[0] == "rz" else (_INV.get(op[0], op[0]),) + tuple(op[1:]) for op in reversed(ops)]


def gadget(q0s, q1s, t):
    """t ^= (XOR q0s)(XOR q1s) up to a diagonal phase: the rccx(q0, q1, t) circuit with parity controls (q1s enter twice)."""
    return ([("h", t), ("t", t)] + [("cx", u, t) for u in q1s] + [("tdg", t)] + [("cx", v, t) for v in q0s]
            + [("t", t)] + [("cx", u, t) for u in q1s] + [("tdg", t), ("h", t)])


def neg(ws, ops):
    ws = [ws] if isinstance(ws, int) else ws
    return [("x", w) for w in ws] + ops + [("x", w) for w in ws]


def ry(theta, q):
    return [("sdg", q), ("h", q), ("rz", theta, q), ("h", q), ("s", q)]


def ry_t(g, q):
    return [("sdg", q), ("h", q), (g, q), ("h", q), ("s", q)]


def tof(q0, q1, t):
    return [("s", t), ("rccx", q0, q1, t), ("sdg", t)]


def corner(eps_sign=-1):
    # A: adder.  N1 N2 Z = n = k_p + k_n (binary), P = one-hot ([k_p = 1], [k_p = 2]).
    A = [("rccx", P2, N2, Z), ("sdg", Z), ("cx", N2, N1),
         ("cx", P2, P1), ("s", N2), ("rccx", N1, P1, N2), ("sdg", N2),
         ("cx", P2, N2), ("cx", P1, N1)]
    # N: P <- thermometer(slot), slot = k_p - lo, lo = max(0, n - 2 j_n).
    tcomp = [("rccx", N1, N2, T)]                                             # T = [n = 3]
    l1 = [("cx", N2, Z)] + gadget([T, N2], [AN2], Z)                          # Z <- L1 = [lo >= 1] (exact on k_p != 1)
    mid = neg(P1, tof(Z, P1, P2)) + [("cx", P2, P1)]                          # P2 ^= L1 not P1; P1 ^= P2
    mid += neg(Z, [("s", P1)] + gadget([Z, AN1], [N1, AN1, AN2], P1) + [("sdg", P1)])   # P1 ^= [lo = 1] = (L1 + not b1)(n0 + b1 + b2)
    Nst = tcomp + l1 + mid + inverse(l1)
    # G: type flags (j wires only), 3x3 prep, H, marks, eps rotation.
    lin = [("cx", AP2, AN2)]                                                  # AN2 <- d = a2 + b2
    typ = [("rccx", AP1, AN1, X), ("rccx", X, AN2, K), ("cx", K, X)]          # K = x d ({1/2, 1}), X <- E = x (not d)
    typ += neg(AN2, [("rccx", AP2, AN2, M)])                                  # M = [j_p = j_n = 1]
    fl = gadget([N2, T], [M], F3)                                             # F3 = M [n = 2]
    mark = gadget([N1, N2], [K], P2)                                          # P2 ^= K [n in {1, 2}]  (Phi blocks)
    rot = neg(P1, tof(P1, F3, P2))                                            # 3x3: slot 0 -> 01, P2 = 1 on its slots 0, 2
    rot += ry_t("tdg", P1) + [("cz", P2, P1), ("ccz", X, N1, P1)] + ry_t("t", P1)   # H: 3x3 (0, 2) pair, E [n odd] blocks
    rot += tof(P1, F3, P2) + [("cx", P2, P1)]                                 # 3x3 pair (e0', slot 1) on P1 with P2 = 1
    rot += mark
    rot += ry_t("tdg", P1) + [("cz", P2, P1)] + ry_t("t", P1)                 # H on marked pairs (Phi blocks, 3x3 pair)
    pz = [("cz", AP2, P1), ("cz", N1, P1)]                                    # orientation p = a2 + n0
    D = eps_sign * DELTA
    rot += pz + ry(D, P1) + neg(P2, [("cz", P2, P1)]) + ry(D, P1) + pz + neg(P2, [("cz", P2, P1)])   # ry(+-2 Delta) on marked
    rot += inverse(mark)
    rot += neg(P1, tof(P1, F3, P2)) + [("z", P2)]                             # 3x3 back to thermometer(delta)
    G = lin + typ + fl + rot + inverse(fl) + inverse(tcomp)
    # C: kappa = n - delta; P <- thermometer(s - delta), s = floor(j_p + j_n).
    C = [("cx", P1, N1)] + [("s", N2), ("rccx", N1, P1, N2)] + [("cx", P2, N1)]
    C += [("cx", P2, P1), ("sdg", P2), ("rccx", M, P1, P2), ("sdg", P2), ("cx", P2, P1), ("cx", M, P2)]
    C += [("cx", AN2, P1), ("cx", X, P1)]                                     # P1 ^= [s >= 1] = d + E
    C += inverse(typ) + inverse(lin)
    return A + Nst + G + C


def pre_ops(frame, scratch):
    geo = oracle.corner_geometry()
    ops = [("z", w) for w in geo["sign_wires"]]                                # left-end signs (-1)^(2j - k_L), as in the reference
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
    frame = b.alloc(4, "frame")                    # top bit of kappa_c = J_c - M_c, occupied while the core runs
    scratch = b.alloc(N_SCRATCH, "scratch")
    emit(b, pre_ops(frame, scratch))
    b.free(scratch)                                # clean again: the core may reuse them
    b.core(oracle.reference_basis_change()["sn_wire"])
    scratch = b.alloc(N_SCRATCH, "scratch")
    emit(b, inverse(pre_ops(frame, scratch)))
    b.free(scratch)
    b.free(frame)
    return b
