"""LSH circuits at j_max = 1 (prompts/502 §3.4-3.5, steps 14.4-14.7; docs/METHODS.md §14.11).

Registers: d[24], then o[24] if `with_outer`, then ancillas (register "a").  Data wire of thermometer bit: low bit of loop number
k of 'in' site c at d[3c + k], high bit at d[12 + 3c + k] (see `su2plaq.j1.lsh`).

General circuit = T^dagger C_sn T.  The transcoder T is a reversible classical circuit that rewrites the LSH inner code of a
label into the spin-network inner code of the same label (bit layout of `su2plaq.j1.spinnet`) on the 16 wires `SN_WIRE`; the
eight spare data wires and the ancilla return/stay |0>.  C_sn is the M12 spin-network circuit on those wires.  Per site
(X, Y, Z) = (l_pn, l_nv, l_vp) in thermometer pairs, N_p = Z + X, N_n = X + Y, N_v = Y + Z = 2 J:
    1. Z <- X + Z (= N_p),  2. X <- X + Y (= N_n),  3. Y <- floor(J) with g = [N_n > N_p] on one ancilla (computed, used, uncomputed),
and after the four sites the Z pair of site c, which holds N_p(c) = N_n(c - 1) (Abelian Gauss law), is cleared by two CX from
the X pair of site c - 1.  The construction is the planner's own (no literature source); correctness rests on the exhaustive
acceptance test M14-T1.  `rccx` = relative-phase Toffoli (Maslov, arXiv:1508.03273), used only in compute/uncompute pairs.
The electric layer is native: j (j + 1) = 3/4 (a_1 + b_1) + 5/4 (a_2 + b_2) + 1/2 a_1 b_1 on the thermometer bits of the two loop
numbers a, b through a link (N = a + b <= 2)."""
from __future__ import annotations

from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.j1 import spinnet_circuits as sc

N_DATA, N_OUTER, N_NCORNER = 24, 24, 4
N_ANC_T = 1                                          # ancilla of the transcoder (g)
# spin-network data bit s -> LSH data wire: link bits [N_n >= 1] at l_pn wires, corner bits [floor J >= 1] at l_nv wires,
# then the high bits (+12); the Z pair and the eight spare wires 3c + 2, 12 + 3c + 2 are |0> afterwards.
SN_WIRE: tuple = tuple([3 * c for c in range(4)] + [3 * c + 1 for c in range(4)]
                       + [12 + 3 * c for c in range(4)] + [12 + 3 * c + 1 for c in range(4)])
SPARE_WIRES: tuple = tuple([3 * c + 2 for c in range(4)] + [12 + 3 * c + 2 for c in range(4)])
G = -1                                               # symbolic wire of the transcoder ancilla in `site_ops`


def site_ops(c: int, upto: int = 4) -> list:
    """Gate list (name, wires...) of the in-place map of site c, steps 1..`upto` (data wires are indices of d; G = ancilla)."""
    x1, y1, z1, x2, y2, z2 = 3 * c, 3 * c + 1, 3 * c + 2, 12 + 3 * c, 12 + 3 * c + 1, 12 + 3 * c + 2
    step1 = [("ccx", x1, z1, z2), ("cx", x1, z1), ("ccx", x1, z2, z1), ("cx", x2, z2)]          # Z <- X + Z
    step2 = [("ccx", y1, x1, x2), ("cx", y1, x1), ("ccx", y1, x2, x1), ("cx", y2, x2)]          # X <- X + Y
    step3 = [("x", z1), ("x", z2), ("cx", x2, x1), ("rccx", x1, z1, G), ("rccx", x2, z2, G),    # g = [N_n > N_p]
             ("ccx", G, y2, y1), ("cx", G, y1), ("ccx", G, y1, y2),                              # Y <- Y - 1 if g
             ("rccx", x2, z2, G), ("rccx", x1, z1, G), ("cx", x2, x1), ("x", z2), ("x", z1),     # uncompute g
             ("x", x1), ("ccx", x1, z2, y1), ("x", x1)]                                          # Y <- Y + 1 if N_n = 0 and N_p = 2
    return [op for step in (step1, step2, step3)[:upto] for op in step]


def link_clear_ops() -> list:
    """Step 4: clear the Z pair of every site with the X pair of the previous site (low bits, then high bits)."""
    return ([("cx", 3 * ((c - 1) % 4), 3 * c + 2) for c in range(4)]
            + [("cx", 12 + 3 * ((c - 1) % 4), 12 + 3 * c + 2) for c in range(4)])


def transcoder_ops() -> list:
    return [op for c in range(4) for op in site_ops(c)] + link_clear_ops()


def _emit(qc: QuantumCircuit, ops, d, g) -> None:
    for name, *w in ops:
        getattr(qc, name)(*[g if i == G else d[i] for i in w])


