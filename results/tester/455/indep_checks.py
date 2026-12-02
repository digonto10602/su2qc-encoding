"""Tester 455: independent checks for M12 steps 12.0-12.6.  Seeds: none needed (deterministic).  Run from project root."""
import itertools, json, subprocess, sys, time
from fractions import Fraction as F
from collections import Counter
import numpy as np
sys.path.insert(0, "src"); sys.path.insert(0, ".")
out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip(), "checks": {}}

# ---------- (A) counts by an independent route: own triangle rule, own enumeration ----------
def spins(jmax): return [F(k, 2) for k in range(int(2 * jmax) + 1)]
def Js(a, b): # allowed coupled spins J in |a-b|..a+b
    j = abs(a - b); r = []
    while j <= a + b: r.append(j); j += 1
    return r
def count_phys(jmax):
    S = spins(jmax)
    # explicit enumeration over (b,r,t,l,o0..o7) with corner structure: corner c couples inner links (l_{c-1}, l_c) and outer (o_{2c},o_{2c+1})
    # corner c: J in Js(inner pair) intersect Js(outer pair). Enumerate by transfer: weight[a][b] = sum over outer pairs of #common J
    M = [[sum(len(set(Js(a, b)) & set(Js(x, y))) for x in S for y in S) for b in S] for a in S]
    n = len(S)
    tot = sum(M[a][b] * M[b][c] * M[c][d] * M[d][a] for a in range(n) for b in range(n) for c in range(n) for d in range(n))
    return tot
def count_phys_bruteforce_half():
    S = spins(0.5); tot = 0
    for inner in itertools.product(S, repeat=4):
        for outer in itertools.product(S, repeat=8):
            w = 1
            for c in range(4):
                a, b = inner[(c - 1) % 4], inner[c]
                w *= len(set(Js(a, b)) & set(Js(outer[2 * c], outer[2 * c + 1])))
                if w == 0: break
            tot += w
    return tot
def count_closed(jmax):
    S = spins(jmax); tot = 0
    for inner in itertools.product(S, repeat=4):
        w = 1
        for c in range(4):
            a, b = inner[(c - 1) % 4], inner[c]
            w *= len(set(Js(a, b)) & {F(0)})
        tot += w
    return tot
def inner_labels_count(jmax):
    S = spins(jmax); tot = 0; Ecount = Counter()
    for inner in itertools.product(S, repeat=4):
        w = 1
        for c in range(4):
            a, b = inner[(c - 1) % 4], inner[c]
            # J must be a coupled spin of the inner pair AND reachable by two outer links <= jmax : J <= 2 jmax
            w *= len([J for J in Js(a, b) if J <= 2 * jmax])
        tot += w; Ecount[float(sum(j * (j + 1) for j in inner))] += w
    return tot, Ecount
res = {"phys_jmax1": count_phys(1), "phys_jmax1/2": count_phys(F(1, 2)), "phys_half_bruteforce": count_phys_bruteforce_half(),
       "closed_1": count_closed(1), "closed_1/2": count_closed(F(1, 2)), }
n_in, Ecnt = inner_labels_count(1)
res["inner_labels_1"] = n_in; res["inner_labels_1/2"] = inner_labels_count(F(1, 2))[0]
out["checks"]["counts"] = res
print(res)
assert res["phys_jmax1"] == 65250 and res["phys_jmax1/2"] == 433 == res["phys_half_bruteforce"]
assert res["closed_1"] == 3 and n_in == 650

# ---------- closed sector spectrum by character algebra (no su2plaq): chi_{1/2} * chi_j = chi_{j-1/2} + chi_{j+1/2}, truncated ----------
H = np.zeros((3, 3)); 
for j in range(3):          # states j = 0, 1/2, 1 ; index = 2j
    for dj in (-1, +1):
        k = j + dj
        if 0 <= k < 3: H[k, j] += -1.0          # -(Tr U + h.c.) = -2 chi_{1/2}... with real chi: Tr U + h.c. = 2 chi_{1/2}? -> see below
