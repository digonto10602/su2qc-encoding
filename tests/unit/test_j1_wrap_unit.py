"""Unit tests of su2plaq.j1.wrap (prompts/504 steps 15.0-15.4): registry / spec / core / builder / oracle / evaluate.

Small inputs only (UE and one class factor, the stand-in core = the general M13 spin-network program); no test evaluates the whole step."""
import dataclasses
import hashlib
import pathlib

import numpy as np
import pytest
from qiskit import QuantumCircuit, QuantumRegister

from su2plaq.j1 import exact
from su2plaq.j1 import spinnet_circuits as SC
from su2plaq.j1.compress import registry as m13_registry
from su2plaq.j1.compress.seeds import GENERAL_PROGRAM
from su2plaq.j1.wrap import builder as WB
from su2plaq.j1.wrap import core as WC
from su2plaq.j1.wrap import evaluate as WE
from su2plaq.j1.wrap import oracle as WO
from su2plaq.j1.wrap import registry as WR
from su2plaq.j1.wrap import spec as WS

ENC = "lsh_j1"
HEAD = '"""SUMMARY: {s}\n\n"""\nFAMILY = "t"\nPARENT = None\n\nfrom su2plaq.j1.wrap.builder import Builder\n\n'
EMPTY = HEAD.format(s="nothing.") + "def build(spec):\n    return Builder(spec)\n"


def _core(tmp_path) -> pathlib.Path:
    f = tmp_path / "core.py"
    f.write_text(GENERAL_PROGRAM)
    return f


def _spec(core, kind="UE", sigma=None, **kw):
    sp = WS.default_spec(ENC, kind, sigma, core_sha256=hashlib.sha256(pathlib.Path(core).read_bytes()).hexdigest())
    for k, v in kw.items():
        setattr(sp, k, v)
    return sp


# ------------------------------------------------------------------------------------------------ registry / spec
def test_registry_table_and_files():
    assert WR.names() == (ENC,) and WR.info(ENC).registers[2] == ("site2", (6, 7, 8, 18, 19, 20))
    with pytest.raises(ValueError):
        WR.info("nope")
    files = WR.evaluator_files(ENC)
    assert all(f.exists() for f in files) and len(files) == len(set(files))
    assert {f.name for f in files} >= {"lsh.py", "operators.py", "spinnet.py", "evaluate.py", "builder.py", "oracle.py", "spec.py", "core.py", "registry.py"}
    assert WR.code_hash(ENC) == WR.code_hash(ENC) and WR.code_hash(ENC) != m13_registry.code_hash("spinnet_j1")


def test_registry_missing_file_is_an_error(monkeypatch):
    t = dict(WR._TABLE)
    t[ENC] = WR.WrapInfo(name=ENC, factory="su2plaq.j1.lsh:LSHJ1", evaluator_files=("j1/does_not_exist.py",))
    monkeypatch.setattr(WR, "_TABLE", t)
    with pytest.raises(FileNotFoundError):
        WR.evaluator_files(ENC)


def test_spec_hash_roundtrip_and_core_spec():
    s = WS.default_spec(ENC, "class", 7, core_sha256="c" * 64)
    d = s.to_dict()
    d["alt_angles"] = tuple(tuple(x) for x in d["alt_angles"])
    assert WS.WrapSpec(**d).sha256() == s.sha256()
    assert s.with_angles(0.5, 0.5).sha256() != s.sha256() and s.with_angles(*(s.alpha, s.beta)).sha256() == s.sha256()
    assert WS.default_spec(ENC, "class", 7, core_sha256="d" * 64).sha256() != s.sha256()
    assert WS.default_spec(ENC, "class", 8, core_sha256="c" * 64).sha256() != s.sha256()
    assert s.peak_qubit_cap() == 62 and dataclasses.replace(WS.default_spec(ENC, "UE"), max_qubits=30).peak_qubit_cap() == 30
    cs = s.core_spec()
    assert (cs.encoding, cs.kind, cs.sigma, cs.alpha, cs.beta, cs.alt_angles) == ("spinnet_j1", "class", 7, s.alpha, s.beta, s.alt_angles)
    with pytest.raises(ValueError):
        WS.WrapSpec(encoding="spinnet_j1", kind="UE", alpha=0.1, beta=0.1)


