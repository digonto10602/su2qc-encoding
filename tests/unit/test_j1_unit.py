"""Unit tests of su2plaq.j1 (steps 12.0-12.6, prompts/500): small, fixed seeds, float64/complex128."""
import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.exact import spinnet as sn
from su2plaq.j1 import exact
from su2plaq.j1.evaluate import PRUNE_FRACTION_J1, evaluate_j1
from su2plaq.j1.spinnet import SpinNetJ1
from su2plaq.j1.spinnet_circuits import build_UE


@pytest.fixture(scope="module")
def enc():
    return SpinNetJ1()


def test_counts_and_transfer_match():
    for jmax in (0.5, 1.0):
        c = exact.counts(jmax)
        assert c["dim"] == exact.transfer_count(jmax)
        assert c["inner_labels"] == len(sn.inner_labels(jmax))
    assert exact.transfer_count(0.5) == 433 and exact.counts(1.0)["closed"] == 3


def test_class_order_and_split_sums_to_K():
    assert len(exact.CLASS_ORDER) == 16 and exact.CLASS_ORDER[0] == (0, 0, 0, 0) and exact.CLASS_ORDER[1] == (1, 0, 0, 0)
    assert exact.CLASS_ORDER[15] == (1, 1, 1, 1)
    H = exact.class_hamiltonians(1.0)
    assert len(H) == 16 and all(h.shape == (650, 650) and np.allclose(h, h.T, atol=1e-14) for h in H)
    assert np.abs(sum(H) - sn.K_inner(1.0)).max() < 1e-13
    H[0][:] = 0                                   # returned arrays are copies, not the cache
    assert np.abs(exact.class_hamiltonians(1.0)[0]).max() > 0


def test_inner_target_kinds_and_errors():
    n = 650
    UE = exact.inner_target("UE", alpha=0.37)
    assert UE.shape == (n, n) and UE.dtype == np.complex128 and np.abs(UE.conj().T @ UE - np.eye(n)).max() < 1e-13
    s = (1, 0, 1, 0)
    Uc = exact.inner_target("class", beta=0.61, sigma=s)
    assert np.abs(Uc.conj().T @ Uc - np.eye(n)).max() < 1e-12
    for bad in (dict(kind="nonsense", alpha=1.0, beta=1.0), dict(kind="UE"), dict(kind="UB"), dict(kind="UBexact"),
                dict(kind="class", beta=0.5), dict(kind="class", sigma=s), dict(kind="step", beta=0.5)):
        with pytest.raises(ValueError):
            exact.inner_target(**bad)


def test_physical_state_unit_norm_sorted():
    labs = sn.labels(None, 1.0)
    rng = np.random.default_rng(20261104)
    for i in rng.choice(len(labs), size=5, replace=False):
        keys, amps = exact.physical_state(labs[i])
        assert keys.dtype == np.int64 and amps.dtype == np.complex128
        assert np.all(np.diff(keys) > 0) and abs(np.linalg.norm(amps) - 1.0) < 1e-12


def test_codec_roundtrip_and_layout(enc):
    codes = enc.inner_codes()
    assert codes.shape == (650,) and len(set(codes.tolist())) == 650
    labs = enc.inner_labels()
    assert all(enc.label_of_code(enc.code_of_label(l)) == l for l in labs[:50])
    assert enc.label_of_code(int(np.setdiff1d(np.arange(1 << 16), codes)[0])) is None
    d, o, a = QuantumRegister(16, "d"), QuantumRegister(16, "o"), QuantumRegister(2, "a")
    lay = enc.layout_of(QuantumCircuit(a, d, o))
    assert lay.ancilla == [0, 1] and lay.data == list(range(2, 18)) and lay.outer == list(range(18, 34))
    with pytest.raises(ValueError):
        enc.layout_of(QuantumCircuit(QuantumRegister(8, "d")))
    with pytest.raises(ValueError):
        enc.layout_of(QuantumCircuit(d, QuantumRegister(8, "o")))


def test_build_UE_structure_and_errors():
    qc = build_UE(0.37)
    assert qc.num_qubits == 16 and qc.count_ops() == {"p": 8}
    qc = build_UE(0.37, with_outer=True, include_outer_electric=True)
    assert qc.num_qubits == 32 and qc.count_ops() == {"p": 24}
    assert build_UE(0.37, with_outer=True).num_qubits == 32 and build_UE(0.37, with_outer=True).size() == 8
    with pytest.raises(ValueError):
        build_UE(0.37, include_outer_electric=True)


def _regs(outer=False):
    regs = [QuantumRegister(16, "d")] + ([QuantumRegister(16, "o")] if outer else [])
    return QuantumCircuit(*regs)


