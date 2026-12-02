"""M13-P1, V1, V2, V3, V4 — evaluation of candidate programs and circuits in the j_max = 1 loop (prompts/501 §2.3-2.4, steps
13.3-13.4; docs/METHODS.md §9, §14.10).

A candidate is ONE program file with `build(spec) -> Builder`; it is built in a separate worker process
(`python -m su2plaq.j1.compress.evaluate --worker`), may import only numpy, qiskit, the standard maths modules and the j_max = 1
oracle and builder, and is judged by the M12 block evaluator `evaluate_j1` on all 650 valid data codes at the nominal angle
pair and (full mode) the two alternate pairs with one gate skeleton.  Validity rule = docs/METHODS.md §6:
total_error <= 1e-10, Gauss residual <= 1e-10, clean ancillas, allowed gates only, at most 62 qubits, 300 s per evaluation.

Costs measured by the planner on the loaded machine (prototype under scratch/planner/j1/shim2, commit 26d3dc2): 8-9 s fixed
per worker process (class tables), 5-14 s per verdict of a 50 000-CX step, 64 s for a full evaluation of the general
program, peak RSS 0.4 GB (parent) + 0.4 GB (worker)."""
import dataclasses
import hashlib

import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m13 import _progs

ENC = "spinnet_j1"


def _j1(mod):
    return api("su2plaq.j1.compress." + mod)


def _spec(kind="step", sigma=None):
    return _j1("spec").default_spec(ENC, kind, sigma)


def _sn():
    return api("su2plaq.j1.spinnet_circuits")


def _lm(qc):
    return api("su2plaq.metrics.logical:logical_metrics")(qc)


def _write(tmp_path, name, text):
    f = tmp_path / f"{name}.py"
    f.write_text(text)
    return f


def test_M13_P1_program_contract_and_sandbox(tmp_path):
    """`scan_source`: header of a good program; every forbidden import (os, production circuit modules, the SHARED builder,
    the exact module, relative imports), a call of `open`, a missing SUMMARY or FAMILY is a ContractError.
    `evaluate_program` (kind 'UE', full mode): the eight-phase program is valid at the three angle pairs with measured
    metrics (0 CX, 8 rotations, 32 qubits = 16 data + 16 outer); a program using the oracle is valid and its DISCOVERY line
    is returned; statically bad programs -> reason 'contract'; a build that returns something else than the j_max = 1
    Builder -> 'contract'; a build that raises -> 'build_error'; the wrong sign -> invalid with error > 1e-3; an
    angle-dependent skeleton -> 'skeleton'.  The result carries the sha256 of the program bytes and of the spec."""
    JE = _j1("evaluate")
    sp = _spec("UE")
    hdr = JE.scan_source(_progs.UE_ORACLE)
    assert hdr["family"] == "T6" and hdr["parent"] is None and hdr["summary"].startswith("electric layer") and len(hdr["discoveries"]) == 1
    for name, text in _progs.BAD.items():
        with pytest.raises(JE.ContractError):
            JE.scan_source(text)
        r = JE.evaluate_program(_write(tmp_path, name, text), sp, "full")
        assert not r.valid and r.reason == "contract" and r.verdict is None, name
    f = _write(tmp_path, "lin", _progs.UE_LINEAR)
    r = JE.evaluate_program(f, sp, "full")
    assert r.valid and r.reason == "ok" and r.mode == "full" and r.skeleton_equal and len(r.verdicts_alt) == 2
    assert r.verdict.ok and r.verdict.certified and r.verdict.total_error <= 1e-10 and all(v.ok for v in r.verdicts_alt)
    assert r.program_sha256 == hashlib.sha256(f.read_bytes()).hexdigest() and r.spec_sha256 == sp.sha256()
    m = r.metrics
    assert m["measured"] and (m["cx"], m["n_rot"], m["t_fixed"], m["qubits"]) == (0, 8, 0, 32) and m["t_eps"] > 8 * 50
    t = JE.evaluate_program(f, sp, "trial")
    assert t.valid and t.mode == "trial" and t.verdicts_alt == [] and not t.metrics["measured"]
    r = JE.evaluate_program(_write(tmp_path, "oracle", _progs.UE_ORACLE), sp, "full")
    assert r.valid and r.metrics["n_rot"] == 8 and any("thermometer" in d for d in r.discoveries)
    r = JE.evaluate_program(_write(tmp_path, "ret", _progs.RUNTIME_BAD["returns_circuit"]), sp, "full")
    assert not r.valid and r.reason == "contract"
    r = JE.evaluate_program(_write(tmp_path, "raises", _progs.RUNTIME_BAD["raises"]), sp, "full")
    assert not r.valid and r.reason == "build_error" and "boom" in r.message
    r = JE.evaluate_program(_write(tmp_path, "wrong", _progs.UE_WRONG), sp, "full")
    assert not r.valid and r.reason != "ok" and r.verdict.block_error > 1e-3
    r = JE.evaluate_program(_write(tmp_path, "skel", _progs.UE_SKELETON), sp, "full")
    assert not r.valid and r.reason == "skeleton" and r.skeleton_equal is False
    with pytest.raises(ValueError):
        JE.evaluate_program(f, sp, "fast")


