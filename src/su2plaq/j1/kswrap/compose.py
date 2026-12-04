"""Composition verdict of a KS-link wrap (prompts/505 section 3; docs/METHODS.md 14.14).

A wrap is a circuit  post . core . pre  on d[24] + ancillas, where `core` is one contiguous block that is, gate for gate, the pinned
spin-network circuit on 16 wires `w` plus its own ancillas `a`.  Notation: V = the 650 x 650 target of the spin-network register,
T_ref = the exact frame table (`kslink_evaluate.frame_table`), Tgt = T_ref^T (V (x) 1_M) T_ref on the 38 416 inner codes, P = projector on
(valid KS code on d) (x) (all ancillas |0>), Pi = projector on (valid spin-network code on w) (x) (core ancillas |0>) (x) (anything on the rest).

    U P = W_post C W_pre P,        (C - e^{i phi_c} V (x) 1) Pi has norm <= eps_c    (the core verdict on the 650 codes)
    A        = simulated W_pre on all 38 416 codes                     (certified pruning bound d_pre);  leak_pre = || (1 - Pi) A ||_F
    Mid      = (V (x) 1_rest) Pi A
    B        = simulated W_post on the distinct basis states of Mid    (pruning bound d_post);          M = B Mid
    E        = P M - e^{i phi} Tgt,   e^{i phi} = tr(Tgt^dag P M)/|.|,   leak_post = || (1 - P) M ||_F
    block    = min(||E||_F, sqrt(||E||_1 ||E||_inf))                   (both bound ||E||_2; the second is the Schur test)
    total    = block + leak_pre + leak_post + eps_c + d_pre + d_post  >=  || U P - e^{i(phi + phi_c)} Tgt ||_2
by the triangle inequality and unitarity only (the core never touches a wire of the rest).  Nothing is assumed about what pre and post are.
A circuit without a usable core block is simulated whole (method "direct", section 3.3).  Gauss bound: gauss_residual = 4 * total (section 3.5).
"""
from __future__ import annotations

import functools
import math
import time

import numpy as np
import scipy.sparse as sp

from su2plaq.evaluate import sparse_sim as ss
from su2plaq.evaluate.evaluator import Verdict
from su2plaq.j1 import kslink as ks
from su2plaq.j1 import kslink_circuits as kc
from su2plaq.j1 import kslink_evaluate as ke
from su2plaq.j1.evaluate import PRUNE_FRACTION_J1, evaluate_j1
from su2plaq.j1.spinnet import SpinNetJ1

N_CODES = ks.D_LINK ** 4          # 38 416 = 14^4 inner codes
N_LABELS = 650                    # spin-network labels (inner codes of SpinNetJ1)
N_CORE_DATA = 16
GAUSS_FACTOR = 4.0                # ||G^a_c|| <= 4 at j_max = 1 (four ends of spin <= 1)
MAX_MID = 8 * N_CODES             # resource guard: basis states between core and post
MIN_CHUNK = 64
_GAUSS_TAG = "bound_4x_total_error"


# ------------------------------------------------------------------------------------------------ bit helpers
def _bits(keys, wires):
    """Pack the bits `wires` of `keys` into an integer (wire i -> bit i)."""
    out = np.zeros(len(keys), dtype=np.int64)
    for i, w in enumerate(wires):
        out |= ((keys >> np.int64(w)) & 1) << np.int64(i)
    return out


def _place(vals, wires):
    """Inverse of `_bits`: bit i of `vals` -> wire `wires[i]`."""
    out = np.zeros(len(vals), dtype=np.int64)
    for i, w in enumerate(wires):
        out |= ((vals >> np.int64(i)) & 1) << np.int64(w)
    return out


def _mask(wires) -> np.int64:
    return np.int64(sum(1 << int(w) for w in wires))


# ------------------------------------------------------------------------------------------------ finding the core
def _sig(qc) -> list:
    """(name, parameters, qubit indices) of every instruction except barriers."""
    return [(i.operation.name, tuple(float(x) for x in i.operation.params), tuple(qc.find_bit(q).index for q in i.qubits))
            for i in qc.data if i.operation.name != "barrier"]


