"""Evaluation of a wrap program or circuit (prompts/504 §3, §4; METHODS §14.13).  Same rules as `su2plaq.j1.compress.evaluate` (METHODS §9, §14.10)
with three differences: the pinned core program is built first by the M13 build worker (imported, not edited) and handed to the wrap worker;
the circuit carries the data register d of the wrapped encoding and ancillas but NO outer register, so the block evaluator `evaluate_j1` judges it
by the method inner_span on the 650 inner codes (valid because the target is the same for every outer pattern and the circuit touches no outer
qubit); and the metrics carry the key `core_calls`.

    python -m su2plaq.j1.wrap.evaluate --worker <program> <specs.json> <core.qpy> <out.qpy> <meta.json>

Modes: trial = one verdict at the nominal pair, T estimate; full = the nominal pair and the two alternate pairs with identical skeleton,
pygridsynth T.  The sandbox (static scan, audit-hooked worker with no file writes and no process creation) is that of the M13 worker."""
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
from su2plaq.j1.wrap import core as CORE
from su2plaq.j1.wrap import registry
from su2plaq.j1.wrap.spec import WrapSpec

ROOT = P.ROOT
BUILD_TIMEOUT_S = 120.0
ALLOWED_PROJECT_IMPORTS = {"su2plaq.j1.wrap.oracle", "su2plaq.j1.wrap.builder"}
WRAP_FORBIDDEN = {"set_core", "seal", "_CORES", "_SEALED"}      # the evaluator installs and seals the pinned core; a program never names these
ProgramResult, ContractError, skeleton = E.ProgramResult, E.ContractError, E.skeleton


class CoreBuildError(RuntimeError):
    """The PINNED core program could not be built (timeout, contract or runtime error in the M13 worker).  Not a fault of the candidate
    program, so it is never reported as a result of the candidate: it propagates to the caller."""


def scan_source(source: str) -> dict:
    """Program contract + static safety net (as the shared one, with the wrap import list)."""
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
            for a in node.names:
                if a.name in WRAP_FORBIDDEN:
                    raise ContractError(f"use of {a.name!r} is not allowed (the evaluator installs the core)")
            names = [f"{mod}.{a.name}" for a in node.names] if mod == "su2plaq.j1.wrap" else [mod]
        for nm in names:
            if nm in ALLOWED_PROJECT_IMPORTS:
                continue
            if nm.split(".")[0] not in E.ALLOWED_IMPORTS:
                raise ContractError(f"import of {nm!r} is not allowed (allowed: numpy, qiskit, standard maths modules and {sorted(ALLOWED_PROJECT_IMPORTS)})")
        if isinstance(node, ast.Name) and (node.id in E.FORBIDDEN_NAMES or node.id in WRAP_FORBIDDEN):
            raise ContractError(f"use of {node.id!r} is not allowed")
        if isinstance(node, ast.Attribute) and node.attr in WRAP_FORBIDDEN:
            raise ContractError(f"use of {node.attr!r} is not allowed (the evaluator installs the core)")
    return header


def _ops(qc) -> list:
    """[(name, params, qubit indices)] of a circuit without barriers."""
    return [(i.operation.name, tuple(float(x) for x in i.operation.params), tuple(qc.find_bit(q).index for q in i.qubits)) for i in qc.data
            if i.operation.name != "barrier"]


def count_core_calls(qc, core, n_data: int = 24) -> int:
    """How many times the gate sequence of `core` (the stripped core circuit: d[16] + ancillas) occurs in `qc` as a block of consecutive gates,
    same names, same angles, one consistent injective qubit map (core data qubits on data wires of `qc`, core ancillas beyond them); blocks do not
    overlap.  This is what `Builder.core` emits, counted by the evaluator from the circuit itself, never from anything the program reports: a program
    that installed a different core, or that never calls the macro, has no block that matches the pinned one."""
    want, ops = _ops(core), _ops(qc)
    n = len(want)
    if n == 0:
        return 0
    first = (want[0][0], want[0][1])

    def block(i):
        fwd, inv = {}, {}
        for (name, par, qs), (name2, par2, qs2) in zip(ops[i:i + n], want):
            if name != name2 or par != par2 or len(qs) != len(qs2):
                return False
            for a, b in zip(qs2, qs):
                if (a < 16) != (b < n_data) or fwd.setdefault(a, b) != b or inv.setdefault(b, a) != a:
                    return False
        return True

    count, i = 0, 0
    while i + n <= len(ops):
        if (ops[i][0], ops[i][1]) == first and block(i):
            count, i = count + 1, i + n
        else:
            i += 1
    return count


