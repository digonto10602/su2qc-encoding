"""Unit tests of su2plaq.j1.kslink and kslink_circuits (steps 16.1-16.3, prompts/503): codec, corner transform, wrap."""
import itertools

import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.j1 import kslink
from su2plaq.j1.kslink import KSLinkJ1, link_code, link_state
from su2plaq.su2.algebra import LinkSpace


@pytest.fixture(scope="module")
def enc():
    return KSLinkJ1()


def test_all_link_codes_round_trip():
    states = LinkSpace(1.0).states
    assert len(states) == 14
    codes = [link_code(*s) for s in states]
    assert len(set(codes)) == 14 and all(0 <= c < 64 for c in codes)
    for s, c in zip(states, codes):
        assert link_state(c) == s


def test_fifty_invalid_patterns():
    valid = {link_code(*s) for s in LinkSpace(1.0).states}
    bad = [c for c in range(64) if c not in valid]
    assert len(bad) == 50
    assert all(link_state(c) is None for c in bad)


@pytest.mark.parametrize("state", [(0.5, 1.0, 0.5), (0.0, 0.5, 0.0), (1.5, 0.5, 0.5), (1.0, 0.5, 0.5), (0.5, 0.25, 0.5), (0.3, 0.0, 0.0)])
def test_link_code_rejects_non_states(state):
    with pytest.raises(ValueError):
        link_code(*state)


def test_known_codes():
    # j = 1, m_L = -1, m_R = +1: 2j = 2 -> 11, k_L = 0 -> 00, k_R = 0 -> 00: low bit of field 0 and high bit of field 0
    assert link_code(1.0, -1.0, 1.0) == 0b001001
    # j = 1/2, m_L = +1/2, m_R = -1/2: 2j = 1 -> 01, k_L = 1 -> 01, k_R = 1 -> 01
    assert link_code(0.5, 0.5, -0.5) == 0b000111
    assert link_code(0.0, 0.0, 0.0) == 0


def test_inner_codes_and_keys(enc):
    codes = enc.inner_codes()
    assert codes.dtype == np.int64 and len(codes) == 14 ** 4 and len(np.unique(codes)) == 14 ** 4
    assert int(codes.max()) < 1 << 24
    rng = np.random.default_rng(16)
    for k in rng.choice(len(codes), size=50, replace=False):
        assert enc.key_of_code(int(codes[k])) == int(k)
    valid = set(codes.tolist())
    for c in rng.integers(0, 1 << 24, size=300).tolist():
        assert (enc.key_of_code(c) is not None) == (c in valid)
    assert enc.key_of_code(1 << 12) is None                  # high bit without low bit


def test_inner_codes_key_order(enc):
    ls = LinkSpace(1.0).states
    codes = enc.inner_codes()
    key = 5 + 14 * 3 + 14 ** 2 * 9 + 14 ** 3 * 12
    want = sum(kslink._spread_inner(l, link_code(*ls[s])) for l, s in enumerate((5, 3, 9, 12)))
    assert int(codes[key]) == want


def test_layout(enc):
    qc = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(32, "o"), QuantumRegister(4, "f"), QuantumRegister(3, "a"))
    lay = enc.layout_of(qc)
    assert lay.data == list(range(24)) and lay.outer == list(range(24, 56)) and lay.ancilla == list(range(56, 63))
    with pytest.raises(ValueError):
        enc.layout_of(QuantumCircuit(QuantumRegister(16, "d")))
    with pytest.raises(ValueError):
        enc.layout_of(QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(16, "o")))


def test_physical_vector_closed_vacuum(enc):
    codes, amps = enc.physical_vector(((0.0,) * 12, (0.0,) * 4))
    assert list(codes) == [0] and abs(amps[0]) == pytest.approx(1.0)


# ---------------------------------------------------------------------------------------------- corner transform (16.2)
def _cg(j1, m1, j2, m2, J, M) -> float:
    from sympy import Rational
    from sympy.physics.wigner import clebsch_gordan
    q = lambda x: Rational(int(round(2 * x)), 2)
    return float(clebsch_gordan(q(j1), q(j2), q(J), q(m1), q(m2), q(M)))


def _thermo(k):
    return (0, 1, 3)[k]


