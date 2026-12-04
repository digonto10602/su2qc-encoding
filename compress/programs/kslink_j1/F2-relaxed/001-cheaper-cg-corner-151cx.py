"""SUMMARY: reference-structured wrap (Clebsch-Gordan frame with kappa = J - M garbage, gate-for-gate inverse as post, J,M-dependent signs left free) with a 151-CX instead of 243-CX corner: 8 of the 11 ccx become exact 3-CX Toffolis and 3 vanish, slot-index predicates from 3 ANDs + 1 Toffoli instead of 11 ANDs, controlled-controlled H as R_y(pi/4) CCZ R_y(-pi/4), t2 = q xor t1 in place, frame code read off the still-live class flags.
DISCOVERY: the frame code needs no new ANDs: [floor J_max >= 1] = t2 xor (y_p xor y_n) with t2 = x_p x_n [y_p = y_n] and B = t2 y_p; uncompute only the M-dependent rotation flags before kappa = n - delta overwrites N1, N2 and keep the class flags live through the code step.
DISCOVERY: slot-index flags with n binary on (N1, N2, Z): L1 = [lo >= 1] = Z ^ N2 ^ (~x_n N1) ^ (N2 y_n ~N1) and L2 = [lo = 2] = Z ^ N2 ((~y_n N1) ^ ~x_n); applying L2 as cx(Z) + ccx(N2, u) needs no L2 ancilla.
DISCOVERY: s.rccx(q0,q1,t).sdg is an exact 3-CX Toffoli whenever (q0=1,q1=0) implies t=0 on the reachable states (complement the target if needed); it fails for P1 ^= N2 u in the slot stage (the -1 of rccx lands on a link-spin-dependent branch), so that one stays a 6-CX ccx.
"""
FAMILY = "F2-relaxed"
PARENT = None

from su2plaq.j1.kswrap import oracle
from su2plaq.j1.kswrap.builder import Builder

# corner c: p link, n link (oracle.corner_geometry / spec), m-field wires ((P1, P2), (N1, N2))
P_LINK = (3, 0, 1, 2)
N_LINK = (0, 1, 2, 3)
CORNER_WIRES = (((10, 22), (1, 13)), ((2, 14), (4, 16)), ((5, 17), (8, 20)), ((7, 19), (11, 23)))
N_SCRATCH = 8

_INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}


def inverse(ops):
    return [("rz", -op[1], op[2]) if op[0] == "rz" else (_INV.get(op[0], op[0]),) + tuple(op[1:]) for op in reversed(ops)]


def _ry(th, q):
    return [("sdg", q), ("h", q), ("rz", th, q), ("h", q), ("s", q)]


def _ry45(sign, q):
    """R_y(sign * pi / 4) up to a global phase: S H T H S^dagger (T^dagger for sign -1)"""
    return [("sdg", q), ("h", q), ("t" if sign > 0 else "tdg", q), ("h", q), ("s", q)]


def tof3(q0, q1, t):
    """exact Toffoli (3 CX), valid on every input with (q0=1, q1=0) => t=0"""
    return [("s", t), ("rccx", q0, q1, t), ("sdg", t)]


def neg(ws, ops):
    xs = [("x", w) for w in ws]
    return xs + ops + xs


