"""M18-V1, P1, T1..T3, S1, C1, R1 — the three result files the cross-encoding report at j_max = 1 is made from, and the Markdown
blocks rendered from them (prompts/506 §4, steps 18.2-18.5; docs/METHODS.md §14.15).  Written by
`tools/run-capped python scripts/m18_results.py` through `su2plaq.crosscheck.j1_report`:

    results/j1/crosscheck/robust-pairs.json   the three headlines at the 20 locked angle pairs, judged by their own evaluators   (V1)
    results/j1/crosscheck/truncation.json     counts, embedding, levels and closed sector at j_max = 1/2 and 1                    (P1)
    results/j1/crosscheck/gate-table.json     one row per encoding, the picks, the sources and the caveats                       (T1-T3, S1, C1)
    results/j1/crosscheck/tables.md           the five rendered blocks                                                           (R1)

Rule of this file: a number of the report is correct when it equals the number in the committed source file it names (integers and
copied floats exactly; derived ratios to 1e-12 relative; averaged T counts to 1e-9) and that file is what the repository holds
(sha256) at a commit that is an ancestor of HEAD.  Every test fails with `PENDING` until the files exist.  Not slow: about 30 s
single process (T1 rebuilds the three headline circuits: 17 s), peak 0.3 GB."""
from __future__ import annotations

import json
import re

import numpy as np

from tests.acceptance._api import api
from tests.acceptance.m12 import _ref as ref12
from tests.acceptance.m18 import _util as U
from tests.acceptance.m18._util import ALG, BLOCKS, CAVEATS, COMPRESSED, DIRECT, GENERAL, HALF_TABLE, J1, OUT_DIR, ROBUST, ROWS, TOL, close, load, load_out


def _row(t, enc):
    return next(r for r in t["rows"] if r["encoding"] == enc)


def _verifications(h) -> list:
    v = h["verification"]
    return v if isinstance(v, list) else [v, *v["alternates"]]


def _prov_ok(d):
    p = d["provenance"]
    assert isinstance(p["git_commit"], str) and len(p["git_commit"]) >= 7 and "m18_results.py" in p["command"]


# ---------------------------------------------------------------------------------------------------- V1
def check_robust_pairs(root, d, from_file=True):
    """-> True if the record is complete (three headlines x 20 pairs).  `from_file=False`: a record recomputed in memory (M18-V3), which
    carries no command line."""
    assert d["schema"] == "j1-robust-pairs-1" and d["n_pairs"] == 20 and d["tol_err"] == TOL
    pairs = U.angle_set()
    prod = [tuple(p) for p in api("su2plaq.compress.robust:ANGLE_SET")]
    assert len(prod) == 20 and max(abs(a - b) for p, q in zip(pairs, prod) for a, b in zip(p, q)) <= 1e-15
    assert set(d["records"]) <= set(J1)
    for enc, r in d["records"].items():
        comp = load(root, COMPRESSED[enc])["headline"]
        assert r["entry"] == comp["id"] and r["program_sha256"] == comp["program_sha256"] == U.sha(root / comp["program_path"]), enc
        seen = [p["index"] for p in r["pairs"]]
        assert seen == sorted(set(seen)) and set(seen) <= set(range(20)), enc
        for p in r["pairs"]:
            a, b = pairs[p["index"]]
            assert abs(p["alpha"] - a) <= 1e-15 and abs(p["beta"] - b) <= 1e-15, (enc, p["index"])
            if p["ok"]:
                assert p["reason"] == "ok" and p["certified"] is True and p["method"] == U.METHOD[enc] and p["n_inputs"] == U.N_INPUTS[enc], (enc, p)
                assert 0.0 <= p["total_error"] <= TOL and 0.0 <= p["gauss_residual"] <= TOL, (enc, p)
            else:
                # "declined" means the simulator ran out of its amplitude budget -- any other refusal is a failure of the circuit.
                # The support of the simulated state depends on beta only (alpha enters through diagonal phases), and every loop
                # verified its headline at beta = 1.0 (third locked pair), so a decline at beta <= 1.0 contradicts the archive.
                assert p["reason"] in U.DECLINED and p["total_error"] is None and p["beta"] > 1.0, (enc, p)
        oks = [p for p in r["pairs"] if p["ok"]]
        assert r["n_ok"] == len(oks) and r["declined"] == [p["index"] for p in r["pairs"] if not p["ok"]]
        assert (r["max_total_error"] is None and not oks) or r["max_total_error"] == max(p["total_error"] for p in oks)
    full = set(d["records"]) == set(J1) and all(len(r["pairs"]) == 20 for r in d["records"].values())
    assert d["complete"] is full
    if from_file:
        _prov_ok(d)
    return full


def test_M18_V1_robust_pairs_file(root):
    assert check_robust_pairs(root, load_out(root, "robust-pairs.json")), "robust-pairs.json must hold all three headlines at all 20 pairs"


