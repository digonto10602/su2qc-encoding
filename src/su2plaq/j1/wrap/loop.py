"""The wrap compression loop at j_max = 1 (prompts/504 §4, §5; METHODS §14.13): seed, rounds, robust key and headline, stop rule, briefs, CLI.

    python -m su2plaq.j1.wrap.loop pin | seed [--dry-run] | candidate <program.py> [--trial|--full] [--kind K] [--sigma s] | round N [--dry-run]
        | headline [--refresh] | stop | brief N F

Follows `su2plaq.j1.compress.loop` function by function: the shared archive, cost key, cells, angle set and robust-key definition (METHODS §9,
§12.4) by import; evaluation by `su2plaq.j1.wrap.evaluate`; entries stamped with `registry.code_hash`.  Without the Qiskit level-3 row and without an
ideation round.  Unhashed (decides no verdict and no archive metric).  The core is the pinned program (`core.pinned`), or the program file given as
`core=` (tests and the stand-in core); its sha256 is part of every spec, hence of every archive entry."""
from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import subprocess
import tempfile
import time

from su2plaq.compress import archive as A
from su2plaq.compress import provenance as P
from su2plaq.compress import robust as RB
from su2plaq.j1.compress.loop import split_error
from su2plaq.j1.wrap import core as CORE
from su2plaq.j1.wrap import evaluate as WE
from su2plaq.j1.wrap import registry
from su2plaq.j1.wrap import render
from su2plaq.j1.wrap.spec import WrapSpec, default_spec

ROOT = P.ROOT
ENC, KIND = "lsh_j1", "step"
STOP_MAX_ROUNDS, STOP_NO_GAIN_ROUNDS, STOP_MAX_SESSIONS = 4, 2, 10
T_NOISE_PER_ROTATION, N_ANGLE_PAIRS = 1, 20
SEED_FAMILY, SEED_LABELS = "seed", ("wrap-general",)
SEED_FILE = "000-wrap-general.py"
LEAN_NA = {"status": "n_a", "reason": "no Lean checker at j_max = 1 (METHODS 14.9)"}
ROBUST_KINDS = ("step", "UB", "UE")

SEED_PROGRAM = '''"""SUMMARY: the pinned spin-network core between the M14 transcoder and its inverse (reference wrap): per site three in-place additions of thermometer-coded loop numbers, one comparison bit on one ancilla, then eight CX that clear the duplicated link bits.

"""
FAMILY = "seed"
PARENT = None

from su2plaq.j1.wrap.builder import Builder

# spin-network bit s of the core sits on data wire SN_WIRE[s] after the transcoder (link low, corner low, link high, corner high)
SN_WIRE = tuple([3 * c for c in range(4)] + [3 * c + 1 for c in range(4)] + [12 + 3 * c for c in range(4)] + [12 + 3 * c + 1 for c in range(4)])


def site(c, g):
    """In-place map of the 'in' site c: thermometer pairs (x1, x2) = l_pn, (y1, y2) = l_nv, (z1, z2) = l_vp; g = comparison ancilla."""
    x1, y1, z1, x2, y2, z2 = 3 * c, 3 * c + 1, 3 * c + 2, 12 + 3 * c, 12 + 3 * c + 1, 12 + 3 * c + 2
    add_xz = [("ccx", x1, z1, z2), ("cx", x1, z1), ("ccx", x1, z2, z1), ("cx", x2, z2)]               # Z <- X + Z  (= N_p)
    add_yx = [("ccx", y1, x1, x2), ("cx", y1, x1), ("ccx", y1, x2, x1), ("cx", y2, x2)]               # X <- X + Y  (= N_n)
    floor_j = [("x", z1), ("x", z2), ("cx", x2, x1), ("rccx", x1, z1, g), ("rccx", x2, z2, g),         # g = [N_n > N_p]
               ("ccx", g, y2, y1), ("cx", g, y1), ("ccx", g, y1, y2),                                    # Y <- Y - 1 if g
               ("rccx", x2, z2, g), ("rccx", x1, z1, g), ("cx", x2, x1), ("x", z2), ("x", z1),         # uncompute g
               ("x", x1), ("ccx", x1, z2, y1), ("x", x1)]                                                # Y <- Y + 1 if N_n = 0 and N_p = 2
    return add_xz + add_yx + floor_j


def transcoder(g):
    ops = [op for c in range(4) for op in site(c, g)]
    ops += [("cx", 3 * ((c - 1) % 4), 3 * c + 2) for c in range(4)]                                      # Z pair of site c = X pair of site c - 1
    ops += [("cx", 12 + 3 * ((c - 1) % 4), 12 + 3 * c + 2) for c in range(4)]
    return ops


def build(spec):
    b = Builder(spec)
    g = b.alloc(1, "transcoder")[0]
    ops = transcoder(g)
    for name, *w in ops:
        getattr(b, name)(*w)
    b.free([g])                                  # clean again: the core may reuse the qubit
    b.core(SN_WIRE)
    g = b.alloc(1, "transcoder")[0]
    for name, *w in reversed(ops):               # every gate of the list is its own inverse
        getattr(b, name)(*w)
    b.free([g])
    return b
'''


