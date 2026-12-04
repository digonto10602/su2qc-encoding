"""SUMMARY: reference wrap with a rewritten corner transform (124 instead of 243 CX, 110 instead of 289 T per corner, same 2 constant CG rotations): exact s.rccx.sdg / XOR-control AND gadgets with emission-checked phase fixes, flags re-derived on the valid codes (one AND each where possible), in-place and carried intermediates (L1 on the frame wire, [j_p=j_n=1] kept from the rotation stage into the frame code), F3-block reordered so its Hadamard is a single ch and its rotation control is linear, and the two Hadamards merged into one Ry(pi/4) sandwich.
DISCOVERY: Within a corner transform, every flag-controlled operation can use the slot-index invariant "P2 = 1 only in the 3x3 block (j_p=j_n=1, n=2)": then F3 and not P2 = F3 + P2, the 3x3 block's Hadamard is ch(P2, P1) and its Ry control is fT + P2 (both linear), so the block needs 3 AND gadgets instead of 2 ANDs + a computed-flag sandwich.
DISCOVERY: A value XORed into a target that is never read again (P1 ^= [lo = 2], P1 ^= floor(J_max) >= 1) needs no scratch and no uncompute: an AND gadget straight into the target plus a Z4 phase fix (S/Z/CZ solved on the classical states at that point) is exact; a fix that is a function of the link spins j_p, j_n only can be moved to wherever those wires hold the right combination (here it costs 1 CZ instead of 2).
DISCOVERY: Thermometer k_p turned one-hot (P1 ^= P2) makes the slot-index step one exact AND + 2 CX (P2 ^= L1 not P1; P1 ^= P2; P1 ^= L1), and L1 = [n > 2 j_n] restricted to k_p != 1 is N2 + b2 (N2 + [n=3]) + Z, which fits in place on the frame wire Z.
"""
FAMILY = "F3-tcount"
PARENT = None

import math

from su2plaq.j1.kswrap import oracle
from su2plaq.j1.kswrap.builder import Builder

PHI_HALF = math.atan2(math.sqrt(1.0 / 3.0), math.sqrt(2.0 / 3.0))     # phi / 2 with cos(phi / 2) = sqrt(2 / 3): the constant CG angle

# Local wires of one corner transform: 0..8 = (2j_p low, 2j_p high, 2j_n low, 2j_n high, P1, P2, N1, N2, frame Z), 9.. = scratch.
AP1, AP2, AN1, AN2, P1, P2, N1, N2, Z = range(9)
T = 10                                            # [n = 3], alive from the slot index to the end of the rotation stage
K, FT, FH, M, F3, FB = 11, 12, 13, 14, 15, 16     # flags of the rotation stage (M = [j_p = j_n = 1] is carried into the frame code)
N_SCRATCH = 8                                     # local wires 9..16 (wire 9 is not used)

_INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}


def inverse(ops):
    return [("rz", -op[1], op[2]) if op[0] == "rz" else (_INV.get(op[0], op[0]),) + tuple(op[1:]) for op in reversed(ops)]


def gadget(us, vs, t):
    """t ^= (XOR of us) (XOR of vs) up to a diagonal phase (the rccx circuit with parity controls; us enter twice, vs once)."""
    return ([("h", t), ("t", t)] + [("cx", u, t) for u in us] + [("tdg", t)] + [("cx", v, t) for v in vs]
            + [("t", t)] + [("cx", u, t) for u in us] + [("tdg", t), ("h", t)])


def xand(u, vs, t):
    return gadget([u], vs, t)


def neg(w, ops):
    return [("x", w)] + ops + [("x", w)]


def ry(theta, q):
    return [("sdg", q), ("h", q), ("rz", theta, q), ("h", q), ("s", q)]


def ry_t(g, q):
    return [("sdg", q), ("h", q), (g, q), ("h", q), ("s", q)]          # R_y(+-pi/4) (Clifford+T)