# ---------------------------------------------------------------------------------------------------- P1
def check_truncation(root, d):
    tr = U.T()
    assert d["schema"] == "j1-truncation-1" and d["g2"] == list(U.G2S)
    assert d["counts"]["0.5"] == ref12.COUNTS_HALF and d["counts"]["1.0"] == ref12.COUNTS_J1         # the locked counts of M12
    e, e2 = d["embedding"], tr.embedding(0.5, 1.0)
    assert (e["n_small"], e["n_big"], e["n_phys_small"], e["n_phys_big"], e["physical_subset"]) == (47, 650, 433, 65250, True)
    assert 0.0 <= e["residual"] <= ALG and abs(e["leak"] - e2["leak"]) <= TOL and e["leak"] > 0.5
    for g2 in U.G2S:
        lv, cl = d["levels"][str(g2)], d["closed"][str(g2)]
        assert (lv["n_half"], lv["n_one"]) == (433, 65250)
        lh = np.asarray(tr.physical_levels(0.5, g2))
        assert max(abs(lv["e0_half"] - lh[0]), abs(lv["gap_half"] - (lh[1] - lh[0])), abs(lv["top_half"] - lh[-1])) <= TOL
        assert abs(lv["sum_half"] - lh.sum()) <= 1e-8 * (1.0 + abs(lh.sum()))
        assert abs(lv["e0_one"] - np.linalg.eigvalsh(U.closed_matrix(1.0, g2))[0]) <= TOL
        assert abs(lv["sum_one"] - 0.5 * g2 * U.electric_sum(1.0)[1]) <= 1e-8 * (1.0 + abs(lv["sum_one"]))
        assert lv["interlace_low_min"] >= -TOL and lv["interlace_up_min"] >= -TOL and lv["max_downshift"] >= lv["interlace_low_min"]
        assert lv["gap_half"] > 0 and lv["gap_one"] > 0 and lv["top_one"] > lv["top_half"]
        ex0, ex1 = U.mathieu_level(g2, 0), U.mathieu_level(g2, 1)
        assert abs(cl["exact_e0"] - ex0) <= TOL and abs(cl["exact_gap"] - (ex1 - ex0)) <= TOL
        assert set(cl["e0"]) == set(cl["gap"]) == set(cl["error_e0"]) == set(cl["error_gap"]) == {"0.5", "1.0", "1.5", "2.0", "3.0"}
        for k in cl["e0"]:
            ev = np.linalg.eigvalsh(U.closed_matrix(float(k), g2))
            assert abs(cl["e0"][k] - ev[0]) <= TOL and abs(cl["gap"][k] - (ev[1] - ev[0])) <= TOL, (g2, k)
            assert abs(cl["error_e0"][k] - (cl["e0"][k] - cl["exact_e0"])) <= ALG and abs(cl["error_gap"][k] - (cl["gap"][k] - cl["exact_gap"])) <= ALG
        assert cl["error_e0"]["0.5"] > cl["error_e0"]["1.0"] > cl["error_e0"]["1.5"] > 0.0
        assert abs(lv["e0_half"] - cl["e0"]["0.5"]) <= TOL and abs(lv["e0_one"] - cl["e0"]["1.0"]) <= TOL
    l1 = np.asarray(tr.physical_levels(1.0, 1.0))                                                    # one coupling recomputed in full
    lv = d["levels"]["1.0"]
    assert max(abs(lv["e0_one"] - l1[0]), abs(lv["gap_one"] - (l1[1] - l1[0])), abs(lv["top_one"] - l1[-1])) <= TOL
    lh = np.asarray(tr.physical_levels(0.5, 1.0))
    assert abs(lv["interlace_low_min"] - (lh - l1[:433]).min()) <= TOL and abs(lv["interlace_up_min"] - (l1[65250 - 433:] - lh).min()) <= TOL
    assert abs(lv["max_downshift"] - (lh - l1[:433]).max()) <= TOL
    step = load(root, GENERAL["spinnet_j1"])
    assert d["split_error_source"] == GENERAL["spinnet_j1"] and d["split_error_by_beta"] == step["extra"]["split_error_by_beta"]
    assert 0.67 <= d["split_error_by_beta"]["0.61"] <= 0.68                                          # the band of M13-G1
    assert abs(d["split_error_by_beta"]["0.61"] - api("su2plaq.j1.compress.loop:split_error")(0.61)) <= TOL
    _prov_ok(d)


def test_M18_P1_truncation_file(root):
    check_truncation(root, load_out(root, "truncation.json"))


