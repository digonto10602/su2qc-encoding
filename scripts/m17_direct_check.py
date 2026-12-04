"""Step 17.11 (prompts/505 §3.3, §4, §5, Q4; acceptance M17-G5): DIRECT whole-step check of the compressed KS-link headline.

    tools/run-capped python scripts/m17_direct_check.py [--jobs 2] [--root R] [--cache DIR] [--chunks 0,1,...]

The headline circuit of results/j1/kslink/compressed.json (its program file + the pinned core, built exactly as the evaluator builds it) is
simulated WHOLE on all 38 416 inner codes with the sparse simulator and compared with the electric-basis target
    T_ref^T (V (x) 1_M) T_ref,    V = `inner_target("step", alpha, beta)` (650 x 650), T_ref = `kslink_evaluate.frame_table()`.
No core / pre / post split and no core verdict are used, and the reference is the one of scripts/m16_direct_check.py (`Reference`, no code of
`kswrap.compose`): this is the independent second look at the composition verdict.

Reported (one common phase for the whole operator, found from the overlap of the simulation with the reference):
  error            largest singular value of E = P M - e^{i phi} R over all 38 416 columns (ARPACK `svds`, seeded start vector; an estimate from
                   below, clamped into [largest chunk 2-norm, min(error_schur, error_frobenius)]);
  error_schur      sqrt(||E||_1 ||E||_inf) >= ||E||_2 (rigorous, Schur test) and error_frobenius >= ||E||_2;
  leak             Frobenius weight of the simulated output on states that are not inner codes (ancillas must return to |0>);
  dropped_quadrature  sqrt(sum_chunks dropped_total^2), the simulator's pruning bound (a chunk's bound is the quadrature sum of its sub-batches').
`certificate` is true iff error_schur + leak + dropped_quadrature <= 1e-10: then this run is a second certificate; otherwise it is a cross-check.
Checks recorded: error_schur + leak <= 1e-10 (the exact-angle rule with a rigorous norm bound) and error <= 2 * total_error(headline) +
dropped_quadrature + 1e-12 (the composition bound is honest; the factor 2 because this run fits its own phase).  If either fails the record is
still written, the script prints FAIL and exits with status 3: that is an evaluator bug to report (prompts/505 §8), not a result.

Sub-batches: the codes of a chunk (2 048) are simulated in sub-batches of 32 (halved on `SimCapExceeded`, down to 1).  Resumable: the output of
a chunk is cached in <cache>/chunk_<i>_<key>.npz (default scratch/m17_direct); the key is the SHA-256 of the CONTENT of the inputs, not of the
git commit: the circuit (gate names, qubits, parameters at full precision, global phase, qubit count), the chunk's input codes, the sub-batch
size, the amplitude cap, the text of `evaluate/sparse_sim.py`, numpy / qiskit versions and a format tag.  Committing the script or any unrelated
file leaves the cache valid; changing the circuit, the simulator or the inputs recomputes the chunk.  The circuit is built once by the parent
and handed to the workers as <cache>/circuit_<digest>.qpy (the worker checks its digest).  The reference and the error norms are NOT cached.
`--chunks 0,3` restricts simulation and assembly to those chunks (dry run, output `*_partial.json`, `complete: false`); `--jobs 0` simulates
in this process (tests).  Cost for a circuit of the seed's size: 1 847 core-seconds, 1.1 GiB per worker (planner's prototype)."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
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

ENC, KIND = "kslink_j1", "step"
N_CODES = 14 ** 4
CHUNK, SUB, CAP = 2048, 32, 5_000_000
FORMAT = "m17-direct-v1"
SEEDS = {"svds_v0": 20261204}
TOL = 1e-10
RESULT_REL = "results/j1/kslink/compressed.json"
OUT_REL = "results/j1/kslink/compressed_direct_check.json"


def _m16():
    """scripts/m16_direct_check.py as a module (reference T_ref^T (V (x) 1) T_ref, circuit digest, chunk files)."""
    spec = importlib.util.spec_from_file_location("m16_direct_check", ROOT / "scripts" / "m16_direct_check.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


M16 = _m16()
ranges, circuit_digest, load_chunk, Reference = M16.ranges, M16.circuit_digest, M16.load_chunk, M16.Reference


# ------------------------------------------------------------------------------------------------ cache keys
def chunk_key(circ_digest: str, codes: np.ndarray, sub: int = SUB, cap: int = CAP) -> str:
    """Cache key of one chunk: SHA-256 over format tag, circuit digest, input codes, sub-batch size, amplitude cap, simulator source text, versions."""
    import qiskit

    h = hashlib.sha256()
    h.update(FORMAT.encode())
    h.update(circ_digest.encode())
    h.update(np.ascontiguousarray(codes, dtype=np.int64).tobytes())
    h.update(hashlib.sha256(M16._sim_source()).digest())
    h.update(repr((int(sub), int(cap), np.__version__, qiskit.__version__)).encode())
    return h.hexdigest()[:24]


def chunk_path(cache, i: int, key: str) -> pathlib.Path:
    return pathlib.Path(cache) / f"chunk_{i:02d}_{key}.npz"


def circuit_path(cache, digest: str) -> pathlib.Path:
    return pathlib.Path(cache) / f"circuit_{digest[:24]}.qpy"


def save_circuit(qc, cache, digest: str) -> pathlib.Path:
    """The circuit as QPY for the workers (written atomically; an existing file is left as it is: its content is checked by the worker)."""
    from qiskit import qpy

    p = circuit_path(cache, digest)
    if p.exists():
        return p
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".tmp{os.getpid()}")
    with open(tmp, "wb") as fh:
        qpy.dump(qc, fh)
    os.replace(tmp, p)
    return p


def load_circuit(path, digest: str):
    """The QPY circuit at `path`; RuntimeError if its content digest is not `digest` (a stale or corrupt cache file)."""
    from qiskit import qpy

    with open(path, "rb") as fh:
        qc = qpy.load(fh)[0]
    if circuit_digest(qc) != digest:
        raise RuntimeError(f"{path}: the circuit read back has another content digest than {digest[:12]}")
    return qc


# ------------------------------------------------------------------------------------------------ one chunk (worker)
def run_sub_batches(qc, inputs: np.ndarray, sub: int = SUB, cap: int = CAP, run=None):
    """`qc` on `inputs` in sub-batches of `sub` inputs; a sub-batch that exceeds the amplitude cap is retried at half the size (down to 1, then
    `SimCapExceeded` propagates; the smaller size is kept).  -> (keys, input index, amplitudes, pruning bound sqrt(sum dropped^2), n sub-batches,
    smallest sub-batch size used)."""
    from su2plaq.evaluate import sparse_sim as ss

    run = ss.run_batch if run is None else run
    K, C, A, d2, n_sub, smallest, a = [], [], [], 0.0, 0, sub, 0
    while a < len(inputs):
        take = inputs[a:a + sub]
        try:
            b = run(qc, take, cap=cap)
        except ss.SimCapExceeded:
            if sub <= 1:
                raise
            sub = max(1, sub // 2)
            smallest = min(smallest, sub)
            continue
        K.append(b.keys)
        C.append(b.cols.astype(np.int64) + a)
        A.append(b.amps)
        d2 += float(b.dropped_total) ** 2
        n_sub += 1
        a += len(take)
    if not K:
        return np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.complex128), 0.0, 0, smallest
    return np.concatenate(K), np.concatenate(C), np.concatenate(A), math.sqrt(d2), n_sub, smallest


def simulate_chunk(qc, codes: np.ndarray, start: int, stop: int, key: str, path, sub: int = SUB, cap: int = CAP) -> dict:
    """Run `qc` on codes[start:stop] in sub-batches, write the raw output (stored amplitudes, dropped bound, wall time, peak RSS of this process,
    commit, dirty flag) to `path` atomically.  Meant for a fresh process per chunk (peak RSS is per chunk)."""
    from su2plaq.metrics.provenance import provenance

    t0 = time.time()
    k, c, a, dropped, n_sub, smallest = run_sub_batches(qc, codes[start:stop], sub, cap)
    wall = time.time() - t0
    pv = provenance()
    meta = {"start": int(start), "stop": int(stop), "key": key, "wall_s": wall,
            "peak_rss_gib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576, "dropped_total": float(dropped), "n_amps": int(len(k)),
            "n_sub_batches": int(n_sub), "sub_batch": int(sub), "sub_batch_min": int(smallest), "commit": pv["git_commit"], "dirty": pv["git_dirty"],
            "timestamp_utc": pv["timestamp_utc"]}
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    with open(tmp, "wb") as fh:
        np.savez(fh, keys=k.astype(np.int64), cols=c.astype(np.int32), amps=a.astype(np.complex128), meta=np.array(json.dumps(meta)))
    os.replace(tmp, path)
    return meta


# ------------------------------------------------------------------------------------------------ assembly
def norm_bounds(E: sp.spmatrix) -> tuple:
    """(Frobenius norm, Schur bound sqrt(||E||_1 ||E||_inf)) of a sparse matrix; both are upper bounds of ||E||_2."""
    if E.nnz == 0:
        return 0.0, 0.0
    absE = abs(E.tocsr())
    fro = math.sqrt(float((absE.data ** 2).sum()))
    schur = math.sqrt(float(absE.sum(axis=0).max()) * float(absE.sum(axis=1).max()))
    return fro, schur


def chunk_norm(E: sp.spmatrix, fro: float, schur: float, seed: int) -> float:
    """Largest singular value of the sparse chunk E (n x m, m <= a few thousand): dense Gram matrix when small, ARPACK on the Gram matrix
    otherwise; clamped to the rigorous upper bound min(fro, schur)."""
    if E.nnz == 0 or E.shape[1] == 0:
        return 0.0
    G = (E.conj().T @ E).tocsr()
    if G.shape[0] <= 256:
        top = math.sqrt(max(float(np.linalg.eigvalsh(G.toarray())[-1]), 0.0))
    else:
        v0 = np.random.default_rng(seed).standard_normal(G.shape[0])
        top = math.sqrt(max(float(spla.eigsh(G, k=1, which="LA", tol=1e-8, v0=v0, return_eigenvectors=False)[0]), 0.0))
    return min(top, fro, schur)


def assemble(chunk_files, V, labels, codes, n_inputs: int | None = None, seed: int = SEEDS["svds_v0"]) -> dict:
    """Error, leak and dropped bound of the simulated chunks (list of (start, stop, path)) against T_ref^T (V (x) 1) T_ref.  `n_inputs` = number of
    input codes the chunks may cover (default all); the inputs are codes[0:n_inputs]."""
    ref = Reference(V, labels)
    n_keys = len(codes)
    order = np.argsort(codes)
    sc = codes[order]
    parts = []
    for start, stop, path in chunk_files:
        keys, cols, amps, meta = load_chunk(path)
        M, leak2 = M16._output_matrix(keys, cols.astype(np.int64), amps, order, sc, stop - start, n_keys)
        parts.append((start, stop, M, ref.columns(np.arange(start, stop)), leak2, meta))
    ov = sum(complex((R.conj().multiply(M)).sum()) for _, _, M, R, _, _ in parts)
    phase = ov / abs(ov) if abs(ov) > 1e-300 else 1.0 + 0j
    Es, chunks = [], []
    for start, stop, M, R, leak2, meta in parts:
        E = (M - phase * R).tocsc()
        Es.append(E)
        fro, schur = norm_bounds(E)
        chunks.append({"start": int(start), "stop": int(stop), "error_2norm": chunk_norm(E, fro, schur, seed + start), "error_frobenius": fro,
                       "error_schur": schur, "leak_frobenius": math.sqrt(float(leak2.sum())), "leak_max_column": math.sqrt(float(leak2.max())),
                       "dropped_total": float(meta["dropped_total"]), "n_amps": int(meta["n_amps"]), "n_sub_batches": int(meta.get("n_sub_batches", 0)),
                       "sub_batch_min": int(meta.get("sub_batch_min", 0)), "wall_s": float(meta["wall_s"]),
                       "peak_rss_gib": float(meta["peak_rss_gib"]), "key": meta["key"], "simulated_at_commit": meta["commit"],
                       "simulated_dirty": meta["dirty"], "simulated_utc": meta["timestamp_utc"]})
    E = sp.hstack(Es).tocsr()
    fro, schur = norm_bounds(E)
    lower = max(c["error_2norm"] for c in chunks)
    quad = math.sqrt(sum(c["error_2norm"] ** 2 for c in chunks))
    if E.nnz == 0:
        full = 0.0
    elif E.shape[1] > 1:
        v0 = np.random.default_rng(seed).standard_normal(min(E.shape))
        full = float(spla.svds(E, k=1, which="LM", tol=1e-8, v0=v0, return_singular_vectors=False)[0])
    else:
        full = lower
    # ARPACK converges from below: clamp into the rigorous bracket [max chunk norm, min(Schur, Frobenius)]
    error = min(max(full, lower), schur, fro)
    return {"error": error, "error_svds": full, "error_schur": schur, "error_frobenius": fro, "error_chunk_max": lower, "error_chunk_quadrature": quad,
            "leak": math.sqrt(sum(c["leak_frobenius"] ** 2 for c in chunks)), "leak_max_column": max(c["leak_max_column"] for c in chunks),
            "dropped_quadrature": math.sqrt(sum(c["dropped_total"] ** 2 for c in chunks)), "phase": [phase.real, phase.imag],
            "n_inputs": int(sum(c["stop"] - c["start"] for c in chunks)), "chunks": chunks}


# ------------------------------------------------------------------------------------------------ record (pure, unit tested)
def gate_checks(res: dict, headline_total_error: float, tol: float = TOL) -> dict:
    """The two requirements of acceptance M17-G5 and the certificate flag, from an `assemble` result and the composition verdict's total error."""
    epl = res["error_schur"] + res["leak"]
    return {"tol": tol, "error_plus_leak": epl, "error_plus_leak_le_tol": bool(epl <= tol), "headline_total_error": headline_total_error,
            "error_le_composition_bound": bool(res["error"] <= 2 * headline_total_error + res["dropped_quadrature"] + 1e-12),
            "certificate": bool(res["error_schur"] + res["leak"] + res["dropped_quadrature"] <= tol)}