def corner():
    # A: adder.  Z = [k_p = 2][k_n = 2], N1 N2 Z = n = k_p + k_n in binary; P becomes one-hot ([k_p = 1], [k_p = 2]).
    A = [("rccx", P2, N2, Z), ("sdg", Z), ("cx", N2, N1),
         ("cx", P2, P1), ("s", N2), ("rccx", N1, P1, N2), ("sdg", N2),
         ("cx", P2, N2), ("cx", P1, N1)]
    # N: slot index, P <- thermometer(k_p - lo), lo = max(0, n - 2 j_n).
    tcomp = [("rccx", N1, N2, T)]                                              # t = [n = 3]
    l1 = [("cx", N2, Z)] + xand(AN2, [T, N2], Z)                               # Z <- L1' (= [lo >= 1] on k_p != 1), in place
    mid = neg(P1, [("s", P2), ("rccx", Z, P1, P2), ("sdg", P2)]) + [("cx", P2, P1), ("cx", Z, P1)]
    l2 = ([("cx", Z, P1)] + [("s", P1)] + neg(AN1, gadget([N1, N2], [AN1], P1)) + [("sdg", P1)]    # P1 ^= Z + [j_n = 0](N1 + N2)
          + [("s", P1)] + xand(T, [AN1, AN2], P1) + [("sdg", P1)] + [("z", P1), ("cz", P1, AN2)])   #     + t [j_n = 1/2], phase-exact
    N = tcomp + l1 + mid + inverse(l1) + l2
    # G: flags, rotations, flags back.  an2 <- a2 + b2 and an1 <- a1 + b1 stay until the end of C (cz, sdg: j-only phase of C's AND).
    lin = [("cx", AP2, AN2), ("cz", AN1, AN2), ("sdg", AP1), ("cx", AP1, AN1)]
    fl = neg(AN1, [("rccx", AN2, AN1, K)])                                     # k = [{j_p, j_n} = {1/2, 1}]
    fl += xand(K, [N1, N2], FT)                                                # fT = k [n in {1, 2}]
    fl += neg(AN1, xand(N1, [AN1, K], FH))                                     # fH = [j_p = j_n >= 1/2][n odd]
    mcomp = neg(AN2, [("rccx", AP2, AN2, M)])                                  # m = [j_p = j_n = 1]
    fl2 = xand(M, [N2, T], F3)                                                 # F3 = m [n = 2]  (the 3x3 block)
    fl2 += neg(N1, xand(FT, [AP2, N1], FB))                                    # fB = fT [2 j_p + n odd]
    rot = neg(P1, [("s", P2), ("rccx", P1, F3, P2), ("sdg", P2)])              # 3x3 block: slot 0 -> 01 (P2 = 1 only in this block)
    rot += ry_t("tdg", P1) + [("cz", P2, P1), ("cz", FH, P1)] + ry_t("t", P1)   # Hadamard on P1 if P2 (3x3 block) or fH
    rot += [("s", P2), ("rccx", P1, F3, P2), ("sdg", P2), ("cx", P2, P1), ("cx", FB, P1)]
    rot += ry(-PHI_HALF, P1) + [("cz", FT, P1), ("cz", P2, P1)] + ry(PHI_HALF, P1) + [("cz", P2, P1), ("cz", FB, P1)]
    rot += neg(P1, [("s", P2), ("rccx", P1, F3, P2), ("sdg", P2)])
    G = lin + fl + mcomp + fl2 + rot + inverse(fl2) + inverse(fl) + inverse(tcomp)
    # C: frame code.  kappa = n - delta; P <- thermometer(floor J) with floor J = floor J_max - delta.
    C = [("cx", P1, N1), ("s", N2), ("rccx", N1, P1, N2), ("cx", P2, N1),
         ("cx", P2, P1), ("sdg", P2), ("rccx", M, P1, P2), ("sdg", P2), ("cx", P2, P1), ("cx", M, P2)]
    C += [("sdg", P1)] + xand(AN1, [AP1, AN2], P1) + [("cx", AP1, P1)]       # P1 ^= [j_p + j_n >= 1] = a1 + (a1 + b1)(a1 + a2 + b2)
    C += inverse(mcomp) + [("cx", AP1, AN1), ("cx", AP2, AN2)]
    return A + N + G + C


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
