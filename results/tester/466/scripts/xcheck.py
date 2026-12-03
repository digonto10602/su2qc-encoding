"""Tester independent cross-check (reports/tests/466): whole build_step vs T_ref^T (V (x) 1) T_ref with MY OWN sympy-CG frame,
and vs the electric-basis expm_multiply reference (tests/acceptance/m16/_ref.reference_columns).  Seeded sample of inner codes."""
import sys, json, math, time, itertools
import numpy as np, scipy.sparse as sp
from sympy import Rational
from sympy.physics.wigner import clebsch_gordan as sympy_cg

sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding")
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding/src")
from su2plaq.j1 import kslink_circuits as kc
from su2plaq.j1.exact import inner_target
from su2plaq.exact.spinnet import inner_labels
from su2plaq.evaluate import sparse_sim as ss
from tests.acceptance.m12 import _ref as R12      # only for the electric-link state order and corner geometry (locked convention)
from tests.acceptance.m16 import _ref as R16

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261202
NS = int(sys.argv[2]) if len(sys.argv) > 2 else 240
ALPHA, BETA = 0.37, 0.61
out = sys.argv[3] if len(sys.argv) > 3 else "/tmp/xcheck.json"

D = 14
labels = list(inner_labels(1.0))
lab_index = {(tuple(l[0]), tuple(l[1])): i for i, l in enumerate(labels)}
codes = R16.inner_codes()                        # key -> 24-bit data code (locked codec, independent)
code2key = {int(c): k for k, c in enumerate(codes)}
states = {v: k for k, v in R12.INDEX.items()}    # index -> (j, mL, mR)

def cg(j1, m1, j2, m2, J, M):
    R_ = lambda x: Rational(int(round(2*x)), 2)
    return float(sympy_cg(R_(j1), R_(j2), R_(J), R_(m1), R_(m2), R_(M)))      # sympy order: (j1, j2, J, m1, m2, M)
from functools import lru_cache
cg = lru_cache(maxsize=None)(cg)
def tri(a, b, c): return abs(a-b) <= c+1e-9 and c <= a+b+1e-9 and abs((a+b+c)-round(a+b+c)) < 1e-9

CI = R12.CORNER_INNER        # corner -> ((link, end), (link, end)) in loop order (p, n)