def test_evaluate_j1_accepts_and_rejects(enc):
    eye = np.eye(650, dtype=complex)
    assert PRUNE_FRACTION_J1 == 0.5
    v = evaluate_j1(_regs(), enc, eye)
    assert v.ok and v.method == "inner_span" and v.n_inputs == 650 and v.extra["gauss"] == "label_space"
    v = evaluate_j1(build_UE(0.37), enc, exact.inner_target("UE", alpha=0.37))
    assert v.ok and v.total_error <= 1e-10
    bad = _regs(); bad.p(1e-6, 0)
    v = evaluate_j1(bad, enc, eye)
    assert not v.ok and 1e-7 < v.block_error < 2e-6
    q = _regs(outer=True); q.cx(0, 16)
    assert evaluate_j1(q, enc, eye).reason == "writes_outer"
    q = _regs(outer=True); q.cz(16, 0)
    with pytest.raises(ValueError):
        evaluate_j1(q, enc, eye, method="inner_span")
    with pytest.raises(ValueError):
        evaluate_j1(_regs(), enc, eye, method="bogus")
    with pytest.raises(ValueError):
        evaluate_j1(_regs(), enc, np.eye(649, dtype=complex))


def test_evaluate_j1_physical_with_outer_electric(enc):
    a = 0.37
    qc = build_UE(a, with_outer=True, include_outer_electric=True)
    v = evaluate_j1(qc, enc, exact.inner_target("UE", alpha=a), method="physical", outer_electric_alpha=a)
    assert v.ok and v.method == "physical" and v.n_inputs == 65250
    with pytest.raises(ValueError):
        evaluate_j1(build_UE(a), enc, exact.inner_target("UE", alpha=a), outer_electric_alpha=a)


def test_build_class_structure_and_errors():
    from su2plaq.j1.spinnet_circuits import build_class
    qc = build_class((0, 0, 0, 0), 0.61)
    assert qc.num_qubits == 16 + 29 and [r.name for r in qc.qregs] == ["d", "a"]
    ops = qc.count_ops()
    assert ops["rz"] >= 1 and set(ops) <= {"x", "h", "rz", "cx", "ccx", "rccx"}
    a, b = build_class((0, 1, 1, 0), 0.2), build_class((0, 1, 1, 0), 0.9)    # skeleton independent of the angle
    assert [(i.operation.name, [a.find_bit(q).index for q in i.qubits]) for i in a.data] == \
        [(i.operation.name, [b.find_bit(q).index for q in i.qubits]) for i in b.data]
    assert build_class((0, 0, 0, 0), 0.1, with_outer=True).num_qubits == 16 + 16 + 29
    with pytest.raises(ValueError):
        build_class((0, 0, 2, 0), 0.1)


def test_class_factor_exact_on_inner_labels(enc):
    from su2plaq.j1.spinnet_circuits import build_class
    sigma, beta = (1, 0, 0, 1), 0.61            # 16 pairs
    v = evaluate_j1(build_class(sigma, beta), enc, exact.inner_target("class", beta=beta, sigma=sigma))
    assert v.ok and v.total_error <= 1e-10
    wrong = evaluate_j1(build_class(sigma, beta), enc, exact.inner_target("class", beta=-beta, sigma=sigma))
    assert not wrong.ok and wrong.block_error > 1e-3


def test_step_layout_and_t_count():
    from su2plaq.j1.metrics import t_bar, t_count
    from su2plaq.j1.spinnet_circuits import build_UB, build_step
    s = build_step(0.37, 0.61)
    ub = build_UB(0.61)
    assert s.num_qubits == 45 and build_step(0.37, 0.61, with_outer=True).num_qubits == 61
    assert s.count_ops()["p"] == 8 and s.size() == ub.size() + 8
    r = t_count(build_UE(0.37), 1e-6)
    assert r["n_rot"] == 8 and r["t_fixed"] == 0 and r["t_total"] > 0
    with pytest.raises(ValueError):                      # skeleton change inside the angle set
        t_bar(lambda a, b: build_UE(a) if a > 1.0 else build_UE(a).copy().compose(build_UE(a)), 1e-6)


def test_t_bar_on_electric_layer():
    from su2plaq.j1.metrics import t_bar
    r = t_bar(lambda a, b: build_UE(a), 1e-6)
    assert len(r["values"]) == 20 and abs(r["mean"] - np.mean(r["values"])) < 1e-9
    assert abs(r["sem"] - np.std(r["values"], ddof=1) / np.sqrt(20)) < 1e-9
