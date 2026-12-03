import sys, json, time
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding"); sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding/src")
from su2plaq.j1 import kslink_circuits as kc, metrics as m
from su2plaq.metrics.logical import logical_metrics
t = time.time()
st = kc.build_step(0.37, 0.61)
lm = logical_metrics(st)
tc = m.t_count(st, 1e-6)
T = kc.basis_change(); lt = logical_metrics(T)
out = dict(step_nominal=dict(lm={k: lm[k] for k in ("cx", "n_rot", "t_fixed", "depth") if k in lm}, qubits=st.num_qubits,
           t_total=tc["t_total"], t_fixed=tc["t_fixed"], n_rot=tc["n_rot"]), T=dict(cx=lt["cx"], n_rot=lt["n_rot"], t_fixed=lt["t_fixed"], qubits=T.num_qubits))
print(out, flush=True)
r = m.t_bar(kc.build_step, 1e-6)
out["t_bar"] = dict(mean=r["mean"], sem=r["sem"], n=len(r["values"]), min=min(r["values"]), max=max(r["values"]), values=r["values"])
out["secs"] = time.time() - t
print({k: v for k, v in out["t_bar"].items() if k != "values"}, flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1)
