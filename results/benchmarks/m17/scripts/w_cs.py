"""M17 gate benchmark worker: ONE composition verdict `kswrap.compose.evaluate_wrap` on a KS-link wrap program (default: the headline).
BENCH_ROOT = worktree.  usage: w_cs.py <program path relative to root>
Timed separately (fresh process): build of the circuit (core + program workers, NOT part of the verdict), `core.core_verdict` (evaluate_j1 of the
stripped spin-network core on 650 codes), `evaluate_wrap` with that core verdict handed in (composition proper), and a second identical call (warm);
`evaluate_wrap(core_verdict=None)` equals core_verdict + evaluate_wrap.  Parameters: spec defaults (alpha 0.37, beta 0.61, tol 1e-10)."""
import sys, os, pathlib
ROOT = os.environ["BENCH_ROOT"]; sys.path.insert(0, ROOT + "/src"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
prog = sys.argv[1]
tm = Timer(); OUT = {}
t = time.perf_counter()
from su2plaq.j1.kswrap import compose as CMP, core as CORE, evaluate as WE, loop as LP, oracle
tm.T["import"] = [time.perf_counter() - t]; OUT["rss_after_import_mb"] = rss()
sp = LP.spec(root=ROOT); cfile = LP.core_file(root=ROOT)
core_source = pathlib.Path(cfile).read_bytes()
source = pathlib.Path(ROOT, prog).read_bytes()
circuits, disc, calls, cores = tm("build_circuits", lambda: WE.build_circuits(source, [sp], core_source))
qc, core = circuits[0], cores[0]
OUT.update(gates=len(qc.data), nq=qc.num_qubits, core_calls=calls[0], rss_after_build_mb=rss())
target = tm("oracle_target", lambda: oracle.target(sp))
cv = tm("core_verdict", lambda: CORE.core_verdict(core, sp))
v = tm("evaluate_wrap_given_cv", lambda: CMP.evaluate_wrap(qc, core, target, cv, tol_err=sp.tol_err, tol_gauss=sp.tol_gauss, cap=sp.support_cap))
v2 = tm("evaluate_wrap_given_cv_2nd", lambda: CMP.evaluate_wrap(qc, core, target, cv, tol_err=sp.tol_err, tol_gauss=sp.tol_gauss, cap=sp.support_cap))
OUT["rss_before_none_mb"] = rss()
CORE._VERDICTS.clear()
v3 = tm("evaluate_wrap_cvNone_incl_core", lambda: CMP.evaluate_wrap(qc, core, target, None, tol_err=sp.tol_err, tol_gauss=sp.tol_gauss, cap=sp.support_cap))
def vd(v):
    return {k: (float(x) if isinstance(x, float) else x) for k, x in vars(v).items() if isinstance(x, (int, float, str, bool, type(None)))}
OUT["verdict"] = vd(v); OUT["verdict_none"] = vd(v3)
finish("compose", tm.T, OUT)
