"""General circuits of the j_max = 1 spin-network encoding (docs/METHODS.md §14.4-14.5; prompts/500 §3.3-3.4, §5).

Registers: d[16], then o[16] if `with_outer`, then ancillas.  Built so far (step 12.6): the electric layer `build_UE`.
`build_class`, `build_UB`, `build_step` are stubs until the magnetic-layer decision Q1 (prompts/500 §9) is taken."""
from __future__ import annotations

from qiskit import QuantumCircuit, QuantumRegister

from su2plaq._stub import todo


def _registers(with_outer: bool) -> QuantumCircuit:
    regs = [QuantumRegister(16, "d")]
    if with_outer:
        regs.append(QuantumRegister(16, "o"))
    return QuantumCircuit(*regs)


def _electric_row(qc: QuantumCircuit, reg, n_links: int, alpha: float) -> None:
    """Phase exp(-i alpha j(j+1)) on `n_links` links of a thermometer register: p(-3 alpha/4) on [j >= 1/2], p(-5 alpha/4) on
    [j = 1] (3/4 + 5/4 = 2 = j(j+1) at j = 1)."""
    for k in range(n_links):
        qc.p(-0.75 * alpha, reg[k])
        qc.p(-1.25 * alpha, reg[8 + k])


def build_UE(alpha, with_outer=False, include_outer_electric=False):
    """Electric layer exp(-i alpha H_E): 8 phase gates on the four inner links of d; with `include_outer_electric` the same
    on the eight outer links of o (16 more).  No CX, no ancilla."""
    if include_outer_electric and not with_outer:
        raise ValueError("include_outer_electric requires with_outer=True")
    qc = _registers(with_outer)
    d = qc.qregs[0]
    _electric_row(qc, d, 4, alpha)
    if include_outer_electric:
        _electric_row(qc, qc.qregs[1], 8, alpha)
    return qc


def build_class(sigma, beta, with_outer=False):
    todo("j1.spinnet_circuits.build_class")


def build_UB(beta, with_outer=False):
    todo("j1.spinnet_circuits.build_UB")


def build_step(alpha, beta, with_outer=False):
    todo("j1.spinnet_circuits.build_step")
