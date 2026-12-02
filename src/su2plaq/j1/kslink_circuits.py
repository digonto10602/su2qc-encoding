"""General circuits of the KS link basis at j_max = 1 (prompts/503 §3.2-3.3, steps 16.2-16.3; docs/METHODS.md §14.12).

Registers of every circuit, in this order: d[24], o[32] only if `with_outer`, f[4] (frame qubits, if the circuit has a basis
change), a[n] (scratch).  `f` and `a` start and end in |0>.  "Frame wire" w: 0..23 = d[w], 24..27 = f[w - 24].

General circuit = T^dagger C T.  T = basis change = Clebsch-Gordan transform at the four corners: 16 `z` gates (the signs
(-1)^(2j - k_L) of the left ends), then one corner transform per corner.  C = the M12 spin-network label circuit, data qubit s
on the frame wire SN_WIRE[s].  After T the j fields are unchanged, the P pair of corner c holds the thermometer code of
floor(J_c) (the spin-network corner bits), and (N1, N2, f[c]) = KAPPA_WIRE[c] hold kappa_c = J_c - M_c in binary, least
significant first.

Corner transform (Bacon-Chuang-Harrow, arXiv:quant-ph/0601001, Sec. IV A and V B: rotations controlled by the irrep labels,
written out for j <= 1).  It acts on the m fields P = (P1, P2) of the p end and N = (N1, N2) of the n end and on the frame qubit
Z, controlled by the two j fields ap = (ap1, ap2), an = (an1, an2):
    A  adder:       n = k_p + k_n  (M = j_p + j_n - n is conserved) into (N1, N2, Z) in binary; P keeps k_p.
    N  slot index:  P <- thermometer(i), i = k_p - max(0, n - 2 j_n), the position inside the block of fixed (j_p, j_n, n).
    G  rotations:   every block is 1x1, 2x2 or (j_p = j_n = 1, n = 2) 3x3: Hadamard for 1/2 x 1/2 and the two-state blocks of
                    1 x 1 (`ch`); for 1/2 x 1, 1 x 1/2 the rotation R_y(phi) Z with cos(phi/2) = sqrt(2/3), as
                    ry(-phi/2); cz(flag); ry(phi/2); the 3x3 block as two of these.
    C  frame code:  kappa = n - delta and floor(J) = floor(J_max) - delta, delta = position of J below J_max = j_p + j_n.
Flags are computed with relative-phase Toffolis (`rccx`, Maslov arXiv:1508.03273) in compute/uncompute sandwiches (METHODS
§11.1(g)).  sqrt(2/3) is not in Z[1/sqrt(2), i] (Giles-Selinger, arXiv:1212.0506), so the two rotations per corner have a
constant angle PHI/2 that no Clifford+T circuit reproduces exactly.  Correctness rests on the exhaustive acceptance test
M16-T1 (all 38 416 codes) and on tests/unit/test_j1_kslink_unit.py (one corner, 36 codes, sympy CG table)."""
from __future__ import annotations

import math

from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.j1 import spinnet_circuits as sc
from su2plaq.j1.kslink import CORNER_INNER, N_DATA, N_FRAME, N_OUTER

PHI = 2.0 * math.atan2(math.sqrt(1.0 / 3.0), math.sqrt(2.0 / 3.0))     # cos(PHI/2) = sqrt(2/3) = <1/2 1/2, 1 0 | 3/2 1/2>
N_ANC_T = 13                                                            # scratch qubits of one corner transform


def _field(link: int, end: str) -> tuple:
    """(low wire, high wire) of the m field of an end: field 1 for 'L' (k_L), field 2 for 'R' (k_R)."""
    f = 1 if end == "L" else 2
    return 3 * link + f, 12 + 3 * link + f


CORNER_WIRES = tuple((_field(*CORNER_INNER[c][0]), _field(*CORNER_INNER[c][1])) for c in range(4))    # ((P1, P2), (N1, N2))
SN_WIRE: tuple = tuple([3 * l for l in range(4)] + [CORNER_WIRES[c][0][0] for c in range(4)]
                       + [12 + 3 * l for l in range(4)] + [CORNER_WIRES[c][0][1] for c in range(4)])
KAPPA_WIRE: tuple = tuple((CORNER_WIRES[c][1][0], CORNER_WIRES[c][1][1], N_DATA + c) for c in range(4))
SIGN_WIRES: tuple = tuple(w for l in range(4) for w in (3 * l, 12 + 3 * l, 3 * l + 1, 12 + 3 * l + 1))   # (-1)^(2j - k_L)


def _ry(th: float, q: int) -> list:
    """R_y(th) = S H R_z(th) H S^dagger written as a gate list (circuit order: sdg first)."""
    return [("sdg", q), ("h", q), ("rz", th, q), ("h", q), ("s", q)]


