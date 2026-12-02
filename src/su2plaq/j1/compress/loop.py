"""The j_max = 1 compression loop (prompts/501): seeds, rounds, robust key and headline, stop rule, briefs, CLI.

    python -m su2plaq.j1.compress.loop seed [--dry-run] | round --round r | candidate <program.py> [--trial|--full] [--kind K] [--sigma s]
        | ideation | brief --round r --family F | headline [--refresh] | stop-state | structure

Uses the shared archive, cost key, cells, angle set and robust-key definition (METHODS §9, §12.4) by import; evaluates with
`su2plaq.j1.compress.evaluate`.  Unhashed (decides no verdict and no archive metric).  Registers nothing in shared tables."""
from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import time

import numpy as np

from su2plaq.compress import archive as A
from su2plaq.compress import provenance as P
from su2plaq.compress import robust as RB
from su2plaq.j1.compress import evaluate as JE
from su2plaq.j1.compress import registry, seeds
from su2plaq.j1.compress.spec import J1Spec, default_spec

ROOT = P.ROOT
ENC, KIND = "spinnet_j1", "step"
SEED_FAMILY = "seed"
SEED_LABELS = ("general", "general+polish")
EXTERNAL_LABELS = ("qiskit_l3",)
L3_EVAL_BUDGET_S = 3600.0
STOP_MAX_ROUNDS, STOP_NO_GAIN_ROUNDS, STOP_MAX_SESSIONS = 8, 3, 20
T_NOISE_PER_ROTATION, N_ANGLE_PAIRS = 1, 20
L3_SEED, L3_WINDOW = 12345, 32
LEAN_NA = {"status": "n_a", "reason": "no Lean checker at j_max = 1 (METHODS 14.9)"}
HEADLINE_RULE_SECTION = (
    "## Headline rule\n\n"
    "The archive key counts T at the nominal angle pair. The number reported for this loop (the headline) is the valid entry with the smallest "
    "robust key (CX, T summed over 20 fixed random angle pairs, angle-linear first, depth_CT summed over the same pairs, qubits). A rewrite "
    "that only shifts rotation angles by constants to shorten the synthesis words at the nominal pair does not improve the headline; an "
    "angle with a constant term is ranked behind an otherwise equal angle-linear program. Every headline is reported together with the "
    "split error of the target.\n")
BRIEF_NOTE = (
    "**j_max = 1 note (prompts/501).** The target is the whole step on the 16 + 16 qubit register; the 16 class factors must act in the fixed "
    "order s = 0..15 (they do not commute), but gates of neighbouring factors may be merged, shared or cancelled as long as the product is "
    "exact. `--kind class --sigma s` checks one factor in seconds. Facts you may rely on (numerical, from the oracle; see the structure "
    "file): inside a class the pairs are disjoint and every coupling is real; a code outside the class (some inner link with a spin the "
    "class does not move) and a code with no partner are left unchanged; the couplings of a class take few distinct values (at most 18 "
    "signed values); a coupling is a product of four corner factors, each a function of the two inner links at that corner and its corner "
    "spin; only 650 of the 65536 data codes are valid (thermometer rule on every two-bit field, triangle rule at every corner), so a "
    "control whose value is implied on the valid codes can be dropped; the reference circuit uses one full 12-control ladder per pair "
    "and shares nothing between pairs or classes. Outer qubits may be used as controls only. Memory: run every evaluation through "
    "`tools/run-capped`; never start more than two evaluations at a time.")


def _root(root=None) -> pathlib.Path:
    return pathlib.Path(root) if root is not None else ROOT


def _utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def spec(kind: str = KIND, sigma: int | None = None, encoding: str = ENC) -> J1Spec:
    return default_spec(encoding, kind, sigma)


def split_error(beta: float) -> float:
    """||U_B(beta) - exp(-i beta H_B)||_2 on the inner labels: the distance of the class-product magnetic layer from the exact exponential."""
    from su2plaq.j1 import exact

    return float(np.linalg.norm(exact.inner_target("UB", beta=beta) - exact.inner_target("UBexact", beta=beta), 2))


# ------------------------------------------------------------------------------------------------ seeds
def general_circuit(sp: J1Spec):
    """The M12 general circuit for the spec (registers d, o, ancillas)."""
    from su2plaq.j1 import exact
    from su2plaq.j1 import spinnet_circuits as SC

    if sp.kind == "UE":
        return SC.build_UE(sp.alpha, with_outer=True)
    if sp.kind == "UB":
        return SC.build_UB(sp.beta, with_outer=True)
    if sp.kind == "class":
        return SC.build_class(exact.CLASS_ORDER[sp.sigma], sp.beta, with_outer=True)
    return SC.build_step(sp.alpha, sp.beta, with_outer=True)