def find_core_blocks(qc, core) -> list:
    """[(start, {core qubit index: circuit qubit index})] for every window of `len(core.data)` consecutive instructions of `qc` (barriers not
    counted) whose names and parameters equal the core's instruction by instruction and whose qubits are the core's under one injective map.
    All windows are listed, overlapping ones included."""
    want, ops = _sig(core), _sig(qc)
    n = len(want)
    if n == 0:
        return []
    first = (want[0][0], want[0][1])

    def block(i):
        fwd, inv = {}, {}
        for (name, par, qs), (name2, par2, qs2) in zip(ops[i:i + n], want):
            if name != name2 or par != par2 or len(qs) != len(qs2):
                return None
            for a, b in zip(qs2, qs):
                if fwd.setdefault(a, b) != b or inv.setdefault(b, a) != a:
                    return None
        return fwd

    out = []
    for i in range(len(ops) - n + 1):
        if (ops[i][0], ops[i][1]) != first:
            continue
        m = block(i)
        if m is not None:
            out.append((i, m))
    return out


def count_core_blocks(qc, core) -> int:
    return len(find_core_blocks(qc, core))


def _core_regs(core) -> dict:
    return {r.name: [core.find_bit(q).index for q in r] for r in core.qregs}


def _data_covered(blocks, core) -> bool:
    """True iff the first block maps all 16 data qubits of the core (the core touches each of them)."""
    if core is None or not blocks:
        return False
    regs = _core_regs(core)
    return "d" in regs and len(regs["d"]) == N_CORE_DATA and all(q in blocks[0][1] for q in regs["d"])


def uses_core(qc, core) -> bool:
    """True iff `evaluate_wrap` judges `qc` by composition: exactly one core block that touches all 16 core data qubits (more than one block is a
    ValueError there; here False)."""
    blocks = [] if core is None else find_core_blocks(qc, core)
    return len(blocks) == 1 and _data_covered(blocks, core)


def split_wrap(qc, core) -> dict:
    """{"pre", "post": circuits on all qubits of `qc` (instructions before / after the block; `pre` carries the global phase of `qc`),
    "wires": the 16 circuit qubits of the core's data qubits, "ancilla": sorted circuit qubits of the core's ancillas, "start", "stop":
    positions of the block in the instruction list without barriers}.  ValueError unless `core` has a register d[16], `qc` contains exactly one
    block and that block touches all 16 core data qubits."""
    from qiskit import QuantumCircuit

    regs = _core_regs(core)
    if "d" not in regs or len(regs["d"]) != N_CORE_DATA:
        raise ValueError("split_wrap: the core needs a register d[16]")
    blocks = find_core_blocks(qc, core)
    if len(blocks) != 1:
        raise ValueError(f"split_wrap: {len(blocks)} core blocks found, exactly one required")
    start, m = blocks[0]
    if any(q not in m for q in regs["d"]):
        raise ValueError("split_wrap: a core data qubit is not touched by the core, so the wire map is not defined")
    n = len(_sig(core))
    ops = [i for i in qc.data if i.operation.name != "barrier"]
    pre, post = QuantumCircuit(qc.num_qubits, global_phase=qc.global_phase), QuantumCircuit(qc.num_qubits)
    for inst in ops[:start]:
        pre.append(inst.operation, [qc.find_bit(q).index for q in inst.qubits])
    for inst in ops[start + n:]:
        post.append(inst.operation, [qc.find_bit(q).index for q in inst.qubits])
    data = set(regs["d"])
    return {"pre": pre, "post": post, "wires": [m[q] for q in regs["d"]], "ancilla": sorted(v for k, v in m.items() if k not in data),
            "start": start, "stop": start + n}


