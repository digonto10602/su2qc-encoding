"""Evaluation of a j_max = 1 candidate program or circuit (prompts/501 §2).  Same rules as `su2plaq.compress.evaluate` (METHODS §9) with the
block evaluator `j1.evaluate.evaluate_j1` as the verdict and a build worker of its own:

    python -m su2plaq.j1.compress.evaluate --worker <program> <specs.json> <out.qpy> <meta.json>

The shared module is imported for its encoding-independent parts (result class, gate check, time limit, audit guard, cache blob); nothing of
it is modified and no encoding is registered in the shared tables.  Modes: trial = one verdict at the nominal pair, T estimate; full = the
nominal pair and the two alternate pairs with identical skeleton, pygridsynth T."""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

from su2plaq.compress import builder as SB
from su2plaq.compress import evaluate as E
from su2plaq.compress import provenance as P
from su2plaq.j1.compress import registry
from su2plaq.j1.compress.spec import J1Spec

ROOT = P.ROOT
BUILD_TIMEOUT_S = 120.0
ALLOWED_PROJECT_IMPORTS = {"su2plaq.j1.compress.oracle", "su2plaq.j1.compress.builder"}
ProgramResult, ContractError, skeleton = E.ProgramResult, E.ContractError, E.skeleton


def scan_source(source: str) -> dict:
    """Program contract + static safety net (as the shared one, with the j_max = 1 import list)."""
    try:
        header = SB.parse_program_header(source)
    except SB.BuilderError as exc:
        raise ContractError(str(exc)) from exc
    for node in ast.walk(ast.parse(source)):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                raise ContractError("relative imports are not allowed")
            mod = node.module or ""
            names = [f"{mod}.{a.name}" for a in node.names] if mod == "su2plaq.j1.compress" else [mod]
        for nm in names:
            if nm in ALLOWED_PROJECT_IMPORTS:
                continue
            if nm.split(".")[0] not in E.ALLOWED_IMPORTS:
                raise ContractError(f"import of {nm!r} is not allowed (allowed: numpy, qiskit, standard maths modules and {sorted(ALLOWED_PROJECT_IMPORTS)})")
        if isinstance(node, ast.Name) and node.id in E.FORBIDDEN_NAMES:
            raise ContractError(f"use of {node.id!r} is not allowed")
    return header


def load_program(path):
    path = pathlib.Path(path)
    source = path.read_text()
    header = scan_source(source)
    name = "su2plaq_j1_program_" + hashlib.sha256(str(path.resolve()).encode() + source.encode()).hexdigest()[:16]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception:
        sys.modules.pop(name, None)
        raise
    mod.HEADER = header
    return mod


def one_verdict(qc, spec: J1Spec, budget: float | None):
    from su2plaq.j1.compress import oracle
    from su2plaq.j1.evaluate import evaluate_j1

    with E._time_limit(budget):
        return evaluate_j1(qc, registry.get(spec.encoding), oracle.target(spec), tol_err=spec.tol_err, tol_gauss=spec.tol_gauss, cap=spec.support_cap)


def _seeds(spec) -> dict:
    from su2plaq.metrics.logical import SEED

    return {"trial_seed": spec.trial_seed, "transpiler_logical": SEED, "clifford_t_pass_manager": 12345, "gridsynth": 0}