def general_program_path(root=None) -> pathlib.Path:
    """<root>/compress/programs/spinnet_j1/seed/000-general.py (written once from `seeds.GENERAL_PROGRAM`; immutable afterwards)."""
    f = _root(root) / "compress" / "programs" / ENC / SEED_FAMILY / "000-general.py"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(seeds.GENERAL_PROGRAM)
    return f


def polished(sp: J1Spec):
    """(circuit, log): the general circuit after the two exact structural rewrites of `compress.passes` (cancel adjacent inverse pairs, merge
    adjacent rotations).  No validity decision here: the seed is evaluated like every other candidate."""
    from su2plaq.compress import passes

    qc = general_circuit(sp)
    ops = [(i.operation.name, tuple(float(x) for x in i.operation.params), tuple(qc.find_bit(q).index for q in i.qubits)) for i in qc.data
           if i.operation.name != "barrier"]
    new, n_cancel, n_merge = passes._cancel_and_merge(ops)
    return passes._rebuild(qc, new), [f"cancel_inverse_pairs: {n_cancel} gates removed", f"merge_adjacent_rotations: {n_merge} rotations merged"]


def qiskit_l3(sp: J1Spec, seed: int = L3_SEED, window: int = L3_WINDOW):
    """Qiskit level-3 baseline, as `compress.baselines.qiskit_l3`: windows of `window` instructions, fixed transpiler seed, Builder basis."""
    from qiskit import QuantumCircuit, transpile

    from su2plaq.compress import builder as B

    qc = general_circuit(sp)
    out = QuantumCircuit(*qc.qregs, global_phase=qc.global_phase, name="qiskit_l3")
    data = list(qc.data)
    for s0 in range(0, len(data), window):
        chunk = data[s0:s0 + window]
        qs = sorted({qc.find_bit(q).index for i in chunk for q in i.qubits})
        idx = {q: k for k, q in enumerate(qs)}
        sub = QuantumCircuit(len(qs))
        for i in chunk:
            sub.append(i.operation, [idx[qc.find_bit(q).index] for q in i.qubits])
        t = transpile(sub, basis_gates=sorted(B.BASIS), optimization_level=3, seed_transpiler=seed, qubits_initially_zero=False)
        out.compose(t, qubits=[out.qubits[q] for q in qs], inplace=True)
    return out


def program_source(circuit_fn, sp: J1Spec, *, summary: str, family: str = SEED_FAMILY, parent: str | None = None) -> str:
    """Gate-list program that rebuilds `circuit_fn(spec)` through the j_max = 1 Builder, angles as fitted linear functions of spec.alpha /
    spec.beta (`compress.baselines._fit_angles`: ValueError when the skeleton or an angle is not angle-linear)."""
    from su2plaq.compress import baselines as BL

    gates, coeffs = BL._fit_angles(circuit_fn, sp)
    enc = registry.get(sp.encoding)
    n_anc = max(0, max(max(qs) for _, _, qs in gates) + 1 - (enc.n_data + enc.n_outer))
    lines = [f'"""SUMMARY: {summary}', "", '"""', f"FAMILY = {family!r}", f"PARENT = {parent!r}", "",
             "from su2plaq.j1.compress.builder import Builder", "", "", "def build(spec):", "    b = Builder(spec)"]
    if n_anc:
        lines.append(f'    b.alloc({n_anc}, "work")')
    for (name, params, qs), c in zip(gates, coeffs):
        lines.append(f"    b.{name}({', '.join(([BL._expr(*c)] if params else []) + [str(q) for q in qs])})")
    return "\n".join(lines + ["    return b", ""])


def seed_candidates(sp: J1Spec, root) -> list:
    """[(label, program path)] in SEED_LABELS order; the generated gate-list program is written once under root (`program_source` raises
    ValueError if the polished circuit is not angle-linear: no silent fallback)."""
    root = _root(root)
    d = root / "compress" / "programs" / sp.encoding / SEED_FAMILY
    general = general_program_path(root)
    f = d / "010-general_polish.py"
    if not f.exists():
        f.write_text(program_source(lambda s: polished(s)[0], sp, summary="the general circuit after the deterministic polish passes (gate list)."))
    return [("general", general), ("general+polish", f)]


# ------------------------------------------------------------------------------------------------ rounds
def entry_for(result, *, program_path: str, family: str, round: int, parent: str | None, encoding: str = ENC) -> A.Entry:
    """Archive entry of a j_max = 1 result: the shared entry with both hash stamps = `registry.code_hash(encoding)` and the Lean field n_a."""
    e = A.entry_from_result(result, program_path=program_path, family=family, round=round, parent=parent)
    e.evaluator_sha256 = e.encoding_sha256 = registry.code_hash(encoding)
    e.lean = dict(LEAN_NA)
    return e


def _rel(path, root: pathlib.Path) -> str:
    p = pathlib.Path(path).resolve()
    for base in (root.resolve(), ROOT.resolve()):
        try:
            return str(p.relative_to(base))
        except ValueError:
            continue
    return str(p)


