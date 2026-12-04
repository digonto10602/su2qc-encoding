"""Independent exact 2-norm of the partial direct-check error matrix E (chunks 0 and 7) by dense Gram eigendecomposition; compare with the script's reported error/Schur/Frobenius."""
import sys, json, pathlib, importlib.util, numpy as np, scipy.sparse as sp
R = pathlib.Path("/home/digimonk/Projects/su2qc-encoding"); sys.path.insert(0, str(R/"src"))
spec = importlib.util.spec_from_file_location("m17dc", R/"scripts/m17_direct_check.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
C = R/"scratch/tester-m17clone"
rec = json.load(open(C/"results/j1/kslink/compressed_direct_check_partial.json"))
from su2plaq.j1.kswrap import registry
from su2plaq.j1.spinnet import SpinNetJ1
enc = registry.get("kslink_j1"); codes = np.asarray(enc.inner_codes(), dtype=np.int64)
ref = m.Reference(enc.inner_target("step", alpha=0.37, beta=0.61), SpinNetJ1().inner_labels())
order = np.argsort(codes); sc = codes[order]
parts = []
for ch in rec["chunks"]:
    p = next((C/"scratch/m17_direct").glob(f"chunk_{ch['start']//2048:02d}_{ch['key']}.npz"))
    k, c, a, meta = m.load_chunk(p)
    M, leak2 = m.M16._output_matrix(k, c.astype(np.int64), a, order, sc, ch["stop"]-ch["start"], len(codes))
    parts.append((M, ref.columns(np.arange(ch["start"], ch["stop"]))))
ov = sum(complex((Rm.conj().multiply(M)).sum()) for M, Rm in parts); ph = ov/abs(ov)
E = sp.hstack([(M - ph*Rm) for M, Rm in parts]).tocsc()
G = (E.conj().T @ E).toarray()
exact = float(np.sqrt(np.linalg.eigvalsh(G)[-1]))
fro = float(np.sqrt(abs(E).power(2).sum()))
r = rec["result"]
out = {"exact_2norm_dense": exact, "script_error": r["error"], "script_svds": r["error_svds"], "script_schur": r["error_schur"], "script_fro": r["error_frobenius"], "fro_recomputed": fro, "phase_script": r["phase"], "phase_mine": [ph.real, ph.imag]}
print(json.dumps(out, indent=1)); json.dump(out, open(R/"results/tester/m17-results-scripts/dense_norm_check.json", "w"), indent=1)