# Tr U_P in SU(2) fundamental is real (= chi_{1/2}); h.c. doubles it
HB = 2 * H
ev = np.sort(np.linalg.eigvalsh(HB))
out["checks"]["closed_HB_spectrum_character_algebra"] = ev.tolist()
print("closed H_B spectrum (own):", ev, " expected 0, +-2sqrt2 =", 2 * np.sqrt(2))
# production K_inner closed sector
from su2plaq.exact import spinnet as sn
labels = sn.inner_labels(1.0); K = sn.K_inner(1.0)
closed = [i for i, (js, Jc) in enumerate(labels) if len(set(js)) == 1 and all(J == 0 for J in Jc)]
closed = [i for i, (js, Jc) in enumerate(labels) if len(set(js)) == 1 and all(abs(J - js[0]) < 1e-12 or True for J in Jc)]
print("n labels with all four inner links equal:", len(closed))
# closed-sector = outer all 0 -> J_c = 0? NO: J_c are corner spins; outer spins 0 -> J_c = 0 for all c and inner links equal pairwise
closed = [i for i, (js, Jc) in enumerate(labels) if all(J == 0 for J in Jc)]
Kc = K[np.ix_(closed, closed)]; evK = np.sort(np.linalg.eigvalsh(Kc))
out["checks"]["closed_K_inner_spectrum_production"] = {"n": len(closed), "eig": evK.tolist()}
print("production K_inner on J_c==0 labels:", len(closed), evK)
# histogram of E
E_prod = Counter(); 
for js, Jc in labels: E_prod[float(sum(j * (j + 1) for j in js))] += 1
assert E_prod == Ecnt, (E_prod, Ecnt)
out["checks"]["E_histogram_matches_independent_enumeration"] = {str(k): v for k, v in sorted(Ecnt.items())}

# ---------- (B) evaluate_j1 rejection with predicted size ----------
from qiskit import QuantumCircuit, QuantumRegister
from qiskit.quantum_info import Statevector
from su2plaq.j1.spinnet import SpinNetJ1
from su2plaq.j1.evaluate import evaluate_j1, PRUNE_FRACTION_J1
from su2plaq.j1.exact import inner_target
from su2plaq.j1.spinnet_circuits import build_UE
enc = SpinNetJ1()
E = np.array([sum(j * (j + 1) for j in js) for js, _ in labels])
codes = enc.inner_codes()
def pred_err(theta):    # theta_i = circuit phase relative to target; best global phase from the trace
    z = np.exp(1j * theta); phi = z.sum() / abs(z.sum()); return float(np.abs(z - phi).max())
def bit(code, k): return (code >> k) & 1
alpha = 0.37; Vt = inner_target("UE", alpha=alpha)
cases = {}
def circ(c34, c54, only=None):
    qc = QuantumCircuit(QuantumRegister(16, "d"))
    for l in range(4):
        qc.p(c34, l); qc.p(c54, 8 + l)
    return qc
def link_phase_theta(qc_params):
    c34, c54 = qc_params   # angles of the p gates on d[l] and d[8+l]
    ph = np.zeros(len(codes))
    for i, c in enumerate(codes):
        ph[i] = sum(c34 * bit(c, l) + c54 * bit(c, 8 + l) for l in range(4))
    return ph
ref_ph = link_phase_theta((-0.75 * alpha, -1.25 * alpha))
for name, params in {"nominal": (-0.75 * alpha, -1.25 * alpha),
                     "alpha+1e-6": (-0.75 * (alpha + 1e-6), -1.25 * (alpha + 1e-6)),
                     "alpha+1e-8": (-0.75 * (alpha + 1e-8), -1.25 * (alpha + 1e-8)),
                     "sign_flip": (+0.75 * alpha, +1.25 * alpha),
                     "j1_phase_wrong(2->1.5 total)": (-0.75 * alpha, -0.75 * alpha),
                     "coeffs_swapped": (-1.25 * alpha, -0.75 * alpha)}.items():
    qc = circ(*params); th = link_phase_theta(params) - ref_ph
    pe = pred_err(th)
    v = evaluate_j1(qc, enc, Vt)
    cases[name] = {"predicted_block_error": pe, "got_block_error": v.block_error, "total_error": v.total_error, "ok": bool(v.ok), "reason": v.reason}
    print(f"{name:32s} pred {pe:.6e}  got {v.block_error:.6e}  ok={v.ok} reason={v.reason}")