# ---------------------------------------------------------------------------------------------------- T1
def check_gate_table(root, t, rebuild=True):
    """Every cell of the j_max = 1 rows against the committed result files.  -> number of rows with status "final"."""
    assert t["schema"] == "j1-gate-table-1" and t["headline_rule"] == U.HEADLINE_RULE and isinstance(t["unit"], str) and t["unit"]
    assert [(r["encoding"], r["block"], r["label"]) for r in t["rows"]] == [(e, b, lab) for e, _, b, lab in ROWS]
    n_final = 0
    sn_head = load(root, COMPRESSED["spinnet_j1"])["headline"]
    for enc in J1:
        r = _row(t, enc)
        assert r["model"] == "Kogut-Susskind, j_max = 1" and r["n_physical_states"] == ref12.COUNTS_J1["dim"] == 65250
        assert r["status"] == "final" or r["status"].startswith("pending: "), enc
        n_final += r["status"] == "final"
        # general circuit
        d = load(root, GENERAL[enc])
        m, v, g = d["metrics"], d["verification"], r["general"]
        lg = m["logical"]
        assert (g["qubits"], g["ancilla"], g["cx"], g["n_rot"], g["t_fixed"]) == (lg["qubits"], lg["ancilla"], lg["cx"], lg["n_rot"], lg["t_fixed"]), enc
        assert g["data_qubits"] == lg["qubits"] - lg["ancilla"] == U.DATA_QUBITS[enc]
        assert g["t_1e6"] == m["t_1e-6"]["t_total"] and g["t_bar"] == m["t_bar"]["mean"] and g["t_bar_sem"] == m["t_bar"]["sem"]
        assert abs(g["t_bar"] - sum(m["t_bar"]["values"]) / 20) <= 1e-9 and len(m["t_bar"]["values"]) == 20
        assert (g["method"], g["n_inputs"], g["total_error"]) == (v["method"], v["n_inputs"], v["total_error"]) and v["ok"] and v["certified"]
        assert 0.0 <= g["total_error"] <= TOL and abs(g["synthesis_bound"] - lg["n_rot"] * 1e-6) <= 1e-15
        assert g["split_error_nominal"] == d["extra"]["split_error_nominal"] and g["source"] == GENERAL[enc]
        w = U.WRAPPER[enc]
        assert g["wrapper"] == w and g["wrapper_cx"] == (d["extra"][w]["cx"] if w else None)
        if w:                                                                                        # general = spin-network step between two basis changes
            assert g["cx"] == _row(t, "spinnet_j1")["general"]["cx"] + 2 * g["wrapper_cx"], enc
        # headline
        c = load(root, COMPRESSED[enc])
        h, hd = c["headline"], r["headline"]
        mm = h.get("metrics") or {"cx": h["cx"], "qubits": h["qubits"], "n_rot": h["n_rot"], "t_fixed": h["t_fixed"], "t_eps": h["t_nominal"]}
        assert (hd["entry"], hd["family"], hd["round"]) == (h["id"], h["family"], h["round"]), enc
        assert (hd["cx"], hd["qubits"], hd["n_rot"], hd["t_fixed"], hd["t_nominal"]) == (mm["cx"], mm["qubits"], mm["n_rot"], mm["t_fixed"], mm["t_eps"]), enc
        key = list(h["robust_key"])
        assert hd["robust_key"] == key and key[0] == hd["cx"] and key[4] == hd["qubits"] and key[2] == 0
        assert key[1] == sum(h["t_eps_per_pair"]) and len(h["t_eps_per_pair"]) == 20 and abs(hd["t_bar"] - key[1] / 20) <= 1e-9
        assert hd["t_bar"] == h.get("t_bar", h.get("t_mean")) and hd["t_bar_sem"] == h.get("t_bar_sem", h.get("t_mean_sem"))
        assert hd["program_path"] == h["program_path"] and hd["program_sha256"] == h["program_sha256"] == U.sha(root / h["program_path"])
        ver = _verifications(h)
        assert [(x["alpha"], x["beta"]) for x in ver] == list(U.NOMINAL_PAIRS) and [tuple(p) for p in hd["verified_pairs"]] == list(U.NOMINAL_PAIRS)
        assert all(x["ok"] and x["certified"] and x["method"] == U.METHOD[enc] and x["n_inputs"] == U.N_INPUTS[enc] for x in ver), enc
        assert (hd["method"], hd["n_inputs"]) == (U.METHOD[enc], U.N_INPUTS[enc])
        assert hd["total_error_max"] == max(x["total_error"] for x in ver) <= TOL
        assert hd["gauss_residual_max"] == max(x["gauss_residual"] for x in ver) <= TOL
        entry = load(root, f"compress/archive/{enc}/entries/{h['id']}.json")                         # the archive entry the headline is
        assert entry["valid"] and entry["program_sha256"] == h["program_sha256"] and entry["lean"]["status"] == "n_a" == hd["lean"]
        assert hd["outer_bits_read"] == 0 == entry["verdict_nominal"]["outer_bits_read"]
        assert hd["angle_rule"] == h.get("angle_rule", "linear") and hd["n_const"] == h.get("n_const", 0)
        assert abs(hd["synthesis_bound"] - hd["n_rot"] * 1e-6) <= 1e-15 and hd["stop"] == {k: c["stop"][k] for k in ("reason", "sessions", "rounds")}
        if enc == "spinnet_j1":
            assert hd["core_entry"] is None and hd["core_cx"] == hd["cx"] and hd["wrap_cx"] == 0
            s = next(x for x in c["table"] if x["label"] == "general+polish")
            assert (r["seed"]["entry"], r["seed"]["cx"], r["seed"]["t_bar"], r["seed"]["qubits"]) == (s["id"], s["cx"], s["t_bar"], s["qubits"])
        else:                                                                                        # one core for both wraps: the M13 headline
            assert hd["core_entry"] == c["core"]["entry_id"] == sn_head["id"] and c["core"]["program_sha256"] == sn_head["program_sha256"]
            assert hd["core_cx"] == c["summary"]["core_cx"] == sn_head["cx"] and hd["wrap_cx"] == c["summary"]["overhead_cx"] == hd["cx"] - hd["core_cx"]
            s = c["seed"]
            assert (r["seed"]["entry"], r["seed"]["cx"], r["seed"]["t_bar"], r["seed"]["qubits"]) == (s["id"], s["cx"], s["t_mean"], s["qubits"])
        assert hd["source"] == COMPRESSED[enc] and 0 < hd["qubits_active"] <= hd["qubits"]
        if rebuild:                                                                                  # qubits a gate acts on, recounted on the rebuilt circuit
            qc = U.R().headline_circuit(enc, root=root)[0]
            assert qc.num_qubits == hd["qubits"]
            touched = {qc.find_bit(q).index for inst in qc.data for q in inst.qubits}
            assert hd["qubits_active"] == len(touched), enc
            idle_outer = sum(reg.size for reg in qc.qregs if reg.name == "o" and not ({qc.find_bit(q).index for q in reg} & touched))
            assert hd["qubits"] - hd["qubits_active"] == idle_outer, enc                             # the only idle wires are an unread outer register
        # reductions
        red = r["reduction"]
        assert close(red["cx"], 1.0 - hd["cx"] / g["cx"]) and close(red["t_bar"], 1.0 - hd["t_bar"] / g["t_bar"])
        assert close(red["cx"], c["reduction"]["cx_vs_general"]) and close(red["t_bar"], c["reduction"]["t_bar_vs_general"])
        assert c["general"]["cx"] == g["cx"] if "general" in c else True
        # verification summary
        vr = r["verification"]
        assert vr["general"] == {"method": g["method"], "n_inputs": g["n_inputs"], "total_error": g["total_error"]}
        assert [(x["alpha"], x["beta"], x["total_error"]) for x in vr["headline"]] == [(x["alpha"], x["beta"], x["total_error"]) for x in ver]
        if enc == "kslink_j1":
            for which in ("general", "headline"):
                res = load(root, DIRECT[which])["result"]
                assert vr["direct"][which] == {k: res[k] for k in ("n_inputs", "error", "leak", "dropped_quadrature")}
        else:
            assert "direct" not in vr
        rp = vr["robust_pairs"]
        if r["status"] == "final":
            rec = load_out(root, "robust-pairs.json")["records"][enc]
            assert rp == {k: rec[k] for k in ("n_ok", "declined", "max_total_error")}
    for enc in ("rishon", "fuzzy"):
        r = _row(t, enc)
        assert r["status"].startswith("not applicable: ") and r["n_physical_states"] is None
        assert all(r[k] is None for k in ("general", "headline", "seed", "t_first", "pareto", "reduction", "verification", "growth")), enc
    x = t["external"]["spinnet_j1"]
    l3 = next(y for y in load(root, COMPRESSED["spinnet_j1"])["table"] if y["label"] == "qiskit_l3")
    assert x == {k: l3[k] for k in ("label", "cx", "t_fixed", "n_rot", "t_nominal", "t_nominal_kind", "total_error", "archived")} and x["archived"] is False
    _prov_ok(t)
    return n_final


