"""Layered verification of KS-link circuits at j_max = 1 (prompts/503 §3.4, §5, step 16.4; docs/METHODS.md §14.12).

A KS-link circuit has the form  T^dagger C T  (T = `kslink_circuits.basis_change`, C = a spin-network label circuit on the
wires SN_WIRE and scratch).  Its target on the 14^4 = 38 416 inner electric states is  T_ref^T (V (x) 1_M) T_ref  (V = the
650 x 650 label target; the identity is locked by the acceptance tests M16-X1..X4).  With
    eps_b >= ||(T_c - e^{i phi} T_r) P||_2,   eps_c >= ||(C_c - C_r) Q||_2
the composition bound is  ||(T_c^dagger C_c T_c - T_r^dagger C_r T_r) P||_2 <= 2 eps_b + eps_c  (the phase cancels between T and
T^dagger), valid when the last layer is gate for gate the inverse of the first layer and C touches only SN_WIRE and scratch
(`split_layers` checks both).  Verdict: total_error = 2 basis_error + core_error <= tol_err.
basis_error = `basis_change_error()["error"]`, computed on all 38 416 codes by chunked sparse simulation against the
Clebsch-Gordan table; core_error = total_error of `evaluate_j1` for C on the 650 spin-network codes.
A circuit of diagonal gates on the eight j wires alone (the native electric layer) commutes with T: method "j_diagonal",
error = core error, no basis error.  Anything else is a ValueError, not a verdict."""
from __future__ import annotations

import functools
import itertools
import math
from dataclasses import dataclass, field

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.evaluate import sparse_sim as ss
from su2plaq.j1 import kslink as ks
from su2plaq.j1 import kslink_circuits as kc
from su2plaq.j1.evaluate import evaluate_j1
from su2plaq.j1.spinnet import SpinNetJ1
from su2plaq.su2.algebra import LinkSpace, clebsch_gordan, m_values
from su2plaq.su2.wigner import triangle

SPINS = (0.0, 0.5, 1.0)
THERMO = (0, 1, 3)
DIAGONAL_GATES = {"p", "rz", "z", "s", "sdg", "t", "tdg", "cz", "cp", "crz", "ccz"}
J_WIRES = tuple([3 * l for l in range(4)] + [12 + 3 * l for l in range(4)])
J_MASK = sum(1 << w for w in J_WIRES)
N_CODES = ks.D_LINK ** 4


@dataclass
class LayeredVerdict:
    ok: bool
    reason: str
    method: str                     # "layered" | "j_diagonal"
    total_error: float
    basis_error: float
    core_error: float
    core: object                    # the `evaluate_j1` Verdict of the middle layer
    n_inputs: int = N_CODES
    n_core_inputs: int = 650
    gauss_bound: float = 0.0        # 4 * total_error: electric-basis Gauss residual of every physical state (||G^a_c|| <= 4)
    certified: bool = True
    engine: str = "sparse"
    tolerances: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)


@functools.lru_cache(maxsize=None)
def frame_table():
    """T_ref as COO arrays (frame code, electric key, amplitude), 344 047 entries: per corner <j_p mu_p j_n mu_n | J M> with
    mu = j - k, sign (-1)^(2j - k) for a left end, frame code = thermometer(floor J) on the P pair, binary(J - M) on
    KAPPA_WIRE (docs/METHODS.md §14.12).  Built from the production Clebsch-Gordan coefficients (`su2.algebra`)."""
    index = {s: i for i, s in enumerate(LinkSpace(1.0).states)}
    tabs = []
    for c in range(4):
        (lp, ep), (ln, en) = ks.CORNER_INNER[c]
        (P1, P2), _ = kc.CORNER_WIRES[c]
        kw = kc.KAPPA_WIRE[c]
        tab = {}
        for jp in SPINS:
            for jn in SPINS:
                rows = []
                for J in [x / 2 for x in range(5)]:
                    if not triangle(jp, jn, J):
                        continue
                    for M in m_values(J):
                        for mup in m_values(jp):
                            mun = M - mup
                            if abs(mun) > jn + 1e-9:
                                continue
                            a = clebsch_gordan(jp, mup, jn, mun, J, M)
                            if abs(a) < 1e-14:
                                continue
                            mp, s1 = (mup, 1.0) if ep == "R" else (-mup, (-1.0) ** int(round(jp + mup)))
                            mn, s2 = (mun, 1.0) if en == "R" else (-mun, (-1.0) ** int(round(jn + mun)))
                            fl, kap = THERMO[int(math.floor(J + 1e-9))], int(round(J - M))
                            fc = (fl & 1) << P1 | (fl >> 1) << P2 | sum(((kap >> b) & 1) << kw[b] for b in range(3))
                            rows.append((mp, mn, fc, a * s1 * s2))
                tab[(jp, jn)] = rows
        tabs.append(tab)
    rows, cols, vals = [], [], []
    for js in itertools.product(SPINS, repeat=4):
        t = [THERMO[int(2 * j)] for j in js]
        jbits = sum((t[l] & 1) << (3 * l) | (t[l] >> 1) << (12 + 3 * l) for l in range(4))
        per = [tabs[c][(js[ks.CORNER_INNER[c][0][0]], js[ks.CORNER_INNER[c][1][0]])] for c in range(4)]
        for combo in itertools.product(*per):
            m, amp, fc = {}, 1.0, jbits
            for c, (mp, mn, f, a) in enumerate(combo):
                (lp, ep), (ln, en) = ks.CORNER_INNER[c]
                m[(lp, ep)], m[(ln, en)] = mp, mn
                amp *= a
                fc |= f
            key = sum(index[(js[l], m[(l, "L")], m[(l, "R")])] * ks.D_LINK ** l for l in range(4))
            rows.append(fc)
            cols.append(key)
            vals.append(amp)
    return np.array(rows, dtype=np.int64), np.array(cols, dtype=np.int64), np.array(vals)


