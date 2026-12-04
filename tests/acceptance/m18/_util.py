"""Shared helpers of the M18 tests (LOCKED; prompts/506 §4, §6): file names, the independent re-implementations the tests compare
the production output with (headline / T-first / Pareto picks, number formats, the electric sum rule, the angle set), and the
second-engine comparison used for the angle pairs the project simulator declines.  No number of the report is typed in here: the
tests read the committed result files and recompute."""
from __future__ import annotations

import hashlib
import json
import subprocess

import numpy as np
import pytest

from tests.acceptance._api import api

OUT_DIR = "results/j1/crosscheck"                               # the three result files, tables.md and the figures of M18
REPORT = "docs/report-15-jmax1-cross-encoding.md"               # Report 15
HTML = "docs/report-14-plaquette-explainer.html"                # the teaching page (Report 14)
J1 = ("kslink_j1", "spinnet_j1", "lsh_j1")
# (row, its partner at j_max = 1/2 in results/crosscheck/gate-table.json, block, label)
ROWS = (("kslink_j1", "twelve", "A", "KS link basis"), ("spinnet_j1", "spinnet", "A", "spin network"), ("lsh_j1", "lsh", "A", "loop-string-hadron"),
        ("rishon", "rishon", "B", "rishon"), ("fuzzy", "fuzzy", "C", "fuzzy"))
GENERAL = {"kslink_j1": "results/j1/kslink/step.json", "spinnet_j1": "results/j1/spinnet/step.json", "lsh_j1": "results/j1/lsh/step.json"}
COMPRESSED = {"kslink_j1": "results/j1/kslink/compressed.json", "spinnet_j1": "results/j1/spinnet/m13-compressed.json",
              "lsh_j1": "results/j1/lsh/compressed.json"}
ROBUST = {e: f"results/compress/{e}/robust.json" for e in J1}
DIRECT = {"general": "results/j1/kslink/direct_check.json", "headline": "results/j1/kslink/compressed_direct_check.json"}
HALF_TABLE = "results/crosscheck/gate-table.json"
COMMIT_MAP = "notes/commit-map-2026-12-02.txt"
SOURCE_FILES = tuple(GENERAL[e] for e in J1) + tuple(COMPRESSED[e] for e in J1) + tuple(ROBUST[e] for e in J1) + (DIRECT["general"], DIRECT["headline"], HALF_TABLE)
OWN_FILES = (f"{OUT_DIR}/robust-pairs.json", f"{OUT_DIR}/truncation.json")
METHOD = {"spinnet_j1": "inner_span", "lsh_j1": "inner_span", "kslink_j1": "composition"}
N_INPUTS = {"spinnet_j1": 650, "lsh_j1": 650, "kslink_j1": 38416}
DATA_QUBITS = {"spinnet_j1": 16, "lsh_j1": 24, "kslink_j1": 24}
WRAPPER = {"spinnet_j1": None, "lsh_j1": "transcoder", "kslink_j1": "basis_change"}
DECLINED = ("unsimulable", "core:unsimulable")                   # the only reasons that count as "the simulator declined"
NOMINAL_PAIRS = ((0.37, 0.61), (0.91, 0.23), (1.7, 1.0))        # the three pairs every loop verifies (METHODS §2)
BLOCKS = ("table1", "table2", "table3", "table4", "caveats")
CAVEATS = ("C01-class-product", "C02-shared-core", "C03-simulator-limit", "C04-lsh-masks", "C05-gauss", "C06-tbar-above-seed",
           "C07-direct-check", "C08-synthesis-bound", "C09-pruning", "C10-qubit-counts", "C11-provenance", "C12-no-lean",
           "C13-lineage", "C14-not-applicable", "C15-t-first-core", "C16-best-found")
HEADLINE_RULE = "cx_first"                                      # prompts/001 §1; the open decision of prompts/506 §10 (Q1) would change this constant
G2S = (0.5, 1.0, 2.0)
TOL = 1e-10                                                     # two constructions of one operator; exact-angle verdicts (prompts/001 §1)
ALG = 1e-12                                                     # algebra of small real matrices with entries of order one
# hashes M18 must leave alone (values at planning time, commit 696fc40; the constants of M17's _util.py and the KS-wrap hash of M17)
HASHES = {"shared": "99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37",
          "spinnet_j1": "e5412ae996aa8434551b71d4cfa2a906695be19a484969acad7855c95dd94082",
          "lsh_j1": "8b88a5f05cf1e87fe31b42280b8e8c0502dae538320a3cbdd00ce8ab6149bd76",
          "kslink_j1": "079a1d72a9f2ab3209d335ccabcb85bb0d50d8b6fc150e5cf1891ac5a1696b12"}
