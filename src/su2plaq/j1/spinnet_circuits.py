"""General circuits of the j_max = 1 spin-network encoding (docs/METHODS.md §14.3-14.5; prompts/500 §3.3-3.4, §5).

Registers: d[16], then o[16] if `with_outer`, then ancillas (register "a", 29 qubits, only for circuits that need them).
Class factor (construction G0, §14.5) for sigma in {0,1}^4: frame of 3 CX on the toggle bits, condition flag A, one flag per
distinct signed coupling value (one 12-control Toffoli ladder per bright pair), H + Walsh walk on the frame qubit, uncompute.
Coupling tables are computed from `exact.class_hamiltonians` at build time.  Skeleton independent of the angles; every
rotation angle is c*beta (magnetic) or c*alpha (electric)."""
from __future__ import annotations

import functools

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.j1 import exact
from su2plaq.j1.spinnet import SpinNetJ1

N_FLAG, N_LAD = 18, 10                    # signed coupling values per class (max 18), ladder ancillas
CORNER_BITS = (4, 5, 6, 7, 12, 13, 14, 15)


def _registers(with_outer: bool, ancillas: bool = False) -> QuantumCircuit:
    regs = [QuantumRegister(16, "d")]
    if with_outer:
        regs.append(QuantumRegister(16, "o"))
    if ancillas:
        regs.append(QuantumRegister(1 + N_FLAG + N_LAD, "a"))
    return QuantumCircuit(*regs)


def _ladder(qc, ctrls, pol, anc, tgt):
    """Multi-controlled X onto `tgt` (control polarities `pol`), ladder of relative-phase Toffolis into clean ancillas `anc`
    with one true ccx on the target (Maslov, arXiv:1508.03273); ancillas are returned to |0>."""
    for c, p in zip(ctrls, pol):
        if not p:
            qc.x(c)
    k = len(ctrls)
    if k == 1:
        qc.cx(ctrls[0], tgt)
    elif k == 2:
        qc.ccx(ctrls[0], ctrls[1], tgt)
    else:
        qc.rccx(ctrls[0], ctrls[1], anc[0])
        for i in range(2, k - 1):
            qc.rccx(anc[i - 2], ctrls[i], anc[i - 1])
        qc.ccx(anc[k - 3], ctrls[k - 1], tgt)
        for i in range(k - 2, 1, -1):
            qc.rccx(anc[i - 2], ctrls[i], anc[i - 1])
        qc.rccx(ctrls[0], ctrls[1], anc[0])
    for c, p in zip(ctrls, pol):
        if not p:
            qc.x(c)


@functools.lru_cache(maxsize=None)
def _tables():
    """Per class: {rounded signed coupling value: [(frame invariants m, corner bits, exact value)]} over the bright pairs."""
    enc = SpinNetJ1()
    codes = enc.inner_codes()
    out = {}
    for s, H in zip(exact.CLASS_ORDER, exact.class_hamiltonians(1.0)):
        groups = {}
        for i, j in zip(*np.nonzero(np.triu(np.abs(H) > 1e-13))):
            ci = int(codes[i])
            t = [(ci >> (l if s[l] == 0 else 8 + l)) & 1 for l in range(4)]
            m = (t[0] ^ t[1], t[0] ^ t[2], t[1] ^ t[3])
            corner = tuple((ci >> q) & 1 for q in CORNER_BITS)
            groups.setdefault(round(float(H[i, j]), 10), []).append((m, corner, float(H[i, j])))
        out[s] = groups
    return out


def _class(qc, d, a, sigma, beta):
    A, F, LAD = a[0], [a[1 + i] for i in range(N_FLAG)], [a[1 + N_FLAG + i] for i in range(N_LAD)]
    groups = _tables()[tuple(sigma)]
    vals = sorted(groups)
    if len(vals) > N_FLAG:
        raise ValueError(f"class {sigma} has {len(vals)} coupling values, more than {N_FLAG} flag ancillas")
    tog = [d[l] if sigma[l] == 0 else d[8 + l] for l in range(4)]
    cond = [d[8 + l] if sigma[l] == 0 else d[l] for l in range(4)]
    cpol = [0 if sigma[l] == 0 else 1 for l in range(4)]
    ctr = [A, tog[1], tog[2], tog[3]] + [d[q] for q in CORNER_BITS]

    def flags():
        for fi, v in enumerate(vals):
            for m, corner, _ in groups[v]:
                _ladder(qc, ctr, [1, m[0], m[1], m[2]] + list(corner), LAD, F[fi])

    qc.cx(tog[1], tog[3])
    qc.cx(tog[0], tog[1])
    qc.cx(tog[0], tog[2])
    _ladder(qc, cond, cpol, LAD, A)
    flags()
    qc.h(tog[0])
    phis = [float(np.mean([g[2] for g in groups[v]])) for v in vals]
    if abs(sum(phis)) > 1e-12:
        qc.rz(beta * sum(phis), tog[0])
    for fi, phi in enumerate(phis):
        qc.cx(F[fi], tog[0])
        qc.rz(-beta * phi, tog[0])
        qc.cx(F[fi], tog[0])
    qc.h(tog[0])
    flags()
    _ladder(qc, cond, cpol, LAD, A)
    qc.cx(tog[0], tog[2])
    qc.cx(tog[0], tog[1])
    qc.cx(tog[1], tog[3])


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
    """One class factor exp(-i beta H_sigma) on the inner labels (8 to 128 commuting two-level rotations)."""
    sigma = tuple(int(x) for x in sigma)
    if sigma not in exact.CLASS_ORDER:
        raise ValueError(f"sigma must be a tuple of four bits, got {sigma!r}")
    qc = _registers(with_outer, ancillas=True)
    _class(qc, qc.qregs[0], qc.qregs[-1], sigma, beta)
    return qc


def build_UB(beta, with_outer=False):
    """Magnetic layer U_B = U_15 ... U_1 U_0, class 0000 first (docs/METHODS.md §14.3)."""
    qc = _registers(with_outer, ancillas=True)
    for s in exact.CLASS_ORDER:
        _class(qc, qc.qregs[0], qc.qregs[-1], s, beta)
    return qc


def build_step(alpha, beta, with_outer=False):
    """First-order step U_B(beta) U_E(alpha): electric layer first (inner links only; the outer row is a separate option of
    `build_UE`)."""
    qc = _registers(with_outer, ancillas=True)
    _electric_row(qc, qc.qregs[0], 4, alpha)
    for s in exact.CLASS_ORDER:
        _class(qc, qc.qregs[0], qc.qregs[-1], s, beta)
    return qc