# ------------------------------------------------------------------------------------------------ simulation in chunks
def _run_chunks(qc, inputs, cap, chunk):
    """Sparse simulation of `qc` on `inputs` in chunks of `chunk` inputs; a chunk that exceeds the amplitude cap is retried at half the size,
    down to `MIN_CHUNK`, below which `SimCapExceeded` propagates.  -> (keys, input index, amplitudes, pruning bound sqrt(sum dropped^2))."""
    K, C, A, d2 = [], [], [], 0.0
    a = 0
    while a < len(inputs):
        try:
            b = ss.run_batch(qc, inputs[a:a + chunk], cap=cap)
        except ss.SimCapExceeded:
            if chunk <= MIN_CHUNK:
                raise
            chunk = max(MIN_CHUNK, chunk // 2)
            continue
        K.append(b.keys)
        C.append(b.cols.astype(np.int64) + a)
        A.append(b.amps)
        d2 += float(b.dropped_total) ** 2
        a += chunk
    if not K:
        return np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.complex128), 0.0
    return np.concatenate(K), np.concatenate(C), np.concatenate(A), math.sqrt(d2)


# ------------------------------------------------------------------------------------------------ the target
@functools.lru_cache(maxsize=None)
def _frame():
    """T_ref as CSR (rows = (label, kappa pattern) = 650 * n_kappa, columns = the 38 416 electric keys) and n_kappa (625)."""
    rr, rc, rv = ke.frame_table()
    sncodes = np.asarray(SpinNetJ1().inner_codes(), dtype=np.int64)
    a_code = _bits(rr, kc.SN_WIRE)
    order = np.argsort(sncodes)
    pos = np.searchsorted(sncodes[order], a_code)
    if not (pos < len(sncodes)).all() or not (sncodes[order][np.minimum(pos, len(sncodes) - 1)] == a_code).all():
        raise RuntimeError("the frame table and the spin-network codes disagree")
    kap = rr & ~_mask(kc.SN_WIRE)
    ku, kid = np.unique(kap, return_inverse=True)
    T = sp.csr_matrix((rv, (order[pos] * len(ku) + kid, rc)), shape=(N_LABELS * len(ku), N_CODES), dtype=np.complex128)
    return T, len(ku)


def _check_target(target) -> np.ndarray:
    """The 650 x 650 target as complex128; ValueError if its shape is wrong or if it changes a corner spin J_c (audit 315 N3)."""
    V = np.asarray(target, dtype=np.complex128)
    if V.shape != (N_LABELS, N_LABELS):
        raise ValueError(f"the target must be 650 x 650, got {V.shape}")
    J = np.array([lab[1] for lab in SpinNetJ1().inner_labels()], dtype=float)
    if np.any(np.abs(V)[np.any(J[:, None, :] != J[None, :, :], axis=2)] > 0):
        raise ValueError("the target changes a corner spin J_c: V (x) 1_M is not defined on the frame")
    return V


def target_matrix(target) -> sp.csr_matrix:
    """Tgt = T_ref^T (V (x) 1_M) T_ref on the 38 416 electric keys, CSR; row/column k = position in `KSLinkJ1().inner_codes()`.
    ValueError: `target` not 650 x 650, or not diagonal in the corner spins."""
    V = _check_target(target)
    T, nk = _frame()
    return (T.T @ (sp.kron(sp.csr_matrix(V), sp.identity(nk, format="csr"), format="csr") @ T)).tocsr()


# ------------------------------------------------------------------------------------------------ verdict pieces
def _norm_bounds(E) -> tuple:
    """(Frobenius norm, Schur bound sqrt(||E||_1 ||E||_inf)) of a sparse matrix; both are upper bounds of ||E||_2."""
    if E.nnz == 0:
        return 0.0, 0.0
    absE = abs(E)
    fro = math.sqrt(float((absE.data ** 2).sum()))
    schur = math.sqrt(float(absE.sum(axis=0).max()) * float(absE.sum(axis=1).max()))
    return fro, schur