def test_M18_T1_gate_table_cells(root):
    check_gate_table(root, load_out(root, "gate-table.json"))


# ---------------------------------------------------------------------------------------------------- T2
def check_picks(root, t):
    for enc in J1:
        r = _row(t, enc)
        head, tfirst, front = U.picks(U.ranked(root, enc))
        assert r["headline"]["entry"] == head["entry"] and tuple(r["headline"]["robust_key"]) == head["key"], enc
        tf = r["t_first"]
        assert (tf["entry"], tf["cx"], tf["n_rot"], tf["t_fixed"], tf["qubits"]) == (tfirst["entry"], tfirst["cx"], tfirst["n_rot"], tfirst["t_fixed"], tfirst["qubits"]), enc
        assert abs(tf["t_bar"] - tfirst["t_bar"]) <= 1e-9 and tf["is_headline"] is (tfirst["entry"] == head["entry"])
        assert [(p["entry"], p["cx"]) for p in r["pareto"]] == [(p["entry"], p["cx"]) for p in front], enc
        assert all(abs(p["t_bar"] - q["t_bar"]) <= 1e-9 and p["is_headline"] is (p["entry"] == head["entry"]) for p, q in zip(r["pareto"], front))
        assert r["pareto"][0]["entry"] == head["entry"]                                              # smallest CX on the front = the CX-first headline
        assert abs(r["pareto"][-1]["t_bar"] - tf["t_bar"]) <= 1e-9                                   # smallest T on the front = the T-first pick
        assert tf["t_bar"] <= r["headline"]["t_bar"] + 1e-9 and tf["cx"] >= r["headline"]["cx"]
    ks = _row(t, "kslink_j1")                                                                        # the open decision (prompts/506 §10 Q1): both rows are in the table
    assert ks["t_first"]["is_headline"] is False and ks["t_first"]["cx"] > ks["headline"]["cx"] and ks["t_first"]["t_bar"] < ks["headline"]["t_bar"]


def test_M18_T2_picks_and_pareto(root):
    check_picks(root, load_out(root, "gate-table.json"))


# ---------------------------------------------------------------------------------------------------- T3
def check_half_and_growth(root, t):
    half = {r["encoding"]: r for r in load(root, HALF_TABLE)["rows"]}
    for enc, henc, block, _ in ROWS:
        r, src = _row(t, enc), half[henc]
        h = r["half"]
        assert (h["encoding"], h["model"], h["n_physical_states"], h["source"]) == (henc, src["model"], src["n_physical_states"], HALF_TABLE), enc
        assert src["block"] == block and src["status"] == "final"
        assert h["general"] == {k: src["general"][k] for k in ("qubits", "cx", "n_rot", "t_fixed", "t_1e6")}, enc
        assert h["headline"] == {k: src["headline"].get(k) for k in ("entry", "qubits", "cx", "t_nominal", "t_mean", "lean")}, enc
        assert h["t_first"] == {k: src["t_first"].get(k) for k in ("entry", "cx", "t_mean")}, enc
        if enc == "rishon":
            assert h["headline_with_det"] == {k: src["headline_with_det"][k] for k in ("cx", "t_nominal")}
        if enc in J1:
            g = r["growth"]
            assert h["n_physical_states"] == ref12.COUNTS_HALF["dim"] == 433
            assert close(g["states"], 65250 / 433) and close(g["cx_general"], r["general"]["cx"] / h["general"]["cx"])
            assert close(g["t_general"], r["general"]["t_1e6"] / h["general"]["t_1e6"])
            assert close(g["cx_headline"], r["headline"]["cx"] / h["headline"]["cx"]) and close(g["t_bar_headline"], r["headline"]["t_bar"] / h["headline"]["t_mean"])
            assert set(g) == {"states", "cx_general", "t_general", "cx_headline", "t_bar_headline"}
        else:
            assert r["growth"] is None


