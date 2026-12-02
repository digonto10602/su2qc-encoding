"""Block evaluator at j_max = 1 (docs/METHODS.md §14.6; prompts/500 §3.5, step 12.5).

Never forms a (n_phys x n_phys) matrix: a valid circuit is diagonal on the outer register, so the physical operator is
block-diagonal in the outer pattern and the block of pattern o is the restriction of the inner block M_r (650 x 650) to the
inner labels admissible for o.  Error decomposition as METHODS §6 (total_error = block_error + dropped_total +
leak_amplitude + span_leak, one global phase).  Imports helpers of the shared evaluator and edits none of its files."""
from __future__ import annotations
import time
import numpy as np
from su2plaq.evaluate import evaluator as ev
from su2plaq.evaluate import sparse_sim as ss
from su2plaq.evaluate.evaluator import Verdict
from su2plaq.su2.wigner import triangle

PRUNE_FRACTION_J1 = 0.5
_CORNER_INNER = ((3, 0), (0, 1), (1, 2), (2, 3))


def _blocks(enc):
    c = getattr(enc, "_j1_blocks", None)
    if c is not None: return c
    labels = enc.inner_labels()
    Jv = [k / 2 for k in range(5)]; spins = (0.0, 0.5, 1.0)
    Jarr = np.array([lab[1] for lab in labels])                       # (650, 4)
    full = enc.full_labels(); codes = enc.physical_codes()
    outer = {}
    for lab, code in zip(full, codes):
        outer.setdefault(int(code) >> enc.n_data, lab[0][4:])
    pats = sorted(outer); masks, eout = [], []
    for o in pats:
        js = outer[o]; m = np.ones(len(labels), dtype=bool)
        for cidx in range(4):
            allowed = [J for J in Jv if triangle(js[2 * cidx], js[2 * cidx + 1], J)]
            m &= np.isin(Jarr[:, cidx], allowed)
        masks.append(m); eout.append(sum(j * (j + 1) for j in js))
    c = {"pats": np.array(pats, dtype=np.int64), "masks": np.array(masks), "eout": np.array(eout)}
    enc._j1_blocks = c
    return c


