"""Benchmark 5xx (M15 gate) worker: KS link basis j_max=1 (M16).  BENCH_ROOT = worktree.  usage: w_ks.py <task> [nrep]
tasks: build | basis_error | eval_UE | eval_UB | eval_step (layered; first call includes the once-per-process basis_change_error).
Parameters alpha=0.37 beta=0.61."""
import sys, os
ROOT = os.environ["BENCH_ROOT"]; sys.path.insert(0, ROOT + "/src"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
task = sys.argv[1]; nrep = int(sys.argv[2]) if len(sys.argv) > 2 else 3
A, B = 0.37, 0.61
tm = Timer(); OUT = {}
t = time.perf_counter()
from su2plaq.j1 import kslink_circuits as kc, kslink_evaluate as ke
from su2plaq.j1.kslink import KSLinkJ1
tm.T["import"] = [time.perf_counter() - t]; OUT["rss_after_import_mb"] = rss()
if task == "build":
    tm("build_UE", lambda: kc.build_UE(A), nrep + 2); tm("build_UB", lambda: kc.build_UB(B), nrep + 2)
    tm("build_step", lambda: kc.build_step(A, B), nrep + 2)
    qc = kc.build_step(A, B); OUT.update(step_n_gates=len(qc.data), step_nq=qc.num_qubits)
    tm("KSLinkJ1()", lambda: KSLinkJ1(), nrep)
    tm("basis_change()", lambda: kc.basis_change(), nrep)
elif task == "basis_error":
    tm("frame_table_cold", lambda: ke.frame_table())
    be = tm("basis_change_error_cold(excl. frame_table)", lambda: ke.basis_change_error())
    OUT["basis_error"] = be["error"]
else:
    kind = task.split("_")[1]
    enc = tm("KSLinkJ1()", lambda: KSLinkJ1())
    qc = tm("build", {"step": lambda: kc.build_step(A, B), "UB": lambda: kc.build_UB(B), "UE": lambda: kc.build_UE(A)}[kind])
    V = tm("target", {"step": lambda: enc.inner_target("step", alpha=A, beta=B), "UB": lambda: enc.inner_target("UB", beta=B),
                      "UE": lambda: enc.inner_target("UE", alpha=A)}[kind])
    OUT["rss_before_eval_mb"] = rss()
    for i in range(nrep):
        v = tm("evaluate_kslink_wall", lambda: ke.evaluate_kslink(qc, V))
        tm.T.setdefault("core_evaluate_j1_seconds", []).append(v.core.seconds)
        OUT.setdefault("rss_after_eval_mb", []).append(rss())
    OUT["verdict"] = dict(ok=v.ok, reason=v.reason, method=v.method, total_error=float(v.total_error), basis_error=float(v.basis_error),
                          core_error=float(v.core_error), certified=v.certified, engine=v.engine, gates=len(qc.data), nq=qc.num_qubits)
finish(task, tm.T, OUT)