def test_M18_T3_half_rows_and_growth(root):
    check_half_and_growth(root, load_out(root, "gate-table.json"))


# ---------------------------------------------------------------------------------------------------- S1
def check_sources(root, t):
    """Every file the table quotes: same bytes as in the repository now, tracked by git, stamped with a clean commit that (after the
    commit map of the history rewrite of 2026-12-02) is an ancestor of HEAD."""
    cmap = U.commit_map(root)
    by = {s["path"]: s for s in t["sources"]}
    assert len(by) == len(t["sources"]) and set(U.SOURCE_FILES) <= set(by) and set(by) <= set(U.SOURCE_FILES) | set(U.OWN_FILES)
    for rel, s in by.items():
        f = root / rel
        assert f.exists() and U.sha(f) == s["sha256"], f"{rel} changed after the table was written: re-run scripts/m18_results.py"
        prov = json.loads(f.read_text()).get("provenance") or {}
        assert (s["recorded_commit"], s["recorded_dirty"], s["command"]) == (prov.get("git_commit"), prov.get("git_dirty"), prov.get("command")), rel
        if s["recorded_commit"] is None:
            assert s["resolved_commit"] is None and rel in U.ROBUST.values(), rel                    # the robust files carry hashes, no commit
        else:
            assert s["resolved_commit"] == cmap.get(s["recorded_commit"], s["recorded_commit"]), rel
            assert U.is_ancestor(root, s["resolved_commit"]), f"{rel}: {s['resolved_commit']} is not an ancestor of HEAD"
        if rel in U.SOURCE_FILES:
            assert s["recorded_dirty"] in (False, None), f"{rel} was written from a tree with uncommitted changes"   # own files: M18-G1
            assert U.git(root, "ls-files", "--error-unmatch", rel) is not None, f"{rel} is not tracked"
            last = U.git(root, "log", "-1", "--format=%H", "--", rel)
            assert last and s["file_commit"] and U.same_commit(root, s["file_commit"], last), rel
        else:
            assert s["recorded_commit"] == t["provenance"]["git_commit"], rel                        # written by the same run as the table
    for enc in J1:                                                                                   # the robust files belong to the archives the result files describe
        rob, comp = load(root, ROBUST[enc]), load(root, COMPRESSED[enc])
        assert rob["evaluator_sha256"] == comp["evaluator_sha256"] and rob["angle_set"]["sha256"] == comp["angle_set_sha256"], enc
    remapped = sorted(s["path"] for s in by.values() if s["recorded_commit"] != s["resolved_commit"])
    return remapped


def test_M18_S1_sources_are_traceable(root):
    check_sources(root, load_out(root, "gate-table.json"))


# ---------------------------------------------------------------------------------------------------- C1
def _lineage(root, enc, entry):
    chain = []
    while entry is not None:
        chain.append(entry)
        entry = load(root, f"compress/archive/{enc}/entries/{entry}.json").get("parent")
    return chain


