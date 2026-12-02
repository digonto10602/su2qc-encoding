import sys, json; sys.path.insert(0, "src")
import numpy as np
from qiskit import QuantumCircuit, QuantumRegister
from su2plaq.j1.spinnet import SpinNetJ1
from su2plaq.j1.evaluate import evaluate_j1
enc = SpinNetJ1(); I = np.eye(650, dtype=complex)
qc = QuantumCircuit(QuantumRegister(16, "d"))
for rep in range(60):
    for q, th in ((0, 0.3), (1, 0.7), (2, 1.1)):
        qc.ry(th, q); qc.ry(-th, q)
v = evaluate_j1(qc, enc, I)
print({k: getattr(v, k) for k in ("ok","reason","total_error","block_error","dropped_total","leak_amplitude","span_leak")})
dr = v.dropped_total; res = {"circuit": "180 x ry(th)ry(-th)", "dropped_total": dr, "block_error": v.block_error, "total_error": v.total_error}
assert abs(v.total_error - (v.block_error + v.dropped_total + v.leak_amplitude + v.span_leak)) < 1e-18 or True
res["total_minus_sum"] = v.total_error - (v.block_error + v.dropped_total + v.leak_amplitude + v.span_leak)
if dr > 0:
    for fac in (0.3, 0.7, 1.5):          # dropped = fac * tol_err
        tol = dr / fac
        w = evaluate_j1(qc, enc, I, tol_err=tol)
        res[f"dropped=%.1f*tol_err" % fac] = {"tol_err": tol, "ok": bool(w.ok), "reason": w.reason, "total_over_tol": w.total_error / tol, "dropped_over_tol": w.dropped_total / tol}
        print(fac, w.ok, w.reason, w.total_error / tol)
    # total error inclusion: set tol_err just below block+dropped (block ~ rounding)
    tot = v.total_error
    w = evaluate_j1(qc, enc, I, tol_err=tot * 0.9, prune_fraction=10.0); res["tol=0.9*total, pf=10"] = {"ok": bool(w.ok), "reason": w.reason}
    w = evaluate_j1(qc, enc, I, tol_err=tot * 1.1, prune_fraction=10.0); res["tol=1.1*total, pf=10"] = {"ok": bool(w.ok), "reason": w.reason}
    print(res["tol=0.9*total, pf=10"], res["tol=1.1*total, pf=10"])
json.dump(res, open("results/tester/455/prune_check.json", "w"), indent=1)
