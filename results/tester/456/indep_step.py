"""Tester 456: independent check of j_max=1 class factors / U_B / step.  Own targets (electric-basis K from tests/acceptance/m12/_ref.py,
own class split, scipy expm, own product) vs. an own numpy sparse simulator of the circuit gate list.  Deterministic, no seeds.
Run from project root:  tools/run-capped python results/tester/456/indep_step.py"""
import json, subprocess, sys, time, itertools
import numpy as np, scipy.linalg as sl
sys.path.insert(0, "src"); sys.path.insert(0, ".")
from qiskit.circuit.library import RCCXGate
from qiskit.quantum_info import Operator
from su2plaq.exact import spinnet as sn
from su2plaq.j1 import spinnet_circuits as C
from su2plaq.j1.spinnet import SpinNetJ1
from tests.acceptance.m12 import _ref

out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip(), "note": "dirty tree: builder 12.7-12.10 uncommitted"}
t0 = time.time()
labels = sn.inner_labels(1.0); n = len(labels); assert n == 650
codes = np.array([_ref.inner_code(l) for l in labels], dtype=np.int64)
enc = SpinNetJ1(); assert (codes == enc.inner_codes()).all()
Kprod = sn.K_inner(1.0); Kprod = Kprod.toarray() if hasattr(Kprod, "toarray") else np.asarray(Kprod)
KR = _ref.K_reference(labels)["K"]
d, res = _ref.sign_gauge(Kprod, KR)
print("sign gauge residual K_prod vs D K_ref D:", res, "(dim of -1 signs:", int((d < 0).sum()), ")")
out["sign_gauge_residual"] = res
K = d[:, None] * KR * d[None, :]          # independent K in the production sign gauge

# own class split: link spins of the two labels of a pair
J4 = np.array([l[0][:4] for l in labels])
def pair_class(i, j):
    s = []
    for l in range(4):
        a, b = sorted((J4[i, l], J4[j, l]))
        if (a, b) == (0.0, 0.5): s.append(0)
        elif (a, b) == (0.5, 1.0): s.append(1)
        else: return None
    return tuple(s)
Hc = {s: np.zeros((n, n)) for s in itertools.product((0, 1), repeat=4)}
nz = np.argwhere(np.abs(K) > 1e-12); unclassified = 0
for i, j in nz:
    s = pair_class(i, j)
    if s is None: unclassified += 1
    else: Hc[s][i, j] = K[i, j]
out["unclassified_nonzero_entries"] = unclassified
out["sum_class_minus_K"] = float(np.abs(sum(Hc.values()) - K).max())
print("unclassified", unclassified, "sum(H_s)-K", out["sum_class_minus_K"])
ORDER = sorted(Hc, key=lambda s: s[0] + 2 * s[1] + 4 * s[2] + 8 * s[3])
EL = _ref.electric_diagonal(labels)
def UE(a): return np.diag(np.exp(-1j * a * EL))
def Ucl(s, b): return sl.expm(-1j * b * Hc[s])
def UB(b, order=ORDER):
    U = np.eye(n, dtype=complex)
    for s in order: U = Ucl(s, b) @ U
    return U
def UBexact(b): return sl.expm(-1j * b * K)

# ----- own simulator ------------------------------------------------------------------------------------------------
mono = {}
M = Operator(RCCXGate()).data      # little-endian: index = c1 + 2 c2 + 4 t
assert (np.abs(M) > 1e-12).sum() == 8
rc_new = np.zeros(8, int); rc_ph = np.zeros(8, complex)
for col in range(8):
    row = int(np.argmax(np.abs(M[:, col]))); rc_new[col] = row; rc_ph[col] = M[row, col]