# ------------------------------------------------------------------------------------------------ core
def test_strip_outer_keeps_phase_angles_and_refuses_outer_use():
    sigma = exact.CLASS_ORDER[3]
    with_o = SC.build_class(sigma, 0.4, with_outer=True)
    with_o.global_phase = 0.25
    got = WC.strip_outer(with_o)
    assert got.global_phase == 0.25 and [r.name for r in got.qregs][0] == "d" and got.num_qubits == with_o.num_qubits - 16
    assert [i.operation.name for i in got.data] == [i.operation.name for i in with_o.data]
    no_o = QuantumCircuit(QuantumRegister(16, "d"))
    no_o.cx(0, 1)
    assert WC.strip_outer(no_o).num_qubits == 16                      # a circuit without any outer register passes unchanged
    for bad in (with_o.copy(),):
        bad.x(16)
        with pytest.raises(ValueError):
            WC.strip_outer(bad)
    with pytest.raises(ValueError):
        WC.strip_outer(QuantumCircuit(QuantumRegister(15, "d")))


# ------------------------------------------------------------------------------------------------ pin (step 15.6), synthetic M13 archive
def _m13_root(tmp_path, rows, hash_=None):
    """A root with a synthetic M13 archive: rows = [(id, robust_key, outer_bits_read)]; program text is the id."""
    import json

    h = hash_ or m13_registry.code_hash("spinnet_j1")
    ent = tmp_path / "compress" / "archive" / "spinnet_j1" / "entries"
    prog = tmp_path / "compress" / "programs" / "spinnet_j1"
    ent.mkdir(parents=True)
    prog.mkdir(parents=True)
    rob = {"evaluator_sha256": h, "entries": {}}
    for eid, key, outer in rows:
        text = f"# program {eid}\n".encode()
        (prog / f"{eid}.py").write_bytes(text)
        sha = hashlib.sha256(text).hexdigest()
        (ent / f"{eid}.json").write_text(json.dumps({"id": eid, "valid": True, "program_path": f"compress/programs/spinnet_j1/{eid}.py", "program_sha256": sha,
                                                      "evaluator_sha256": h, "verdict_nominal": {"outer_bits_read": outer}}))
        rob["entries"][eid] = {"program_sha256": sha, "robust_key": None if key is None else list(key)}
    (tmp_path / "results" / "compress" / "spinnet_j1").mkdir(parents=True)
    (tmp_path / "results" / "compress" / "spinnet_j1" / "robust.json").write_text(json.dumps(rob))
    return tmp_path


def test_pin_chooses_smallest_outer_blind_key_and_flags_the_headline(tmp_path):
    root = _m13_root(tmp_path, [("a", (900, 5, 0, 7, 40), 0), ("b", (800, 9, 0, 9, 40), 3), ("c", (900, 4, 0, 8, 41), 0), ("e", (10, 1, 0, 1, 1), 0)])
    rec = WC.pin(root, require_tag=False)
    assert rec["entry_id"] == "e" and rec["robust_key"] == [10, 1, 0, 1, 1] and rec["is_m13_headline"] is True and rec["m13_headline_id"] == "e"
    assert WC.pinned(root) == rec


def test_pin_skips_outer_readers_and_unranked_entries_and_reports_non_headline(tmp_path):
    root = _m13_root(tmp_path, [("a", (900, 5, 0, 7, 40), 0), ("b", (800, 9, 0, 9, 40), 3), ("c", (900, 4, 0, 8, 41), 0), ("u", None, 0)])
    rec = WC.pin(root, require_tag=False)
    assert rec["entry_id"] == "c" and rec["robust_key"] == [900, 4, 0, 8, 41]          # 'b' is smaller but reads outer bits; 'u' has no key
    assert rec["m13_headline_id"] == "b" and rec["is_m13_headline"] is False and rec["outer_bits_read"] == 0
    assert rec["program_path"] == "compress/programs/spinnet_j1/c.py" and rec["program_sha256"] == WC.sha256((root / rec["program_path"]).read_bytes())
    assert rec["m13_evaluator_sha256"] == m13_registry.code_hash("spinnet_j1")