def _archive(root, sp) -> A.Archive:
    return A.Archive.load(sp.encoding, root=_root(root), n_alt=len(sp.alt_angles), strict=True)


def _seen(root: pathlib.Path, arch) -> set:
    seen = {e.program_sha256 for e in arch.entries()}
    f = root / "compress" / "attempts" / f"{arch.encoding}.jsonl"
    if f.exists():
        seen |= {json.loads(x).get("program_sha256") for x in f.read_text().splitlines() if x.strip()}
    return seen


def external_l3(sp: J1Spec, verify: bool = True) -> dict:
    """The Qiskit level-3 comparison row (never archived): counts, and with `verify` ONE verdict at the nominal pair under
    L3_EVAL_BUDGET_S (measured 554 s: the transpiled circuit keeps far more amplitudes alive than the general circuit)."""
    from su2plaq.compress.metrics import metrics

    qc = qiskit_l3(sp)
    row = {"source": "qiskit_l3", "window": L3_WINDOW, "seed": L3_SEED, "archived": False, "metrics": metrics(qc, sp, measured=False), "verified": None}
    if verify:
        t0 = time.time()
        try:
            v = JE.one_verdict(qc, sp, L3_EVAL_BUDGET_S)
            row.update(verified=bool(v.ok and v.certified), reason=v.reason, total_error=v.total_error, wall_s=time.time() - t0)
        except JE.E.EvalTimeout:
            row.update(verified=False, reason="eval_budget", wall_s=time.time() - t0)
    return row


def run_round(round: int, evaluate: bool = True, dry_run: bool = False, root=None, proposals: list | None = None, kind: str = KIND,
              external: bool = False) -> dict:
    """One round (0 = the seeds).  Writes the archive, results/compress/spinnet_j1/{round-rrr.json, feedback/<id>.json, stop.json},
    compress/attempts/spinnet_j1.jsonl and compress/discoveries/spinnet_j1.md under `root`.  Never touches git.
    -> {"round", "n_valid", "n_invalid", "best_key", "entries"}."""
    from su2plaq.compress import builder as SB
    from su2plaq.metrics.provenance import provenance

    root = _root(root)
    sp = spec(kind)
    arch = _archive(root, sp)
    t0 = time.time()
    auto = proposals is None                        # programs discovered under compress/programs (not given by the caller)
    results = []                                    # (label, result, program path (relative), family, parent)
    if round == 0 and proposals is None:
        for label, path in (seed_candidates(sp, root) if evaluate else []):
            results.append((label, JE.evaluate_program(path, sp, "full", cache=not dry_run, root=root), _rel(path, root), SEED_FAMILY, None))
    else:
        if proposals is None:
            seen, proposals = _seen(root, arch), []
            base = root / "compress" / "programs" / sp.encoding
            for fam in sorted(p for p in base.iterdir() if p.is_dir() and p.name != SEED_FAMILY) if base.is_dir() else []:
                proposals += [str(f) for f in sorted(fam.glob("*.py")) if hashlib.sha256(f.read_bytes()).hexdigest() not in seen]
        earlier = {e.id for e in arch.entries() if e.round < round}
        for path in (proposals if evaluate else []):
            try:
                hdr = SB.parse_program_header(pathlib.Path(path).read_text())
                fam, par = hdr["family"], hdr["parent"]
            except (SB.BuilderError, OSError, UnicodeDecodeError):
                hdr, fam, par = None, "unknown", None
            if hdr is not None and par is not None and par not in earlier:      # lineage rule: PARENT is None or an archive entry of an earlier round
                src = pathlib.Path(path).read_bytes()
                r = JE.ProgramResult(False, "parent_unknown", None, [], True, None, hashlib.sha256(src).hexdigest(), 0.0, list(hdr["discoveries"]),
                                     hdr["summary"], "full", f"PARENT = {par!r} is not an archive entry of an earlier round", spec_sha256=sp.sha256())
            else:
                r = JE.evaluate_program(path, sp, "full", cache=not dry_run, root=root)
            results.append((pathlib.Path(path).stem, r, _rel(path, root), fam, par))
    rfile = root / "results" / "compress" / sp.encoding / f"round-{round:03d}.json"
    if evaluate and auto and not results and rfile.exists():
        # Resume: this round was already evaluated and archived (e.g. the run died while computing robust keys).  Nothing new to evaluate:
        # keep the round file as written (rewriting it would replace the candidate records by an empty list) and finish the bookkeeping.
        old = json.loads(rfile.read_text())
        if kind == KIND:
            stop_state(root)
        return {k: old[k] for k in ("round", "n_valid", "n_invalid", "best_key", "entries")}
    fdir = root / "results" / "compress" / sp.encoding / "feedback"
    fdir.mkdir(parents=True, exist_ok=True)
    adir = root / "compress" / "attempts"
    adir.mkdir(parents=True, exist_ok=True)
    ids, invalid, records = [], [], []
    known = {x.id for x in arch.entries()}
    for label, r, pp, fam, par in results:
        e = entry_for(r, program_path=pp, family=fam, round=round, parent=par, encoding=sp.encoding)
        if e.id in {x.id for x in arch.entries()}:
            e.id = f"{e.id}-{r.program_sha256[:6] or int(time.time())}"
        (fdir / f"{e.id}.json").write_text(json.dumps(JE.E.result_to_dict(r), indent=1))
        with open(adir / f"{sp.encoding}.jsonl", "a") as fh:
            fh.write(json.dumps({"id": e.id, "round": round, "family": fam, "valid": r.valid, "reason": r.reason, "key": list(e.key), "summary": r.summary,
                                 "written_utc": e.written_utc, "program_sha256": r.program_sha256, "parent": par, "parent_known": par is None or par in known}) + "\n")
        if r.discoveries:
            ddir = root / "compress" / "discoveries"
            ddir.mkdir(parents=True, exist_ok=True)
            with open(ddir / f"{sp.encoding}.md", "a") as fh:
                fh.writelines(f"- {e.id}: {line}\n" for line in r.discoveries)
        if arch.insert(e):
            ids.append(e.id)
            known.add(e.id)
        else:
            invalid.append({"id": e.id, "label": label, "reason": r.reason, "message": r.message})
        v = e.verdict_nominal or {}
        records.append({"label": label, "id": e.id, "family": fam, "program_sha256": e.program_sha256, "program_path": pp, "valid": e.valid, "reason": e.reason,
                        "key": list(e.key) if e.valid else None, "metrics": e.metrics_raw, "parent": par,
                        "verdict": {k: v.get(k) for k in ("ok", "total_error", "block_error", "dropped_total", "leak_amplitude", "span_leak", "gauss_residual",
                                                         "certified", "engine", "method", "n_inputs")},
                        "alt_ok": [bool(a.get("ok")) for a in e.verdicts_alt], "skeleton_equal": e.skeleton_equal, "wall_s": r.wall_s})
    arch.save()
    best = arch.best()
    info = {"round": round, "n_valid": len(ids), "n_invalid": len(invalid), "best_key": list(best.key) if best else None, "entries": ids}
    h = registry.code_hash(sp.encoding)
    out = {**info, "encoding": sp.encoding, "kind": kind, "jmax": 1.0, "provenance": provenance({"trial_seed": sp.trial_seed}), "evaluator_sha256": h,
           "encoding_sha256": h, "shared_evaluator_sha256": P.code_hash(), "spec_sha256": sp.sha256(), "invalid": invalid, "candidates": records,
           "external": [external_l3(sp)] if (external and round == 0 and proposals is None) else [],
           "split_error": {"beta": sp.beta, "value": split_error(sp.beta)},
           "synthesis_verification": {"ok": None, "reason": "not simulated at j_max = 1 (METHODS 14.7); bound N_rot * eps",
                                      "bound": (best.metrics_raw["n_rot"] * sp.eps) if best else None},
           "wall_s": time.time() - t0, "written_utc": _utc()}
    rdir = root / "results" / "compress" / sp.encoding
    (rdir / f"round-{round:03d}.json").write_text(json.dumps(out, indent=1, default=str))
    if kind == KIND and evaluate:
        stop_state(root)
    return info


