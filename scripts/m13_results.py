"""Step 13.11 (prompts/501 §8-9): compressed j_max = 1 spin-network step -> results/j1/spinnet/m13-compressed.json.

    tools/run-capped python scripts/m13_results.py [--root R] [--allow-running] [--reuse-archive-verdicts]

Reads the REAL archive and the loop's files (nothing is typed in here: no entry id, no count):

* headline  = `loop.headline("step")["id"]`, the valid entry with the smallest ROBUST key (CX, sum of T over the 20 locked angle
  pairs, rho, sum of depth_CT, qubits); T-bar and its standard error come from the 20 measured T counts in
  results/compress/spinnet_j1/robust.json (the cache that `headline` fills);
* verification = a FRESH full evaluation (`j1.compress.evaluate.evaluate_program`, cache off) of the headline (and of the archive
  best when different) at the nominal pair and the two alternate pairs of the spec: ok, total_error, Gauss residual, n_inputs;
  `--reuse-archive-verdicts` takes the stored verdicts of the archive entry instead (dry runs only; recorded in the file);
* table rows general, general+polish (round-0 seeds), qiskit_l3 (the external round-0 row: counts and its own verdict, not an
  archive entry, T-bar none), global_best (archive key), headline (robust key); counts, T and T-bar of the archived rows are those
  of the headline ranking (robust.json), so the table is the archive's numbers, not a recomputation;
* stop = results/compress/spinnet_j1/stop.json, checked against the round files and the headline;
* split error of the target at the nominal beta (docs/METHODS.md §14.3), next to every count.

The Qiskit level-3 row is NOT computed here: it is the `external` record of round-000.json (prompts/501 decision D1: external
comparison only, never archived).  Provenance is taken once, before anything is written (`git_dirty` = uncommitted tracked changes
at that moment; run on a clean commit after the loop has stopped).  Refuses to write while `stop.json` says `stop: false` unless
`--allow-running` (then the file is a dry run and must not be committed).  `--root R` reads the archive and writes under R.
A full run: 2 fresh evaluations of about 1-2 minutes each (a single one when headline = archive best) plus the build of any robust
key the cache lacks (about 130 s each); peak RSS below 1.5 GiB."""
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

ENC, KIND = "spinnet_j1", "step"
TABLE_ROWS = ("general", "general+polish", "qiskit_l3", "global_best", "headline")
EXTERNAL_LABEL = "qiskit_l3"
STOP_FIELDS = ("stop", "reason", "streak", "sessions")


# ---------------------------------------------------------------------------------------------------- helpers (pure, unit tested)
def sem(values) -> float:
    """Standard error of the mean, sample standard deviation (ddof = 1) over sqrt(n)."""
    n = len(values)
    if n < 2:
        raise ValueError("a standard error needs at least two values")
    m = sum(values) / n
    return math.sqrt(sum((x - m) ** 2 for x in values) / (n - 1)) / math.sqrt(n)


def verdict_record(v, alpha: float, beta: float) -> dict:
    """One verification entry from a verdict object (attribute access): the fields of the schema plus the evaluator's own."""
    return {"alpha": float(alpha), "beta": float(beta), "ok": bool(v.ok and v.certified), "reason": v.reason,
            "certified": bool(v.certified), "engine": v.engine, "method": v.method, "total_error": float(v.total_error),
            "block_error": float(v.block_error), "dropped_total": float(v.dropped_total), "leak_amplitude": float(v.leak_amplitude),
            "span_leak": float(v.span_leak), "gauss_residual": float(v.gauss_residual), "n_inputs": int(v.n_inputs),
            "seconds": float(v.seconds)}


def verdict_record_from_dict(d: dict, alpha: float, beta: float) -> dict:
    """The same record from the stored verdict dict of an archive entry (`verdict_nominal`, `verdicts_alt[i]`)."""
    return {"alpha": float(alpha), "beta": float(beta), "ok": bool(d["ok"] and d["certified"]), "reason": d["reason"],
            "certified": bool(d["certified"]), "engine": d["engine"], "method": d["method"], "total_error": float(d["total_error"]),
            "block_error": float(d["block_error"]), "dropped_total": float(d["dropped_total"]), "leak_amplitude": float(d["leak_amplitude"]),
            "span_leak": float(d["span_leak"]), "gauss_residual": float(d["gauss_residual"]), "n_inputs": int(d["n_inputs"]),
            "seconds": float(d["seconds"])}


