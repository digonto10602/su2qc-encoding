"""SUMMARY: M16-frame Clebsch-Gordan corner transform rebuilt with minimum-AND block flags in one merged rccx sandwich (L1, L2, t1, fH, fPhi, T3), a 2-Toffoli adder, H x ry(+-Delta) for every 2x2 block, a 3-Givens Euler 3x3 block from 2-control uniformly controlled ry, and s-rccx-sdg Toffolis with S/Z/CZ phase fixes: 150 CX per corner (reference 243), 2012 CX total (seed 2756).
DISCOVERY: Every block flag of the corner transform in the slot layout (P = thermometer(k_p - lo), N = n binary) has an exact 1- or 2-AND form on the 45 (j_p, j_n, n) contexts: L1 = (an1+n0)(an2+n0)(n0+n1)+n1+n2, L2 = n1 ~an2 ~(an1+n0)+n2, t1 = x(ap2+an2), fH = (x+t1) n0, fPhi = t1 (n0+n1), T3 = y (n1+L1)+n2 (x = ap1 an1, y = ap2 an2); 10 ANDs replace the reference's 22 rccx flags.
DISCOVERY: Each 2x2 slot block equals H . ry(eps Delta), eps = 0 (H type), +1 (A), -1 (B), Delta = pi/2 - phi, so all Phi rotations are X^q ry(Delta/2) X^p ry(Delta/2) X^(p+q) with p = not fPhi, q = ap2+n0+1; the 3x3 block times diag(1,1,-1) = G01(-5pi/3) G12(pi+phi) G01(3pi/2) on the thermometer slot code. A multiplexer over linear forms alone needs 5 controls (kernel bound), so flags win.
DISCOVERY: Adder n = k_p + k_n with 2 Toffolis + 5 CX using k_p binary = (P1+P2, P2): CX(N2,N1); Tof(P2,N2;Z); CX(P2,P1); CX(P2,N2); Tof(P1,N1;N2); CX(P1,N1); CX(P2,P1) (22 CX in the reference, 14 here after rccx substitution).
"""
FAMILY = "F1-transcoder"
PARENT = None

from su2plaq.j1.kswrap import oracle
from su2plaq.j1.kswrap.builder import Builder

