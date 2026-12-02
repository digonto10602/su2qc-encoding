"""M15-G1, G2, G3, G4 — gate of the LSH compression loop at j_max = 1 (prompts/504 §6, steps 15.6-15.9; docs/METHODS.md
§14.13).  These tests read the artefacts of the finished loop and stay red until it has run:
    compress/specs/lsh_j1-core.json            the pinned core (written once, after tag milestone-13)
    compress/archive/lsh_j1/                   the archive (shared format, strict)
    results/compress/lsh_j1/robust.json        the angle-averaged records (format of the M13 loop)
    results/j1/lsh/compressed.json             the result record (scripts/m15_results.py)
Every check is a function of the project root, so the planner could run them on a prototype root.
Rule for the core: the M13 archive entry with the smallest robust key among the entries whose nominal verdict reads no
outer bit (`outer_bits_read == 0`): the LSH outer register is a different register, so a core that uses spin-network outer
qubits as controls cannot be wrapped (M15-C1).  If the M13 headline itself reads outer bits, the pin differs from the M13
headline and the result record says so.
Peak RSS < 1.5 GB (second engine on 12 inputs)."""
import hashlib
import json
import subprocess

import numpy as np

from tests.acceptance._api import api
from tests.acceptance.m13 import _engine
from tests.acceptance.m15._util import ENC, HASH_AT_PLAN, TRANSCODER_CX, W, lm

CORE_ENC = "spinnet_j1"


def _sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(root, rel):
    p = root / rel
    assert p.exists(), f"missing {p}"
    return json.loads(p.read_text())


def _pin(root):
    return _load(root, "compress/specs/lsh_j1-core.json")


def _spec(root):
    return W("spec").default_spec(ENC, "step", core_sha256=_pin(root)["program_sha256"])


def _m13_rows(root):
    """(id, robust key, outer-blind?) of every rankable M13 archive entry, read from the files (no project call)."""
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
    assert pin["m13_evaluator_sha256"] == e["evaluator_sha256"] == api("su2plaq.j1.compress.registry:code_hash")(CORE_ENC)
    assert api("su2plaq.compress.provenance:code_hash")() == HASH_AT_PLAN
    if need_tag:
        tags = subprocess.run(["git", "tag", "-l", "milestone-13"], capture_output=True, text=True, cwd=str(root)).stdout.split()
        assert tags == ["milestone-13"], "the core may only be pinned after the M13 gate (tag milestone-13)"


def check_g2(root):
    pin, sp = _pin(root), _spec(root)
    arch = api("su2plaq.compress.archive").Archive.load(ENC, root=root, n_alt=2, strict=True)
    h = W("registry").code_hash(ENC)
    assert arch.rejected == [] and len(arch.entries()) >= 1
    for e in arch.entries():
        assert e.valid and e.evaluator_sha256 == h == e.encoding_sha256 and e.spec_sha256 == sp.sha256(), e.id
        f = root / e.program_path
        assert f.exists() and _sha(f) == e.program_sha256 and e.program_path.startswith(f"compress/programs/{ENC}/"), e.id
        assert e.metrics_raw["qubits"] <= 62 and len(e.verdicts_alt) == 2 and e.lean["status"] == "n_a"
    d = _load(root, "results/j1/lsh/compressed.json")
    assert d["encoding"] == ENC and d["kind"] == "step" and d["jmax"] == 1.0 and len(d["provenance"]["git_commit"]) >= 7
    assert d["core"] == pin
    rob = _load(root, f"results/compress/{ENC}/robust.json")
    assert rob["evaluator_sha256"] == h and set(rob["entries"]) == {e.id for e in arch.entries()}
    keys = sorted((tuple(r["robust_key"]), eid) for eid, r in rob["entries"].items() if r["robust_key"] is not None)
    head = d["headline"]
    assert head["id"] == keys[0][1] and tuple(head["robust_key"]) == keys[0][0]
    seed = next(e for e in arch.entries() if e.family == "seed" and e.program_path.endswith("seed/000-wrap-general.py"))
    core_cx = int(pin["robust_key"][0])
    s = d["summary"]
    assert s["core_cx"] == core_cx and s["wrapped_cx"] == int(seed.key[0]) == core_cx + 2 * TRANSCODER_CX
    assert s["headline_cx"] == int(head["robust_key"][0]) <= s["wrapped_cx"]
    assert s["native_gain_cx"] == s["wrapped_cx"] - s["headline_cx"] and s["overhead_cx"] == s["headline_cx"] - s["core_cx"]
    assert s == W("loop").summary_numbers(s["core_cx"], s["wrapped_cx"], s["headline_cx"])
    assert 0.67 <= d["split_error_nominal"] <= 0.68
    st = d["stop"]
    L = W("loop")
    assert st["reason"] in ("max_rounds", "no_gain", "max_sessions") and st["last_round"] <= L.STOP_MAX_ROUNDS and st["sessions"] <= L.STOP_MAX_SESSIONS
    # the headline, re-evaluated now from its program file and the pinned core
    he = next(e for e in arch.entries() if e.id == head["id"])
    r = W("evaluate").evaluate_program(root / he.program_path, sp, "full", core=root / pin["program_path"])
    assert r.valid and r.skeleton_equal and r.program_sha256 == he.program_sha256 == head["program_sha256"]
    for v in [r.verdict] + list(r.verdicts_alt):
        assert v.ok and v.certified and v.method == "inner_span" and v.n_inputs == 650 and v.total_error <= 1e-10 and v.gauss_residual <= 1e-10
    m = head["metrics"]
    assert (m["cx"], m["qubits"], m["n_rot"], m["t_fixed"]) == (r.metrics["cx"], r.metrics["qubits"], r.metrics["n_rot"], r.metrics["t_fixed"])
    assert m["cx"] == head["robust_key"][0] and m["qubits"] == head["robust_key"][4] and m["t_eps"] == r.metrics["t_eps"]
    rec = rob["entries"][head["id"]]
    assert len(rec["t_eps"]) == 20 and sum(rec["t_eps"]) == rec["t_sum"] == head["robust_key"][1]
    assert abs(head["t_mean"] - rec["t_sum"] / 20) <= 1e-9
    return r