def archived_row(label: str, entry, rank_row: dict, verified: bool, basis: str) -> dict:
    """Table row of an archive entry: counts and T-bar of the headline ranking, nominal T = the archive key's T."""
    return {"label": label, "id": entry.id, "archived": True, "verified": bool(verified), "verified_by": basis,
            "cx": int(rank_row["cx"]), "t_fixed": int(rank_row["t_fixed"]), "n_rot": int(rank_row["n_rot"]), "qubits": int(rank_row["qubits"]),
            "t_nominal": int(rank_row["t_nominal"]), "t_nominal_kind": "measured", "t_bar": float(rank_row["t_mean"]),
            "family": entry.family, "round": int(entry.round), "robust_key": [int(x) for x in rank_row["robust_key"]],
            "angle_linear": bool(rank_row["angle_linear"])}


def external_row(ext: dict) -> dict:
    """Table row of the external Qiskit level-3 record (round-000.json `external`): counts of its transpiled circuit, T estimated by
    the Ross-Selinger model (not synthesised), no T-bar, never archived."""
    m = ext["metrics"]
    return {"label": EXTERNAL_LABEL, "id": None, "archived": False, "verified": ext["verified"], "verified_by": "external_verdict",
            "cx": int(m["cx"]), "t_fixed": int(m["t_fixed"]), "n_rot": int(m["n_rot"]), "qubits": int(m["qubits"]),
            "t_nominal": float(m["t_eps"]), "t_nominal_kind": "estimate" if not m.get("measured") else "measured", "t_bar": None,
            "reason": ext.get("reason"), "total_error": ext.get("total_error"), "wall_s": ext.get("wall_s"),
            "window": ext.get("window"), "seed": ext.get("seed")}


def reductions(table: dict) -> dict:
    """Relative reductions of the headline against the general circuit (1 - headline / general)."""
    g, h = table["general"], table["headline"]
    return {"cx_vs_general": 1 - h["cx"] / g["cx"], "t_bar_vs_general": 1 - h["t_bar"] / g["t_bar"]}


def check_stop(st: dict, round_files: list, hl: dict, allow_running: bool) -> dict:
    """The stop record of the file; raises if stop.json is stale (round files, headline) or the loop has not stopped."""
    rounds = [x["round"] for x in st["rounds"]]
    if rounds != sorted(round_files) or rounds != list(range(len(rounds))):
        raise RuntimeError(f"stop.json lists rounds {rounds}, round files are {sorted(round_files)}: run "
                           "`python -m su2plaq.j1.compress.loop stop-state` first")
    last = st["rounds"][-1]
    if last["headline_id"] != hl["id"] or list(last["robust_key"]) != list(hl["robust_key"]):
        raise RuntimeError(f"stop.json headline {last['headline_id']} {last['robust_key']} differs from the archive headline "
                           f"{hl['id']} {list(hl['robust_key'])}: stale stop state (entries were added after the last round file?)")
    if not st["stop"] and not allow_running:
        raise RuntimeError("the loop has not ended by its stop rule (stop.json: stop false); use --allow-running for a dry run")
    return {**{k: st[k] for k in STOP_FIELDS}, "rounds": len(st["rounds"])}


def round_history(st: dict) -> list:
    """Headline per round: [{round, headline_id, robust_key, improved}] (the improvement trace of the loop)."""
    return [{"round": x["round"], "headline_id": x["headline_id"], "robust_key": x["robust_key"], "improved": x["improved"]} for x in st["rounds"]]