def simulate(qc, inputs):
    nq = qc.num_qubits
    idx = {q: i for i, q in enumerate(qc.qubits)}
    inp = np.arange(len(inputs), dtype=np.int64); key = np.asarray(inputs, dtype=np.int64).copy(); amp = np.ones(len(inputs), complex)
    gph = qc.global_phase; discarded = 0.0; maxsize = 0
    bit = lambda k, q: (k >> q) & 1
    for inst in qc.data:
        nm = inst.operation.name; qs = [idx[q] for q in inst.qubits]; p = [float(x) for x in inst.operation.params]
        if nm == "x": key ^= (1 << qs[0])
        elif nm == "cx": key ^= bit(key, qs[0]) << qs[1]
        elif nm == "ccx": key ^= (bit(key, qs[0]) & bit(key, qs[1])) << qs[2]
        elif nm == "rccx":
            loc = bit(key, qs[0]) | bit(key, qs[1]) << 1 | bit(key, qs[2]) << 2
            nl = rc_new[loc]; amp = amp * rc_ph[loc]
            for t, q in enumerate(qs): key = (key & ~(1 << q)) | (((nl >> t) & 1).astype(np.int64) << q)
        elif nm == "p": amp = amp * np.where(bit(key, qs[0]) == 1, np.exp(1j * p[0]), 1.0)
        elif nm == "rz": amp = amp * np.where(bit(key, qs[0]) == 1, np.exp(0.5j * p[0]), np.exp(-0.5j * p[0]))
        elif nm == "h":
            q = qs[0]; s = np.where(bit(key, q) == 1, -1.0, 1.0)
            inp = np.concatenate([inp, inp]); key = np.concatenate([key, key ^ (1 << q)]); amp = np.concatenate([amp * s / np.sqrt(2), amp / np.sqrt(2)])
            comb = (inp << 50) | key
            order = np.argsort(comb, kind="stable"); comb, inp, key, amp = comb[order], inp[order], key[order], amp[order]
            first = np.concatenate([[True], comb[1:] != comb[:-1]]); st = np.flatnonzero(first)
            amp = np.add.reduceat(amp, st); inp = inp[st]; key = key[st]
            keep = np.abs(amp) > 1e-14
            discarded += float(np.sum(np.abs(amp[~keep]) ** 2)); inp, key, amp = inp[keep], key[keep], amp[keep]
            maxsize = max(maxsize, len(amp))
        else: raise ValueError(nm)
    return inp, key, amp * np.exp(1j * gph), discarded, maxsize
def matrix(qc):
    nd = 16
    inp, key, amp, disc, ms = simulate(qc, codes)
    srt = np.argsort(codes); pos = np.searchsorted(codes[srt], key & 0xFFFF); pos = np.minimum(pos, n - 1)
    row = srt[pos]; inlab = ((key >> 16) == 0) & (codes[row] == (key & 0xFFFF))      # no outer/ancilla bits set, valid label
    Mx = np.zeros((n, n), complex); np.add.at(Mx, (row[inlab], inp[inlab]), amp[inlab])
    leak = float(np.sqrt(np.sum(np.abs(amp[~inlab]) ** 2))) if (~inlab).any() else 0.0
    return Mx, leak, disc, ms
def dist(A, B):
    ph = np.trace(B.conj().T @ A); ph = ph / abs(ph)
    return float(np.linalg.norm(A - ph * B, 2))
res = {}
# B1: each class at beta = 0.61
b = 0.61
for k, s in enumerate(ORDER):
    qc = C.build_class(s, b); Mx, leak, disc, ms = matrix(qc)
    res[f"class_{k}"] = {"sigma": s, "err_vs_expm": dist(Mx, Ucl(s, b)), "leak": leak, "discarded_norm2": disc, "maxsize": ms}
    print("class", k, s, res[f"class_{k}"]["err_vs_expm"], leak, flush=True)
out["classes_beta0.61"] = res
# step, three pairs
split_ref = {0.61: 0.6748, 0.23: 0.1045, 1.0: 1.4653}
stepres = {}
for a, b in ((0.37, 0.61), (0.91, 0.23), (1.70, 1.00)):
    qc = C.build_step(a, b); Mx, leak, disc, ms = matrix(qc)
    T = UB(b) @ UE(a)
    r = {"err_vs_product_target": dist(Mx, T), "leak": leak, "discarded_norm2": disc, "maxsize": ms}
    r["split_error_UB_vs_exact"] = dist(UB(b), UBexact(b))       # phase-free? compute raw too
    r["split_error_raw"] = float(np.linalg.norm(UB(b) - UBexact(b), 2))
    r["split_expected_plan"] = split_ref[b]
    # negative controls on circuit matrix (no phase freedom beyond global)
    r["neg_beta+1e-6"] = {"circuit_vs_shifted_target": dist(Mx, UB(b + 1e-6) @ UE(a)), "predicted_size_target_shift": dist(UB(b + 1e-6) @ UE(a), T)}
    r["neg_reversed_class_order"] = {"circuit_vs_reversed_target": dist(Mx, UB(b, ORDER[::-1]) @ UE(a))}
    r["neg_swapped_UEUB"] = {"circuit_vs_UE_UB": dist(Mx, UE(a) @ UB(b))}
    r["neg_exact_exponential_target"] = {"circuit_vs_UBexact_UE": dist(Mx, UBexact(b) @ UE(a))}
    stepres[f"{a},{b}"] = r
    print((a, b), {k: v for k, v in r.items() if not isinstance(v, dict)}, r["neg_beta+1e-6"], r["neg_reversed_class_order"], r["neg_swapped_UEUB"], flush=True)
out["step"] = stepres
out["wall_s"] = time.time() - t0
json.dump(out, open("results/tester/456/indep_step.json", "w"), indent=1, default=float)
