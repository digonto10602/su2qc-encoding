"""Negative controls for evaluate_kslink (reports/tests/466).  No source is edited: kslink_circuits.basis_change_ops is
monkeypatched in-process only for the controls that need a consistent wrong T."""
import sys, json, time, math
import numpy as np
from qiskit import QuantumCircuit
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding")
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding/src")
from su2plaq.j1 import kslink_circuits as kc, kslink_evaluate as ke, spinnet_circuits as sc
from su2plaq.j1.exact import inner_target
from su2plaq.evaluate import sparse_sim as ss
from tests.acceptance.m12 import _ref as R12
from tests.acceptance.m16 import _ref as R16
from tests.acceptance.m16 import _util as U

out = sys.argv[1]
res = {}
sigma = R12.CLASS_ORDER[0]
BETA, ALPHA = 0.61, 0.37
Vc = inner_target("class", beta=BETA, sigma=sigma)
Vs = inner_target("step", alpha=ALPHA, beta=BETA)
orig_ops = kc.basis_change_ops
nT = len(kc.basis_change().data)

def verdict(name, qc, V):
    t = time.time()
    try:
        v = ke.evaluate_kslink(qc, V)
        r = dict(raised=False, ok=bool(v.ok), reason=v.reason, total_error=v.total_error, basis_error=v.basis_error,
                 core_error=v.core_error, method=v.method)
    except ValueError as e:
        r = dict(raised=True, error_type="ValueError", msg=str(e)[:120])
    r["secs"] = round(time.time() - t, 1)
    res[name] = r
    print(name, r, flush=True)

def sim_error(qc, V_kind, keys):
    """direct: max column error of simulated qc vs electric reference (expm_multiply), best common phase"""
    M, leak = U.columns(qc, keys)
    Eref = R16.reference_columns(V_kind, keys, alpha=ALPHA, beta=BETA, sigma=sigma)
    return U.phase_error(M, Eref), leak

keys = U.sample_keys(7, 12)

# baseline (must pass)
good = kc.wrap_core(sc.build_class(sigma, BETA))
verdict("baseline_class0", good, Vc)

# N1: one CG sign flipped (z on k_L wire of link b after T), consistent T' / T'^dagger
def flipped(inverse=False):
    ops = orig_ops(False) + [("z", 1)]
    return ke.kc.inverse_ops(ops) if inverse else ops
kc.basis_change_ops = flipped
ke._default_basis_error.cache_clear()
qc_flip = kc.wrap_core(sc.build_class(sigma, BETA))
verdict("N1_CG_sign_flip_consistent_Tprime", qc_flip, Vc)
res["N1_direct_sim_phase_error"] = sim_error(qc_flip, "class", keys)[0]
# N1b: raw basis_change_error of T' vs the (unpatched) table
res["N1b_basis_change_error_Tprime"] = ke.basis_change_error(kc.basis_change())["error"]
print("N1b", res["N1b_basis_change_error_Tprime"], flush=True)

# N1c: a wrong angle in T of size delta (consistent T'/T'^dagger): detection threshold
rz_idx = [i for i, op in enumerate(orig_ops(False)) if op[0] == "rz"]
print("rz positions", rz_idx[:8], len(rz_idx))
for delta in (1e-6, 1e-8, 1e-10):
    def pert(inverse=False, delta=delta):
        ops = list(orig_ops(False)); op = ops[rz_idx[0]]; ops[rz_idx[0]] = ("rz", op[1] + delta, op[2])
        return ke.kc.inverse_ops(ops) if inverse else ops
    kc.basis_change_ops = pert
    ke._default_basis_error.cache_clear()
    verdict(f"N1c_rz_angle_plus_{delta:g}", kc.wrap_core(sc.build_class(sigma, BETA)), Vc)

kc.basis_change_ops = orig_ops
ke._default_basis_error.cache_clear()

# N2: beta -> -beta in the core
verdict("N2_class_beta_minus", kc.wrap_core(sc.build_class(sigma, -BETA)), Vc)
verdict("N2_step_beta_minus", kc.wrap_core(sc.build_step(ALPHA, -BETA)), Vs)
verdict("N2_step_alpha_minus", kc.wrap_core(sc.build_step(-ALPHA, BETA)), Vs)
verdict("baseline_step", kc.wrap_core(sc.build_step(ALPHA, BETA)), Vs)

# N3: T C T (T^dagger replaced by T)
core = sc.build_class(sigma, BETA)
w = kc.wrap_core(core)
qc3 = QuantumCircuit(*w.qregs)
data = [i for i in range(core.num_qubits)]
for inst in w.data[:nT + (len(w.data) - 2 * nT)]:           # T and C
    qc3.append(inst.operation, inst.qubits)
for inst in w.data[:nT]:                                    # second T (not inverse)
    qc3.append(inst.operation, inst.qubits)
verdict("N3_T_C_T_instead_of_Tdag", qc3, Vc)
res["N3_direct_sim_phase_error"] = sim_error(qc3, "class", keys)[0]
print("N3 sim", res["N3_direct_sim_phase_error"], flush=True)

# N4: gate on an M wire inside the core
for wname, wire in (("kappa0_0", R16.KAPPA_WIRE[0][0]), ("kappa2_1", R16.KAPPA_WIRE[2][1]), ("frame_f0", 24)):
    qc4 = QuantumCircuit(*w.qregs)
    wires, _ = U.frame_wires(w)
    for i, inst in enumerate(w.data):
        if i == nT + 5:
            qc4.z(wires[wire])
        qc4.append(inst.operation, inst.qubits)
    verdict(f"N4_z_on_{wname}_inside_core", qc4, Vc)
    res[f"N4_direct_sim_phase_error_{wname}"] = sim_error(qc4, "class", keys)[0]
    print("N4 sim", wname, res[f"N4_direct_sim_phase_error_{wname}"], flush=True)

# N5: T cut / T missing / an x on scratch inside core / global phase
verdict("N5_global_phase_0.3_added(info)", (lambda q: (setattr(q, "global_phase", q.global_phase + 0.3), q)[1])(kc.wrap_core(sc.build_class(sigma, BETA))), Vc)
json.dump(res, open(out, "w"), indent=1, default=str)
