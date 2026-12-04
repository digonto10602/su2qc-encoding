"""Step 17.10 (prompts/505 §4, §5, §3.7): compressed KS-link step at j_max = 1 -> results/j1/kslink/compressed.json.

    tools/run-capped python scripts/m17_results.py [--root R] [--allow-running] [--allow-dirty] [--reuse-archive-verdicts]

Modelled on scripts/m15_results.py.  Reads the REAL pin, archive and loop files (nothing is typed in here: no entry id, no count, no tolerance):

* core = the pin file compress/specs/kslink_j1-core.json (copied into the record), re-derived from the M13 archive with
  `kswrap.core.choose` and required to be identical (a stale pin is an error);
* headline = `kswrap.loop.headline()["id"]`, the valid entry with the smallest ROBUST key (CX, sum of T over the 20 locked angle pairs, rho with the
  angle rule "linear or constant", sum of depth_CT, qubits); T-bar and its standard error come from the 20 measured T counts in
  results/compress/kslink_j1/robust.json (the cache that `headline` fills);
* seed = the archive entry of family `seed` in file `seed/000-wrap-general.py` (M16 basis change, core, inverse); wrapped_cx = its CX, required to
  be core_cx + 2 * (basis-change CX of results/j1/kslink/step.json extra.basis_change.cx, which must equal `loop.BASIS_CHANGE_CX`);
* summary = `kswrap.loop.summary_numbers(core_cx, wrapped_cx, headline_cx)`; core_cx = CX of the pinned entry in the pin file;
* verification = a FRESH full evaluation (`kswrap.evaluate.evaluate_program`, no cache) of the headline (and of the archive best when different)
  at the nominal pair and the two alternate pairs of the spec: a whole-step verdict on all 38 416 inner codes (composition verdict, or the direct
  method for a program without the core); `--reuse-archive-verdicts` takes the stored verdicts and metrics of the archive entry instead (dry
  runs only; recorded in the file).  The split of `total_error` (block, core, leaks, pruning bounds) is recorded at the three pairs;
* general = the M16 general KS-link step (results/j1/kslink/step.json: counts and T-bar over the 20 pairs), the "before" row; its CX is
  re-counted from `kslink_circuits.build_step` and must agree;
* stop = results/compress/kslink_j1/stop.json, checked against the round files, the headline and the budget of the loop;
* split error of the target at the nominal beta (docs/METHODS.md §14.3), next to every count.

Provenance is taken once, first, before anything is read or written: git_commit and `git_dirty` (uncommitted tracked changes) are those of the
git tree under `--root`.  The script REFUSES to write while that tree is dirty (or is not a git tree) unless `--allow-dirty` is given; then the
record carries `git_dirty: true`, `provenance.gate_record: false` and must not be committed.  Run on a clean commit after the loop has stopped.
Refuses to write while `stop.json` says `stop: false` unless `--allow-running` (then the file is a dry run, `gate_record: false`, and must not be
committed), and never writes when a refusal check fails.  The stop state is not just trusted: the archive (entry files and index.json) and the
attempts log must hold nothing from a round later than the last round of stop.json, and the archive entry ids must be exactly the ids of the
round files.  `--root R` reads the pin, archive and results from R and writes under R.  A full run: one fresh evaluation of about 1 minute (a
second one when headline != archive best) plus the build of any robust key the cache lacks (20 builds and T counts each); peak RSS about 1.5 GiB
(measured 1.5 GiB for the seed in the planner's prototype; the recount of the 52 518-CX general step is included)."""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import resource
import sys
import time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

ENC, KIND = "kslink_j1", "step"
METRIC_FIELDS = ("cx", "qubits", "n_rot", "t_fixed", "t_eps", "depth_ct")
N_PAIRS = 20
N_CODES = 14 ** 4
GENERAL_SOURCE = "results/j1/kslink/step.json"
ANGLE_RULE = "linear_or_constant"