def seed_round(root=None, dry_run: bool = False, external: bool = True) -> dict:
    """Round 0: the archived seeds SEED_LABELS and, with `external`, the Qiskit level-3 comparison row (about 10 minutes)."""
    return run_round(0, evaluate=True, dry_run=dry_run, root=root, external=external)


# ------------------------------------------------------------------------------------------------ robust key, headline
ROBUST_BUILD_CHUNK = 3     # specs per build-worker call: the number of specs one full evaluation builds in ONE call (nominal + 2 alternates)


def build_chunked(source: bytes, specs: list, chunk: int = ROBUST_BUILD_CHUNK, timeout: float | None = None) -> list:
    """Circuits of `source` at `specs`, built in worker calls of at most `chunk` specs each.  Every call has the build budget
    `JE.BUILD_TIMEOUT_S` (unchanged: the sandbox rule 'a build of one evaluation's specs fits in 120 s' keeps its meaning); the 21 builds
    of a robust key are not required to fit into ONE call.  A call that exceeds the budget raises `RuntimeError` naming the chunk: that program
    is too slow to build and must be reported, not retried with a larger budget."""
    import subprocess

    timeout = JE.BUILD_TIMEOUT_S if timeout is None else timeout
    out = []
    for k in range(0, len(specs), chunk):
        part = specs[k:k + chunk]
        try:
            circuits, _ = JE.build_circuits(source, part, timeout)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"build of specs {k}..{k + len(part) - 1} exceeded the build budget of {timeout:g} s "
                               f"(program sha256 {hashlib.sha256(source).hexdigest()[:12]})") from exc
        out += list(circuits)
    return out