def _root(root=None) -> pathlib.Path:
    return pathlib.Path(root) if root is not None else ROOT


def _utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha(path) -> str:
    return CORE.sha256(pathlib.Path(path).read_bytes())


def core_file(root=None, core=None) -> pathlib.Path:
    """The core program file: `core` if given (tests, stand-in core), else the pinned one of `root` (sha256 checked against the pin)."""
    if core is not None:
        return pathlib.Path(core)
    pin = CORE.pinned(root)
    f = _root(root) / pin["program_path"]
    if _sha(f) != pin["program_sha256"]:
        raise ValueError(f"{f} does not have the sha256 recorded in the pin file")
    return f


def spec(kind: str = KIND, sigma: int | None = None, root=None, core=None, encoding: str = ENC) -> WrapSpec:
    return default_spec(encoding, kind, sigma, core_sha256=_sha(core_file(root, core)))


# ------------------------------------------------------------------------------------------------ seed
def seed_program_path(root=None) -> pathlib.Path:
    """<root>/compress/programs/lsh_j1/seed/000-wrap-general.py: written once from `SEED_PROGRAM` and immutable afterwards (a different file
    there is an error, not a silent overwrite)."""
    f = _root(root) / "compress" / "programs" / ENC / SEED_FAMILY / SEED_FILE
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(SEED_PROGRAM)
    elif f.read_text() != SEED_PROGRAM:
        raise RuntimeError(f"{f} differs from loop.SEED_PROGRAM; the file is immutable once written (a changed seed needs a new number)")
    return f


# ------------------------------------------------------------------------------------------------ entries and rounds
def entry_for(result, *, program_path: str, family: str, round: int, parent: str | None, encoding: str = ENC) -> A.Entry:
    """Archive entry of a wrap result: the shared entry with both hash stamps = `registry.code_hash(encoding)` and the Lean field n_a."""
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


