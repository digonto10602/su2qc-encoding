"""M18-H0, V2, V3, G1, F1, D1, H1 — gate of the cross-encoding report at j_max = 1 (prompts/506 §5, steps 18.0, 18.4-18.7;
docs/METHODS.md §14.15).

H0  M18 changes no file that decides a verdict or a metric: the four code hashes of the j_max = 1 phase are the ones the archives
    were written under, and no hash list names a file of the report package.
V2  (slow) audit 313 N1 closed: every angle pair at which the project simulator declines a headline is accepted by the second engine
    (tests/acceptance/m13/_engine.py, no code shared with the project): spin network and LSH on all 650 inner codes against the inner
    target, KS link basis on 12 seeded codes against the electric-basis reference of tests/acceptance/m16/_ref.py; the reference with
    -beta is rejected.  If nothing is declined the pair with the largest beta is used, so the test is never empty.
V3  (slow) the robust-pairs record is what the production path gives now: two accepted pairs per headline recomputed.
G1  completeness: three files from one clean commit, block-A rows final, rishon and fuzzy "not applicable", all 60 verdicts present,
    every source file unchanged and traceable.
F1  the three figures exist.
D1  Report 15 carries the five rendered blocks verbatim between their markers, in the order asked / done / results / problems.
H1  the explainer page (Report 14) shows the j_max = 1 numbers from one embedded data block equal to `j1_report.html_data`, and its
    "being researched" placeholders are gone.

Tolerances: 1e-10 for exact-angle verdicts (prompts/001 §1; measured 1.3e-13 to 2.0e-13 by the second engine at the declined pair);
1e-13 absolute for a recomputed total error (the simulator is deterministic; same bound as M17-G2); > 1e-3 for the rejected mutant
(measured order one).  Peak RSS 1.6 GB (V3; V2 not more), single process.  V2 about 50 s, V3 about 100 s."""
from __future__ import annotations

import json
import re

import numpy as np
import pytest

from tests.acceptance._api import api
from tests.acceptance.m18 import _util as U
from tests.acceptance.m18._util import BLOCKS, COMPRESSED, J1, OUT_DIR, TOL, load, load_out
from tests.acceptance.m18.test_j1_report_tables import check_caveats, check_gate_table, check_half_and_growth, check_picks, check_robust_pairs, check_sources, check_truncation

HEADINGS = (r"^## 1\. What was asked", r"^## 2\. What was done", r"^## 3\. Results and what they mean", r"^## 4\. Problems and assumptions")
STALE_HTML = ("is being researched now", "This page will be updated as the", "A planner agent is researching")
HTML_BLOCK = re.compile(r'<script type="application/json" id="m18-data">(.*?)</script>', re.S)


# ---------------------------------------------------------------------------------------------------- H0
def test_M18_H0_no_hashed_file_changed():
    P = api("su2plaq.compress.provenance")
    regs = {"spinnet_j1": api("su2plaq.j1.compress.registry"), "lsh_j1": api("su2plaq.j1.wrap.registry"), "kslink_j1": api("su2plaq.j1.kswrap.registry")}
    assert P.code_hash() == U.HASHES["shared"]
    assert not any("crosscheck" in str(f) for f in P.EVALUATOR_FILES)
    for enc, reg in regs.items():
        assert reg.code_hash(enc) == U.HASHES[enc], enc
        assert not any("crosscheck" in str(f) for f in reg.evaluator_files(enc)), enc


# ---------------------------------------------------------------------------------------------------- V2
def _second_engine(root, enc, alpha, beta) -> dict:
    qc = U.R().headline_circuit(enc, alpha, beta, root=root)[0]
    if enc == "spinnet_j1":
        from tests.acceptance.m13 import test_j1_compress_gate as g13

        assert [(r.name, r.size) for r in qc.qregs][:2] == [("d", 16), ("o", 16)] and g13.outer_reads(qc) == []
        codes = np.asarray(g13._model()[1], dtype=np.int64)                                          # the 650 codes and the target in LSH arithmetic (M13-G2)
        cols = np.arange(650)
        V, Vbad = g13.independent_target(alpha, beta), g13.independent_target(alpha, -beta)
    else:
        assert qc.qregs[0].name == "d" and qc.qregs[0].size == 24 and "o" not in [r.name for r in qc.qregs]
    if enc == "lsh_j1":
        codes = np.asarray(api("su2plaq.j1.wrap.registry").get(enc).inner_codes(), dtype=np.int64)
        cols = np.arange(650)
        target = api("su2plaq.j1.exact:inner_target")
        V, Vbad = target("step", alpha=alpha, beta=beta), target("step", alpha=alpha, beta=-beta)
    elif enc == "kslink_j1":
        from tests.acceptance.m16 import _ref as ref16

        codes = np.asarray(ref16.inner_codes(), dtype=np.int64)
        assert np.array_equal(codes, np.asarray(api("su2plaq.j1.kswrap.registry").get(enc).inner_codes(), dtype=np.int64))
        cols = np.sort(np.random.default_rng(U.ENGINE_SEED).choice(len(codes), size=12, replace=False))
        V, Vbad = (ref16.reference_columns("step", cols, alpha=alpha, beta=b) for b in (beta, -beta))
    assert len(codes) == U.N_INPUTS[enc]
    r = U.engine_columns(qc, codes, cols, V)
    ov = np.vdot(Vbad, r["M"])
    return {"total": r["total"], "mutant": float(np.linalg.norm(r["M"] - (ov / abs(ov)) * Vbad, 2))}