def check_caveats(root, t, final=True):
    cav = {c["id"]: c for c in t["caveats"]}
    assert tuple(c["id"] for c in t["caveats"]) == CAVEATS
    for c in t["caveats"]:
        assert isinstance(c["sources"], list) and c["sources"] and all(isinstance(s, str) and s for s in c["sources"]), c["id"]
        for s in c["sources"]:
            rel = s.split(" ")[0].split("::")[0]
            assert (root / rel).exists() or (not final and rel.startswith((OUT_DIR, "tests/acceptance/m18"))), (c["id"], rel)
    row = {e: _row(t, e) for e in J1}
    sn, ls, ks = row["spinnet_j1"], row["lsh_j1"], row["kslink_j1"]
    step = load(root, GENERAL["spinnet_j1"])
    n = cav["C01-class-product"]["numbers"]
    assert n["split_error_by_beta"] == step["extra"]["split_error_by_beta"] and n["n_classes"] == 16 == len(ref12.CLASS_ORDER)
    n = cav["C02-shared-core"]["numbers"]
    assert n["core_entry"] == sn["headline"]["entry"] and n["core_cx"] == sn["headline"]["cx"] and n["same_core"] is True
    assert n["wrap_cx"] == {"lsh_j1": ls["headline"]["wrap_cx"], "kslink_j1": ks["headline"]["wrap_cx"]}
    assert n["general_wrapper_cx"] == {"lsh_j1": ls["general"]["wrapper_cx"], "kslink_j1": ks["general"]["wrapper_cx"]}
    assert all(close(n["general_wrapper_share"][e], 2 * row[e]["general"]["wrapper_cx"] / row[e]["general"]["cx"]) for e in ("lsh_j1", "kslink_j1"))
    n = cav["C03-simulator-limit"]["numbers"]
    if final or n is not None:
        rp = load_out(root, "robust-pairs.json")
        assert n["support_cap"] == api("su2plaq.j1.compress.spec:default_spec")("spinnet_j1", "step").support_cap and n["n_pairs"] == 20
        assert n["n_ok"] == {e: rp["records"][e]["n_ok"] for e in J1} and n["max_total_error"] == {e: rp["records"][e]["max_total_error"] for e in J1}
        assert n["declined"] == {e: [[p["index"], p["alpha"], p["beta"], p["reason"]] for p in rp["records"][e]["pairs"] if not p["ok"]] for e in J1}
        assert n["largest_beta_accepted"] == max(p["beta"] for e in J1 for p in rp["records"][e]["pairs"] if p["ok"])
    lsh_ver = _verifications(load(root, COMPRESSED["lsh_j1"])["headline"])
    n = cav["C04-lsh-masks"]["numbers"]
    assert n == {"block_error_max": max(x["block_error"] for x in lsh_ver), "n_inputs": 650}
    kstep, kc = load(root, GENERAL["kslink_j1"]), load(root, COMPRESSED["kslink_j1"])
    kver = _verifications(kc["headline"])
    n = cav["C05-gauss"]["numbers"]
    gb, te = kstep["verification"]["gauss_bound"], kstep["verification"]["total_error"]
    assert n["factor"] == 4.0 and n["general_bound"] == gb and abs(gb - 4.0 * te) <= 1e-20 and n["tol_gauss"] == kstep["verification"]["tolerances"]["tol_gauss"]
    assert n["general_bound_above_tol"] is (gb > n["tol_gauss"])
    assert n["headline_bound_max"] == max(x["gauss_residual"] for x in kver) <= TOL and all(abs(x["gauss_residual"] - 4.0 * x["total_error"]) <= 1e-20 for x in kver)
    assert n["headline_leak"] == max(x["leak_amplitude"] for x in kver)
    n = cav["C06-tbar-above-seed"]["numbers"]
    rob = load(root, ROBUST["kslink_j1"])["entries"]
    seed, kh = kc["seed"], ks["headline"]
    assert n["headline"] == {"entry": kh["entry"], "cx": kh["cx"], "t_bar": kh["t_bar"], "t_fixed": kh["t_fixed"], "n_rot": kh["n_rot"]}
    assert n["seed"] == {"entry": seed["id"], "cx": seed["cx"], "t_bar": seed["t_mean"], "t_fixed": rob[seed["id"]]["t_fixed"], "n_rot": rob[seed["id"]]["n_rot"]}
    assert close(n["t_bar_headline_over_seed"], kh["t_bar"] / seed["t_mean"] - 1.0)
    rot = n["rotations"]
    assert rot["linear"] == sn["headline"]["n_rot"] and rot["constant_synthesised"] == kh["n_rot"] - rot["linear"] >= 0
    assert rot["constant_exact"] == kh["n_const"] - rot["constant_synthesised"] >= 0
    gates = load(root, f"compress/archive/kslink_j1/entries/{kh['entry']}.json")["metrics_raw"]["gates"]
    assert gates.get("rz", 0) + gates.get("p", 0) == kh["n_rot"] + rot["constant_exact"]            # parameters = synthesised rotations + exact constants
    _, tfirst, _ = U.picks(U.ranked(root, "kslink_j1"))
    a = n["t_lean"]
    assert (a["entry"], a["cx"], a["n_rot"]) == (tfirst["entry"], tfirst["cx"], tfirst["n_rot"]) and abs(a["t_bar"] - tfirst["t_bar"]) <= 1e-9
    assert close(a["t_bar_vs_seed"], a["t_bar"] / seed["t_mean"] - 1.0) and close(a["t_bar_vs_headline"], a["t_bar"] / kh["t_bar"] - 1.0)
    assert close(a["cx_vs_headline"], a["cx"] / kh["cx"] - 1.0)
    n = cav["C07-direct-check"]["numbers"]
    dg, dh = load(root, DIRECT["general"]), load(root, DIRECT["headline"])
    assert n["headline"] == {**{k: dh["result"][k] for k in ("n_inputs", "error", "error_schur", "leak", "dropped_quadrature")}, "certificate": dh["certificate"]}
    cert_g = dg["result"]["error"] + dg["result"]["leak"] + dg["result"]["dropped_quadrature"] <= dg["checks"]["tol"]
    assert n["general"] == {**{k: dg["result"][k] for k in ("n_inputs", "error", "leak", "dropped_quadrature")}, "certificate": bool(cert_g)}
    assert dh["params"]["headline_id"] == kh["entry"] and dh["params"]["program_sha256"] == kh["program_sha256"] and dh["complete"] and dg["complete"]
    assert n["second_engine_codes"] == 12 and len(n["shared_with_composition"]) == 3
    n = cav["C08-synthesis-bound"]["numbers"]
    assert n["eps"] == 1e-6 and n["simulated"] is False
    assert all(abs(n["general"][e] - row[e]["general"]["n_rot"] * 1e-6) <= 1e-15 and abs(n["headline"][e] - row[e]["headline"]["n_rot"] * 1e-6) <= 1e-15 for e in J1)
    assert all(load(root, COMPRESSED[e])["headline"]["synthesis"]["simulated"] is False for e in J1)
    n = cav["C09-pruning"]["numbers"]
    v0 = kver[0]
    assert close(n["general_share"], step["verification"]["dropped_total"] / step["verification"]["total_error"])
    assert close(n["headline_share"], v0["dropped_total"] / v0["total_error"])
    assert close(n["second_order_term"], v0["extra"]["dropped_pre"] * (v0["extra"]["core_error"] + v0["extra"]["dropped_post"]), 1e-9) and n["second_order_term"] < 1e-20
    n = cav["C10-qubit-counts"]["numbers"]
    assert n["qubits"] == {e: row[e]["headline"]["qubits"] for e in J1} and n["qubits_active"] == {e: row[e]["headline"]["qubits_active"] for e in J1}
    assert n["idle"] == {e: n["qubits"][e] - n["qubits_active"][e] for e in J1}
    n = cav["C11-provenance"]["numbers"]
    cmap = U.commit_map(root)
    exp = []
    for s in t["sources"]:
        rec = (json.loads((root / s["path"]).read_text()).get("provenance") or {}).get("git_commit")
        if rec is not None and cmap.get(rec, rec) != rec:
            exp.append([s["path"], rec, cmap[rec]])
    assert n["remapped"] == exp
    dirty = {e: sum(1 for f in sorted((root / "results" / "compress" / e).glob("round-[0-9][0-9][0-9].json"))
                    if json.loads(f.read_text()).get("provenance", {}).get("git_dirty")) for e in J1}
    assert n["dirty_round_files"] == dirty
    assert n["numpy_recorded"] == sorted({load(root, f[e])["provenance"]["versions"]["numpy"] for f in (GENERAL, COMPRESSED) for e in J1})
    n = cav["C12-no-lean"]["numbers"]
    assert n["lean_j1"] == {e: "n_a" for e in J1} and n["lean_half"] == {row[e]["half"]["encoding"]: row[e]["half"]["headline"]["lean"] for e in J1}
    assert cav["C13-lineage"]["numbers"] == {e: _lineage(root, e, row[e]["headline"]["entry"]) for e in J1}
    assert cav["C14-not-applicable"]["numbers"] == {"rows": ["rishon", "fuzzy"]}
    n = cav["C15-t-first-core"]["numbers"]
    assert n["core_t_first"] == {k: sn["t_first"][k] for k in ("entry", "cx", "t_bar")} and n["wrapped"] is False
    assert n["pinned_core"] == {"entry": sn["headline"]["entry"], "cx": sn["headline"]["cx"], "t_bar": sn["headline"]["t_bar"]}
    assert all(load(root, COMPRESSED[e])["core"]["entry_id"] != n["core_t_first"]["entry"] for e in ("lsh_j1", "kslink_j1"))
    assert cav["C16-best-found"]["numbers"] == {e: row[e]["headline"]["stop"] for e in J1}