def run_round(round: int, evaluate: bool = True, dry_run: bool = False, root=None, proposals: list | None = None, kind: str = KIND, core=None) -> dict:
    """One round (0 = the seed).  Writes the archive, results/compress/lsh_j1/{round-rrr.json, feedback/<id>.json, stop.json},
    compress/attempts/lsh_j1.jsonl and compress/discoveries/lsh_j1.md under `root`.  Never touches git.  `dry_run`: evaluate and return the
    same record but write nothing (the seed program goes to a temporary file).  `kind` other than step is a test hook (no stop state).
    -> {"round", "n_valid", "n_invalid", "best_key", "entries"}."""
    from su2plaq.compress import builder as SB
    from su2plaq.metrics.provenance import provenance

    root = _root(root)
    cfile = core_file(root, core)
    sp = spec(kind, None, root, cfile)
    arch = _archive(root, sp)
    t0 = time.time()
    auto = proposals is None                        # programs discovered under compress/programs (not given by the caller)
    results = []                                    # (label, result, program path (relative), family, parent)
    tmp = tempfile.TemporaryDirectory(prefix="su2plaq-wrap-dry-") if dry_run else None
    try:
        if round == 0 and proposals is None:
            if evaluate:
                if dry_run:
                    path = pathlib.Path(tmp.name) / SEED_FILE
                    path.write_text(SEED_PROGRAM)
                    rel = f"compress/programs/{ENC}/{SEED_FAMILY}/{SEED_FILE}"
                else:
                    path = seed_program_path(root)
                    rel = _rel(path, root)
                results.append((SEED_LABELS[0], WE.evaluate_program(path, sp, "full", core=cfile), rel, SEED_FAMILY, None))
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
                    r = WE.ProgramResult(False, "parent_unknown", None, [], True, None, hashlib.sha256(src).hexdigest(), 0.0, list(hdr["discoveries"]),
                                         hdr["summary"], "full", f"PARENT = {par!r} is not an archive entry of an earlier round", spec_sha256=sp.sha256())
                else:
                    r = WE.evaluate_program(path, sp, "full", core=cfile)
                results.append((pathlib.Path(path).stem, r, _rel(path, root), fam, par))
    finally:
        if tmp is not None:
            tmp.cleanup()
    rdir = root / "results" / "compress" / sp.encoding
    rfile = rdir / f"round-{round:03d}.json"
    if evaluate and auto and not dry_run and not results and rfile.exists():
        # Resume: this round was already evaluated and archived (the run died while computing robust keys).  Keep the round file as written
        # (rewriting it would replace the candidate records by an empty list) and finish the bookkeeping.
        old = json.loads(rfile.read_text())
        if kind == KIND:
            stop_state(root, core=cfile)
        return {k: old[k] for k in ("round", "n_valid", "n_invalid", "best_key", "entries")}
    fdir, adir, ddir = rdir / "feedback", root / "compress" / "attempts", root / "compress" / "discoveries"
    if not dry_run:
        for d in (fdir, adir):
            d.mkdir(parents=True, exist_ok=True)
    ids, invalid, records = [], [], []
    known = {x.id for x in arch.entries()}
    for label, r, pp, fam, par in results:
        e = entry_for(r, program_path=pp, family=fam, round=round, parent=par, encoding=sp.encoding)
        if e.id in {x.id for x in arch.entries()}:
            e.id = f"{e.id}-{r.program_sha256[:6] or int(time.time())}"
        if not dry_run:
            (fdir / f"{e.id}.json").write_text(json.dumps(WE.E.result_to_dict(r), indent=1))
            with open(adir / f"{sp.encoding}.jsonl", "a") as fh:
                fh.write(json.dumps({"id": e.id, "round": round, "family": fam, "valid": r.valid, "reason": r.reason, "key": list(e.key), "summary": r.summary,
                                     "written_utc": e.written_utc, "program_sha256": r.program_sha256, "parent": par, "parent_known": par is None or par in known}) + "\n")
            if r.discoveries:
                ddir.mkdir(parents=True, exist_ok=True)
                with open(ddir / f"{sp.encoding}.md", "a") as fh:
                    fh.writelines(f"- {e.id}: {line}\n" for line in r.discoveries)
        if dry_run:
            accepted = A.entry_problem(e, n_alt=len(sp.alt_angles), strict=True) is None
        else:
            accepted = arch.insert(e)
        if accepted:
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
    best = arch.best()
    if not dry_run:
        arch.save()
    info = {"round": round, "n_valid": len(ids), "n_invalid": len(invalid), "best_key": list(best.key) if best else None, "entries": ids}
    if dry_run:
        return {**info, "dry_run": True, "candidates": records}
    h = registry.code_hash(sp.encoding)
    out = {**info, "encoding": sp.encoding, "kind": kind, "jmax": 1.0, "provenance": provenance({"trial_seed": sp.trial_seed}), "evaluator_sha256": h,
           "encoding_sha256": h, "shared_evaluator_sha256": P.code_hash(), "spec_sha256": sp.sha256(), "core_sha256": sp.core_sha256, "invalid": invalid,
           "candidates": records, "split_error": {"beta": sp.beta, "value": split_error(sp.beta)},
           "synthesis_verification": {"ok": None, "reason": "not simulated at j_max = 1 (METHODS 14.7); bound N_rot * eps",
                                      "bound": (best.metrics_raw["n_rot"] * sp.eps) if best else None},
           "wall_s": time.time() - t0, "written_utc": _utc()}
    rdir.mkdir(parents=True, exist_ok=True)
    rfile.write_text(json.dumps(out, indent=1, default=str))
    if kind == KIND and evaluate:
        stop_state(root, core=cfile)
    return info


def seed_round(root=None, dry_run: bool = False, core=None, kind: str = KIND) -> dict:
    """Round 0: the archived seed `wrap-general` (the reference wrap of the core)."""
    return run_round(0, evaluate=True, dry_run=dry_run, root=root, core=core, kind=kind)


# ------------------------------------------------------------------------------------------------ robust key, headline
ROBUST_BUILD_CHUNK = 3     # specs per build-worker call: the number of specs one full evaluation builds in ONE call (nominal + 2 alternates)


