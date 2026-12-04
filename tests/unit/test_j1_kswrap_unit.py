"""Unit tests of su2plaq.j1.kswrap registry / spec / robust / core / builder / oracle / evaluate (prompts/505 steps 17.3-17.5).

Small inputs: the stand-in core is the general M13 spin-network program (kind UE and one class factor), dummy circuits for the checks that
need no simulation.  Nothing writes into the real tree (pin tests use a temporary root; a test checks the real pin file is untouched)."""
import hashlib
import json
import shutil

import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.compress import provenance as P
from su2plaq.compress import robust as RB
from su2plaq.j1 import exact
from su2plaq.j1 import kslink_circuits as kc
from su2plaq.j1 import spinnet_circuits as SC
from su2plaq.j1.compress.seeds import GENERAL_PROGRAM
from su2plaq.j1.kswrap import builder as KB
from su2plaq.j1.kswrap import compose as CMP
from su2plaq.j1.kswrap import core as KC
from su2plaq.j1.kswrap import evaluate as KE
from su2plaq.j1.kswrap import oracle as KO
from su2plaq.j1.kswrap import registry as KR
from su2plaq.j1.kswrap import robust as KRB
from su2plaq.j1.kswrap import spec as KS

ENC = "kslink_j1"
REAL_PIN = P.ROOT / KC.PIN_FILE


@pytest.fixture(autouse=True)
def _real_pin_untouched():
    before = REAL_PIN.exists() and REAL_PIN.read_bytes()
    yield
    assert (REAL_PIN.exists() and REAL_PIN.read_bytes()) == before, "a test wrote the real KS-link pin file"


def _spec(**kw):
    return KS.default_spec(ENC, kw.pop("kind", "UE"), kw.pop("sigma", None), core_sha256=hashlib.sha256(GENERAL_PROGRAM.encode()).hexdigest())


# ------------------------------------------------------------------------------------------------ registry and spec
def test_registry_tables_come_from_the_register_modules():
    i = KR.info(ENC)
    assert dict(i.registers)["corner2"] == tuple(kc.CORNER_WIRES[2][0]) + tuple(kc.CORNER_WIRES[2][1])
    assert dict(i.registers)["link3"] == (9, 10, 11, 21, 22, 23) and len(i.registers) == 8
    with pytest.raises(ValueError, match="unknown KS wrap"):
        KR.info("lsh_j1")
    files = KR.evaluator_files(ENC)
    assert len(files) == len(set(files)) and all(f.exists() for f in files)
    assert KR.code_hash(ENC) == KR.code_hash(ENC)


def test_evaluator_files_missing_file_is_an_error(monkeypatch):
    monkeypatch.setattr(KR, "KSWRAP_FILES", KR.KSWRAP_FILES + ("no_such_module.py",))
    with pytest.raises(FileNotFoundError, match="no_such_module"):
        KR.evaluator_files(ENC)


def test_spec_hash_roundtrip_and_validation():
    sp = _spec(kind="class", sigma=3)
    assert sp.to_dict()["sigma"] == 3 and KS.KSWrapSpec(**{**sp.to_dict(), "alt_angles": tuple(map(tuple, sp.alt_angles))}).sha256() == sp.sha256()
    assert sp.with_angles(0.5, 0.25).sha256() != sp.sha256() and sp.with_angles(0.37, 0.61).sha256() == sp.sha256()
    assert KS.KSWrapSpec(encoding=ENC, kind="step", alpha=0.1, beta=0.2, max_qubits=30).peak_qubit_cap() == 30
    for bad in (dict(kind="class", sigma=True), dict(kind="class", sigma=-1)):
        with pytest.raises(ValueError):
            KS.KSWrapSpec(encoding=ENC, alpha=0.37, beta=0.61, **bad)
    with pytest.raises(ValueError):
        KS.KSWrapSpec(encoding="nope", kind="step", alpha=0.1, beta=0.2)
    with pytest.raises(ValueError):
        KS.default_spec("lsh_j1")


