"""Unit tests of su2plaq.j1.lsh (steps 14.1-14.3, prompts/502): site model, codec round trip, K_lsh properties."""
import itertools

import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.exact import spinnet as sn
from su2plaq.j1 import lsh
from su2plaq.j1.lsh import LSHJ1


@pytest.fixture(scope="module")
def enc():
    return LSHJ1()


def test_site_model_small():
    assert len(lsh.VALID_SITES) == 14
    assert lsh.site_flux((1, 0, 1)) == (2, 1, 1)
    assert lsh.site_valid((2, 0, 0)) and not lsh.site_valid((2, 1, 0)) and not lsh.site_valid((0, 0, -1))
    assert lsh.site_loops(1.0, 1.0, 0.0) == (2, 0, 0)
    assert lsh.site_loops(0.5, 0.5, 1.0) == (0, 1, 1)
    with pytest.raises(ValueError):
        lsh.site_loops(0.0, 0.0, 1.0)             # triangle rule violated
    for l in lsh.VALID_SITES:                       # spin triple <-> loop numbers round trip
        n1, n2, n3 = lsh.site_flux(l)
        assert lsh.site_loops(n1 / 2, n2 / 2, n3 / 2) == l


def test_inner_codes_sorted_and_K_basics():
    codes = lsh.inner_codes_sorted()
    assert codes.dtype.kind == "i" and len(codes) == 650 and np.all(np.diff(codes) > 0)
    K = lsh.K_lsh()
    assert K.shape == (650, 650) and np.abs(K - K.T).max() < 1e-14
    K[0, 0] = 99.0                                   # returned copies must not alias the cache
    assert lsh.K_lsh()[0, 0] != 99.0
    assert abs(np.linalg.norm(lsh.K_lsh(), 2) - 2 * np.sqrt(2)) < 1e-10


def test_codec_round_trip(enc):
    labels, codes = enc.inner_labels(), enc.inner_codes()
    assert sorted(codes.tolist()) == lsh.inner_codes_sorted().tolist()
    for lab, c in zip(labels[::17], codes[::17]):
        assert enc.code_of_label(lab) == int(c) and enc.label_of_code(int(c)) == lab
    assert enc.label_of_code(1 << 23) is None and enc.label_of_code(0b10 << 12) is None
    full = enc.full_labels()
    assert len(full) == 65250
    for lab in full[::4001]:
        code = enc.code_of_label(lab)
        assert lsh.is_physical_code(code) and enc.label_of_code(code & 0xFFFFFF) == (lab[0][:4], lab[1])


def test_is_physical_code_rejects(enc):
    c = enc.code_of_label(enc.full_labels()[12345])
    assert lsh.is_physical_code(c)
    assert not lsh.is_physical_code(-1) and not lsh.is_physical_code(1 << 48)
    # high bit without its low bit is not a thermometer code
    bad = 1 << 12
    assert not lsh.is_physical_code(bad)
    # the all-zero code is the vacuum
    assert lsh.is_physical_code(0)
    # flip one inner-site bit: breaks the Abelian Gauss law or a thermometer rule for every single-bit flip of the data part of 0
    assert not any(lsh.is_physical_code(1 << b) for b in range(24))


def test_layout_of(enc):
    a, o, d = QuantumRegister(2, "a"), QuantumRegister(24, "o"), QuantumRegister(24, "d")
    lay = enc.layout_of(QuantumCircuit(d, a, o))
    assert lay.data == list(range(24)) and lay.ancilla == [24, 25] and lay.outer == list(range(26, 50))
    with pytest.raises(ValueError):
        enc.layout_of(QuantumCircuit(QuantumRegister(16, "d")))
    with pytest.raises(ValueError):
        enc.layout_of(QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(16, "o")))


def test_inner_target_is_shared(enc):
    from su2plaq.j1 import exact
    assert np.array_equal(enc.inner_target("UE", alpha=0.37), exact.inner_target("UE", 0.37))