def test_pin_ties_are_broken_by_id_and_field_set_is_exact(tmp_path):
    import json

    root = _m13_root(tmp_path, [("z", (5, 5, 0, 5, 5), 0), ("m", (5, 5, 0, 5, 5), 0)])
    rec = WC.pin(root, require_tag=False)
    assert rec["entry_id"] == "m" and tuple(rec) == WC.PIN_FIELDS
    assert set(json.loads((root / WC.PIN_FILE).read_text())) == set(WC.PIN_FIELDS) and (root / WC.PIN_FILE).read_text().endswith("\n")
    assert rec["encoding"] == "lsh_j1" and rec["core_encoding"] == "spinnet_j1" and rec["m13_tag"] == "milestone-13"


def test_pin_refuses_to_overwrite(tmp_path):
    root = _m13_root(tmp_path, [("a", (1, 1, 0, 1, 1), 0)])
    first = WC.pin(root, require_tag=False)
    text = (root / WC.PIN_FILE).read_text()
    with pytest.raises(FileExistsError):
        WC.pin(root, require_tag=False)
    assert (root / WC.PIN_FILE).read_text() == text and WC.pinned(root) == first


def test_pin_refusals_without_tag_without_blind_entry_and_on_stale_data(tmp_path):
    import json

    root = _m13_root(tmp_path / "r1", [("a", (1, 1, 0, 1, 1), 0)])
    with pytest.raises(RuntimeError):                                  # no git tag milestone-13 in a plain directory
        WC.pin(root)
    assert not (root / WC.PIN_FILE).exists()
    root = _m13_root(tmp_path / "r2", [("a", (1, 1, 0, 1, 1), 2)])
    with pytest.raises(ValueError, match="outer-blind"):
        WC.pin(root, require_tag=False)
    root = _m13_root(tmp_path / "r3", [("a", (1, 1, 0, 1, 1), 0)], hash_="0" * 64)
    with pytest.raises(ValueError, match="stale|current"):
        WC.pin(root, require_tag=False)
    root = _m13_root(tmp_path / "r4", [("a", (1, 1, 0, 1, 1), 0)])
    (root / "compress/programs/spinnet_j1/a.py").write_text("# changed\n")
    with pytest.raises(ValueError, match="sha256"):
        WC.pin(root, require_tag=False)
    root = _m13_root(tmp_path / "r5", [("a", (1, 1, 0, 1, 1), 0)])
    (root / "compress/archive/spinnet_j1/entries/a.json").write_text(json.dumps({"valid": False}))
    with pytest.raises(ValueError, match="invalid"):
        WC.pin(root, require_tag=False)
    assert not any((r / WC.PIN_FILE).exists() for r in (tmp_path / "r1", tmp_path / "r2", tmp_path / "r3", tmp_path / "r4", tmp_path / "r5"))


def test_pinned_missing_file_and_pin_missing_archive(tmp_path):
    with pytest.raises(FileNotFoundError):
        WC.pinned(tmp_path)
    with pytest.raises(FileNotFoundError):
        WC.pin(tmp_path, require_tag=False)


def test_core_sha256():
    assert WC.sha256(b"abc") == hashlib.sha256(b"abc").hexdigest()


# ------------------------------------------------------------------------------------------------ builder
def _installed(tmp_path, n_anc=2):
    core = _core(tmp_path)
    sp = _spec(core)
    qc = QuantumCircuit(QuantumRegister(16, "d"), QuantumRegister(n_anc, "a"))
    qc.cx(0, 1)
    qc.rccx(2, 3, 16)
    qc.rccx(2, 3, 16)
    WB.set_core(sp, qc)
    return sp, qc


def test_builder_registers_and_core_bookkeeping(tmp_path):
    sp, qc = _installed(tmp_path)
    b = WB.Builder(sp)
    assert b.reg("site0") == [0, 1, 2, 12, 13, 14] and b.n_fixed == 24 and b.core_calls == 0
    b.core(list(range(16)))
    b.core(list(range(8, 24)))                                          # a second call reuses the freed ancillas
    out = b.circuit()
    assert b.core_calls == 2 and out.num_qubits == 24 + 2 and b.peak_qubits == 26 and [r.name for r in out.qregs] == ["d", "anc"]
    assert sorted(b.alloc(2)) == [24, 25]


