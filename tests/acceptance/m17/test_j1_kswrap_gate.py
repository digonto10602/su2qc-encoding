"""M17-G1..G5 — gate of the KS-link compression loop at j_max = 1 (prompts/505 §5, steps 17.7-17.11; docs/METHODS.md
§14.14).  These tests read the artefacts of the finished loop and stay red ("missing <file>") until it has run:
    compress/specs/kslink_j1-core.json                  the pinned core (written once; the rule of the LSH loop of M15)
    compress/archive/kslink_j1/                         the archive (shared format, strict)
    results/compress/kslink_j1/robust.json              the angle-averaged records (format of the M13 / M15 loops)
    results/j1/kslink/compressed.json                   the result record (scripts/m17_results.py)
    results/j1/kslink/compressed_direct_check.json      the headline circuit simulated whole on all 38 416 codes
                                                        (scripts/m17_direct_check.py)
Every check is a function of the project root, so the planner could run them on a prototype root.
The core is the one the LSH loop pinned: the M13 archive entry with the smallest robust key among the entries whose nominal
verdict reads no outer bit (the KS-link wrap has no outer register either).
Peak RSS < 2 GB (G2: three composition verdicts in one process; G3: second engine on 12 inputs)."""
import hashlib
import json
import subprocess

import numpy as np

from tests.acceptance._api import api
from tests.acceptance.m13 import _engine
from tests.acceptance.m16 import _ref as ref16
from tests.acceptance.m17._util import BASIS_CHANGE_CX, ENC, HASH_AT_PLAN, K, M13_HASH, N_CODES, lm

CORE_ENC = "spinnet_j1"
PIN = "compress/specs/kslink_j1-core.json"
RESULT = "results/j1/kslink/compressed.json"
DIRECT = "results/j1/kslink/compressed_direct_check.json"
GENERAL = "results/j1/kslink/step.json"


def _sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(root, rel):
    p = root / rel
    assert p.exists(), f"missing {p}"
    return json.loads(p.read_text())


def _pin(root):
    return _load(root, PIN)


def _spec(root):
    return K("spec").default_spec(ENC, "step", core_sha256=_pin(root)["program_sha256"])


def _archive(root):
    return api("su2plaq.compress.archive").Archive.load(ENC, root=root, n_alt=2, strict=True)


def _m13_rows(root):
    """(id, robust key, outer-blind?, entry) of every rankable M13 archive entry, read from the files (no project call)."""
    rob = _load(root, f"results/compress/{CORE_ENC}/robust.json")["entries"]
    rows = []
    for eid, rec in rob.items():
        if rec.get("robust_key") is None:
            continue
        e = _load(root, f"compress/archive/{CORE_ENC}/entries/{eid}.json")
        assert e["valid"] and e["program_sha256"] == rec["program_sha256"]
        rows.append((eid, tuple(rec["robust_key"]), e["verdict_nominal"]["outer_bits_read"] == 0, e))
    return rows


def check_g1(root, need_tag=True):
    pin = _pin(root)
    assert pin["encoding"] == ENC and pin["core_encoding"] == CORE_ENC and pin["m13_tag"] == "milestone-13"
    rows = _m13_rows(root)
    blind = sorted((k, eid) for eid, k, ok, _ in rows if ok)
    assert blind, "no outer-blind entry in the M13 archive"
    assert pin["entry_id"] == blind[0][1] and tuple(pin["robust_key"]) == blind[0][0]
    assert pin["m13_headline_id"] == min((k, eid) for eid, k, _, _ in rows)[1]
    assert pin["is_m13_headline"] is (pin["entry_id"] == pin["m13_headline_id"]) and pin["outer_bits_read"] == 0
    e = next(e for eid, _, _, e in rows if eid == pin["entry_id"])
    f = root / pin["program_path"]
    assert pin["program_path"] == e["program_path"] and f.exists() and _sha(f) == pin["program_sha256"] == e["program_sha256"]
    assert pin["m13_evaluator_sha256"] == e["evaluator_sha256"] == api("su2plaq.j1.compress.registry:code_hash")(CORE_ENC) == M13_HASH
    assert api("su2plaq.compress.provenance:code_hash")() == HASH_AT_PLAN
    lsh = _load(root, "compress/specs/lsh_j1-core.json")                      # same archive, same rule: the same core
    assert {k: v for k, v in pin.items() if k != "encoding"} == {k: v for k, v in lsh.items() if k != "encoding"}
    if need_tag:
        tags = subprocess.run(["git", "tag", "-l", "milestone-13"], capture_output=True, text=True, cwd=str(root)).stdout.split()
        assert tags == ["milestone-13"], "the core may only be pinned after the M13 gate (tag milestone-13)"


