"""Unit tests of su2plaq.crosscheck.j1_report and scripts/m18_results.py (prompts/506 §4.4).

Formatters, picks on synthetic rows, source records, `robust_pairs` with the evaluator monkey-patched (nothing is built or simulated),
and a scratch project root that links the committed source files but holds its own `results/j1/crosscheck/`: there `gate_table` (with
the circuit rebuild replaced by a tiny circuit), `render`, `embed`, `embed_html` and the script in embed mode are exercised.  The real
result files of results/j1/crosscheck/ are never read or written here."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import pathlib
import types

import pytest
from qiskit import QuantumCircuit

from su2plaq.compress import robust as RB
from su2plaq.crosscheck import j1_report as R

REPO = pathlib.Path(__file__).resolve().parents[2]
GIT = {"git_commit": "abc1234", "git_dirty": False}
REAL_MEASURE = R.measure_rotation_split          # the scratch fixture below replaces R.measure_rotation_split for the rest of the module


# ------------------------------------------------------------------------------------------------------------ formatters
def test_fmt_int_boundary_and_sign():
    assert [R.fmt_int(n) for n in (0, 7, 1548, 9999, 10000, 50574, 1234567, -9999, -10000)] == \
        ["0", "7", "1548", "9999", "10 000", "50 574", "1 234 567", "-9999", "-10 000"]


def test_fmt_t_one_decimal_and_grouping():
    assert R.fmt_t(28140.1) == "28 140.1" and R.fmt_t(1092.0) == "1092.0" and R.fmt_t(9999.95) == "10 000.0" and R.fmt_t(0.04) == "0.0"
    assert R.fmt_t(22372.1) == "22 372.1" and R.fmt_t(-3.26) == "-3.3"


def test_fmt_e_r_pct():
    assert R.fmt_e(0) == "0" and R.fmt_e(0.0) == "0" and R.fmt_e(3.4587e-13) == "3.46e-13" and R.fmt_e(1.0) == "1.00e+00"
    assert R.fmt_r(150.6912) == "151" and R.fmt_r(13.94) == "13.9" and R.fmt_r(0.0123456) == "0.0123"
    assert R.fmt_pct(0.97054) == "97.05 %" and R.fmt_pct(0) == "0.00 %"


# ------------------------------------------------------------------------------------------------------------ picks
def _row(i, cx, tsum, key=None, rho=0):
    return {"entry": i, "robust_key": key or (cx, tsum, rho, 100, 10), "cx": cx, "t_sum": tsum, "t_bar": tsum / 20, "n_rot": 1, "t_fixed": 0, "qubits": 10}


def test_picks_headline_tfirst_and_pareto_with_ties_and_dominated_points():
    rows = [_row("a", 10, 500), _row("b", 10, 480, rho=1), _row("b2", 10, 480, rho=0), _row("c", 12, 300), _row("d", 20, 300), _row("e", 8, 900),
            _row("f", 9, 900)]
    head, tfirst, front = R.picks(rows)
    assert head["entry"] == "e"                                       # smallest CX first
    assert tfirst["entry"] == "c"                                     # smallest sum of T, ties on CX 12 < 20
    # points: (10,500) dominated by (10,480); (9,900) dominated by (8,900); (20,300) dominated by (12,300)
    assert [(r["cx"], r["t_sum"]) for r in front] == [(8, 900), (10, 480), (12, 300)]
    assert [r["entry"] for r in front] == ["e", "b2", "c"]            # b2 beats b on the robust key (rho 0 < 1), ties by key then id
    assert front[0]["entry"] == head["entry"] and front[-1]["t_sum"] == tfirst["t_sum"]


def test_picks_identical_keys_choose_smallest_id_and_empty_refused():
    head, tfirst, front = R.picks([_row("z", 5, 100), _row("m", 5, 100)])
    assert head["entry"] == tfirst["entry"] == "m" and [r["entry"] for r in front] == ["m"]
    with pytest.raises(ValueError):
        R.picks([])


# ------------------------------------------------------------------------------------------------------------ small helpers
def test_active_qubits_counts_touched_wires_only():
    qc = QuantumCircuit(6)
    qc.h(1)
    qc.cx(1, 4)
    qc.rz(0.3, 4)
    assert R.active_qubits(qc) == 2 and R.active_qubits(QuantumCircuit(3)) == 0


def _mini_root(tmp_path, *, provenance=True, commit="newcommit"):
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "commit-map-2026-12-02.txt").write_text("# old new\noldcommit newcommit\nbadline\n")
    d = {"x": 1}
    if provenance:
        d["provenance"] = {"git_commit": "oldcommit" if commit == "newcommit" else commit, "git_dirty": False, "command": "python make.py"}
    (tmp_path / "f.json").write_text(json.dumps(d))
    return tmp_path


def test_commit_map_skips_comments_and_malformed_lines(tmp_path):
    assert R.commit_map(_mini_root(tmp_path)) == {"oldcommit": "newcommit"}


def test_source_record_with_mapped_commit(tmp_path):
    root = _mini_root(tmp_path)
    s = R.source_record(root, "f.json")
    assert s["path"] == "f.json" and s["sha256"] == hashlib.sha256((root / "f.json").read_bytes()).hexdigest()
    assert (s["recorded_commit"], s["resolved_commit"], s["recorded_dirty"], s["command"]) == ("oldcommit", "newcommit", False, "python make.py")
    assert s["file_commit"] is None                                    # not a git repository


def test_source_record_unmapped_commit_and_no_provenance_block(tmp_path):
    root = _mini_root(tmp_path, commit="plain")
    s = R.source_record(root, "f.json")
    assert (s["recorded_commit"], s["resolved_commit"]) == ("plain", "plain")
    root2 = tmp_path / "other"
    root2.mkdir()
    _mini_root(root2, provenance=False)
    s = R.source_record(root2, "f.json")
    assert s["recorded_commit"] is None and s["resolved_commit"] is None and s["recorded_dirty"] is None and s["command"] is None


def test_source_record_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        R.source_record(_mini_root(tmp_path), "nope.json")


def test_source_record_in_a_git_repository(tmp_path):
    """file_commit is the abbreviated commit that last changed the file (here: this repository's own committed file)."""
    s = R.source_record(REPO, "results/crosscheck/gate-table.json")
    assert s["file_commit"] and len(s["file_commit"]) >= 7


# ------------------------------------------------------------------------------------------------------------ headline_circuit refusals
def test_headline_circuit_refusals(tmp_path):
    with pytest.raises(ValueError):
        R.headline_circuit("spinnet_j1", alpha=0.3)
    with pytest.raises(ValueError):
        R.headline_circuit("twelve")
    root = tmp_path
    d = json.loads((REPO / R.COMPRESSED["spinnet_j1"]).read_text())
    d["headline"]["program_path"] = "prog.py"
    (root / "results" / "j1" / "spinnet").mkdir(parents=True)
    (root / R.COMPRESSED["spinnet_j1"]).write_text(json.dumps(d))
    (root / "prog.py").write_bytes(b"# not the headline program\n")
    with pytest.raises(ValueError, match="sha256"):
        R.headline_circuit("spinnet_j1", root=root)


# ------------------------------------------------------------------------------------------------------------ robust_pairs (patched)
class _Spec:
    def __init__(self, ab=None):
        self.ab = ab

    def with_angles(self, a, b):
        return _Spec((float(a), float(b)))


def _patch_evaluator(monkeypatch, decline=(), reason="unsimulable", boom_on=None):
    calls = []
    monkeypatch.setattr(R, "_headline_parts", lambda root, enc: (None, _Spec(), b"prog", b"core" if enc != "spinnet_j1" else None,
                                                                 {"headline": {"id": f"{enc}-entry", "program_sha256": "ff"}, **({"core": {"program_sha256": "cc"}} if enc != "spinnet_j1" else {})}))
    monkeypatch.setattr(R, "_build", lambda EV, enc, prog, core, specs: (list(specs), [None] * len(specs) if enc == "kslink_j1" else None))

    def verdict(EV, enc, qc, core_qc, spec):
        calls.append((enc, spec.ab))
        i = [tuple(p) for p in RB.ANGLE_SET].index(spec.ab)
        if i == boom_on:
            raise RuntimeError("evaluator crashed")
        if i in decline:
            return types.SimpleNamespace(ok=False, reason=reason, certified=True, method="inner_span", n_inputs=0, total_error=1.0, gauss_residual=1.0)
        return types.SimpleNamespace(ok=True, reason="ok", certified=True, method="inner_span", n_inputs=650, total_error=1e-13 * (i + 1), gauss_residual=0.0)

    monkeypatch.setattr(R, "_verdict", verdict)
    return calls


def test_robust_pairs_declined_pair_keeps_reason_and_has_null_numbers(monkeypatch):
    calls = _patch_evaluator(monkeypatch, decline=(9,))
    d = R.robust_pairs(out=False, root=REPO, command="cmd", git=GIT, encodings=("spinnet_j1",), pairs=[0, 9, 4, 5])
    r = d["records"]["spinnet_j1"]
    assert d["complete"] is False and d["n_pairs"] == 20 and r["n_ok"] == 3 and r["declined"] == [9]
    p9 = next(p for p in r["pairs"] if p["index"] == 9)
    assert p9["ok"] is False and p9["reason"] == "unsimulable" and (p9["n_inputs"], p9["total_error"], p9["gauss_residual"]) == (None, None, None)
    assert len(calls) == 4 and len({c for c in calls}) == 4          # one evaluation per pair, nothing retried
    assert r["max_total_error"] == 1e-13 * 6 and r["program_sha256"] == "ff" and r["core_program_sha256"] is None
    assert [(p["alpha"], p["beta"]) for p in r["pairs"]] == [tuple(RB.ANGLE_SET[i]) for i in (0, 9, 4, 5)]
    assert d["provenance"]["command"] == "cmd" and d["provenance"]["git_commit"] == "abc1234"


def test_robust_pairs_complete_only_for_all_three_encodings_and_all_pairs(monkeypatch):
    _patch_evaluator(monkeypatch)
    d = R.robust_pairs(out=False, root=REPO, git=GIT)
    assert d["complete"] is True and set(d["records"]) == set(R.J1) and all(len(r["pairs"]) == 20 and r["n_ok"] == 20 for r in d["records"].values())
    assert d["records"]["lsh_j1"]["core_program_sha256"] == "cc"
    d2 = R.robust_pairs(out=False, root=REPO, git=GIT, encodings=("lsh_j1",))
    assert d2["complete"] is False


def test_robust_pairs_core_decline_reason_is_kept(monkeypatch):
    _patch_evaluator(monkeypatch, decline=(9,), reason="core:unsimulable")
    d = R.robust_pairs(out=False, root=REPO, git=GIT, encodings=("kslink_j1",), pairs=[9])
    assert d["records"]["kslink_j1"]["pairs"][0]["reason"] == "core:unsimulable" and d["records"]["kslink_j1"]["max_total_error"] is None


def test_robust_pairs_evaluator_errors_are_not_swallowed(monkeypatch):
    _patch_evaluator(monkeypatch, boom_on=3)
    with pytest.raises(RuntimeError, match="crashed"):
        R.robust_pairs(out=False, root=REPO, git=GIT, encodings=("spinnet_j1",), pairs=[3])


@pytest.mark.parametrize("pairs", [[20], [-1], [1, 1]])
def test_robust_pairs_refuses_bad_indices(monkeypatch, pairs):
    _patch_evaluator(monkeypatch)
    with pytest.raises(ValueError):
        R.robust_pairs(out=False, root=REPO, git=GIT, encodings=("spinnet_j1",), pairs=pairs)


def test_robust_pairs_writes_where_asked(monkeypatch, tmp_path):
    _patch_evaluator(monkeypatch)
    target = tmp_path / "sub" / "rp.json"
    R.robust_pairs(out=target, root=REPO, git=GIT, encodings=("spinnet_j1",), pairs=[0])
    assert json.loads(target.read_text())["schema"] == "j1-robust-pairs-1"


# ------------------------------------------------------------------------------------------------------------ a scratch root
def _scratch_root(tmp_path):
    """A project root that links the committed sources but has its own results/j1/crosscheck/ (empty)."""
    root = tmp_path / "proj"
    for d in ("results/j1", "results/compress", "results/crosscheck", "docs"):
        (root / d).mkdir(parents=True)
    (root / "compress").symlink_to(REPO / "compress")
    (root / "notes").symlink_to(REPO / "notes")
    for e in ("spinnet", "lsh", "kslink"):
        (root / "results" / "j1" / e).symlink_to(REPO / "results" / "j1" / e)
    for e in R.J1:
        (root / "results" / "compress" / e).symlink_to(REPO / "results" / "compress" / e)
    (root / "results" / "crosscheck" / "gate-table.json").symlink_to(REPO / "results" / "crosscheck" / "gate-table.json")
    return root


def _split_stand_in(root, enc="kslink_j1", n_pairs=3):
    """Stand-in for the build-and-measure step in the scratch fixture: the split of the committed KS-link headline from the archive numbers."""
    kc = json.loads((REPO / R.COMPRESSED["kslink_j1"]).read_text())["headline"]
    sn = json.loads((REPO / R.COMPRESSED["spinnet_j1"]).read_text())["headline"]
    n_rot, n_core = (kc.get("metrics") or kc)["n_rot"], (sn.get("metrics") or sn)["n_rot"]
    return {"n_params": n_rot + kc["n_const"] - (n_rot - n_core), "linear": n_core, "constant_synthesised": n_rot - n_core,
            "constant_exact": kc["n_const"] - (n_rot - n_core), "linear_exact": 0, "idle": 0, "pairs": []}


@pytest.fixture(scope="module")
def scratch(tmp_path_factory):
    """Scratch root with truncation.json, a complete (synthetic, all pairs accepted) robust-pairs.json and the gate table."""
    mp = pytest.MonkeyPatch()
    tmp = tmp_path_factory.mktemp("m18")
    root = _scratch_root(tmp)
    qc = QuantumCircuit(5)
    qc.cx(0, 1)
    qc.h(3)
    mp.setattr(R, "headline_circuit", lambda enc, alpha=None, beta=None, root=None: (qc, None, None))
    mp.setattr(R, "measure_rotation_split", _split_stand_in)          # the real measurement (14 s) has its own slow test below
    out = root / R.OUT_DIR
    # gate_table before the other two files exist: pending
    pending = R.gate_table(out=False, root=root, command="python scripts/m18_results.py", git=GIT)
    calls = _patch_evaluator(mp)
    rp = R.robust_pairs(root=root, command="python scripts/m18_results.py", git=GIT)
    R.truncation_results(root=root, command="python scripts/m18_results.py", git=GIT)
    table = R.gate_table(root=root, command="python scripts/m18_results.py", git=GIT)
    yield {"root": root, "out": out, "pending": pending, "rp": rp, "table": table, "calls": calls}
    mp.undo()


def test_gate_table_without_the_other_files_is_pending(scratch):
    t = scratch["pending"]
    assert [r["status"].split(":")[0] for r in t["rows"]] == ["pending", "pending", "pending", "not applicable", "not applicable"]
    assert "robust-pairs.json" in t["rows"][0]["status"] and "truncation.json" in t["rows"][0]["status"]
    c03 = next(c for c in t["caveats"] if c["id"] == "C03-simulator-limit")
    assert c03["numbers"] is None and tuple(c["id"] for c in t["caveats"]) == R.CAVEATS
    assert all(r["verification"]["robust_pairs"] is None for r in t["rows"] if r["general"])
    assert all(c["numbers"] is not None for c in t["caveats"] if c["id"] != "C03-simulator-limit")


def test_gate_table_final_rows_and_cells(scratch):
    t = scratch["table"]
    assert [r["status"].split(":")[0] for r in t["rows"]] == ["final", "final", "final", "not applicable", "not applicable"]
    sn = next(r for r in t["rows"] if r["encoding"] == "spinnet_j1")
    src = json.loads((REPO / R.GENERAL["spinnet_j1"]).read_text())
    assert sn["general"]["cx"] == src["metrics"]["logical"]["cx"] and sn["headline"]["qubits_active"] == 3      # the stub circuit touches wires 0, 1 and 3
    assert sn["n_physical_states"] == 65250 and sn["growth"]["states"] == pytest.approx(65250 / 433, rel=1e-12)
    assert sn["verification"]["robust_pairs"]["n_ok"] == 20
    assert t["provenance"]["command"] == "python scripts/m18_results.py" and t["headline_rule"] == R.HEADLINE_RULE
    assert {s["path"] for s in t["sources"]} >= set(R.source_files()) | {f"{R.OUT_DIR}/robust-pairs.json", f"{R.OUT_DIR}/truncation.json"}
    assert all(s["sha256"] for s in t["sources"])


def test_gate_table_incomplete_robust_pairs_stay_pending(scratch, monkeypatch):
    root = scratch["root"]
    rp = json.loads((root / R.OUT_DIR / "robust-pairs.json").read_text())
    rp["complete"] = False
    (root / R.OUT_DIR / "robust-pairs.json").write_text(json.dumps(rp))
    try:
        t = R.gate_table(out=False, root=root, git=GIT)
        assert all(r["status"].startswith("pending: ") and "not complete" in r["status"] for r in t["rows"][:3])
    finally:
        rp["complete"] = True
        (root / R.OUT_DIR / "robust-pairs.json").write_text(json.dumps(rp, indent=1) + "\n")


def test_render_reads_only_the_three_files_and_is_deterministic(scratch):
    root = scratch["root"]
    b = R.render(root=root)
    assert tuple(b) == R.BLOCKS and b == R.render(root=root)
    assert all(v.strip() for v in b.values())
    cav = [ln for ln in b["caveats"].splitlines() if ln.strip()]
    assert [ln.split("**")[1] for ln in cav] == [f"{i}." for i in R.CAVEATS] and all("Sources: " in ln for ln in cav)
    assert "PENDING" not in "\n".join(b.values())
    t = json.loads((root / R.OUT_DIR / "gate-table.json").read_text())
    sn = next(r for r in t["rows"] if r["encoding"] == "spinnet_j1")
    assert f" {R.fmt_int(sn['general']['cx'])} " in b["table1"] and f"{R.fmt_t(sn['headline']['t_bar'])}" in b["table2"]


def test_render_does_not_need_the_source_files(scratch, tmp_path):
    """render works from the three result files alone: a root holding only them is enough."""
    only = tmp_path / "only"
    (only / R.OUT_DIR).mkdir(parents=True)
    for n in ("gate-table", "truncation", "robust-pairs"):
        (only / R.OUT_DIR / f"{n}.json").write_bytes((scratch["out"] / f"{n}.json").read_bytes())
    assert R.render(root=only) == R.render(root=scratch["root"])


def test_render_missing_file_raises(tmp_path, scratch):
    only = tmp_path / "only"
    (only / R.OUT_DIR).mkdir(parents=True)
    for n in ("gate-table", "truncation"):
        (only / R.OUT_DIR / f"{n}.json").write_bytes((scratch["out"] / f"{n}.json").read_bytes())
    with pytest.raises(FileNotFoundError):
        R.render(root=only)


def _md_with(names=R.BLOCKS, extra=""):
    return "# Report 15\n\n" + "".join(f"## {n}\n<!-- m18:begin {n} -->\nold {n}\n<!-- m18:end {n} -->\n\n" for n in names) + extra


def test_embed_idempotent_and_replaces_only_the_blocks(scratch, tmp_path):
    f = tmp_path / "r.md"
    f.write_text(_md_with(extra="tail text\n"))
    assert R.embed(f, root=scratch["root"]) is True
    first = f.read_text()
    assert R.embed(f, root=scratch["root"]) is False and f.read_text() == first
    blocks = R.render(root=scratch["root"])
    assert all(f"<!-- m18:begin {k} -->\n{v}\n<!-- m18:end {k} -->" in first for k, v in blocks.items())
    assert first.startswith("# Report 15\n\n## table1\n") and first.endswith("tail text\n") and "old " not in first


def test_embed_missing_or_doubled_marker_raises_and_leaves_file_untouched(scratch, tmp_path):
    f = tmp_path / "r.md"
    f.write_text(_md_with(names=R.BLOCKS[:-1]))
    before = f.read_text()
    with pytest.raises(ValueError, match="caveats"):
        R.embed(f, root=scratch["root"])
    assert f.read_text() == before
    f.write_text(_md_with() + "<!-- m18:begin table2 -->\n<!-- m18:end table2 -->\n")
    before = f.read_text()
    with pytest.raises(ValueError, match="table2"):
        R.embed(f, root=scratch["root"])
    assert f.read_text() == before
    f.write_text(_md_with().replace("<!-- m18:end table1 -->", "<!-- m18:END table1 -->"))
    with pytest.raises(ValueError):
        R.embed(f, root=scratch["root"])


HTML = '<html><body>\n<script type="application/json" id="m18-data">{"old": 1}</script>\n<p>x</p></body></html>\n'


def test_embed_html_idempotent_and_data_round_trip(scratch, tmp_path):
    f = tmp_path / "p.html"
    f.write_text(HTML)
    assert R.embed_html(f, root=scratch["root"]) is True
    first = f.read_text()
    assert R.embed_html(f, root=scratch["root"]) is False and f.read_text() == first
    body = first.split('id="m18-data">')[1].split("</script>")[0].replace("<\\/", "</")
    data = json.loads(body)
    assert data == json.loads(json.dumps(R.html_data(root=scratch["root"])))
    assert first.startswith("<html><body>\n") and first.endswith("<p>x</p></body></html>\n")


def test_embed_html_missing_or_doubled_element_raises(scratch, tmp_path):
    f = tmp_path / "p.html"
    f.write_text("<html></html>")
    with pytest.raises(ValueError):
        R.embed_html(f, root=scratch["root"])
    f.write_text(HTML + HTML)
    with pytest.raises(ValueError):
        R.embed_html(f, root=scratch["root"])


def test_html_data_matches_the_files(scratch):
    d = R.html_data(root=scratch["root"])
    t = scratch["table"]
    assert d["schema"] == "j1-html-1" and d["git_commit"] == "abc1234" and d["states"] == {"half": 433, "one": 65250}
    assert [r["encoding"] for r in d["rows"]] == [e for e, *_ in R.ROWS]
    sn = next(r for r in d["rows"] if r["encoding"] == "spinnet_j1")["j1"]
    assert sn["headline_cx"] == next(r for r in t["rows"] if r["encoding"] == "spinnet_j1")["headline"]["cx"] and sn["robust_pairs_ok"] == 20
    assert next(r for r in d["rows"] if r["encoding"] == "rishon")["j1"] is None


def test_figures_are_written(scratch):
    files = R.figures(root=scratch["root"])
    assert [f.name for f in files] == ["growth.pdf", "tradeoff.pdf", "truncation.pdf"]
    assert all(f.read_bytes()[:5] == b"%PDF-" and f.stat().st_size >= 2000 for f in files)


# ------------------------------------------------------------------------------------------------------------ the script, embed mode
def _script():
    spec = importlib.util.spec_from_file_location("m18_results_script", REPO / "scripts" / "m18_results.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_script_embed_mode_leaves_result_files_byte_identical(scratch, tmp_path, capsys):
    root = scratch["root"]
    md, html = tmp_path / "r.md", tmp_path / "p.html"
    md.write_text(_md_with())
    html.write_text(HTML)
    names = ("gate-table", "truncation", "robust-pairs")
    before = {n: (root / R.OUT_DIR / f"{n}.json").read_bytes() for n in names}
    listing = sorted(p.name for p in (root / R.OUT_DIR).iterdir())
    _script().main(["--root", str(root), "--embed", str(md), "--html", str(html)])
    out = capsys.readouterr().out.splitlines()
    assert out == [f"embed {md} True", f"embed {html} True"]
    assert {n: (root / R.OUT_DIR / f"{n}.json").read_bytes() for n in names} == before
    assert sorted(p.name for p in (root / R.OUT_DIR).iterdir()) == listing
    _script().main(["--root", str(root), "--embed", str(md), "--html", str(html)])
    assert capsys.readouterr().out.splitlines() == [f"embed {md} False", f"embed {html} False"]
    assert R.render(root=root)["table1"] in md.read_text()


def test_script_embed_mode_bad_markers_raise(scratch, tmp_path):
    md = tmp_path / "r.md"
    md.write_text("# no markers\n")
    with pytest.raises(ValueError):
        _script().main(["--root", str(scratch["root"]), "--embed", str(md)])


# ------------------------------------------------------------------------------------------------------------ rotation split (audit 318 N13b)
NOMINAL = (0.4, 0.3)
PAIRS = [*[tuple(p) for p in RB.ANGLE_SET[:3]], NOMINAL]


def _thetas(columns):
    """(pairs, n_params) array: each column is a function (alpha, beta) -> angle."""
    return [[f(a, b) for f in columns] for a, b in PAIRS]


def test_classify_rotations_measures_linear_constant_exact_and_idle():
    cols = [lambda a, b: a,                         # linear, synthesised
            lambda a, b: 2.0 * a - 0.5 * b,         # linear, synthesised
            lambda a, b: 0.3,                       # constant, synthesised
            lambda a, b: 0.7,                       # constant, synthesised
            lambda a, b: math.pi / 4,               # constant, exact Clifford+T (T gate)
            lambda a, b: -math.pi / 2,              # constant, exact (S gate)
            lambda a, b: 0.0]                       # zero angle: no rotation at all
    out = R.classify_rotations(_thetas(cols), PAIRS)
    assert out == {"n_params": 7, "linear": 2, "constant_synthesised": 2, "constant_exact": 2, "linear_exact": 0, "idle": 1}


def test_classify_rotations_sums_to_the_parameters_and_ignores_the_order_of_columns():
    cols = [lambda a, b: b, lambda a, b: 1.234, lambda a, b: math.pi / 4, lambda a, b: a + b]
    a = R.classify_rotations(_thetas(cols), PAIRS)
    b = R.classify_rotations(_thetas(cols[::-1]), PAIRS)
    assert a == b and a["linear"] + a["constant_synthesised"] + a["constant_exact"] + a["linear_exact"] + a["idle"] == a["n_params"]


def test_classify_rotations_refuses_nonlinear_and_too_few_pairs_and_handles_no_parameters():
    with pytest.raises(ValueError, match="neither linear"):
        R.classify_rotations(_thetas([lambda a, b: a * a]), PAIRS)
    with pytest.raises(ValueError, match="pairs"):
        R.classify_rotations([[0.1], [0.2]], PAIRS[:2])
    assert R.classify_rotations([[], [], [], []], PAIRS)["n_params"] == 0


class _SpecAB:
    def __init__(self, alpha=NOMINAL[0], beta=NOMINAL[1]):
        self.alpha, self.beta = alpha, beta

    def with_angles(self, a, b):
        return _SpecAB(a, b)


def _patch_build(monkeypatch, params):
    """`measure_rotation_split` with a stub loop: `params(spec)` lists the rz angles of the circuit built for that spec."""
    seen = []

    def build(EV, enc, prog, core, specs):
        seen.append([(s.alpha, s.beta) for s in specs])
        out = []
        for sp in specs:
            qc = QuantumCircuit(1)
            for th in params(sp):
                qc.rz(th, 0)
            out.append(qc)
        return out, None

    monkeypatch.setattr(R, "_headline_parts", lambda root, enc: (None, _SpecAB(), b"", None, {}))
    monkeypatch.setattr(R, "_build", build)
    return seen


def test_measure_rotation_split_uses_three_ansatz_pairs_plus_nominal_and_counts_from_the_circuit(monkeypatch, tmp_path):
    seen = _patch_build(monkeypatch, lambda s: [s.alpha, s.alpha + s.beta, 0.9, math.pi / 4, 3 * math.pi / 2, s.beta])
    out = REAL_MEASURE(tmp_path, "kslink_j1")
    assert (out["n_params"], out["linear"], out["constant_synthesised"], out["constant_exact"]) == (6, 3, 1, 2)
    assert out["pairs"] == [list(p) for p in PAIRS] and sum(seen, []) == PAIRS
    assert [len(x) for x in seen] == [R.CHUNK, 1]                                      # built in chunks of CHUNK specs


def test_measure_rotation_split_does_not_follow_a_formula(monkeypatch, tmp_path):
    """The same number of rotations split differently is measured differently: nothing is derived from the archive numbers."""
    _patch_build(monkeypatch, lambda s: [0.9, 1.1, 1.3, s.alpha])
    assert REAL_MEASURE(tmp_path)["linear"] == 1
    _patch_build(monkeypatch, lambda s: [s.beta, 1.1, s.alpha, s.alpha - s.beta])
    out = REAL_MEASURE(tmp_path)
    assert (out["linear"], out["constant_synthesised"]) == (3, 1)


def test_rotation_split_check_in_caveats_rejects_a_disagreement_with_the_archive(scratch, monkeypatch):
    bad = {**_split_stand_in(None), "linear": _split_stand_in(None)["linear"] + 1}
    monkeypatch.setattr(R, "measure_rotation_split", lambda *a, **k: bad)
    with pytest.raises(ValueError, match="disagrees with the archive"):
        R.gate_table(out=False, root=scratch["root"], git=GIT)


# ------------------------------------------------------------------------------------------------------------ Lean status and caveat wording (audit 318 N13a, N3, N5, N15)
def test_headline_lean_is_read_from_the_archive_entry(scratch, monkeypatch, tmp_path):
    root = tmp_path / "r"
    kc = json.loads((REPO / R.COMPRESSED["kslink_j1"]).read_text())
    eid = kc["headline"]["id"]
    for rel in (R.COMPRESSED["kslink_j1"],):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes((REPO / rel).read_bytes())
    entry = json.loads((REPO / f"compress/archive/kslink_j1/entries/{eid}.json").read_text())
    assert entry["lean"]["status"] == R._headline_cell(REPO, "kslink_j1")["lean"] == "n_a"
    entry["lean"]["status"] = "certified"
    f = root / f"compress/archive/kslink_j1/entries/{eid}.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps(entry))
    monkeypatch.setattr(R, "headline_circuit", lambda enc, alpha=None, beta=None, root=None: (QuantumCircuit(1), None, None))
    assert R._headline_cell(root, "kslink_j1")["lean"] == "certified"


def _caveat_line(scratch, cid):
    cav = R.render(root=scratch["root"])["caveats"]
    return next(ln for ln in cav.splitlines() if ln.startswith(f"- **{cid}."))


def test_caveat_c12_says_no_lean_only_when_every_status_is_n_a():
    n = {"lean_j1": {"kslink_j1": "n_a", "spinnet_j1": "n_a"}, "lean_half": {"twelve": "certified"}}
    c = {"id": "C12-no-lean", "numbers": n}
    assert R._caveat_text(c, {"rows": []}).startswith("No Lean certificate exists at j_max = 1 (status n_a (kslink_j1)")
    n2 = {**n, "lean_j1": {"kslink_j1": "certified", "spinnet_j1": "n_a"}}
    txt = R._caveat_text({"id": "C12-no-lean", "numbers": n2}, {"rows": []})
    assert "No Lean certificate" not in txt and "certified (kslink_j1)" in txt


def test_caveat_c03_calls_the_ks_link_second_engine_a_spot_check(scratch):
    ln = _caveat_line(scratch, "C03-simulator-limit")
    assert "covered" not in ln and "declines" in ln
    assert "12 seeded codes of 38 416 only" in ln and "spot check, not a certificate" in ln
    assert ln.count("on all 650 inner codes for the spin network and all 650 for LSH") == 1
    t = json.loads((scratch["root"] / R.OUT_DIR / "gate-table.json").read_text())
    assert next(c for c in t["caveats"] if c["id"] == "C07-direct-check")["numbers"]["second_engine_codes"] == R.SECOND_ENGINE_KS_CODES == 12


def test_caveat_c01_names_the_class_order_as_a_convention(scratch):
    ln = _caveat_line(scratch, "C01-class-product")
    assert "(class 0000 first, s = 0 to 15) is a convention of METHODS §14.3" in ln and "no physics singles it out" in ln


def test_caveat_c16_says_the_round_counts_include_the_seed_round(scratch):
    ln = _caveat_line(scratch, "C16-best-found")
    assert "The round counts include the seed round 0" in ln and "not a proven optimum" in ln and "after 5 rounds" in ln