ANGLE_SET_SEED, ANGLE_SET_N, ANGLE_RANGES = 20261107, 20, ((0.05, 2.0), (0.05, 1.2))
ENGINE_SEED = 20261104 + 18


def T():
    return api("su2plaq.crosscheck.truncation")


def R():
    return api("su2plaq.crosscheck.j1_report")


# ------------------------------------------------------------------------------------------------------------ files
def load(root, rel):
    p = root / rel
    assert p.exists(), f"missing {rel}"
    return json.loads(p.read_text())


def out_path(root, name):
    p = root / OUT_DIR / name
    if not p.exists():
        pytest.fail(f"PENDING: {OUT_DIR}/{name} missing (run `tools/run-capped python scripts/m18_results.py`, prompts/506 steps 18.4, 18.5)", pytrace=False)
    return p


def load_out(root, name):
    return json.loads(out_path(root, name).read_text())


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(root, *args):
    """stdout of `git -C root ...`, or None when the command fails."""
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def same_commit(root, a, b) -> bool:
    ra, rb = git(root, "rev-parse", "--verify", f"{a}^{{commit}}"), git(root, "rev-parse", "--verify", f"{b}^{{commit}}")
    return ra is not None and ra == rb


def is_ancestor(root, commit) -> bool:
    return subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", str(commit), "HEAD"], capture_output=True).returncode == 0


def commit_map(root) -> dict:
    out = {}
    for line in (root / COMMIT_MAP).read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and not line.startswith("#"):
            out[parts[0]] = parts[1]
    return out


def close(a, b, tol=1e-12) -> bool:
    return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))


# ------------------------------------------------------------------------------------------------------------ picks (independent of the production code)
def ranked(root, enc) -> list:
    rob = load(root, ROBUST[enc])["entries"]
    return [{"entry": eid, "key": tuple(r["robust_key"]), "cx": r["cx"], "t_sum": r["t_sum"], "t_bar": r["t_sum"] / ANGLE_SET_N, "n_rot": r["n_rot"],
             "t_fixed": r["t_fixed"], "qubits": r["qubits"]} for eid, r in rob.items() if r.get("robust_key") is not None]


def picks(rows):
    """(headline, T-first pick, Pareto front).  Headline: smallest (robust key, id).  T-first: the key with its first two components
    exchanged (sum of T over the 20 pairs, then CX, then the rest), then id.  Pareto front: per distinct (CX, sum of T) point the row
    with the smallest (robust key, id); a point is kept if no other point has CX <= and sum of T <= with one of them strict."""
    by_key = sorted(rows, key=lambda r: (r["key"], r["entry"]))
    head = by_key[0]
    tfirst = min(rows, key=lambda r: (r["key"][1], r["key"][0], r["key"][2:], r["entry"]))
    rep = {}
    for r in by_key:
        rep.setdefault((r["cx"], r["t_sum"]), r)
    front = [r for (c, t), r in rep.items() if not any(c2 <= c and t2 <= t and (c2, t2) != (c, t) for (c2, t2) in rep)]
    return head, tfirst, sorted(front, key=lambda r: r["cx"])


# ------------------------------------------------------------------------------------------------------------ number formats of the rendered tables
def fmt_int(n) -> str:
    """Digits; from 10 000 on grouped in threes by a plain space."""
    s = f"{abs(int(n)):,}".replace(",", " ") if abs(int(n)) >= 10000 else str(abs(int(n)))
    return ("-" if int(n) < 0 else "") + s


def fmt_t(x) -> str:
    """Averaged T counts: one decimal."""
    whole, tenth = divmod(int(round(float(x) * 10)), 10)
    return f"{fmt_int(whole)}.{tenth}"


def fmt_e(x) -> str:
    return "0" if x == 0 else f"{float(x):.2e}"


def fmt_r(x) -> str:
    return f"{float(x):.3g}"


def fmt_pct(x) -> str:
    return f"{100.0 * float(x):.2f} %"