def test_builder_core_argument_checks(tmp_path):
    sp, _ = _installed(tmp_path)
    b = WB.Builder(sp)
    for bad in (list(range(17)), list(range(15)), [0] * 16, list(range(9, 25)), [0.0] + list(range(1, 16)),
                [True] + list(range(1, 16)), [-1] + list(range(1, 16))):
        with pytest.raises(WB.BuilderError):
            b.core(bad)
    assert b.core_calls == 0 and b.circuit().num_qubits == 24 and b.n_gates == 0


def test_builder_core_is_keyed_by_the_spec(tmp_path):
    sp, _ = _installed(tmp_path)
    with pytest.raises(WB.BuilderError):
        WB.Builder(sp.with_angles(0.11, 0.22)).core(list(range(16)))
    with pytest.raises(WB.BuilderError):
        WB.Builder(WS.default_spec(ENC, "UE", core_sha256="z" * 64)).core(list(range(16)))


def test_builder_rejects_gate_outside_basis_in_core(tmp_path):
    core = _core(tmp_path)
    sp = _spec(core, "UB")
    qc = QuantumCircuit(QuantumRegister(16, "d"))
    qc.mcx([0, 1, 2], 3)                                               # native 3-control X is not allowed in a Builder program
    WB.set_core(sp, qc)
    b = WB.Builder(sp)
    with pytest.raises(WB.BuilderError):
        b.core(list(range(16)))
    assert b.n_gates == 0 and b.core_calls == 0


# ------------------------------------------------------------------------------------------------ oracle
def test_oracle_arrays_are_read_only_and_consistent(tmp_path):
    sp = _spec(_core(tmp_path), "class", 3)
    labs, c, cc, js = WO.labels(sp), WO.codes(sp), WO.core_codes(sp), WO.corner_spins(sp)
    assert len(labs) == 650 and c.shape == cc.shape == (650,) and js.shape == (650, 4)
    for a in (c, cc, js, WO.target(sp)):
        assert not a.flags.writeable
    assert len(set(c.tolist())) == 650 and len(set(cc.tolist())) == 650 and cc.max() < 2 ** 16 and c.max() < 2 ** 24
    assert js.min() >= 0 and js.max() <= 4 and WO.target(sp).shape == (650, 650)
    V = WO.target(sp)
    assert np.abs(V.conj().T @ V - np.eye(650)).max() < 1e-12
    assert WO.target(sp) is WO.target(sp.with_angles(sp.alpha, sp.beta))              # cached by (kind, angles, class)


def test_reference_transcoder_is_a_gate_list_of_self_inverse_gates():
    rt = WO.reference_transcoder()
    assert {op[0] for op in rt["ops"]} == {"x", "cx", "ccx", "rccx"} and rt["ancilla"] < 0
    assert sorted(rt["sn_wire"] + rt["spare"]) == list(range(24))


# ------------------------------------------------------------------------------------------------ evaluate: scan, circuit contract
@pytest.mark.parametrize("src,msg", [
    (EMPTY.replace("from su2plaq", "import os\nfrom su2plaq"), "os"),
    (EMPTY.replace("from su2plaq.j1.wrap.builder", "from su2plaq.j1.wrap.core"), "core"),
    (EMPTY.replace("from su2plaq.j1.wrap.builder", "from su2plaq.j1.wrap import evaluate\nfrom su2plaq.j1.wrap.builder"), "evaluate"),
    (EMPTY.replace("from su2plaq.j1.wrap.builder", "from su2plaq.j1.compress.oracle"), "compress"),
    (EMPTY.replace("from su2plaq.j1.wrap.builder", "from . import x\nfrom su2plaq.j1.wrap.builder"), "relative"),
    (EMPTY + "\nx = open('f')\n", "open"),
    (EMPTY + "\nx = eval('1')\n", "eval"),
    (EMPTY.replace("SUMMARY: nothing.", "nothing."), "SUMMARY"),
    (EMPTY.replace("def build(spec)", "def make(spec)"), "build"),
])
def test_scan_source_rejects(src, msg):
    with pytest.raises(WE.ContractError, match=msg):
        WE.scan_source(src)