out["checks"]["evaluate_j1_rejections"] = cases
# single p(1e-6) on d[0]
qc = QuantumCircuit(QuantumRegister(16, "d")); qc.p(1e-6, 0)
th = np.array([1e-6 * bit(c, 0) for c in codes]); v = evaluate_j1(qc, enc, np.eye(650, dtype=complex))
out["checks"]["evaluate_j1_rejections"]["p(1e-6)_on_d0_vs_identity"] = {"predicted": pred_err(th), "got": v.block_error, "ok": bool(v.ok)}
print("p(1e-6) d0: pred", pred_err(th), "got", v.block_error, v.ok)

# ---------- (C) build_UE phases: Statevector, own codec from plan 3.3 ----------
qcE = build_UE(alpha)
gates = [(i.operation.name, [qcE.find_bit(q).index for q in i.qubits], float(i.operation.params[0])) for i in qcE.data]
out["checks"]["build_UE_gates"] = gates
ratios = {}
for jl, (b34, b54) in {"0": (0, 0), "1/2": (1, 0), "1": (1, 1)}.items():
    # one link (link 0): bit d[0]=b34, d[8]=b54 ; phase of |code>
    code = b34 | (b54 << 8)
    sv = Statevector.from_int(code, 2 ** 16).evolve(qcE)
    ph = np.angle(sv.data[code]); ratios[jl] = (-ph / alpha) % (2 * np.pi / alpha) if False else float(-ph / alpha)
print("phase/alpha for link j=0,1/2,1:", ratios, "expected 0, 0.75, 2")
out["checks"]["build_UE_phase_over_alpha_single_link"] = ratios
# all 650 inner codes
maxdev = 0
rng = np.random.default_rng(20261104)
for i in rng.choice(650, 60, replace=False):
    c = int(codes[i]); sv = Statevector.from_int(c, 2 ** 16).evolve(qcE)
    maxdev = max(maxdev, abs(sv.data[c] - np.exp(-1j * alpha * E[i])), abs(abs(sv.data[c]) - 1))
out["checks"]["build_UE_vs_exp(-i alpha E)_60_random_inner_codes_maxdev"] = float(maxdev); print("UE maxdev", maxdev)
# j in each link slot, all four links, j=1: 2*4*alpha=8
for l in range(4):
    code = (1 << l) | (1 << (8 + l)); sv = Statevector.from_int(code, 2 ** 16).evolve(qcE)
    assert abs(-np.angle(sv.data[code]) / alpha - 2) < 1e-9, l

# ---------- (D) pruning cap vs judged error ----------
out["checks"]["PRUNE_FRACTION_J1"] = PRUNE_FRACTION_J1
# (1) verdict for the UE circuit: components of error
v = evaluate_j1(build_UE(alpha), enc, Vt)
out["checks"]["UE_verdict_terms"] = {k: getattr(v, k) for k in ("ok", "reason", "total_error", "block_error", "dropped_total", "leak_amplitude", "span_leak", "gauss_residual")}
# (2) cap fires: lower prune_fraction below the actual dropped bound
# build a circuit with real branching: H on d[0] and H again (cancels exactly to rounding -> pruned)
qc = QuantumCircuit(QuantumRegister(16, "d"))
for _ in range(40): qc.h(0); qc.h(0)
v2 = evaluate_j1(qc, enc, np.eye(650, dtype=complex))
out["checks"]["H_pairs_verdict"] = {k: getattr(v2, k) for k in ("ok", "reason", "total_error", "block_error", "dropped_total", "leak_amplitude", "span_leak")}
print("HH x40:", out["checks"]["H_pairs_verdict"])
vq = evaluate_j1(qc, enc, np.eye(650, dtype=complex), prune_fraction=1e-30)
out["checks"]["H_pairs_with_prune_fraction_1e-30"] = {"ok": bool(vq.ok), "reason": vq.reason, "dropped_total": vq.dropped_total}
print("with pf=1e-30:", vq.ok, vq.reason, vq.dropped_total)
json.dump(out, open("results/tester/455/indep_checks.json", "w"), indent=1, default=str)
