"""Unit tests of su2plaq.j1.compress (registry, spec, builder, oracle, evaluate: scan_source, build worker, cache), plan prompts/501 steps 13.1-13.3.

Small inputs only.  The tests that start the build worker take about 9 s each (class tables are built at start-up)."""
import dataclasses
import json
import os
import subprocess
import sys

import numpy as np
import pytest

from su2plaq.compress import evaluate as SE
from su2plaq.compress import provenance as P
from su2plaq.j1.compress import builder as JB
from su2plaq.j1.compress import evaluate as JE
from su2plaq.j1.compress import loop, oracle, registry, spec as JS

ENC = "spinnet_j1"
GOOD = '''"""SUMMARY: electric layer, eight phases.

DISCOVERY: one idea
"""
FAMILY = "F"
PARENT = None

from su2plaq.j1.compress.builder import Builder


def build(spec):
    b = Builder(spec)
    for l in range(4):
        b.p(-0.75 * spec.alpha, l)
        b.p(-1.25 * spec.alpha, 8 + l)
    return b
'''


def _body(extra="", ret="b"):
    return GOOD.replace("    return b\n", extra + f"    return {ret}\n")


# ------------------------------------------------------------------------------------------------ registry / spec
def test_registry_table_and_files():
    assert registry.names() == (ENC,)
    i = registry.info(ENC)
    assert i.loop_kind == "step" and i.max_qubits == 62 and dict(i.registers)["corner_hi"] == (12, 13, 14, 15)
    own = [f.name for f in registry.evaluator_files(ENC)][-9:]
    assert own == ["spinnet.py", "exact.py", "spinnet.py", "evaluate.py", "registry.py", "spec.py", "builder.py", "oracle.py", "evaluate.py"]
    assert registry.code_hash(ENC) != P.code_hash() and len(registry.code_hash(ENC)) == 64
    with pytest.raises(ValueError):
        registry.info("twelve")


def test_registry_missing_own_file_is_an_error(monkeypatch):
    bad = dataclasses.replace(registry.info(ENC), evaluator_files=("j1/compress/does_not_exist.py",))
    monkeypatch.setitem(registry._TABLE, ENC, bad)
    with pytest.raises(FileNotFoundError):
        registry.evaluator_files(ENC)


def test_spec_validation_hash_and_angles():
    sp = JS.default_spec()
    assert (sp.kind, sp.sigma, sp.alpha, sp.beta) == ("step", None, 0.37, 0.61) and sp.peak_qubit_cap() == 62
    assert dataclasses.replace(sp, max_qubits=40).peak_qubit_cap() == 40
    assert sp.with_angles(1, 2).sha256() != sp.sha256() and sp.sha256() == JS.default_spec().sha256()
    for kw in (dict(kind="class"), dict(kind="class", sigma=-1), dict(kind="UE", sigma=0), dict(kind="x"), dict(encoding="nope")):
        with pytest.raises(ValueError):
            JS.J1Spec(**{"encoding": ENC, "kind": "step", "alpha": 0.1, "beta": 0.2, **kw})
    assert JS.default_spec(ENC, "class", 15).sigma == 15


def test_builder_registers_and_circuit_layout():
    b = JB.Builder(JS.default_spec())
    assert b.reg("d") == list(range(16)) and b.reg("o") == list(range(16, 32)) and b.reg("link_hi") == [8, 9, 10, 11]
    a = b.alloc(2)
    assert a == [32, 33]
    b.cx(0, a[0])
    b.cx(0, a[0])
    b.free(a)
    qc = b.circuit()
    assert [r.name for r in qc.qregs] == ["d", "o", "anc"] and qc.num_qubits == 34
    with pytest.raises(Exception):
        b.reg("nope")


def test_split_error_window_and_oracle_shapes():
    assert 0.67 <= loop.split_error(0.61) <= 0.68
    sp = JS.default_spec()
    T = oracle.target(sp)
    assert T.shape == (650, 650) and not T.flags.writeable
    assert sum(len(oracle.class_pairs(sp, s)) for s in range(16)) == 376
    with pytest.raises(ValueError):
        oracle.target(JS.J1Spec(ENC, "class", 0.1, 0.2, sigma=None))


# ------------------------------------------------------------------------------------------------ scan_source
def test_scan_source_accepts_good_program_and_allowed_imports():
    h = JE.scan_source(GOOD)
    assert h == {"summary": "electric layer, eight phases.", "discoveries": ["DISCOVERY: one idea"], "family": "F", "parent": None}
    ok = GOOD.replace("from su2plaq.j1.compress.builder import Builder",
                      "import math\nimport numpy as np\nfrom qiskit import QuantumCircuit\nfrom su2plaq.j1.compress import oracle\n"
                      "from su2plaq.j1.compress import builder as jb\nimport su2plaq.j1.compress.oracle as o2\n"
                      "from su2plaq.j1.compress.builder import Builder")
    assert JE.scan_source(ok)["family"] == "F"