# ------------------------------------------------------------------------------------------------------------ physics helpers (no project imports)
def angle_set():
    rng = np.random.default_rng(ANGLE_SET_SEED)
    a = rng.uniform(*ANGLE_RANGES[0], ANGLE_SET_N)
    b = rng.uniform(*ANGLE_RANGES[1], ANGLE_SET_N)
    return [(float(x), float(y)) for x, y in zip(a, b)]


def _triangle(a, b, c) -> bool:
    return abs(a - b) - 1e-9 <= c <= a + b + 1e-9 and abs((a + b + c) - round(a + b + c)) < 1e-9


def electric_sum(jmax: float, inner_only: bool = False) -> tuple:
    """(number of physical states, sum over them of sum_links j (j + 1)) by an enumeration that shares nothing with the project: for
    each string of inner spins the four corners are independent, corner c contributing sum over its two outer spins of the number of
    common intermediate spins J of the inner pair and the outer pair.  Links: all 12, or the 4 inner ones."""
    spins = [k / 2 for k in range(int(round(2 * jmax)) + 1)]
    Js = [k / 2 for k in range(int(round(4 * jmax)) + 1)]
    cas = lambda j: j * (j + 1.0)
    n_c, e_c = {}, {}
    for a in spins:
        for b in spins:
            n = e = 0.0
            for x in spins:
                for y in spins:
                    m = sum(1 for J in Js if _triangle(a, b, J) and _triangle(x, y, J))
                    n += m
                    e += m * (cas(x) + cas(y))
            n_c[(a, b)], e_c[(a, b)] = n, e
    count = total = 0.0
    for jb in spins:
        for jr in spins:
            for jt in spins:
                for jl in spins:
                    pairs = ((jl, jb), (jb, jr), (jr, jt), (jt, jl))                 # inner pair at corners 0..3
                    ns = [n_c[p] for p in pairs]
                    w = float(np.prod(ns))
                    count += w
                    total += w * (cas(jb) + cas(jr) + cas(jt) + cas(jl))
                    if not inner_only:
                        total += sum(e_c[p] * np.prod([ns[k] for k in range(4) if k != c]) for c, p in enumerate(pairs))
    return int(round(count)), float(total)


def closed_matrix(jmax: float, g2: float) -> np.ndarray:
    """Closed sector written out: loop spins 0, 1/2, ..., j_max; diagonal 2 g2 j (j + 1), off-diagonal -2 / g2 (METHODS §14.2, §14.15)."""
    j = np.arange(int(round(2 * jmax)) + 1) / 2.0
    H = np.diag(2.0 * g2 * j * (j + 1.0))
    for k in range(len(j) - 1):
        H[k, k + 1] = H[k + 1, k] = -2.0 / g2
    return H


def mathieu_level(g2: float, k: int = 0) -> float:
    """(g2 / 8) (b_{2k+2}(16 / g2^2) - 4): level k of the untruncated closed sector (METHODS §14.15; DLMF 28.2)."""
    from scipy.special import mathieu_b

    return float(g2 / 8.0 * (mathieu_b(2 * k + 2, 16.0 / g2 ** 2) - 4.0))


# ------------------------------------------------------------------------------------------------------------ second engine
def engine_columns(qc, codes, cols, V) -> dict:
    """The circuit on the input codes `codes[cols]` with the second engine (tests/acceptance/m13/_engine.py, no code shared with the
    project), compared with the columns V (len(codes) x len(cols)) after one global phase: error (2-norm) + leak + pruning bound."""
    from tests.acceptance.m13 import _engine

    codes = np.asarray(codes, dtype=np.int64)
    r = _engine.simulate(qc, [int(c) for c in codes[cols]])
    keys = r["keys"].astype(np.int64)
    order = np.argsort(codes)
    pos = np.minimum(np.searchsorted(codes[order], keys), len(codes) - 1)
    inside = codes[order][pos] == keys
    M = np.zeros((len(codes), len(cols)), dtype=complex)
    np.add.at(M, (order[pos[inside]], r["cols"][inside]), r["amps"][inside])
    ov = np.vdot(V, M)
    ph = ov / abs(ov) if abs(ov) > 1e-300 else 1.0
    out = {"error": float(np.linalg.norm(M - ph * V, 2)), "leak": float(np.sqrt((np.abs(r["amps"][~inside]) ** 2).sum())),
           "dropped": float(np.linalg.norm(r["dropped"])), "M": M, "phase": ph}
    out["total"] = out["error"] + out["leak"] + out["dropped"]
    return out
