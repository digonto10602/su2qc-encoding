"""M14-K2, K3, H1 — the LSH register at j_max = 1 (prompts/502 §3.2, step 14.3; docs/METHODS.md §14.11).

24 data qubits (four 'in' sites) + 24 outer qubits (four 'out' sites), thermometer code per loop number: bit 3c + k =
[l_k >= 1], bit 12 + 3c + k = [l_k = 2] (outer: + 24).  A physical state is one 48-bit computational-basis code.  Exact
(integer) checks only.  Peak RSS < 1 GB; about 10 s."""
import numpy as np
from qiskit import QuantumCircuit, QuantumRegister

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m14 import _ref

HASH_AT_PLAN = "99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37"   # provenance.code_hash() at commit e40e917 (= at 837ceae)


def _enc():
    return api("su2plaq.j1.lsh:LSHJ1")()


def test_M14_K2_inner_codec():
    """650 inner labels <-> 650 distinct 24-bit data codes (rule recomputed by `_ref.code_of_label`), in the order of
    `exact.spinnet.inner_labels(1.0)`; `label_of_code` inverts `code_of_label` and is None on every other pattern (all
    single-bit neighbours of the valid codes and 100 000 seeded random patterns are tried); in a valid code a high bit implies
    its low bit; the 47 labels with all j <= 1/2 have codes < 4096 equal to the j_max = 1/2 LSH codes
    (docs/METHODS-lsh.md L2: bit 3c + k = l_k)."""
    enc = _enc()
    labels = api("su2plaq.exact.spinnet:inner_labels")(1.0)
    assert (enc.name, enc.jmax, enc.n_data, enc.n_outer) == ("lsh_j1", 1.0, 24, 24)
    assert list(enc.inner_labels()) == list(labels)
    codes = np.asarray(enc.inner_codes())
    assert codes.dtype.kind == "i" and codes.shape == (650,) and len(set(codes.tolist())) == 650
    assert codes.tolist() == [_ref.code_of_label(lab) for lab in labels]
    assert all(enc.code_of_label(lab) == int(c) and enc.label_of_code(int(c)) == lab for lab, c in zip(labels, codes))
    valid = set(codes.tolist())
    assert all(((c >> 12) & ~c & 0xFFF) == 0 for c in valid)
    rng = np.random.default_rng(20261104)
    probe = {int(c) ^ (1 << b) for c in codes for b in range(24)} | set(rng.integers(0, 1 << 24, size=100_000).tolist())
    assert all((enc.label_of_code(c) is None) == (c not in valid) for c in probe)
    half = [lab for lab in labels if max(lab[0]) <= 0.5]
    assert len(half) == 47
    for lab in half:
        ins, _ = _ref.label_sites(lab)
        assert enc.code_of_label(lab) == sum(l[k] << (3 * c + k) for c, l in enumerate(ins) for k in range(3)) < 4096


def test_M14_K3_physical_codes_gauss_law_and_layout():
    """65 250 physical states = 65 250 distinct 48-bit codes in the order of `exact.spinnet.labels(None, 1.0)` (500 seeded
    ones recomputed); as a SET they are exactly the codes that are site-valid and obey the Abelian Gauss law on the four
    inner and the four virtual links, enumerated in LSH variables only (`_ref.physical_codes`): the flux cap plus the Abelian
    Gauss law IS the Gauss-law space at j_max = 1.  The data part of each is one of the 650 inner codes; 19 144 distinct outer
    parts.  `is_physical_code` agrees with `_ref.is_physical` on physical codes, their single-bit neighbours and seeded
    random patterns.  Registers by name: data `d` (24), outer `o` (24), every other register ancilla."""
    enc = _enc()
    L = api("su2plaq.j1.lsh")
    labels = api("su2plaq.exact.spinnet:labels")(None, 1.0)
    codes = np.asarray(enc.physical_codes(), dtype=np.int64)
    assert codes.shape == (_ref.N_PHYSICAL,) == (ref12.COUNTS_J1["dim"],) and len(np.unique(codes)) == 65250
    rng = np.random.default_rng(20261104)
    pick = rng.choice(65250, size=500, replace=False)
    assert all(int(codes[i]) == _ref.code_of_label(labels[i]) for i in pick)
    assert np.array_equal(np.sort(codes), _ref.physical_codes())
    assert set((codes & 0xFFFFFF).tolist()) == set(np.asarray(enc.inner_codes()).tolist())
    assert len(np.unique(codes >> 24)) == 19144
    probe = [int(c) for c in codes[pick[:200]]]
    probe += [c ^ (1 << b) for c in probe[:60] for b in range(48)] + [int(x) for x in rng.integers(0, 1 << 48, size=2000)]
    assert all(bool(L.is_physical_code(c)) == _ref.is_physical(c) for c in probe)
    assert sum(_ref.is_physical(c) for c in probe) > 200                # some neighbours are physical (outer legs have no Gauss law)
    a, o, d = QuantumRegister(3, "a"), QuantumRegister(24, "o"), QuantumRegister(24, "d")
    lay = enc.layout_of(QuantumCircuit(a, o, d))
    assert lay.ancilla == [0, 1, 2] and lay.outer == list(range(3, 27)) and lay.data == list(range(27, 51))
    lay = enc.layout_of(QuantumCircuit(QuantumRegister(24, "d")))
    assert lay.data == list(range(24)) and lay.outer == [] and lay.ancilla == []


def test_M14_H1_shared_evaluator_files_untouched():
    """M14 adds `su2plaq/j1/lsh.py` and `su2plaq/j1/lsh_circuits.py` and edits none of the 21 shared evaluator files:
    `provenance.code_hash()` is the value at plan time (the same constant as M12-H1), so every j_max = 1/2 archive stays
    current (docs/METHODS.md §12.2)."""
    assert api("su2plaq.compress.provenance:code_hash")() == HASH_AT_PLAN