def robust_metrics(kind: str, program_path, root=None, encoding: str = ENC) -> dict:
    """Angle-averaged cost of a program (the record of `compress.robust.robust_metrics`): rebuilt at the 20 pairs of the locked angle set and at
    the nominal pair through the j_max = 1 worker; rho from the generic linear fit (no constant term allowed)."""
    from su2plaq.compress import metrics as M

    sp = default_spec(encoding, kind) if kind != "class" else None
    if sp is None:
        raise ValueError("robust metrics are defined for the kinds step, UB, UE")
    src = RB._program_file(program_path, root).read_bytes()
    specs = [sp.with_angles(a, b) for a, b in RB.ANGLE_SET]
    circuits = build_chunked(src, [*specs, sp])
    nominal, circuits = circuits[-1], circuits[:-1]
    skeleton_equal = len({tuple(map(tuple, JE.skeleton(c))) for c in [*circuits, nominal]}) == 1
    ms = [M.metrics(c, s, measured=True) for c, s in zip(circuits, specs)]
    t_eps, depth_ct = [int(m["t_eps"]) for m in ms], [int(m["depth_ct"]) for m in ms]
    pairs = [*RB.ANGLE_SET, (sp.alpha, sp.beta)]
    linear, why = RB.generic_angle_linear([*circuits, nominal], pairs) if skeleton_equal else (False, "skeleton changes over the angle set")
    out = {"program_sha256": hashlib.sha256(src).hexdigest(), "angle_set_sha256": RB.angle_set_sha256(), "skeleton_equal": skeleton_equal,
           "t_eps": t_eps, "depth_ct": depth_ct, "t_sum": sum(t_eps), "depth_sum": sum(depth_ct), "t_mean": sum(t_eps) / len(t_eps),
           "cx": int(ms[0]["cx"]), "qubits": int(ms[0]["qubits"]), "n_rot": int(ms[0]["n_rot"]), "t_fixed": int(ms[0]["t_fixed"]),
           "angle_linear": bool(linear), "export_status": str(why)}
    off = RB.angle_offsets([*circuits, nominal], pairs) if skeleton_equal else {"class": None, "offset_units": None}
    out["offset_class"], out["offset_units"] = off["class"], off["offset_units"]
    out["robust_key"] = (out["cx"], out["t_sum"], 0 if linear else 1, out["depth_sum"], out["qubits"]) if skeleton_equal else None
    return out


def headline(kind: str = KIND, root=None, refresh: bool = False, encoding: str = ENC) -> dict:
    """The valid entry with the smallest robust key (ties: archive key, id).  Cache: results/compress/<encoding>/robust.json, keyed by the
    j_max = 1 code hash, the angle-set hash and each program hash.  -> {"id", "robust_key", "t_mean", "archive_best",
    "archive_best_robust_key", "ranking": [...], "unrankable": [...], "split_error_nominal", "angle_set_sha256"}."""
    root = _root(root)
    sp = default_spec(encoding, kind)
    arch = _archive(root, sp)
    best = arch.best()
    cache_file = root / "results" / "compress" / encoding / ("robust.json" if kind == registry.info(encoding).loop_kind else f"robust-{kind}.json")
    h, as_sha = registry.code_hash(encoding), RB.angle_set_sha256()
    cached = {}
    if cache_file.exists() and not refresh:
        c = json.loads(cache_file.read_text())
        if c.get("evaluator_sha256") == h and c.get("angle_set", {}).get("sha256") == as_sha and c.get("robust_constants_sha256") == RB.robust_constants_sha256():
            cached = c.get("entries", {})
    store = {"angle_set": RB._angle_set_record(), "evaluator_sha256": h, "encoding_sha256": h, "robust_constants_sha256": RB.robust_constants_sha256(), "entries": {}}
    rows, unrankable = [], []
    try:
        for e in sorted(arch.entries(), key=lambda x: x.id):
            if not RB._has_program(e, root):
                unrankable.append(e.id)
                continue
            rec = cached.get(e.id)
            if rec is None or rec.get("program_sha256") != e.program_sha256 or rec.get("angle_set_sha256") != as_sha:
                rec = robust_metrics(kind, RB._program_file(e.program_path, root), root=root, encoding=encoding)
                if rec["program_sha256"] != e.program_sha256:
                    raise RuntimeError(f"program file of {e.id} ({e.program_path}) differs from the archived sha256")
                rec = json.loads(json.dumps(rec))
            store["entries"][e.id] = rec
            if rec["robust_key"] is None:
                unrankable.append(e.id)
                continue
            rows.append({"id": e.id, "robust_key": tuple(rec["robust_key"]), "t_mean": rec["t_mean"], "archive_key": tuple(int(x) for x in e.key),
                         "family": e.family, "round": e.round, "cx": rec["cx"], "qubits": rec["qubits"], "n_rot": rec["n_rot"], "t_fixed": rec["t_fixed"],
                         "t_nominal": int(e.key[1]), "depth_mean": rec["depth_sum"] / len(rec["depth_ct"]), "angle_linear": rec["angle_linear"],
                         "offset_class": rec.get("offset_class")})
    finally:
        if store["entries"]:
            RB._atomic_write_text(cache_file, json.dumps(store, indent=1))
    rows.sort(key=lambda r: (r["robust_key"], r["archive_key"], r["id"]))
    top = rows[0] if rows else None
    best_row = next((r for r in rows if best is not None and r["id"] == best.id), None)
    return {"id": top["id"] if top else None, "robust_key": top["robust_key"] if top else None, "t_mean": top["t_mean"] if top else None,
            "archive_best": best.id if best else None, "archive_best_robust_key": best_row["robust_key"] if best_row else None,
            "ranking": rows, "unrankable": sorted(unrankable), "split_error_nominal": split_error(sp.beta), "angle_set_sha256": as_sha}