def build_chunked(source: bytes, specs: list, core_source: bytes, chunk: int = ROBUST_BUILD_CHUNK, timeout: float | None = None) -> tuple:
    """(circuits, core calls) of `source` at `specs`, built in worker calls of at most `chunk` specs each, every call with the build budget
    `WE.BUILD_TIMEOUT_S` (as M13: the 21 builds of a robust key are not required to fit into one call).  A call that exceeds the budget raises
    `RuntimeError` naming the chunk: that program is too slow to build and must be reported, not retried with a larger budget."""
    timeout = WE.BUILD_TIMEOUT_S if timeout is None else timeout
    circuits, calls = [], []
    for k in range(0, len(specs), chunk):
        part = specs[k:k + chunk]
        try:
            cs, _, cc = WE.build_circuits(source, part, core_source, timeout)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"build of specs {k}..{k + len(part) - 1} exceeded the build budget of {timeout:g} s "
                               f"(program sha256 {hashlib.sha256(source).hexdigest()[:12]})") from exc
        circuits += list(cs)
        calls += list(cc)
    return circuits, calls


def robust_metrics(program_path, root=None, core=None, kind: str = KIND) -> dict:
    """Angle-averaged cost of a program (the record of `compress.robust.robust_metrics`): rebuilt at the 20 pairs of the locked angle set and at the
    nominal pair, with the core; rho from the generic linear fit (no constant term allowed); `core_calls` = calls at the nominal pair."""
    from su2plaq.compress import metrics as M

    if kind not in ROBUST_KINDS:
        raise ValueError("robust metrics are defined for the kinds step, UB, UE")
    cfile = core_file(root, core)
    sp = spec(kind, None, root, cfile)
    src = RB._program_file(program_path, root).read_bytes()
    specs = [sp.with_angles(a, b) for a, b in RB.ANGLE_SET]
    circuits, calls = build_chunked(src, [*specs, sp], cfile.read_bytes())
    nominal, circuits = circuits[-1], circuits[:-1]
    skeleton_equal = len({tuple(map(tuple, WE.skeleton(c))) for c in [*circuits, nominal]}) == 1
    ms = [M.metrics(c, s, measured=True) for c, s in zip(circuits, specs)]
    t_eps, depth_ct = [int(m["t_eps"]) for m in ms], [int(m["depth_ct"]) for m in ms]
    pairs = [*RB.ANGLE_SET, (sp.alpha, sp.beta)]
    linear, why = RB.generic_angle_linear([*circuits, nominal], pairs) if skeleton_equal else (False, "skeleton changes over the angle set")
    out = {"program_sha256": hashlib.sha256(src).hexdigest(), "angle_set_sha256": RB.angle_set_sha256(), "skeleton_equal": skeleton_equal,
           "t_eps": t_eps, "depth_ct": depth_ct, "t_sum": sum(t_eps), "depth_sum": sum(depth_ct), "t_mean": sum(t_eps) / len(t_eps),
           "cx": int(ms[0]["cx"]), "qubits": int(ms[0]["qubits"]), "n_rot": int(ms[0]["n_rot"]), "t_fixed": int(ms[0]["t_fixed"]),
           "angle_linear": bool(linear), "export_status": str(why), "core_calls": int(calls[-1])}
    off = RB.angle_offsets([*circuits, nominal], pairs) if skeleton_equal else {"class": None, "offset_units": None}
    out["offset_class"], out["offset_units"] = off["class"], off["offset_units"]
    out["robust_key"] = (out["cx"], out["t_sum"], 0 if linear else 1, out["depth_sum"], out["qubits"]) if skeleton_equal else None
    return out


