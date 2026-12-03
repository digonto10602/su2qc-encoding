"""M12 benchmark worker (tester, reports/benchmarks/308; re-used unchanged for reports/benchmarks/309 except the added cgroup-peak/children-RSS fields).  One task per fresh process; BENCH_ROOT = worktree.
usage: w_j1.py <task> [nrep]  -> prints RESULT {json}.   Tasks: build | exact | eval_step | eval_UB | eval_UE | physical_step | tbar_step
Parameters: alpha=0.37, beta=0.61, jmax=1, float64/complex128, eps=1e-6, no stochastic call is timed."""
import sys, os, json, time, resource
ROOT = os.environ["BENCH_ROOT"]; sys.path.insert(0, ROOT + "/src")
task = sys.argv[1]; nrep = int(sys.argv[2]) if len(sys.argv) > 2 else 3
alpha, beta = 0.37, 0.61
T = {}; OUT = {}
def rss(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
def cgpeak():
    try:
        p = "/sys/fs/cgroup" + open("/proc/self/cgroup").read().strip().split("::")[1]
        return int(open(p + "/memory.peak").read()) / 1048576.0
    except Exception:
        return None
def tm(name, f, reps=1):
    r = None
    for _ in range(reps):
        t = time.perf_counter(); r = f(); T.setdefault(name, []).append(time.perf_counter() - t)
    return r
t = time.perf_counter()
from su2plaq.j1 import exact, spinnet_circuits as sc
from su2plaq.j1.spinnet import SpinNetJ1
from su2plaq.j1.evaluate import evaluate_j1
T["import"] = [time.perf_counter() - t]; OUT["rss_after_import_mb"] = rss()
def vd(v):
    return dict(ok=v.ok, reason=v.reason, total_error=float(v.total_error), block_error=float(v.block_error), dropped=float(v.dropped_total),
                span=float(v.span_leak), gauss=float(v.gauss_residual), method=v.method, n_inputs=v.n_inputs, read=v.outer_bits_read,
                verdict_seconds=v.seconds)
if task == "build":
    tm("build_UE", lambda: sc.build_UE(alpha), nrep + 2)
    tm("build_UB", lambda: sc.build_UB(beta), nrep + 2)
    tm("build_step", lambda: sc.build_step(alpha, beta), nrep + 2)
    tm("build_step_outer", lambda: sc.build_step(alpha, beta, with_outer=True), nrep + 2)
    qc = sc.build_step(alpha, beta); OUT["step_n_gates"] = len(qc.data); OUT["step_nq"] = qc.num_qubits
    tm("SpinNetJ1()", lambda: SpinNetJ1(), nrep)
elif task == "exact":
    tm("K_inner_cold(_K)", lambda: exact._K(1.0))
    tm("class_hamiltonians", lambda: exact.class_hamiltonians(1.0), nrep + 1)
    tm("inner_target_step", lambda: exact.inner_target("step", alpha, beta), nrep + 1)
    tm("inner_target_UB", lambda: exact.inner_target("UB", beta=beta), nrep)
    tm("inner_target_UE", lambda: exact.inner_target("UE", alpha=alpha), nrep)
    tm("counts", lambda: exact.counts(1.0), 1)
    V = exact.inner_target("step", alpha, beta); OUT["unitarity"] = float(abs(V.conj().T @ V - __import__("numpy").eye(len(V))).max())
elif task in ("eval_step", "eval_UB", "eval_UE", "physical_step"):
    kind = task.split("_")[1]
    enc = tm("SpinNetJ1()", lambda: SpinNetJ1())
    if task == "physical_step":
        qc = tm("build", lambda: sc.build_step(alpha, beta, with_outer=True))
        V = tm("target", lambda: exact.inner_target("step", alpha, beta)); kw = dict(method="physical")
    else:
        qc = tm("build", {"step": lambda: sc.build_step(alpha, beta), "UB": lambda: sc.build_UB(beta), "UE": lambda: sc.build_UE(alpha)}[kind])
        V = tm("target", {"step": lambda: exact.inner_target("step", alpha, beta), "UB": lambda: exact.inner_target("UB", beta=beta),
                          "UE": lambda: exact.inner_target("UE", alpha=alpha)}[kind]); kw = dict(method="inner_span")
    OUT["rss_before_eval_mb"] = rss()
    for i in range(nrep):
        v = tm("evaluate_j1_wall", lambda: evaluate_j1(qc, enc, V, **kw))
        T.setdefault("evaluate_j1_inner_seconds", []).append(v.seconds)
        OUT.setdefault("rss_after_eval_mb", []).append(rss())
    OUT["verdict"] = vd(v)
elif task == "tbar_step":
    from su2plaq.j1 import metrics as jm
    import numpy as np
    tb = tm("t_bar_step", lambda: jm.t_bar(sc.build_step, 1e-6))
    OUT.update(mean=tb["mean"], sem=tb["sem"], values=tb["values"])
    tm("build_only_20", lambda: [sc.build_step(a, b) for a, b in jm.ANGLE_SET])
else:
    raise SystemExit("unknown task " + task)
OUT["rss_mb"] = rss(); OUT["rss_children_mb"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024.0; OUT["cgroup_peak_mb"] = cgpeak(); OUT["load_start"] = os.environ.get("LOAD_START", "")
print("RESULT " + json.dumps({"task": task, "times": T, "out": OUT}, default=str), flush=True)