# ---------------------------------------------------------------------------------------------------- helpers (pure, unit tested)
def sem(values) -> float:
    """Standard error of the mean, sample standard deviation (ddof = 1) over sqrt(n)."""
    n = len(values)
    if n < 2:
        raise ValueError("a standard error needs at least two values")
    m = sum(values) / n
    return math.sqrt(sum((x - m) ** 2 for x in values) / (n - 1)) / math.sqrt(n)


def _jsonable(x):
    """Plain-JSON copy of a nested structure (numpy scalars and complex numbers included); NaN / inf stay as floats (the file is written by json)."""
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (bool, str)) or x is None:
        return x
    if isinstance(x, complex):
        return [x.real, x.imag]
    if hasattr(x, "item"):                                        # numpy scalar
        return _jsonable(x.item())
    if isinstance(x, int):
        return int(x)
    return float(x)


def _phase(p):
    p = complex(p) if not isinstance(p, (list, tuple)) else complex(p[0], p[1])
    return [p.real, p.imag]


def verdict_record_from_dict(d: dict, alpha: float, beta: float) -> dict:
    """One verification entry from the stored verdict dict of an archive entry (`verdict_nominal`, `verdicts_alt[i]`): the identity fields, the
    error budget (total, block, leaks, pruning bounds) and `extra` (the split: core error, leak_pre / leak_post, dropped_pre / dropped_post,
    Frobenius and Schur bounds, n_mid, n_rest)."""
    return {"alpha": float(alpha), "beta": float(beta), "ok": bool(d["ok"] and d["certified"]), "reason": d["reason"],
            "certified": bool(d["certified"]), "engine": d["engine"], "method": d["method"], "total_error": float(d["total_error"]),
            "block_error": float(d["block_error"]), "dropped_total": float(d["dropped_total"]), "leak_amplitude": float(d["leak_amplitude"]),
            "span_leak": float(d["span_leak"]), "gauss_residual": float(d["gauss_residual"]), "outer_bits_read": int(d["outer_bits_read"]),
            "n_inputs": int(d["n_inputs"]), "phase": _phase(d["phase"]), "seconds": float(d["seconds"]), "extra": _jsonable(d.get("extra", {}))}


def verdict_record(v, alpha: float, beta: float) -> dict:
    """The same record from a verdict object (attribute access)."""
    keys = ("ok", "certified", "reason", "engine", "method", "total_error", "block_error", "dropped_total", "leak_amplitude", "span_leak",
            "gauss_residual", "outer_bits_read", "n_inputs", "phase", "seconds")
    d = {k: getattr(v, k) for k in keys}
    d["extra"] = getattr(v, "extra", {})
    return verdict_record_from_dict(d, alpha, beta)


def verification_block(records: list) -> dict:
    """The `verification` entry of the headline: the nominal record with the records of the alternate pairs under `alternates`."""
    if len(records) < 1:
        raise RuntimeError("no verification records")
    return {**records[0], "alternates": [dict(r) for r in records[1:]]}


def check_verdicts(records: list, tol: float = 1e-10) -> None:
    """The conditions of acceptance M17-G2 on the recorded verdicts: ok and certified, a whole-step verdict (composition or direct) on all 38 416
    codes, no outer bit read, total error and certified Gauss bound within `tol`.  RuntimeError otherwise (nothing is written)."""
    for r in records:
        if not (r["ok"] and r["certified"] and r["method"] in ("composition", "direct") and r["n_inputs"] == N_CODES and r["outer_bits_read"] == 0
                and r["total_error"] <= tol and r["gauss_residual"] <= tol):
            raise RuntimeError(f"the headline failed its verification at ({r['alpha']}, {r['beta']}): reason {r['reason']}, method {r['method']}, "
                               f"n_inputs {r['n_inputs']}, total_error {r['total_error']:.3e}, gauss_residual {r['gauss_residual']:.3e}; nothing written")


