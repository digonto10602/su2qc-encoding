"""M12-G2, G3 — Gauss's law on the electric-basis physical states at j_max = 1 (prompts/500 §4 step 12.3; docs/METHODS.md
§14.2).  `physical_state(label)` returns one physical state as a sparse vector over the 12-link electric key
sum_i s_i 14^i (s_i = local index of link i in the order of `LinkSpace(1.0)`: j ascending, m_L descending, m_R descending;
far end of every outer link at the first m value) — built on demand, never all 65 250 at once (their 1.1e8 components
would need 2.7 GB).  All checks use the generators and the plaquette of `_ref` (independent of the production algebra).
Tolerances: Gauss residual 1e-10 (the project's Gauss tolerance, docs/METHODS.md §6; measured 5e-16 at j_max = 1/2), norms
and overlaps 1e-12.  Peak RSS about 0.3 GB (largest state: 130 321 components)."""
import functools

import numpy as np

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref

ALL_ONE = ((1.0,) * 12, (2.0,) * 4)


@functools.lru_cache(maxsize=None)
def _sample(seed: int):
    labels = api("su2plaq.exact.spinnet:labels")(None, 1.0)
    assert len(labels) == 65250
    rng = np.random.default_rng(seed)
    pick = [labels[i] for i in sorted(rng.choice(len(labels), size=24, replace=False))]
    closed = [((j,) * 4 + (0.0,) * 8, (0.0,) * 4) for j in _ref.SPINS]
    return closed + pick + [ALL_ONE]


def test_M12_G2_physical_states_obey_gauss_law(seed):
    """28 states (the 3 closed ones, 24 seeded labels, and the label with all twelve links at j = 1 and all J_c = 2, the
    largest: 130 321 components): unit norm, far ends at the first m value, link spins as labelled, Gauss residual
    max_{c,a} ||G^a_c psi|| <= 1e-10 with the independent generators, pairwise orthogonal (1e-12)."""
    physical_state = api("su2plaq.j1.exact:physical_state")
    states = []
    for lab in _sample(seed):
        keys, amps = physical_state(lab)
        keys, amps = np.asarray(keys, dtype=np.int64), np.asarray(amps, dtype=np.complex128)
        assert len(keys) == len(np.unique(keys)) and abs(np.linalg.norm(amps) - 1) <= 1e-12
        for i, j in enumerate(lab[0]):
            s = (keys // _ref.D ** i) % _ref.D
            assert np.all(_ref.J_OF[s] == j), (lab, i)
            if i >= 4 and j > 0:      # far end fixed to the first m value (+j)
                near = next(e for ends in _ref.CORNER_OUTER for (l, e) in ends if l == i)
                far = np.array([_ref.STATES[x][1 if near == "R" else 2] for x in np.unique(s)])
                assert np.all(far == j), (lab, i)
        assert _ref.gauss_residual(keys, amps) <= 1e-10, lab
        states.append((keys, amps))
    assert len(states[-1][0]) == 130321
    for a in range(len(states)):
        for b in range(a + 1, len(states)):
            assert abs(_ref.overlap(*states[a], *states[b])) <= 1e-12, (a, b)


def test_M12_G3_labels_are_electric_states(seed):
    """The recoupling labels and the electric states are the same basis up to signs: for the closed block and for the K
    blocks of 6 seeded bright inner labels, each completed by seeded admissible outer spins, the matrix
    <psi_k'| W (x) 1 |psi_k> of the independent electric plaquette between the production states equals -K_block / 2 up to
    a diagonal sign matrix (1e-10), and W psi_k has no component outside the block (||W psi||^2 = sum |A|^2 to 1e-10): the
    plaquette conserves J_c and the outer spins and needs no outer-link information (the claim behind the outer-blind
    circuits, at j_max = 1)."""
    physical_state = api("su2plaq.j1.exact:physical_state")
    inner = api("su2plaq.exact.spinnet:inner_labels")(1.0)
    K = np.asarray(api("su2plaq.exact.spinnet:K_inner")(1.0))
    rng = np.random.default_rng(seed + 12)
    bright = np.flatnonzero(np.abs(K).sum(axis=0) > 1e-12)
    seeds = [inner.index(((0.0,) * 4, (0.0,) * 4))] + [int(x) for x in rng.choice(bright, size=6, replace=False)]
    for s0 in seeds:
        block, todo = [s0], [s0]
        while todo:
            i = todo.pop()
            for j in np.flatnonzero(np.abs(K[i]) > 1e-12):
                if int(j) not in block:
                    block.append(int(j))
                    todo.append(int(j))
        Js = inner[s0][1]
        outer = []
        for c in range(4):       # seeded outer pair (j_1, j_2) admitting J_c
            ok = [(x, y) for x in _ref.SPINS for y in _ref.SPINS if _ref.triangle(x, y, Js[c])]
            outer += list(ok[int(rng.integers(len(ok)))]) if s0 != seeds[0] else [0.0, 0.0]
        vecs = [physical_state((inner[i][0] + tuple(outer), Js)) for i in block]
        A = np.zeros((len(block), len(block)))
        for q, (k, a) in enumerate(vecs):
            wk, wa = _ref.apply_W(k, a)
            col = np.array([_ref.overlap(k2, a2, wk, wa) for k2, a2 in vecs])
            assert np.abs(col.imag).max() <= 1e-12 and abs(np.vdot(wa, wa).real - (np.abs(col) ** 2).sum()) <= 1e-10
            A[:, q] = col.real
        Kb = K[np.ix_(block, block)]
        d, res = _ref.sign_gauge(-2 * A, Kb)
        assert res <= 1e-10, (s0, res)