def _registers_ok(qc) -> None:
    regs = [(r.name, r.size) for r in qc.qregs]
    if not regs or regs[0] != ("d", ks.N_DATA) or [qc.find_bit(q).index for q in qc.qregs[0]] != list(range(ks.N_DATA)):
        raise ValueError("KS wrap circuits carry the data register d[24] first, then ancillas")
    if "o" in [n for n, _ in regs]:
        raise ValueError("KS wrap circuits have no outer register o")
    if qc.num_qubits > 62:
        raise ValueError("at most 62 qubits")


def _verdict(t0, method, tol_err, tol_gauss, pf, *, block, fro, schur, leak_pre, leak_post, core_error, d_pre, d_post, phase, extra,
             max_leak=0.0, dirty=0.0) -> Verdict:
    dropped = d_pre + d_post
    total = block + leak_pre + leak_post + core_error + dropped
    gauss = GAUSS_FACTOR * total
    if dropped > pf * tol_err:
        reason = "pruning_bound"
    elif leak_pre + leak_post > tol_err:
        reason = "leak"
    elif total > tol_err:
        reason = "error"
    elif gauss > tol_gauss:
        reason = "gauss"
    else:
        reason = "ok"
    ex = {"core_error": core_error, "leak_pre": leak_pre, "leak_post": leak_post, "dropped_pre": d_pre, "dropped_post": d_post,
          "frobenius": fro, "schur": schur, "n_core_inputs": N_LABELS if method == "composition" else 0, "gauss": _GAUSS_TAG,
          "prune_fraction": pf, **extra}
    return Verdict(ok=reason == "ok", reason=reason, op_norm_error=total, max_leak=max_leak, dirty_ancilla=dirty, phase=complex(phase),
                   outer_bits_read=0, n_blocks=1, gauss_residual=gauss, method=method, engine="sparse", seconds=time.time() - t0,
                   failing_inputs=[], n_inputs=N_CODES, dropped_total=dropped, engine_accuracy=0.0, certified=True,
                   tolerances={"tol_err": tol_err, "tol_gauss": tol_gauss}, block_error=block, leak_amplitude=leak_pre + leak_post,
                   extra=ex, span_leak=0.0, total_error=total)


def _early(t0, method, reason, tol_err, tol_gauss, msg) -> Verdict:
    """A verdict (not an exception) for `core:...` and `unsimulable`: inf in every error field, no inputs judged."""
    inf = float("inf")
    return Verdict(ok=False, reason=reason, op_norm_error=inf, max_leak=inf, dirty_ancilla=inf, phase=1.0 + 0j, outer_bits_read=0, n_blocks=0,
                   gauss_residual=inf, method=method, engine="sparse", seconds=time.time() - t0, failing_inputs=[("message", msg)], n_inputs=0,
                   tolerances={"tol_err": tol_err, "tol_gauss": tol_gauss}, block_error=inf, leak_amplitude=inf, span_leak=0.0, total_error=inf,
                   extra={"gauss": _GAUSS_TAG})


def _compare(rows, cols, vals, tgt):
    """E = P M - e^{i phi} Tgt for M given as COO over (code index, input index); e^{i phi} = tr(Tgt^dag M)/|.| (1 if the trace vanishes)."""
    M = sp.csr_matrix((vals, (rows, cols)), shape=(N_CODES, N_CODES), dtype=np.complex128)
    tr = (tgt.conj().multiply(M)).sum()
    phi = tr / abs(tr) if abs(tr) > 1e-300 else 1.0 + 0j
    return (M - phi * tgt).tocsr(), complex(phi)


def _code_index(codes_sorted, order, keys):
    """For each output key: (index into `codes` or garbage, is-a-valid-KS-code mask)."""
    p = np.minimum(np.searchsorted(codes_sorted, keys), len(codes_sorted) - 1)
    return order[p], codes_sorted[p] == keys


