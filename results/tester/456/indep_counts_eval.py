"""Tester 456: own recount of CX / rotations / T_fixed from the gate list, own pygridsynth T(1e-6), T-bar spot check, physical verdict
with the outer register, evaluator negative controls with OWN targets (scipy expm).  Deterministic, no seeds.  Run from project root."""
import json, subprocess, sys, time, re, itertools
from collections import Counter
import numpy as np, scipy.linalg as sl
sys.path.insert(0, "src"); sys.path.insert(0, ".")
from su2plaq.exact import spinnet as sn
from su2plaq.j1 import spinnet_circuits as C
from su2plaq.j1.spinnet import SpinNetJ1
from su2plaq.j1.evaluate import evaluate_j1
from su2plaq.compress.robust import ANGLE_SET
from pygridsynth.gridsynth import gridsynth_gates
from tests.acceptance.m12 import _ref
out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip(), "note": "dirty tree"}

def recount(qc):
    names = Counter(i.operation.name for i in qc.data)
    cx = names["cx"] + 6 * names["ccx"] + 3 * names["rccx"]
    tfix = 7 * names["ccx"] + 4 * names["rccx"] + names["t"] + names["tdg"]
    rots = [float(i.operation.params[0]) for i in qc.data if i.operation.name in ("rz", "p")]
    generic = [a for a in rots if abs(((a / (np.pi / 4)) + 0.5) % 1.0 - 0.5) > 1e-9 / 1]   # not a multiple of pi/4
    tfix += sum(1 for a in rots if a not in generic and int(round(a / (np.pi / 4))) % 2 != 0)
    return dict(names=dict(names), cx=cx, n_rot=len(generic), t_fixed=tfix, rots=generic)
_cache = {}
def tsyn(theta, eps):
    k = (round(theta, 15), eps)
    if k not in _cache:
        import mpmath; w = gridsynth_gates(theta=mpmath.mpf(repr(float(theta))), epsilon=mpmath.mpf(repr(eps))); _cache[k] = str(w).count("T")
    return _cache[k]
def T_total(qc, eps=1e-6):
    r = recount(qc); return r["t_fixed"] + sum(tsyn(a, eps) for a in r["rots"]), r
t0 = time.time()
qc = C.build_step(0.37, 0.61)
Tn, r = T_total(qc)
out["recount_nominal"] = {k: v for k, v in r.items() if k != "rots"}; out["recount_nominal"]["T_1e-6"] = Tn
print("gate names", r["names"]); print("CX", r["cx"], "n_rot", r["n_rot"], "T_fixed", r["t_fixed"], "T(1e-6)", Tn, flush=True)
# wall-clock aside: first 3 rotations words check pygridsynth api returns T-words
# T-bar spot checks: first 4 + last pair of ANGLE_SET
res = json.load(open("results/j1/spinnet/step.json"))["metrics"]["t_bar"]
spot = {}
for i in (0, 1, 7, 13, 19):
    a, b = ANGLE_SET[i]; Ti, _ = T_total(C.build_step(a, b))
    spot[i] = {"pair": [a, b], "own": Ti, "file": res["values"][i]}; print("Tbar spot", i, spot[i], flush=True)
out["tbar_spot"] = spot
out["tbar_file_mean"] = res["mean"]; out["tbar_file_values"] = res["values"]
# full T-bar own, all 20 (cached synthesis per angle): do it
vals = [T_total(C.build_step(a, b))[0] for a, b in ANGLE_SET]
out["tbar_own_values"] = vals; out["tbar_own_mean"] = float(np.mean(vals)); out["tbar_own_sem"] = float(np.std(vals, ddof=1) / np.sqrt(20))
print("T-bar own", out["tbar_own_mean"], out["tbar_own_sem"], "file", res["mean"], "values equal:", vals == res["values"], flush=True)
# ---- own targets
labels = sn.inner_labels(1.0); n = 650
KR = _ref.K_reference(labels)["K"]; Kp = sn.K_inner(1.0); Kp = Kp.toarray() if hasattr(Kp, "toarray") else np.asarray(Kp)
d, _ = _ref.sign_gauge(Kp, KR); K = d[:, None] * KR * d[None, :]
J4 = np.array([l[0][:4] for l in labels])
def pcls(i, j):
    s = []
    for l in range(4):
        a, b = sorted((J4[i, l], J4[j, l])); s.append(0 if (a, b) == (0.0, 0.5) else 1)
    return tuple(s)
Hc = {s: np.zeros((n, n)) for s in itertools.product((0, 1), repeat=4)}
for i, j in np.argwhere(np.abs(K) > 1e-12): Hc[pcls(i, j)][i, j] = K[i, j]
ORDER = sorted(Hc, key=lambda s: s[0] + 2 * s[1] + 4 * s[2] + 8 * s[3])
EL = _ref.electric_diagonal(labels)
UE = lambda a: np.diag(np.exp(-1j * a * EL))
def UB(b, order=ORDER):
    U = np.eye(n, dtype=complex)
    for s in order: U = sl.expm(-1j * b * Hc[s]) @ U
    return U
enc = SpinNetJ1(); a, b = 0.37, 0.61
def row(v): return {k: getattr(v, k) for k in ("ok", "reason", "total_error", "block_error", "dropped_total", "leak_amplitude", "span_leak", "gauss_residual", "dirty_ancilla", "method", "n_inputs", "certified")}
ev = {}
v = evaluate_j1(C.build_step(a, b), enc, UB(b) @ UE(a)); ev["inner_span_own_target"] = row(v); print("own target, inner_span:", row(v), flush=True)
v = evaluate_j1(C.build_step(a, b, with_outer=True), enc, UB(b) @ UE(a), method="physical"); ev["physical_outer_register_own_target"] = row(v); print("physical:", row(v), v.seconds, flush=True)
v0 = evaluate_j1(C.build_step(a, b, with_outer=True), enc, enc.inner_target("step", alpha=a, beta=b), method="physical"); ev["physical_outer_register_production_target"] = row(v0); print("physical, production target:", row(v0), flush=True)
for name, tg in {"beta+1e-6": UB(b + 1e-6) @ UE(a), "reversed_class_order": UB(b, ORDER[::-1]) @ UE(a), "swapped_UE_UB": UE(a) @ UB(b),
                 "exact_exponential_UB": sl.expm(-1j * b * K) @ UE(a), "alpha+1e-6": UB(b) @ UE(a + 1e-6)}.items():
    v = evaluate_j1(C.build_step(a, b), enc, tg); ev["neg_" + name] = row(v); print("neg", name, row(v), flush=True)
out["evaluator"] = ev; out["wall_s"] = time.time() - t0
json.dump(out, open("results/tester/456/indep_counts_eval.json", "w"), indent=1, default=float)