def corner_ops(ap1, ap2, an1, an2, P1, P2, N1, N2, Z, s) -> list:
    """Gate list (name, wires...; `rz` as ("rz", angle, wire)) of the corner transform; `s` = 13 clean scratch wires."""
    L1, L2, w, t = s[0], s[1], s[2], s[3]
    # A: adder
    ops = [("cx", N2, N1), ("ccx", P1, N1, N2), ("cx", P1, N1),
           ("rccx", P2, N1, t), ("ccx", t, N2, Z), ("cx", t, N2), ("rccx", P2, N1, t), ("cx", P2, N1)]
    # N: slot index, P <- thermometer(k_p - lo), lo = max(0, n - 2 j_n); L1 = [lo >= 1], L2 = [lo = 2]
    pred = [("x", an2), ("rccx", an1, an2, w), ("x", an2), ("rccx", N1, N2, t), ("x", an1),
            ("rccx", an1, N1, L1), ("rccx", an1, N2, L1), ("rccx", an1, N2, L2), ("x", an1),
            ("rccx", w, N2, L1), ("rccx", w, t, L2), ("rccx", an2, t, L1), ("rccx", an2, Z, L1), ("rccx", an2, Z, L2)]
    ops += pred + [("x", P2), ("ccx", L1, P2, P1), ("x", P2), ("ccx", L1, P1, P2), ("cx", L2, P1)] + pred[::-1]
    # G: rotations controlled by the flags (computed, used, uncomputed)
    q, t1, t2, fH, fT, m1, m2, fB, m3, m4, F3, tb, tg = s[0:13]
    flags = [("cx", ap2, an2), ("cx", N1, N2), ("rccx", ap1, an1, q),
             ("x", an2), ("rccx", q, an2, t2), ("x", an2), ("rccx", q, an2, t1),
             ("rccx", t2, N1, fH), ("rccx", t1, N2, fT),
             ("rccx", fT, ap2, m1), ("rccx", m1, N1, fB),
             ("x", ap2), ("x", N1), ("rccx", fT, ap2, m2), ("rccx", m2, N1, fB), ("x", N1), ("x", ap2),
             ("rccx", t2, ap2, m3), ("x", N1), ("rccx", m3, N1, m4), ("x", N1), ("rccx", m4, N2, F3)]
    ops += flags
    ops += [("x", P2), ("ccx", F3, P2, P1), ("x", P2), ("rccx", F3, P1, tb), ("ch", tb, P2), ("rccx", F3, P1, tb)]
    ops += [("ch", fH, P1), ("cx", fB, P1), ("x", P2), ("rccx", F3, P2, tg), ("x", P2)]
    ops += _ry(-PHI / 2, P1) + [("cz", fT, P1), ("cz", tg, P1)] + _ry(PHI / 2, P1) + [("cz", tg, P1), ("cz", fB, P1)]
    ops += [("x", P2), ("rccx", F3, P2, tg), ("x", P2), ("ccx", F3, P1, P2)]
    ops += flags[::-1]
    # C: frame code, kappa = n - delta and P <- thermometer(floor(J_max) - delta)
    s11 = s[0]
    ops += [("cx", P1, N1), ("ccx", P1, N1, N2), ("cx", P2, N1), ("rccx", ap2, an2, s11),
            ("cx", P2, P1), ("ccx", s11, P1, P2), ("cx", P2, P1), ("cx", s11, P2), ("rccx", ap2, an2, s11),
            ("ccx", ap1, an1, P1), ("x", an1), ("ccx", ap2, an1, P1), ("x", an1), ("x", ap1), ("ccx", ap1, an2, P1), ("x", ap1)]
    return ops


_INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}      # x z h cx cz ccx rccx ch are self-inverse


def inverse_ops(ops: list) -> list:
    """Gate-for-gate inverse of a gate list: reversed order, every gate replaced by its inverse, `rz` angles negated."""
    out = []
    for op in reversed(ops):
        if op[0] == "rz":
            out.append(("rz", -op[1], op[2]))
        else:
            out.append((_INV.get(op[0], op[0]),) + tuple(op[1:]))
    return out


def corner_wire_ops(c: int, scratch: list) -> list:
    """Corner transform of corner c on frame wires (j fields of the p and n links, m fields, frame qubit 24 + c)."""
    (lp, _), (ln, _) = CORNER_INNER[c]
    (P1, P2), (N1, N2) = CORNER_WIRES[c]
    return corner_ops(3 * lp, 12 + 3 * lp, 3 * ln, 12 + 3 * ln, P1, P2, N1, N2, N_DATA + c, scratch)