def test_scan_source_accepts_oracle_and_numpy():
    h = WE.scan_source(EMPTY.replace("from su2plaq", "import numpy as np\nfrom su2plaq.j1.wrap import oracle\nfrom su2plaq"))
    assert h["family"] == "t" and h["parent"] is None and h["summary"] == "nothing."


def test_evaluate_circuit_contract_and_limits(tmp_path):
    sp = _spec(_core(tmp_path), "UE", max_qubits=100)
    with_outer = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(24, "o"))
    r = WE.evaluate_circuit(with_outer, sp, "trial")
    assert not r.valid and r.reason == "contract" and r.verdict is None and r.metrics is None
    r = WE.evaluate_circuit(QuantumCircuit(QuantumRegister(16, "d")), sp, "trial")
    assert not r.valid and r.reason == "contract"
    r = WE.evaluate_circuit(QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(39, "anc")), sp, "trial")
    assert not r.valid and r.reason == "engine_qubit_limit"
    r = WE.evaluate_circuit(QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(9, "anc")), _spec(_core(tmp_path), "UE", max_qubits=30), "trial")
    assert not r.valid and r.reason == "max_qubits"
    with pytest.raises(ValueError):
        WE.evaluate_circuit(QuantumCircuit(QuantumRegister(24, "d")), sp, "fast")


def test_evaluate_circuit_identity_is_invalid_for_ue_and_counts_core_calls(tmp_path):
    sp = _spec(_core(tmp_path), "UE")
    qc = QuantumCircuit(QuantumRegister(24, "d"))
    qc.cx(0, 1)
    qc.cx(0, 1)
    r = WE.evaluate_circuit(qc, sp, "trial", core_calls=3)
    assert not r.valid and r.verdict.total_error > 1e-3 and r.metrics["core_calls"] == 3 and r.metrics["qubits"] == 24 and r.metrics["cx"] == 2


# ------------------------------------------------------------------------------------------------ evaluate: programs and the sandbox
def test_program_that_writes_a_file_fails_in_the_worker(tmp_path):
    core = _core(tmp_path)
    target = tmp_path / "leak.npy"
    src = EMPTY.replace("from su2plaq", "import numpy as np\nfrom su2plaq").replace(
        "    return Builder(spec)", f"    np.save({str(target)!r}, np.zeros(3))\n    return Builder(spec)")
    p = tmp_path / "p.py"
    p.write_text(src)
    r = WE.evaluate_program(p, _spec(core, "UE"), "trial", core=core)
    assert not r.valid and r.reason == "build_error" and "PermissionError" in r.message and not target.exists()


def test_program_returning_the_wrong_builder_is_a_contract_error(tmp_path):
    core = _core(tmp_path)
    p = tmp_path / "p.py"
    p.write_text(EMPTY.replace("return Builder(spec)", "from su2plaq.compress.builder import Builder as B0\n    return B0(n_qubits=24)"))
    r = WE.evaluate_program(p, _spec(core, "UE"), "trial", core=core)
    assert not r.valid and r.reason == "contract"


def test_program_with_a_circuit_outer_register_never_exists_and_bad_core_is_not_the_candidates_fault(tmp_path):
    bad_core = tmp_path / "bad-core.py"
    bad_core.write_text("this is not python !\n")
    p = tmp_path / "p.py"
    p.write_text(EMPTY)
    with pytest.raises(WE.CoreBuildError):
        WE.evaluate_program(p, _spec(bad_core, "UE"), "trial", core=bad_core)


def test_program_oracle_target_is_usable_inside_the_sandbox(tmp_path):
    core = _core(tmp_path)
    src = EMPTY.replace("from su2plaq", "from su2plaq.j1.wrap import oracle\nfrom su2plaq").replace(
        "    return Builder(spec)",
        "    V = oracle.target(spec)\n    assert V.shape == (650, 650) and oracle.core_codes(spec).shape == (650,)\n    assert oracle.reference_transcoder()['ops']\n    return Builder(spec)")
    p = tmp_path / "p.py"
    p.write_text(src)
    r = WE.evaluate_program(p, _spec(core, "UE"), "trial", core=core)
    assert r.reason != "build_error" and r.reason != "contract" and r.metrics["core_calls"] == 0