# ------------------------------------------------------------------------------------------------ direct method (section 3.3)
def evaluate_direct(qc, target, *, tol_err: float = 1e-10, tol_gauss: float = 1e-10, cap: int = 5_000_000, chunk: int = 4096,
                    prune_fraction: float | None = None) -> Verdict:
    """The whole circuit simulated on all 38 416 inner codes and compared with Tgt (method "direct"): `core_error = leak_pre = dropped_pre = 0`,
    leak_post = || (1 - P) M ||_F, d_post = the pruning bound.  Exact but expensive (about 0.1 s per code for a wrapped compressed step)."""
    t0 = time.time()
    pf = PRUNE_FRACTION_J1 if prune_fraction is None else float(prune_fraction)
    _registers_ok(qc)
    tgt = target_matrix(target)
    codes = np.asarray(ks.KSLinkJ1().inner_codes(), dtype=np.int64)
    try:
        k, c, a, d = _run_chunks(qc, codes, cap, chunk)
    except ss.SimCapExceeded as exc:
        return _early(t0, "direct", "unsimulable", tol_err, tol_gauss, str(exc))
    order = np.argsort(codes)
    idx, inc = _code_index(codes[order], order, k)
    E, phi = _compare(idx[inc], c[inc], a[inc], tgt)
    fro, schur = _norm_bounds(E)
    out = np.abs(a[~inc]) ** 2
    lw = np.zeros(N_CODES)
    np.add.at(lw, c[~inc], out)
    return _verdict(t0, "direct", tol_err, tol_gauss, pf, block=min(fro, schur), fro=fro, schur=schur, leak_pre=0.0,
                    leak_post=math.sqrt(float(out.sum())), core_error=0.0, d_pre=0.0, d_post=d, phase=phi, extra={"n_mid": 0, "n_rest": 0},
                    max_leak=float(lw.max()))


