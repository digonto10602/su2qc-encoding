"""M16-K1, K2, K3, H1 — register and codec of the KS link basis at j_max = 1, encoding `kslink_j1` (prompts/503 §3.1,
step 16.2; docs/METHODS.md §14.12).

Register: 24 data qubits (inner links: fields 2j, k_L = j + m_L, k_R = j - m_R, two qubits each, thermometer code), 32 outer
qubits (outer links: fields 2j, k_near).  The inner code space is ALL of the 14^4 = 38 416 inner electric states (no
gauge condition can be imposed on the inner links alone); a physical state is a superposition of 56-bit codes.  The codec
carries no sign.  All references from `_ref` (independent of the project).  Peak RSS about 0.3 GB."""
import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m16 import _ref
from tests.acceptance.m16._util import enc, labels

HASH_AT_PLAN = "99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37"   # provenance.code_hash(), the constant of M12-H1 / M14-H1
ALL_ONE = ((1.0,) * 12, (2.0,) * 4)
OPEN = (((0.5, 0.0, 0.0, 0.0, 0.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0), (0.5, 0.5, 0.0, 0.0)),      # flux 1/2 through link b
        ((1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.5, 0.5, 0.0, 0.0, 0.0, 0.0), (1.0, 1.0, 0.0, 0.0)),      # flux 1 through link b
        ((0.5, 0.5, 0.0, 0.0, 0.5, 0.0, 0.5, 0.5, 0.5, 0.0, 0.0, 0.0), (0.5, 1.0, 0.5, 0.0)))      # links b and r, J_1 = 1


def test_M16_K1_register_and_inner_codec(seed):
    """Name, sizes; `link_code(j, m_L, m_R)` for the 14 link states (ValueError for |m| > j); `inner_codes()` = the 38 416
    codes in electric-key order (key = sum_l s_l 14^l, s_l the local index of `LinkSpace(1.0)`), all distinct;
    `key_of_code` inverts it and returns None for every other 24-bit pattern (4 000 seeded patterns and the single-bit
    patterns 'high bit without low bit'); labels and targets are those of M12 (the encoding has the same 650 inner labels)."""
    mod = api("su2plaq.j1.kslink")
    e = enc()
    assert (e.name, e.jmax, e.n_data, e.n_outer) == ("kslink_j1", 1.0, 24, 32)
    assert (mod.N_DATA, mod.N_OUTER, mod.N_FRAME) == (24, 32, 4)
    for i, s in enumerate(ref12.STATES):
        assert mod.link_code(*s) == _ref.LINK_CODES[i]
        assert mod.link_state(_ref.LINK_CODES[i]) == s
    assert len(set(_ref.LINK_CODES)) == 14 and sum(mod.link_state(c) is not None for c in range(64)) == 14
    for bad in ((0.5, 1.0, 0.5), (0.0, 0.5, 0.0), (1.5, 0.5, 0.5)):
        with pytest.raises(ValueError):
            mod.link_code(*bad)
    codes = np.asarray(e.inner_codes())
    assert codes.dtype == np.int64 and np.array_equal(codes, _ref.inner_codes())
    valid = {int(c): k for k, c in enumerate(codes.tolist())}
    rng = np.random.default_rng(seed + 16)
    for k in rng.choice(38416, size=200, replace=False):
        assert e.key_of_code(int(codes[k])) == int(k)
    for c in rng.integers(0, 1 << 24, size=4000).tolist() + [1 << (12 + w) for w in range(12)] + [1 << 1, 1 << 2]:
        assert e.key_of_code(int(c)) == valid.get(int(c))
    assert tuple(e.inner_labels()) == labels()
    exact = api("su2plaq.j1.exact:inner_target")
    assert np.array_equal(e.inner_target("step", alpha=0.37, beta=0.61), exact("step", alpha=0.37, beta=0.61))
    assert len(e.full_labels()) == 65250