def check_inputs(rec: dict, pin: dict, live_headline_id: str, program_sha256: str, core_sha256: str, evaluator_hash: str, spec_hash: str) -> None:
    """Refuse to check a headline that results/j1/kslink/compressed.json does not describe (a stale or hand-edited record)."""
    if rec.get("encoding") != ENC or rec.get("kind") != KIND:
        raise RuntimeError(f"{RESULT_REL} is not the {ENC} step record")
    head = rec["headline"]
    if head["id"] != live_headline_id:
        raise RuntimeError(f"{RESULT_REL} names the headline {head['id']}, the loop's headline is now {live_headline_id}: regenerate it (m17_results.py)")
    if program_sha256 != head["program_sha256"]:
        raise RuntimeError(f"the program file of {head['id']} has sha256 {program_sha256[:12]}, the record says {head['program_sha256'][:12]}")
    if rec["core"] != pin or core_sha256 != pin["program_sha256"]:
        raise RuntimeError("the core of the record is not the pinned core (or the core program file changed)")
    if rec["evaluator_sha256"] != evaluator_hash or rec["spec_sha256"] != spec_hash:
        raise RuntimeError(f"{RESULT_REL} was made with another evaluator / spec hash than the current ones: regenerate it")


def build_record(*, prov: dict, params: dict, res: dict, chunk: int, sub: int, n_chunks: int, complete: bool, headline_total_error: float, walls: list,
                 jobs: int, t_asm: float, t_start: float) -> dict:
    chk = gate_checks(res, headline_total_error)
    certificate = chk.pop("certificate")
    return {"encoding": ENC, "kind": "compressed_step_direct_check", "jmax": 1.0, "provenance": prov, "complete": bool(complete),
            "certificate": certificate,
            "note": "Direct whole-step simulation of the headline on all inner codes, no core / pre / post split, reference of scripts/m16_direct_check.py "
                    "(T_ref^T (V (x) 1_M) T_ref).  certificate = error_schur + leak + dropped_quadrature <= tol (then a second certificate; otherwise a "
                    "cross-check).  error = ARPACK largest singular value of E (estimate from below, clamped into the rigorous bracket).",
            "params": {**params, "chunk": chunk, "sub_batch": sub, "n_chunks": n_chunks, "cache_format": FORMAT},
            "result": {k: res[k] for k in ("n_inputs", "error", "error_schur", "error_frobenius", "leak", "dropped_quadrature", "phase", "error_svds",
                                           "error_chunk_max", "error_chunk_quadrature", "leak_max_column")},
            "checks": chk,
            "resources": {"chunk_wall_s": walls, "core_seconds_total": float(sum(walls)), "peak_rss_gib_max": max(c["peak_rss_gib"] for c in res["chunks"]),
                          "assembly_wall_s": time.time() - t_asm, "this_invocation_wall_s": time.time() - t_start, "jobs": jobs},
            "chunks": res["chunks"]}