def build_record(*, spec, prov: dict, hl: dict, best, head, seed_entries: dict, rob_head: dict, verification: list, verification_basis: str,
                 round0: dict, stop_block: dict, st: dict, evaluator_sha256: str, shared_sha256: str, best_verified: bool,
                 seeds_verified: dict) -> dict:
    """Assemble results/j1/spinnet/m13-compressed.json (the schema of prompts/501 §9) from already computed pieces; no I/O."""
    rank = {r["id"]: r for r in hl["ranking"]}
    seed_id = {c["label"]: c["id"] for c in round0["candidates"]}
    ext = {x["source"]: x for x in round0["external"]}
    if EXTERNAL_LABEL not in ext:
        raise RuntimeError("round-000.json has no external qiskit_l3 row (prompts/501 step 13.8)")
    t = [float(x) for x in rob_head["t_eps"]]
    if len(t) != 20:
        raise RuntimeError(f"expected 20 measured T counts for the headline, got {len(t)}")
    row_h = rank[head.id]
    table_rows = {}
    for label in ("general", "general+polish"):
        e = seed_entries[label]
        if e.id != seed_id[label]:
            raise RuntimeError(f"seed entry {e.id} is not the round-0 {label} candidate {seed_id[label]}")
        table_rows[label] = archived_row(label, e, rank[e.id], seeds_verified[label], "archive_entry")
    table_rows[EXTERNAL_LABEL] = external_row(ext[EXTERNAL_LABEL])
    table_rows["global_best"] = archived_row("global_best", best, rank[best.id], best_verified, verification_basis)
    table_rows["headline"] = archived_row("headline", head, row_h, all(v["ok"] for v in verification), verification_basis)
    table = [table_rows[k] for k in TABLE_ROWS]
    if table_rows["headline"]["cx"] > min(table_rows["general"]["cx"], table_rows["general+polish"]["cx"]):
        raise RuntimeError("headline has more CX than a round-0 seed (cannot happen by construction)")
    return {
        "encoding": ENC, "kind": KIND, "jmax": 1.0, "provenance": prov,
        "evaluator_sha256": evaluator_sha256, "shared_evaluator_sha256": shared_sha256, "angle_set_sha256": hl["angle_set_sha256"],
        "params": {"alpha": spec.alpha, "beta": spec.beta, "eps": spec.eps},
        "headline": {"id": head.id, "family": head.family, "round": int(head.round), "program_path": head.program_path,
                     "program_sha256": head.program_sha256, "robust_key": [int(x) for x in hl["robust_key"]], "t_bar": float(hl["t_mean"]),
                     "t_bar_sem": sem(t), "cx": row_h["cx"], "t_fixed": row_h["t_fixed"], "n_rot": row_h["n_rot"], "qubits": row_h["qubits"],
                     "t_nominal": int(head.key[1]), "angle_linear": bool(row_h["angle_linear"]), "offset_class": row_h.get("offset_class"),
                     "t_eps_per_pair": [int(x) for x in rob_head["t_eps"]], "verification": verification,
                     "verification_basis": verification_basis,
                     "synthesis": {"simulated": False, "bound": row_h["n_rot"] * spec.eps,
                                   "note": "the synthesised step is not simulated (docs/METHODS.md §14.7); bound N_rot * eps"}},
        "archive_best": {"id": best.id, "key": [int(x) for x in best.key]},
        "table": table,
        "stop": stop_block,
        "reduction": reductions(table_rows),
        "extra": {"split_error_nominal": hl["split_error_nominal"], "round_history": round_history(st),
                  "note": "U_B is the ordered product over the 16 classes (docs/METHODS.md §14.3), not the exact exponential; every count "
                          "is for that target. T-bar = mean of the measured T(1e-6) over the 20 locked angle pairs (angle_set_sha256), "
                          "standard error with ddof 1; the qiskit_l3 row has an estimated T and no T-bar (external comparison, prompts/501 D1)."},
    }