# ------------------------------------------------------------------------------------------------ stop rule
def stop_key(rec: dict) -> tuple:
    return (int(rec["cx"]), int(rec["t_sum"]), int(rec["rho"]), int(rec["qubits"]))


def improves(new: dict | None, old: dict | None) -> bool:
    """METHODS-lsh L14 rule: lexicographic (CX, sum T, rho, qubits); at equal CX, N_rot and T_fixed a sum-T difference of at most
    20 * N_rot * T_NOISE_PER_ROTATION is a tie (then rho, qubits decide)."""
    if new is None:
        return False
    if old is None:
        return True
    if (new["cx"], new["n_rot"], new["t_fixed"]) == (old["cx"], old["n_rot"], old["t_fixed"]) and \
            abs(new["t_sum"] - old["t_sum"]) <= N_ANGLE_PAIRS * T_NOISE_PER_ROTATION * new["n_rot"]:
        return (int(new["rho"]), int(new["qubits"])) < (int(old["rho"]), int(old["qubits"]))
    return stop_key(new) < stop_key(old)


def stop_record(entry_id: str, root=None) -> dict:
    h = headline(KIND, root)
    row = next(r for r in h["ranking"] if r["id"] == entry_id)
    k = row["robust_key"]
    return {"id": entry_id, "cx": int(k[0]), "t_sum": int(k[1]), "rho": int(k[2]), "qubits": int(k[4]), "n_rot": int(row["n_rot"]), "t_fixed": int(row["t_fixed"])}


def stop_state(root=None) -> dict:
    """Recomputed from the round files and the headline after each round; written to results/compress/spinnet_j1/stop.json.
    -> {"rounds": [{"round", "headline_id", "robust_key", "record", "improved"}], "streak", "sessions", "stop", "reason",
    "split_error_nominal"}; sessions = distinct (round, family) with round >= 1 in the attempts log + 1 if the ideation file exists."""
    root = _root(root)
    rdir = root / "results" / "compress" / ENC
    f = rdir / "stop.json"
    prev = json.loads(f.read_text()) if f.exists() else {"rounds": []}
    done = {r["round"] for r in prev["rounds"]}
    rounds = list(prev["rounds"])
    for rf in sorted(rdir.glob("round-[0-9][0-9][0-9].json")):
        r = int(rf.stem.split("-")[1])
        if r in done:
            continue
        h = headline(KIND, root)
        top = next((x for x in h["ranking"] if x["round"] <= r), None)         # a resumed run may find later entries in the archive
        rec = stop_record(top["id"], root) if top else None
        last = next((x["record"] for x in reversed(rounds) if x["improved"]), None)
        rounds.append({"round": r, "headline_id": top["id"] if top else None, "robust_key": list(top["robust_key"]) if top else None, "record": rec,
                       "improved": improves(rec, last)})
    streak = 0
    for x in reversed(rounds):
        if x["improved"]:
            break
        streak += 1
    att = root / "compress" / "attempts" / f"{ENC}.jsonl"
    sess = {(a["round"], a["family"]) for a in (json.loads(x) for x in att.read_text().splitlines() if x.strip()) if a["round"] >= 1} if att.exists() else set()
    sessions = len(sess) + int((root / "compress" / "ideation" / f"{ENC}.md").exists())
    last_round = max((x["round"] for x in rounds), default=-1)
    reason = ("max_rounds" if last_round >= STOP_MAX_ROUNDS else "max_sessions" if sessions >= STOP_MAX_SESSIONS
              else "no_gain" if streak >= STOP_NO_GAIN_ROUNDS else None)
    out = {"rounds": rounds, "streak": streak, "sessions": sessions, "stop": reason is not None, "reason": reason,
           "split_error_nominal": split_error(spec().beta), "written_utc": _utc()}
    rdir.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, indent=1))
    return out