def load_program(path):
    path = pathlib.Path(path)
    source = path.read_text()
    header = scan_source(source)
    name = "su2plaq_wrap_program_" + hashlib.sha256(str(path.resolve()).encode() + source.encode()).hexdigest()[:16]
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


def one_verdict(qc, spec: WrapSpec, budget: float | None):
    from su2plaq.j1.evaluate import evaluate_j1
    from su2plaq.j1.wrap import oracle

    with E._time_limit(budget):
        return evaluate_j1(qc, registry.get(spec.encoding), oracle.target(spec), tol_err=spec.tol_err, tol_gauss=spec.tol_gauss, cap=spec.support_cap)


def _seeds(spec) -> dict:
    from su2plaq.metrics.logical import SEED

    return {"trial_seed": spec.trial_seed, "transpiler_logical": SEED, "clifford_t_pass_manager": 12345, "gridsynth": 0}


def evaluate_circuit(qc, spec: WrapSpec, mode: str = "full", alt_circuits=None, *, program_sha256: str = "", summary: str = "",
                     discoveries=(), core_calls: int = 0, t0: float | None = None) -> ProgramResult:
    """Verdict and metrics of one circuit (and, in mode full, of its alternate-angle siblings).  `core_calls` is stamped into `metrics`."""
    if mode not in ("trial", "full"):
        raise ValueError(f"mode must be 'trial' or 'full', got {mode!r}")
    t0 = time.time() if t0 is None else t0
    base = dict(program_sha256=program_sha256, summary=summary, discoveries=list(discoveries), mode=mode, spec_sha256=spec.sha256(), seeds=_seeds(spec))

    def result(valid, reason, verdict=None, alts=(), skel=True, met=None, message=""):
        return ProgramResult(valid, reason, verdict, list(alts), skel, met, wall_s=time.time() - t0, message=message, **base)

    n_data = registry.get(spec.encoding).n_data
    regs = [(r.name, r.size) for r in qc.qregs]
    if not regs or regs[0] != ("d", n_data) or "o" in [n for n, _ in regs]:
        return result(False, "contract", message=f"wrap circuits carry the data register d[{n_data}] and ancillas, and no outer register o")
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
        met["core_calls"] = int(core_calls)
    except ValueError as exc:      # the lowering rejects the circuit (unitary, wide mcx, ...): there is no cost, so it cannot be archived
        if valid:
            valid, reason, message = False, "metrics", f"metrics lowering rejected the circuit: {exc}"
    return result(valid, reason, verdict, alts, skel_ok, met, message)