def evaluate_circuit(qc, spec: J1Spec, mode: str = "full", alt_circuits=None, *, program_sha256: str = "", summary: str = "",
                     discoveries=(), t0: float | None = None) -> ProgramResult:
    if mode not in ("trial", "full"):
        raise ValueError(f"mode must be 'trial' or 'full', got {mode!r}")
    t0 = time.time() if t0 is None else t0
    base = dict(program_sha256=program_sha256, summary=summary, discoveries=list(discoveries), mode=mode, spec_sha256=spec.sha256(), seeds=_seeds(spec))

    def result(valid, reason, verdict=None, alts=(), skel=True, met=None, message=""):
        return ProgramResult(valid, reason, verdict, list(alts), skel, met, wall_s=time.time() - t0, message=message, **base)

    violations = E._gate_violations(qc)
    if qc.num_qubits > spec.peak_qubit_cap():
        return result(False, "max_qubits", message=f"{qc.num_qubits} qubits > cap {spec.peak_qubit_cap()}")
    if qc.num_qubits > E.ENGINE_QUBIT_LIMIT:
        return result(False, E.REASON_ENGINE_QUBIT_LIMIT, message=E.engine_qubit_message(qc.num_qubits))
    try:
        verdict = one_verdict(qc, spec, spec.eval_budget_s)
    except E.EvalTimeout:
        return result(False, "eval_budget", message=f"nominal evaluation exceeded {spec.eval_budget_s:g} s")
    valid, reason = E._classify(verdict, violations)
    alts, skel_ok = [], True
    if valid and mode == "full" and alt_circuits:
        sk0 = skeleton(qc)
        if any(skeleton(qa) != sk0 for qa in alt_circuits):
            skel_ok, valid, reason = False, False, "skeleton"
        else:
            for (a, b), qa in zip(spec.alt_angles, alt_circuits):
                try:
                    va = one_verdict(qa, spec.with_angles(a, b), min(120.0, spec.eval_budget_s))
                except E.EvalTimeout:
                    valid, reason = False, "eval_budget"
                    break
                alts.append(va)
                ok_a, why = E._classify(va, E._gate_violations(qa))
                if not ok_a:
                    valid, reason = False, f"alt_angles:{why}"
    met, message = None, ""
    try:
        from su2plaq.compress.metrics import metrics

        met = metrics(qc, spec, measured=(mode == "full" and valid))
    except ValueError as exc:      # the lowering rejects the circuit (unitary, wide mcx, ...): there is no cost, so it cannot be archived
        if valid:
            valid, reason, message = False, "metrics", f"metrics lowering rejected the circuit: {exc}"
    return result(valid, reason, verdict, alts, skel_ok, met, message)