def error_split(records: list) -> list:
    """Split of `total_error` = block + leak_pre + leak_post + core + dropped_pre + dropped_post at every verified pair (prompts/505 §3.2)."""
    out = []
    for r in records:
        x = r["extra"]
        out.append({"alpha": r["alpha"], "beta": r["beta"], "method": r["method"], "total_error": r["total_error"], "block": r["block_error"],
                    "core": x.get("core_error", 0.0), "leak_pre": x.get("leak_pre", 0.0), "leak_post": x.get("leak_post", 0.0),
                    "dropped_pre": x.get("dropped_pre", 0.0), "dropped_post": x.get("dropped_post", 0.0), "schur": x.get("schur"),
                    "frobenius": x.get("frobenius"), "gauss_residual": r["gauss_residual"]})
    return out


def metrics_record(m: dict) -> dict:
    """The schema fields of a metrics dict (`compress.metrics.metrics`, or `Entry.metrics_raw`); KeyError if one is missing."""
    return {k: int(m[k]) for k in METRIC_FIELDS}


def check_pin(pin: dict, derived: dict) -> dict:
    """The pin as read from its file; raises if it differs from the one re-derived from the M13 archive (stale pin)."""
    if pin != derived:
        diff = sorted(k for k in set(pin) | set(derived) if pin.get(k) != derived.get(k))
        raise RuntimeError(f"the pin file differs from the rule of prompts/505 §2.6 applied to the M13 archive now (fields {diff}); "
                           "M13 was reopened or the archive changed: Phase 1 must be repeated with a new pin")
    return pin


def check_stop(st: dict, round_files: list, hl: dict, allow_running: bool, budget: dict | None = None) -> dict:
    """The stop record {reason, last_round, sessions, stop, streak, rounds} of the file; raises if stop.json is stale (round files, headline) or
    the loop has not stopped, or (with `budget` = {"max_rounds", "max_sessions"}) went beyond the budget of the loop."""
    rounds = [x["round"] for x in st["rounds"]]
    if rounds != sorted(round_files) or rounds != list(range(len(rounds))):
        raise RuntimeError(f"stop.json lists rounds {rounds}, round files are {sorted(round_files)}: run "
                           "`python -m su2plaq.j1.kswrap.loop stop` first")
    last = st["rounds"][-1]
    if last["headline_id"] != hl["id"] or list(last["robust_key"]) != list(hl["robust_key"]):
        raise RuntimeError(f"stop.json headline {last['headline_id']} {last['robust_key']} differs from the archive headline "
                           f"{hl['id']} {list(hl['robust_key'])}: stale stop state (entries were added after the last round file?)")
    if not st["stop"] and not allow_running:
        raise RuntimeError("the loop has not ended by its stop rule (stop.json: stop false); use --allow-running for a dry run")
    if budget is not None and (int(rounds[-1]) > budget["max_rounds"] or int(st["sessions"]) > budget["max_sessions"]):
        raise RuntimeError(f"the loop went beyond its budget (last round {rounds[-1]} > {budget['max_rounds']} or sessions {st['sessions']} > "
                           f"{budget['max_sessions']}): prompts/505 §2.7 allows no more; ask the coordinator")
    return {"reason": st["reason"], "last_round": int(rounds[-1]), "sessions": int(st["sessions"]), "stop": bool(st["stop"]),
            "streak": int(st["streak"]), "rounds": len(rounds)}


def round_history(st: dict) -> list:
    """Headline per round: [{round, headline_id, robust_key, improved}] (the improvement trace of the loop)."""
    return [{"round": x["round"], "headline_id": x["headline_id"], "robust_key": x["robust_key"], "improved": x["improved"]} for x in st["rounds"]]