def test_M16_K2_physical_vectors_obey_gauss_law(seed):
    """`physical_vector(label)` -> (codes, amps) on the 56-qubit register for the 3 closed labels, 3 open-flux labels,
    10 seeded labels and the all-j=1 label (130 321 components): codes sorted and distinct, unit norm (1e-12); decoded with
    the independent `_ref.full_keys` every code is a code word with the link spins of the label and the far end of every
    outer link at its first m value; Gauss residual max_{c,a} ||G^a_c psi|| <= 1e-10 with the independent generators (the
    project's Gauss tolerance, docs/METHODS.md §6; measured 1.5e-15); equal, component by component (1e-12), to the
    M12-locked electric state `j1.exact.physical_state(label)` — no sign anywhere in the codec."""
    e = enc()
    full = e.full_labels()
    rng = np.random.default_rng(seed + 161)
    pick = [full[i] for i in sorted(rng.choice(len(full), size=10, replace=False))]
    closed = [((j,) * 4 + (0.0,) * 8, (0.0,) * 4) for j in ref12.SPINS]
    physical_state = api("su2plaq.j1.exact:physical_state")
    for lab in closed + list(OPEN) + pick + [ALL_ONE]:
        codes, amps = e.physical_vector(lab)
        codes, amps = np.asarray(codes, dtype=np.int64), np.asarray(amps, dtype=np.complex128)
        assert np.all(np.diff(codes) > 0) and abs(np.linalg.norm(amps) - 1) <= 1e-12
        assert int(codes.max()) < 1 << 56
        keys = _ref.full_keys(codes)
        assert keys.min() >= 0
        for i, j in enumerate(lab[0]):
            assert np.all(ref12.J_OF[(keys // 14 ** i) % 14] == j), (lab, i)
        assert np.array_equal(_ref.full_codes(keys), codes)
        assert ref12.gauss_residual(keys, amps) <= 1e-10, lab
        k0, a0 = physical_state(lab)
        k0, a0 = np.asarray(k0, dtype=np.int64), np.asarray(a0, dtype=np.complex128)
        o1, o0 = np.argsort(keys), np.argsort(k0)
        assert np.array_equal(keys[o1], k0[o0]) and np.abs(amps[o1] - a0[o0]).max() <= 1e-12
    assert len(e.physical_vector(ALL_ONE)[0]) == 130321
    assert len(e.physical_vector(closed[0])[0]) == 1 and int(e.physical_vector(closed[0])[0][0]) == 0


def test_M16_K3_layout(seed):
    """`layout_of`: data = register d (24), outer = register o (32, optional), ancilla = everything else (the frame
    qubits f and the scratch qubits a are ancillas: clean before and after); ValueError for a circuit without d[24] or
    with an outer register of another size."""
    e = enc()
    qc = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(32, "o"), QuantumRegister(4, "f"), QuantumRegister(3, "a"))
    lay = e.layout_of(qc)
    assert lay.data == list(range(24)) and lay.outer == list(range(24, 56)) and lay.ancilla == list(range(56, 63))
    lay = e.layout_of(QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(4, "f")))
    assert lay.outer == [] and lay.ancilla == [24, 25, 26, 27]
    with pytest.raises(ValueError):
        e.layout_of(QuantumCircuit(QuantumRegister(16, "d")))
    with pytest.raises(ValueError):
        e.layout_of(QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(16, "o")))


def test_M16_H1_shared_hash_and_frozen_files_untouched():
    """M16 adds files only.  `provenance.code_hash()` is the plan-time value (the constant of M12-H1 and M14-H1), so every
    j_max = 1/2 archive stays valid; no KS-link module is among the evaluator files of `spinnet_j1` in the j_max = 1
    registry (the M13 archive hash cannot depend on M16 code); the j_max = 1/2 encoding registry does not know
    `kslink_j1` (nothing is inserted into a shared table)."""
    assert api("su2plaq.compress.provenance:code_hash")() == HASH_AT_PLAN
    reg = api("su2plaq.j1.compress.registry")
    files = [str(p) for p in reg.evaluator_files("spinnet_j1")]
    assert files and not [f for f in files if "kslink" in f]
    assert "kslink_j1" not in api("su2plaq.encodings.registry").names()
    api("su2plaq.j1.kslink")