def evaluate_j1(qc, enc, target, *, tol_err: float = 1e-10, tol_gauss: float | None = None, method: str = "auto",
                prune_fraction: float | None = None, cap: int = 5_000_000, outer_electric_alpha: float | None = None) -> Verdict:
    t0 = time.time()
    pf = PRUNE_FRACTION_J1 if prune_fraction is None else float(prune_fraction)
    tg = ev.TOL_GAUSS if tol_gauss is None else float(tol_gauss)
    tols = {"tol_err": tol_err, "tol_gauss": tg}
    if method not in ("auto", "inner_span", "physical"): raise ValueError(f"unknown method {method!r}")
    codes = np.asarray(enc.inner_codes(), dtype=np.int64); n_in = len(codes); nd = enc.n_data
    V = np.asarray(target, dtype=np.complex128)
    if V.shape != (n_in, n_in): raise ValueError(f"target must be {n_in}x{n_in}, got {V.shape}")
    try:
        layout = enc.layout_of(qc); perm = ev._canonical_perm(layout, nd, qc.num_qubits)
    except ValueError as e:
        return ev._early("bad_layout", t0, method, "sparse", msg=str(e), tol=tols)
    try:
        ops, gph = ss._translate(qc)
        ops = [(nm, tuple(perm[q] for q in qs), pl) for nm, qs, pl in ops]
        read = ev._outer_reads(ops, set(range(nd, nd + len(layout.outer))))
    except ev.OuterWriteError as e:
        return ev._early("writes_outer", t0, method, "sparse", msg=str(e), tol=tols)
    except ValueError as e:
        return ev._early("disallowed_gate", t0, method, "sparse", msg=str(e), tol=tols)
    R = sorted(read)
    if method == "inner_span" and R: raise ValueError("method 'inner_span' requires that no outer qubit is read")
    use = ("physical" if R else "inner_span") if method == "auto" else method
    if outer_electric_alpha is not None and use != "physical": raise ValueError("outer_electric_alpha needs method 'physical'")
    B = _blocks(enc)
    r_of_o = np.zeros(len(B["pats"]), dtype=np.int64)
    for i, q in enumerate(R):
        r_of_o |= ((B["pats"] >> (q - nd)) & 1) << i
    code_mask = (1 << nd) - 1
    anc_mask = ~np.int64((1 << (nd + len(layout.outer))) - 1)
    dropped, leak_amp, max_leak, dirty = 0.0, 0.0, 0.0, 0.0
    tr = 0.0 + 0j
    blocks = []            # (A, C, Vo, leakw)
    groups = np.unique(r_of_o) if use == "physical" else np.array([0])
    for r in groups:
        if R:
            new, ph = ev._specialise_ops(ops, gph, {q: (int(r) >> i) & 1 for i, q in enumerate(R)})
            qcr = ev._ops_to_circuit(new, ph, qc.num_qubits)
        else:
            qcr = ev._ops_to_circuit(ops, gph, qc.num_qubits)
        try:
            batch = ss.run_batch(qcr, codes, cap=cap)
        except ss.SimCapExceeded as e:
            return ev._early("unsimulable", t0, use, "sparse", len(R), str(e), tol=tols)
        M, leakw = ss.encoded_block(batch, codes, n_in, code_mask=code_mask)
        dropped = max(dropped, float(batch.dropped_total))
        srt = np.sort(codes); pos = np.minimum(np.searchsorted(srt, batch.keys), n_in - 1)
        out = ((batch.keys & ~np.int64(code_mask)) != 0) | (srt[pos] != batch.keys)
        if out.any():
            uk, inv = np.unique(batch.keys[out], return_inverse=True)
            X = np.zeros((len(uk), n_in), dtype=np.complex128); np.add.at(X, (inv, batch.cols[out]), batch.amps[out])
            leak_amp = max(leak_amp, float(np.linalg.norm(X, 2)))
            aw = np.zeros(n_in); sel = out & ((batch.keys & anc_mask) != 0); np.add.at(aw, batch.cols[sel], np.abs(batch.amps[sel]) ** 2)
            dirty = max(dirty, float(aw.max()))
        max_leak = max(max_leak, float(leakw.max()))
        if use == "inner_span":
            sigs = np.unique(B["masks"], axis=0)
            blocks.append((M, None, V, leakw, sigs))
            tr += np.trace(V.conj().T @ M)
        else:
            seen = {}
            for oi in np.flatnonzero(r_of_o == r):
                m = B["masks"][oi]; ph_o = 1.0 if outer_electric_alpha is None else np.exp(-1j * outer_electric_alpha * B["eout"][oi])
                key = (m.tobytes(), complex(ph_o))
                if key not in seen:
                    I = np.flatnonzero(m); A = M[np.ix_(I, I)]; C = M[np.ix_(np.flatnonzero(~m), I)]; Vo = ph_o * V[np.ix_(I, I)]
                    seen[key] = (A, C, Vo, leakw[I], np.trace(Vo.conj().T @ A))
                    blocks.append(seen[key][:4] + (None,))
                tr += seen[key][4]
    phi = tr / abs(tr) if abs(tr) > 1e-300 else 1.0
    block_error, span, gauss = 0.0, 0.0, 0.0
    for A, C, Vo, lw, sigs in blocks:
        block_error = max(block_error, float(np.linalg.norm(A - phi * Vo, 2)))
        if C is None:      # inner_span: Frobenius bound per admissibility signature
            P2 = np.abs(A) ** 2
            for m in sigs:
                colw = (~m).astype(float) @ P2                       # weight on valid-but-inadmissible rows, per column
                span = max(span, float(np.sqrt(colw[m].sum())))
                gauss = max(gauss, float(np.sqrt((colw[m] + lw[m]).max())))
        else:
            if C.size:
                span = max(span, float(np.linalg.norm(C, 2)))
            gauss = max(gauss, float(np.sqrt(((np.abs(C) ** 2).sum(axis=0) + lw).max())) if len(lw) else 0.0)
    op = block_error + dropped + leak_amp
    total = op + span
    if dropped > pf * tol_err: reason = "pruning_bound"
    elif leak_amp > tol_err: reason = "dirty_ancilla" if dirty > 0.5 * max_leak else "leak"
    elif op > tol_err: reason = "error"
    elif gauss > tg: reason = "gauss"
    elif total > tol_err: reason = "span_leak"
    else: reason = "ok"
    n_inputs = n_in if use == "inner_span" else int(B["masks"].sum())
    return Verdict(reason == "ok", reason, op, max_leak, dirty, complex(phi), len(R), len(groups), gauss, use, "sparse", time.time() - t0,
                   [], n_inputs, dropped_total=dropped, engine_accuracy=0.0, certified=True, tolerances=tols, block_error=block_error,
                   leak_amplitude=leak_amp, extra={"gauss": "label_space", "prune_fraction": pf}, span_leak=span, total_error=total)