# ------------------------------------------------------------------------------------------------ inputs from the real tree
def root_git_state(root) -> dict:
    """{"git_commit", "git_dirty"} of the git tree at `root` (dirty = uncommitted tracked changes); git_dirty None if not in a git tree."""
    from su2plaq.metrics.provenance import _git

    commit = _git("rev-parse", "--short", "HEAD", cwd=root)
    status = _git("status", "--porcelain", "--untracked-files=no", cwd=root)
    return {"git_commit": commit if commit else "unknown", "git_dirty": bool(status) if status is not None else None}


def prepare(root: pathlib.Path) -> dict:
    """Read compressed.json, the pin and the loop's live headline under `root`, check them against each other, build the headline circuit at the
    nominal pair exactly as the evaluator does.  -> context dict (circuit, parameters, headline total error, target V, spin-network labels)."""
    from su2plaq.j1.kswrap import core as CORE
    from su2plaq.j1.kswrap import evaluate as WE
    from su2plaq.j1.kswrap import loop as L
    from su2plaq.j1.kswrap import registry
    from su2plaq.j1.spinnet import SpinNetJ1
    from su2plaq.metrics.logical import logical_metrics

    f = root / RESULT_REL
    if not f.exists():
        raise RuntimeError(f"missing {f}: run scripts/m17_results.py first (step 17.10)")
    rec = json.loads(f.read_text())
    pin = CORE.pinned(root)
    cfile = L.core_file(root)
    sp_ = L.spec(KIND, None, root, cfile)
    head = rec["headline"]
    live = L.headline(root=root)["id"]
    prog = root / head["program_path"]
    check_inputs(rec, pin, live, hashlib.sha256(prog.read_bytes()).hexdigest(), CORE.sha256(cfile.read_bytes()), registry.code_hash(ENC), sp_.sha256())
    circuits, _, calls, _ = WE.build_circuits(prog.read_bytes(), [sp_], cfile.read_bytes())
    qc = circuits[0]
    lm = logical_metrics(qc)
    if (int(lm["cx"]), qc.num_qubits) != (int(head["metrics"]["cx"]), int(head["metrics"]["qubits"])):
        raise RuntimeError(f"the headline program builds cx {lm['cx']} on {qc.num_qubits} qubits, {RESULT_REL} says "
                           f"{head['metrics']['cx']} on {head['metrics']['qubits']}")
    enc = registry.get(ENC)
    params = {"alpha": float(sp_.alpha), "beta": float(sp_.beta), "headline_id": head["id"], "program_sha256": head["program_sha256"],
              "program_path": head["program_path"], "core_program_sha256": pin["program_sha256"], "core_entry_id": pin["entry_id"],
              "evaluator_sha256": registry.code_hash(ENC), "spec_sha256": sp_.sha256(), "cx": int(lm["cx"]), "qubits": int(qc.num_qubits),
              "core_calls": int(calls[0]), "compressed_json_commit": rec["provenance"]["git_commit"],
              "compressed_json_gate_record": bool(rec["provenance"].get("gate_record", False))}
    return {"qc": qc, "params": params, "headline_total_error": float(head["verification"]["total_error"]), "n_inputs": None,
            "V": lambda: enc.inner_target(KIND, alpha=sp_.alpha, beta=sp_.beta), "labels": lambda: SpinNetJ1().inner_labels(),
            "codes": lambda: np.asarray(enc.inner_codes(), dtype=np.int64)}