def general_block(step: dict, basis_change_cx: int | None = None) -> dict:
    """The "before" row from results/j1/kslink/step.json (M16): counts of the general KS-link step and its T-bar over the 20 pairs."""
    if step.get("encoding") != ENC or step.get("kind") != KIND:
        raise RuntimeError("results/j1/kslink/step.json is not the kslink_j1 step record")
    lg, tb = step["metrics"]["logical"], step["metrics"]["t_bar"]
    if len(tb["values"]) != N_PAIRS:
        raise RuntimeError(f"step.json t_bar has {len(tb['values'])} values, expected {N_PAIRS}")
    return {"cx": int(lg["cx"]), "t_fixed": int(lg["t_fixed"]), "n_rot": int(lg["n_rot"]), "qubits": int(lg["qubits"]), "t_bar": float(tb["mean"]),
            "t_bar_sem": float(tb["sem"]), "t_nominal": step["metrics"]["t_1e-6"]["t_total"], "source": GENERAL_SOURCE,
            "basis_change_cx": None if basis_change_cx is None else int(basis_change_cx)}


def check_summary(summary: dict, pin: dict, seed_cx: int, head_cx: int, basis_change_cx: int) -> None:
    """Identities of the report numbers (the ones of acceptance M17-G2), raised as errors before anything is written."""
    if summary["core_cx"] != int(pin["robust_key"][0]):
        raise RuntimeError("core_cx is not the CX of the pinned entry")
    if seed_cx != summary["core_cx"] + 2 * basis_change_cx:
        raise RuntimeError(f"seed CX {seed_cx} != core CX {summary['core_cx']} + 2 * {basis_change_cx} (the basis change of results/j1/kslink/step.json)")
    if head_cx > seed_cx:
        raise RuntimeError(f"headline CX {head_cx} exceeds the seed's {seed_cx} (cannot happen: the seed is an archive entry)")
    if head_cx < summary["core_cx"]:
        raise RuntimeError(f"headline CX {head_cx} is below the pinned core's {summary['core_cx']}: a better spin-network circuit hides in a "
                           "KS-link program (prompts/505 §8: report to the coordinator, do not suppress)")


def reductions(general: dict, head: dict) -> dict:
    """Relative reductions of the headline against the M16 general circuit (1 - headline / general)."""
    return {"cx_vs_general": 1 - head["metrics"]["cx"] / general["cx"], "t_bar_vs_general": 1 - head["t_mean"] / general["t_bar"]}