# ------------------------------------------------------------------------------------------------ robust
def _circs(f, pairs):
    out = []
    for a, b in pairs:
        qc = QuantumCircuit(1)
        for th in f(a, b):
            qc.rz(th, 0)
        out.append(qc)
    return out


def test_linear_or_constant_errors_three_pairs_and_constants():
    pairs = [*RB.ANGLE_SET, (0.37, 0.61)]
    ok = _circs(lambda a, b: [0.5 * a, 0.3, 0.0, a + b], pairs)
    assert KRB.linear_or_constant(ok, pairs) == (True, "ok", 1)
    # the gate check of the plan uses the first three pairs only
    assert KRB.linear_or_constant(ok[:3], pairs[:3])[::2] == (True, 1)
    ok_, why, n = KRB.linear_or_constant(_circs(lambda a, b: [a * b], pairs), pairs)
    assert ok_ is False and "gate parameter 0" in why and n == 0
    with pytest.raises(ValueError, match="circuits for"):
        KRB.linear_or_constant(ok[:5], pairs)
    ragged = list(ok)
    ragged[3] = _circs(lambda a, b: [0.1], pairs[:1])[0]
    with pytest.raises(ValueError, match="different numbers"):
        KRB.linear_or_constant(ragged, pairs)
    near = _circs(lambda a, b: [0.3 + (1e-13 if a > 1 else 0.0)], pairs)             # spread 1e-13 <= CONST_TOL: still constant
    assert KRB.linear_or_constant(near, pairs)[::2] == (True, 1)
    far = _circs(lambda a, b: [0.3 + (1e-11 if a > 1 else 0.0)], pairs)              # spread 1e-11 > CONST_TOL and not linear
    assert KRB.linear_or_constant(far, pairs)[0] is False


# ------------------------------------------------------------------------------------------------ core: pin, verdict
def _m13_copy(tmp_path):
    for rel in ("compress/archive/spinnet_j1", "results/compress/spinnet_j1", "compress/programs/spinnet_j1"):
        shutil.copytree(P.ROOT / rel, tmp_path / rel)


def test_pin_in_a_temporary_root_equals_the_lsh_pin_but_for_the_encoding(tmp_path):
    with pytest.raises(RuntimeError, match="milestone-13"):
        KC.pin(tmp_path)                                         # not a git repository: no tag
    with pytest.raises((FileNotFoundError, ValueError)):
        KC.pin(tmp_path, require_tag=False)                      # no M13 archive there
    assert not (tmp_path / KC.PIN_FILE).exists()
    _m13_copy(tmp_path)
    rec = KC.pin(tmp_path, require_tag=False)
    assert (tmp_path / KC.PIN_FILE).exists() and KC.pinned(tmp_path) == rec and set(rec) == set(KC.PIN_FIELDS)
    lsh = json.loads((P.ROOT / "compress/specs/lsh_j1-core.json").read_text())
    assert rec["encoding"] == ENC and lsh["encoding"] == "lsh_j1" and {k: v for k, v in rec.items() if k != "encoding"} == {k: v for k, v in lsh.items() if k != "encoding"}
    with pytest.raises(FileExistsError):
        KC.pin(tmp_path, require_tag=False)
    assert KC.choose(tmp_path) == rec
    with pytest.raises(FileNotFoundError, match="not pinned"):
        KC.pinned(tmp_path / "other")


def test_core_verdict_is_memoised_and_keyed_by_the_spec():
    qc = SC.build_UE(0.37)
    sp = _spec()
    v = KC.core_verdict(qc, sp)
    assert v.ok and v.method == "inner_span" and KC.core_verdict(qc, sp) is v
    assert KC.core_verdict(qc, sp.with_angles(0.5, 0.61)) is not v                       # another alpha is another verdict
    bad = KC.core_verdict(SC.build_UE(0.41), sp)                                         # a core for another angle is judged, not refused
    assert not bad.ok and bad.total_error > 1e-3