def _headline(root):
    """(result record, archive, headline entry) with the headline rule checked: smallest robust key of the robust file."""
    d = _load(root, RESULT)
    arch = _archive(root)
    rob = _load(root, f"results/compress/{ENC}/robust.json")
    keys = sorted((tuple(r["robust_key"]), eid) for eid, r in rob["entries"].items() if r["robust_key"] is not None)
    head = d["headline"]
    assert head["id"] == keys[0][1] and tuple(head["robust_key"]) == keys[0][0]
    return d, arch, rob, next(e for e in arch.entries() if e.id == head["id"])


def check_g2(root):
    pin, sp = _pin(root), _spec(root)
    d, arch, rob, he = _headline(root)
    h = K("registry").code_hash(ENC)
    assert arch.rejected == [] and len(arch.entries()) >= 1
    for e in arch.entries():
        assert e.valid and e.evaluator_sha256 == h == e.encoding_sha256 and e.spec_sha256 == sp.sha256(), e.id
        f = root / e.program_path
        assert f.exists() and _sha(f) == e.program_sha256 and e.program_path.startswith(f"compress/programs/{ENC}/"), e.id
        assert e.metrics_raw["qubits"] <= 62 and len(e.verdicts_alt) == 2 and e.lean["status"] == "n_a"
    assert d["encoding"] == ENC and d["kind"] == "step" and d["jmax"] == 1.0 and len(d["provenance"]["git_commit"]) >= 7
    assert d["core"] == pin and d["evaluator_sha256"] == h and d["spec_sha256"] == sp.sha256()
    assert rob["evaluator_sha256"] == h and set(rob["entries"]) == {e.id for e in arch.entries()}
    head = d["headline"]
    seed = next(e for e in arch.entries() if e.family == "seed" and e.program_path.endswith("seed/000-wrap-general.py"))
    core_cx = int(pin["robust_key"][0])
    s = d["summary"]
    L = K("loop")
    assert s["core_cx"] == core_cx and s["wrapped_cx"] == int(seed.key[0]) == core_cx + 2 * BASIS_CHANGE_CX
    assert s["headline_cx"] == int(head["robust_key"][0]) <= s["wrapped_cx"]
    assert s["native_gain_cx"] == s["wrapped_cx"] - s["headline_cx"] and s["overhead_cx"] == s["headline_cx"] - s["core_cx"]
    assert s == L.summary_numbers(s["core_cx"], s["wrapped_cx"], s["headline_cx"])
    assert 0.67 <= d["split_error_nominal"] <= 0.68
    st = d["stop"]
    assert st["reason"] in ("max_rounds", "no_gain", "max_sessions") and st["last_round"] <= L.STOP_MAX_ROUNDS and st["sessions"] <= L.STOP_MAX_SESSIONS
    # the headline, re-evaluated now from its program file and the pinned core: a whole-step verdict on all 38 416 codes
    r = K("evaluate").evaluate_program(root / he.program_path, sp, "full", core=root / pin["program_path"])
    assert r.valid and r.skeleton_equal and r.program_sha256 == he.program_sha256 == head["program_sha256"]
    for v in [r.verdict] + list(r.verdicts_alt):
        assert v.ok and v.certified and v.method in ("composition", "direct") and v.n_inputs == N_CODES
        assert v.total_error <= 1e-10 and v.gauss_residual <= 1e-10 and v.outer_bits_read == 0
    m = head["metrics"]
    assert (m["cx"], m["qubits"], m["n_rot"], m["t_fixed"]) == (r.metrics["cx"], r.metrics["qubits"], r.metrics["n_rot"], r.metrics["t_fixed"])
    assert m["cx"] == head["robust_key"][0] and m["qubits"] == head["robust_key"][4] and m["t_eps"] == r.metrics["t_eps"]
    assert head["core_calls"] == r.metrics["core_calls"] and head["verification"]["method"] == r.verdict.method
    assert abs(head["verification"]["total_error"] - r.verdict.total_error) <= 1e-13
    rec = rob["entries"][head["id"]]
    assert len(rec["t_eps"]) == 20 and sum(rec["t_eps"]) == rec["t_sum"] == head["robust_key"][1]
    assert abs(head["t_mean"] - rec["t_sum"] / 20) <= 1e-9
    # rho of the robust key: 0 iff every gate parameter is linear in (alpha, beta) or a constant, recomputed for the headline
    RB = api("su2plaq.compress.robust")
    pairs = [tuple(p) for p in RB.ANGLE_SET][:3]
    circuits = K("evaluate").build_circuits((root / he.program_path).read_bytes(), [sp.with_angles(a, b) for a, b in pairs],
                                            (root / pin["program_path"]).read_bytes())[0]
    ok3 = K("robust").linear_or_constant(circuits, pairs)[0]
    assert rec["angle_rule"] == "linear_or_constant" and (head["robust_key"][2] == 0) is bool(rec["angle_linear_or_constant"])
    assert ok3 or head["robust_key"][2] == 1                      # a failure on three pairs is a failure on the twenty
    return r