def _registers(with_outer: bool, n_anc: int) -> QuantumCircuit:
    regs = [QuantumRegister(N_DATA, "d")]
    if with_outer:
        regs.append(QuantumRegister(N_OUTER, "o"))
    if n_anc:
        regs.append(QuantumRegister(n_anc, "a"))
    return QuantumCircuit(*regs)


def _transcode(qc: QuantumCircuit, d, g, inverse: bool) -> None:
    ops = transcoder_ops()
    _emit(qc, reversed(ops) if inverse else ops, d, g)       # every gate of the list is its own inverse


def transcoder(inverse: bool = False, with_outer: bool = False) -> QuantumCircuit:
    """LSH inner code -> spin-network inner code on the wires `SN_WIRE` (or the inverse); d[24] (+ o[24]) + 1 ancilla."""
    qc = _registers(with_outer, N_ANC_T)
    _transcode(qc, qc.qregs[0], qc.qregs[-1][0], inverse)
    return qc


def wrap_spinnet(sn_qc: QuantumCircuit, with_outer: bool = False) -> QuantumCircuit:
    """T^dagger C T for a spin-network circuit C on register d[16] (+ ancilla qubits, any registers but "o").  Data qubit s of C
    goes to wire SN_WIRE[s]; its other qubits become the ancilla register "a" (the transcoder's ancilla is a[0], shared)."""
    regs = {r.name: r for r in sn_qc.qregs}
    if "o" in regs:
        raise ValueError("wrap_spinnet: the spin-network circuit must not carry its outer register o[16]")
    if "d" not in regs or regs["d"].size != 16:
        raise ValueError("wrap_spinnet: register d[16] required")
    anc_idx = [i for i in range(sn_qc.num_qubits) if i not in {sn_qc.find_bit(q).index for q in regs["d"]}]
    qc = _registers(with_outer, max(len(anc_idx), N_ANC_T))
    d, a = qc.qregs[0], qc.qregs[-1]
    mapping = {sn_qc.find_bit(q).index: d[SN_WIRE[s]] for s, q in enumerate(regs["d"])}
    mapping.update({i: a[k] for k, i in enumerate(anc_idx)})
    _transcode(qc, d, a[0], inverse=False)
    qc.compose(sn_qc, qubits=[mapping[i] for i in range(sn_qc.num_qubits)], inplace=True)
    _transcode(qc, d, a[0], inverse=True)
    return qc


def _electric_link(qc: QuantumCircuit, reg, c: int, ka: int, kb: int, alpha: float) -> None:
    """exp(-i alpha j (j + 1)) of the link through loop numbers ka, kb of site c in `reg`: 4 phases + 1 controlled phase."""
    a1, a2, b1, b2 = reg[3 * c + ka], reg[12 + 3 * c + ka], reg[3 * c + kb], reg[12 + 3 * c + kb]
    qc.p(-0.75 * alpha, a1)
    qc.p(-0.75 * alpha, b1)
    qc.p(-1.25 * alpha, a2)
    qc.p(-1.25 * alpha, b2)
    qc.cp(-0.5 * alpha, a1, b1)


def build_UE(alpha: float, with_outer: bool = False, include_outer_electric: bool = False) -> QuantumCircuit:
    """Native electric layer exp(-i alpha H_E) on the four inner links n(c) (N_n = l_pn + l_nv), no ancilla.  With
    `include_outer_electric` (needs `with_outer`): the eight outer links of o as well (N_1 = l_v1 + l_12, N_2 = l_12 + l_2v)."""
    if include_outer_electric and not with_outer:
        raise ValueError("include_outer_electric requires with_outer=True")
    qc = _registers(with_outer, 0)
    for c in range(N_NCORNER):
        _electric_link(qc, qc.qregs[0], c, 0, 1, alpha)
    if include_outer_electric:
        for c in range(N_NCORNER):
            _electric_link(qc, qc.qregs[1], c, 2, 0, alpha)
            _electric_link(qc, qc.qregs[1], c, 0, 1, alpha)
    return qc


def build_class(sigma, beta: float, with_outer: bool = False) -> QuantumCircuit:
    """Class factor exp(-i beta H_sigma): the spin-network class circuit wrapped by the transcoder."""
    return wrap_spinnet(sc.build_class(sigma, beta), with_outer)


def build_UB(beta: float, with_outer: bool = False) -> QuantumCircuit:
    """Magnetic layer: the spin-network U_B (16 classes in order) wrapped as a whole (one T, one T^dagger)."""
    return wrap_spinnet(sc.build_UB(beta), with_outer)


def build_step(alpha: float, beta: float, with_outer: bool = False) -> QuantumCircuit:
    """Trotter step U_B(beta) U_E(alpha): the spin-network step wrapped as a whole (its electric layer is inside the wrap)."""
    return wrap_spinnet(sc.build_step(alpha, beta), with_outer)