def _corner_inputs_and_expected(c):
    """The 36 input codes of corner c (standard basis |j_p mu_p>|j_n mu_n>, no signs) and, for each, the expected sparse
    output {code: amplitude}: sum_{J,M} <j_p mu_p j_n mu_n|J M> |frame code (j_p, j_n; J, kappa = J - M)>."""
    from su2plaq.j1 import kslink_circuits as kc
    (lp, _), (ln, _) = kslink.CORNER_INNER[c]
    (P1, P2), (N1, N2) = kc.CORNER_WIRES[c]
    Z = 24 + c

    def put(code, wires, t):
        return code | (t & 1) << wires[0] | (t >> 1) << wires[1]

    out = []
    for jp, jn in itertools.product((0.0, 0.5, 1.0), repeat=2):
        base = put(put(0, (3 * lp, 12 + 3 * lp), _thermo(int(2 * jp))), (3 * ln, 12 + 3 * ln), _thermo(int(2 * jn)))
        for kp, kn in itertools.product(range(int(2 * jp) + 1), range(int(2 * jn) + 1)):
            mup, mun = jp - kp, jn - kn
            code = put(put(base, (P1, P2), _thermo(kp)), (N1, N2), _thermo(kn))
            want = {}
            for twoJ in range(int(2 * abs(jp - jn)), int(2 * (jp + jn)) + 1, 2):
                J, M = twoJ / 2, mup + mun
                if abs(M) > J + 1e-9:
                    continue
                a = _cg(jp, mup, jn, mun, J, M)
                if abs(a) < 1e-14:
                    continue
                kap = int(round(J - M))
                fc = put(base, (P1, P2), _thermo(int(J)))
                fc |= (kap & 1) << N1 | ((kap >> 1) & 1) << N2 | ((kap >> 2) & 1) << Z
                want[fc] = want.get(fc, 0.0) + a
            out.append((code, want))
    return out


@pytest.mark.parametrize("c", range(4))
def test_corner_transform_exhaustive_vs_cg_table(c):
    """One corner on its 36 input codes (3 x 3 pairs of j, with k_p <= 2 j_p, k_n <= 2 j_n) against sympy CG coefficients,
    amplitude by amplitude, scratch and the other wires clean; all four orientations (L/R ends)."""
    from su2plaq.evaluate import sparse_sim as ss
    from su2plaq.j1 import kslink_circuits as kc
    qc = QuantumCircuit(28 + kc.N_ANC_T)
    for op in kc.corner_wire_ops(c, [28 + k for k in range(kc.N_ANC_T)]):
        if op[0] == "rz":
            qc.rz(op[1], op[2])
        else:
            getattr(qc, op[0])(*op[1:])
    table = _corner_inputs_and_expected(c)
    assert len(table) == 36
    b = ss.run_batch(qc, np.array([t[0] for t in table], dtype=np.int64))
    assert float(b.dropped_total) <= 1e-12
    got = [dict() for _ in table]
    for key, col, amp in zip(b.keys.tolist(), b.cols.tolist(), b.amps):
        got[col][key] = got[col].get(key, 0.0) + amp
    for i, (_, want) in enumerate(table):
        assert set(k for k, v in got[i].items() if abs(v) > 1e-12) == set(want), i
        for k, a in want.items():
            assert abs(got[i][k] - a) <= 1e-12, (i, k)


# ---------------------------------------------------------------------------------------------- wrap and builders (16.3)
def _gates(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(x) for x in i.operation.params))
            for i in qc.data]


def test_basis_change_registers_inverse_and_counts():
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.metrics.logical import logical_metrics
    T, Ti = kc.basis_change(), kc.basis_change(inverse=True)
    assert [(r.name, r.size) for r in T.qregs] == [("d", 24), ("f", 4), ("a", 13)]
    inv = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
    assert _gates(Ti) == [(inv.get(n, n), q, tuple(-x for x in p)) for n, q, p in reversed(_gates(T))]
    lm = logical_metrics(T)
    assert 0 < lm["cx"] <= 1500 and lm["n_rot"] <= 16 and T.num_qubits - 28 <= 29
    assert [(r.name, r.size) for r in kc.basis_change(with_outer=True).qregs] == [("d", 24), ("o", 32), ("f", 4), ("a", 13)]


