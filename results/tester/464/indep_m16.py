"""Tester 464: independent checks of the M16 KS-link basis (steps 16.0-16.3).  Own CG (sympy wigner_3j), own link states,
own codec, own sparse circuit simulator (gate matrices from qiskit), own plaquette W and own basis change T.
Only the production objects UNDER TEST are imported: kslink (codec), kslink_circuits (circuits), exact.spinnet (K, labels).
Usage: python indep_m16.py <outdir> [n_random] [full]"""
import itertools, json, math, sys, time
from functools import lru_cache

import numpy as np
import scipy.sparse as sp
from qiskit.quantum_info import Operator
from sympy import Rational, sqrt as ssqrt
from sympy.physics.wigner import wigner_3j

OUT = sys.argv[1]
NRAND = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
FULL = len(sys.argv) > 3 and sys.argv[3] == "full"
SEED = 20261202
rng = np.random.default_rng(SEED)
res = {"seed": SEED, "n_random": NRAND, "full": FULL}


# ---------------------------------------------------------------- own CG from the 3j symbol (Edmonds)
def R(x):
    return Rational(int(round(2 * x)), 2)


@lru_cache(maxsize=None)
def cg(j1, m1, j2, m2, J, M):
    if abs(m1 + m2 - M) > 1e-9:
        return 0.0
    # <j1 m1 j2 m2|J M> = (-1)^(j1-j2+M) sqrt(2J+1) 3j(j1 j2 J; m1 m2 -M)
    v = (-1) ** int(round(j1 - j2 + M)) * ssqrt(2 * R(J) + 1) * wigner_3j(R(j1), R(j2), R(J), R(m1), R(m2), R(-M))
    return float(v)


def mvals(j):
    return [j - k for k in range(int(round(2 * j)) + 1)]


SPINS = (0.0, 0.5, 1.0)
STATES = [(j, mL, mR) for j in SPINS for mL in mvals(j) for mR in mvals(j)]
assert len(STATES) == 14
INDEX = {s: i for i, s in enumerate(STATES)}

# CS check: <j1 j1; j2 (J-j1)|J J> > 0 and <1/2 1/2; 1/2 -1/2|0 0> = +1/sqrt2
assert abs(cg(.5, .5, .5, -.5, 0, 0) - 1 / math.sqrt(2)) < 1e-15
for j1, j2, J in itertools.product(SPINS, SPINS, [x / 2 for x in range(5)]):
    if abs(j1 - j2) <= J <= j1 + j2 and abs(round(j1 + j2 + J) - (j1 + j2 + J)) < 1e-9:
        assert cg(j1, j1, j2, J - j1, J, J) > 0 or abs(J - j1) > j2
# orthogonality of own CG
for j1, j2 in itertools.product(SPINS, SPINS):
    pairs = [(a, b) for a in mvals(j1) for b in mvals(j2)]
    Js = [(J, M) for J in [x / 2 for x in range(5)] if abs(j1 - j2) <= J <= j1 + j2 and abs(round(j1 + j2 + J) - (j1 + j2 + J)) < 1e-9 for M in mvals(J)]
    Mx = np.array([[cg(j1, a, j2, b, J, M) for (a, b) in pairs] for (J, M) in Js])
    assert Mx.shape[0] == Mx.shape[1] and np.abs(Mx @ Mx.T - np.eye(len(Js))).max() < 1e-14


# ---------------------------------------------------------------- (a) codec
def thermo(k):
    return (0, 1, 3)[k]


def my_link_code(j, mL, mR):
    c = 0
    for f, v in enumerate((int(round(2 * j)), int(round(j + mL)), int(round(j - mR)))):
        t = thermo(v)
        c |= (t & 1) << f | (t >> 1) << (3 + f)
    return c


from su2plaq.j1 import kslink as K
from su2plaq.j1 import kslink_circuits as C
from su2plaq.exact import spinnet as sn

mine = {s: my_link_code(*s) for s in STATES}
assert len(set(mine.values())) == 14
bad = [s for s in STATES if K.link_code(*s) != mine[s]]
valid = set(mine.values())
n_valid = sum(K.link_state(c) is not None for c in range(64))
inv_bad = [c for c in range(64) if (K.link_state(c) is not None) != (c in valid)]
rt_bad = [c for c in valid if tuple(K.link_state(c)) != next(s for s in STATES if mine[s] == c)]
# ValueError for non-states
errs = 0
for args in [(0.5, 1.0, 0.5), (0, 0.5, 0), (1, 2, 0), (1, 0, -2), (0.3, 0, 0)]:
    try:
        K.link_code(*args)
    except ValueError:
        errs += 1