def corner(xp, yp, xn, yn, P1, P2, N1, N2, Z, a, phi):
    """Clebsch-Gordan transform of one corner (151 CX): afterwards (P1, P2) = thermometer of floor(J), (N1, N2, Z) = kappa = J - M
    (binary, low bit first), j wires unchanged, scratch a[0..7] clean.  Same stages as the reference corner (adder, slot index,
    flag-controlled rotations, frame code); flags are relative-phase ANDs in compute/uncompute pairs."""
    ops = []
    # A: adder, (N1, N2, Z) <- n = k_p + k_n in binary; P keeps k_p
    t = a[0]
    ops += [("cx", N2, N1)] + tof3(N1, P1, N2) + [("cx", P1, N1), ("rccx", P2, N1, t)] + tof3(t, N2, Z) \
        + [("cx", t, N2), ("rccx", P2, N1, t), ("cx", P2, N1)]
    # N: slot index i = k_p - lo, lo = max(0, n - 2 j_n):  L1 = [lo >= 1] = Z ^ N2 ^ (~xn & N1) ^ (N2 & yn & ~N1),
    #    L2 = [lo = 2] = Z ^ (N2 & u),  u = (~yn & N1) ^ ~xn
    L1, u = a[0], a[2]
    pre_u = neg([yn], [("rccx", N1, yn, u)]) + [("cx", xn, u), ("x", u)]              # u = (N1 & ~yn) ^ ~xn
    pre_l1 = [("x", u), ("cx", xn, u), ("cx", yn, u), ("cx", N1, u)]                  # u -> yn & ~N1
    pre_l1 += neg([xn], [("rccx", xn, N1, L1)]) + neg([u], [("rccx", N2, u, L1)]) + [("cx", Z, L1)]
    nwork = neg([P2, P1], [("s", P1), ("rccx", L1, P2, P1), ("sdg", P1)]) + tof3(L1, P1, P2)   # P1 ^= L1 & ~P2 ; P2 ^= L1 & P1
    ops += pre_u + pre_l1 + nwork + inverse(pre_l1)
    ops += [("cx", Z, P1), ("ccx", N2, u, P1)] + inverse(pre_u)                         # P1 ^= L2
    # G: class flags (kept until the code is written) and n-dependent flags; rotations
    q, t1, fT, fB, B, m4, F3, tg = a[0:8]
    t2 = q                                                                               # q = xp & xn, then t2 = q ^ t1 in place
    jfl = [("cx", yp, yn), ("rccx", xp, xn, q), ("rccx", q, yn, t1), ("cx", t1, q), ("rccx", t2, yp, B)]
    nfl = [("cx", N1, N2), ("rccx", t1, N2, fT), ("cx", yp, N1)] + neg([N1], [("rccx", fT, N1, fB)]) \
        + [("cx", yp, N1)] + neg([N1], [("rccx", B, N1, m4)]) + [("rccx", m4, N2, F3)]
    ops += jfl + nfl
    g = [("x", P2), ("x", P1), ("s", P1), ("rccx", F3, P2, P1), ("sdg", P1), ("x", P1), ("x", P2)]   # P1 ^= F3 & ~P2
    g += _ry45(-1, P2) + [("ccz", F3, P1, P2)] + _ry45(1, P2)                            # controlled-controlled H (F3, P1) on P2
    g += _ry45(-1, P1) + [("ccz", t2, N1, P1)] + _ry45(1, P1)                            # controlled-controlled H (t2, n odd) on P1
    g += [("cx", fB, P1), ("x", P2), ("rccx", F3, P2, tg), ("x", P2)]
    g += _ry(-phi / 2, P1) + [("cz", fT, P1), ("cz", tg, P1)] + _ry(phi / 2, P1) + [("cz", tg, P1), ("cz", fB, P1)]
    g += [("x", P2), ("rccx", F3, P2, tg), ("x", P2)] + tof3(F3, P1, P2)
    ops += g + inverse(nfl)
    # C: kappa = n - delta into (N1, N2, Z); P <- thermometer(floor(J_max) - delta) from the live class flags
    ops += [("cx", P1, N1)] + tof3(N1, P1, N2) + [("cx", P2, N1)]
    ops += [("cx", P2, P1)] + tof3(P1, B, P2) + [("cx", P2, P1), ("cx", B, P2)]          # B: delta -> 2 - delta
    ops += [("cx", t2, P1), ("cx", yn, P1)]                                              # P1 ^= [floor J_max >= 1] = t2 ^ (yp ^ yn)
    ops += inverse(jfl)
    return ops


def basis_change_ops(frame, scratch, ref):
    signs = [op for op in ref["ops"][:16]]
    assert all(op[0] == "z" for op in signs)
    ops = list(signs)
    for c in range(4):
        lp, ln = P_LINK[c], N_LINK[c]
        (P1, P2), (N1, N2) = CORNER_WIRES[c]
        ops += corner(3 * lp, 12 + 3 * lp, 3 * ln, 12 + 3 * ln, P1, P2, N1, N2, frame[c], scratch, ref["phi"])
    return ops


def emit(b, ops):
    for op in ops:
        if op[0] == "rz":
            b.rz(op[1], op[2])
        else:
            getattr(b, op[0])(*op[1:])


def build(spec):
    b = Builder(spec)
    ref = oracle.reference_basis_change()
    frame = b.alloc(4, "frame")
    scratch = b.alloc(N_SCRATCH, "scratch")
    pre = basis_change_ops(frame, scratch, ref)
    emit(b, pre)
    b.free(scratch)
    b.core(ref["sn_wire"])
    scratch = b.alloc(N_SCRATCH, "scratch")
    emit(b, inverse(basis_change_ops(frame, scratch, ref)))
    b.free(scratch)
    b.free(frame)
    return b