@pytest.mark.parametrize("name,text", [
    ("os", GOOD.replace("from su2plaq", "import os\nfrom su2plaq")),
    ("subprocess", GOOD.replace("from su2plaq", "import subprocess\nfrom su2plaq")),
    ("shared_builder", GOOD.replace("su2plaq.j1.compress.builder", "su2plaq.compress.builder")),
    ("shared_oracle", GOOD.replace("from su2plaq", "from su2plaq.compress import oracle\nfrom su2plaq")),
    ("production_circuits", GOOD.replace("from su2plaq", "from su2plaq.j1 import spinnet_circuits\nfrom su2plaq")),
    ("exact", GOOD.replace("from su2plaq", "import su2plaq.j1.exact\nfrom su2plaq")),
    ("loop", GOOD.replace("from su2plaq", "from su2plaq.j1.compress import loop\nfrom su2plaq")),
    ("star_from_package", GOOD.replace("from su2plaq", "from su2plaq.j1.compress import *\nfrom su2plaq")),
    ("package_itself", GOOD.replace("from su2plaq", "import su2plaq.j1.compress\nfrom su2plaq")),
    ("relative", GOOD.replace("from su2plaq", "from . import x\nfrom su2plaq")),
    ("open", _body("    open('x')\n")),
    ("exec", _body("    exec('pass')\n")),
    ("eval", _body("    eval('1')\n")),
    ("compile", _body("    compile('1', 'f', 'eval')\n")),
    ("dunder_import", _body("    __import__('os')\n")),
    ("no_summary", GOOD.replace("SUMMARY:", "NOTES:")),
    ("no_family", GOOD.replace('FAMILY = "F"\n', "")),
    ("no_parent", GOOD.replace("PARENT = None\n", "")),
    ("no_build", GOOD.replace("def build(spec)", "def make(spec)")),
    ("four_discoveries", GOOD.replace('DISCOVERY: one idea', "\n".join(f"DISCOVERY: {k}" for k in range(4)))),
    ("syntax_error", GOOD + "def (:\n"),
])
def test_scan_source_rejections(name, text):
    with pytest.raises(JE.ContractError):
        JE.scan_source(text)


def test_scan_source_is_the_j1_list_not_the_shared_one():
    assert JE.ALLOWED_PROJECT_IMPORTS == {"su2plaq.j1.compress.oracle", "su2plaq.j1.compress.builder"}
    assert JE.ContractError is SE.ContractError and JE.ProgramResult is SE.ProgramResult and JE.skeleton is SE.skeleton


# ------------------------------------------------------------------------------------------------ worker error paths
def _build(tmp_path, text, timeout=JE.BUILD_TIMEOUT_S):
    return JE.build_circuits(text.encode(), [JS.default_spec(ENC, "UE")], timeout)


def test_worker_builds_and_returns_discoveries(tmp_path):
    circuits, disc = _build(tmp_path, GOOD)
    assert len(circuits) == 1 and circuits[0].num_qubits == 32 and circuits[0].size() == 8 and disc == [[]]


def test_worker_runtime_error_is_reported_not_swallowed(tmp_path):
    with pytest.raises(RuntimeError, match="boom"):
        _build(tmp_path, _body("    raise RuntimeError('boom')\n"))


def test_worker_wrong_return_type_is_a_contract_error(tmp_path):
    with pytest.raises(JE.ContractError, match="Builder"):
        _build(tmp_path, _body(ret="b.circuit()"))


def test_worker_rejects_a_builder_subclass(tmp_path):
    # a subclass instance is not the j1 Builder itself (type identity is checked)
    text = _body("    class Sub(Builder):\n        pass\n    b = Sub(spec)\n")
    with pytest.raises(JE.ContractError):
        _build(tmp_path, text)


def test_worker_audit_guard_blocks_file_writes(tmp_path):
    text = _body("    import numpy as np\n    np.save('leak.npy', np.zeros(1))\n")
    with pytest.raises(RuntimeError, match="may not write"):
        _build(tmp_path, text)
    assert not list(tmp_path.iterdir())


def test_worker_timeout_raises_timeout_expired(tmp_path):
    with pytest.raises(subprocess.TimeoutExpired):
        _build(tmp_path, GOOD, timeout=0.2)


