"""Evaluation of a KS-link wrap program or circuit (prompts/505 sections 3, 4; docs/METHODS.md 14.14).  Same rules as `su2plaq.j1.wrap.evaluate`
(METHODS 14.13) with these differences: the verdict is the composition verdict `compose.evaluate_wrap` on all 38 416 inner codes of the KS-link
register (the direct method when the circuit has no usable core block) instead of `evaluate_j1` on 650 codes; the circuit carries the data
register d[24] and ancillas but no outer register; the metric `core_calls` is the number of `Builder.core` calls REPORTED BY THE BUILD WORKER (0
or 1), not the number of gate blocks that happen to equal the core's gate list (a native program may contain such a block without calling the
macro).  The verdict never depends on that number: it is decided by the circuit alone.

    python -m su2plaq.j1.kswrap.evaluate --worker <program> <specs.json> <core.qpy> <out.qpy> <meta.json>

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
from su2plaq.j1.kswrap import compose as CMP
from su2plaq.j1.kswrap import core as CORE
from su2plaq.j1.kswrap import registry
from su2plaq.j1.kswrap.spec import KSWrapSpec

ROOT = P.ROOT
BUILD_TIMEOUT_S = 120.0
ALLOWED_PROJECT_IMPORTS = {"su2plaq.j1.kswrap.oracle", "su2plaq.j1.kswrap.builder"}
FORBIDDEN = {"set_core", "seal", "_CORES", "_SEALED"}      # the evaluator installs and seals the pinned core; a program never names these
ProgramResult, ContractError, skeleton, EvalTimeout = E.ProgramResult, E.ContractError, E.skeleton, E.EvalTimeout


class CoreBuildError(RuntimeError):
    """The PINNED core program could not be built (timeout, contract or runtime error in the M13 worker).  Not a fault of the candidate program,
    so it is never reported as a result of the candidate: it propagates to the caller."""


def scan_source(source: str) -> dict:
    """Program contract + static safety net (as the shared one, with the KS wrap import list).  -> the program header; ContractError."""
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
                if a.name in FORBIDDEN:
                    raise ContractError(f"use of {a.name!r} is not allowed (the evaluator installs the core)")
            names = [f"{mod}.{a.name}" for a in node.names] if mod == "su2plaq.j1.kswrap" else [mod]
        for nm in names:
            if nm in ALLOWED_PROJECT_IMPORTS:
                continue
            if nm.split(".")[0] not in E.ALLOWED_IMPORTS:
                raise ContractError(f"import of {nm!r} is not allowed (allowed: numpy, qiskit, standard maths modules and {sorted(ALLOWED_PROJECT_IMPORTS)})")
        if isinstance(node, ast.Name) and (node.id in E.FORBIDDEN_NAMES or node.id in FORBIDDEN):
            raise ContractError(f"use of {node.id!r} is not allowed")
        if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN:
            raise ContractError(f"use of {node.attr!r} is not allowed (the evaluator installs the core)")
    return header


def load_program(path):
    path = pathlib.Path(path)
    source = path.read_text()
    header = scan_source(source)
    name = "su2plaq_kswrap_program_" + hashlib.sha256(str(path.resolve()).encode() + source.encode()).hexdigest()[:16]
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


def one_verdict(qc, core, spec: KSWrapSpec, budget: float | None):
    """The composition verdict of `qc` (the direct method if `qc` has no usable block of the stripped core circuit `core`) under the wall limit
    `budget`; the core verdict is the memoised one of `core.core_verdict`.  `E.EvalTimeout` when the limit is exceeded."""
    from su2plaq.j1.kswrap import oracle

    with E._time_limit(budget):
        cv = CORE.core_verdict(core, spec) if CMP.uses_core(qc, core) else None
        return CMP.evaluate_wrap(qc, core, oracle.target(spec), cv, tol_err=spec.tol_err, tol_gauss=spec.tol_gauss, cap=spec.support_cap)


def _seeds(spec) -> dict:
    from su2plaq.metrics.logical import SEED

    return {"trial_seed": spec.trial_seed, "transpiler_logical": SEED, "clifford_t_pass_manager": 12345, "gridsynth": 0}


def evaluate_circuit(qc, spec: KSWrapSpec, mode: str = "full", alt_circuits=None, *, cores=None, core_calls: int | None = None,
                     program_sha256: str = "", summary: str = "", discoveries=(), t0: float | None = None) -> ProgramResult:
    """Verdict and metrics of one circuit (and, in mode full, of its alternate-angle siblings).  `cores`: the stripped core circuits of the
    evaluator, [nominal] + one per alternate pair (None: the circuit is judged by the direct method).  `core_calls` is stamped into `metrics`
    (default: the number of core blocks found in the circuit)."""
    if mode not in ("trial", "full"):
        raise ValueError(f"mode must be 'trial' or 'full', got {mode!r}")
    t0 = time.time() if t0 is None else t0
    cores = list(cores) if cores is not None else [None] * (1 + len(alt_circuits or []))
    base = dict(program_sha256=program_sha256, summary=summary, discoveries=list(discoveries), mode=mode, spec_sha256=spec.sha256(), seeds=_seeds(spec))

    def result(valid, reason, verdict=None, alts=(), skel=True, met=None, message=""):
        return ProgramResult(valid, reason, verdict, list(alts), skel, met, wall_s=time.time() - t0, message=message, **base)

    n_data = registry.get(spec.encoding).n_data
    regs = [(r.name, r.size) for r in qc.qregs]
    if not regs or regs[0] != ("d", n_data) or "o" in [n for n, _ in regs]:
        return result(False, "contract", message=f"KS wrap circuits carry the data register d[{n_data}] and ancillas, and no outer register o")
    violations = E._gate_violations(qc)
    if qc.num_qubits > spec.peak_qubit_cap():
        return result(False, "max_qubits", message=f"{qc.num_qubits} qubits > cap {spec.peak_qubit_cap()}")
    if qc.num_qubits > E.ENGINE_QUBIT_LIMIT:
        return result(False, E.REASON_ENGINE_QUBIT_LIMIT, message=E.engine_qubit_message(qc.num_qubits))
    blocks = 0 if cores[0] is None else CMP.count_core_blocks(qc, cores[0])
    if blocks > 1:
        return result(False, "contract", message="a wrap calls the core at most once")
    calls = blocks if core_calls is None else int(core_calls)
    try:
        verdict = one_verdict(qc, cores[0], spec, spec.eval_budget_s)
    except EvalTimeout:
        return result(False, "eval_budget", message=f"nominal evaluation exceeded {spec.eval_budget_s:g} s")
    valid, reason = E._classify(verdict, violations)
    alts, skel_ok = [], True
    if valid and mode == "full" and alt_circuits:
        sk0 = skeleton(qc)
        if any(skeleton(qa) != sk0 for qa in alt_circuits):
            skel_ok, valid, reason = False, False, "skeleton"
        else:
            for (a, b), qa, ca in zip(spec.alt_angles, alt_circuits, cores[1:]):
                try:
                    va = one_verdict(qa, ca, spec.with_angles(a, b), spec.eval_budget_s)
                except EvalTimeout:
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
        met["core_calls"] = int(calls)
    except ValueError as exc:
        if valid:
            valid, reason, message = False, "metrics", f"metrics lowering rejected the circuit: {exc}"
    return result(valid, reason, verdict, alts, skel_ok, met, message)


def build_circuits(source: bytes, specs: list, core_source: bytes, timeout: float = BUILD_TIMEOUT_S):
    """-> (circuits, discoveries per spec, core calls per spec as reported by the worker, stripped core circuits per spec).  The pinned core is
    built first by the M13 worker (`CoreBuildError` if that fails), then the program by the KS wrap worker in a subprocess."""
    from qiskit import QuantumCircuit, qpy

    try:
        cores = CORE.core_circuits(core_source, specs)
    except (subprocess.TimeoutExpired, ContractError, RuntimeError, ValueError) as exc:
        raise CoreBuildError(f"the pinned core program could not be built: {type(exc).__name__}: {exc}") from exc
    with tempfile.TemporaryDirectory(prefix="su2plaq-kswrap-build-") as td:
        td = pathlib.Path(td)
        prog, spec_json, corep, out, meta, work = td / "program.py", td / "specs.json", td / "core.qpy", td / "out.qpy", td / "meta.json", td / "cwd"
        prog.write_bytes(source)
        spec_json.write_text(json.dumps([s.to_dict() for s in specs]))
        with open(corep, "wb") as fh:
            qpy.dump(cores, fh)
        work.mkdir()
        env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(work),
               "PYTHONPATH": str(ROOT / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")}
        p = subprocess.run([sys.executable, "-m", "su2plaq.j1.kswrap.evaluate", "--worker", str(prog), str(spec_json), str(corep), str(out), str(meta)],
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
        calls = m.get("core_calls")
        if not (isinstance(calls, list) and len(calls) == len(specs) and all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 1 for x in calls)):
            raise RuntimeError("build worker returned malformed core call counts")
        return circuits, disc + [[] for _ in range(len(specs) - len(disc))], calls, cores


def evaluate_program(path, spec: KSWrapSpec, mode: str = "full", *, core) -> ProgramResult:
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
        circuits, disc, calls, cores = build_circuits(source, specs, core_source, BUILD_TIMEOUT_S)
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
    return evaluate_circuit(circuits[0], spec, mode, alt_circuits=circuits[1:], cores=cores, core_calls=calls[0], program_sha256=sha, summary=summary,
                            discoveries=discoveries, t0=t0)


def _worker(path, spec_json, corep, out, meta):
    # heavy imports and cache warm-up first (so that they are not subject to the guard), then the guard, then the program
    import qiskit  # noqa: F401
    from qiskit import qpy

    import su2plaq.evaluate.sparse_sim  # noqa: F401
    from su2plaq.j1.kswrap import builder as WB
    from su2plaq.j1.kswrap import oracle

    metap, outp = pathlib.Path(meta), pathlib.Path(out)
    try:
        specs = []
        for d in json.loads(pathlib.Path(spec_json).read_text()):
            d["alt_angles"] = tuple(tuple(x) for x in d["alt_angles"])
            specs.append(KSWrapSpec(**d))
        with open(corep, "rb") as fh:
            cores = qpy.load(fh)
        if len(cores) != len(specs):
            raise RuntimeError("the worker got a different number of cores and specs")
        for sp, qc in zip(specs, cores):
            WB.set_core(sp, qc)
        for sp in {sp.encoding: sp for sp in specs}.values():       # warm-up before the guard: encoding object, label, code and Clebsch-Gordan tables
            registry.get(sp.encoding)
            oracle.labels(sp), oracle.codes(sp), oracle.core_codes(sp), oracle.corner_spins(sp)
        oracle.reference_basis_change(), oracle.link_states(), oracle.corner_geometry()
        for c in range(4):
            oracle.corner_cg(c)
        WB.seal()                                                   # the pinned cores stay the evaluator's: set_core raises from here on
        E._install_audit_guard([outp, metap])
        mod = load_program(path)
        circuits, discoveries, ncalls = [], [], []
        for sp in specs:
            b = mod.build(sp)
            if type(b) is not WB.Builder:
                raise ContractError("build(spec) must return a su2plaq.j1.kswrap.builder.Builder")
            circuits.append(b.circuit())
            discoveries.append(list(b.discoveries))
            ncalls.append(int(b.core_calls))
        with open(outp, "wb") as fh:
            qpy.dump(circuits, fh)
        metap.write_text(json.dumps({"discoveries": discoveries, "core_calls": ncalls}))
    except ContractError as exc:
        metap.write_text(json.dumps({"error": str(exc), "kind": "contract"}))
    except BaseException as exc:   # noqa: BLE001 - the worker reports every failure of proposer code to the parent
        import traceback

        metap.write_text(json.dumps({"error": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-600:]}", "kind": "runtime"}))


if __name__ == "__main__":
    if len(sys.argv) == 7 and sys.argv[1] == "--worker":
        _worker(*sys.argv[2:])
    else:
        raise SystemExit("usage: python -m su2plaq.j1.kswrap.evaluate --worker <program> <specs.json> <core.qpy> <out.qpy> <meta.json>")