@functools.lru_cache(maxsize=None)
def _default_basis_error(chunk: int) -> dict:
    return _basis_error(kc.basis_change(), chunk)


def basis_change_error(qc=None, chunk: int = 4096) -> dict:
    """Bound on ||(T - e^{i phi} T_ref) P||_2 over all 38 416 inner codes for the basis-change circuit `qc` (default:
    `kslink_circuits.basis_change()`, computed once per process).  E = T - e^{i phi} T_ref is split into the part that keeps
    the j fields (block diagonal in the 81 spin sectors: its norm is the maximum over sectors, each bounded by its Frobenius
    norm), the part that changes them, and the part outside the frame codes or with a dirty scratch qubit:
        error = max_j ||E_jj||_F + ||E_off||_F + ||X||_F + dropped,   dropped = sqrt(sum over chunks of dropped_total^2).
    ValueError unless the registers are d[24], f[4], scratch (no outer register)."""
    return dict(_default_basis_error(chunk)) if qc is None else _basis_error(qc, chunk)


def _basis_error(qc, chunk: int) -> dict:
    regs = {r.name: [qc.find_bit(q).index for q in r] for r in qc.qregs}
    if list(regs.get("d", [])) != list(range(24)) or regs.get("f", []) != list(range(24, 28)) or "o" in regs:
        raise ValueError("basis_change_error: registers d[24], f[4], then scratch (no outer register) required")
    codes = ks.KSLinkJ1().inner_codes()
    rr, rc, rv = frame_table()
    got_k, got_c, got_a, dropped2 = [], [], [], 0.0
    for a in range(0, N_CODES, chunk):
        b = ss.run_batch(qc, codes[a:a + chunk])
        got_k.append(b.keys)
        got_c.append(b.cols + a)
        got_a.append(b.amps)
        dropped2 += float(b.dropped_total) ** 2
    gk, gc, ga = np.concatenate(got_k), np.concatenate(got_c), np.concatenate(got_a)
    ref_id = rr * N_CODES + rc
    o = np.argsort(ref_id)
    ref_id, rv = ref_id[o], rv[o]
    frame = np.unique(rr)
    pos = np.minimum(np.searchsorted(frame, gk), len(frame) - 1)
    inframe = frame[pos] == gk
    leak = math.sqrt(float((np.abs(ga[~inframe]) ** 2).sum()))
    gid, gv = gk[inframe] * N_CODES + gc[inframe], ga[inframe]
    p = np.minimum(np.searchsorted(ref_id, gid), len(ref_id) - 1)
    hit = ref_id[p] == gid
    tr = np.vdot(rv[p[hit]], gv[hit])
    phi = tr / abs(tr) if abs(tr) > 1e-300 else 1.0
    ids, amps = np.concatenate([gid, ref_id]), np.concatenate([gv, -phi * rv])
    u, inv = np.unique(ids, return_inverse=True)
    E = np.zeros(len(u), dtype=complex)
    np.add.at(E, inv, amps)
    row, col = u // N_CODES, u % N_CODES
    same = (row & J_MASK) == (codes[col] & J_MASK)
    sect = np.unique(codes[col[same]] & J_MASK, return_inverse=True)[1]
    blk = np.zeros(sect.max() + 1)
    np.add.at(blk, sect, np.abs(E[same]) ** 2)
    block, off = math.sqrt(float(blk.max())), math.sqrt(float((np.abs(E[~same]) ** 2).sum()))
    dropped = math.sqrt(dropped2)
    return {"error": block + off + leak + dropped, "block": block, "off": off, "leak": leak, "dropped": dropped,
            "frobenius": math.sqrt(float((np.abs(E) ** 2).sum())), "phase": complex(phi), "n_inputs": N_CODES, "nnz": int(len(gk))}


def _signature(qc) -> list:
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(x) for x in i.operation.params))
            for i in qc.data]