def headline(root=None, refresh: bool = False, core=None, kind: str = KIND) -> dict:
    """The valid entry with the smallest robust key (ties: archive key, id).  Cache: results/compress/lsh_j1/robust.json (robust-<kind>.json for a test
    kind), keyed by the wrap code hash, the core sha256, the angle-set hash and each program hash.  -> {"id", "robust_key", "t_mean", "archive_best",
    "archive_best_robust_key", "ranking": [...], "unrankable": [...], "split_error_nominal", "angle_set_sha256"}."""
    root = _root(root)
    cfile = core_file(root, core)
    sp = spec(kind, None, root, cfile)
    arch = _archive(root, sp)
    best = arch.best()
    cache_file = root / "results" / "compress" / ENC / ("robust.json" if kind == registry.info(ENC).loop_kind else f"robust-{kind}.json")
    h, as_sha = registry.code_hash(ENC), RB.angle_set_sha256()
    cached = {}
    if cache_file.exists() and not refresh:
        c = json.loads(cache_file.read_text())
        if (c.get("evaluator_sha256") == h and c.get("core_sha256") == sp.core_sha256 and c.get("angle_set", {}).get("sha256") == as_sha
                and c.get("robust_constants_sha256") == RB.robust_constants_sha256()):
            cached = c.get("entries", {})
    store = {"angle_set": RB._angle_set_record(), "evaluator_sha256": h, "encoding_sha256": h, "core_sha256": sp.core_sha256,
             "robust_constants_sha256": RB.robust_constants_sha256(), "entries": {}}
    rows, unrankable = [], []
    try:
        for e in sorted(arch.entries(), key=lambda x: x.id):
            if not RB._has_program(e, root):
                unrankable.append(e.id)
                continue
            rec = cached.get(e.id)
            if rec is None or rec.get("program_sha256") != e.program_sha256 or rec.get("angle_set_sha256") != as_sha:
                rec = robust_metrics(RB._program_file(e.program_path, root), root=root, core=cfile, kind=kind)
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
    """METHODS-lsh L14 rule (as M13): lexicographic (CX, sum T, rho, qubits); at equal CX, N_rot and T_fixed a sum-T difference of at most
    20 * N_rot * T_NOISE_PER_ROTATION is a tie (then rho, qubits decide)."""
    if new is None:
        return False
    if old is None:
        return True
    if (new["cx"], new["n_rot"], new["t_fixed"]) == (old["cx"], old["n_rot"], old["t_fixed"]) and \
            abs(new["t_sum"] - old["t_sum"]) <= N_ANGLE_PAIRS * T_NOISE_PER_ROTATION * new["n_rot"]:
        return (int(new["rho"]), int(new["qubits"])) < (int(old["rho"]), int(old["qubits"]))
    return stop_key(new) < stop_key(old)


def summary_numbers(core_cx: int, wrapped_cx: int, headline_cx: int) -> dict:
    """The three numbers of the report and their differences (as Report 8 at j_max = 1/2): wrapped_cx = CX of the seed, native_gain_cx = wrapped -
    headline (>= 0), overhead_cx = headline - core (the price of the LSH register over the spin-network register)."""
    return {"core_cx": int(core_cx), "wrapped_cx": int(wrapped_cx), "headline_cx": int(headline_cx),
            "native_gain_cx": int(wrapped_cx) - int(headline_cx), "overhead_cx": int(headline_cx) - int(core_cx)}


def stop_record(entry_id: str, root=None, core=None) -> dict:
    h = headline(root, core=core)
    row = next(r for r in h["ranking"] if r["id"] == entry_id)
    k = row["robust_key"]
    return {"id": entry_id, "cx": int(k[0]), "t_sum": int(k[1]), "rho": int(k[2]), "qubits": int(k[4]), "n_rot": int(row["n_rot"]), "t_fixed": int(row["t_fixed"])}


def stop_state(root=None, core=None) -> dict:
    """Recomputed from the round files and the headline after each round; written to results/compress/lsh_j1/stop.json.
    -> {"rounds": [{"round", "headline_id", "robust_key", "record", "improved"}], "streak", "sessions", "stop", "reason", "split_error_nominal"};
    sessions = distinct (round, family) with round >= 1 in the attempts log."""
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
        h = headline(root, core=core)
        top = next((x for x in h["ranking"] if x["round"] <= r), None)         # a resumed run may find later entries in the archive
        rec = stop_record(top["id"], root, core) if top else None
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
    sessions = len(sess)
    last_round = max((x["round"] for x in rounds), default=-1)
    reason = ("max_rounds" if last_round >= STOP_MAX_ROUNDS else "max_sessions" if sessions >= STOP_MAX_SESSIONS
              else "no_gain" if streak >= STOP_NO_GAIN_ROUNDS else None)
    out = {"rounds": rounds, "streak": streak, "sessions": sessions, "stop": reason is not None, "reason": reason,
           "split_error_nominal": split_error(registry.info(ENC).nominal[1]), "written_utc": _utc()}
    rdir.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, indent=1))
    return out


# ------------------------------------------------------------------------------------------------ briefs
def _spec_file(root: pathlib.Path, sp: WrapSpec) -> pathlib.Path:
    f = root / "compress" / "specs" / f"{ENC}-{KIND}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(render.spec_text(sp))
    return f