@pytest.mark.parametrize("s", [0, 6, 15])
def test_M13_V1_general_program_on_class_factors(s, tmp_path):
    """The general seed program (`loop.general_program_path`: a generative program, a few kB) evaluated on ONE class factor
    (kind 'class', sigma = s; trial mode): valid, and its CX count, fixed T count, rotation count and qubit count equal those
    of the production M12 circuit `build_class(sigma, beta, with_outer=True)` (the seed IS the general circuit)."""
    JE, L = _j1("evaluate"), _j1("loop")
    path = L.general_program_path(tmp_path)
    assert path == tmp_path / "compress" / "programs" / ENC / "seed" / "000-general.py" and path.stat().st_size < 20_000
    sp = _spec("class", s)
    r = JE.evaluate_program(path, sp, "trial")
    assert r.valid and r.verdict.total_error <= 1e-10 and r.verdict.n_inputs in (650, 65250)
    qc = _sn().build_class(ref12.CLASS_ORDER[s], sp.beta, with_outer=True)
    lm = _lm(qc)
    assert (r.metrics["cx"], r.metrics["t_fixed"], r.metrics["n_rot"]) == (lm["cx"], lm["t_fixed"], lm["n_rot"])
    assert r.metrics["qubits"] == qc.num_qubits


@pytest.mark.slow
def test_M13_V2_general_program_is_the_general_step(tmp_path):
    """The general seed program on the loop target (kind 'step', FULL mode: three angle pairs, measured T): valid; its
    counts equal the production `build_step(alpha, beta, with_outer=True)` (CX, fixed T, rotations, qubits) and its T count
    equals `j1.metrics.t_count` of that circuit.  The program handles the kinds UE and UB as well (trial)."""
    JE, L = _j1("evaluate"), _j1("loop")
    path = L.general_program_path(tmp_path)
    sp = _spec()
    r = JE.evaluate_program(path, sp, "full")
    assert r.valid and r.skeleton_equal and len(r.verdicts_alt) == 2 and r.wall_s <= 300.0
    assert max(v.total_error for v in [r.verdict, *r.verdicts_alt]) <= 1e-10
    qc = _sn().build_step(sp.alpha, sp.beta, with_outer=True)
    lm = _lm(qc)
    m = r.metrics
    assert (m["cx"], m["t_fixed"], m["n_rot"], m["qubits"]) == (lm["cx"], lm["t_fixed"], lm["n_rot"], qc.num_qubits)
    assert m["measured"] and m["t_eps"] == api("su2plaq.j1.metrics:t_count")(qc, 1e-6)["t_total"]
    for kind in ("UE", "UB"):
        assert JE.evaluate_program(path, _spec(kind), "trial").valid, kind


def _class_circuit(s, beta, extra=0):
    qc = _sn().build_class(ref12.CLASS_ORDER[s], beta, with_outer=True)
    if extra:
        qc.add_register(QuantumRegister(extra, "more"))
    return qc


@pytest.mark.parametrize("case", ["good", "minus_beta", "other_class", "perturbed", "writes_outer", "dirty_ancilla", "too_many_qubits",
                                  "disallowed_gate", "budget"])