def split_layers(qc) -> QuantumCircuit:
    """The middle layer C of qc = T^dagger C T as a circuit on d[16] + a[n] (data qubit s = frame wire SN_WIRE[s]; scratch
    qubits in register order).  ValueError if qc is not of that form: registers d[24], f[4] required; the first layer must
    be gate for gate `basis_change()`, the last its inverse; the middle must touch only SN_WIRE and scratch wires (never an
    M wire, a frame qubit or an outer qubit)."""
    regs = {r.name: r for r in qc.qregs}
    if "d" not in regs or regs["d"].size != ks.N_DATA or "f" not in regs or regs["f"].size != ks.N_FRAME:
        raise ValueError("split_layers: registers d[24] and f[4] required")
    wires = [qc.find_bit(q).index for q in regs["d"]] + [qc.find_bit(q).index for q in regs["f"]] \
        + ([qc.find_bit(q).index for q in regs["a"]] if "a" in regs else [])
    if len(wires) < ks.N_DATA + ks.N_FRAME + kc.N_ANC_T:
        raise ValueError(f"split_layers: the scratch register a must have at least {kc.N_ANC_T} qubits (the basis change needs them)")

    def want(ops):
        return [(op[0], tuple(wires[w] for w in (op[2:] if op[0] == "rz" else op[1:])), ((float(op[1]),) if op[0] == "rz" else ()))
                for op in ops]

    pre, post = want(kc.basis_change_ops(False)), want(kc.basis_change_ops(True))
    sig = _signature(qc)
    if len(sig) < len(pre) + len(post) or sig[:len(pre)] != pre or sig[len(sig) - len(post):] != post:
        raise ValueError("split_layers: the circuit does not start with T and end with T^dagger")
    allowed = {wires[w]: s for s, w in enumerate(kc.SN_WIRE)}
    scratch = {w: 16 + k for k, w in enumerate(wires[ks.N_DATA + ks.N_FRAME:])}
    core = QuantumCircuit(QuantumRegister(16, "d"), *([QuantumRegister(len(scratch), "a")] if scratch else []))
    core.global_phase = qc.global_phase
    for inst in qc.data[len(pre):len(qc.data) - len(post)]:
        idx = [qc.find_bit(q).index for q in inst.qubits]
        if any(i not in allowed and i not in scratch for i in idx):
            raise ValueError("split_layers: the middle layer touches a wire outside SN_WIRE and the scratch register")
        core.append(inst.operation, [allowed[i] if i in allowed else scratch[i] for i in idx])
    return core


def _j_diagonal_core(qc):
    """The circuit on d[16] (j wires only) if every gate of qc is diagonal and touches only the eight j wires, else None."""
    regs = {r.name: r for r in qc.qregs}
    if "d" not in regs or regs["d"].size != ks.N_DATA:
        raise ValueError("evaluate_kslink: register d[24] required")
    d = [qc.find_bit(q).index for q in regs["d"]]
    m = {d[3 * l]: l for l in range(4)}
    m.update({d[12 + 3 * l]: 8 + l for l in range(4)})
    core = QuantumCircuit(QuantumRegister(16, "d"))
    core.global_phase = qc.global_phase
    for inst in qc.data:
        idx = [qc.find_bit(q).index for q in inst.qubits]
        if inst.operation.name not in DIAGONAL_GATES or any(i not in m for i in idx):
            return None
        core.append(inst.operation, [m[i] for i in idx])
    return core


def evaluate_kslink(qc, target, *, tol_err: float = 1e-10, tol_gauss: float | None = None, prune_fraction: float | None = None,
                    cap: int = 5_000_000) -> LayeredVerdict:
    """Verdict of `qc` on all 38 416 inner electric states against T_ref^T (target (x) 1_M) T_ref (see the module docstring).
    ValueError: `target` is not 650 x 650 or changes a corner spin J_c (the composition bound needs C to map the frame codes
    into themselves, i.e. a J_c-diagonal V), or `qc` is neither T^dagger C T (with at least 13 scratch qubits) nor a diagonal
    circuit on the j fields."""
    V = np.asarray(target, dtype=np.complex128)
    if V.shape != (650, 650):
        raise ValueError(f"target must be 650x650, got {V.shape}")
    J = np.array([lab[1] for lab in SpinNetJ1().inner_labels()], dtype=float)
    if np.any(np.abs(V)[np.any(J[:, None, :] != J[None, :, :], axis=2)] > 0):
        raise ValueError("evaluate_kslink: the target changes a corner spin J_c; the layered bound requires a J_c-diagonal target")
    core = _j_diagonal_core(qc)
    if core is not None:
        method, eb, extra = "j_diagonal", 0.0, {}
    else:
        core = split_layers(qc)
        be = basis_change_error()
        method, eb, extra = "layered", float(be["error"]), {"basis": dict(be)}
    v = evaluate_j1(core, SpinNetJ1(), V, tol_err=tol_err, tol_gauss=tol_gauss, method="inner_span",
                    prune_fraction=prune_fraction, cap=cap)
    total = 2 * eb + float(v.total_error)
    reason = v.reason if not v.ok else ("ok" if total <= tol_err else "error")
    return LayeredVerdict(reason == "ok", reason, method, total, eb, float(v.total_error), v, gauss_bound=4 * total,
                          tolerances=dict(v.tolerances), extra=extra)
