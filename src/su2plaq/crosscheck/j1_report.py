"""Result files, tables and embedded blocks of the cross-encoding report at j_max = 1 (prompts/506 §4; docs/METHODS.md §14.15).

    robust_pairs        -> results/j1/crosscheck/robust-pairs.json   (schema "j1-robust-pairs-1")
    truncation_results  -> results/j1/crosscheck/truncation.json     (schema "j1-truncation-1")
    gate_table          -> results/j1/crosscheck/gate-table.json     (schema "j1-gate-table-1")
    render              -> {"table1", "table2", "table3", "table4", "caveats"}: Markdown blocks made from the three files only
    embed / embed_html  -> put the blocks / the data block into the report and the explainer page
    figures             -> growth.pdf, tradeoff.pdf, truncation.pdf

Every number is read from a committed source file or computed here from production functions; nothing is typed in.  Not in any hash
list (prompts/009 §5); decides no verdict; writes only under results/j1/crosscheck/ and into the files given to `embed` / `embed_html`.
`out=None`: write `<root>/results/j1/crosscheck/<name>.json`; `out=False`: write nothing; else the given path (rule of `crosscheck.report`).
`git` = one `crosscheck.report.git_snapshot()` taken by the caller before the first write and passed to all writers.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import pathlib
import re
import subprocess
import time

OUT_DIR = "results/j1/crosscheck"
SCHEMA_TABLE, SCHEMA_PAIRS, SCHEMA_TRUNC, SCHEMA_HTML = "j1-gate-table-1", "j1-robust-pairs-1", "j1-truncation-1", "j1-html-1"
HEADLINE_RULE = "cx_first"
EPS = 1e-6                                   # synthesis precision per rotation (METHODS §7)
TOL_ERR = 1e-10                              # exact-angle acceptance (prompts/001 §1)
CHUNK = 3                                    # circuits built per worker call in `robust_pairs`
SPLIT_PAIRS = 3                              # first pairs of ANGLE_SET (plus the nominal pair) at which the rotation split is measured
SECOND_ENGINE_KS_CODES = 12                  # seeded codes of the locked second-engine tests (M17-G3, M18-V2) for the KS link basis
# (row name, name at j_max = 1/2 in results/crosscheck/gate-table.json, block, label); order of Report 11 with twelve -> kslink_j1
ROWS = (("kslink_j1", "twelve", "A", "KS link basis"), ("spinnet_j1", "spinnet", "A", "spin network"), ("lsh_j1", "lsh", "A", "loop-string-hadron"),
        ("rishon", "rishon", "B", "rishon"), ("fuzzy", "fuzzy", "C", "fuzzy"))
J1 = ("kslink_j1", "spinnet_j1", "lsh_j1")
GENERAL = {"kslink_j1": "results/j1/kslink/step.json", "spinnet_j1": "results/j1/spinnet/step.json", "lsh_j1": "results/j1/lsh/step.json"}
COMPRESSED = {"kslink_j1": "results/j1/kslink/compressed.json", "spinnet_j1": "results/j1/spinnet/m13-compressed.json",
              "lsh_j1": "results/j1/lsh/compressed.json"}
ROBUST = {e: f"results/compress/{e}/robust.json" for e in J1}
DIRECT = {"general": "results/j1/kslink/direct_check.json", "headline": "results/j1/kslink/compressed_direct_check.json"}
HALF_TABLE = "results/crosscheck/gate-table.json"
COMMIT_MAP = "notes/commit-map-2026-12-02.txt"
PKG = {"spinnet_j1": "compress", "lsh_j1": "wrap", "kslink_j1": "kswrap"}
WRAPPER = {"spinnet_j1": None, "lsh_j1": "transcoder", "kslink_j1": "basis_change"}
NOT_APPLICABLE = "not applicable: the model has no j_max (prompts/500 §1; decided by Digonto 2026-12-02)"
BLOCKS = ("table1", "table2", "table3", "table4", "caveats")
CAVEATS = ("C01-class-product", "C02-shared-core", "C03-simulator-limit", "C04-lsh-masks", "C05-gauss", "C06-tbar-above-seed",
           "C07-direct-check", "C08-synthesis-bound", "C09-pruning", "C10-qubit-counts", "C11-provenance", "C12-no-lean",
           "C13-lineage", "C14-not-applicable", "C15-t-first-core", "C16-best-found")


# ------------------------------------------------------------------------------------------------------------ small helpers
def _root(root) -> pathlib.Path:
    from su2plaq.compress.spec import ROOT

    return pathlib.Path(root) if root is not None else pathlib.Path(ROOT)


def _load(root, rel):
    return json.loads((pathlib.Path(root) / rel).read_text())


def _sha(path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _git(root, *args):
    """stdout of `git -C root ...`; None if git reports failure (e.g. a path git does not track, or a root that is not a repository)."""
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def _prov(command, git, root):
    from su2plaq.crosscheck import report as R

    return R._prov(command, git=git, root=root)


def _write(d, out, root, name):
    if out is False:
        return
    path = pathlib.Path(out) if out is not None else pathlib.Path(root) / OUT_DIR / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, indent=1) + "\n")


def commit_map(root=None) -> dict:
    """{old id: new id} of notes/commit-map-2026-12-02.txt (history rewrite of 2026-12-02; the old commits are kept on the branch
    backup/pre-paper-strip-20261202).  Lines starting with `#` and lines that are not a pair are skipped."""
    out = {}
    for line in (_root(root) / COMMIT_MAP).read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and not line.startswith("#"):
            out[parts[0]] = parts[1]
    return out


def source_record(root, rel) -> dict:
    """Where a number comes from: `path`, its `sha256`, the commit (`recorded_commit`) and `command` recorded inside the file and whether
    the tree was dirty then (None for a file without a provenance block), that commit carried through the commit map
    (`resolved_commit`), and the commit that last changed the file (`file_commit`; None if git does not know the file)."""
    root = _root(root)
    d = _load(root, rel)
    p = d.get("provenance") or {}
    rec = p.get("git_commit")
    return {"path": rel, "sha256": _sha(root / rel), "recorded_commit": rec, "recorded_dirty": p.get("git_dirty"),
            "resolved_commit": commit_map(root).get(rec, rec) if rec else None, "command": p.get("command"),
            "file_commit": _git(root, "log", "-1", "--format=%h", "--", rel)}


def source_files() -> list:
    return [GENERAL[e] for e in J1] + [COMPRESSED[e] for e in J1] + [ROBUST[e] for e in J1] + [DIRECT["general"], DIRECT["headline"], HALF_TABLE]


# ------------------------------------------------------------------------------------------------------------ headline circuits
def _headline_parts(root, enc):
    """(evaluate module of the loop, nominal spec, program bytes, pinned core bytes | None, compressed.json dict).  ValueError if a
    program file does not match the sha256 recorded in compressed.json."""
    if enc not in J1:
        raise ValueError(f"unknown j_max = 1 encoding {enc!r}; expected one of {J1}")
    EV = importlib.import_module(f"su2plaq.j1.{PKG[enc]}.evaluate")
    SP = importlib.import_module(f"su2plaq.j1.{PKG[enc]}.spec")
    d = _load(root, COMPRESSED[enc])
    prog = (root / d["headline"]["program_path"]).read_bytes()
    if hashlib.sha256(prog).hexdigest() != d["headline"]["program_sha256"]:
        raise ValueError(f"{enc}: the headline program file does not match the sha256 of {COMPRESSED[enc]}")
    if enc == "spinnet_j1":
        return EV, SP.default_spec(enc, "step"), prog, None, d
    core = (root / d["core"]["program_path"]).read_bytes()
    if hashlib.sha256(core).hexdigest() != d["core"]["program_sha256"]:
        raise ValueError(f"{enc}: the core program file does not match the sha256 of {COMPRESSED[enc]}")
    return EV, SP.default_spec(enc, "step", core_sha256=d["core"]["program_sha256"]), prog, core, d


def _build(EV, enc, prog, core, specs):
    """-> (circuits, stripped cores | None) with the stock build worker of the loop."""
    if enc == "spinnet_j1":
        return EV.build_circuits(prog, specs, EV.BUILD_TIMEOUT_S)[0], None
    built = EV.build_circuits(prog, specs, core)
    return built[0], (built[3] if enc == "kslink_j1" else None)


def _verdict(EV, enc, qc, core_qc, spec):
    if enc == "kslink_j1":
        return EV.one_verdict(qc, core_qc, spec, None)
    return EV.one_verdict(qc, spec, None)


def headline_circuit(enc, alpha=None, beta=None, root=None):
    """The headline circuit of a j_max = 1 archive rebuilt from its program file (and the pinned core) by the stock build worker, at the
    nominal angles or at (alpha, beta) -> (circuit, stripped core circuit | None, spec).  ValueError if the program file does not match
    its sha256 or only one of alpha, beta is given."""
    if (alpha is None) != (beta is None):
        raise ValueError("give both alpha and beta, or neither")
    root = _root(root)
    EV, sp, prog, core, _ = _headline_parts(root, enc)
    if alpha is not None:
        sp = sp.with_angles(alpha, beta)
    circuits, cores = _build(EV, enc, prog, core, [sp])
    return circuits[0], (cores[0] if cores else None), sp


def active_qubits(qc) -> int:
    """Number of qubits touched by at least one gate."""
    return len({qc.find_bit(q).index for inst in qc.data for q in inst.qubits})


# ------------------------------------------------------------------------------------------------------------ robust pairs
def robust_pairs(out=None, root=None, command=None, git=None, encodings=J1, pairs=None) -> dict:
    """The headlines at the 20 locked angle pairs (`compress.robust.ANGLE_SET`), each judged by the evaluator of its own loop (spinnet_j1,
    lsh_j1: method inner_span; kslink_j1: the composition verdict).  A pair the simulator declines is recorded with its reason and no
    error numbers; nothing is retried and nothing is replaced.  `pairs`: indices (default all 20); `encodings`: subset of J1."""
    from su2plaq.compress import robust as RB

    root = _root(root)
    angle = [tuple(float(x) for x in p) for p in RB.ANGLE_SET]
    idx = list(range(len(angle))) if pairs is None else [int(i) for i in pairs]
    if len(set(idx)) != len(idx) or not set(idx) <= set(range(len(angle))):
        raise ValueError(f"pairs must be distinct indices in 0..{len(angle) - 1}, got {idx}")
    records = {}
    for enc in encodings:
        EV, sp, prog, core, d = _headline_parts(root, enc)
        rows = []
        for i0 in range(0, len(idx), CHUNK):
            chunk = idx[i0:i0 + CHUNK]
            specs = [sp.with_angles(*angle[i]) for i in chunk]
            circuits, cores = _build(EV, enc, prog, core, specs)
            for k, i in enumerate(chunk):
                t0 = time.time()
                v = _verdict(EV, enc, circuits[k], cores[k] if cores else None, specs[k])
                ok = bool(v.ok)
                rows.append({"index": i, "alpha": angle[i][0], "beta": angle[i][1], "ok": ok, "reason": str(v.reason), "certified": bool(v.certified),
                             "method": str(v.method), "n_inputs": int(v.n_inputs) if ok else None,
                             "total_error": float(v.total_error) if ok else None,
                             "gauss_residual": float(v.gauss_residual) if ok else None, "seconds": time.time() - t0})
        oks = [r for r in rows if r["ok"]]
        records[enc] = {"entry": d["headline"]["id"], "program_sha256": d["headline"]["program_sha256"],
                        "core_program_sha256": d["core"]["program_sha256"] if "core" in d else None, "pairs": rows, "n_ok": len(oks),
                        "declined": [r["index"] for r in rows if not r["ok"]],
                        "max_total_error": max((r["total_error"] for r in oks), default=None)}
    res = {"schema": SCHEMA_PAIRS, "angle_set_sha256": RB.angle_set_sha256(), "n_pairs": len(angle),
           "complete": set(encodings) == set(J1) and set(idx) == set(range(len(angle))), "tol_err": TOL_ERR, "records": records,
           "provenance": _prov(command, git, root)}
    _write(res, out, root, "robust-pairs.json")
    return res


# ------------------------------------------------------------------------------------------------------------ truncation
def truncation_results(out=None, root=None, command=None, git=None) -> dict:
    """truncation.json: counts, embedding, levels at the three couplings, closed sector against the untruncated limit, split error."""
    from su2plaq.crosscheck import truncation as T
    from su2plaq.j1 import exact as X

    root = _root(root)
    emb = T.embedding(0.5, 1.0)
    levels, closed = {}, {}
    for g2 in T.G2S:
        lh, l1 = T.physical_levels(0.5, g2), T.physical_levels(1.0, g2)
        n, N = len(lh), len(l1)
        levels[str(g2)] = {"n_half": n, "n_one": N, "e0_half": float(lh[0]), "e0_one": float(l1[0]), "gap_half": float(lh[1] - lh[0]),
                           "gap_one": float(l1[1] - l1[0]), "top_half": float(lh[-1]), "top_one": float(l1[-1]),
                           "interlace_low_min": float((lh - l1[:n]).min()), "interlace_up_min": float((l1[N - n:] - lh).min()),
                           "max_downshift": float((lh - l1[:n]).max()), "sum_half": float(lh.sum()), "sum_one": float(l1.sum())}
        ex0, ex1 = T.closed_exact(g2, 0), T.closed_exact(g2, 1)
        row = {"exact_e0": ex0, "exact_gap": ex1 - ex0, "e0": {}, "gap": {}, "error_e0": {}, "error_gap": {}}
        for jm in (0.5, 1.0, 1.5, 2.0, 3.0):
            ev = T.closed_levels(jm, g2)
            row["e0"][str(jm)], row["gap"][str(jm)] = float(ev[0]), float(ev[1] - ev[0])
            row["error_e0"][str(jm)], row["error_gap"][str(jm)] = float(ev[0] - ex0), float(ev[1] - ev[0] - (ex1 - ex0))
        closed[str(g2)] = row
    step = _load(root, GENERAL["spinnet_j1"])
    res = {"schema": SCHEMA_TRUNC, "g2": list(T.G2S), "counts": {"0.5": X.counts(0.5), "1.0": X.counts(1.0)},
           "embedding": {k: v for k, v in emb.items() if k != "index"}, "levels": levels, "closed": closed,
           "split_error_by_beta": step["extra"]["split_error_by_beta"], "split_error_source": GENERAL["spinnet_j1"],
           "provenance": _prov(command, git, root)}
    _write(res, out, root, "truncation.json")
    return res


# ------------------------------------------------------------------------------------------------------------ gate table
def _general_cell(root, enc) -> dict:
    d = _load(root, GENERAL[enc])
    m, v = d["metrics"], d["verification"]
    lg = m["logical"]
    w = WRAPPER[enc]
    return {"qubits": lg["qubits"], "ancilla": lg["ancilla"], "data_qubits": lg["qubits"] - lg["ancilla"], "cx": lg["cx"], "n_rot": lg["n_rot"],
            "t_fixed": lg["t_fixed"], "t_1e6": m["t_1e-6"]["t_total"], "t_bar": m["t_bar"]["mean"], "t_bar_sem": m["t_bar"]["sem"],
            "method": v["method"], "n_inputs": v["n_inputs"], "total_error": v["total_error"], "synthesis_bound": lg["n_rot"] * EPS,
            "wrapper": w, "wrapper_cx": d["extra"][w]["cx"] if w else None, "split_error_nominal": d["extra"]["split_error_nominal"],
            "gauss_bound": v.get("gauss_bound"), "tol_gauss": v["tolerances"]["tol_gauss"], "source": GENERAL[enc]}


def _verifications(h) -> list:
    """The verdicts stored with a headline: a list, or one verdict with its `alternates`."""
    v = h["verification"]
    rows = v if isinstance(v, list) else [v, *v.get("alternates", [])]
    return [{k: r.get(k) for k in ("alpha", "beta", "ok", "certified", "method", "n_inputs", "total_error", "block_error", "dropped_total",
                                   "leak_amplitude", "gauss_residual")} for r in rows]


def _verification_extra(h) -> dict:
    v = h["verification"]
    return (v[0] if isinstance(v, list) else v)["extra"]


def classify_rotations(thetas, pairs) -> dict:
    """Measure the rotation split of one program from its gate parameters.  `thetas`: array (pairs, n_params), one row per angle pair, the
    NOMINAL pair last (equal skeletons); `pairs`: the matching (alpha, beta) list (at least three, not on one line).  Per parameter, as in the
    loop of the KS link basis (`j1.kswrap.robust.linear_or_constant`): "linear" = c_a alpha + c_b beta (least squares over the pairs, residual
    <= `LINEAR_TOL` at every pair) and not constant; "constant" = the same number at all pairs (spread <= `CONST_TOL`) and not linear (so not
    the zero angle); a constant (or linear) parameter whose nominal value is a multiple of pi/4 is exact Clifford+T, otherwise it is synthesised.
    -> {"n_params", "linear" (synthesised, angle-linear), "constant_synthesised", "constant_exact", "linear_exact", "idle"}.  ValueError for
    a parameter that is neither linear nor constant, or for fewer than three pairs."""
    import numpy as np
    from su2plaq.compress import robust as RB
    from su2plaq.j1.kswrap import robust as KR
    from su2plaq.metrics.logical import is_clifford_t_angle

    th, A = np.asarray(thetas, dtype=float), np.asarray(pairs, dtype=float)
    if th.ndim != 2 or len(th) != len(A) or len(A) < 3:
        raise ValueError(f"need an array (pairs >= 3, n_params) and one (alpha, beta) per row, got {th.shape} and {A.shape}")
    if th.shape[1] == 0:
        return {"n_params": 0, "linear": 0, "constant_synthesised": 0, "constant_exact": 0, "linear_exact": 0, "idle": 0}
    coef = np.linalg.lstsq(A, th, rcond=None)[0]
    lin = np.abs(A @ coef - th).max(axis=0) <= RB.LINEAR_TOL
    const = (th.max(axis=0) - th.min(axis=0)) <= KR.CONST_TOL
    bad = np.flatnonzero(~lin & ~const)
    if bad.size:
        raise ValueError(f"gate parameter {int(bad[0])} is neither linear in (alpha, beta) nor constant")
    exact = np.array([is_clifford_t_angle(x) for x in th[-1]])
    only_lin, only_const = lin & ~const, const & ~lin
    return {"n_params": int(th.shape[1]), "linear": int((only_lin & ~exact).sum()), "constant_synthesised": int((only_const & ~exact).sum()),
            "constant_exact": int((only_const & exact).sum()), "linear_exact": int((only_lin & exact).sum()), "idle": int((lin & const).sum())}


def measure_rotation_split(root, enc="kslink_j1", n_pairs=SPLIT_PAIRS) -> dict:
    """The rotation split of the headline of `enc`, measured: the headline is rebuilt from its program file at the first `n_pairs` pairs of
    `compress.robust.ANGLE_SET` and at the nominal pair (stock build worker) and `classify_rotations` is applied to the raw gate parameters.
    -> the dict of `classify_rotations` plus "pairs" (the pairs measured, nominal last)."""
    from su2plaq.compress import robust as RB

    root = _root(root)
    EV, sp, prog, core, _ = _headline_parts(root, enc)
    pairs = [tuple(float(x) for x in RB.ANGLE_SET[i]) for i in range(n_pairs)] + [(float(sp.alpha), float(sp.beta))]
    specs = [sp.with_angles(*p) for p in pairs[:-1]] + [sp]
    circuits = []
    for i0 in range(0, len(specs), CHUNK):
        circuits += _build(EV, enc, prog, core, specs[i0:i0 + CHUNK])[0]
    out = classify_rotations([RB.rotation_angles(c) for c in circuits], pairs)
    return {**out, "pairs": [list(p) for p in pairs]}


def _headline_cell(root, enc) -> dict:
    d = _load(root, COMPRESSED[enc])
    h = d["headline"]
    m = h.get("metrics") or {"cx": h["cx"], "qubits": h["qubits"], "n_rot": h["n_rot"], "t_fixed": h["t_fixed"], "t_eps": h["t_nominal"]}
    ver = _verifications(h)
    core = d.get("core")
    qc, _, _ = headline_circuit(enc, root=root)
    entry = _load(root, f"compress/archive/{enc}/entries/{h['id']}.json")
    return {"entry": h["id"], "family": h["family"], "round": h["round"], "qubits": m["qubits"], "qubits_active": active_qubits(qc), "cx": m["cx"],
            "n_rot": m["n_rot"], "t_fixed": m["t_fixed"], "t_nominal": m["t_eps"], "t_bar": h.get("t_bar", h.get("t_mean")),
            "t_bar_sem": h.get("t_bar_sem", h.get("t_mean_sem")), "robust_key": list(h["robust_key"]),
            "angle_rule": h.get("angle_rule", "linear"), "n_const": h.get("n_const", 0), "lean": entry["lean"]["status"],
            "method": ver[0]["method"], "n_inputs": ver[0]["n_inputs"], "total_error_max": max(r["total_error"] for r in ver),
            "gauss_residual_max": max(r["gauss_residual"] for r in ver), "outer_bits_read": entry["verdict_nominal"]["outer_bits_read"],
            "verified_pairs": [[r["alpha"], r["beta"]] for r in ver], "synthesis_bound": m["n_rot"] * EPS,
            "core_entry": core["entry_id"] if core else None, "core_cx": d["summary"]["core_cx"] if core else m["cx"],
            "wrap_cx": d["summary"]["overhead_cx"] if core else 0, "program_path": h["program_path"], "program_sha256": h["program_sha256"],
            "stop": {k: d["stop"][k] for k in ("reason", "sessions", "rounds")}, "source": COMPRESSED[enc]}


def _seed_cell(root, enc) -> dict:
    d = _load(root, COMPRESSED[enc])
    if enc == "spinnet_j1":
        r = next(x for x in d["table"] if x["label"] == "general+polish")
        return {"label": "general circuit after the fixed clean-up passes", "entry": r["id"], "cx": r["cx"], "t_bar": r["t_bar"], "qubits": r["qubits"]}
    s = d["seed"]
    return {"label": "general basis change around the pinned core", "entry": s["id"], "cx": s["cx"], "t_bar": s["t_mean"], "qubits": s["qubits"]}


def _ranked(root, enc) -> list:
    """Ranked entries of the robust cache of an archive (entries without a robust key are not ranked)."""
    rob = _load(root, ROBUST[enc])["entries"]
    return [{"entry": eid, "robust_key": tuple(r["robust_key"]), "cx": r["cx"], "t_bar": r["t_mean"], "t_sum": r["t_sum"], "n_rot": r["n_rot"],
             "t_fixed": r["t_fixed"], "qubits": r["qubits"]} for eid, r in rob.items() if r.get("robust_key") is not None]


def picks(rows) -> tuple:
    """(headline, T-first pick, Pareto front) of ranked rows (dicts with `entry`, `robust_key`, `cx`, `t_sum`).  Headline: smallest
    (robust key, id).  T-first: smallest robust key with the first two components exchanged (sum of T before CX), then id.  Pareto front:
    one row (the smallest (robust key, id)) per distinct non-dominated (CX, sum of T) point, by rising CX.  ValueError for no rows."""
    rows = list(rows)
    if not rows:
        raise ValueError("no ranked rows")
    head = min(rows, key=lambda r: (tuple(r["robust_key"]), r["entry"]))
    tfirst = min(rows, key=lambda r: (r["robust_key"][1], r["robust_key"][0], tuple(r["robust_key"][2:]), r["entry"]))
    best = {}
    for r in sorted(rows, key=lambda r: (tuple(r["robust_key"]), r["entry"])):
        best.setdefault((r["cx"], r["t_sum"]), r)
    pts = [r for (cx, t), r in best.items() if not any((c2 <= cx and t2 <= t) and (c2 < cx or t2 < t) for (c2, t2) in best)]
    return head, tfirst, sorted(pts, key=lambda r: r["cx"])


def _pick_cell(r, head) -> dict:
    return {"entry": r["entry"], "cx": r["cx"], "t_bar": r["t_bar"], "n_rot": r["n_rot"], "t_fixed": r["t_fixed"], "qubits": r["qubits"],
            "is_headline": r["entry"] == head["entry"]}


def _half_cell(hrow) -> dict:
    out = {"encoding": hrow["encoding"], "model": hrow["model"], "n_physical_states": hrow["n_physical_states"],
           "general": {k: hrow["general"][k] for k in ("qubits", "cx", "n_rot", "t_fixed", "t_1e6")},
           "headline": {k: hrow["headline"].get(k) for k in ("entry", "qubits", "cx", "t_nominal", "t_mean", "lean")},
           "t_first": {k: hrow["t_first"].get(k) for k in ("entry", "cx", "t_mean")}, "source": HALF_TABLE}
    if hrow.get("headline_with_det") is not None:
        out["headline_with_det"] = {k: hrow["headline_with_det"][k] for k in ("cx", "t_nominal")}
    return out


def _lineage(root, enc, entry) -> list:
    """Declared parents of an archive entry, newest first (ids only)."""
    chain, cur = [], entry
    while cur is not None:
        chain.append(cur)
        cur = _load(root, f"compress/archive/{enc}/entries/{cur}.json").get("parent")
    return chain


def _caveats(root, rows, pairs, src) -> list:
    by = {r["encoding"]: r for r in rows}
    ks, sn, ls = by["kslink_j1"], by["spinnet_j1"], by["lsh_j1"]
    step = _load(root, GENERAL["spinnet_j1"])
    kc = _load(root, COMPRESSED["kslink_j1"])
    dg, dh = _load(root, DIRECT["general"]), _load(root, DIRECT["headline"])
    seed_rob = _load(root, ROBUST["kslink_j1"])["entries"][kc["seed"]["id"]]
    from su2plaq.j1.compress import spec as JS

    kh, kt = ks["headline"], ks["t_first"]
    v0 = _verifications(kc["headline"])[0]
    v0_extra = _verification_extra(kc["headline"])
    n_dirty = {e: sum(1 for f in sorted((root / "results" / "compress" / e).glob("round-[0-9][0-9][0-9].json"))
                      if json.loads(f.read_text()).get("provenance", {}).get("git_dirty")) for e in J1}
    numpy_versions = sorted({_load(root, f[e])["provenance"]["versions"]["numpy"] for f in (GENERAL, COMPRESSED) for e in J1})
    split = measure_rotation_split(root, "kslink_j1")
    if split["linear"] + split["constant_synthesised"] != kh["n_rot"] or split["constant_synthesised"] + split["constant_exact"] != kh["n_const"]:
        raise ValueError(f"measured rotation split {split} disagrees with the archive entry of the KS-link headline (n_rot {kh['n_rot']}, n_const {kh['n_const']})")
    cert_general = dg["result"]["error"] + dg["result"]["leak"] + dg["result"]["dropped_quadrature"] <= dg["checks"]["tol"]
    out = [
        {"id": "C01-class-product", "sources": ["docs/METHODS.md §14.3", GENERAL["spinnet_j1"], "reports/audits/312-m12-jmax1.md"],
         "numbers": {"split_error_by_beta": step["extra"]["split_error_by_beta"], "n_classes": 16}},
        {"id": "C02-shared-core", "sources": [COMPRESSED["lsh_j1"], COMPRESSED["kslink_j1"], "reports/audits/314-m14-lsh-jmax1.md (N6)"],
         "numbers": {"core_entry": sn["headline"]["entry"], "core_cx": sn["headline"]["cx"],
                     "wrap_cx": {"lsh_j1": ls["headline"]["wrap_cx"], "kslink_j1": kh["wrap_cx"]},
                     "general_wrapper_cx": {"lsh_j1": ls["general"]["wrapper_cx"], "kslink_j1": ks["general"]["wrapper_cx"]},
                     "general_wrapper_share": {e: 2 * by[e]["general"]["wrapper_cx"] / by[e]["general"]["cx"] for e in ("lsh_j1", "kslink_j1")},
                     "same_core": ls["headline"]["core_entry"] == kh["core_entry"] == sn["headline"]["entry"]}},
        {"id": "C03-simulator-limit", "sources": [f"{OUT_DIR}/robust-pairs.json", "reports/audits/313-m13-spinnet-j1-compression.md (N1)",
                                                   "tests/acceptance/m18/test_j1_report_gate.py::test_M18_V2_declined_pairs_second_engine"],
         "numbers": None if pairs is None else {
             "support_cap": JS.default_spec("spinnet_j1", "step").support_cap, "n_pairs": pairs["n_pairs"],
             "n_ok": {e: pairs["records"][e]["n_ok"] for e in J1},
             "declined": {e: [[r["index"], r["alpha"], r["beta"], r["reason"]] for r in pairs["records"][e]["pairs"] if not r["ok"]] for e in J1},
             "max_total_error": {e: pairs["records"][e]["max_total_error"] for e in J1},
             "largest_beta_accepted": max(r["beta"] for e in J1 for r in pairs["records"][e]["pairs"] if r["ok"])}},
        {"id": "C04-lsh-masks", "sources": ["reports/audits/314-m14-lsh-jmax1.md (N1)", "reports/audits/316-m15-lsh-compression.md (N4)", "docs/METHODS.md §14.11(f)"],
         "numbers": {"block_error_max": max(r["block_error"] for r in _verifications(_load(root, COMPRESSED["lsh_j1"])["headline"])),
                     "n_inputs": ls["headline"]["n_inputs"]}},
        {"id": "C05-gauss", "sources": [GENERAL["kslink_j1"], COMPRESSED["kslink_j1"], "reports/audits/315-m16-kslink-jmax1.md (N1)",
                                        "reports/audits/317-m17-kslink-compression.md (N6)", "docs/METHODS.md §14.12(d), §14.14(d)"],
         "numbers": {"factor": 4.0, "general_bound": ks["general"]["gauss_bound"], "tol_gauss": ks["general"]["tol_gauss"],
                     "general_bound_above_tol": ks["general"]["gauss_bound"] > ks["general"]["tol_gauss"],
                     "headline_bound_max": kh["gauss_residual_max"], "headline_leak": max(r["leak_amplitude"] for r in _verifications(kc["headline"]))}},
        {"id": "C06-tbar-above-seed", "sources": [COMPRESSED["kslink_j1"], ROBUST["kslink_j1"], "reports/audits/317-m17-kslink-compression.md (§4.6, N2, N3)"],
         "numbers": {"headline": {"entry": kh["entry"], "cx": kh["cx"], "t_bar": kh["t_bar"], "t_fixed": kh["t_fixed"], "n_rot": kh["n_rot"]},
                     "seed": {"entry": kc["seed"]["id"], "cx": kc["seed"]["cx"], "t_bar": kc["seed"]["t_mean"], "t_fixed": seed_rob["t_fixed"], "n_rot": seed_rob["n_rot"]},
                     "t_bar_headline_over_seed": kh["t_bar"] / kc["seed"]["t_mean"] - 1.0,
                     "rotations": {k: split[k] for k in ("linear", "constant_synthesised", "constant_exact")} | {"n_params": split["n_params"], "measured": True},
                     "t_lean": {"entry": kt["entry"], "cx": kt["cx"], "t_bar": kt["t_bar"], "n_rot": kt["n_rot"],
                                "t_bar_vs_seed": kt["t_bar"] / kc["seed"]["t_mean"] - 1.0, "t_bar_vs_headline": kt["t_bar"] / kh["t_bar"] - 1.0,
                                "cx_vs_headline": kt["cx"] / kh["cx"] - 1.0}}},
        {"id": "C07-direct-check", "sources": [DIRECT["headline"], DIRECT["general"], "reports/audits/317-m17-kslink-compression.md (§4.3, N4)",
                                               "tests/acceptance/m17/test_j1_kswrap_gate.py::test_M17_G3_second_engine"],
         "numbers": {"headline": {k: dh["result"][k] for k in ("n_inputs", "error", "error_schur", "leak", "dropped_quadrature")} | {"certificate": dh["certificate"]},
                     "general": {k: dg["result"][k] for k in ("n_inputs", "error", "leak", "dropped_quadrature")} | {"certificate": bool(cert_general)},
                     "shared_with_composition": ["T_ref (frame table)", "V (inner_target)", "sparse simulator"], "second_engine_codes": SECOND_ENGINE_KS_CODES}},
        {"id": "C08-synthesis-bound", "sources": ["docs/METHODS.md §14.7", "reports/audits/314-m14-lsh-jmax1.md (N5)"],
         "numbers": {"eps": EPS, "general": {e: by[e]["general"]["synthesis_bound"] for e in J1}, "headline": {e: by[e]["headline"]["synthesis_bound"] for e in J1},
                     "simulated": False}},
        {"id": "C09-pruning", "sources": [GENERAL["spinnet_j1"], COMPRESSED["kslink_j1"], "reports/audits/315-m16-kslink-jmax1.md (N5)",
                                          "reports/audits/317-m17-kslink-compression.md (N1)"],
         "numbers": {"general_share": step["verification"]["dropped_total"] / step["verification"]["total_error"],
                     "headline_share": v0["dropped_total"] / v0["total_error"],
                     "second_order_term": v0_extra["dropped_pre"] * (v0_extra["core_error"] + v0_extra["dropped_post"])}},
        {"id": "C10-qubit-counts", "sources": [COMPRESSED["spinnet_j1"], "docs/METHODS.md §14.10"],
         "numbers": {"qubits": {e: by[e]["headline"]["qubits"] for e in J1}, "qubits_active": {e: by[e]["headline"]["qubits_active"] for e in J1},
                     "idle": {e: by[e]["headline"]["qubits"] - by[e]["headline"]["qubits_active"] for e in J1}}},
        {"id": "C11-provenance", "sources": [COMMIT_MAP, "reports/audits/314-m14-lsh-jmax1.md (N3)", "reports/audits/313-m13-spinnet-j1-compression.md (N4)",
                                             "reports/audits/317-m17-kslink-compression.md (N5)", "reports/audits/315-m16-kslink-jmax1.md (N6)"],
         "numbers": {"remapped": [[s["path"], s["recorded_commit"], s["resolved_commit"]] for s in src if s["recorded_commit"] != s["resolved_commit"]],
                     "dirty_round_files": n_dirty, "numpy_recorded": numpy_versions}},
        {"id": "C12-no-lean", "sources": ["docs/METHODS.md §14.9"],
         "numbers": {"lean_j1": {e: by[e]["headline"]["lean"] for e in J1}, "lean_half": {by[e]["half"]["encoding"]: by[e]["half"]["headline"]["lean"] for e in J1}}},
        {"id": "C13-lineage", "sources": ["reports/audits/313-m13-spinnet-j1-compression.md (N3)", "reports/audits/316-m15-lsh-compression.md (N5)"],
         "numbers": {e: _lineage(root, e, by[e]["headline"]["entry"]) for e in J1}},
        {"id": "C14-not-applicable", "sources": ["prompts/500-jmax1-plan.md §1, §9 (Q4, Q5)", "notes/STATUS.md (decisions of 2026-12-02)"],
         "numbers": {"rows": [r["encoding"] for r in rows if r["status"].startswith("not applicable")]}},
        {"id": "C15-t-first-core", "sources": [ROBUST["spinnet_j1"]],
         "numbers": {"core_t_first": {k: sn["t_first"][k] for k in ("entry", "cx", "t_bar")},
                     "pinned_core": {"entry": sn["headline"]["entry"], "cx": sn["headline"]["cx"], "t_bar": sn["headline"]["t_bar"]}, "wrapped": False}},
        {"id": "C16-best-found", "sources": [COMPRESSED[e] for e in J1], "numbers": {e: by[e]["headline"]["stop"] for e in J1}},
    ]
    if tuple(c["id"] for c in out) != CAVEATS:
        raise RuntimeError("caveat ids out of step with CAVEATS")
    return out


def gate_table(out=None, root=None, command=None, git=None) -> dict:
    """One row per encoding (KS link basis, spin network, LSH at j_max = 1 with their j_max = 1/2 partners; rishon and fuzzy carried as
    "not applicable").  Reads robust-pairs.json and truncation.json of OUT_DIR if they exist; a block-A row is "final" only if both
    exist and the robust-pairs record is complete, else "pending: ..." (and caveat C03 has `numbers` None)."""
    from su2plaq.j1 import exact as X

    root = _root(root)
    half = {r["encoding"]: r for r in _load(root, HALF_TABLE)["rows"]}
    pf, tf = root / OUT_DIR / "robust-pairs.json", root / OUT_DIR / "truncation.json"
    pairs = json.loads(pf.read_text()) if pf.exists() else None
    missing = [str(f.relative_to(root)) for f in (pf, tf) if not f.exists()]
    if pairs is not None and not pairs.get("complete"):
        missing.append(f"{OUT_DIR}/robust-pairs.json is not complete")
    n1 = X.counts(1.0)["dim"]
    rows = []
    for enc, henc, block, label in ROWS:
        hc = _half_cell(half[henc])
        if enc not in J1:
            rows.append({"encoding": enc, "label": label, "block": block, "model": half[henc]["model"], "status": NOT_APPLICABLE,
                         "n_physical_states": None, "general": None, "headline": None, "seed": None, "t_first": None, "pareto": None,
                         "reduction": None, "verification": None, "half": hc, "growth": None})
            continue
        g, h = _general_cell(root, enc), _headline_cell(root, enc)
        head, tfirst, par = picks(_ranked(root, enc))
        if head["entry"] != h["entry"] or list(head["robust_key"]) != h["robust_key"]:
            raise ValueError(f"{enc}: the headline of {COMPRESSED[enc]} is not the smallest robust key of {ROBUST[enc]}")
        ver = {"general": {k: g[k] for k in ("method", "n_inputs", "total_error")},
               "headline": _verifications(_load(root, COMPRESSED[enc])["headline"]),
               "robust_pairs": None if pairs is None else {k: pairs["records"][enc][k] for k in ("n_ok", "declined", "max_total_error")}}
        if enc == "kslink_j1":
            ver["direct"] = {w: {k: _load(root, DIRECT[w])["result"][k] for k in ("n_inputs", "error", "leak", "dropped_quadrature")} for w in DIRECT}
        rows.append({"encoding": enc, "label": label, "block": block, "model": "Kogut-Susskind, j_max = 1",
                     "status": "final" if not missing else "pending: " + "; ".join(missing), "n_physical_states": n1,
                     "general": g, "headline": h, "seed": _seed_cell(root, enc), "t_first": _pick_cell(tfirst, head),
                     "pareto": [_pick_cell(r, head) for r in par],
                     "reduction": {"cx": 1.0 - h["cx"] / g["cx"], "t_bar": 1.0 - h["t_bar"] / g["t_bar"]},
                     "verification": ver, "half": hc,
                     "growth": {"states": n1 / hc["n_physical_states"], "cx_general": g["cx"] / hc["general"]["cx"],
                                "t_general": g["t_1e6"] / hc["general"]["t_1e6"], "cx_headline": h["cx"] / hc["headline"]["cx"],
                                "t_bar_headline": h["t_bar"] / hc["headline"]["t_mean"]}})
    src = [source_record(root, rel) for rel in source_files()]
    for f in (pf, tf):
        if f.exists():
            src.append(source_record(root, str(f.relative_to(root))))
    m13 = _load(root, COMPRESSED["spinnet_j1"])
    l3 = next(x for x in m13["table"] if x["label"] == "qiskit_l3")
    res = {"schema": SCHEMA_TABLE, "headline_rule": HEADLINE_RULE,
           "unit": "first-order step U_B(beta) U_E(alpha) on the inner links at the nominal angles (0.37, 0.61); U_B = ordered product over the 16 classes; "
                   "T at eps = 1e-6 per rotation (pygridsynth); T_avg = mean over the 20 locked angle pairs; headline = smallest robust key (CX first); "
                   "T-first = the same with the first two key components exchanged",
           "rows": rows, "external": {"spinnet_j1": {k: l3[k] for k in ("label", "cx", "t_fixed", "n_rot", "t_nominal", "t_nominal_kind", "total_error", "archived")}},
           "sources": src, "caveats": _caveats(root, rows, pairs, src), "provenance": _prov(command, git, root)}
    _write(res, out, root, "gate-table.json")
    return res


# ------------------------------------------------------------------------------------------------------------ render
def fmt_int(n) -> str:
    """Integers as digits; from 10 000 on grouped in threes by a plain space (50 574)."""
    n = int(n)
    s = str(abs(n))
    if len(s) >= 5:
        s = " ".join(reversed([s[max(i - 3, 0):i] for i in range(len(s), 0, -3)]))
    return ("-" if n < 0 else "") + s


def fmt_t(x) -> str:
    """Averaged T counts: one decimal, integer part as `fmt_int`."""
    x = float(x)
    sign = "-" if x < 0 else ""
    whole, tenth = divmod(int(round(abs(x) * 10)), 10)
    return f"{sign}{fmt_int(whole)}.{tenth}"


def fmt_e(x) -> str:
    """Errors: `%.2e`; `0` for exactly zero."""
    return "0" if x == 0 else f"{float(x):.2e}"


def fmt_r(x) -> str:
    """Ratios: three significant digits."""
    return f"{float(x):.3g}"


def fmt_pct(x) -> str:
    """Fractions as percentages with two decimals."""
    return f"{100.0 * float(x):.2f} %"


def _files(root):
    out = {n: json.loads((root / OUT_DIR / f"{n}.json").read_text()) for n in ("gate-table", "truncation", "robust-pairs")}
    return out["gate-table"], out["truncation"], out["robust-pairs"]


def _src(t, rel) -> str:
    s = next(x for x in t["sources"] if x["path"] == rel)
    c = s["resolved_commit"] or s["file_commit"]
    old = f" (recorded as {s['recorded_commit']})" if s["recorded_commit"] and s["recorded_commit"] != s["resolved_commit"] else ""
    return f"`{rel}` @ `{c}`{old}"


def _table1(t) -> str:
    L = ["Unit: " + t["unit"] + ".", "",
         "| block | encoding | truncation | physical states | general: qubits | general: CX | general: rotations | general: fixed T | general: T(1e-6) | "
         "headline entry | headline: qubits (acted on) | headline: CX | headline: rotations | headline: T nominal | headline: T_avg | CX reduction | T_avg reduction | status |",
         "|" + "---|" * 18]
    for r in t["rows"]:
        h = r["half"]
        L.append(f"| {r['block']} | {r['label']} (`{h['encoding']}`) | j_max = 1/2 | {fmt_int(h['n_physical_states'])} | {h['general']['qubits']} | {fmt_int(h['general']['cx'])} | "
                 f"{h['general']['n_rot']} | {fmt_int(h['general']['t_fixed'])} | {fmt_int(h['general']['t_1e6'])} | {h['headline']['entry']} | {h['headline']['qubits'] or '-'} | "
                 f"{fmt_int(h['headline']['cx'])} | - | {fmt_int(h['headline']['t_nominal'])} | {fmt_t(h['headline']['t_mean'])} | "
                 f"{fmt_pct(1 - h['headline']['cx'] / h['general']['cx'])} | - | Report 11 |")
        if r["general"] is None:
            L.append(f"| {r['block']} | {r['label']} | j_max = 1 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | {r['status']} |")
            continue
        g, hd = r["general"], r["headline"]
        L.append(f"| {r['block']} | {r['label']} (`{r['encoding']}`) | j_max = 1 | {fmt_int(r['n_physical_states'])} | {g['qubits']} | {fmt_int(g['cx'])} | {g['n_rot']} | "
                 f"{fmt_int(g['t_fixed'])} | {fmt_int(g['t_1e6'])} | {hd['entry']} | {hd['qubits']} ({hd['qubits_active']}) | {fmt_int(hd['cx'])} | {hd['n_rot']} | "
                 f"{fmt_int(hd['t_nominal'])} | {fmt_t(hd['t_bar'])} | {fmt_pct(r['reduction']['cx'])} | {fmt_pct(r['reduction']['t_bar'])} | {r['status']} |")
    L += ["", "Growth from j_max = 1/2 to j_max = 1 (same encoding; the magnetic layer is exact at 1/2 and a 16-class product at 1, caveat C01):", "",
          "| encoding | physical states | general CX | general T(1e-6) | headline CX | headline T_avg |", "|---|---|---|---|---|---|"]
    for r in t["rows"]:
        if r["growth"]:
            gr = r["growth"]
            L.append(f"| {r['label']} | x {fmt_r(gr['states'])} | x {fmt_r(gr['cx_general'])} | x {fmt_r(gr['t_general'])} | x {fmt_r(gr['cx_headline'])} | x {fmt_r(gr['t_bar_headline'])} |")
    L += ["", "Sources: " + "; ".join(_src(t, r[k]["source"]) for r in t["rows"] if r["general"] for k in ("general", "headline")) + "; " + _src(t, HALF_TABLE) + "."]
    return "\n".join(L)


def _table2(t) -> str:
    L = [f"Headline rule in force: `{t['headline_rule']}` (CX first, prompts/001 §1; METHODS §12.4).", "",
         "| encoding | general (CX, T_avg) | seed of the loop (entry, CX, T_avg) | headline (entry, CX, T_avg) | T-first pick (entry, CX, T_avg) | Pareto front (CX, T_avg) | core CX + wrap CX |",
         "|---|---|---|---|---|---|---|"]
    for r in t["rows"]:
        if r["general"] is None:
            continue
        g, h, s, tf = r["general"], r["headline"], r["seed"], r["t_first"]
        par = "; ".join(f"({fmt_int(p['cx'])}, {fmt_t(p['t_bar'])})" for p in r["pareto"])
        L.append(f"| {r['label']} | {fmt_int(g['cx'])}, {fmt_t(g['t_bar'])} | {s['entry']}, {fmt_int(s['cx'])}, {fmt_t(s['t_bar'])} | {h['entry']}, {fmt_int(h['cx'])}, {fmt_t(h['t_bar'])} | "
                 f"{tf['entry']}, {fmt_int(tf['cx'])}, {fmt_t(tf['t_bar'])}{' (= headline)' if tf['is_headline'] else ''} | {par} | {fmt_int(h['core_cx'])} + {fmt_int(h['wrap_cx'])} |")
    x = t["external"]["spinnet_j1"]
    L += ["", f"External comparison (not archived): Qiskit level 3 on the general spin-network step: {fmt_int(x['cx'])} CX, {fmt_int(x['n_rot'])} rotations, "
              f"T {x['t_nominal_kind']} {fmt_int(round(x['t_nominal']))}, total error {fmt_e(x['total_error'])}.",
          "", "Sources: " + "; ".join(_src(t, ROBUST[e]) for e in J1) + "."]
    return "\n".join(L)


def _table3(t, p) -> str:
    L = ["| encoding | circuit | method | inputs | pairs verified | largest total error | synthesis bound N_rot x eps | 20 robust pairs: accepted / declined |", "|---|---|---|---|---|---|---|---|"]
    for r in t["rows"]:
        if r["general"] is None:
            continue
        g, h, v = r["general"], r["headline"], r["verification"]
        rp = v["robust_pairs"]
        L.append(f"| {r['label']} | general | {g['method']} | {fmt_int(g['n_inputs'])} | 1 | {fmt_e(g['total_error'])} | {fmt_e(g['synthesis_bound'])} | - |")
        L.append(f"| {r['label']} | headline {h['entry']} | {h['method']} | {fmt_int(h['n_inputs'])} | {len(v['headline'])} | {fmt_e(h['total_error_max'])} | {fmt_e(h['synthesis_bound'])} | "
                 + ("pending |" if rp is None else f"{rp['n_ok']} / {len(rp['declined'])} (largest {fmt_e(rp['max_total_error'])}) |"))
    d = next(r for r in t["rows"] if r["encoding"] == "kslink_j1")["verification"]["direct"]
    L += ["", f"Whole-circuit simulation of the KS-link circuits on all {fmt_int(d['headline']['n_inputs'])} inner codes: general error {fmt_e(d['general']['error'])}, "
              f"leak {fmt_e(d['general']['leak'])}, pruning bound {fmt_e(d['general']['dropped_quadrature'])}; headline error {fmt_e(d['headline']['error'])}, "
              f"leak {fmt_e(d['headline']['leak'])}, pruning bound {fmt_e(d['headline']['dropped_quadrature'])} (caveat C07).", ""]
    L.append("Declined pairs (simulator limit, caveat C03): " + "; ".join(
        f"{e}: " + (", ".join(f"pair {r['index']} (alpha {r['alpha']:.4f}, beta {r['beta']:.4f}, {r['reason']})" for r in p["records"][e]["pairs"] if not r["ok"]) or "none") for e in J1) + ".")
    L += ["", "Sources: " + "; ".join(_src(t, x) for x in (DIRECT["general"], DIRECT["headline"], f"{OUT_DIR}/robust-pairs.json")) + "."]
    return "\n".join(L)


def _table4(t, tr) -> str:
    c = tr["counts"]
    e = tr["embedding"]
    L = ["| quantity | j_max = 1/2 | j_max = 1 |", "|---|---|---|",
         f"| physical states | {fmt_int(c['0.5']['dim'])} | {fmt_int(c['1.0']['dim'])} |", f"| closed-sector states | {c['0.5']['closed']} | {c['1.0']['closed']} |",
         f"| inner labels | {c['0.5']['inner_labels']} | {c['1.0']['inner_labels']} |",
         f"| outer patterns / largest block | {c['0.5']['outer_patterns']} / {c['0.5']['max_states_per_outer_pattern']} | {fmt_int(c['1.0']['outer_patterns'])} / {c['1.0']['max_states_per_outer_pattern']} |",
         "", f"The j_max = 1/2 operator is a principal block of the j_max = 1 operator: largest entry difference {fmt_e(e['residual'])}; "
             f"coupling of that block to the new states (2-norm) {e['leak']:.4f}.", "",
         "| g^2 | lowest level, 1/2 | lowest level, 1 | no truncation (closed sector) | error at 1/2 | error at 1 | closed-sector gap, 1/2 | gap, 1 | gap, no truncation | interlacing margin (>= 0) |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for g2 in tr["g2"]:
        k = str(g2)
        lv, cl = tr["levels"][k], tr["closed"][k]
        L.append(f"| {g2} | {lv['e0_half']:.6f} | {lv['e0_one']:.6f} | {cl['exact_e0']:.6f} | {fmt_e(cl['error_e0']['0.5'])} | {fmt_e(cl['error_e0']['1.0'])} | "
                 f"{cl['gap']['0.5']:.4f} | {cl['gap']['1.0']:.4f} | {cl['exact_gap']:.4f} | {fmt_e(min(lv['interlace_low_min'], lv['interlace_up_min']))} |")
    L += ["", "Split error of the 16-class magnetic layer, ||U_B - exp(-i beta H_B)||_2: " + "; ".join(f"beta = {b}: {float(v):.4f}" for b, v in tr["split_error_by_beta"].items())
          + " (at j_max = 1/2 the layer is exact).", "", "Sources: " + _src(t, f"{OUT_DIR}/truncation.json") + "; " + _src(t, tr["split_error_source"]) + "."]
    return "\n".join(L)


def _caveat_text(c, t) -> str:
    """The sentence of one caveat, made from its `numbers` (wording fixed here; every figure comes from the files)."""
    n, i = c["numbers"], c["id"]
    row = {r["encoding"]: r for r in t["rows"]}
    cav = {x["id"]: x["numbers"] for x in t["caveats"]} if "caveats" in t else {}          # other caveats' numbers (one source for a shared figure)
    if i == "C01-class-product":
        return ("The magnetic layer at j_max = 1 is the ordered product over the " + f"{n['n_classes']} classes, not exp(-i beta H_B). Every count is for that target. Its distance from the exact exponential: "
                + "; ".join(f"{float(v):.4f} at beta = {b}" for b, v in n["split_error_by_beta"].items()) + ". At j_max = 1/2 the layer is exact, so the growth factors compare an exact layer with a product formula. "
                f"The order of the {n['n_classes']} class factors (class 0000 first, s = 0 to {n['n_classes'] - 1}) is a convention of METHODS §14.3; no physics singles it out. "
                "A different order is a different product formula with its own split error, and every count here is for this order.")
    if i == "C02-shared-core":
        return (f"The three j_max = 1 headlines are not three independent searches: all contain the same spin-network core {n['core_entry']} ({fmt_int(n['core_cx'])} CX). "
                f"LSH adds {n['wrap_cx']['lsh_j1']} CX of basis change, the KS link basis {n['wrap_cx']['kslink_j1']} CX. The general LSH and KS-link steps are also the spin-network step "
                f"between two basis changes ({n['general_wrapper_cx']['lsh_j1']} and {n['general_wrapper_cx']['kslink_j1']} CX each, {fmt_pct(n['general_wrapper_share']['lsh_j1'])} and "
                f"{fmt_pct(n['general_wrapper_share']['kslink_j1'])} of the CX), not independent designs.")
    if i == "C03-simulator-limit":
        if n is None:
            return "PENDING: robust-pairs.json missing."
        dec = "; ".join(f"{e}: " + (", ".join(f"pair {x[0]} (beta = {x[2]:.4f}, {x[3]})" for x in v) or "none") for e, v in n["declined"].items())
        n_ver = len(row["spinnet_j1"]["verification"]["headline"])
        k = cav["C06-tbar-above-seed"]["rotations"]
        codes, n_in = cav["C07-direct-check"]["second_engine_codes"], {e: r["headline"]["n_inputs"] for e, r in row.items() if r["headline"]}
        core = row["spinnet_j1"]["headline"]
        return (f"The project simulator stores at most {fmt_int(n['support_cap'])} amplitudes and declines a circuit above that (it never accepts it). At the {n['n_pairs']} angle pairs used for the averaged T count it accepts "
                + ", ".join(f"{v} ({e})" for e, v in n["n_ok"].items()) + f" pairs (largest total error {fmt_e(max(n['max_total_error'].values()))}); declined: {dec}. "
                f"The largest beta it accepted is {n['largest_beta_accepted']:.4f}. "
                f"At each declined pair (at the pair of largest beta if none is declined) the locked test M18-V2 runs a second engine, with no code shared with the project simulator: "
                f"on all {fmt_int(n_in['spinnet_j1'])} inner codes for the spin network and all {fmt_int(n_in['lsh_j1'])} for LSH, but for the KS link basis on "
                f"{codes} seeded codes of {fmt_int(n_in['kslink_j1'])} only. For the KS link basis that is a spot check, not a certificate (METHODS §14.15(e)). "
                f"The other evidence for the KS-link headline at a declined pair is indirect: its pinned core is the spin-network headline {core['entry']}, which the second engine checks on all "
                f"{fmt_int(n_in['spinnet_j1'])} codes at that pair; the measured rotation split of the KS-link headline (caveat C06) is {k['linear']} angle-linear rotations, "
                f"as many as the core has ({core['n_rot']}), plus {k['constant_synthesised']} constant and {k['constant_exact']} exact constant rotations, so the basis change adds only "
                "angle-independent rotations (an inference from these counts); and the composition verdict verifies the basis change at the accepted pairs. "
                f"The loops verify {n_ver} angle pairs; the {n['n_pairs']} pairs are cost points. The search was limited to circuits this simulator can check, so each headline is the best circuit found among those.")
    if i == "C04-lsh-masks":
        return (f"For the LSH register the evaluator's admissibility masks ignore the corner spin fixed by the outer register, so its span-leak and Gauss numbers are not an independent Gauss-law check. "
                f"The Gauss-law statement for LSH rests on the full block comparison on all {n['n_inputs']} inner codes (largest block error {fmt_e(n['block_error_max'])}).")
    if i == "C05-gauss":
        return (f"KS link basis: the Gauss-law residual is bounded by {n['factor']:.0f} x total error. For the general step this bound is {fmt_e(n['general_bound'])}, "
                + ("above" if n["general_bound_above_tol"] else "below") + f" the tolerance {fmt_e(n['tol_gauss'])}; its verdict rests on the core's label-space residual. "
                f"For the headline the bound is {fmt_e(n['headline_bound_max'])}. The bound speaks for the part of the output inside the code space; amplitude outside it is counted as leak ({fmt_e(n['headline_leak'])} for the headline).")
    if i == "C06-tbar-above-seed":
        h, s, a, r = n["headline"], n["seed"], n["t_lean"], n["rotations"]
        return (f"KS link basis: the headline {h['entry']} ({fmt_int(h['cx'])} CX) has T_avg {fmt_t(h['t_bar'])}, {100 * n['t_bar_headline_over_seed']:+.1f} % against the seed of its loop ({fmt_int(s['cx'])} CX, T_avg {fmt_t(s['t_bar'])}): "
                f"{h['n_rot']} synthesised rotations ({r['linear']} linear in the angles + {r['constant_synthesised']} constant; {r['constant_exact']} more constants are exact Clifford+T) against {s['n_rot']}, fixed T {fmt_int(h['t_fixed'])} against {fmt_int(s['t_fixed'])}. "
                f"CX ranks first, so this is the headline. Lower-T entry of the same archive: {a['entry']}, {fmt_int(a['cx'])} CX ({100 * a['cx_vs_headline']:+.1f} %), T_avg {fmt_t(a['t_bar'])} "
                f"({100 * a['t_bar_vs_seed']:+.1f} % against the seed, {100 * a['t_bar_vs_headline']:+.1f} % against the headline), {a['n_rot']} rotations.")
    if i == "C07-direct-check":
        h, g = n["headline"], n["general"]
        return (f"KS link basis: the headline was also simulated whole on all {fmt_int(h['n_inputs'])} inner codes: error {fmt_e(h['error'])} (Schur bound {fmt_e(h['error_schur'])}), leak {fmt_e(h['leak'])}, "
                f"pruning bound {fmt_e(h['dropped_quadrature'])}: " + ("a second certificate" if h["certificate"] else "a cross-check, not a certificate") + ". It shares with the composition verdict: " + ", ".join(n["shared_with_composition"])
                + f". Evidence that shares none of these: the second engine with the electric-basis reference on {n['second_engine_codes']} seeded codes (locked test M17-G3). "
                f"The same simulation of the general step: error {fmt_e(g['error'])}, pruning bound {fmt_e(g['dropped_quadrature'])}: " + ("a certificate" if g["certificate"] else "a cross-check, not a certificate") + ".")
    if i == "C08-synthesis-bound":
        return (f"T counts are for circuits with every rotation replaced by a Clifford+T word of error {n['eps']:g}. Those circuits are not simulated; they are within N_rot x {n['eps']:g} of the verified exact-angle circuits: general "
                + ", ".join(f"{fmt_e(v)} ({e})" for e, v in n["general"].items()) + "; headline " + ", ".join(f"{fmt_e(v)} ({e})" for e, v in n["headline"].items()) + ".")
    if i == "C09-pruning":
        return (f"The certified errors are mostly the simulator's own pruning bounds: {fmt_pct(n['general_share'])} of the general spin-network verdict and {fmt_pct(n['headline_share'])} of the KS-link headline verdict. "
                f"The composition bound omits a second-order product of pruning bounds of size {fmt_e(n['second_order_term'])}.")
    if i == "C10-qubit-counts":
        return ("Qubit counts in the ranking key are register sizes: " + ", ".join(f"{v} ({e})" for e, v in n["qubits"].items()) + ". Qubits a gate acts on: "
                + ", ".join(f"{v} ({e})" for e, v in n["qubits_active"].items()) + ". Counts of idle outer qubits (register size minus qubits acted on): "
                + ", ".join(f"{v} ({e})" for e, v in n["idle"].items()) + ".")
    if i == "C11-provenance":
        return ("Files stamped with commit ids from before the history rewrite of 2026-12-02: " + ("; ".join(f"`{p}` {a} -> {b}" for p, a, b in n["remapped"]) or "none")
                + f" (map: `{COMMIT_MAP}`). Round files written from a tree with uncommitted changes: " + ", ".join(f"{v} ({e})" for e, v in n["dirty_round_files"].items())
                + "; every number of this report comes from a later evaluation on a clean commit. numpy recorded in the result files: " + ", ".join(n["numpy_recorded"]) + ".")
    if i == "C12-no-lean":
        j1 = ", ".join(f"{v} ({e})" for e, v in n["lean_j1"].items())
        return (("No Lean certificate exists at j_max = 1 (status " + j1 + ")" if all(v == "n_a" for v in n["lean_j1"].values())
                 else "Lean status of the j_max = 1 headlines, from their archive entries: " + j1) + "; the Lean status of the j_max = 1/2 partners is "
                + ", ".join(f"{v} ({e})" for e, v in n["lean_half"].items()) + ".")
    if i == "C13-lineage":
        return ("Declared parents of the headlines, newest first: " + "; ".join(f"{e}: " + " <- ".join(v) for e, v in n.items()) + ". The family name in an entry id is the session that wrote it, not its ancestry.")
    if i == "C14-not-applicable":
        return ("No j_max = 1 row for: " + ", ".join(n["rows"]) + ". Their link space is fixed by the model, so there is no truncation to raise; the j_max = 1/2 rows of Report 11 stand unchanged.")
    if i == "C15-t-first-core":
        a, b = n["core_t_first"], n["pinned_core"]
        return (f"The LSH and KS-link loops wrapped one core, pinned CX first ({b['entry']}: {fmt_int(b['cx'])} CX, T_avg {fmt_t(b['t_bar'])}). The T-first entry of the core archive ({a['entry']}: {fmt_int(a['cx'])} CX, T_avg {fmt_t(a['t_bar'])}) was never wrapped, "
                "so the T-first picks of those two rows are T-first only within their own archives.")
    if i == "C16-best-found":
        return ("Every headline is the best circuit found, not a proven optimum. Loops stopped by: " + "; ".join(f"{e}: {v['reason']} after {v['rounds']} rounds, {v['sessions']} sessions" for e, v in n.items())
                + ". The round counts include the seed round 0 (the seeds, before any proposer round).")
    raise KeyError(i)


def render(root=None) -> dict:
    """The five Markdown blocks of the report, made from the three files of OUT_DIR only (FileNotFoundError if one is missing)."""
    root = _root(root)
    t, tr, p = _files(root)
    cav = "\n".join(f"- **{c['id']}.** {_caveat_text(c, t)} Sources: {'; '.join(c['sources'])}." for c in t["caveats"])
    return {"table1": _table1(t), "table2": _table2(t), "table3": _table3(t, p), "table4": _table4(t, tr), "caveats": cav}


def _marker(name):
    return f"<!-- m18:begin {name} -->", f"<!-- m18:end {name} -->"


def embed(path, root=None) -> bool:
    """Replace the text between `<!-- m18:begin NAME -->` and `<!-- m18:end NAME -->` by `render()[NAME]` for the five blocks.  ValueError
    unless each marker pair occurs exactly once (begin before end); nothing is written then.  Returns True if the file changed."""
    path = pathlib.Path(path)
    text = old = path.read_text()
    for name, body in render(root).items():
        b, e = _marker(name)
        if text.count(b) != 1 or text.count(e) != 1 or text.index(b) > text.index(e):
            raise ValueError(f"{path}: block markers of {name!r} must occur exactly once, begin before end")
        text = text[:text.index(b) + len(b)] + "\n" + body + "\n" + text[text.index(e):]
    if text != old:
        path.write_text(text)
    return text != old


def html_data(root=None) -> dict:
    """The numbers the explainer page shows for j_max = 1 (a subset of the three files)."""
    root = _root(root)
    t, tr, p = _files(root)
    rows = []
    for r in t["rows"]:
        h = r["half"]
        row = {"encoding": r["encoding"], "label": r["label"], "block": r["block"], "status": r["status"],
               "half": {"encoding": h["encoding"], "general_cx": h["general"]["cx"], "headline_cx": h["headline"]["cx"], "headline_t_avg": h["headline"]["t_mean"]}, "j1": None}
        if r["general"] is not None:
            g, hd = r["general"], r["headline"]
            row["j1"] = {"general_cx": g["cx"], "general_t_avg": g["t_bar"], "entry": hd["entry"], "headline_cx": hd["cx"], "headline_t_avg": hd["t_bar"],
                         "qubits_active": hd["qubits_active"], "core_cx": hd["core_cx"], "wrap_cx": hd["wrap_cx"], "seed_cx": r["seed"]["cx"],
                         "t_first": {k: r["t_first"][k] for k in ("entry", "cx", "t_bar")}, "robust_pairs_ok": p["records"][r["encoding"]]["n_ok"],
                         "total_error_max": hd["total_error_max"]}
        rows.append(row)
    return {"schema": SCHEMA_HTML, "git_commit": t["provenance"]["git_commit"], "headline_rule": t["headline_rule"],
            "states": {"half": tr["counts"]["0.5"]["dim"], "one": tr["counts"]["1.0"]["dim"]}, "rows": rows,
            "split_error_by_beta": tr["split_error_by_beta"],
            "closed_e0_error": {k: {"half": v["error_e0"]["0.5"], "one": v["error_e0"]["1.0"]} for k, v in tr["closed"].items()}}


_HTML_RE = re.compile(r'(<script type="application/json" id="m18-data">)(.*?)(</script>)', re.S)


def embed_html(path, root=None) -> bool:
    """Replace the content of `<script type="application/json" id="m18-data">` by `html_data()`.  ValueError unless the element occurs
    exactly once.  Returns True if the file changed."""
    path = pathlib.Path(path)
    old = path.read_text()
    if len(_HTML_RE.findall(old)) != 1:
        raise ValueError(f'{path}: exactly one <script type="application/json" id="m18-data"> element is required')
    body = json.dumps(html_data(root), indent=1).replace("</", "<\\/")
    text = _HTML_RE.sub(lambda m: m.group(1) + "\n" + body + "\n" + m.group(3), old)
    if text != old:
        path.write_text(text)
    return text != old


# ------------------------------------------------------------------------------------------------------------ figures
def figures(root=None) -> list:
    """growth.pdf (CX from general to headline at both truncations), tradeoff.pdf (CX against T_avg per archive; the archive entries
    below 5000 CX, the Pareto front, the headline and the T-first pick), truncation.pdf (closed-sector ground-level error against j_max).
    Drawn from the three files and the robust caches only; written under OUT_DIR."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    root = _root(root)
    t, tr, _ = _files(root)
    out = root / OUT_DIR
    meta = {"CreationDate": None, "Producer": None}
    a_rows = [r for r in t["rows"] if r["general"] is not None]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    for k, r in enumerate(a_rows):
        for dy, (lab, g, h, c) in enumerate(((r"$j_{\max}=1/2$", r["half"]["general"]["cx"], r["half"]["headline"]["cx"], "0.55"),
                                             (r"$j_{\max}=1$", r["general"]["cx"], r["headline"]["cx"], "tab:blue"))):
            y = k + 0.18 * (1 - 2 * dy)
            ax.plot([g, h], [y, y], c=c, lw=3, label=lab if k == 0 else None)
            ax.scatter([g], [y], c="white", edgecolors=c, zorder=3)
            ax.scatter([h], [y], c=c, zorder=3)
            ax.annotate(f"{h}", (h, y), textcoords="offset points", xytext=(-6, 5), ha="right", fontsize=7)
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_yticks(range(len(a_rows)))
    ax.set_yticklabels([r["label"] for r in a_rows])
    ax.set_xlabel("CX of the step: general (open) to headline (filled)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "growth.pdf", metadata=meta)
    plt.close(fig)
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
    for ax, e in zip(axes, J1):
        r = next(x for x in t["rows"] if x["encoding"] == e)
        rows = [x for x in _ranked(root, e) if x["cx"] < 5000]
        ax.scatter([x["cx"] for x in rows], [x["t_bar"] for x in rows], s=14, c="0.6", label="archive entries (below 5000 CX)")
        ax.step([x["cx"] for x in r["pareto"]], [x["t_bar"] for x in r["pareto"]], where="post", c="tab:blue", label="Pareto front")
        ax.scatter([r["headline"]["cx"]], [r["headline"]["t_bar"]], marker="*", s=120, c="tab:red", label="headline (CX first)")
        ax.scatter([r["t_first"]["cx"]], [r["t_first"]["t_bar"]], marker="D", s=40, c="tab:green", label="T-first pick")
        ax.set_title(r["label"])
        ax.set_xlabel("CX")
        ax.set_ylabel(r"$\bar T$ ($\varepsilon=10^{-6}$, 20 angle pairs)")
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "tradeoff.pdf", metadata=meta)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(5, 3.6))
    for g2 in tr["g2"]:
        c = tr["closed"][str(g2)]["error_e0"]
        xs = sorted(float(k) for k in c)
        ax.semilogy(xs, [max(c[str(x)], 1e-17) for x in xs], marker="o", label=rf"$g^2={g2}$")
    ax.set_xlabel(r"$j_{\max}$")
    ax.set_ylabel("closed-sector ground level: truncated minus untruncated")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "truncation.pdf", metadata=meta)
    plt.close(fig)
    return [out / "growth.pdf", out / "tradeoff.pdf", out / "truncation.pdf"]