def build_circuits(source: bytes, specs: list, timeout: float = BUILD_TIMEOUT_S):
    """Build the circuits of exactly `source` in the j_max = 1 worker process -> (circuits, discoveries per spec)."""
    from qiskit import QuantumCircuit, qpy

    with tempfile.TemporaryDirectory(prefix="su2plaq-j1-build-") as td:
        td = pathlib.Path(td)
        prog, spec_json, out, meta, work = td / "program.py", td / "specs.json", td / "out.qpy", td / "meta.json", td / "cwd"
        prog.write_bytes(source)
        spec_json.write_text(json.dumps([s.to_dict() for s in specs]))
        work.mkdir()
        env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(work),
               "PYTHONPATH": str(ROOT / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")}
        p = subprocess.run([sys.executable, "-m", "su2plaq.j1.compress.evaluate", "--worker", str(prog), str(spec_json), str(out), str(meta)],
                           capture_output=True, text=True, timeout=timeout, env=env, cwd=str(work))
        if not meta.exists():
            raise RuntimeError(f"build worker failed (exit {p.returncode}): {p.stderr.strip()[-800:]}")
        m = json.loads(meta.read_text())
        if not isinstance(m, dict):
            raise RuntimeError("build worker wrote a malformed meta file")
        if "error" in m:
            raise (ContractError if m.get("kind") == "contract" else RuntimeError)(str(m["error"])[:2000])
        if not out.exists():
            raise RuntimeError(f"build worker exited (code {p.returncode}) without writing the circuits")
        with open(out, "rb") as fh:
            circuits = qpy.load(fh)
        if len(circuits) != len(specs) or not all(isinstance(c, QuantumCircuit) for c in circuits):
            raise RuntimeError("build worker returned the wrong number of circuits")
        disc = m.get("discoveries") if isinstance(m.get("discoveries"), list) else []
        disc = [[str(x)[:500] for x in lines][:SB.MAX_DISCOVERIES] if isinstance(lines, list) else [] for lines in disc]
        return circuits, disc + [[] for _ in range(len(specs) - len(disc))]


def evaluate_program(path, spec: J1Spec, mode: str = "full", *, cache: bool = False, root=None) -> ProgramResult:
    """As the shared `evaluate_program`; the cache is keyed by the j_max = 1 code hash `registry.code_hash(spec.encoding)`."""
    if mode not in ("trial", "full"):
        raise ValueError(f"mode must be 'trial' or 'full', got {mode!r}")
    source = pathlib.Path(path).read_bytes()
    sha = hashlib.sha256(source).hexdigest()
    cpath = ev_sha = None
    if cache and mode == "full":
        ev_sha = registry.code_hash(spec.encoding)
        cpath = P.cache_path(ev_sha, sha, spec.sha256(), root=root)
        if cpath.exists():
            cached = E._read_cache(cpath, ev_sha, sha, spec.sha256())
            if cached is not None:
                return cached
    r = _evaluate_bytes(source, sha, spec, mode)
    if cpath is not None and r.reason not in ("eval_budget", "build_timeout"):
        cpath.parent.mkdir(parents=True, exist_ok=True)
        tmp = cpath.with_suffix(".tmp")
        tmp.write_text(E._cache_blob(E.result_to_dict(r), ev_sha, sha, spec.sha256()))
        tmp.replace(cpath)
    return r


def _evaluate_bytes(source: bytes, sha: str, spec: J1Spec, mode: str) -> ProgramResult:
    t0 = time.time()
    summary, discoveries = "", []

    def fail(reason, message=""):
        return ProgramResult(False, reason, None, [], True, None, sha, time.time() - t0, discoveries, summary, mode, message,
                             spec_sha256=spec.sha256(), seeds=_seeds(spec))

    try:
        header = scan_source(source.decode())
    except (ContractError, UnicodeDecodeError, SyntaxError) as exc:
        return fail("contract", str(exc))
    summary, discoveries = header["summary"], list(header["discoveries"])
    specs = [spec] + ([spec.with_angles(a, b) for a, b in spec.alt_angles] if mode == "full" else [])
    try:
        circuits, disc = build_circuits(source, specs, BUILD_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return fail("build_timeout", f"build exceeded {BUILD_TIMEOUT_S:g} s")
    except ContractError as exc:
        return fail("contract", str(exc))
    except RuntimeError as exc:
        return fail("build_error", str(exc))
    for line in disc[0]:
        if line not in discoveries and len(discoveries) < SB.MAX_DISCOVERIES:
            discoveries.append(line)
    return evaluate_circuit(circuits[0], spec, mode, alt_circuits=circuits[1:], program_sha256=sha, summary=summary, discoveries=discoveries, t0=t0)


def _worker(path, spec_json, out, meta):
    import qiskit  # noqa: F401
    from qiskit import qpy

    import su2plaq.evaluate.sparse_sim  # noqa: F401
    from su2plaq.j1.compress import builder as JB
    from su2plaq.j1.compress import oracle

    metap, outp = pathlib.Path(meta), pathlib.Path(out)
    try:
        specs = []
        for d in json.loads(pathlib.Path(spec_json).read_text()):
            d["alt_angles"] = tuple(tuple(x) for x in d["alt_angles"])
            specs.append(J1Spec(**d))
        for name in sorted({sp.encoding for sp in specs}):       # warm-up before the guard: encoding object, class tables
            registry.get(name)
        oracle._class_h()
        E._install_audit_guard([outp, metap])
        mod = load_program(path)
        circuits, discoveries = [], []
        for sp in specs:
            b = mod.build(sp)
            if type(b) is not JB.Builder:
                raise ContractError("build(spec) must return a su2plaq.j1.compress.builder.Builder")
            circuits.append(b.circuit())
            discoveries.append(list(b.discoveries))
        with open(outp, "wb") as fh:
            qpy.dump(circuits, fh)
        metap.write_text(json.dumps({"discoveries": discoveries}))
    except ContractError as exc:
        metap.write_text(json.dumps({"error": str(exc), "kind": "contract"}))
    except BaseException as exc:   # noqa: BLE001 - the worker reports every failure of proposer code to the parent
        import traceback

        metap.write_text(json.dumps({"error": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-600:]}", "kind": "runtime"}))


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "--worker":
        _worker(*sys.argv[2:])
    else:
        raise SystemExit("usage: python -m su2plaq.j1.compress.evaluate --worker <program> <specs.json> <out.qpy> <meta.json>")