# ------------------------------------------------------------------------------------------------------------ driver
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="project root holding results/, compress/ and scratch/ (default: this checkout)")
    ap.add_argument("--cache", default=None, help="chunk cache directory (default: <root>/scratch/m17_direct)")
    ap.add_argument("--jobs", type=int, default=2, help="simultaneous chunk simulations (default 2; about 1.1 GiB each); 0 = in this process")
    ap.add_argument("--chunk", type=int, default=CHUNK)
    ap.add_argument("--sub", type=int, default=SUB, help="sub-batch size inside a chunk (halved on SimCapExceeded)")
    ap.add_argument("--chunks", default=None, help="comma separated chunk indices (dry run; output marked incomplete)")
    ap.add_argument("--out", default=None, help="output JSON (default: <root>/results/j1/kslink/compressed_direct_check.json)")
    ap.add_argument("--worker", type=int, default=None, help=argparse.SUPPRESS)
    ap.add_argument("--digest", default=None, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    root = pathlib.Path(a.root).resolve() if a.root else ROOT
    cache = pathlib.Path(a.cache) if a.cache else root / "scratch" / "m17_direct"
    out = pathlib.Path(a.out) if a.out else root / OUT_REL
    t_start = time.time()

    from su2plaq.j1.kslink import KSLinkJ1

    codes = np.asarray(KSLinkJ1().inner_codes(), dtype=np.int64)

    if a.worker is not None:                                              # one chunk in a fresh process
        qc = load_circuit(circuit_path(cache, a.digest), a.digest)
        i = a.worker
        s, e = ranges(len(codes), a.chunk)[i]
        simulate_chunk(qc, codes, s, e, chunk_key(a.digest, codes[s:e], a.sub), chunk_path(cache, i, chunk_key(a.digest, codes[s:e], a.sub)), a.sub)
        return None

    from su2plaq.metrics.provenance import provenance

    prov = provenance(SEEDS)
    prov.update(root_git_state(root))
    ctx = prepare(root)
    n_in = len(codes) if ctx.get("n_inputs") is None else int(ctx["n_inputs"])
    rng = ranges(n_in, a.chunk)
    todo = list(range(len(rng))) if a.chunks is None else [int(x) for x in a.chunks.split(",")]
    qc = ctx["qc"]
    digest = circuit_digest(qc)
    keys = {i: chunk_key(digest, codes[rng[i][0]:rng[i][1]], a.sub) for i in todo}
    pending = [i for i in todo if not chunk_path(cache, i, keys[i]).exists()]
    print(f"{len(todo)} chunks of {a.chunk}; {len(todo) - len(pending)} cached, {len(pending)} to simulate ({a.jobs} jobs); circuit {digest[:12]}, "
          f"cx {ctx['params'].get('cx')}, qubits {qc.num_qubits}", flush=True)
    cache.mkdir(parents=True, exist_ok=True)
    if a.jobs <= 0:
        for i in pending:
            m = simulate_chunk(qc, codes, *rng[i], keys[i], chunk_path(cache, i, keys[i]), a.sub)
            print(f"chunk {i:2d} done: {m['wall_s']:.0f} s, dropped {m['dropped_total']:.2e}, {m['n_amps']} amps", flush=True)
    else:
        save_circuit(qc, cache, digest)
        base = [sys.executable, str(pathlib.Path(__file__).resolve()), "--root", str(root), "--cache", str(cache), "--chunk", str(a.chunk), "--sub", str(a.sub),
                "--digest", digest]
        running, queue = {}, list(pending)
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
                    print(f"chunk {i:2d} done: {m['wall_s']:.0f} s, {m['peak_rss_gib']:.2f} GiB, dropped {m['dropped_total']:.2e}, {m['n_amps']} amps, "
                          f"smallest sub-batch {m['sub_batch_min']}", flush=True)

    t_asm = time.time()
    res = assemble([(*rng[i], chunk_path(cache, i, keys[i])) for i in todo], ctx["V"](), ctx["labels"](), codes, n_in)
    complete = len(todo) == len(rng) and n_in == len(codes)
    walls = [c["wall_s"] for c in res["chunks"]]
    prov["command"] = ("tools/run-capped python scripts/m17_direct_check.py" + (f" --jobs {a.jobs}" if a.jobs != 2 else "")
                       + (f" --chunks {a.chunks}" if a.chunks else "") + (f" --root {a.root}" if a.root else ""))
    prov["machine"] = os.uname().nodename
    prov["gate_record"] = bool(complete and prov["git_dirty"] is False and ctx["params"].get("compressed_json_gate_record", False))
    rec = build_record(prov=prov, params={**ctx["params"], "circuit_sha256": digest}, res=res, chunk=a.chunk, sub=a.sub, n_chunks=len(rng), complete=complete,
                       headline_total_error=ctx["headline_total_error"], walls=walls, jobs=a.jobs, t_asm=t_asm, t_start=t_start)
    if not complete:
        out = out.with_name(out.stem + "_partial.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    r, c = res, rec["checks"]
    print(f"error {r['error']:.3e} (svds {r['error_svds']:.3e}, Schur {r['error_schur']:.3e}, Frobenius {r['error_frobenius']:.3e}); leak {r['leak']:.3e}; "
          f"dropped quadrature {r['dropped_quadrature']:.3e}; composition total_error {c['headline_total_error']:.3e}; certificate {rec['certificate']}; "
          f"core-s {sum(walls):.0f}; peak RSS {rec['resources']['peak_rss_gib_max']:.2f} GiB; complete={complete} -> {out}", flush=True)
    if not (c["error_plus_leak_le_tol"] and c["error_le_composition_bound"]):
        print(f"FAIL: error_schur + leak <= tol: {c['error_plus_leak_le_tol']}; error <= 2 total_error + dropped + 1e-12: {c['error_le_composition_bound']}.  "
              "The record is written but is NOT a result: an evaluator bug to report (prompts/505 §8).", flush=True)
        raise SystemExit(3)
    if not prov["gate_record"]:
        print("WARNING: NOT a gate record (dirty tree, partial run, or a dry-run compressed.json); regenerate on a clean commit before committing", flush=True)
    return rec


if __name__ == "__main__":
    main()
