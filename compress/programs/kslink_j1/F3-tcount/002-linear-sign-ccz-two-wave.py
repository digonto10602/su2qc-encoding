"""SUMMARY: r01-F3-tcount-001 with a cheaper corner rotation stage (117 instead of 124 CX, 105 instead of 110 T_fixed per corner, same 2 constant CG rotations) and corners scheduled in two parallel waves: the sign flag fB = fT [2j_p + n odd] (2 ANDs + 4 CX) is replaced by H^q R^r H^q with the LINEAR selector q = a_p2 + n0 + fT (H^q = Ry(pi/4) Z^q Ry(-pi/4), 2 T each), the H-block flag fH (2 ANDs around one cz) by an exact 7-T / 8-CX CCZ phase polynomial on (n0, not(a1+b1) + k, P1), and corners 0,2 then 1,3 run on separate scratch sets (depth_CT of the basis change alone 1912 -> 1064, 40 qubits outside the core).
DISCOVERY: In the CG corner, the sign selection of the phi reflection needs no flag: Z^b R X^b with b = fT [2j_p + n odd] equals H^q R H^q with q = a_p2 + n0 + fT (linear), because Z R X = H R H for R = Ry(phi) Z and r = 0 makes H^q H^q = 1 for any q; this trades 2 ANDs (8 T, 8 CX) and 4 CX for 6 CZ and 4 T.
DISCOVERY: A flag that only controls one CZ inside a single-qubit frame (compute AND, cz, uncompute AND: 8 T, 9 CX with parity controls) is cheaper as the exact CCZ phase polynomial on the parities (7 T, 8 CX, no ancilla); no Clifford phase on the controls lowers the CCZ below 7 T (all 7 parity coefficients stay odd).
DISCOVERY: The four corner transforms share only the link-spin wires of adjacent corners, so opposite corners (0,2) and (1,3) are independent; giving each corner its own rotation-stage scratch halves the depth of the basis change, and corners 1,3 can reuse the G-stage scratch of 0,2 (only their [n = 3] flag needs a fresh wire) because their G stage waits on the shared link wires anyway.
"""
FAMILY = "F3-tcount"
PARENT = "r01-F3-tcount-001"

import math

from su2plaq.j1.kswrap import oracle
from su2plaq.j1.kswrap.builder import Builder

PHI_HALF = math.atan2(math.sqrt(1.0 / 3.0), math.sqrt(2.0 / 3.0))     # phi / 2 with cos(phi / 2) = sqrt(2 / 3): the constant CG angle

# Local wires of one corner transform: 0..8 = (2j_p low, 2j_p high, 2j_n low, 2j_n high, P1, P2, N1, N2, frame Z), 10.. = scratch.
AP1, AP2, AN1, AN2, P1, P2, N1, N2, Z = range(9)
T = 10                         # [n = 3], alive from the slot index to the end of the rotation stage
K, FT, M, F3 = 11, 12, 13, 14  # flags of the rotation stage (M = [j_p = j_n = 1] is carried into the frame code)
N_LOCAL_SCRATCH = 5            # T, K, FT, M, F3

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


def ccz_h_block():
    """(-1)^(x y z) with x = n0 (N1), y = not(a1 + b1) + k (= [j_p = j_n] where it matters), z = P1: the 7-T phase polynomial
    pi/4 (x + y + z - (x+y) - (x+z) - (y+z) + (x+y+z)) on parities formed in place on AN1 and P1 (8 CX, AN1 restored)."""
    return [("x", AN1), ("cx", K, AN1), ("t", N1), ("t", AN1), ("t", P1),
            ("cx", N1, AN1), ("tdg", AN1),        # AN1 = x + y
            ("cx", AN1, P1), ("t", P1),           # P1 = x + y + z
            ("cx", N1, P1), ("tdg", P1),          # P1 = y + z
            ("cx", AN1, P1), ("tdg", P1),         # P1 = x + z
            ("cx", N1, P1),                       # P1 = z
            ("cx", N1, AN1), ("cx", K, AN1), ("x", AN1)]


def h_q():
    """H^q on P1 with q = a_p2 + n0 + fT (linear): Ry(pi/4) Z^q Ry(-pi/4)."""
    return ry_t("tdg", P1) + [("cz", AP2, P1), ("cz", N1, P1), ("cz", FT, P1)] + ry_t("t", P1)