def test_wrap_core_structure_and_errors():
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1 import spinnet_circuits as sc
    core = sc.build_class((0, 0, 0, 0), 0.61)
    w = kc.wrap_core(core)
    nT = len(_gates(kc.basis_change()))
    g, gT, gTi = _gates(w), _gates(kc.basis_change()), _gates(kc.basis_change(inverse=True))
    assert g[:nT] == gT and g[len(g) - nT:] == gTi
    assert len(g) == 2 * nT + len(core.data)
    assert [(r.name, r.size) for r in w.qregs][:2] == [("d", 24), ("f", 4)]
    assert w.num_qubits == 28 + max(core.num_qubits - 16, 13)
    with pytest.raises(ValueError):
        kc.wrap_core(QuantumCircuit(QuantumRegister(16, "d"), QuantumRegister(16, "o")))
    with pytest.raises(ValueError):
        kc.wrap_core(QuantumCircuit(QuantumRegister(8, "d")))
    wo = kc.wrap_core(core, with_outer=True)
    assert [(r.name, r.size) for r in wo.qregs][:3] == [("d", 24), ("o", 32), ("f", 4)]
    assert all(q < 24 or q >= 56 for _, qs, _ in _gates(wo) for q in qs)


def test_wrap_core_electric_layer_and_empty_direct(enc):
    """T^dagger C_E T on seeded inner codes: the empty core is the identity and the spin-network electric layer multiplies
    every electric state by exp(-i alpha sum_l j_l (j_l + 1)) (one common phase; direct simulation, 1e-10)."""
    from su2plaq.evaluate import sparse_sim as ss
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1 import spinnet_circuits as sc
    codes = enc.inner_codes()
    rng = np.random.default_rng(1603)
    pick = rng.choice(len(codes), size=40, replace=False)
    states = LinkSpace(1.0).states
    E = np.array([sum(states[(k // 14 ** l) % 14][0] * (states[(k // 14 ** l) % 14][0] + 1) for l in range(4)) for k in pick])
    alpha = 0.37
    for core, want in ((QuantumCircuit(QuantumRegister(16, "d")), np.ones(40)), (sc.build_UE(alpha), np.exp(-1j * alpha * E))):
        b = ss.run_batch(kc.wrap_core(core), codes[pick])
        got = np.zeros(40, dtype=complex)
        ok = b.keys == codes[pick][b.cols]
        np.add.at(got, b.cols[ok], b.amps[ok])
        assert float(np.sqrt((np.abs(b.amps[~ok]) ** 2).sum())) <= 1e-10 and float(b.dropped_total) <= 1e-10
        ph = np.vdot(want, got) / abs(np.vdot(want, got))
        assert np.abs(got - ph * want).max() <= 1e-10


def test_build_ue_and_builders():
    from su2plaq.j1 import kslink_circuits as kc
    qc = kc.build_UE(0.37)
    assert [(r.name, r.size) for r in qc.qregs] == [("d", 24)] and len(qc.data) == 8 and {i.operation.name for i in qc.data} == {"p"}
    with pytest.raises(ValueError):
        kc.build_UE(0.37, include_outer_electric=True)
    qo = kc.build_UE(0.37, with_outer=True, include_outer_electric=True)
    assert [(r.name, r.size) for r in qo.qregs] == [("d", 24), ("o", 32)] and len(qo.data) == 24
    q0 = kc.build_UE(0.37, with_outer=True)
    assert all(qc_i < 24 for _, qs, _ in _gates(q0) for qc_i in qs)
    st = kc.build_step(0.37, 0.61)
    assert st.num_qubits <= 62 and [(r.name, r.size) for r in st.qregs][:2] == [("d", 24), ("f", 4)]
    assert kc.build_UB(0.61).num_qubits <= 62 and kc.build_class((0, 0, 0, 0), 0.61).num_qubits <= 62


# ---------------------------------------------------------------------------------------------- evaluator (16.4)
def test_frame_table_is_orthogonal_and_split_layers_form():
    import scipy.sparse as sp
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1 import kslink_evaluate as ke
    from su2plaq.j1 import spinnet_circuits as sc
    rr, rc, rv = ke.frame_table()
    assert len(rr) == 344047 and len(np.unique(rr)) == 38416
    row = np.unique(rr, return_inverse=True)[1]
    T = sp.csr_matrix((rv, (row, rc)), shape=(38416, 38416))
    assert abs(T @ T.T - sp.identity(38416)).max() <= 1e-12
    core = sc.build_class((0, 0, 0, 0), 0.61)
    qc = kc.wrap_core(core)
    got = ke.split_layers(qc)
    assert got.num_qubits == core.num_qubits and len(got.data) == len(core.data)
    for bad in (kc.build_UE(0.37), kc.basis_change()):
        with pytest.raises(ValueError):
            ke.split_layers(bad)
    cut = QuantumCircuit(*qc.qregs)
    for inst in qc.data[:-1]:
        cut.append(inst.operation, inst.qubits)
    with pytest.raises(ValueError):
        ke.split_layers(cut)
    mid = QuantumCircuit(*qc.qregs)                      # a gate of C on an M wire (KAPPA_WIRE[0][0])
    nT = len(kc.basis_change().data)
    for i, inst in enumerate(qc.data):
        if i == nT:
            mid.z(kc.KAPPA_WIRE[0][0])
        mid.append(inst.operation, inst.qubits)
    with pytest.raises(ValueError):
        ke.split_layers(mid)


def test_evaluate_kslink_native_electric_layer_and_bad_target():
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1 import kslink_evaluate as ke
    from su2plaq.j1.exact import inner_target
    V = inner_target("UE", alpha=0.37)
    v = ke.evaluate_kslink(kc.build_UE(0.37), V)
    assert v.ok and v.method == "j_diagonal" and v.basis_error == 0.0 and v.total_error == v.core_error <= 1e-10
    assert v.gauss_bound == pytest.approx(4 * v.total_error, abs=1e-18) and v.n_inputs == 38416 and v.n_core_inputs == 650
    assert not ke.evaluate_kslink(kc.build_UE(0.91), V).ok
    with pytest.raises(ValueError):
        ke.evaluate_kslink(kc.build_UE(0.37), np.eye(100, dtype=complex))
    bad = kc.build_UE(0.37)
    bad.z(1)                                              # diagonal gate on an m wire: neither form
    with pytest.raises(ValueError):
        ke.evaluate_kslink(bad, V)


def test_basis_change_error_registers_refused():
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1 import kslink_evaluate as ke
    with pytest.raises(ValueError):
        ke.basis_change_error(kc.basis_change(with_outer=True))
    with pytest.raises(ValueError):
        ke.basis_change_error(QuantumCircuit(QuantumRegister(24, "d")))


def test_evaluate_kslink_refuses_a_target_that_changes_a_corner_spin():
    """Audit N3 (reports/audits/315): the layered bound needs V to conserve every corner spin J_c; otherwise ValueError."""
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1 import kslink_evaluate as ke
    from su2plaq.j1.exact import inner_target
    from su2plaq.j1.spinnet import SpinNetJ1
    labels = SpinNetJ1().inner_labels()
    V = inner_target("UE", alpha=0.37)
    other = next(i for i, lab in enumerate(labels) if lab[1] != labels[0][1])
    swapped = np.array(V)
    swapped[[0, other]] = swapped[[other, 0]]            # row permutation: now maps a label to one with other J vector
    with pytest.raises(ValueError, match="corner spin"):
        ke.evaluate_kslink(kc.build_UE(0.37), swapped)
    mixed = np.array(V)
    mixed[0, other] = 1e-3                               # a single small off-block entry is enough
    with pytest.raises(ValueError, match="corner spin"):
        ke.evaluate_kslink(kc.build_step(0.37, 0.61), mixed)
    same_j = next(i for i, lab in enumerate(labels) if i != 0 and lab[1] == labels[0][1])
    ok = np.array(V)
    ok[0, same_j] = 1e-3                                 # inside a J block: accepted (and merely a wrong target)
    assert not ke.evaluate_kslink(kc.build_UE(0.37), ok).ok


def test_short_scratch_register_is_a_value_error_not_an_index_error():
    """Audit N4: fewer than 13 scratch qubits (the basis change needs 13) -> ValueError in split_layers / evaluate_kslink."""
    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1 import kslink_evaluate as ke
    from su2plaq.j1.exact import inner_target
    short = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(4, "f"), QuantumRegister(5, "a"))
    short.cx(0, 28)
    with pytest.raises(ValueError, match="scratch"):
        ke.split_layers(short)
    with pytest.raises(ValueError, match="scratch"):
        ke.evaluate_kslink(short, inner_target("UE", alpha=0.37))
    none = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(4, "f"))
    with pytest.raises(ValueError, match="scratch"):
        ke.split_layers(none)
    assert ke.split_layers(kc.wrap_core(__import__("su2plaq.j1.spinnet_circuits", fromlist=["x"]).build_class((0, 0, 0, 0), 0.61))).num_qubits >= 16