def check_g3(root, n_inputs=12, seed=20261104 + 17):
    """The headline circuit on seeded KS inner codes with the SECOND engine (tests/acceptance/m13/_engine.py, no code shared
    with the project) against the electric-basis reference of tests/acceptance/m16/_ref.py (U_E phases, then 16 x scipy
    `expm_multiply`; no label basis, no Clebsch-Gordan table, no core / pre / post split): error + leak + dropped <= 1e-10."""
    pin, sp = _pin(root), _spec(root)
    d, arch, _, he = _headline(root)
    qc = K("evaluate").build_circuits((root / he.program_path).read_bytes(), [sp], (root / pin["program_path"]).read_bytes())[0][0]
    assert qc.qregs[0].name == "d" and qc.qregs[0].size == 24 and "o" not in [r.name for r in qc.qregs]
    codes = np.asarray(ref16.inner_codes(), dtype=np.int64)
    assert np.array_equal(codes, np.asarray(K("registry").get(ENC).inner_codes(), dtype=np.int64))
    keys_in = np.sort(np.random.default_rng(seed).choice(N_CODES, size=n_inputs, replace=False))
    r = _engine.simulate(qc, [int(c) for c in codes[keys_in]])
    out = r["keys"].astype(np.int64)
    order = np.argsort(codes)
    pos = np.minimum(np.searchsorted(codes[order], out), N_CODES - 1)
    inside = codes[order][pos] == out
    M = np.zeros((N_CODES, n_inputs), dtype=complex)
    np.add.at(M, (order[pos[inside]], r["cols"][inside]), r["amps"][inside])
    V = ref16.reference_columns("step", keys_in, alpha=sp.alpha, beta=sp.beta)
    ov = np.vdot(V, M)
    err = float(np.linalg.norm(M - (ov / abs(ov)) * V, 2))
    leak = float(np.sqrt((np.abs(r["amps"][~inside]) ** 2).sum()))
    total = err + leak + float(np.linalg.norm(r["dropped"]))
    assert total <= 1e-10, (err, leak, float(np.linalg.norm(r["dropped"])))
    assert float(np.linalg.norm(M - (ov / abs(ov)) * ref16.reference_columns("step", keys_in, alpha=sp.alpha, beta=-sp.beta), 2)) > 1e-3
    return total


def check_g4(root):
    """Before / after record: the general KS-link step of M16 (results/j1/kslink/step.json) next to the headline, same
    counting; the reductions quoted are the ones the numbers give."""
    d = _load(root, RESULT)
    g = _load(root, GENERAL)["metrics"]
    gen, head = d["general"], d["headline"]
    assert gen["cx"] == g["logical"]["cx"] == lm(api("su2plaq.j1.kslink_circuits").build_step(0.37, 0.61))["cx"] == 52518
    assert (gen["t_fixed"], gen["n_rot"], gen["qubits"]) == (g["logical"]["t_fixed"], g["logical"]["n_rot"], g["logical"]["qubits"])
    assert gen["t_bar"] == g["t_bar"]["mean"] and gen["basis_change_cx"] == BASIS_CHANGE_CX and gen["source"] == GENERAL
    assert head["metrics"]["cx"] < gen["cx"]
    red = d["reduction"]
    assert abs(red["cx_vs_general"] - (1 - head["metrics"]["cx"] / gen["cx"])) <= 1e-12
    assert abs(red["t_bar_vs_general"] - (1 - head["t_mean"] / gen["t_bar"])) <= 1e-12