def Tref_column(key):
    """dict {(label_index, (M0..M3)): amp} of T_ref |key> built from my own sympy CG."""
    st = [states[(key // D**l) % D] for l in range(4)]        # (j, mL, mR)
    per = []
    for c in range(4):
        (lp, ep), (ln, en) = CI[c]
        ends = []
        for (l, e) in ((lp, ep), (ln, en)):
            j, mL, mR = st[l]
            if e == "R": mu, s = mR, 1.0
            else: mu, s = -mL, (-1.0) ** int(round(j + (-mL)))
            ends.append((j, mu, s))
        (jp, mup, s1), (jn, mun, s2) = ends
        M = mup + mun
        opts = []
        for J in [x/2 for x in range(5)]:
            if tri(jp, jn, J) and abs(M) <= J + 1e-9:
                a = cg(jp, mup, jn, mun, J, M)
                if abs(a) > 1e-14: opts.append((J, M, a*s1*s2))
        per.append(opts)
    js = tuple(s[0] for s in st)
    res = {}
    for combo in itertools.product(*per):
        Js = tuple(x[0] for x in combo); Ms = tuple(x[1] for x in combo)
        amp = float(np.prod([x[2] for x in combo]))
        res[(lab_index[(js, Js)], Ms)] = res.get((lab_index[(js, Js)], Ms), 0) + amp
    return res

# T_ref columns needed lazily; build the full sparse map for the sampled keys and for all rows (we need T_ref^T on output side):
# T_ref^T (V (x) 1) T_ref |key> = sum_{(a,M)} T_ref[(a,M),key] sum_b V[b,a] sum_key' T_ref[(b,M),key'] |key'>
# -> need rows of T_ref: build the full T_ref once (38416 columns) with my own code.
t0 = time.time()
rowid = {}; r_, c_, v_ = [], [], []
for key in range(D**4):
    for f, a in Tref_column(key).items():
        r_.append(rowid.setdefault(f, len(rowid))); c_.append(key); v_.append(a)
T = sp.csr_matrix((v_, (r_, c_)), shape=(len(rowid), D**4))
print("T_ref built", T.shape, T.nnz, "orth err", abs(T @ T.T - sp.identity(T.shape[0])).max(), "t", round(time.time()-t0, 1), flush=True)
rows_by = {f: i for f, i in rowid.items()}
V = np.asarray(inner_target("step", alpha=ALPHA, beta=BETA))
print("V", V.shape, flush=True)
# lift V (x) 1_M to the frame
rl, cl, vl = [], [], []
Ms_of = {}
for (a, Ms), r in rowid.items(): Ms_of.setdefault(a, []).append((Ms, r))
nzb, nza = np.nonzero(np.abs(V) > 0)
for b, a in zip(nzb, nza):          # V[b,a]: |a> -> |b>
    for Ms, r in Ms_of[int(a)]:
        rb = rowid.get((int(b), Ms))
        if rb is None: raise RuntimeError("label operator changes a corner spin/M-sector")
        rl.append(rb); cl.append(r); vl.append(V[b, a])
Vf = sp.csr_matrix((vl, (rl, cl)), shape=(len(rowid), len(rowid)))
print("lifted", Vf.nnz, "t", round(time.time()-t0, 1), flush=True)
target = (T.T @ Vf @ T).tocsc()           # electric-basis target, 38416 x 38416 sparse

rng = np.random.default_rng(SEED)
keys = np.sort(rng.choice(D**4, size=NS, replace=False)); keys[0], keys[-1] = 0, D**4-1
qc = kc.build_step(ALPHA, BETA)
print("step qubits", qc.num_qubits, "cx", qc.count_ops().get("cx"), flush=True)
cs = np.sort(codes); order = np.argsort(codes)
worst_T, worst_phase_free, leak_max, dropped_max = 0, 0, 0, 0
cols_sim = np.zeros((D**4, len(keys)), dtype=complex)
leak2 = 0.0; dropped2 = 0.0
CH = 40
for a in range(0, len(keys), CH):
    b = ss.run_batch(qc, codes[keys[a:a+CH]])
    pos = np.minimum(np.searchsorted(cs, b.keys), len(cs)-1)
    inside = cs[pos] == b.keys
    np.add.at(cols_sim, (order[pos[inside]], b.cols[inside] + a), b.amps[inside])
    leak2 += float((np.abs(b.amps[~inside])**2).sum()); dropped2 += b.dropped_total**2
    print("chunk", a, "t", round(time.time()-t0, 1), flush=True)
Tcols = target[:, keys].toarray()
diff = cols_sim - Tcols
col_err = np.linalg.norm(diff, axis=0)
# best common phase
ov = np.vdot(Tcols, cols_sim); ph = ov/abs(ov)
col_err_ph = np.linalg.norm(cols_sim - ph*Tcols, axis=0)
# operator-norm of the (sampled-column) difference matrix: lower bound of ||U - target||
opn = float(np.linalg.norm(cols_sim - ph*Tcols, 2))
# second reference: electric-basis expm_multiply (no CG at all)
t1 = time.time()
Eref = R16.reference_columns("step", keys, alpha=ALPHA, beta=BETA)
d2 = np.linalg.norm(cols_sim - Eref, axis=0); ov2 = np.vdot(Eref, cols_sim); ph2 = ov2/abs(ov2)
d2p = np.linalg.norm(cols_sim - ph2*Eref, axis=0)
d3 = np.linalg.norm(Tcols - Eref, axis=0)
res = dict(seed=SEED, n_samples=len(keys), alpha=ALPHA, beta=BETA,
           colmax_vs_myCG=float(col_err.max()), colmax_vs_myCG_bestphase=float(col_err_ph.max()), phase_vs_myCG=complex(ph).__repr__(),
           opnorm_sampled_vs_myCG=opn,
           colmax_vs_expm=float(d2.max()), colmax_vs_expm_bestphase=float(d2p.max()), phase_vs_expm=complex(ph2).__repr__(),
           colmax_myCGtarget_vs_expm=float(d3.max()),
           leak_outside_inner_codes=math.sqrt(leak2), dropped_total=math.sqrt(dropped2),
           T_orth_err=float(abs(T @ T.T - sp.identity(T.shape[0])).max()), nnz_T=int(T.nnz), time_s=time.time()-t0)
print(json.dumps(res, indent=1))
json.dump(res, open(out, "w"), indent=1)
