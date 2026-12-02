"""Shared helpers of the M16 tests (LOCKED): thin wrappers around the production entry points named in prompts/503 §5 and
the production sparse simulator (locked since M0), plus the comparison of simulated columns with the references of `_ref`."""
from __future__ import annotations

import functools
import math

import numpy as np
import scipy.sparse as sp

from tests.acceptance._api import api
from tests.acceptance.m16 import _ref

ALLOWED = {"x", "z", "h", "s", "sdg", "t", "tdg", "rz", "p", "cx", "cz", "ccx", "rccx", "ccz", "swap", "ch", "crz", "crx", "cp"}
ANGLES = ((0.37, 0.61), (0.91, 0.23), (1.70, 1.00))
MAX_SCRATCH = 29          # the scratch register of the spin-network step it wraps (docs/METHODS.md §14.5)


@functools.lru_cache(maxsize=None)
def enc():
    return api("su2plaq.j1.kslink:KSLinkJ1")()


def circ():
    return api("su2plaq.j1.kslink_circuits")


def sn():
    return api("su2plaq.j1.spinnet_circuits")


def ev(qc, target, **kw):
    return api("su2plaq.j1.kslink_evaluate:evaluate_kslink")(qc, target, **kw)


def exact_target(kind, **kw):
    return api("su2plaq.j1.exact:inner_target")(kind, **kw)


@functools.lru_cache(maxsize=None)
def labels():
    return tuple(api("su2plaq.exact.spinnet:inner_labels")(1.0))


def frame():
    return _ref.frame(labels())


def run(qc, codes):
    return api("su2plaq.evaluate.sparse_sim:run_batch")(qc, np.asarray(codes, dtype=np.int64))


def lm(qc):
    return api("su2plaq.metrics.logical:logical_metrics")(qc)


def ops(qc):
    return {inst.operation.name for inst in qc.data}


def skeleton(qc):
    return [(inst.operation.name, tuple(qc.find_bit(q).index for q in inst.qubits)) for inst in qc.data]


def rot(qc):
    return [(inst.operation.name, tuple(qc.find_bit(q).index for q in inst.qubits), float(inst.operation.params[0]))
            for inst in qc.data if inst.operation.params]


def touched(qc):
    return {qc.find_bit(q).index for inst in qc.data for q in inst.qubits}


def regs(qc):
    return [(r.name, r.size) for r in qc.qregs]


def frame_wires(qc):
    """Circuit qubit index of frame wire w = 0..27 (d[0..23], f[0..3]) and the list of scratch qubit indices (register a)."""
    R = {r.name: [qc.find_bit(q).index for q in r] for r in qc.qregs}
    return R["d"] + R["f"], R.get("a", [])


def good(v, method="layered"):
    return v.ok and v.reason == "ok" and v.certified and v.engine == "sparse" and v.method == method \
        and v.n_inputs == 38416 and v.n_core_inputs == 650 and v.total_error <= 1e-10 \
        and abs(v.total_error - (2 * v.basis_error + v.core_error)) <= 1e-18 \
        and (v.basis_error == 0.0 if method == "j_diagonal" else v.basis_error <= 2e-11) \
        and v.core.ok and v.core.method == "inner_span" and v.core.n_inputs == 650 and v.core.dirty_ancilla <= 1e-20 \
        and abs(v.core_error - v.core.total_error) <= 1e-18 and abs(v.gauss_bound - 4 * v.total_error) <= 1e-18


def columns(qc, keys):
    """Dense 38 416 x len(keys) matrix of the circuit on the inner codes `keys` (rows = electric keys; every qubit outside
    d must come back to 0), and the 2-norm of everything else (leak)."""
    codes = _ref.inner_codes()
    order = np.argsort(codes)
    sc = codes[order]
    keys = np.asarray(keys, dtype=np.int64)
    b = run(qc, codes[keys])
    pos = np.minimum(np.searchsorted(sc, b.keys), len(sc) - 1)
    inside = sc[pos] == b.keys
    M = np.zeros((_ref.N_KEYS, len(keys)), dtype=complex)
    np.add.at(M, (order[pos[inside]], b.cols[inside]), b.amps[inside])
    leak = math.sqrt(float((np.abs(b.amps[~inside]) ** 2).sum()) + float(b.dropped_total) ** 2)
    return M, leak


def phase_error(M, V) -> float:
    """|| M - e^{i phi} V ||_2 with the best common phase."""
    ov = np.vdot(V, M)
    ph = ov / abs(ov) if abs(ov) > 1e-300 else 1.0
    return float(np.linalg.norm(M - ph * V, 2))


def sample_keys(seed: int, n: int) -> np.ndarray:
    """n seeded inner electric keys, always containing the first (all j = 0) and the last (all j = 1, m = -1) one."""
    rng = np.random.default_rng(seed)
    keys = np.sort(rng.choice(_ref.N_KEYS, size=n, replace=False))
    keys[0], keys[-1] = 0, _ref.N_KEYS - 1
    return keys


def sample_keys_in_class(seed: int, sigma, n_in: int, n_out: int) -> np.ndarray:
    """Seeded inner keys: n_in inside the support of Pi_sigma (every link spin in {sigma_l / 2, sigma_l / 2 + 1/2}) and
    n_out outside it (the class factor must act as the identity there)."""
    from tests.acceptance.m12 import _ref as ref12
    inside = ref12.spin_projector_inner(tuple(sigma)).diagonal() > 0.5
    rng = np.random.default_rng(seed)
    a = rng.choice(np.flatnonzero(inside), size=n_in, replace=False)
    b = rng.choice(np.flatnonzero(~inside), size=n_out, replace=False)
    return np.sort(np.concatenate([a, b]))


def basis_change_table(qc, chunk: int = 4096):
    """Run the basis-change circuit on all 38 416 inner codes: sparse matrix G (frame rows x electric keys) of the
    amplitudes that land on a frame code with clean scratch qubits, the per-column weight of everything else, and the sum
    of the simulator's dropped weights."""
    fr = frame()
    wires, scratch = frame_wires(qc)
    assert wires[:24] == list(range(24))
    codes = _ref.inner_codes()
    order = np.argsort(fr.row_code)
    sc = fr.row_code[order]
    fmask = sum(1 << w for w in wires)
    rows, cols, vals = [], [], []
    leak2 = np.zeros(_ref.N_KEYS)
    dropped2 = 0.0
    for a in range(0, _ref.N_KEYS, chunk):
        b = run(qc, codes[a:a + chunk])
        dropped2 += float(b.dropped_total) ** 2
        k = np.zeros(len(b.keys), dtype=np.int64)
        for w, q in enumerate(wires):
            k |= ((b.keys >> q) & 1) << w
        pos = np.minimum(np.searchsorted(sc, k), len(sc) - 1)
        inside = (sc[pos] == k) & ((b.keys & ~np.int64(fmask)) == 0)
        np.add.at(leak2, b.cols[~inside] + a, np.abs(b.amps[~inside]) ** 2)
        rows.append(order[pos[inside]])
        cols.append(b.cols[inside] + a)
        vals.append(b.amps[inside])
    G = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(fr.n, _ref.N_KEYS))
    return G, leak2, math.sqrt(dropped2)