# ---------------------------------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="project root holding compress/ and results/ (default: this checkout)")
    ap.add_argument("--allow-running", action="store_true", help="write although stop.json says the loop has not stopped (dry run)")
    ap.add_argument("--reuse-archive-verdicts", action="store_true",
                    help="verification entries from the stored archive verdicts instead of a fresh evaluation (dry run)")
    a = ap.parse_args(argv)
    t_start = time.time()

    from su2plaq.compress import archive as A
    from su2plaq.compress import provenance as P
    from su2plaq.compress import robust as RB
    from su2plaq.j1.compress import evaluate as JE
    from su2plaq.j1.compress import loop as L
    from su2plaq.j1.compress import registry
    from su2plaq.j1.compress.spec import default_spec
    from su2plaq.metrics.provenance import provenance

    root = pathlib.Path(a.root).resolve() if a.root else pathlib.Path(__file__).resolve().parents[1]
    rdir = root / "results" / "compress" / ENC
    out_dir = root / "results" / "j1" / "spinnet"
    sp = default_spec(ENC, KIND)
    prov = provenance({"trial_seed": sp.trial_seed, "angle_set": RB.ANGLE_SET_SEED, "generality": RB.GENERALITY_SEED})
    prov["command"] = ("tools/run-capped python scripts/m13_results.py" + (f" --root {a.root}" if a.root else "")
                       + (" --allow-running" if a.allow_running else "") + (" --reuse-archive-verdicts" if a.reuse_archive_verdicts else ""))
    if a.allow_running or a.reuse_archive_verdicts:
        prov["dry_run"] = True

    hl = L.headline(KIND, root=root)
    if hl["unrankable"] or hl["id"] is None:
        raise RuntimeError(f"unrankable archive entries: {hl['unrankable']}")
    arch = A.Archive.load(ENC, root=root, n_alt=len(sp.alt_angles), strict=True)
    by = {e.id: e for e in arch.entries()}
    best, head = arch.best(), by[hl["id"]]
    assert hl["archive_best"] == best.id
    rob = json.loads((rdir / "robust.json").read_text())["entries"]
    st = json.loads((rdir / "stop.json").read_text())
    round_files = sorted(int(f.stem.split("-")[1]) for f in rdir.glob("round-[0-9][0-9][0-9].json"))
    stop_block = check_stop(st, round_files, hl, a.allow_running)
    round0 = json.loads((rdir / "round-000.json").read_text())
    for c in round0["candidates"]:
        if c["label"] in L.SEED_LABELS and not c["valid"]:
            raise RuntimeError(f"round-0 seed {c['label']} is not valid: {c['reason']}")

    pairs = [(sp.alpha, sp.beta), *[tuple(p) for p in sp.alt_angles]]

    def verify(entry) -> list:
        if a.reuse_archive_verdicts:
            ds = [entry.verdict_nominal, *entry.verdicts_alt]
            return [verdict_record_from_dict(d, al, be) for d, (al, be) in zip(ds, pairs)]
        r = JE.evaluate_program(root / entry.program_path, sp, "full", cache=False, root=root)
        if r.program_sha256 != entry.program_sha256:
            raise RuntimeError(f"{entry.id}: program file differs from the archived sha256")
        if r.verdict is None or len(r.verdicts_alt) != len(sp.alt_angles):
            raise RuntimeError(f"{entry.id}: fresh evaluation returned no verdicts ({r.reason}: {r.message})")
        print(f"fresh evaluation of {entry.id}: valid={r.valid} reason={r.reason} wall={r.wall_s:.0f} s", flush=True)
        return [verdict_record(v, al, be) for v, (al, be) in zip([r.verdict, *r.verdicts_alt], pairs)]

    basis = "archive_verdicts" if a.reuse_archive_verdicts else "fresh_full_evaluation"
    ver_head = verify(head)
    ver_best = ver_head if best.id == head.id else verify(best)
    seeds = {c["label"]: by[c["id"]] for c in round0["candidates"] if c["label"] in L.SEED_LABELS}
    seeds_verified = {k: bool(e.valid and e.verdict_nominal["ok"] and e.verdict_nominal["certified"]
                              and all(d["ok"] and d["certified"] for d in e.verdicts_alt)) for k, e in seeds.items()}
    rec = build_record(spec=sp, prov=prov, hl=hl, best=best, head=head, seed_entries=seeds, rob_head=rob[head.id], verification=ver_head,
                       verification_basis=basis, round0=round0, stop_block=stop_block, st=st,
                       evaluator_sha256=registry.code_hash(ENC), shared_sha256=P.code_hash(), best_verified=all(v["ok"] for v in ver_best),
                       seeds_verified=seeds_verified)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "m13-compressed.json").write_text(json.dumps(rec, indent=1, default=float) + "\n")
    H, T = rec["headline"], {r["label"]: r for r in rec["table"]}
    print(f"headline {H['id']} ({H['family']}, round {H['round']}): cx={H['cx']} T_fixed={H['t_fixed']} n_rot={H['n_rot']} qubits={H['qubits']} "
          f"Tbar={H['t_bar']:.1f}+-{H['t_bar_sem']:.1f} robust_key={H['robust_key']}")
    for k in TABLE_ROWS:
        r = T[k]
        print(f"  {k:15s} id={r['id']} cx={r['cx']} t_fixed={r['t_fixed']} n_rot={r['n_rot']} qubits={r['qubits']} T_nom={r['t_nominal']} "
              f"Tbar={r['t_bar']} verified={r['verified']}")
    print(f"reduction vs general: cx {rec['reduction']['cx_vs_general']:.4f}, Tbar {rec['reduction']['t_bar_vs_general']:.4f}; "
          f"stop {rec['stop']}; split error {rec['extra']['split_error_nominal']:.4f}; git_dirty={prov['git_dirty']}")
    print(f"wall {time.time() - t_start:.0f} s, peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576:.2f} GiB")
    return rec


if __name__ == "__main__":
    main()
