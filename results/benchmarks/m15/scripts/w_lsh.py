"""Benchmark 5xx (M15 gate) worker: LSH j_max=1 (M14).  BENCH_ROOT = worktree.  usage: w_lsh.py <task> [nrep]
tasks: build | eval_UE | eval_UB | eval_step.  Parameters alpha=0.37 beta=0.61, eps 1e-6 (no stochastic call is timed)."""
import sys, os
ROOT = os.environ["BENCH_ROOT"]; sys.path.insert(0, ROOT + "/src"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
task = sys.argv[1]; nrep = int(sys.argv[2]) if len(sys.argv) > 2 else 3
A, B = 0.37, 0.61
tm = Timer(); OUT = {}
t = time.perf_counter()
from su2plaq.j1 import lsh_circuits as lc
from su2plaq.j1.lsh import LSHJ1
from su2plaq.j1.evaluate import evaluate_j1
tm.T["import"] = [time.perf_counter() - t]; OUT["rss_after_import_mb"] = rss()
if task == "build":
    tm("build_UE", lambda: lc.build_UE(A), nrep + 2); tm("build_UB", lambda: lc.build_UB(B), nrep + 2)
    tm("build_step", lambda: lc.build_step(A, B), nrep + 2)
    qc = lc.build_step(A, B); OUT.update(step_n_gates=len(qc.data), step_nq=qc.num_qubits)
    tm("LSHJ1()", lambda: LSHJ1(), nrep)
else:
    kind = task.split("_")[1]
    enc = tm("LSHJ1()", lambda: LSHJ1())
    qc = tm("build", {"step": lambda: lc.build_step(A, B), "UB": lambda: lc.build_UB(B), "UE": lambda: lc.build_UE(A)}[kind])
    V = tm("target", {"step": lambda: enc.inner_target("step", alpha=A, beta=B), "UB": lambda: enc.inner_target("UB", beta=B),
                      "UE": lambda: enc.inner_target("UE", alpha=A)}[kind])
    OUT["rss_before_eval_mb"] = rss()
    for i in range(nrep):
        v = tm("evaluate_j1_wall", lambda: evaluate_j1(qc, enc, V))
        tm.T.setdefault("evaluate_j1_inner_seconds", []).append(v.seconds)
        OUT.setdefault("rss_after_eval_mb", []).append(rss())
    OUT["verdict"] = dict(ok=v.ok, reason=v.reason, total_error=float(v.total_error), n_inputs=v.n_inputs, method=v.method, engine=v.engine,
                          certified=v.certified, read=v.outer_bits_read, gates=len(qc.data), nq=qc.num_qubits)
finish(task, tm.T, OUT)