def test_M13_V3_evaluate_circuit_rejections(case):
    """`evaluate_circuit(qc, spec, 'trial')` on the class factor s = 3 (production circuit with the outer register): accepted
    as built; rejected: beta -> -beta and the circuit of another class (error > 1e-3), one extra phase of 1e-6 on d[0]
    (total_error in (1e-7, 2e-6): the operator-norm error of one phase theta on one bit after the best global phase is
    2 sin(theta / 4) = 5e-7, four orders above the tolerance, so the tolerance is not vacuous), a bit flip on an outer qubit,
    an ancilla left in |1>, more than 62 qubits (reason 'max_qubits', no simulation), a gate outside the allowed set
    (reason 'disallowed_gate' although the circuit is exact), and a spent time budget (reason 'eval_budget')."""
    JE = _j1("evaluate")
    s = 3
    sp = _spec("class", s)
    qc = _class_circuit(s, sp.beta)
    assert qc.num_qubits <= 62 and [r.name for r in qc.qregs][:2] == ["d", "o"]
    if case == "good":
        r = JE.evaluate_circuit(qc, sp, "trial")
        assert r.valid and r.reason == "ok" and r.verdict.total_error <= 1e-10 and r.metrics["cx"] == _lm(qc)["cx"]
        return
    if case == "minus_beta":
        r = JE.evaluate_circuit(_class_circuit(s, -sp.beta), sp, "trial")
        assert not r.valid and r.verdict.block_error > 1e-3
    elif case == "other_class":
        r = JE.evaluate_circuit(_class_circuit(5, sp.beta), sp, "trial")
        assert not r.valid and r.verdict.block_error > 1e-3
    elif case == "perturbed":
        qc.p(1e-6, 0)
        r = JE.evaluate_circuit(qc, sp, "trial")
        assert not r.valid and 1e-7 < r.verdict.total_error < 2e-6
    elif case == "writes_outer":
        qc.x(16)
        r = JE.evaluate_circuit(qc, sp, "trial")
        assert not r.valid
    elif case == "dirty_ancilla":
        qc.x(qc.num_qubits - 1)
        r = JE.evaluate_circuit(qc, sp, "trial")
        assert not r.valid
    elif case == "too_many_qubits":
        big = _class_circuit(s, sp.beta, extra=63 - qc.num_qubits)
        assert big.num_qubits == 63
        r = JE.evaluate_circuit(big, sp, "trial")
        assert not r.valid and r.reason == "max_qubits" and r.verdict is None
    elif case == "disallowed_gate":
        qc.y(0)
        qc.y(0)
        r = JE.evaluate_circuit(qc, sp, "trial")
        assert not r.valid and r.reason == "disallowed_gate"
    elif case == "budget":
        r = JE.evaluate_circuit(qc, dataclasses.replace(sp, eval_budget_s=1e-3), "trial")
        assert not r.valid and r.reason == "eval_budget" and r.verdict is None
    assert r.reason != "ok"


def test_M13_V4_full_mode_alternate_pairs():
    """Full mode on the electric layer (kind 'UE'), circuits given directly: valid with the two alternates; an alternate
    built at the wrong angle -> reason 'alt_angles:...'; an alternate with a different skeleton -> 'skeleton'."""
    JE = _j1("evaluate")
    sp = _spec("UE")
    build = lambda a: _sn().build_UE(a, with_outer=True)
    alts = [build(a) for a, _ in sp.alt_angles]
    r = JE.evaluate_circuit(build(sp.alpha), sp, "full", alt_circuits=alts)
    assert r.valid and len(r.verdicts_alt) == 2 and r.skeleton_equal and r.metrics["measured"]
    r = JE.evaluate_circuit(build(sp.alpha), sp, "full", alt_circuits=[alts[0], build(0.5)])
    assert not r.valid and r.reason.startswith("alt_angles")
    odd = alts[1].copy()
    odd.x(0)
    odd.x(0)
    r = JE.evaluate_circuit(build(sp.alpha), sp, "full", alt_circuits=[alts[0], odd])
    assert not r.valid and r.reason == "skeleton" and r.skeleton_equal is False