def make_brief(round: int, family: str, root=None) -> pathlib.Path:
    """compress/briefs/lsh_j1/round-RRR-<family>.md: task, parent, archive alternatives, last attempts, discoveries, output rule, headline rule,
    and the wrap note with the three summary numbers (core from the pin, wrapped = the archived seed, headline = best archived CX).  Needs the pin."""
    root = _root(root)
    pin = CORE.pinned(root)
    sp = spec(KIND, None, root)
    sf = _spec_file(root, sp)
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
    seed = next((e for e in arch.entries() if e.family == SEED_FAMILY and e.program_path.endswith(SEED_FILE)), None)
    summary = summary_numbers(pin["robust_key"][0], seed.key[0], gb.key[0]) if seed is not None and gb is not None else None
    cost = lambda e: f"CX {e.key[0]:g}, T_eps {e.key[1]:g}, depth_CT {e.key[2]:g}, qubits {e.key[3]:g}"
    lines = [f"# Brief: `{ENC}` / `{KIND}` (j_max = 1 wrap), round {round}, family `{family}`\n",
             "**Task.** Rewrite the parent to improve the key; return the complete program.\n",
             f"- Task specification: `{_rel(sf, root)}`", f"- Core: `{pin['program_path']}` (entry `{pin['entry_id']}`, sha256 {pin['program_sha256'][:12]}), "
             "called by `Builder.core(wires)`",
             f"- Check a draft: `{render.CANDIDATE_CMD} <program.py> --trial`, `--full` before you finish, `--kind class --sigma s` or `--kind UE` for a smaller target"]
    if parent is not None:
        lines += ["", "## Parent", f"- program: `{parent.program_path}` (entry `{parent.id}`, sha256 {parent.program_sha256[:12]})",
                  f"- feedback: `results/compress/{ENC}/feedback/{parent.id}.json`", f"- cost: {cost(parent)}", f"- summary: {parent.summary}"]
    else:
        lines += ["", "## Parent", "none: write a fresh program for this family (the entries below are alternatives, not parents)."]
    lines += ["", "## Registers", render.register_text(sp).rstrip("\n")]
    lines += ["", "## Archive alternatives (paths and costs only)"]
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
              "immutable once evaluated; a change needs a new number.", "", render.HEADLINE_RULE_SECTION.rstrip("\n"), "", render.brief_note(summary)]
    out = root / "compress" / "briefs" / ENC / f"round-{round:03d}-{family}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    return out


# ------------------------------------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="python -m su2plaq.j1.wrap.loop")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pin").add_argument("--root")
    p = sub.add_parser("seed"); p.add_argument("--dry-run", action="store_true"); p.add_argument("--root")
    p = sub.add_parser("round"); p.add_argument("round", type=int); p.add_argument("--dry-run", action="store_true"); p.add_argument("--root")
    p = sub.add_parser("candidate"); p.add_argument("program"); p.add_argument("--kind", default=KIND); p.add_argument("--sigma", type=int); p.add_argument("--root")
    g = p.add_mutually_exclusive_group(); g.add_argument("--trial", action="store_true"); g.add_argument("--full", action="store_true")
    p = sub.add_parser("brief"); p.add_argument("round", type=int); p.add_argument("family"); p.add_argument("--root")
    sub.add_parser("stop").add_argument("--root")
    p = sub.add_parser("headline"); p.add_argument("--refresh", action="store_true"); p.add_argument("--root")
    a = ap.parse_args(argv)
    if a.cmd == "pin":
        print(json.dumps(CORE.pin(a.root), indent=1))
    elif a.cmd == "seed":
        print(json.dumps(seed_round(a.root, a.dry_run), indent=1, default=str))
    elif a.cmd == "round":
        print(json.dumps(run_round(a.round, dry_run=a.dry_run, root=a.root), indent=1, default=str))
    elif a.cmd == "candidate":
        mode = "full" if a.full else "trial"
        cfile = core_file(a.root)
        r = WE.evaluate_program(a.program, spec(a.kind, a.sigma, a.root, cfile), mode, core=cfile)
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
                  f"depth_CT {m['depth_ct']}, qubits {m['qubits']}, core calls {m['core_calls']}")
        return 0 if r.valid else 1
    elif a.cmd == "brief":
        print(make_brief(a.round, a.family, a.root))
    elif a.cmd == "stop":
        print(json.dumps(stop_state(a.root), indent=1))
    elif a.cmd == "headline":
        h = headline(a.root, a.refresh)
        print(json.dumps({k: h[k] for k in ("id", "robust_key", "t_mean", "archive_best", "unrankable", "split_error_nominal")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