def corner():
    # A: adder.  Z = [k_p = 2][k_n = 2], N1 N2 Z = n = k_p + k_n in binary; P becomes one-hot ([k_p = 1], [k_p = 2]).
    A = [("rccx", P2, N2, Z), ("sdg", Z), ("cx", N2, N1),
         ("cx", P2, P1), ("s", N2), ("rccx", N1, P1, N2), ("sdg", N2),
         ("cx", P2, N2), ("cx", P1, N1)]
    # N: slot index, P <- thermometer(k_p - lo), lo = max(0, n - 2 j_n).
    tcomp = [("rccx", N1, N2, T)]                                              # t = [n = 3]
    l1 = [("cx", N2, Z)] + xand(AN2, [T, N2], Z)                               # Z <- L1' (= [lo >= 1] on k_p != 1), in place
    mid = neg(P1, [("s", P2), ("rccx", Z, P1, P2), ("sdg", P2)]) + [("cx", P2, P1), ("cx", Z, P1)]
    l2 = ([("cx", Z, P1)] + [("s", P1)] + neg(AN1, gadget([N1, N2], [AN1], P1)) + [("sdg", P1)]
          + [("s", P1)] + xand(T, [AN1, AN2], P1) + [("sdg", P1)] + [("z", P1), ("cz", P1, AN2)])
    N = tcomp + l1 + mid + inverse(l1) + l2
    # G: flags, rotations, flags back.  an2 <- a2 + b2 and an1 <- a1 + b1 stay until the end of C.
    lin = [("cx", AP2, AN2), ("cz", AN1, AN2), ("sdg", AP1), ("cx", AP1, AN1)]
    fl = neg(AN1, [("rccx", AN2, AN1, K)])                                     # k = [{j_p, j_n} = {1/2, 1}]
    fl += xand(K, [N1, N2], FT)                                                # fT = k [n in {1, 2}]
    mcomp = neg(AN2, [("rccx", AP2, AN2, M)])                                  # m = [j_p = j_n = 1]
    fl2 = xand(M, [N2, T], F3)                                                 # F3 = m [n = 2]  (the 3x3 block)
    rot = neg(P1, [("s", P2), ("rccx", P1, F3, P2), ("sdg", P2)])              # 3x3 block: slot 0 -> 01 (P2 = 1 only in this block)
    rot += ry_t("tdg", P1) + [("cz", P2, P1)] + ccz_h_block() + ry_t("t", P1)  # Hadamard on P1 if P2 (3x3 block) or fH
    rot += [("s", P2), ("rccx", P1, F3, P2), ("sdg", P2)]
    rot += h_q() + ry(-PHI_HALF, P1) + [("cz", FT, P1), ("cz", P2, P1)] + ry(PHI_HALF, P1) + h_q()   # H^q R^(fT + P2) H^q
    rot += neg(P1, [("s", P2), ("rccx", P1, F3, P2), ("sdg", P2)])
    G = lin + fl + mcomp + fl2 + rot + inverse(fl2) + inverse(fl) + inverse(tcomp)
    # C: frame code.  kappa = n - delta; P <- thermometer(floor J) with floor J = floor J_max - delta.
    C = [("cx", P1, N1), ("s", N2), ("rccx", N1, P1, N2), ("cx", P2, N1),
         ("cx", P2, P1), ("sdg", P2), ("rccx", M, P1, P2), ("sdg", P2), ("cx", P2, P1), ("cx", M, P2)]
    C += [("sdg", P1)] + xand(AN1, [AP1, AN2], P1) + [("cx", AP1, P1)]       # P1 ^= [j_p + j_n >= 1]
    C += inverse(mcomp) + [("cx", AP1, AN1), ("cx", AP2, AN2)]
    return A + N + G + C


ORDER = (0, 2, 1, 3)           # opposite corners share no wire: (0, 2) run in parallel, then (1, 3)


def scratch_map(scr):
    """12 scratch wires: corners 0 and 2 own 5 each; corners 1 and 3 get a fresh [n = 3] wire and reuse the K, fT, m, F3 wires of 0 and 2."""
    a, b, t1, t3 = scr[0:5], scr[5:10], scr[10], scr[11]
    return {0: a, 2: b, 1: [t1] + a[1:], 3: [t3] + b[1:]}


def pre_ops(frame, scr):
    geo = oracle.corner_geometry()
    ops = [("z", w) for w in geo["sign_wires"]]                                # left-end signs (-1)^(2j - k_L), as in the reference
    tmpl = corner()
    smap = scratch_map(scr)
    for c in ORDER:
        (lp, _), (ln, _) = geo["corner_inner"][c]
        (p1, p2), (n1, n2) = geo["corner_wires"][c]
        wmap = [3 * lp, 12 + 3 * lp, 3 * ln, 12 + 3 * ln, p1, p2, n1, n2, frame[c], None] + list(smap[c])
        for op in tmpl:
            ops.append(("rz", op[1], wmap[op[2]]) if op[0] == "rz" else (op[0],) + tuple(wmap[w] for w in op[1:]))
    return ops


def emit(b, ops):
    for op in ops:
        if op[0] == "rz":
            b.rz(op[1], op[2])
        else:
            getattr(b, op[0])(*op[1:])


N_SCRATCH = 12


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
