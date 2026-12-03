"""Own dict-based sparse simulator (no use of su2plaq.evaluate.sparse_sim for the amplitudes), cross-checked against it."""
import sys, json, time, numpy as np
from multiprocessing import Pool
from qiskit.quantum_info import Operator
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding"); sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding/src")
from su2plaq.j1 import kslink_circuits as kc
from tests.acceptance.m16 import _ref as R16

_cache = {}
def gate_nz(op):
    key = (op.name, tuple(float(x) for x in op.params))
    if key not in _cache:
        u = Operator(op).data
        _cache[key] = [[(o, u[o, s]) for o in range(u.shape[0]) if abs(u[o, s]) > 1e-15] for s in range(u.shape[1])]
    return _cache[key]

def compile_circ(qc):
    prog = []
    for inst in qc.data:
        qs = [qc.find_bit(q).index for q in inst.qubits]
        prog.append((qs, gate_nz(inst.operation)))
    return prog, np.exp(1j * float(qc.global_phase))

def run_one(args):
    prog, gph, code = args
    st = {code: gph}
    for qs, nz in prog:
        new = {}
        for k, a in st.items():
            s = 0
            for i, q in enumerate(qs): s |= ((k >> q) & 1) << i
            base = k
            for q in qs: base &= ~(1 << q)
            for o, c in nz[s]:
                kk = base
                for i, q in enumerate(qs): kk |= ((o >> i) & 1) << q
                new[kk] = new.get(kk, 0) + c * a
        st = {k: a for k, a in new.items() if abs(a) > 1e-14}
    return st

def main():
    which, n, seed, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    qc = kc.basis_change() if which == "T" else kc.build_step(0.37, 0.61)
    prog, gph = compile_circ(qc)
    rng = np.random.default_rng(seed)
    keys = np.sort(rng.choice(38416, size=n, replace=False))
    codes = R16.inner_codes()[keys]
    t = time.time()
    with Pool(min(4, n)) as p:
        sts = p.map(run_one, [(prog, gph, int(c)) for c in codes])
    print("own sim done", round(time.time() - t, 1), flush=True)
    from su2plaq.evaluate import sparse_sim as ss
    b = ss.run_batch(qc, codes.astype(np.int64))
    worst = 0.0
    for i, st in enumerate(sts):
        ref = {int(k): a for k, a in zip(b.keys[b.cols == i], b.amps[b.cols == i])}
        ks = set(ref) | set(st)
        worst = max(worst, float(np.sqrt(sum(abs(st.get(k, 0) - ref.get(k, 0)) ** 2 for k in ks))))
    res = dict(circuit=which, n=n, seed=seed, own_vs_sparse_sim_max_col_diff=worst, secs=time.time() - t,
               gates=len(prog), max_support=max(len(s) for s in sts))
    if which == "step":
        cs = R16.inner_codes(); inv = {int(c): k for k, c in enumerate(cs)}
        E = R16.reference_columns("step", keys, alpha=0.37, beta=0.61)
        errs, leak = [], 0.0
        for i, st in enumerate(sts):
            col = np.zeros(38416, dtype=complex)
            for k, a in st.items():
                if k in inv: col[inv[k]] += a
                else: leak += abs(a) ** 2
            errs.append(float(np.linalg.norm(col - E[:, i])))
        res.update(own_sim_vs_electric_expm_max_col_err=max(errs), leak=float(np.sqrt(leak)))
    print(res, flush=True)
    json.dump(res, open(out, "w"), indent=1)
main()
