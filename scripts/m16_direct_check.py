"""Step 16.10 (prompts/503 §4, §7 item 1, Q4; audit reports/audits/315 note N2): DIRECT cross-check of the KS-link step.

    tools/run-capped python scripts/m16_direct_check.py [--jobs 2] [--root R] [--cache DIR] [--chunks 0,1,...]

The whole production step circuit (`kslink_circuits.build_step(alpha, beta)`, parameters from results/j1/kslink/step.json) is
simulated on ALL 38 416 inner codes in 19 chunks of 2 048 with the sparse simulator and compared with the electric-basis target
    T_ref^T (V (x) 1_M) T_ref,    V = `inner_target("step", alpha, beta)` (650 x 650), T_ref = `kslink_evaluate.frame_table()`
(the lift V (x) 1_M acts on the frame states (label, kappa_0..kappa_3), kappa_c = J_c - M_c, and requires V to conserve the corner
spins).  No layering, no label-space Hamiltonian: the circuit is applied as a whole.

This is a CROSS-CHECK, NOT a certificate.  The simulator prunes amplitudes; the quadrature sum of the per-chunk dropped bounds
(`dropped_quadrature`, about 2e-10 in the plan) is above tol_err = 1e-10.  The layered verdict of results/j1/kslink/step.json
stays the certificate; nothing here changes it.

Reported (all spectral norms after ONE common phase for the whole operator, found from the overlap of the simulation with the
reference):
  error            2-norm of E = M - e^{i phi} R over all 38 416 columns (ARPACK largest singular value of the sparse E);
                   it lies between error_chunk_max (largest chunk 2-norm) and error_chunk_quadrature (quadrature sum of the
                   chunk 2-norms, a rigorous upper bound for column blocks); error_frobenius is the Frobenius norm.
  leak             weight of the simulated output on states that are not inner codes (Frobenius over all columns; max over
                   columns separately).  Qubits outside d must return to |0>.
  dropped_quadrature  sqrt(sum_chunks dropped_total^2): the simulator's pruning bound, kept apart from error and leak.
Per chunk: wall time, peak RSS (each chunk runs in a fresh process), dropped bound, number of stored amplitudes.

Resumable: the simulation of a chunk is cached in <cache>/chunk_<i>_<key>.npz (default scratch/m16_direct).  The key is the
SHA-256 of the CONTENT of the inputs, not of the git commit: the circuit (gate names, qubits, parameters at full precision,
global phase, qubit count), the 2 048 input codes of the chunk, the text of `evaluate/sparse_sim.py`, the amplitude cap, the numpy,
qiskit versions and a format tag.  Committing the script (or any unrelated file) therefore leaves the cache valid, and a re-run on a
clean commit only reads the cache and assembles results/j1/kslink/direct_check.json (provenance of the ASSEMBLY run, including
git_dirty; every chunk also records the commit and dirty flag at its own simulation time).  Editing the circuit builders, the
simulator or the inputs changes the key and the chunk is recomputed.  The reference and the error norms are NOT cached (they are
recomputed in seconds) so that they always come from the current code.
`--chunks 0,3` restricts simulation and assembly to those chunks (dry run; the result is marked `complete: false`)."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import resource
import subprocess
import sys
import time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import scipy.sparse as sp  # noqa: E402
import scipy.sparse.linalg as spla  # noqa: E402

CHUNK = 2048
CAP = 5_000_000
FORMAT = "m16-direct-v1"
SEEDS = {"svds_v0": 20261203}
RHO = {0: 0.0, 1: 0.5, 3: 1.0}          # thermometer code of a link spin
FLOOR_J = {0: 0, 1: 1, 3: 2}            # thermometer code of floor(J_c)


# ------------------------------------------------------------------------------------------------ circuit and cache keys
def step_params(root=ROOT) -> dict:
    """(alpha, beta, cx, n_rot, qubits, commit) of the production step as recorded in results/j1/kslink/step.json."""
    rec = json.loads((pathlib.Path(root) / "results" / "j1" / "kslink" / "step.json").read_text())
    lg = rec["metrics"]["logical"]
    return {"alpha": float(rec["params"]["alpha"]), "beta": float(rec["params"]["beta"]), "cx": int(lg["cx"]),
            "n_rot": int(lg["n_rot"]), "qubits": int(lg["qubits"]), "commit": rec["provenance"]["git_commit"],
            "dirty": rec["provenance"]["git_dirty"]}


def circuit_digest(qc) -> str:
    """Content hash of a circuit: gate names, qubit indices, parameters (repr, full precision), global phase, qubit count."""
    from su2plaq.j1 import kslink_evaluate as ke

    h = hashlib.sha256()
    h.update(repr((qc.num_qubits, repr(float(qc.global_phase)), [(n, q, tuple(repr(x) for x in p)) for n, q, p in ke._signature(qc)])).encode())
    return h.hexdigest()


def chunk_key(circ_digest: str, codes: np.ndarray, cap: int = CAP) -> str:
    """Cache key of one chunk: SHA-256 over circuit digest, input codes, simulator source text, cap, versions, format tag."""
    import qiskit

    sim = _sim_source()
    h = hashlib.sha256()
    h.update(FORMAT.encode())
    h.update(circ_digest.encode())
    h.update(np.ascontiguousarray(codes, dtype=np.int64).tobytes())
    h.update(hashlib.sha256(sim).digest())
    h.update(repr((cap, np.__version__, qiskit.__version__)).encode())
    return h.hexdigest()[:24]


def _sim_source() -> bytes:
    import su2plaq.evaluate.sparse_sim as ss

    return pathlib.Path(ss.__file__).read_bytes()


def chunk_path(cache, i: int, key: str) -> pathlib.Path:
    return pathlib.Path(cache) / f"chunk_{i:02d}_{key}.npz"


def ranges(n: int, chunk: int):
    return [(a, min(a + chunk, n)) for a in range(0, n, chunk)]


# -------------------------------------------------------------------------------------------------------- one chunk (worker)
def simulate_chunk(qc, codes: np.ndarray, start: int, stop: int, key: str, path) -> dict:
    """Run `qc` on codes[start:stop], write the raw output (stored amplitudes, dropped bound, wall time, peak RSS of this
    process, commit, dirty flag) to `path` atomically.  Meant for a fresh process per chunk (peak RSS is per chunk)."""
    from su2plaq.evaluate import sparse_sim as ss
    from su2plaq.metrics.provenance import provenance

    t0 = time.time()
    b = ss.run_batch(qc, codes[start:stop], cap=CAP)
    wall = time.time() - t0
    pv = provenance()
    meta = {"start": int(start), "stop": int(stop), "key": key, "wall_s": wall,
            "peak_rss_gib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576, "dropped_total": float(b.dropped_total),
            "n_amps": int(len(b.keys)), "commit": pv["git_commit"], "dirty": pv["git_dirty"], "timestamp_utc": pv["timestamp_utc"]}
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    with open(tmp, "wb") as fh:
        np.savez(fh, keys=b.keys.astype(np.int64), cols=b.cols.astype(np.int32), amps=b.amps.astype(np.complex128),
                 meta=np.array(json.dumps(meta)))
    os.replace(tmp, path)
    return meta


def load_chunk(path):
    with np.load(path) as z:
        return z["keys"], z["cols"], z["amps"], json.loads(str(z["meta"]))


# --------------------------------------------------------------------------------------------------------------- reference
def frame_matrix(labels):
    """(T, row_info): T = T_ref as a sparse 38 416 x 38 416 matrix (rows = frame states, columns = electric keys), and for every
    row the pair (label index, kappa code), decoded from the frame code (production `kslink_evaluate.frame_table`)."""
    from su2plaq.j1 import kslink as ks
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1 import kslink_evaluate as ke

    rr, rc, rv = ke.frame_table()
    fcodes, row = np.unique(rr, return_inverse=True)
    n = len(fcodes)
    T = sp.csr_matrix((rv, (row, rc)), shape=(n, ke.N_CODES))
    index = {(tuple(float(x) for x in lab[0]), tuple(float(x) for x in lab[1])): i for i, lab in enumerate(labels)}
    lab_of, kap_of = np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64)
    for r, fc in enumerate(int(x) for x in fcodes):
        js = tuple(RHO[((fc >> (3 * l)) & 1) | (((fc >> (12 + 3 * l)) & 1) << 1)] for l in range(4))
        Js, kap = [], 0
        for c in range(4):
            (P1, P2), _ = kc.CORNER_WIRES[c]
            f = FLOOR_J[((fc >> P1) & 1) | (((fc >> P2) & 1) << 1)]
            (lp, _e1), (ln, _e2) = ks.CORNER_INNER[c]
            Js.append(f + (0.5 if int(round(2 * js[lp] + 2 * js[ln])) % 2 else 0.0))
            kap |= sum(((fc >> kc.KAPPA_WIRE[c][b]) & 1) << (3 * c + b) for b in range(3))
        lab_of[r], kap_of[r] = index[(js, tuple(Js))], kap
    return T, lab_of, kap_of


def lift(V, lab_of, kap_of, labels):
    """V (x) 1_M as a sparse matrix on the frame states.  ValueError if V changes a corner spin (J_c) of any label."""
    V = np.asarray(V, dtype=np.complex128)
    Jv = np.array([lab[1] for lab in labels], dtype=float)
    a_idx, b_idx = np.nonzero(V)
    if np.any(Jv[a_idx] != Jv[b_idx]):
        raise ValueError("lift: the label operator changes a corner spin J_c")
    order = np.lexsort((kap_of, lab_of))
    rows_of = {int(a): g for a, g in zip(*_group(lab_of[order], order))}
    rows, cols, vals = [], [], []
    for a, b in zip(a_idx.tolist(), b_idx.tolist()):
        ra, rb = rows_of[a], rows_of[b]
        if len(ra) != len(rb) or np.any(kap_of[ra] != kap_of[rb]):
            raise ValueError("lift: kappa sets of two labels differ")
        rows.append(ra)
        cols.append(rb)
        vals.append(np.full(len(ra), V[a, b]))
    n = len(lab_of)
    return sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))


def _group(sorted_labels, order):
    cut = np.flatnonzero(np.diff(sorted_labels)) + 1
    starts = np.concatenate([[0], cut])
    return sorted_labels[starts], np.split(order, cut)


class Reference:
    """R = T_ref^T (V (x) 1_M) T_ref, applied to columns (never formed as a dense matrix)."""

    def __init__(self, V, labels):
        self.T, lab_of, kap_of = frame_matrix(labels)
        self.S = lift(V, lab_of, kap_of, labels)
        self.Tt = self.T.T.tocsr()
        self.Tc = self.T.tocsc()

    def columns(self, keys) -> sp.csc_matrix:
        keys = np.asarray(keys, dtype=np.int64)
        return (self.Tt @ (self.S @ self.Tc[:, keys])).tocsc()


# ------------------------------------------------------------------------------------------------------------ assembly
def _output_matrix(keys, cols, amps, order_codes, sorted_codes, n_cols, n_keys):
    """Sparse n_keys x n_cols matrix of the amplitudes that land on an inner code; leak weight of the rest (per column)."""
    pos = np.minimum(np.searchsorted(sorted_codes, keys), len(sorted_codes) - 1)
    inside = sorted_codes[pos] == keys
    M = sp.csc_matrix((amps[inside], (order_codes[pos[inside]], cols[inside])), shape=(n_keys, n_cols))
    leak2 = np.bincount(cols[~inside], weights=np.abs(amps[~inside]) ** 2, minlength=n_cols)
    return M, leak2


def spectral_norm(E: sp.spmatrix) -> float:
    """Largest singular value of a sparse matrix with few columns (dense Gram matrix of the columns)."""
    if E.shape[1] == 0 or E.nnz == 0:
        return 0.0
    G = (E.conj().T @ E).toarray()
    return math.sqrt(max(float(np.linalg.eigvalsh(G)[-1]), 0.0))


def assemble(chunk_files, V, labels, codes, seed: int = SEEDS["svds_v0"]) -> dict:
    """Error, leak and dropped bound of the simulated chunks (list of (start, stop, path)) against T_ref^T (V (x) 1) T_ref."""
    ref = Reference(V, labels)
    n_keys = len(codes)
    order = np.argsort(codes)
    sc = codes[order]
    parts = []
    for start, stop, path in chunk_files:
        keys, cols, amps, meta = load_chunk(path)
        M, leak2 = _output_matrix(keys, cols.astype(np.int64), amps, order, sc, stop - start, n_keys)
        parts.append((start, stop, M, ref.columns(np.arange(start, stop)), leak2, meta))
    ov = sum(complex((R.conj().multiply(M)).sum()) for _, _, M, R, _, _ in parts)
    phase = ov / abs(ov) if abs(ov) > 1e-300 else 1.0 + 0j
    Es, chunks = [], []
    for start, stop, M, R, leak2, meta in parts:
        E = (M - phase * R).tocsc()
        Es.append(E)
        e2 = spectral_norm(E)
        chunks.append({"start": start, "stop": stop, "error_2norm": e2, "error_frobenius": float(np.sqrt((np.abs(E.data) ** 2).sum())),
                       "leak_frobenius": math.sqrt(float(leak2.sum())), "leak_max_column": math.sqrt(float(leak2.max())),
                       "dropped_total": meta["dropped_total"], "n_amps": meta["n_amps"], "wall_s": meta["wall_s"],
                       "peak_rss_gib": meta["peak_rss_gib"], "key": meta["key"], "simulated_at_commit": meta["commit"],
                       "simulated_dirty": meta["dirty"], "simulated_utc": meta["timestamp_utc"]})
    E = sp.hstack(Es).tocsr()
    lower = max(c["error_2norm"] for c in chunks)
    quad = math.sqrt(sum(c["error_2norm"] ** 2 for c in chunks))
    if E.shape[1] > 1 and E.nnz:
        v0 = np.random.default_rng(seed).standard_normal(min(E.shape))
        full = float(spla.svds(E, k=1, which="LM", tol=1e-8, v0=v0, return_singular_vectors=False)[0])
    else:
        full = quad
    # ARPACK converges from below: clamp into the rigorous bracket [max chunk, quadrature sum]
    error = min(max(full, lower), quad)
    return {"error": error, "error_svds": full, "error_chunk_max": lower, "error_chunk_quadrature": quad,
            "error_frobenius": math.sqrt(sum(c["error_frobenius"] ** 2 for c in chunks)),
            "leak": math.sqrt(sum(c["leak_frobenius"] ** 2 for c in chunks)),
            "leak_max_column": max(c["leak_max_column"] for c in chunks),
            "dropped_quadrature": math.sqrt(sum(c["dropped_total"] ** 2 for c in chunks)),
            "phase": [phase.real, phase.imag], "n_inputs": int(sum(c["stop"] - c["start"] for c in chunks)), "chunks": chunks}


# ----------------------------------------------------------------------------------------------------------------- driver
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="project root holding results/ and scratch/ (default: this checkout)")
    ap.add_argument("--cache", default=None, help="chunk cache directory (default: <root>/scratch/m16_direct)")
    ap.add_argument("--jobs", type=int, default=2, help="simultaneous chunk simulations (default 2; 0.3 GB each)")
    ap.add_argument("--chunk", type=int, default=CHUNK)
    ap.add_argument("--chunks", default=None, help="comma separated chunk indices (dry run; output marked incomplete)")
    ap.add_argument("--out", default=None, help="output JSON (default: <root>/results/j1/kslink/direct_check.json)")
    ap.add_argument("--worker", type=int, default=None, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    root = pathlib.Path(a.root) if a.root else ROOT
    cache = pathlib.Path(a.cache) if a.cache else root / "scratch" / "m16_direct"
    out = pathlib.Path(a.out) if a.out else root / "results" / "j1" / "kslink" / "direct_check.json"
    t_start = time.time()

    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1.kslink import KSLinkJ1
    from su2plaq.j1.spinnet import SpinNetJ1
    from su2plaq.metrics.logical import logical_metrics
    from su2plaq.metrics.provenance import provenance

    par = step_params(root if (root / "results/j1/kslink/step.json").exists() else ROOT)
    enc = KSLinkJ1()
    codes = enc.inner_codes()
    rng = ranges(len(codes), a.chunk)
    todo = list(range(len(rng))) if a.chunks is None else [int(x) for x in a.chunks.split(",")]
    qc = kc.build_step(par["alpha"], par["beta"])
    lm = logical_metrics(qc)
    if (lm["cx"], lm["n_rot"], qc.num_qubits) != (par["cx"], par["n_rot"], par["qubits"]):
        raise SystemExit(f"built step (cx {lm['cx']}, rot {lm['n_rot']}, qubits {qc.num_qubits}) differs from step.json "
                         f"({par['cx']}, {par['n_rot']}, {par['qubits']})")
    digest = circuit_digest(qc)
    keys = {i: chunk_key(digest, codes[rng[i][0]:rng[i][1]]) for i in todo}

    if a.worker is not None:
        i = a.worker
        simulate_chunk(qc, codes, *rng[i], keys[i], chunk_path(cache, i, keys[i]))
        return

    pending = [i for i in todo if not chunk_path(cache, i, keys[i]).exists()]
    print(f"{len(todo)} chunks of {a.chunk}; {len(todo) - len(pending)} cached, {len(pending)} to simulate ({a.jobs} jobs); "
          f"circuit {digest[:12]}", flush=True)
    cache.mkdir(parents=True, exist_ok=True)
    base = [sys.executable, str(pathlib.Path(__file__).resolve()), "--root", str(root), "--cache", str(cache), "--chunk", str(a.chunk),
            "--chunks", ",".join(map(str, todo))]
    running = {}
    queue = list(pending)
    while queue or running:
        while queue and len(running) < a.jobs:
            i = queue.pop(0)
            running[i] = (subprocess.Popen(base + ["--worker", str(i)]), time.time())
        time.sleep(2.0)
        for i, (p, t0) in list(running.items()):
            if p.poll() is not None:
                del running[i]
                if p.returncode != 0 or not chunk_path(cache, i, keys[i]).exists():
                    for q, _ in running.values():
                        q.terminate()
                    raise SystemExit(f"worker for chunk {i} failed (exit {p.returncode})")
                m = load_chunk(chunk_path(cache, i, keys[i]))[3]
                print(f"chunk {i:2d} done: {m['wall_s']:.0f} s, {m['peak_rss_gib']:.2f} GiB, dropped {m['dropped_total']:.2e}, "
                      f"{m['n_amps']} amps", flush=True)

    t_asm = time.time()
    V = enc.inner_target("step", alpha=par["alpha"], beta=par["beta"])
    res = assemble([(*rng[i], chunk_path(cache, i, keys[i])) for i in todo], V, SpinNetJ1().inner_labels(), codes)
    walls = [c["wall_s"] for c in res["chunks"]]
    complete = len(todo) == len(rng)
    prov = provenance(SEEDS)
    prov["command"] = "tools/run-capped python scripts/m16_direct_check.py" + (f" --jobs {a.jobs}" if a.jobs != 2 else "") \
        + (f" --chunks {a.chunks}" if a.chunks else "") + (f" --root {a.root}" if a.root else "")
    prov["machine"] = os.uname().nodename
    tol = 1e-10
    rec = {"encoding": "kslink_j1", "kind": "step_direct_check", "jmax": 1.0, "provenance": prov,
           "params": {"alpha": par["alpha"], "beta": par["beta"], "chunk": a.chunk, "n_chunks": len(rng),
                      "step_json_commit": par["commit"], "circuit_sha256": digest, "cache_format": FORMAT},
           "complete": complete,
           "note": "CROSS-CHECK, not a certificate: the quadrature sum of the simulator's dropped bounds is above tol_err; the layered "
                   "verdict of step.json is unchanged.  Reference = T_ref^T (V (x) 1_M) T_ref with V = inner_target('step').",
           "result": {k: res[k] for k in ("error", "error_svds", "error_chunk_max", "error_chunk_quadrature", "error_frobenius", "leak",
                                            "leak_max_column", "dropped_quadrature", "phase", "n_inputs")},
           "checks": {"tol": tol, "error_plus_leak": res["error"] + res["leak"], "error_plus_leak_le_tol": bool(res["error"] + res["leak"] <= tol),
                      "error_le_layered_total_error": None},
           "resources": {"chunk_wall_s": walls, "core_seconds_total": float(sum(walls)),
                         "peak_rss_gib_max": max(c["peak_rss_gib"] for c in res["chunks"]), "assembly_wall_s": time.time() - t_asm,
                         "this_invocation_wall_s": time.time() - t_start, "jobs": a.jobs},
           "chunks": res["chunks"]}
    try:
        lay = json.loads((root / "results/j1/kslink/step.json").read_text())["verification"]["total_error"]
        rec["checks"]["layered_total_error"] = lay
        rec["checks"]["error_le_layered_total_error"] = bool(res["error"] <= lay + 1e-12)
    except OSError:
        pass
    if not complete:
        out = out.with_name(out.stem + "_partial.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    r = res
    print(f"error {r['error']:.3e} (svds {r['error_svds']:.3e}, chunk max {r['error_chunk_max']:.3e}, quadrature {r['error_chunk_quadrature']:.3e}, "
          f"Frobenius {r['error_frobenius']:.3e}); leak {r['leak']:.3e} (max column {r['leak_max_column']:.3e}); dropped quadrature "
          f"{r['dropped_quadrature']:.3e}; core-s {sum(walls):.0f}; peak RSS {rec['resources']['peak_rss_gib_max']:.2f} GiB; "
          f"complete={complete} -> {out}", flush=True)


if __name__ == "__main__":
    main()