def build_circuits(source: bytes, specs: list, core_source: bytes, timeout: float = BUILD_TIMEOUT_S):
    """Build the circuits of exactly `source` -> (circuits, discoveries per spec, core calls per spec; the calls are counted by `count_core_calls`).  The cores (one per spec: its kind, angles
    and class) are built first by the M13 worker and stripped of the outer register; then the wrap worker runs the program with them installed.
    Failures of the core build raise CoreBuildError; failures of the program raise ContractError / RuntimeError / TimeoutExpired as in M13."""
    from qiskit import QuantumCircuit, qpy

    try:
        cores = CORE.core_circuits(core_source, specs)
    except (subprocess.TimeoutExpired, ContractError, RuntimeError, ValueError) as exc:
        raise CoreBuildError(f"the pinned core program could not be built: {type(exc).__name__}: {exc}") from exc
    with tempfile.TemporaryDirectory(prefix="su2plaq-wrap-build-") as td:
        td = pathlib.Path(td)
        prog, spec_json, corep, out, meta, work = td / "program.py", td / "specs.json", td / "core.qpy", td / "out.qpy", td / "meta.json", td / "cwd"
        prog.write_bytes(source)
        spec_json.write_text(json.dumps([s.to_dict() for s in specs]))
        with open(corep, "wb") as fh:
            qpy.dump(cores, fh)
        work.mkdir()
        env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(work),
               "PYTHONPATH": str(ROOT / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")}
        p = subprocess.run([sys.executable, "-m", "su2plaq.j1.wrap.evaluate", "--worker", str(prog), str(spec_json), str(corep), str(out), str(meta)],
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
        calls = [count_core_calls(c, k, registry.get(sp.encoding).n_data) for c, k, sp in zip(circuits, cores, specs)]       # counted here, from the circuits and the evaluator's own cores
        return circuits, disc + [[] for _ in range(len(specs) - len(disc))], calls


def evaluate_program(path, spec: WrapSpec, mode: str = "full", *, core) -> ProgramResult:
    """Verdict and metrics of the wrap program `path` with the pinned core program file `core`.  ValueError for a bad mode or if
    sha256(core) != spec.core_sha256 (another core is another task)."""
    if mode not in ("trial", "full"):
        raise ValueError(f"mode must be 'trial' or 'full', got {mode!r}")
    core_source = pathlib.Path(core).read_bytes()
    if CORE.sha256(core_source) != spec.core_sha256:
        raise ValueError("the core program does not have the sha256 recorded in the spec")
    source = pathlib.Path(path).read_bytes()
    sha = hashlib.sha256(source).hexdigest()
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
        circuits, disc, calls = build_circuits(source, specs, core_source, BUILD_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return fail("build_timeout", f"build exceeded {BUILD_TIMEOUT_S:g} s")
    except ContractError as exc:
        return fail("contract", str(exc))
    except CoreBuildError:
        raise
    except RuntimeError as exc:
        return fail("build_error", str(exc))
    for line in disc[0]:
        if line not in discoveries and len(discoveries) < SB.MAX_DISCOVERIES:
            discoveries.append(line)
    return evaluate_circuit(circuits[0], spec, mode, alt_circuits=circuits[1:], program_sha256=sha, summary=summary, discoveries=discoveries,
                            core_calls=calls[0], t0=t0)


def _worker(path, spec_json, corep, out, meta):
    # heavy imports and cache warm-up first (so that they are not subject to the guard), then the guard, then the program
    import qiskit  # noqa: F401
    from qiskit import qpy

    import su2plaq.evaluate.sparse_sim  # noqa: F401
    from su2plaq.j1.wrap import builder as WB
    from su2plaq.j1.wrap import oracle

    metap, outp = pathlib.Path(meta), pathlib.Path(out)
    try:
        specs = []
        for d in json.loads(pathlib.Path(spec_json).read_text()):
            d["alt_angles"] = tuple(tuple(x) for x in d["alt_angles"])
            specs.append(WrapSpec(**d))
        with open(corep, "rb") as fh:
            cores = qpy.load(fh)
        if len(cores) != len(specs):
            raise RuntimeError("the worker got a different number of cores and specs")
        for sp, qc in zip(specs, cores):
            WB.set_core(sp, qc)
        for sp in {sp.encoding: sp for sp in specs}.values():       # warm-up before the guard: encoding object, label and code tables
            registry.get(sp.encoding)
            oracle.labels(sp), oracle.codes(sp), oracle.core_codes(sp), oracle.corner_spins(sp)
        oracle.reference_transcoder()
        WB.seal()                                                   # the pinned cores stay the evaluator's: set_core raises from here on
        E._install_audit_guard([outp, metap])
        mod = load_program(path)
        circuits, discoveries = [], []
        for sp in specs:
            b = mod.build(sp)
            if type(b) is not WB.Builder:
                raise ContractError("build(spec) must return a su2plaq.j1.wrap.builder.Builder")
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
    if len(sys.argv) == 7 and sys.argv[1] == "--worker":
        _worker(*sys.argv[2:])
    else:
        raise SystemExit("usage: python -m su2plaq.j1.wrap.evaluate --worker <program> <specs.json> <core.qpy> <out.qpy> <meta.json>")