# ------------------------------------------------------------------------------------------------ builder
def test_builder_registers_core_wires_on_ancillas_and_sealing(monkeypatch):
    sp = _spec(kind="class", sigma=0)
    b = KB.Builder(sp)
    assert b.reg("link0") == [0, 1, 2, 12, 13, 14] and b.reg("corner1") == [2, 14, 4, 16] and b.core_calls == 0
    core = SC.build_class(exact.CLASS_ORDER[0], sp.beta)
    KB.set_core(sp, core)
    with pytest.raises(KB.BuilderError, match="distinct"):
        KB.Builder(sp).core([0] * 16)
    with pytest.raises(KB.BuilderError, match="integer wires"):
        KB.Builder(sp).core([True] + list(range(1, 16)))
    with pytest.raises(KB.BuilderError, match="integer wires"):
        KB.Builder(sp).core(list(range(16)) + [3.0])
    b2 = KB.Builder(sp)
    anc = b2.alloc(2, "a")
    b2.core(list(range(14)) + anc)                                                       # two core data qubits on ancillas
    assert b2.core_calls == 1 and b2.circuit().num_qubits == 26 + core.num_qubits - 16
    monkeypatch.setattr(KB, "_SEALED", True)
    with pytest.raises(KB.BuilderError, match="may not install"):
        KB.set_core(sp, core)
    monkeypatch.setattr(KB, "_SEALED", False)
    other = KS.default_spec(ENC, "UE", core_sha256="b" * 64)                               # no core installed for this spec
    with pytest.raises(KB.BuilderError, match="no core installed"):
        KB.Builder(other).core(list(range(16)))


# ------------------------------------------------------------------------------------------------ oracle
def test_oracle_tables_are_read_only_and_consistent():
    sp = _spec(kind="class", sigma=2)
    assert not KO.codes(sp).flags.writeable and not KO.core_codes(sp).flags.writeable and not KO.corner_spins(sp).flags.writeable
    assert not KO.target(sp).flags.writeable and KO.target(sp).shape == (650, 650) and KO.corner_spins(sp).shape == (650, 4)
    assert len(KO.link_states()) == 14 and sorted(c for *_, c in KO.link_states()) == sorted(set(c for *_, c in KO.link_states()))
    for c in range(4):
        rows = KO.corner_cg(c)
        assert len(rows) > 0 and all(len(r) == 7 and abs(r[6]) > 0 for r in rows)
        # the CG matrix is orthogonal: for fixed (j_p, j_n) the squared amplitudes of each (k_p, k_n) column sum to 1 over (J, J - M)
        col = {}
        for jp, kp, jn, kn, J, kap, a in rows:
            col.setdefault((jp, kp, jn, kn), 0.0)
            col[(jp, kp, jn, kn)] += a * a
        assert max(abs(v - 1.0) for v in col.values()) <= 1e-12
    with pytest.raises(Exception):
        KO.labels(type("S", (), {"encoding": "lsh_j1"})())


# ------------------------------------------------------------------------------------------------ evaluate: scan, circuit checks
HEAD = '"""SUMMARY: s\n\n"""\nFAMILY = "t"\nPARENT = None\n\n'


@pytest.mark.parametrize("body", [
    "from su2plaq.j1.kswrap.builder import Builder, set_core\n",
    "from su2plaq.j1.kswrap.builder import Builder\nx = Builder._CORES\n",
    "from su2plaq.j1.kswrap import builder\nbuilder.seal()\n",
    "from .x import y\n",
    "import os\n",
    "from su2plaq.j1.wrap.builder import Builder\n",
    "from su2plaq.j1.kswrap.core import pinned\n",
    "from su2plaq.j1.kswrap import evaluate\n",
    "x = open('f')\n",
])
def test_scan_source_refuses(body):
    with pytest.raises(KE.ContractError):
        KE.scan_source(HEAD + body + "\ndef build(spec):\n    return None\n")