res["a_codec"] = {"n_states": 14, "mismatching_codes": len(bad), "n_valid_patterns_production": n_valid, "n_invalid": 64 - n_valid,
                  "validity_mismatch": len(inv_bad), "roundtrip_mismatch": len(rt_bad), "valueerror_cases_raised": errs, "of": 5}
# inner codes: own spread, compare to production inner_codes in key order key = sum s_l 14^l
def spread(l, c6):
    return sum(((c6 >> f) & 1) << (3 * l + f) | ((c6 >> (3 + f)) & 1) << (12 + 3 * l + f) for f in range(3))
mycodes = np.zeros(14 ** 4, dtype=np.int64)
kk = np.arange(14 ** 4)
for l in range(4):
    mycodes |= np.array([spread(l, mine[s]) for s in STATES], dtype=np.int64)[(kk // 14 ** l) % 14]
prod_codes = K.KSLinkJ1().inner_codes()
res["a_codec"]["inner_codes_equal"] = bool(np.array_equal(mycodes, prod_codes))
res["a_codec"]["inner_codes_distinct"] = int(len(np.unique(prod_codes)))
# key_of_code on invalid patterns: 3000 random 24-bit patterns
enc = K.KSLinkJ1()
inv_map = {int(c): i for i, c in enumerate(mycodes)}
mism = 0
for c in rng.integers(0, 1 << 24, 3000):
    exp = inv_map.get(int(c))
    if enc.key_of_code(int(c)) != exp:
        mism += 1
res["a_codec"]["key_of_code_mismatch_of_3000"] = mism
print("(a)", res["a_codec"], flush=True)

# ---------------------------------------------------------------- own corner tables and expected T|code>
CORNER_INNER = (((3, "L"), (0, "L")), ((0, "R"), (1, "L")), ((1, "R"), (2, "R")), ((2, "L"), (3, "R")))
CORNER_WIRES = []
for c in range(4):
    def fw(link, end):
        f = 1 if end == "L" else 2
        return (3 * link + f, 12 + 3 * link + f)
    CORNER_WIRES.append((fw(*CORNER_INNER[c][0]), fw(*CORNER_INNER[c][1])))


def std(j, end, mu):
    """electric m label and sign of the standard state |j,mu> of an end"""
    return (mu, 1.0) if end == "R" else (-mu, (-1.0) ** int(round(j + mu)))


def frame_code(js, Js, Ms):
    code = 0
    for l, j in enumerate(js):
        t = thermo(int(round(2 * j)))
        code |= (t & 1) << (3 * l) | (t >> 1) << (12 + 3 * l)
    for c in range(4):
        (P1, P2), (N1, N2) = CORNER_WIRES[c]
        t = thermo(int(math.floor(Js[c] + 1e-9)))
        kap = int(round(Js[c] - Ms[c]))
        code |= (t & 1) << P1 | (t >> 1) << P2 | (kap & 1) << N1 | ((kap >> 1) & 1) << N2 | ((kap >> 2) & 1) << (24 + c)
    return code


def expected_T(states):
    """states: 4 tuples (j,mL,mR).  Returns dict frame code (28 bit) -> amplitude of T|code>."""
    js = [s[0] for s in states]
    per = []
    for c in range(4):
        (lp, ep), (ln, en) = CORNER_INNER[c]
        sp_, sn_ = states[lp], states[ln]
        mp = sp_[1] if ep == "L" else sp_[2]
        mn = sn_[1] if en == "L" else sn_[2]
        # electric m -> standard mu: R: mu = m, sign 1; L: mu = -m, sign (-1)^(j+mu)
        mup = mp if ep == "R" else -mp
        mun = mn if en == "R" else -mn
        sg = (1.0 if ep == "R" else (-1.0) ** int(round(sp_[0] + mup))) * (1.0 if en == "R" else (-1.0) ** int(round(sn_[0] + mun)))
        lst = []
        jp, jn = sp_[0], sn_[0]
        for J in [x / 2 for x in range(5)]:
            if abs(jp - jn) - 1e-9 <= J <= jp + jn + 1e-9 and abs(round(jp + jn + J) - (jp + jn + J)) < 1e-9:
                M = mup + mun
                if abs(M) <= J + 1e-9:
                    a = cg(jp, mup, jn, mun, J, M)
                    if abs(a) > 1e-14:
                        lst.append((J, M, a * sg))
        per.append(lst)
    out = {}
    for combo in itertools.product(*per):
        amp = 1.0
        for (J, M, a) in combo:
            amp *= a
        code = frame_code(js, [x[0] for x in combo], [x[1] for x in combo])
        out[code] = out.get(code, 0.0) + amp
    return out


# ---------------------------------------------------------------- own sparse simulator for the production circuit
_GD = {}


def gate_data(op):
    key = (op.name, tuple(float(p) for p in op.params))
    if key not in _GD:
        M = Operator(op).data
        k = int(round(math.log2(M.shape[0])))
        nz = (np.abs(M) > 1e-14)
        monomial = bool((nz.sum(axis=0) == 1).all())
        diag = bool(np.abs(M - np.diag(np.diag(M))).max() < 1e-14)
        _GD[key] = (M, k, monomial, diag)
    return _GD[key]


def simulate(qc, in_codes, nq, thresh=1e-15):
    """Run qc on basis states |in_code> (bits 0..nq-1); returns keys (input_id << nq | out_bits), amps, dropped_norm2."""
    n_in = len(in_codes)
    keys = (np.arange(n_in, dtype=np.int64) << nq) | np.asarray(in_codes, dtype=np.int64)
    amps = np.ones(n_in, dtype=np.complex128)
    dropped = 0.0
    maxsupp = n_in
    for inst in qc.data:
        op = inst.operation
        if op.name in ("barrier",):
            continue
        M, k, mono, diag = gate_data(op)
        qs = [qc.find_bit(q).index for q in inst.qubits]
        idx = np.zeros(len(keys), dtype=np.int64)
        for i, q in enumerate(qs):
            idx |= ((keys >> q) & 1) << i
        clear = ~np.int64(sum(1 << q for q in qs))
        base = keys & clear
        if diag:
            amps = amps * np.diag(M)[idx]
        elif mono:
            cols = np.argmax(np.abs(M) > 1e-14, axis=0)             # output local index for every input local index
            coef = M[cols, np.arange(M.shape[0])]
            outbits = np.zeros(M.shape[0], dtype=np.int64)
            for o in range(M.shape[0]):
                outbits[o] = sum(((o >> i) & 1) << q for i, q in enumerate(qs))
            keys = base | outbits[cols[idx]]
            amps = amps * coef[idx]
        else:
            nk, na = [], []
            for o in range(M.shape[0]):
                a = M[o, idx]
                m = np.abs(a) > 1e-14
                ob = sum(((o >> i) & 1) << q for i, q in enumerate(qs))
                nk.append(base[m] | ob)
                na.append(amps[m] * a[m])
            keys = np.concatenate(nk)
            amps = np.concatenate(na)
            u, inv = np.unique(keys, return_inverse=True)
            re = np.bincount(inv, weights=amps.real, minlength=len(u))
            im = np.bincount(inv, weights=amps.imag, minlength=len(u))
            amps = re + 1j * im
            keys = u
            keep = np.abs(amps) > thresh
            dropped += float((np.abs(amps[~keep]) ** 2).sum())
            keys, amps = keys[keep], amps[keep]
            maxsupp = max(maxsupp, len(keys))
    return keys, amps, dropped, maxsupp


# ---------------------------------------------------------------- (b) basis change on sampled codes
T = C.basis_change()
NQ = T.num_qubits
assert NQ == 41
FMASK = (1 << 28) - 1


def run_codes(key_list, tag):
    """key_list: electric keys; simulate and compare to expected_T."""
    codes = prod_codes[key_list]
    t0 = time.time()
    keys, amps, dropped, maxsupp = simulate(T, codes, NQ)
    inp = keys >> NQ
    bits = keys & ((1 << NQ) - 1)
    worst, leak, ratios, norm_err = 0.0, 0.0, [], 0.0
    order = np.argsort(inp, kind="stable")
    inp, bits, amps = inp[order], bits[order], amps[order]
    starts = np.searchsorted(inp, np.arange(len(key_list) + 1))
    for i, key in enumerate(key_list):
        sl = slice(starts[i], starts[i + 1])
        got = dict(zip(bits[sl].tolist(), amps[sl].tolist()))
        s = [STATES[(key // 14 ** l) % 14] for l in range(4)]
        exp = expected_T(s)
        # global phase: fit from largest expected amplitude
        cmax = max(exp, key=lambda c: abs(exp[c]))
        ph = got.get(cmax, 0) / exp[cmax]
        ratios.append(ph)
        err2 = 0.0
        for c in set(got) | set(exp):
            err2 += abs(got.get(c, 0.0) - ph * exp.get(c, 0.0)) ** 2
        # leak: anything outside the 28 frame bits (scratch dirty) or outside expected codes
        outside = sum(abs(v) ** 2 for c, v in got.items() if c not in exp)
        dirty = sum(abs(v) ** 2 for c, v in got.items() if c >> 28)
        worst = max(worst, math.sqrt(err2))
        leak = max(leak, math.sqrt(outside))
        norm_err = max(norm_err, abs(sum(abs(v) ** 2 for v in got.values()) - 1))
        res.setdefault("_dirty", 0.0)
        res["_dirty"] = max(res["_dirty"], math.sqrt(dirty))
    ph = np.array(ratios)
    out = {"tag": tag, "n": len(key_list), "max_state_error": worst, "max_leak_outside_expected": leak, "max_dirty_scratch_amp": res["_dirty"],
           "max_norm_error": norm_err, "global_phase_spread": float(np.abs(ph - ph[0]).max()), "global_phase": [float(ph[0].real), float(ph[0].imag)],
           "dropped_norm2": dropped, "max_support": int(maxsupp), "seconds": time.time() - t0}
    print("(b)", out, flush=True)
    return out


res["b"] = []
sample = rng.choice(14 ** 4, size=NRAND, replace=False)
for i in range(0, NRAND, 1000):
    res["b"].append(run_codes(sample[i:i + 1000], f"random[{i}:{i+1000}]"))
# corner exhaustive: for each corner, all 196 states of its two links, other two links random
extra = []
for c in range(4):
    lp, ln = CORNER_INNER[c][0][0], CORNER_INNER[c][1][0]
    others = [l for l in range(4) if l not in (lp, ln)]
    for sp_, sn_ in itertools.product(range(14), repeat=2):
        for _ in range(2):
            s = [0] * 4
            s[lp], s[ln] = sp_, sn_
            for l in others:
                s[l] = int(rng.integers(14))
            extra.append(sum(s[l] * 14 ** l for l in range(4)))
res["b"].append(run_codes(np.array(extra), "all 196 state pairs at every corner x 2 random completions"))
# one corner all 36 single-end combos with all-j=1 completions is covered above.  Plus all-codes-with-j=(1,1,1,1) block (9^4=6561)
if FULL:
    allk = np.arange(14 ** 4)
    for i in range(0, 14 ** 4, 2000):
        res["b"].append(run_codes(allk[i:i + 2000], f"FULL[{i}]"))
res.pop("_dirty", None)

# ---------------------------------------------------------------- (c) plaquette under T
@lru_cache(maxsize=None)
def link_U():
    col = (0.5, -0.5)
    U = [[np.zeros((14, 14)) for _ in range(2)] for _ in range(2)]
    for (j, mL, mR), k in INDEX.items():
        for jp in SPINS:
            if abs(abs(jp - j) - 0.5) > 1e-9:
                continue
            for a, ca in enumerate(col):
                for b, cb in enumerate(col):
                    key = (jp, mL + ca, mR + cb)
                    if key in INDEX:
                        U[a][b][INDEX[key], k] += math.sqrt((2 * j + 1) / (2 * jp + 1)) * cg(0.5, ca, j, mL, jp, mL + ca) * cg(0.5, cb, j, mR, jp, mR + cb)
    return U


U = [[sp.csr_matrix(x) for x in row] for row in link_U()]
W = sp.csr_matrix((14 ** 4, 14 ** 4))
for a, b, c, e in itertools.product(range(2), repeat=4):
    W = W + sp.kron(U[a][e].T, sp.kron(U[e][c].T, sp.kron(U[b][c], U[a][b], format="csr"), format="csr"), format="csr")
W = W.tocsr()
labels = sn.inner_labels(1.0)
Kp = np.asarray(sn.K_inner(1.0))
lab_idx = {(tuple(float(x) for x in l[0]), tuple(float(x) for x in l[1])): i for i, l in enumerate(labels)}
assert len(lab_idx) == 650
# own T as sparse matrix: rows (label, Ms), cols keys
row_of, rr, cc, vv = {}, [], [], []
for key in range(14 ** 4):
    st = [STATES[(key // 14 ** l) % 14] for l in range(4)]
    js = tuple(float(s[0]) for s in st)
    # per corner expansion
    per = []
    for c in range(4):
        (lp, ep), (ln, en) = CORNER_INNER[c]
        mp = st[lp][1] if ep == "L" else st[lp][2]
        mn = st[ln][1] if en == "L" else st[ln][2]
        mup = mp if ep == "R" else -mp
        mun = mn if en == "R" else -mn
        sg = (1.0 if ep == "R" else (-1.0) ** int(round(st[lp][0] + mup))) * (1.0 if en == "R" else (-1.0) ** int(round(st[ln][0] + mun)))
        jp, jn = st[lp][0], st[ln][0]
        lst = []
        for J in [x / 2 for x in range(5)]:
            if abs(jp - jn) - 1e-9 <= J <= jp + jn + 1e-9 and abs(round(jp + jn + J) - (jp + jn + J)) < 1e-9 and abs(mup + mun) <= J + 1e-9:
                a_ = cg(jp, mup, jn, mun, J, mup + mun)
                if abs(a_) > 1e-14:
                    lst.append((J, mup + mun, a_ * sg))
        per.append(lst)
    for combo in itertools.product(*per):
        Js = tuple(float(x[0]) for x in combo)
        Ms = tuple(float(x[1]) for x in combo)
        amp = float(np.prod([x[2] for x in combo]))
        lab = lab_idx[(js, Js)]
        r = row_of.setdefault((lab, Ms), len(row_of))
        rr.append(r); cc.append(key); vv.append(amp)
Tm = sp.csr_matrix((vv, (rr, cc)), shape=(len(row_of), 14 ** 4))
orth = max(abs(Tm @ Tm.T - sp.identity(len(row_of))).max(), abs(Tm.T @ Tm - sp.identity(len(row_of))).max())
A = (Tm @ W @ Tm.T).tocsr()
# expected: -K/2 (x) 1_M
Ms_of = {}
for (a, Ms), r in row_of.items():
    Ms_of.setdefault(a, []).append((Ms, r))
er, ec, ev = [], [], []
for a, b in zip(*np.nonzero(np.abs(Kp) > 0)):
    for Ms, r in Ms_of[int(a)]:
        er.append(r); ec.append(row_of[(int(b), Ms)]); ev.append(-Kp[a, b] / 2)
E = sp.csr_matrix((ev, (er, ec)), shape=A.shape)
dW = abs(W - W.T).max()
res["c"] = {"T_rows": len(row_of), "T_nnz": int(Tm.nnz), "orthogonality_err": float(orth), "max_abs_A_minus_(-K/2 x 1)": float(abs(A - E).max()),
            "W_symmetry_err": float(dW), "nnz_A": int(A.nnz), "nnz_expected": int(E.nnz), "K_symmetry_err": float(np.abs(Kp - Kp.T).max()),
            "n_labels": len(labels)}
# own T vs the electric-basis circuit expectation: expected_T per code agrees with Tm columns
chk = 0.0
for key in rng.choice(14 ** 4, size=300, replace=False):
    st = [STATES[(key // 14 ** l) % 14] for l in range(4)]
    exp = expected_T(st)
    col = Tm[:, int(key)].tocoo()
    js = tuple(float(s[0]) for s in st)
    inv_row = {r: ab for ab, r in row_of.items()}
    d2 = {}
    for r, v in zip(col.row, col.data):
        a, Ms = inv_row[int(r)]
        Js = labels[a][1]
        d2[frame_code(js, [float(x) for x in Js], Ms)] = v
    for cde in set(d2) | set(exp):
        chk = max(chk, abs(d2.get(cde, 0) - exp.get(cde, 0)))
res["c"]["expected_T_vs_matrix_T_max"] = float(chk)
print("(c)", res["c"], flush=True)

# ---------------------------------------------------------------- (d) electric layer
alpha = 0.37
phase = np.zeros(14 ** 4)
ue = C.build_UE(alpha)
codes = prod_codes
for inst in ue.data:
    assert inst.operation.name == "p", inst.operation.name
    q = ue.find_bit(inst.qubits[0]).index
    phase += float(inst.operation.params[0]) * ((codes >> q) & 1)
jj = np.array([sum(STATES[(k // 14 ** l) % 14][0] * (STATES[(k // 14 ** l) % 14][0] + 1) for l in range(4)) for k in range(14 ** 4)])
dphase = np.angle(np.exp(1j * (phase - (-alpha * jj))))
res["d"] = {"alpha": alpha, "n_codes": 14 ** 4, "max_phase_err": float(np.abs(dphase).max()), "n_gates": len(ue.data), "qubits": ue.num_qubits,
            "registers": [(r.name, r.size) for r in ue.qregs]}
# with outer row: 2000 random outer j patterns
uo = C.build_UE(alpha, with_outer=True, include_outer_electric=True)
off = {r.name: uo.find_bit(r[0]).index for r in uo.qregs}
mx = 0.0
for _ in range(2000):
    js = rng.integers(0, 3, 12)                       # 2j for links 0..11 (inner 4, outer 8)
    bits = 0
    for l in range(4):
        t = thermo(int(js[l]))
        bits |= (t & 1) << (3 * l) | (t >> 1) << (12 + 3 * l)
    for k in range(8):
        t = thermo(int(js[4 + k]))
        bits |= (t & 1) << (off["o"] + 2 * k) | (t >> 1) << (off["o"] + 16 + 2 * k)
    ph = sum(float(i.operation.params[0]) * ((bits >> uo.find_bit(i.qubits[0]).index) & 1) for i in uo.data)
    exp = -alpha * sum((x / 2) * (x / 2 + 1) for x in js)
    mx = max(mx, abs(np.angle(np.exp(1j * (ph - exp)))))
res["d"]["outer_row_max_phase_err_2000"] = float(mx)
res["d"]["outer_row_registers"] = [(r.name, r.size) for r in uo.qregs]
# without include_outer_electric the outer qubits are untouched
un = C.build_UE(alpha, with_outer=True)
res["d"]["outer_untouched_without_flag"] = all(un.find_bit(q).registers[0][0].name != "o" for i in un.data for q in i.qubits)
print("(d)", res["d"], flush=True)

# ---------------------------------------------------------------- structure of build_step
st = C.build_step(0.37, 0.61)
Tops = C.basis_change()
Tinv = C.basis_change(inverse=True)
def sig(inst, qc):
    return (inst.operation.name, tuple(round(float(p), 12) for p in inst.operation.params), tuple(qc.find_bit(q).index for q in inst.qubits))
n = len(Tops.data)
first = [sig(i, st) for i in st.data[:n]]
last = [sig(i, st) for i in st.data[-n:]]
res["structure"] = {"first_layer_is_T": first == [sig(i, Tops) for i in Tops.data], "last_layer_is_Tinv": last == [sig(i, Tinv) for i in Tinv.data],
                    "len_T": n, "len_step": len(st.data), "registers": [(r.name, r.size) for r in st.qregs]}
allowed = set(C.SN_WIRE) | set(range(28, st.num_qubits))
mid = st.data[n:-n]
touched = {st.find_bit(q).index for i in mid for q in i.qubits}
res["structure"]["middle_touches_only_SN_WIRE_and_scratch"] = touched <= allowed
res["structure"]["middle_touched_data_wires"] = sorted(w for w in touched if w < 28)
# Tinv is the inverse of T numerically: run Tinv.T on the T-image of random codes
keysamp = sample[:300]
k1, a1, _, _ = simulate(T, prod_codes[keysamp], NQ)
# feed to Tinv: need simulate with superposition input; compose circuits instead
comp = T.compose(Tinv)
k2, a2, d2, _ = simulate(comp, prod_codes[keysamp], NQ)
inp2 = k2 >> NQ
bits2 = k2 & ((1 << NQ) - 1)
ok = 0.0
for i, code in enumerate(prod_codes[keysamp]):
    m = inp2 == i
    ok = max(ok, abs(np.abs(a2[m]).max() - 1), float(np.abs(bits2[m] - code).max()) if m.sum() == 1 else 9.0)
res["structure"]["T_then_Tinv_is_identity_on_300_codes_max_dev"] = ok
print("structure", res["structure"], flush=True)

json.dump(res, open(f"{OUT}/indep_m16_results.json", "w"), indent=1, default=str)
print("DONE")