def check_g3(root, n_inputs=12, seed=20261104 + 15):
    """The headline circuit on seeded LSH inner codes with the SECOND engine (tests/acceptance/m13/_engine.py, no code
    shared with the project) against the columns of the M12 target: error + leak + dropped <= 1e-10."""
    pin, sp = _pin(root), _spec(root)
    d = _load(root, "results/j1/lsh/compressed.json")
    arch = api("su2plaq.compress.archive").Archive.load(ENC, root=root, n_alt=2, strict=True)
    he = next(e for e in arch.entries() if e.id == d["headline"]["id"])
    qc = W("evaluate").build_circuits((root / he.program_path).read_bytes(), [sp], (root / pin["program_path"]).read_bytes())[0][0]
    assert qc.qregs[0].name == "d" and qc.qregs[0].size == 24 and "o" not in [r.name for r in qc.qregs]
    codes = np.asarray(W("registry").get(ENC).inner_codes(), dtype=np.int64)
    cols = np.sort(np.random.default_rng(seed).choice(650, size=n_inputs, replace=False))
    r = _engine.simulate(qc, [int(c) for c in codes[cols]])
    keys = r["keys"].astype(np.int64)
    order = np.argsort(codes)
    pos = np.minimum(np.searchsorted(codes[order], keys), 649)
    inside = codes[order][pos] == keys
    M = np.zeros((650, n_inputs), dtype=complex)
    np.add.at(M, (order[pos[inside]], r["cols"][inside]), r["amps"][inside])
    V = api("su2plaq.j1.exact:inner_target")("step", alpha=sp.alpha, beta=sp.beta)[:, cols]
    ov = np.vdot(V, M)
    err = float(np.linalg.norm(M - (ov / abs(ov)) * V, 2))
    leak = float(np.sqrt((np.abs(r["amps"][~inside]) ** 2).sum()))
    total = err + leak + float(np.linalg.norm(r["dropped"]))
    assert total <= 1e-10, (err, leak, float(np.linalg.norm(r["dropped"])))
    return total


def check_g4(root):
    """Before / after record: the general LSH step of M14 (results/j1/lsh/step.json) next to the headline, same counting."""
    d = _load(root, "results/j1/lsh/compressed.json")
    g = _load(root, "results/j1/lsh/step.json")["metrics"]["logical"]
    assert d["general"]["cx"] == g["cx"] == lm(api("su2plaq.j1.lsh_circuits").build_step(0.37, 0.61))["cx"]
    assert d["headline"]["metrics"]["cx"] < d["general"]["cx"]
    assert d["general"]["t_bar"] == _load(root, "results/j1/lsh/step.json")["metrics"]["t_bar"]["mean"]


def test_M15_G1_core_pin(root):
    """The pin file names the M13 archive entry with the smallest robust key among the outer-blind entries (recomputed
    here from the M13 archive and robust files), records whether that is the M13 headline, matches the program file and
    the M13 evaluator hash byte for byte, and was made after the M13 gate (git tag milestone-13 exists)."""
    check_g1(root)


def test_M15_G2_archive_summary_and_live_headline(root):
    """Archive: every entry valid, stamped with the wrap hash and the spec hash (which contains the core hash), program
    files present with their recorded sha256.  Headline = smallest robust key (CX, sum of T over the 20 locked angle
    pairs, rho, sum of depth, qubits).  Summary identities: wrapped = core + 2 * 252 = the seed's CX; native gain =
    wrapped - headline >= 0; overhead = headline - core.  The headline re-evaluated now: valid, one skeleton, exact at the
    three angle pairs (total_error <= 1e-10 on the 650 inner codes, Gauss residual <= 1e-10), counts equal to the record.
    Stop record within the budgets (4 rounds, 10 sessions).  Split error of the target quoted (0.675 at beta = 0.61)."""
    check_g2(root)


def test_M15_G3_second_engine(root):
    """12 seeded inner codes through the independent term simulator: error + leak + dropped <= 1e-10 (the exact-angle
    rule; measured 7.6e-14 on the planner's prototype root with the round-2 core)."""
    check_g3(root)


def test_M15_G4_before_after(root):
    """The record carries the general circuit's counts (M14: 51 078 CX) for the before / after table; the headline is
    below it."""
    check_g4(root)