# One corner transform on local wires: 0 ap1, 1 ap2, 2 an1, 3 an2 (2j fields of the p and n ends, read-only overall),
# 4 P1, 5 P2, 6 N1, 7 N2 (m fields), 8 Z (frame ancilla = kappa bit 2), 9.. clean scratch ancillas (11).
# Afterwards P = thermometer(floor J), (N1, N2, Z) = kappa = J - M in binary (the M16 frame); 150 CX per corner.
CORNER = [
    ('cx', 7, 6),
    ('rccx', 5, 7, 8),
    ('sdg', 8),
    ('cx', 5, 4),
    ('cx', 5, 7),
    ('sdg', 7),
    ('rccx', 4, 6, 7),
    ('s', 7),
    ('cz', 4, 7),
    ('cx', 4, 6),
    ('cx', 5, 4),
    ('rccx', 0, 2, 9),
    ('rccx', 1, 3, 10),
    ('cx', 6, 2),
    ('cx', 6, 3),
    ('rccx', 2, 3, 13),
    ('cx', 6, 7),
    ('rccx', 13, 7, 11),
    ('cx', 6, 7),
    ('cx', 7, 11),
    ('cx', 8, 11),
    ('cx', 6, 3),
    ('x', 3),
    ('x', 2),
    ('rccx', 7, 3, 14),
    ('rccx', 14, 2, 12),
    ('x', 3),
    ('cx', 8, 12),
    ('cx', 1, 3),
    ('rccx', 9, 3, 15),
    ('cx', 15, 9),
    ('rccx', 9, 6, 16),
    ('cx', 6, 7),
    ('rccx', 15, 7, 17),
    ('cx', 6, 7),
    ('cx', 11, 7),
    ('rccx', 10, 7, 19),
    ('cx', 8, 19),
    ('x', 5),
    ('sdg', 4),
    ('rccx', 11, 5, 4),
    ('s', 4),
    ('z', 11),
    ('x', 5),
    ('sdg', 5),
    ('rccx', 11, 4, 5),
    ('cz', 11, 4),
    ('cx', 12, 4),
    ('cx', 17, 4),
    ('cx', 1, 4),
    ('cx', 6, 4),
    ('sdg', 4),
    ('h', 4),
    ('rz', 0.16991845472706102, 4),
    ('h', 4),
    ('s', 4),
    ('x', 4),
    ('cx', 17, 4),
    ('sdg', 4),
    ('h', 4),
    ('rz', 0.16991845472706102, 4),
    ('h', 4),
    ('s', 4),
    ('cx', 1, 4),
    ('cx', 6, 4),
    ('x', 4),
    ('ch', 16, 4),
    ('ch', 17, 4),
    ('cz', 19, 5),
    ('sdg', 4),
    ('h', 4),
    ('rz', 1.1780972450961724, 4),
    ('h', 4),
    ('s', 4),
    ('cx', 19, 4),
    ('sdg', 4),
    ('h', 4),
    ('rz', -1.1780972450961724, 4),
    ('h', 4),
    ('s', 4),
    ('cx', 5, 4),
    ('sdg', 4),
    ('h', 4),
    ('rz', -1.1780972450961724, 4),
    ('h', 4),
    ('s', 4),
    ('cx', 19, 4),
    ('sdg', 4),
    ('h', 4),
    ('rz', 1.1780972450961724, 4),
    ('h', 4),
    ('s', 4),
    ('cx', 5, 4),
    ('h', 5),
    ('rz', 1.093138017732642, 5),
    ('h', 5),
    ('s', 5),
    ('cx', 19, 5),
    ('sdg', 5),
    ('h', 5),
    ('rz', -1.093138017732642, 5),
    ('h', 5),
    ('s', 5),
    ('cx', 4, 5),
    ('sdg', 5),
    ('h', 5),
    ('rz', 1.093138017732642, 5),
    ('h', 5),
    ('s', 5),
    ('cx', 19, 5),
    ('sdg', 5),
    ('h', 5),
    ('rz', -1.093138017732642, 5),
    ('h', 5),
    ('s', 5),
    ('cx', 4, 5),
    ('sdg', 4),
    ('h', 4),
    ('rz', -1.3089969389957472, 4),
    ('h', 4),
    ('s', 4),
    ('cx', 19, 4),
    ('sdg', 4),
    ('h', 4),
    ('rz', 1.3089969389957472, 4),
    ('h', 4),
    ('s', 4),
    ('cx', 5, 4),
    ('sdg', 4),
    ('h', 4),
    ('rz', 1.3089969389957472, 4),
    ('h', 4),
    ('s', 4),
    ('cx', 19, 4),
    ('sdg', 4),
    ('h', 4),
    ('rz', -1.3089969389957472, 4),
    ('h', 4),
    ('s', 4),
    ('cx', 5, 4),
    ('cx', 8, 19),
    ('rccx', 10, 7, 19),
    ('cx', 11, 7),
    ('cx', 6, 7),
    ('rccx', 15, 7, 17),
    ('cx', 6, 7),
    ('rccx', 9, 6, 16),
    ('cx', 15, 9),
    ('rccx', 9, 3, 15),
    ('cx', 1, 3),
    ('cx', 8, 12),
    ('x', 3),
    ('rccx', 14, 2, 12),
    ('rccx', 7, 3, 14),
    ('x', 2),
    ('x', 3),
    ('cx', 6, 3),
    ('cx', 8, 11),
    ('cx', 7, 11),
    ('cx', 6, 7),
    ('rccx', 13, 7, 11),
    ('cx', 6, 7),
    ('rccx', 2, 3, 13),
    ('cx', 6, 3),
    ('cx', 6, 2),
    ('cx', 4, 6),
    ('s', 7),
    ('rccx', 4, 6, 7),
    ('sdg', 7),
    ('cz', 4, 7),
    ('cx', 5, 6),
    ('cx', 5, 4),
    ('sdg', 5),
    ('rccx', 10, 4, 5),
    ('s', 5),
    ('z', 5),
    ('cx', 5, 4),
    ('cx', 10, 5),
    ('cx', 9, 4),
    ('x', 2),
    ('sdg', 4),
    ('rccx', 1, 2, 4),
    ('cz', 1, 4),
    ('x', 2),
    ('x', 0),
    ('rccx', 0, 3, 4),
    ('s', 4),
    ('cz', 0, 3),
    ('x', 0),
    ('rccx', 1, 3, 10),
    ('rccx', 0, 2, 9),
]
N_SCR = 11


def emit(b, ops, wire):
    for op in ops:
        if op[0] == "rz":
            b.rz(op[1], wire[op[2]])
        else:
            getattr(b, op[0])(*[wire[w] for w in op[1:]])


def inverse(ops):
    inv = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
    return [("rz", -op[1], op[2]) if op[0] == "rz" else (inv.get(op[0], op[0]),) + tuple(op[1:]) for op in reversed(ops)]


def pre_ops(frame, scratch):
    """Basis change on global wires: left-end signs, then the corner transform at each corner."""
    geo = oracle.corner_geometry()
    ops = [("z", w) for w in geo["sign_wires"]]
    for c in range(4):
        (lp, _), (ln, _) = geo["corner_inner"][c]
        (P1, P2), (N1, N2) = geo["corner_wires"][c]
        wire = [3 * lp, 12 + 3 * lp, 3 * ln, 12 + 3 * ln, P1, P2, N1, N2, frame[c]] + list(scratch)
        for op in CORNER:
            if op[0] == "rz":
                ops.append(("rz", op[1], wire[op[2]]))
            else:
                ops.append((op[0],) + tuple(wire[w] for w in op[1:]))
    return ops


def build(spec):
    b = Builder(spec)
    sn_wire = oracle.reference_basis_change()["sn_wire"]
    frame = b.alloc(4, "frame")
    scratch = b.alloc(N_SCR, "scratch")
    ops = pre_ops(frame, scratch)
    emit(b, ops, list(range(1000)))
    b.free(scratch)
    b.core(sn_wire)
    scratch2 = b.alloc(N_SCR, "scratch")
    ops2 = pre_ops(frame, scratch2)
    emit(b, inverse(ops2), list(range(1000)))
    b.free(scratch2)
    b.free(frame)
    return b