def check_g5(root):
    """The direct cross-check of the headline: its whole circuit simulated on all 38 416 inner codes (no core / pre / post
    split, no core verdict) and compared with T_ref^T (V (x) 1_M) T_ref.  Recorded: `error` (largest singular value of
    E = P M - e^{i phi} Tgt), `error_schur` = sqrt(||E||_1 ||E||_inf) >= error, `leak`, `dropped_quadrature`.
    Required: error_schur + leak <= 1e-10, and the composition bound of the headline is an honest bound:
        error <= 2 * total_error(headline) + dropped_quadrature + 1e-12
    (the factor 2: the direct check fits its own global phase, which can differ from the verdict's by at most
    ||E||_F / ||Tgt||_F <= ||E||_2; 1e-12 for the reference).  `certificate` is true iff error_schur + leak +
    dropped_quadrature <= 1e-10 (then the direct run is a second certificate; otherwise it is a cross-check)."""
    pin = _pin(root)
    d, arch, _, he = _headline(root)
    c = _load(root, DIRECT)
    assert c["encoding"] == ENC and c["kind"] == "compressed_step_direct_check" and c["complete"] is True
    assert len(c["provenance"]["git_commit"]) >= 7
    p = c["params"]
    assert (p["alpha"], p["beta"]) == (0.37, 0.61) and p["headline_id"] == he.id and p["program_sha256"] == he.program_sha256
    assert p["core_program_sha256"] == pin["program_sha256"] and p["evaluator_sha256"] == K("registry").code_hash(ENC)
    res, chk = c["result"], c["checks"]
    assert res["n_inputs"] == N_CODES and sum(ch["stop"] - ch["start"] for ch in c["chunks"]) == N_CODES
    assert sorted(ch["start"] for ch in c["chunks"])[0] == 0 and max(ch["stop"] for ch in c["chunks"]) == N_CODES
    assert 0.0 <= res["error"] <= res["error_schur"] * (1 + 1e-6) + 1e-15 and res["error"] <= res["error_frobenius"] * (1 + 1e-6) + 1e-15
    assert abs(res["dropped_quadrature"] - float(np.sqrt(sum(ch["dropped_total"] ** 2 for ch in c["chunks"])))) <= 1e-15
    assert chk["tol"] == 1e-10 and res["error_schur"] + res["leak"] <= 1e-10
    assert abs(chk["error_plus_leak"] - (res["error_schur"] + res["leak"])) <= 1e-18
    tot = d["headline"]["verification"]["total_error"]
    assert abs(chk["headline_total_error"] - tot) <= 1e-18
    assert res["error"] <= 2 * tot + res["dropped_quadrature"] + 1e-12
    assert c["certificate"] is bool(res["error_schur"] + res["leak"] + res["dropped_quadrature"] <= 1e-10)
    return res


def test_M17_G1_core_pin(root):
    """The pin file names the M13 archive entry with the smallest robust key among the outer-blind entries (recomputed
    here from the M13 archive and robust files), matches the program file and the M13 evaluator hash byte for byte, equals
    the pin of the LSH loop in every field but `encoding` (one core for both wrap loops), and the tag milestone-13 exists.
    The shared hash and the M13 hash are still the plan-time constants."""
    check_g1(root)


def test_M17_G2_archive_summary_and_live_headline(root):
    """Archive: every entry valid, stamped with the KS wrap hash and the spec hash (which contains the core hash), program
    files present with their recorded sha256.  Headline = smallest robust key (CX, sum of T over the 20 locked angle
    pairs, rho, sum of depth, qubits), rho from the rule "linear or constant".  Summary identities: wrapped = core + 2 * 972
    = the seed's CX; native gain = wrapped - headline >= 0; overhead = headline - core.  The headline re-evaluated now:
    valid, one skeleton, a whole-step verdict on all 38 416 codes at the three angle pairs (total_error <= 1e-10, certified
    Gauss bound 4 x total_error <= 1e-10), counts equal to the record.  Stop record within the budgets (4 rounds, 10
    sessions).  Split error of the target quoted (0.675 at beta = 0.61).  One to three minutes (measured 64 s for the seed)."""
    check_g2(root)


def test_M17_G3_second_engine(root):
    """12 seeded inner codes through the independent term simulator against the electric-basis reference: error + leak +
    dropped <= 1e-10 (exact-angle rule; measured 1.5e-13 on the planner's prototype root, seed wrap of the pinned core;
    prompts/505 §6); the reference at -beta is more than 1e-3 away."""
    check_g3(root)


def test_M17_G4_before_after(root):
    """The record carries the general circuit's counts (M16: 52 518 CX, T-bar 79 448.4) for the before / after table; the
    headline is below it; the quoted reductions are 1 - headline / general."""
    check_g4(root)


def test_M17_G5_direct_whole_step_check(root):
    """The headline simulated whole on all 38 416 codes: error (Schur bound) + leak <= 1e-10 and the composition verdict is
    an upper bound of what is measured (audit 315 N2 applied to the compressed circuit)."""
    check_g5(root)
