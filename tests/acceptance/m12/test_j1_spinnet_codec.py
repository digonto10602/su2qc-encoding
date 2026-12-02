"""M12-K1, K2, H1 — spin-network register at j_max = 1 (prompts/500 §4 step 12.4; docs/METHODS.md §14.4).

Thermometer (Gray) code, two qubits per label: link l in {b, r, t, l} at data qubits (l, 8 + l) = ([j >= 1/2], [j = 1]);
corner c at (4 + c, 12 + c) = ([floor(J_c) >= 1], [floor(J_c) = 2]); outer link k at outer qubits (k, 8 + k).  The low
bits are exactly the 8 data qubits of the j_max = 1/2 register (docs/METHODS-spinnet.md §1).  Peak RSS < 0.3 GB."""
import numpy as np
from qiskit import QuantumCircuit, QuantumRegister

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref

HASH_AT_PLAN = "99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37"   # provenance.code_hash() at commit e40e917


def _enc():
    return api("su2plaq.j1.spinnet:SpinNetJ1")()


def test_M12_K1_inner_codec():
    """650 inner labels <-> 650 distinct 16-bit data codes by the thermometer rule (recomputed by `_ref.inner_code`), in the
    order of `exact.spinnet.inner_labels(1.0)`; `label_of_code` inverts `code_of_label` and returns None on every other
    16-bit pattern (64 886 don't-care codes); in every valid code a high bit implies its low bit; the 47 labels with all
    j <= 1/2 have codes < 256 equal to the j_max = 1/2 codes sum [j = 1/2] 2^l + sum [J = 1] 2^(4+c)."""
    enc = _enc()
    labels = api("su2plaq.exact.spinnet:inner_labels")(1.0)
    assert (enc.name, enc.jmax, enc.n_data, enc.n_outer) == ("spinnet_j1", 1.0, 16, 16)
    assert list(enc.inner_labels()) == list(labels)
    codes = np.asarray(enc.inner_codes())
    assert codes.dtype.kind == "i" and codes.shape == (650,) and len(set(codes.tolist())) == 650
    assert codes.tolist() == [_ref.inner_code(lab) for lab in labels]
    assert all(enc.code_of_label(lab) == int(c) and enc.label_of_code(int(c)) == lab for lab, c in zip(labels, codes))
    valid = set(codes.tolist())
    assert sum(1 for c in range(1 << 16) if enc.label_of_code(c) is None) == (1 << 16) - 650
    assert all(((c >> 8) & ~c & 0xFF) == 0 for c in valid)
    half = [lab for lab in labels if max(lab[0]) <= 0.5]
    assert len(half) == 47
    for js, Js in half:
        want = sum(int(j == 0.5) << l for l, j in enumerate(js)) + sum(int(J == 1.0) << (4 + c) for c, J in enumerate(Js))
        assert enc.code_of_label((js, Js)) == want < 256


def test_M12_K2_physical_codes_and_layout():
    """65 250 physical states = 65 250 distinct 32-bit unit codes in the order of `exact.spinnet.labels(None, 1.0)`; the data
    part of each is a valid inner code; 3281 distinct outer patterns; registers: data `d` (16), outer `o` (16), ancillas
    after, in any register order of the circuit (`layout_of`)."""
    enc = _enc()
    labels = api("su2plaq.exact.spinnet:labels")(None, 1.0)
    codes = np.asarray(enc.physical_codes(), dtype=np.int64)
    assert codes.shape == (65250,) and len(np.unique(codes)) == 65250
    pick = np.random.default_rng(20261104).choice(65250, size=500, replace=False)
    assert all(int(codes[i]) == _ref.full_code(labels[i]) for i in pick)
    assert set((codes & 0xFFFF).tolist()) == set(np.asarray(enc.inner_codes()).tolist())
    assert len(np.unique(codes >> 16)) == 3281
    a, o, d = QuantumRegister(3, "a"), QuantumRegister(16, "o"), QuantumRegister(16, "d")
    lay = enc.layout_of(QuantumCircuit(a, o, d))
    assert lay.ancilla == [0, 1, 2] and lay.outer == list(range(3, 19)) and lay.data == list(range(19, 35))
    lay = enc.layout_of(QuantumCircuit(QuantumRegister(16, "d")))
    assert lay.data == list(range(16)) and lay.outer == [] and lay.ancilla == []


def test_M12_H1_shared_evaluator_files_untouched():
    """M12 adds modules under `su2plaq/j1/` and edits none of the 21 shared evaluator files: `provenance.code_hash()` is the
    value at plan time, so every j_max = 1/2 archive entry stays current (docs/METHODS.md §12.2).  A later plan that has to
    edit a shared file must replace this test together with a replay (§12.3)."""
    assert api("su2plaq.compress.provenance:code_hash")() == HASH_AT_PLAN