def test_scan_source_accepts_the_two_modules_and_numpy():
    h = KE.scan_source(HEAD + "import numpy as np\nfrom su2plaq.j1.kswrap import oracle\nfrom su2plaq.j1.kswrap.builder import Builder\n\ndef build(spec):\n    return Builder(spec)\n")
    assert h["family"] == "t" and h["parent"] is None and h["summary"] == "s"
    with pytest.raises(KE.ContractError):
        KE.scan_source("x = 1\n")                                   # no header


def _dummy_core():
    d, a = QuantumRegister(16, "d"), QuantumRegister(1, "a")
    qc = QuantumCircuit(d, a)
    for i in range(16):
        qc.cx(d[i], a[0])
    return qc


def test_evaluate_circuit_refusals_without_simulation():
    sp = _spec()
    with pytest.raises(ValueError, match="mode"):
        KE.evaluate_circuit(QuantumCircuit(QuantumRegister(24, "d")), sp, "fast")
    for qc in (QuantumCircuit(QuantumRegister(16, "d")), QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(8, "o"))):
        r = KE.evaluate_circuit(qc, sp, "trial")
        assert not r.valid and r.reason == "contract" and r.verdict is None
    big = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(39, "anc"))
    assert KE.evaluate_circuit(big, sp, "trial").reason == "max_qubits"                         # 63 > 62
    big_cap = KS.KSWrapSpec(encoding=ENC, kind="UE", alpha=0.37, beta=0.61, max_qubits=70)
    assert KE.evaluate_circuit(big, big_cap, "trial").reason == "engine_qubit_limit"            # the sparse engine itself stops at 62
    core = _dummy_core()
    twice = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(1, "anc"))
    for _ in range(2):
        twice.compose(core, qubits=list(kc.SN_WIRE) + [24], inplace=True)
    r = KE.evaluate_circuit(twice, sp, "trial", cores=[core])
    assert not r.valid and r.reason == "contract" and "at most once" in r.message


def test_core_calls_is_the_reported_number_not_the_block_count():
    sp = _spec()
    nat = QuantumCircuit(QuantumRegister(24, "d"))
    for l in range(4):
        nat.p(-0.75 * 0.37, 3 * l)
        nat.p(-1.25 * 0.37, 12 + 3 * l)
    core = SC.build_UE(0.37)
    assert CMP.count_core_blocks(nat, core) == 1                  # these eight gates ARE the gate list of the UE core ...
    assert not CMP.uses_core(nat, core)                           # ... but touch only 8 of its 16 data qubits: no wire map, direct method
    r = KE.evaluate_circuit(nat, sp, "trial", cores=[core], core_calls=0)
    assert r.valid and r.metrics["core_calls"] == 0 and r.verdict.method == "direct"            # the worker's number, not the block count
    r2 = KE.evaluate_circuit(nat, sp, "trial", cores=[core])                                      # default without a report: the blocks found
    assert r2.valid and r2.metrics["core_calls"] == 1


def test_build_circuits_reports_worker_core_calls_and_refuses_a_bad_core(tmp_path):
    sp = _spec()
    prog = HEAD + "from su2plaq.j1.kswrap.builder import Builder\n\ndef build(spec):\n    b = Builder(spec)\n    b.p(0.1, 0)\n    return b\n"
    circuits, disc, calls, cores = KE.build_circuits(prog.encode(), [sp], GENERAL_PROGRAM.encode())
    assert list(calls) == [0] and circuits[0].num_qubits == 24 and cores[0].num_qubits >= 16 and disc == [[]]
    with pytest.raises(KE.CoreBuildError):
        KE.build_circuits(prog.encode(), [sp], b"this is not a program")
    bad = HEAD + "from su2plaq.j1.kswrap.builder import Builder\n\ndef build(spec):\n    return 5\n"
    with pytest.raises(KE.ContractError):
        KE.build_circuits(bad.encode(), [sp], GENERAL_PROGRAM.encode())
    boom = HEAD + "from su2plaq.j1.kswrap.builder import Builder\n\ndef build(spec):\n    raise KeyError('boom')\n"
    with pytest.raises(RuntimeError, match="boom"):
        KE.build_circuits(boom.encode(), [sp], GENERAL_PROGRAM.encode())