# ------------------------------------------------------------------------------------------------ briefs
def _spec_file(root: pathlib.Path) -> pathlib.Path:
    f = root / "compress" / "specs" / f"{ENC}-{KIND}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(spec().render())
    return f


def structure_facts() -> dict:
    """Numerical facts for proposers (no Lean at j_max = 1): counts, pairs and coupling values per class, reference-circuit cost."""
    from su2plaq.j1.compress import oracle

    sp = spec()
    facts = [{"name": "valid_data_codes", "value": int(len(oracle.codes(sp))), "proved_by": "numerical"},
             {"name": "classes", "value": 16, "proved_by": "numerical"}]
    for s in range(16):
        v = np.array([p[2] for p in oracle.class_pairs(sp, s)])
        facts.append({"name": f"class_{s:02d}", "value": {"sigma": list(oracle.class_order()[s]), "pairs": int(len(v)),
                                                         "signed_values": int(len(set(np.round(v, 10)))), "moduli": int(len(set(np.round(np.abs(v), 10))))},
                      "proved_by": "numerical"})
    return {"facts": facts, "provenance": {"encoding": ENC, "evaluator_sha256": registry.code_hash(ENC)}}


def write_structure(root=None) -> pathlib.Path:
    f = _root(root) / registry.info(ENC).structure_json
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(structure_facts(), indent=1))
    return f


def make_ideation_brief(root=None) -> pathlib.Path:
    from su2plaq.j1.compress import render

    root = _root(root)
    sf = _spec_file(root)
    out = root / "compress" / "briefs" / ENC / "ideation.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        f"# Ideation brief: `{ENC}` / `{KIND}` (j_max = 1)\n\n"
        f"Read the task specification `{_rel(sf, root)}` and nothing else about previous solutions (no seeds, no archive).\n"
        f"Structure facts (numerical): `{registry.info(ENC).structure_json}`.\n\n"
        f"Write `compress/ideation/{ENC}.md`: at most 5 families, one datapath idea each (what the registers and ancillas hold, which gates carry "
        f"the weight, why it should beat one ladder per pair), most promising first. Look at the target with `{render.ORACLE_CMD} --pairs s`; "
        "write scratch files only under `scratch/proposer/`. Do not write programs in this session.\n\n" + BRIEF_NOTE + "\n")
    return out


def make_brief(round: int, family: str, root=None) -> pathlib.Path:
    from su2plaq.j1.compress import render

    root = _root(root)
    sp = spec()
    sf = _spec_file(root)
    arch = _archive(root, sp)
    parent = arch.family_best(family) if family != SEED_FAMILY else None
    has_file = lambda e: RB._has_program(e, root)
    ranked = [e for e in sorted(arch.elites().values(), key=lambda x: (tuple(x.key), x.id)) if (parent is None or e.id != parent.id) and has_file(e)]
    alts, fams = [], set()
    for e in ranked:
        if e.family != family and e.family not in fams and len(alts) < 3:
            alts.append(e)
            fams.add(e.family)
    alts += [e for e in ranked if e not in alts][:max(0, 3 - len(alts))]
    gb = arch.best()
    if round % 3 == 0 and gb is not None and has_file(gb) and (parent is None or gb.id != parent.id) and gb not in alts:
        alts = alts[:2] + [gb]
    cost = lambda e: f"CX {e.key[0]:g}, T_eps {e.key[1]:g}, depth_CT {e.key[2]:g}, qubits {e.key[3]:g}"
    lines = [f"# Brief: `{ENC}` / `{KIND}` (j_max = 1), round {round}, family `{family}`\n",
             "**Task.** Rewrite the parent to improve the key; return the complete program.\n",
             f"- Task specification: `{_rel(sf, root)}`", f"- Structure facts (numerical): `{registry.info(ENC).structure_json}`",
             f"- Check a draft: `{render.CANDIDATE_CMD} <program.py> --trial` (about 5 s per 50000 CX), `--full` before you finish, "
             f"`--kind class --sigma s` for one class factor; the oracle: `{render.ORACLE_CMD} ...`"]
    if parent is not None:
        lines += ["", "## Parent", f"- program: `{parent.program_path}` (entry `{parent.id}`, sha256 {parent.program_sha256[:12]})",
                  f"- feedback: `results/compress/{ENC}/feedback/{parent.id}.json`", f"- cost: {cost(parent)}", f"- summary: {parent.summary}"]
    else:
        lines += ["", "## Parent", "none: write a fresh program for this family (the entries below are alternatives, not parents)."]
    lines += ["", "## Archive alternatives (paths and costs only; gate-list seeds are long files, do not read them in full)"]
    lines += [f"- `{e.program_path}` (entry `{e.id}`, family `{e.family}`): {cost(e)}; {e.summary}" for e in alts] or ["- (none yet)"]
    att = root / "compress" / "attempts" / f"{ENC}.jsonl"
    recs = [r for r in (json.loads(x) for x in att.read_text().splitlines() if x.strip()) if r.get("family") == family][-5:] if att.exists() else []
    lines += ["", f"## Last {len(recs)} attempts of family `{family}`"]
    lines += [f"- `{a['id']}`: {'valid' if a['valid'] else 'invalid (' + a['reason'] + ')'}{', key ' + str(a['key']) if a.get('valid') else ''}; {a.get('summary', '')}"
              for a in recs] or ["- (none yet)"]
    df = root / "compress" / "discoveries" / f"{ENC}.md"
    disc = [ln for ln in df.read_text().splitlines() if ln.strip()][-30:] if df.exists() else []
    lines += ["", f"## DISCOVERY notes of all programs (last {len(disc)} of at most 30 lines)"] + (disc or ["- (none yet)"])
    d = root / "compress" / "programs" / ENC / family
    n = max([int(p.name[:3]) for p in d.glob("[0-9][0-9][0-9]-*.py")] if d.is_dir() else [], default=0) + 1
    lines += ["", "## Output", f"Write ONE program to `compress/programs/{ENC}/{family}/{n:03d}-<slug>.py` (docstring starting with `SUMMARY:`, at most 3 "
              "`DISCOVERY:` lines, `FAMILY`, `PARENT`, `def build(spec) -> Builder`); scratch files only under `scratch/proposer/`. The file is "
              "immutable once evaluated; a change needs a new number.", "", HEADLINE_RULE_SECTION.rstrip("\n"), "", BRIEF_NOTE]
    out = root / "compress" / "briefs" / ENC / f"round-{round:03d}-{family}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    return out