def test_M18_C1_caveat_numbers(root):
    check_caveats(root, load_out(root, "gate-table.json"))


# ---------------------------------------------------------------------------------------------------- R1
def _line(block, *needles):
    hits = [ln for ln in block.splitlines() if all(n in ln for n in needles)]
    assert len(hits) == 1, (needles, len(hits))
    return hits[0]


def check_render(root, blocks, t, tr, rp):
    assert tuple(blocks) == BLOCKS and all(isinstance(b, str) and b.strip() for b in blocks.values())
    assert not any(re.search(r"PENDING|pending|TODO|\bnan\b|\bNone\b|\bnull\b", b) for b in blocks.values())
    b1, b2, b3, b4, bc = (blocks[k] for k in BLOCKS)
    for enc, henc, _, label in ROWS:
        r = _row(t, enc)
        h = r["half"]
        ln = _line(b1, f"(`{henc}`) | j_max = 1/2 |")
        for cell in (U.fmt_int(h["n_physical_states"]), U.fmt_int(h["general"]["cx"]), U.fmt_int(h["general"]["t_1e6"]), str(h["headline"]["entry"]),
                     U.fmt_int(h["headline"]["cx"]), U.fmt_t(h["headline"]["t_mean"])):
            assert f" {cell} " in ln, (enc, cell)
        if enc not in J1:
            assert "not applicable" in _line(b1, f"| {label} | j_max = 1 |")
            continue
        g, hd = r["general"], r["headline"]
        ln = _line(b1, f"(`{enc}`) | j_max = 1 |")
        for cell in (U.fmt_int(65250), str(g["qubits"]), U.fmt_int(g["cx"]), str(g["n_rot"]), U.fmt_int(g["t_fixed"]), U.fmt_int(g["t_1e6"]), hd["entry"],
                     f"{hd['qubits']} ({hd['qubits_active']})", U.fmt_int(hd["cx"]), str(hd["n_rot"]), U.fmt_int(hd["t_nominal"]), U.fmt_t(hd["t_bar"]),
                     U.fmt_pct(r["reduction"]["cx"]), U.fmt_pct(r["reduction"]["t_bar"]), r["status"]):
            assert f" {cell} " in ln, (enc, cell)
        gr = r["growth"]
        ln = _line(b1, f"| {label} | x ")
        for cell in (gr["states"], gr["cx_general"], gr["t_general"], gr["cx_headline"], gr["t_bar_headline"]):
            assert f" x {U.fmt_r(cell)} " in ln, (enc, cell)
        ln = _line(b2, f"| {label} |")
        s, tf = r["seed"], r["t_first"]
        for cell in (f"{U.fmt_int(g['cx'])}, {U.fmt_t(g['t_bar'])}", f"{s['entry']}, {U.fmt_int(s['cx'])}, {U.fmt_t(s['t_bar'])}",
                     f"{hd['entry']}, {U.fmt_int(hd['cx'])}, {U.fmt_t(hd['t_bar'])}", f"{tf['entry']}, {U.fmt_int(tf['cx'])}, {U.fmt_t(tf['t_bar'])}",
                     f"{U.fmt_int(hd['core_cx'])} + {U.fmt_int(hd['wrap_cx'])}", *(f"({U.fmt_int(p['cx'])}, {U.fmt_t(p['t_bar'])})" for p in r["pareto"])):
            assert cell in ln, (enc, cell)
        assert ("(= headline)" in ln) is tf["is_headline"]
        ln = _line(b3, f"| {label} | general |")
        assert all(f" {c} " in ln for c in (g["method"], U.fmt_int(g["n_inputs"]), U.fmt_e(g["total_error"]), U.fmt_e(g["synthesis_bound"]))), enc
        ln = _line(b3, f"| {label} | headline {hd['entry']} |")
        rec = rp["records"][enc]
        for cell in (hd["method"], U.fmt_int(hd["n_inputs"]), U.fmt_e(hd["total_error_max"]), U.fmt_e(hd["synthesis_bound"])):
            assert f" {cell} " in ln, (enc, cell)
        assert f" {rec['n_ok']} / {len(rec['declined'])} (largest {U.fmt_e(rec['max_total_error'])}) " in ln, enc
        dl = _line(b3, "Declined pairs")
        assert all(f"pair {i} (" in dl.split(f"{enc}: ")[1].split(";")[0] for i in rec["declined"]) and (rec["declined"] or f"{enc}: none" in dl)
    assert f"`{t['headline_rule']}`" in b2 and U.fmt_int(t["external"]["spinnet_j1"]["cx"]) in b2
    d = _row(t, "kslink_j1")["verification"]["direct"]
    assert all(U.fmt_e(d[w][k]) in b3 for w in ("general", "headline") for k in ("error", "dropped_quadrature"))
    c = tr["counts"]
    assert f"| physical states | {U.fmt_int(c['0.5']['dim'])} | {U.fmt_int(c['1.0']['dim'])} |" in b4
    assert f"{tr['embedding']['leak']:.4f}" in b4
    for g2 in tr["g2"]:
        lv, cl = tr["levels"][str(g2)], tr["closed"][str(g2)]
        ln = _line(b4, f"| {g2} | {lv['e0_half']:.6f} |")
        for cell in (f"{lv['e0_one']:.6f}", f"{cl['exact_e0']:.6f}", U.fmt_e(cl["error_e0"]["0.5"]), U.fmt_e(cl["error_e0"]["1.0"]), f"{cl['exact_gap']:.4f}"):
            assert f" {cell} " in ln, (g2, cell)
    assert all(f"beta = {b}: {float(v):.4f}" in b4 for b, v in tr["split_error_by_beta"].items())
    lines = [ln for ln in bc.splitlines() if ln.strip()]
    assert [ln.split("**")[1] for ln in lines] == [f"{i}." for i in CAVEATS] and all(ln.startswith("- **C") and "Sources: " in ln for ln in lines)
    n6 = next(c for c in t["caveats"] if c["id"] == "C06-tbar-above-seed")["numbers"]
    l6 = _line(bc, "**C06-tbar-above-seed.**")
    for cell in (n6["t_lean"]["entry"], U.fmt_int(n6["t_lean"]["cx"]), U.fmt_t(n6["t_lean"]["t_bar"]), U.fmt_t(n6["seed"]["t_bar"]), U.fmt_t(n6["headline"]["t_bar"]),
                 f"{100 * n6['t_bar_headline_over_seed']:+.1f} %", f"{n6['rotations']['linear']} linear", f"{n6['rotations']['constant_synthesised']} constant"):
        assert cell in l6, cell
    l1 = _line(bc, "**C01-class-product.**")
    assert all(f"{float(v):.4f} at beta = {b}" in l1 for b, v in tr["split_error_by_beta"].items())
    l7 = _line(bc, "**C07-direct-check.**")
    assert "second certificate" in l7 and "cross-check, not a certificate" in l7 and "second engine" in l7
    for word, cid in (("declines", "C03-simulator-limit"), ("masks", "C04-lsh-masks"), ("leak", "C05-gauss"), ("not simulated", "C08-synthesis-bound"),
                      ("idle outer qubits", "C10-qubit-counts"), ("not a proven optimum", "C16-best-found")):
        assert word in _line(bc, f"**{cid}.**"), cid
    for rel in (*(GENERAL[e] for e in J1), *(COMPRESSED[e] for e in J1), HALF_TABLE):
        assert f"`{rel}` @ `" in b1, rel
    assert all(f"`{ROBUST[e]}` @ `" in b2 for e in J1) and all(f"`{DIRECT[w]}` @ `" in b3 for w in DIRECT) and f"`{OUT_DIR}/truncation.json` @ `" in b4


def test_M18_R1_render_blocks(root):
    t, tr, rp = (load_out(root, f"{n}.json") for n in ("gate-table", "truncation", "robust-pairs"))
    rep = U.R()
    blocks = rep.render(root=root)
    assert blocks == rep.render(root=root)                                                           # deterministic
    check_render(root, blocks, t, tr, rp)
    md = U.out_path(root, "tables.md").read_text()
    assert all(blocks[k] in md for k in BLOCKS)