@pytest.mark.slow
def test_M18_V2_declined_pairs_second_engine(root):
    d = load_out(root, "robust-pairs.json")
    assert check_robust_pairs(root, d)
    for enc in J1:
        rec = d["records"][enc]
        todo = [p for p in rec["pairs"] if not p["ok"]] or [max(rec["pairs"], key=lambda p: p["beta"])]
        for p in todo:
            r = _second_engine(root, enc, p["alpha"], p["beta"])
            assert r["total"] <= TOL, (enc, p["index"], r)
            assert r["mutant"] > 1e-3, (enc, p["index"], r)


# ---------------------------------------------------------------------------------------------------- V3
@pytest.mark.slow
def test_M18_V3_recomputed_pairs(root):
    d = load_out(root, "robust-pairs.json")
    assert check_robust_pairs(root, d)
    rep = U.R()
    for enc in J1:
        rec = d["records"][enc]
        oks = [p for p in rec["pairs"] if p["ok"]]
        assert oks, enc
        idx = sorted({oks[len(oks) // 3]["index"], max(oks, key=lambda p: p["beta"])["index"]})      # a fixed pair and the hardest accepted one
        new = rep.robust_pairs(out=False, root=root, encodings=(enc,), pairs=idx)
        assert new["complete"] is False and list(new["records"]) == [enc]
        check_robust_pairs(root, new, from_file=False)
        got = {p["index"]: p for p in new["records"][enc]["pairs"]}
        for i in idx:
            old = rec["pairs"][i]
            assert got[i]["ok"] is True and got[i]["method"] == old["method"] and got[i]["n_inputs"] == old["n_inputs"], (enc, i)
            assert abs(got[i]["total_error"] - old["total_error"]) <= 1e-13, (enc, i, got[i]["total_error"], old["total_error"])


# ---------------------------------------------------------------------------------------------------- G1
def test_M18_G1_final_inputs_complete(root):
    t, tr, rp = (load_out(root, f"{n}.json") for n in ("gate-table", "truncation", "robust-pairs"))
    assert check_robust_pairs(root, rp), "robust-pairs.json is not complete"
    check_truncation(root, tr)
    n_final = check_gate_table(root, t, rebuild=False)
    pending = {r["encoding"]: r["status"] for r in t["rows"] if r["encoding"] in J1 and r["status"] != "final"}
    if pending:
        pytest.fail(f"PENDING: rows not final: {pending}", pytrace=False)
    assert n_final == 3 and [r["status"].split(":")[0] for r in t["rows"]] == ["final", "final", "final", "not applicable", "not applicable"]
    check_picks(root, t)
    check_half_and_growth(root, t)
    check_sources(root, t)
    check_caveats(root, t)
    commits = {d["provenance"]["git_commit"] for d in (t, tr, rp)}
    assert len(commits) == 1 and all(d["provenance"].get("git_dirty") is False for d in (t, tr, rp)), "the three files must come from one clean commit"
    assert U.is_ancestor(root, commits.pop())
    assert all(c["numbers"] is not None for c in t["caveats"])
    assert sum(len(r["pairs"]) for r in rp["records"].values()) == 60


# ---------------------------------------------------------------------------------------------------- F1
def test_M18_F1_figures(root):
    for name in ("growth.pdf", "tradeoff.pdf", "truncation.pdf"):
        b = U.out_path(root, name).read_bytes()
        assert b[:5] == b"%PDF-" and len(b) >= 2000, name


# ---------------------------------------------------------------------------------------------------- D1
def _between(text, name):
    b, e = f"<!-- m18:begin {name} -->", f"<!-- m18:end {name} -->"
    assert text.count(b) == 1 and text.count(e) == 1 and text.index(b) < text.index(e), f"markers of block {name!r}"
    return text.index(b), text[text.index(b) + len(b):text.index(e)]


def check_report(root, text, blocks, t):
    assert text.lstrip().startswith("# Report 15")
    pos = []
    for h in HEADINGS:
        m = re.findall(h, text, flags=re.M)
        assert len(m) == 1, h
        pos.append(re.search(h, text, flags=re.M).start())
    assert pos == sorted(pos)
    assert re.search(r"^## Terms", text, flags=re.M), "a section that defines every jargon word once"
    for name in BLOCKS:
        at, body = _between(text, name)
        assert body.strip() == blocks[name].strip(), f"block {name!r} differs from j1_report.render(): run scripts/m18_results.py --embed"
        if name == "caveats":
            assert at > pos[3], "the caveats belong to section 4"
        else:
            assert pos[2] < at < pos[3], f"{name} belongs to section 3"
    for word in (f"{OUT_DIR}/gate-table.json", f"{OUT_DIR}/truncation.json", f"{OUT_DIR}/robust-pairs.json", "scripts/m18_results.py", "report-11-cross-encoding-comparison.md",
                 t["provenance"]["git_commit"], "prompts/506", "growth.pdf", "tradeoff.pdf", "truncation.pdf"):
        assert word in text, word
    outside = text
    for name in BLOCKS:
        outside = outside.replace(_between(text, name)[1], "")
    assert not re.search(r"TODO|TBD|PLACEHOLDER|PENDING|XXX", outside)


def test_M18_D1_report_document(root):
    f = root / U.REPORT
    if not f.exists():
        pytest.fail(f"PENDING: {U.REPORT} not written yet (prompts/506 step 18.6)", pytrace=False)
    t = load_out(root, "gate-table.json")
    assert all(r["status"] == "final" for r in t["rows"] if r["encoding"] in J1), "the report is written from final rows only"
    check_report(root, f.read_text(), U.R().render(root=root), t)


# ---------------------------------------------------------------------------------------------------- H1
def _same(a, b) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= 1e-12 * max(1.0, abs(b))
    return a == b


def check_html_data(root, data, t, tr):
    """`html_data` against the files (not against itself)."""
    assert data["schema"] == "j1-html-1" and data["git_commit"] == t["provenance"]["git_commit"] and data["headline_rule"] == U.HEADLINE_RULE
    assert data["states"] == {"half": 433, "one": 65250}
    assert [r["encoding"] for r in data["rows"]] == [e for e, *_ in U.ROWS]
    half = {r["encoding"]: r for r in load(root, U.HALF_TABLE)["rows"]}
    for row, (enc, henc, block, label) in zip(data["rows"], U.ROWS):
        assert (row["label"], row["block"]) == (label, block)
        assert row["half"] == {"encoding": henc, "general_cx": half[henc]["general"]["cx"], "headline_cx": half[henc]["headline"]["cx"],
                               "headline_t_avg": half[henc]["headline"]["t_mean"]}, enc
        if enc not in J1:
            assert row["j1"] is None and row["status"].startswith("not applicable: ")
            continue
        g, c = load(root, U.GENERAL[enc]), load(root, COMPRESSED[enc])
        h = c["headline"]
        j = row["j1"]
        assert row["status"] == "final" and j["general_cx"] == g["metrics"]["logical"]["cx"] and j["general_t_avg"] == g["metrics"]["t_bar"]["mean"]
        assert (j["entry"], j["headline_cx"], j["headline_t_avg"]) == (h["id"], h["robust_key"][0], h.get("t_bar", h.get("t_mean")))
        tr_row = next(r for r in t["rows"] if r["encoding"] == enc)
        assert (j["qubits_active"], j["core_cx"], j["wrap_cx"], j["seed_cx"]) == (tr_row["headline"]["qubits_active"], tr_row["headline"]["core_cx"],
                                                                                tr_row["headline"]["wrap_cx"], tr_row["seed"]["cx"])
        _, tfirst, _ = U.picks(U.ranked(root, enc))
        assert j["t_first"]["entry"] == tfirst["entry"] and j["t_first"]["cx"] == tfirst["cx"] and abs(j["t_first"]["t_bar"] - tfirst["t_bar"]) <= 1e-9
        assert j["robust_pairs_ok"] == load_out(root, "robust-pairs.json")["records"][enc]["n_ok"]
        assert j["total_error_max"] == tr_row["headline"]["total_error_max"]
    assert data["split_error_by_beta"] == tr["split_error_by_beta"]
    assert data["closed_e0_error"] == {k: {"half": v["error_e0"]["0.5"], "one": v["error_e0"]["1.0"]} for k, v in tr["closed"].items()}


def test_M18_H1_explainer_page(root):
    text = (root / U.HTML).read_text()
    found = HTML_BLOCK.findall(text)
    if not found:
        pytest.fail(f"PENDING: {U.HTML} has no m18-data block yet (prompts/506 step 18.7)", pytrace=False)
    assert len(found) == 1
    t, tr = load_out(root, "gate-table.json"), load_out(root, "truncation.json")
    data = json.loads(found[0].replace("<\\/", "</"))
    check_html_data(root, data, t, tr)
    assert _same(data, U.R().html_data(root=root)), "the data block differs from j1_report.html_data(): run scripts/m18_results.py --html"
    assert re.search(r"""getElementById\(\s*['"]m18-data['"]\s*\)""", text), "the page must draw its j_max = 1 numbers from the data block"
    assert re.search(r"""id=['"]jmax1['"]""", text), "section anchor"
    assert not any(s in text for s in STALE_HTML), "placeholders of the 2026-12-02 version are still on the page"
    assert "report-15-jmax1-cross-encoding.md" in text