def build_record(*, spec, prov: dict, pin: dict, hl: dict, head, best, seed, rob_head: dict, verification: list, verification_basis: str,
                 head_metrics: dict, stop_block: dict, st: dict, general: dict, summary: dict, evaluator_sha256: str, shared_sha256: str,
                 best_verified: bool, seed_verified: bool) -> dict:
    """Assemble results/j1/kslink/compressed.json (the schema of prompts/505 §4) from already computed pieces; no I/O."""
    t = [float(x) for x in rob_head["t_eps"]]
    if len(t) != N_PAIRS:
        raise RuntimeError(f"expected {N_PAIRS} measured T counts for the headline, got {len(t)}")
    row = next(r for r in hl["ranking"] if r["id"] == head.id)
    if head_metrics["cx"] != int(hl["robust_key"][0]) or head_metrics["qubits"] != int(hl["robust_key"][4]):
        raise RuntimeError("the headline's nominal counts do not match its robust key (CX / qubits)")
    ok_rule = bool(rob_head.get("angle_linear_or_constant", row["angle_linear_or_constant"]))
    if (int(hl["robust_key"][2]) == 0) is not ok_rule or ok_rule is not bool(row["angle_linear_or_constant"]):
        raise RuntimeError("rho of the robust key disagrees with the angle rule record (linear or constant) of the headline")
    if rob_head.get("angle_rule", ANGLE_RULE) != ANGLE_RULE:
        raise RuntimeError(f"the robust record of the headline uses the angle rule {rob_head.get('angle_rule')!r}, not {ANGLE_RULE!r}")
    srow = next(r for r in hl["ranking"] if r["id"] == seed.id)
    if int(srow["robust_key"][0]) != int(seed.key[0]):
        raise RuntimeError("the seed's robust CX differs from its archive CX")
    ver = verification_block(verification)
    H = {"id": head.id, "family": head.family, "round": int(head.round), "program_path": head.program_path, "program_sha256": head.program_sha256,
         "robust_key": [int(x) for x in hl["robust_key"]], "t_mean": float(hl["t_mean"]), "t_mean_sem": sem(t), "metrics": head_metrics,
         "t_eps_per_pair": [int(x) for x in rob_head["t_eps"]], "angle_rule": ANGLE_RULE, "n_const": int(row["n_const"]),
         "core_calls": rob_head.get("core_calls"), "verification": ver, "verification_basis": verification_basis,
         "synthesis": {"simulated": False, "bound": head_metrics["n_rot"] * spec.eps,
                       "note": "the synthesised step is not simulated (docs/METHODS.md §14.7); bound N_rot * eps"}}
    S = {"id": seed.id, "program_path": seed.program_path, "cx": int(seed.key[0]), "robust_key": [int(x) for x in srow["robust_key"]],
         "t_mean": float(srow["t_mean"]), "qubits": int(srow["robust_key"][4]), "verified": bool(seed_verified)}
    return {
        "encoding": ENC, "kind": KIND, "jmax": 1.0, "provenance": prov, "core": pin,
        "evaluator_sha256": evaluator_sha256, "shared_evaluator_sha256": shared_sha256, "angle_set_sha256": hl["angle_set_sha256"],
        "spec_sha256": spec.sha256(), "params": {"alpha": spec.alpha, "beta": spec.beta, "eps": spec.eps},
        "headline": H, "archive_best": {"id": best.id, "key": [int(x) for x in best.key], "verified": bool(best_verified)},
        "seed": S, "summary": summary, "split_error_nominal": float(hl["split_error_nominal"]),
        "stop": stop_block, "round_history": round_history(st), "general": general, "reduction": reductions(general, H),
        "extra": {"error_split": error_split(verification),
                  "note": "U_B is the ordered product over the 16 classes (docs/METHODS.md §14.3), not the exact exponential; every count is for that "
                          "target. T-bar = mean of the measured T(1e-6) over the 20 locked angle pairs (angle_set_sha256); rho = 0 iff every gate "
                          "parameter is linear in (alpha, beta) or a constant (angle rule linear_or_constant, n_const = number of constant non-zero "
                          "parameters, charged through the T count); core_cx = CX of the pinned M13 entry (pin file), wrapped_cx = CX of the seed "
                          "wrap-general = core + 2 basis changes (972 CX each), headline_cx = CX of the smallest robust key; native_gain_cx = "
                          "wrapped - headline, overhead_cx = headline - core (docs/METHODS.md §14.14).  Verdicts judge the whole step on all "
                          "38 416 inner codes; gauss_residual = 4 x total_error (certified bound, §3.5); error_split lists block, core, leak and "
                          "pruning terms of total_error at the verified pairs."},
    }


# ---------------------------------------------------------------------------------------------------- refusal checks (pure, unit tested)
def root_git_state(root) -> dict:
    """{"git_commit", "git_dirty"} of the git tree at `root` (dirty = uncommitted tracked changes); git_dirty None if `root` is not in a git tree."""
    from su2plaq.metrics.provenance import _git

    commit = _git("rev-parse", "--short", "HEAD", cwd=root)
    status = _git("status", "--porcelain", "--untracked-files=no", cwd=root)
    return {"git_commit": commit if commit else "unknown", "git_dirty": bool(status) if status is not None else None}


def check_clean(prov: dict, allow_dirty: bool) -> dict:
    """Refuse a dirty (or unknown) tree unless `allow_dirty`; set provenance.gate_record = False for dirty-allowed and for dry runs."""
    dirty = prov["git_dirty"]
    if dirty is not False and not allow_dirty:
        raise RuntimeError("the git tree under --root is " + ("dirty (uncommitted tracked changes)" if dirty else "not a git tree (state unknown)")
                           + ": commit first, or pass --allow-dirty for a record that is NOT a gate record and must not be committed")
    prov["gate_record"] = not (dirty is not False or prov.get("dry_run"))
    if dirty is not False:
        prov["dirty_allowed"] = True
    return prov