def basis_change_ops(inverse: bool = False) -> list:
    """Gate list of T (or T^dagger) on frame wires 0..27 and scratch wires 28 + k = a[k]."""
    ops = [("z", w) for w in SIGN_WIRES]
    for c in range(4):
        ops += corner_wire_ops(c, [N_DATA + N_FRAME + k for k in range(N_ANC_T)])
    return inverse_ops(ops) if inverse else ops


def _registers(with_outer: bool, n_frame: int, n_anc: int):
    regs = [QuantumRegister(N_DATA, "d")]
    if with_outer:
        regs.append(QuantumRegister(N_OUTER, "o"))
    if n_frame:
        regs.append(QuantumRegister(n_frame, "f"))
    if n_anc:
        regs.append(QuantumRegister(n_anc, "a"))
    qc = QuantumCircuit(*regs)
    by_name = {r.name: r for r in qc.qregs}
    wires = list(by_name["d"]) + list(by_name.get("f", [])) + list(by_name.get("a", []))     # frame wires, then scratch
    return qc, wires


def _emit(qc: QuantumCircuit, wires: list, ops: list) -> None:
    for op in ops:
        if op[0] == "rz":
            qc.rz(op[1], wires[op[2]])
        else:
            getattr(qc, op[0])(*[wires[w] for w in op[1:]])


def basis_change(inverse: bool = False, with_outer: bool = False) -> QuantumCircuit:
    """T (or T^dagger, the gate-for-gate inverse): registers d[24] (+ o[32]), f[4], a[13]."""
    qc, wires = _registers(with_outer, N_FRAME, N_ANC_T)
    _emit(qc, wires, basis_change_ops(inverse))
    return qc


def wrap_core(sn_qc: QuantumCircuit, with_outer: bool = False) -> QuantumCircuit:
    """T^dagger C T for a spin-network circuit C = `sn_qc` on register d[16] (+ ancilla registers, no register "o").
    Data qubit s of C goes to frame wire SN_WIRE[s]; its other qubits go to a[0..] (shared with the scratch of T)."""
    regs = {r.name: r for r in sn_qc.qregs}
    if "o" in regs:
        raise ValueError("wrap_core: the spin-network circuit must not carry its outer register")
    if "d" not in regs or regs["d"].size != 16:
        raise ValueError("wrap_core: register d[16] required")
    data = [sn_qc.find_bit(q).index for q in regs["d"]]
    anc = [i for i in range(sn_qc.num_qubits) if i not in set(data)]
    qc, wires = _registers(with_outer, N_FRAME, max(len(anc), N_ANC_T))
    where = {i: wires[SN_WIRE[s]] for s, i in enumerate(data)}
    where.update({i: wires[N_DATA + N_FRAME + k] for k, i in enumerate(anc)})
    _emit(qc, wires, basis_change_ops(False))
    qc.compose(sn_qc, qubits=[where[i] for i in range(sn_qc.num_qubits)], inplace=True)
    _emit(qc, wires, basis_change_ops(True))
    return qc


def build_UE(alpha: float, with_outer: bool = False, include_outer_electric: bool = False) -> QuantumCircuit:
    """Native electric layer, no basis change (T is diagonal in, and leaves alone, the j fields): j (j + 1) = 3/4 on the low
    and 5/4 on the high thermometer bit of each 2 j field, so p(-3 alpha / 4) on d[3 l] and p(-5 alpha / 4) on d[12 + 3 l];
    the outer row (optional) the same on o[2 k], o[16 + 2 k]."""
    if include_outer_electric and not with_outer:
        raise ValueError("include_outer_electric requires with_outer=True")
    qc, _ = _registers(with_outer, 0, 0)
    d = qc.qregs[0]
    for l in range(4):
        qc.p(-0.75 * alpha, d[3 * l])
        qc.p(-1.25 * alpha, d[12 + 3 * l])
    if include_outer_electric:
        o = qc.qregs[1]
        for k in range(8):
            qc.p(-0.75 * alpha, o[2 * k])
            qc.p(-1.25 * alpha, o[16 + 2 * k])
    return qc


def build_class(sigma, beta: float, with_outer: bool = False) -> QuantumCircuit:
    return wrap_core(sc.build_class(sigma, beta), with_outer)


def build_UB(beta: float, with_outer: bool = False) -> QuantumCircuit:
    return wrap_core(sc.build_UB(beta), with_outer)


def build_step(alpha: float, beta: float, with_outer: bool = False) -> QuantumCircuit:
    """U_1 = U_B(beta) U_E(alpha) = T^dagger (C_B C_E) T; the electric layer sits inside the wrap (it commutes with T)."""
    return wrap_core(sc.build_step(alpha, beta), with_outer)