def test_worker_cli_usage_and_missing_inputs(tmp_path):
    env = {**os.environ, "PYTHONPATH": str(P.ROOT / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")}
    p = subprocess.run([sys.executable, "-m", "su2plaq.j1.compress.evaluate"], capture_output=True, text=True, timeout=120, env=env)
    assert p.returncode != 0 and "usage" in (p.stderr + p.stdout)
    meta = tmp_path / "meta.json"
    p = subprocess.run([sys.executable, "-m", "su2plaq.j1.compress.evaluate", "--worker", str(tmp_path / "none.py"), str(tmp_path / "none.json"),
                        str(tmp_path / "o.qpy"), str(meta)], capture_output=True, text=True, timeout=300, env=env)
    m = json.loads(meta.read_text())
    assert m["kind"] == "runtime" and "error" in m


def test_evaluate_program_reasons_without_a_worker(tmp_path):
    sp = JS.default_spec(ENC, "UE")
    f = tmp_path / "bad.py"
    f.write_text(GOOD.replace("from su2plaq", "import os\nfrom su2plaq"))
    r = JE.evaluate_program(f, sp, "full")
    assert (r.valid, r.reason, r.verdict) == (False, "contract", None) and "os" in r.message
    f.write_bytes(b"\xff\xfe")
    assert JE.evaluate_program(f, sp, "trial").reason == "contract"
    with pytest.raises(ValueError):
        JE.evaluate_program(f, sp, "fast")


def test_evaluate_program_maps_worker_failures_to_reasons(tmp_path, monkeypatch):
    sp = JS.default_spec(ENC, "UE")
    f = tmp_path / "p.py"
    f.write_text(GOOD)
    for exc, reason in ((subprocess.TimeoutExpired("w", 1), "build_timeout"), (RuntimeError("x"), "build_error"), (JE.ContractError("y"), "contract")):
        def boom(*a, _e=exc, **k):
            raise _e
        monkeypatch.setattr(JE, "build_circuits", boom)
        r = JE.evaluate_program(f, sp, "trial")
        assert not r.valid and r.reason == reason and r.program_sha256


# ------------------------------------------------------------------------------------------------ circuits / cache
def _ue(a, with_outer=True):
    from su2plaq.j1 import spinnet_circuits as SC

    return SC.build_UE(a, with_outer=with_outer)


def test_evaluate_circuit_mode_and_unverifiable_circuits():
    sp = JS.default_spec(ENC, "UE")
    with pytest.raises(ValueError):
        JE.evaluate_circuit(_ue(sp.alpha), sp, "fast")
    r = JE.evaluate_circuit(_ue(sp.alpha), sp, "trial")
    assert r.valid and r.reason == "ok" and r.metrics["measured"] is False and r.verdicts_alt == []
    r = JE.evaluate_circuit(_ue(sp.alpha), dataclasses.replace(sp, max_qubits=31), "trial")
    assert r.reason == "max_qubits" and r.verdict is None


def test_evaluate_program_cache_roundtrip(tmp_path, monkeypatch):
    sp = JS.default_spec(ENC, "UE")
    f = tmp_path / "p.py"
    f.write_text(GOOD)
    calls = []
    alts = [_ue(a) for a, _ in sp.alt_angles]

    def fake(source, sha, spec, mode):
        calls.append(mode)
        return JE.evaluate_circuit(_ue(spec.alpha), spec, mode, alt_circuits=alts, program_sha256=sha)

    monkeypatch.setattr(JE, "_evaluate_bytes", fake)
    r1 = JE.evaluate_program(f, sp, "full", cache=True, root=tmp_path)
    r2 = JE.evaluate_program(f, sp, "full", cache=True, root=tmp_path)
    assert calls == ["full"] and r1.valid and r2.valid and r2.metrics == r1.metrics and r2.program_sha256 == r1.program_sha256
    cfiles = list(tmp_path.rglob("*.json"))
    assert len(cfiles) == 1 and registry.code_hash(ENC) in str(cfiles[0])
    JE.evaluate_program(f, sp, "trial", cache=True, root=tmp_path)            # trial results are never cached
    JE.evaluate_program(f, sp.with_angles(0.5, 0.6), "full", cache=True, root=tmp_path)   # other spec: miss
    assert calls == ["full", "trial", "full"] and len(list(tmp_path.rglob("*.json"))) == 2
    JE.evaluate_program(f, sp, "full", cache=False, root=tmp_path)
    assert calls[-1] == "full" and len(calls) == 4


def test_budget_results_are_not_cached(tmp_path, monkeypatch):
    sp = dataclasses.replace(JS.default_spec(ENC, "UE"), eval_budget_s=1e-3)
    f = tmp_path / "p.py"
    f.write_text(GOOD)
    monkeypatch.setattr(JE, "_evaluate_bytes", lambda source, sha, spec, mode: JE.evaluate_circuit(_ue(spec.alpha), spec, mode, program_sha256=sha))
    r = JE.evaluate_program(f, sp, "full", cache=True, root=tmp_path)
    assert r.reason == "eval_budget" and not list(tmp_path.rglob("*.json"))