def check_loop_state(last_round: int, recorded_ids, arch_rows, attempt_rounds, index: dict) -> None:
    """The archive and the attempts log must agree with the rounds recorded in stop.json: nothing from a later round, and the archive ids are exactly
    the ids of the round files (`recorded_ids`).  arch_rows = [(entry id, round)], attempt_rounds = rounds of the attempts-log lines, index = the
    parsed archive index.json."""
    recorded, ids = set(recorded_ids), {i for i, _ in arch_rows}
    late = sorted(i for i, r in arch_rows if r > last_round)
    if late:
        raise RuntimeError(f"archive entries {late} are from a round later than the last round {last_round} of stop.json: the loop is still running "
                           "or stop.json is stale (run `python -m su2plaq.j1.kswrap.loop stop`)")
    if any(r > last_round for r in attempt_rounds):
        raise RuntimeError(f"compress/attempts/kslink_j1.jsonl has attempts from round {max(attempt_rounds)}, later than the last round {last_round} "
                           "of stop.json: the loop is still running or stop.json is stale")
    if ids != recorded:
        raise RuntimeError(f"archive entry ids differ from the round files: only in the archive {sorted(ids - recorded)}, "
                           f"only in the round files {sorted(recorded - ids)}")
    named = {index.get("best"), *(f.get("best") for f in index.get("families", {}).values()), *index.get("elites", {}).values()} - {None}
    if index.get("n_entries") != len(ids) or not named <= ids:
        raise RuntimeError(f"archive index.json (n_entries {index.get('n_entries')}, names {sorted(named - ids)} not in the entries) does not "
                           f"match the {len(ids)} entry files")


def check_entries_current(entries, evaluator_hash: str, spec_hash: str) -> None:
    """Every archive entry must be valid and stamped with the CURRENT evaluator (= encoding) hash and spec hash (hash drift refuses)."""
    for e in entries:
        if not (e.valid and e.evaluator_sha256 == evaluator_hash == e.encoding_sha256 and e.spec_sha256 == spec_hash):
            raise RuntimeError(f"archive entry {e.id} is invalid or stale (evaluator / spec hash differs from the current ones)")


