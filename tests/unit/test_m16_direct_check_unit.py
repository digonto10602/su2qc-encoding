"""Helpers of scripts/m16_direct_check.py (step 16.10): cache key, reference T_ref^T (V (x) 1) T_ref, assembly on tiny chunks."""
import importlib.util
import pathlib

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def dc():
    spec = importlib.util.spec_from_file_location("m16_direct_check", ROOT / "scripts" / "m16_direct_check.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def setup():
    from su2plaq.j1.kslink import KSLinkJ1
    from su2plaq.j1.spinnet import SpinNetJ1
    return KSLinkJ1(), SpinNetJ1().inner_labels()


def test_chunk_key_depends_on_content_not_on_the_commit(dc, setup):
    from su2plaq.j1 import kslink_circuits as kc
    enc, _ = setup
    codes = enc.inner_codes()
    d1, d2, d3 = (dc.circuit_digest(kc.build_UE(a)) for a in (0.37, 0.37, 0.38))
    assert d1 == d2 != d3
    k = dc.chunk_key(d1, codes[:64])
    assert k == dc.chunk_key(d2, codes[:64]) and len(k) == 24
    assert k != dc.chunk_key(d3, codes[:64]) and k != dc.chunk_key(d1, codes[64:128]) and k != dc.chunk_key(d1, codes[:64], cap=10)
    assert dc.ranges(10, 4) == [(0, 4), (4, 8), (8, 10)]


def test_reference_matches_independent_electric_reference(dc, setup):
    from tests.acceptance.m16 import _ref
    enc, labels = setup
    a, b = 0.37, 0.61
    ref = dc.Reference(enc.inner_target("step", alpha=a, beta=b), labels)
    keys = np.array([0, 17, 1234, 20000, 38415])
    got = ref.columns(keys).toarray()
    want = _ref.reference_columns("step", keys, alpha=a, beta=b)
    assert np.abs(got - want).max() <= 1e-9                # both exact up to Krylov / matrix-exponential rounding
    wrong = dc.Reference(enc.inner_target("step", alpha=a, beta=-b), labels).columns(keys).toarray()
    assert np.abs(wrong - want).max() > 1e-3


def test_lift_refuses_a_target_that_changes_a_corner_spin(dc, setup):
    enc, labels = setup
    T, lab_of, kap_of = dc.frame_matrix(labels)
    assert T.shape == (38416, 38416) and len(np.unique(lab_of * 4096 + kap_of)) == 38416
    V = np.eye(650, dtype=complex)
    other = next(i for i, lab in enumerate(labels) if lab[1] != labels[0][1])
    V[0, other] = 1e-3
    with pytest.raises(ValueError):
        dc.lift(V, lab_of, kap_of, labels)


def test_assemble_on_tiny_chunks_finds_the_error_and_the_phase(dc, setup, tmp_path):
    """UE circuit (a global phase and the electric phases) simulated on 3 chunks of 40 codes: error ~ 1e-15, leak 0; the same
    files against the wrong angle give an error of order one."""
    from su2plaq.j1 import kslink_circuits as kc
    enc, labels = setup
    codes = enc.inner_codes()
    qc = kc.build_UE(0.37)
    qc.global_phase += 0.3
    digest = dc.circuit_digest(qc)
    files = []
    for i, (s, e) in enumerate(dc.ranges(120, 40)):
        s, e = s + 5000 * i, e + 5000 * i
        key = dc.chunk_key(digest, codes[s:e])
        p = dc.chunk_path(tmp_path, i, key)
        meta = dc.simulate_chunk(qc, codes, s, e, key, p)
        assert p.exists() and meta["n_amps"] >= 40 and meta["wall_s"] >= 0
        files.append((s, e, p))
    res = dc.assemble(files, enc.inner_target("UE", alpha=0.37), labels, codes)
    assert res["n_inputs"] == 120 and res["error"] <= 1e-12 and res["leak"] <= 1e-12 and res["dropped_quadrature"] <= 1e-12
    assert res["error_chunk_max"] <= res["error"] + 1e-15 <= res["error_chunk_quadrature"] + 2e-15
    assert abs(complex(*res["phase"])) == pytest.approx(1.0)
    bad = dc.assemble(files, enc.inner_target("UE", alpha=0.9), labels, codes)
    assert bad["error"] > 0.1