# ------------------------------------------------------------------------------------------------ composition (section 3.2)
def evaluate_wrap(qc, core, target, core_verdict=None, *, tol_err: float = 1e-10, tol_gauss: float = 1e-10, cap: int = 5_000_000,
                  chunk: int = 4096, prune_fraction: float | None = None) -> Verdict:
    """Verdict of the KS-link circuit `qc` on all 38 416 inner codes against T_ref^T (target (x) 1_M) T_ref.

    `core`: the stripped pinned spin-network circuit (d[16] + ancillas) or None.  Exactly one core block in `qc` that touches all 16 core data
    qubits -> method "composition" (module docstring); none, or a block that leaves a core data qubit untouched, or `core` None -> method
    "direct"; more than one block -> ValueError.  `core_verdict`: the `evaluate_j1` verdict (method inner_span) of `core` for `target`, computed
    here when None; a core verdict that is not ok gives reason "core:<reason>".  ValueError also for: first register not d[24], a register o,
    more than 62 qubits, a target that is not 650 x 650 or not diagonal in the corner spins."""
    t0 = time.time()
    pf = PRUNE_FRACTION_J1 if prune_fraction is None else float(prune_fraction)
    _registers_ok(qc)
    V = _check_target(target)
    blocks = [] if core is None else find_core_blocks(qc, core)
    if len(blocks) > 1:
        raise ValueError(f"{len(blocks)} core blocks: a wrap calls the core at most once")
    if not _data_covered(blocks, core):     # no core, no block, or a core data qubit untouched (electric layer): no wire map
        return evaluate_direct(qc, V, tol_err=tol_err, tol_gauss=tol_gauss, cap=cap, chunk=chunk, prune_fraction=prune_fraction)
    parts = split_wrap(qc, core)
    if core_verdict is None:
        core_verdict = evaluate_j1(core, SpinNetJ1(), V, tol_err=tol_err, method="inner_span", cap=cap)
    if not core_verdict.ok:
        return _early(t0, "composition", "core:" + str(core_verdict.reason), tol_err, tol_gauss, "the core circuit is not exact for this target")
    eps_c = float(core_verdict.total_error)
    tgt = target_matrix(V)
    codes = np.asarray(ks.KSLinkJ1().inner_codes(), dtype=np.int64)
    sncodes = np.asarray(SpinNetJ1().inner_codes(), dtype=np.int64)
    wires, anc = parts["wires"], parts["ancilla"]

    # 2. pre on all codes; Pi = valid label on the core wires, core ancillas clean
    try:
        k, c, a, d_pre = _run_chunks(parts["pre"], codes, cap, chunk)
    except ss.SimCapExceeded as exc:
        return _early(t0, "composition", "unsimulable", tol_err, tol_gauss, f"pre: {exc}")
    so = np.argsort(sncodes)
    s = _bits(k, wires)
    pos = np.minimum(np.searchsorted(sncodes[so], s), N_LABELS - 1)
    valid = (sncodes[so][pos] == s) & ((k & _mask(anc)) == 0)
    leak_pre = math.sqrt(float((np.abs(a[~valid]) ** 2).sum()))

    # 3. ideal core: Mid = (V (x) 1_rest) Pi A, rows = (label, rest pattern)
    rest = k[valid] & ~_mask(wires)
    ru, rid = np.unique(rest, return_inverse=True)
    nr = max(len(ru), 1)
    A = sp.csr_matrix((a[valid], (so[pos[valid]] * nr + rid, c[valid])), shape=(N_LABELS * nr, N_CODES), dtype=np.complex128)
    Mid = (sp.kron(sp.csr_matrix(V), sp.identity(nr, format="csr"), format="csr") @ A).tocsc()
    Mid.eliminate_zeros()
    rows_used = np.unique(Mid.indices)
    if len(rows_used) > MAX_MID:
        return _early(t0, "composition", "unsimulable", tol_err, tol_gauss, f"{len(rows_used)} basis states between core and post exceed {MAX_MID}")
    kmid = (_place(sncodes[rows_used // nr], wires) | ru[rows_used % nr]) if len(rows_used) else np.zeros(0, dtype=np.int64)

    # 4. post, forward, on the basis states of Mid
    try:
        kb, cb, ab, d_post = _run_chunks(parts["post"], kmid, cap, chunk)
    except ss.SimCapExceeded as exc:
        return _early(t0, "composition", "unsimulable", tol_err, tol_gauss, f"post: {exc}")
    order = np.argsort(codes)
    idx, inc = _code_index(codes[order], order, kb)
    B = sp.csr_matrix((ab[inc], (idx[inc], rows_used[cb[inc]])), shape=(N_CODES, N_LABELS * nr), dtype=np.complex128)
    M = (B @ Mid).tocoo()

    # 5. compare
    E, phi = _compare(M.row, M.col, M.data, tgt)
    fro, schur = _norm_bounds(E)
    leak_post, max_leak, dirty = 0.0, 0.0, 0.0
    if (~inc).any():
        xu, xi = np.unique(kb[~inc], return_inverse=True)
        X = (sp.csr_matrix((ab[~inc], (xi, rows_used[cb[~inc]])), shape=(len(xu), N_LABELS * nr), dtype=np.complex128) @ Mid).tocsc()
        leak_post = math.sqrt(float((np.abs(X.data) ** 2).sum()))
        w = np.asarray(abs(X).power(2).sum(axis=0)).ravel()
        max_leak = float(w.max()) if w.size else 0.0
        dmask = (xu >> np.int64(ks.N_DATA)) != 0                 # output with an unclean ancilla
        if dmask.any():
            wd = np.asarray(abs(X[np.flatnonzero(dmask)]).power(2).sum(axis=0)).ravel()
            dirty = float(wd.max()) if wd.size else 0.0
    return _verdict(t0, "composition", tol_err, tol_gauss, pf, block=min(fro, schur), fro=fro, schur=schur, leak_pre=leak_pre,
                    leak_post=leak_post, core_error=eps_c, d_pre=d_pre, d_post=d_post, phase=complex(core_verdict.phase) * phi,
                    extra={"n_mid": int(len(kmid)), "n_rest": int(len(ru)), "core_seconds": float(getattr(core_verdict, "seconds", 0.0))},
                    max_leak=max_leak, dirty=dirty)