# ---------------------------------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="project root holding compress/ and results/ (default: this checkout)")
    ap.add_argument("--allow-running", action="store_true", help="write although stop.json says the loop has not stopped (dry run)")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="write although the git tree under --root is dirty (the record is then NOT a gate record: provenance.gate_record false)")
    ap.add_argument("--reuse-archive-verdicts", action="store_true",
                    help="verification entries and nominal metrics from the stored archive verdicts instead of a fresh evaluation (dry run)")
    a = ap.parse_args(argv)
    t_start = time.time()

    from su2plaq.compress import archive as A
    from su2plaq.compress import provenance as P
    from su2plaq.compress import robust as RB
    from su2plaq.metrics.provenance import provenance

    # provenance FIRST (git_dirty is the state at the start of the run; nothing below writes before the end)
    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).resolve().parents[1]
    rdir = root / "results" / "compress" / ENC
    out_dir = root / "results" / "j1" / "kslink"
    prov = provenance({"trial_seed": None, "angle_set": RB.ANGLE_SET_SEED, "generality": RB.GENERALITY_SEED})
    prov.update(root_git_state(root))                                       # the tree under --root, not the checkout this script lives in
    prov["command"] = ("tools/run-capped python scripts/m17_results.py" + (f" --root {a.root}" if a.root else "")
                       + (" --allow-running" if a.allow_running else "") + (" --allow-dirty" if a.allow_dirty else "")
                       + (" --reuse-archive-verdicts" if a.reuse_archive_verdicts else ""))
    if a.allow_running or a.reuse_archive_verdicts:
        prov["dry_run"] = True
    check_clean(prov, a.allow_dirty)                                        # refuses a dirty tree before anything is read

    from su2plaq.j1 import kslink_circuits as kc
    from su2plaq.j1.kswrap import core as CORE
    from su2plaq.j1.kswrap import evaluate as WE
    from su2plaq.j1.kswrap import loop as L
    from su2plaq.j1.kswrap import registry
    from su2plaq.metrics.logical import logical_metrics

    pin = CORE.pinned(root)
    check_pin(pin, CORE.choose(root))
    cfile = L.core_file(root)                                              # sha256 of the program file checked against the pin
    sp = L.spec(KIND, None, root, cfile)
    prov["seeds"]["trial_seed"] = sp.trial_seed

    hl = L.headline(root=root)
    if hl["unrankable"] or hl["id"] is None:
        raise RuntimeError(f"unrankable archive entries: {hl['unrankable']}")
    arch = A.Archive.load(ENC, root=root, n_alt=len(sp.alt_angles), strict=True)
    h = registry.code_hash(ENC)
    check_entries_current(arch.entries(), h, sp.sha256())
    by = {e.id: e for e in arch.entries()}
    best, head = arch.best(), by[hl["id"]]
    if hl["archive_best"] != best.id:
        raise RuntimeError(f"headline() names {hl['archive_best']} as the archive best, the archive says {best.id}")
    seeds = [e for e in arch.entries() if e.family == L.SEED_FAMILY and e.program_path.endswith(f"{L.SEED_FAMILY}/{L.SEED_FILE}")]
    if len(seeds) != 1:
        raise RuntimeError(f"expected one archive entry for seed/{L.SEED_FILE}, found {[e.id for e in seeds]}")
    seed = seeds[0]
    rob = json.loads((rdir / "robust.json").read_text())["entries"]
    st = json.loads((rdir / "stop.json").read_text())
    round_files = sorted(int(f.stem.split("-")[1]) for f in rdir.glob("round-[0-9][0-9][0-9].json"))
    stop_block = check_stop(st, round_files, hl, a.allow_running, {"max_rounds": L.STOP_MAX_ROUNDS, "max_sessions": L.STOP_MAX_SESSIONS})
    att = root / "compress" / "attempts" / f"{ENC}.jsonl"
    attempt_rounds = [int(json.loads(x)["round"]) for x in att.read_text().splitlines() if x.strip()] if att.exists() else []
    recorded_ids = [i for r in round_files for i in json.loads((rdir / f"round-{r:03d}.json").read_text())["entries"]]
    index = json.loads((root / "compress" / "archive" / ENC / "index.json").read_text())
    check_loop_state(stop_block["last_round"], recorded_ids, [(e.id, int(e.round)) for e in arch.entries()], attempt_rounds, index)

    step = json.loads((root / GENERAL_SOURCE).read_text())
    basis_cx = int(step["extra"]["basis_change"]["cx"])
    if basis_cx != L.BASIS_CHANGE_CX:
        raise RuntimeError(f"{GENERAL_SOURCE} says the basis change costs {basis_cx} CX, loop.BASIS_CHANGE_CX is {L.BASIS_CHANGE_CX}")
    general = general_block(step, basis_cx)
    cx_live = int(logical_metrics(kc.build_step(*registry.info(ENC).nominal))["cx"])
    if cx_live != general["cx"]:
        raise RuntimeError(f"{GENERAL_SOURCE} says {general['cx']} CX, build_step recounts {cx_live}: stale M16 record")
    summary = L.summary_numbers(int(pin["robust_key"][0]), int(seed.key[0]), int(hl["robust_key"][0]))
    check_summary(summary, pin, int(seed.key[0]), int(hl["robust_key"][0]), basis_cx)

    pairs = [(sp.alpha, sp.beta), *[tuple(p) for p in sp.alt_angles]]

    def verify(entry):
        """(verification records, nominal metrics record)."""
        if a.reuse_archive_verdicts:
            ds = [entry.verdict_nominal, *entry.verdicts_alt]
            return [verdict_record_from_dict(d, al, be) for d, (al, be) in zip(ds, pairs)], metrics_record(entry.metrics_raw)
        r = WE.evaluate_program(root / entry.program_path, sp, "full", core=cfile)
        if r.program_sha256 != entry.program_sha256:
            raise RuntimeError(f"{entry.id}: program file differs from the archived sha256")
        if r.verdict is None or len(r.verdicts_alt) != len(sp.alt_angles):
            raise RuntimeError(f"{entry.id}: fresh evaluation returned no verdicts ({r.reason}: {r.message})")
        if not (r.valid and r.skeleton_equal):
            raise RuntimeError(f"{entry.id}: fresh evaluation is not valid (reason {r.reason}, skeleton_equal {r.skeleton_equal}: {r.message})")
        print(f"fresh evaluation of {entry.id}: valid={r.valid} reason={r.reason} wall={r.wall_s:.0f} s", flush=True)
        return [verdict_record(v, al, be) for v, (al, be) in zip([r.verdict, *r.verdicts_alt], pairs)], metrics_record(r.metrics)

    basis = "archive_verdicts" if a.reuse_archive_verdicts else "fresh_full_evaluation"
    ver_head, met_head = verify(head)
    check_verdicts(ver_head, sp.tol_err)
    ver_best = ver_head if best.id == head.id else verify(best)[0]
    seed_verified = bool(seed.valid and seed.verdict_nominal["ok"] and seed.verdict_nominal["certified"]
                         and all(d["ok"] and d["certified"] for d in seed.verdicts_alt))
    rec = build_record(spec=sp, prov=prov, pin=pin, hl=hl, head=head, best=best, seed=seed, rob_head=rob[head.id], verification=ver_head,
                       verification_basis=basis, head_metrics=met_head, stop_block=stop_block, st=st, general=general, summary=summary,
                       evaluator_sha256=h, shared_sha256=P.code_hash(), best_verified=all(v["ok"] for v in ver_best), seed_verified=seed_verified)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "compressed.json").write_text(json.dumps(rec, indent=1, default=float) + "\n")
    H, S = rec["headline"], rec["summary"]
    print(f"headline {H['id']} ({H['family']}, round {H['round']}): {H['metrics']} Tbar={H['t_mean']:.1f}+-{H['t_mean_sem']:.1f} robust_key={H['robust_key']} "
          f"n_const={H['n_const']} core_calls={H['core_calls']}")
    print(f"summary {S}; general cx={rec['general']['cx']} Tbar={rec['general']['t_bar']:.1f}; reduction vs general "
          f"cx {rec['reduction']['cx_vs_general']:.4f}, Tbar {rec['reduction']['t_bar_vs_general']:.4f}")
    for x in rec["extra"]["error_split"]:
        print(f"  ({x['alpha']:.2f}, {x['beta']:.2f}) {x['method']}: total {x['total_error']:.3e} = block {x['block']:.2e} + core {x['core']:.2e} + leaks "
              f"{x['leak_pre'] + x['leak_post']:.1e} + pruning {x['dropped_pre'] + x['dropped_post']:.2e}; gauss bound {x['gauss_residual']:.2e}")
    print(f"stop {rec['stop']}; split error {rec['split_error_nominal']:.4f}; core {pin['entry_id']} (is_m13_headline={pin['is_m13_headline']}); "
          f"git_dirty={prov['git_dirty']}")
    if not prov["gate_record"]:
        print("WARNING: NOT a gate record (dirty tree and/or dry run); regenerate on a clean commit after the loop has stopped before committing")
    print(f"wall {time.time() - t_start:.0f} s, peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576:.2f} GiB")
    return rec


if __name__ == "__main__":
    main()