# ------------------------------------------------------------------------------------------------ the core belongs to the evaluator
@pytest.mark.parametrize("name", ["set_core", "seal", "_CORES", "_SEALED"])
def test_scan_refuses_the_names_that_install_a_core(name):
    by_import = EMPTY.replace("from su2plaq.j1.wrap.builder import Builder", f"from su2plaq.j1.wrap.builder import Builder, {name}")
    by_attr = EMPTY.replace("from su2plaq.j1.wrap.builder import Builder", "import su2plaq.j1.wrap.builder as WB\nfrom su2plaq.j1.wrap.builder import Builder") + f"\nWB.{name}\n"
    by_name = EMPTY + f"\n{name}\n"
    for src in (by_import, by_attr, by_name):
        with pytest.raises(WE.ContractError, match=name):
            WE.scan_source(src)


def test_set_core_raises_once_the_worker_has_sealed(tmp_path, monkeypatch):
    sp, qc = _installed(tmp_path)
    monkeypatch.setattr(WB, "_SEALED", True)
    with pytest.raises(WB.BuilderError, match="evaluator"):
        WB.set_core(sp, qc)
    b = WB.Builder(sp)
    b.core(list(range(16)))                                            # the core installed before the seal still works
    assert b.core_calls == 1


def test_program_cannot_replace_the_core_in_the_worker(tmp_path):
    """A program that reaches `set_core` without naming it (getattr on the module) meets the seal of the worker: build_error, no circuit."""
    core = _core(tmp_path)
    src = (EMPTY.replace("from su2plaq", "import su2plaq.j1.wrap.builder as WB\nfrom su2plaq")
           .replace("    return Builder(spec)", "    getattr(WB, 'set_' + 'core')(spec, None)\n    return Builder(spec)"))
    p = tmp_path / "p.py"
    p.write_text(src)
    r = WE.evaluate_program(p, _spec(core, "UE"), "trial", core=core)
    assert not r.valid and r.reason == "build_error" and "evaluator" in r.message


def test_count_core_calls_counts_blocks_from_the_circuit(tmp_path):
    sp, core = _installed(tmp_path)
    b = WB.Builder(sp)
    b.core(list(range(16)))
    b.cx(0, 1)
    b.core(list(range(8, 24)))                                          # another placement of the same core
    qc = b.circuit()
    assert WE.count_core_calls(qc, core) == 2
    native = WB.Builder(sp)
    native.cx(0, 1)
    assert WE.count_core_calls(native.circuit(), core) == 0
    # a different core installed under the same spec hash (what a program that replaced the core would get): not the evaluator's core, not counted
    forged = QuantumCircuit(QuantumRegister(16, "d"), QuantumRegister(2, "a"))
    forged.cx(0, 1)
    forged.cx(1, 2)
    WB.set_core(sp, forged)
    f = WB.Builder(sp)
    f.core(list(range(16)))
    assert f.core_calls == 1 and WE.count_core_calls(f.circuit(), core) == 0


def test_count_core_calls_needs_a_consistent_qubit_map():
    core = QuantumCircuit(QuantumRegister(16, "d"), QuantumRegister(1, "a"))
    core.cx(0, 1)
    core.cx(1, 2)
    qc = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(1, "anc"))
    qc.cx(5, 7)
    qc.cx(7, 9)
    assert WE.count_core_calls(qc, core) == 1
    bad = QuantumCircuit(QuantumRegister(24, "d"))
    bad.cx(5, 7)
    bad.cx(8, 9)                                                         # core qubit 1 would sit on two wires
    assert WE.count_core_calls(bad, core) == 0
    anc = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(1, "anc"))
    core2 = QuantumCircuit(QuantumRegister(16, "d"), QuantumRegister(1, "a"))
    core2.cx(0, 16)
    anc.cx(0, 1)                                                         # the core's ancilla qubit on a data wire: not the macro
    assert WE.count_core_calls(anc, core2) == 0
    anc2 = QuantumCircuit(QuantumRegister(24, "d"), QuantumRegister(1, "anc"))
    anc2.cx(3, 24)
    assert WE.count_core_calls(anc2, core2) == 1
    assert WE.count_core_calls(qc, QuantumCircuit(QuantumRegister(16, "d"))) == 0