# ------------------------------------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="python -m su2plaq.j1.compress.loop")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("seed"); p.add_argument("--dry-run", action="store_true"); p.add_argument("--no-external", action="store_true"); p.add_argument("--root")
    p = sub.add_parser("round"); p.add_argument("--round", type=int, required=True); p.add_argument("--dry-run", action="store_true"); p.add_argument("--root")
    p = sub.add_parser("candidate"); p.add_argument("program"); p.add_argument("--kind", default=KIND); p.add_argument("--sigma", type=int)
    g = p.add_mutually_exclusive_group(); g.add_argument("--trial", action="store_true"); g.add_argument("--full", action="store_true")
    p = sub.add_parser("brief"); p.add_argument("--round", type=int, required=True); p.add_argument("--family", required=True); p.add_argument("--root")
    for name in ("ideation", "stop-state", "structure"):
        sub.add_parser(name).add_argument("--root")
    p = sub.add_parser("headline"); p.add_argument("--refresh", action="store_true"); p.add_argument("--root")
    a = ap.parse_args(argv)
    if a.cmd == "seed":
        print(json.dumps(seed_round(a.root, a.dry_run, not a.no_external), indent=1))
    elif a.cmd == "round":
        print(json.dumps(run_round(a.round, dry_run=a.dry_run, root=a.root), indent=1))
    elif a.cmd == "candidate":
        mode = "full" if a.full else "trial"
        r = JE.evaluate_program(a.program, spec(a.kind, a.sigma), mode)
        print(f"{'valid' if r.valid else 'invalid'}: {r.reason}  [{mode}, kind {a.kind}{'' if a.sigma is None else ' sigma ' + str(a.sigma)}, {r.wall_s:.1f} s]  sha256 {r.program_sha256[:12]}")
        if r.message:
            print(f"message: {r.message}")
        v = r.verdict
        if v is not None:
            print(f"total_error {v.total_error:.3e} (block {v.block_error:.3e}, pruning {v.dropped_total:.3e}, leak {v.leak_amplitude:.3e}, span {v.span_leak:.3e}), "
                  f"gauss {v.gauss_residual:.3e}, method {v.method}, inputs {v.n_inputs}")
        if r.verdicts_alt:
            print("alternate angles: " + ", ".join(f"ok={x.ok} err={x.total_error:.2e}" for x in r.verdicts_alt) + f"; skeleton_equal={r.skeleton_equal}")
        if r.metrics:
            m = r.metrics
            print(f"metrics: CX {m['cx']}, T_fixed {m['t_fixed']}, N_rot {m['n_rot']}, T_eps {m['t_eps']}{'' if m.get('measured') else ' (estimate)'}, "
                  f"depth_CT {m['depth_ct']}, qubits {m['qubits']}")
        return 0 if r.valid else 1
    elif a.cmd == "brief":
        print(make_brief(a.round, a.family, a.root))
    elif a.cmd == "ideation":
        print(make_ideation_brief(a.root))
    elif a.cmd == "stop-state":
        print(json.dumps(stop_state(a.root), indent=1))
    elif a.cmd == "structure":
        print(write_structure(a.root))
    elif a.cmd == "headline":
        h = headline(KIND, a.root, a.refresh)
        print(json.dumps({k: h[k] for k in ("id", "robust_key", "t_mean", "archive_best", "unrankable", "split_error_nominal")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
