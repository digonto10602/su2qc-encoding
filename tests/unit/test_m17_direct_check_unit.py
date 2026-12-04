"""Helpers and driver of scripts/m17_direct_check.py (step 17.11): content-keyed cache, sub-batches with halving on the amplitude cap, circuit hand-over
to the workers (QPY + digest), chunk simulation and assembly on tiny inputs (the electric layer U_E as the circuit, a wrong angle as the control),
the two gate checks, the record schema, the refusal of a record that does not describe the loop's headline, and main() on a tmp root with `prepare`
faked (the loop and its files are never touched).  Nothing here reads or writes the real results/ or compress/ or scratch/."""
import importlib.util
import json
import math
import pathlib
import subprocess
import sys
from types import SimpleNamespace as NS

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "m17_direct_check.py"


@pytest.fixture(scope="module")
def dc():
    spec = importlib.util.spec_from_file_location("m17_direct_check", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def setup():
    from su2plaq.j1.kslink import KSLinkJ1
    from su2plaq.j1.spinnet import SpinNetJ1

    enc = KSLinkJ1()
    return enc, SpinNetJ1().inner_labels(), np.asarray(enc.inner_codes(), dtype=np.int64)


def _ue(phase=0.3):
    from su2plaq.j1 import kslink_circuits as kc

    qc = kc.build_UE(0.37)
    qc.global_phase += phase
    return qc


# ---------------------------------------------------------------------------------------------------------------------------- keys, sub-batches
def test_chunk_key_depends_on_content_not_on_the_commit(dc, setup):
    from su2plaq.j1 import kslink_circuits as kc

    _, _, codes = setup
    d1, d2, d3 = (dc.circuit_digest(kc.build_UE(a)) for a in (0.37, 0.37, 0.38))
    assert d1 == d2 != d3
    k = dc.chunk_key(d1, codes[:64])
    assert k == dc.chunk_key(d2, codes[:64]) and len(k) == 24
    assert k != dc.chunk_key(d3, codes[:64]) and k != dc.chunk_key(d1, codes[64:128]) and k != dc.chunk_key(d1, codes[:64], cap=10)
    assert k != dc.chunk_key(d1, codes[:64], sub=16) and k == dc.chunk_key(d1, codes[:64], sub=dc.SUB)
    assert dc.ranges(10, 4) == [(0, 4), (4, 8), (8, 10)]
    assert dc.chunk_path("/x", 3, "abc").name == "chunk_03_abc.npz"
    assert k != dc.M16.chunk_key(d1, codes[:64])                           # another format tag: the caches of M16 and M17 never mix


def test_chunk_key_tracks_the_simulator_text(dc, setup, monkeypatch):
    _, _, codes = setup
    d = dc.circuit_digest(_ue())
    k = dc.chunk_key(d, codes[:8])
    monkeypatch.setattr(dc.M16, "_sim_source", lambda: b"another simulator")
    assert dc.chunk_key(d, codes[:8]) != k


def _fake_batch(n, dropped=1e-3):
    return NS(keys=np.arange(n, dtype=np.int64), cols=np.arange(n, dtype=np.int32), amps=np.ones(n, dtype=complex), dropped_total=dropped)


def test_run_sub_batches_covers_all_inputs_in_order(dc):
    calls = []

    def run(qc, take, cap):
        calls.append(len(take))
        b = _fake_batch(len(take))
        b.keys = np.asarray(take, dtype=np.int64) + 1000
        return b

    inputs = np.arange(70, dtype=np.int64)
    k, c, a, dropped, n_sub, smallest = dc.run_sub_batches(None, inputs, sub=32, cap=10, run=run)
    assert calls == [32, 32, 6] and n_sub == 3 and smallest == 32
    assert np.array_equal(k, inputs + 1000) and np.array_equal(c, inputs) and np.all(a == 1)
    assert dropped == pytest.approx(math.sqrt(3) * 1e-3)                 # quadrature sum over sub-batches


def test_run_sub_batches_halves_on_cap_and_keeps_the_smaller_size(dc):
    from su2plaq.evaluate import sparse_sim as ss

    calls = []

    def run(qc, take, cap):
        calls.append(len(take))
        if len(take) > 5:
            raise ss.SimCapExceeded("cap")
        return _fake_batch(len(take))

    inputs = np.arange(40, dtype=np.int64)
    k, c, a, dropped, n_sub, smallest = dc.run_sub_batches(None, inputs, sub=32, cap=10, run=run)
    assert calls[:3] == [32, 16, 8] and smallest == 4 and set(calls[3:]) <= {4}      # 32 -> 16 -> 8 -> 4, then 4 stays
    assert np.array_equal(c, inputs) and n_sub == 10 and dropped == pytest.approx(math.sqrt(10) * 1e-3)


def test_run_sub_batches_gives_up_at_one_input(dc):
    from su2plaq.evaluate import sparse_sim as ss

    def run(qc, take, cap):
        raise ss.SimCapExceeded("cap")

    with pytest.raises(ss.SimCapExceeded):
        dc.run_sub_batches(None, np.arange(3, dtype=np.int64), sub=4, cap=1, run=run)
    k, c, a, d, n, s = dc.run_sub_batches(None, np.zeros(0, dtype=np.int64), run=run)
    assert len(k) == 0 and d == 0.0 and n == 0


def test_run_sub_batches_matches_one_batch_on_a_real_circuit(dc, setup):
    from su2plaq.evaluate import sparse_sim as ss

    _, _, codes = setup
    qc = _ue()
    inputs = codes[100:170]
    whole = ss.run_batch(qc, inputs, cap=5_000_000)
    k, c, a, dropped, n_sub, _ = dc.run_sub_batches(qc, inputs, sub=16)
    assert n_sub == 5 and len(k) == len(whole.keys)
    o1, o2 = np.lexsort((whole.keys, whole.cols)), np.lexsort((k, c))
    assert np.array_equal(whole.keys[o1], k[o2]) and np.array_equal(whole.cols[o1], c[o2]) and np.allclose(whole.amps[o1], a[o2], atol=1e-14)


# ---------------------------------------------------------------------------------------------------------------------------- circuit hand-over
def test_circuit_roundtrip_and_digest_check(dc, tmp_path):
    qc = _ue()
    digest = dc.circuit_digest(qc)
    p = dc.save_circuit(qc, tmp_path, digest)
    assert p == dc.circuit_path(tmp_path, digest) and p.exists()
    assert dc.save_circuit(qc, tmp_path, digest) == p                            # idempotent
    qc2 = dc.load_circuit(p, digest)
    assert dc.circuit_digest(qc2) == digest and qc2.num_qubits == qc.num_qubits
    with pytest.raises(RuntimeError, match="another content digest"):
        dc.load_circuit(p, "0" * 64)
    assert not list(tmp_path.glob("*.tmp*"))


# ---------------------------------------------------------------------------------------------------------------------------- simulate + assemble
def _chunks(dc, qc, codes, tmp_path, n=120, size=40, sub=16):
    digest = dc.circuit_digest(qc)
    files = []
    for i, (s, e) in enumerate(dc.ranges(n, size)):
        key = dc.chunk_key(digest, codes[s:e], sub)
        p = dc.chunk_path(tmp_path, i, key)
        meta = dc.simulate_chunk(qc, codes, s, e, key, p, sub)
        assert p.exists() and meta["n_amps"] >= e - s and meta["wall_s"] >= 0 and meta["sub_batch"] == sub and meta["n_sub_batches"] == math.ceil((e - s) / sub)
        files.append((s, e, p))
    return files


def test_assemble_on_tiny_chunks_finds_the_error_and_the_phase(dc, setup, tmp_path):
    """U_E simulated on 3 chunks of 40 codes (sub-batches of 16): error ~ 1e-15, leak 0, all norm bounds consistent; the same files against the wrong angle
    give an error of order one."""
    enc, labels, codes = setup
    files = _chunks(dc, _ue(), codes, tmp_path)
    res = dc.assemble(files, enc.inner_target("UE", alpha=0.37), labels, codes, 120)
    assert res["n_inputs"] == 120 and res["error"] <= 1e-12 and res["leak"] <= 1e-12 and res["dropped_quadrature"] <= 1e-12
    assert 0.0 <= res["error"] <= res["error_schur"] * (1 + 1e-6) + 1e-15 and res["error"] <= res["error_frobenius"] * (1 + 1e-6) + 1e-15
    assert res["error_chunk_max"] <= res["error"] + 1e-15 <= res["error_chunk_quadrature"] + 2e-15
    assert abs(complex(*res["phase"])) == pytest.approx(1.0)
    assert abs(res["dropped_quadrature"] - math.sqrt(sum(c["dropped_total"] ** 2 for c in res["chunks"]))) <= 1e-15
    assert [(c["start"], c["stop"]) for c in res["chunks"]] == [(0, 40), (40, 80), (80, 120)] and all(c["n_sub_batches"] == 3 for c in res["chunks"])
    bad = dc.assemble(files, enc.inner_target("UE", alpha=0.9), labels, codes, 120)
    assert bad["error"] > 0.1 and bad["error"] <= bad["error_schur"] * (1 + 1e-6) + 1e-15


def test_assemble_leak_counts_output_outside_the_code_space(dc, setup, tmp_path):
    """An X gate on a data qubit that is a spare bit of the code word moves every state out of the code space: leak = sqrt(n_inputs) and the part inside
    the code space is empty (error = ||R||)."""
    from qiskit import QuantumCircuit, QuantumRegister

    enc, labels, codes = setup
    d = QuantumRegister(24, "d")
    qc = QuantumCircuit(d)
    qc.x(0)                                                             # bit 0 of every code: flips the code (thermometer code) out of the space
    files = _chunks(dc, qc, codes, tmp_path, n=40, size=20, sub=8)
    res = dc.assemble(files, enc.inner_target("UE", alpha=0.37), labels, codes, 40)
    assert res["leak"] <= math.sqrt(40) + 1e-12 and res["leak"] > 0.0 and res["error"] > 0.1


def test_assemble_with_a_cached_chunk_equals_a_fresh_one(dc, setup, tmp_path):
    enc, labels, codes = setup
    files = _chunks(dc, _ue(), codes, tmp_path / "a")
    r1 = dc.assemble(files, enc.inner_target("UE", alpha=0.37), labels, codes, 120)
    r2 = dc.assemble(files, enc.inner_target("UE", alpha=0.37), labels, codes, 120)
    for k in ("error", "error_schur", "error_frobenius", "leak", "dropped_quadrature", "phase"):
        assert r1[k] == r2[k]                                            # assembly is deterministic (seeded start vectors)


def test_norm_bounds_are_upper_bounds_of_the_two_norm(dc):
    import scipy.sparse as sp

    rng = np.random.default_rng(7)
    for _ in range(5):
        E = sp.random(60, 40, density=0.1, random_state=int(rng.integers(1 << 30)), format="csr") + 1j * sp.random(60, 40, density=0.1, random_state=3, format="csr")
        fro, schur = dc.norm_bounds(E)
        two = np.linalg.norm(E.toarray(), 2)
        assert two <= fro + 1e-12 and two <= schur + 1e-12
        assert dc.chunk_norm(E.tocsc(), fro, schur, 1) == pytest.approx(two, rel=1e-9)
    assert dc.norm_bounds(sp.csr_matrix((5, 5))) == (0.0, 0.0) and dc.chunk_norm(sp.csc_matrix((5, 5)), 0.0, 0.0, 1) == 0.0
    big = sp.random(1000, 600, density=0.01, random_state=1, format="csc")          # ARPACK branch (more than 256 columns)
    fro, schur = dc.norm_bounds(big)
    assert dc.chunk_norm(big, fro, schur, 2) == pytest.approx(np.linalg.norm(big.toarray(), 2), rel=1e-6)


# ---------------------------------------------------------------------------------------------------------------------------- gate checks and record
def _res(**kw):
    r = {"n_inputs": 38416, "error": 1.1e-13, "error_schur": 7.1e-13, "error_frobenius": 1.9e-11, "leak": 0.0, "dropped_quadrature": 7.9e-12,
         "phase": [1.0, 0.0], "error_svds": 1.1e-13, "error_chunk_max": 5e-14, "error_chunk_quadrature": 2e-13, "leak_max_column": 0.0,
         "chunks": [{"start": 0, "stop": 38416, "dropped_total": 7.9e-12, "peak_rss_gib": 1.0, "wall_s": 3.0}]}
    r.update(kw)
    return r


def test_gate_checks_follow_acceptance_g5(dc):
    c = dc.gate_checks(_res(), 4.61e-12)
    assert c["tol"] == 1e-10 and c["error_plus_leak"] == 7.1e-13 + 0.0 and c["error_plus_leak_le_tol"] and c["error_le_composition_bound"] and c["certificate"]
    assert c["headline_total_error"] == 4.61e-12
    c = dc.gate_checks(_res(error_schur=2e-10), 4.61e-12)                                  # Schur bound above tol: neither the check nor the certificate
    assert not c["error_plus_leak_le_tol"] and not c["certificate"]
    c = dc.gate_checks(_res(dropped_quadrature=2e-10), 4.61e-12)                           # only the pruning bound is large: check holds, no certificate
    assert c["error_plus_leak_le_tol"] and not c["certificate"] and c["error_le_composition_bound"]
    c = dc.gate_checks(_res(error=1e-9), 4.61e-12)                                          # measured error beyond the composition bound: evaluator bug
    assert not c["error_le_composition_bound"]
    assert dc.gate_checks(_res(), 1e-14)["error_le_composition_bound"] is bool(1.1e-13 <= 2e-14 + 7.9e-12 + 1e-12)


def test_build_record_schema_and_invariants_of_g5(dc):
    import time

    params = {"alpha": 0.37, "beta": 0.61, "headline_id": "h", "program_sha256": "ab" * 32, "core_program_sha256": "cd" * 32, "evaluator_sha256": "ef" * 32}
    res = _res()
    t = time.time()
    rec = dc.build_record(prov={"git_commit": "abc1234"}, params=params, res=res, chunk=2048, sub=32, n_chunks=19, complete=True, headline_total_error=4.61e-12,
                          walls=[3.0], jobs=2, t_asm=t, t_start=t)
    json.dumps(rec)
    assert rec["encoding"] == "kslink_j1" and rec["kind"] == "compressed_step_direct_check" and rec["complete"] is True and rec["jmax"] == 1.0
    assert set(rec) >= {"encoding", "kind", "jmax", "provenance", "complete", "certificate", "params", "result", "checks", "chunks", "resources"}
    p = rec["params"]
    assert (p["alpha"], p["beta"], p["headline_id"], p["program_sha256"], p["core_program_sha256"], p["evaluator_sha256"]) == \
        (0.37, 0.61, "h", "ab" * 32, "cd" * 32, "ef" * 32) and p["chunk"] == 2048 and p["sub_batch"] == 32 and p["n_chunks"] == 19
    r, c = rec["result"], rec["checks"]
    assert set(r) >= {"n_inputs", "error", "error_schur", "error_frobenius", "leak", "dropped_quadrature", "phase"}
    assert c["tol"] == 1e-10 and c["error_plus_leak"] == r["error_schur"] + r["leak"] and c["headline_total_error"] == 4.61e-12 and "certificate" not in c
    assert rec["certificate"] is bool(r["error_schur"] + r["leak"] + r["dropped_quadrature"] <= 1e-10)
    assert rec["resources"]["core_seconds_total"] == 3.0 and rec["resources"]["peak_rss_gib_max"] == 1.0


def test_check_inputs_refuses_a_record_that_does_not_describe_the_headline(dc):
    pin = {"entry_id": "m13", "program_sha256": "cd" * 32}
    rec = {"encoding": "kslink_j1", "kind": "step", "headline": {"id": "h", "program_sha256": "ab" * 32}, "core": dict(pin), "evaluator_sha256": "E",
           "spec_sha256": "S"}
    dc.check_inputs(rec, pin, "h", "ab" * 32, "cd" * 32, "E", "S")
    for args, msg in (((rec, pin, "other", "ab" * 32, "cd" * 32, "E", "S"), "regenerate"),
                      ((rec, pin, "h", "00" * 32, "cd" * 32, "E", "S"), "program file"),
                      ((rec, pin, "h", "ab" * 32, "00" * 32, "E", "S"), "pinned core"),
                      ((rec, pin, "h", "ab" * 32, "cd" * 32, "E2", "S"), "evaluator / spec hash"),
                      ((rec, pin, "h", "ab" * 32, "cd" * 32, "E", "S2"), "evaluator / spec hash"),
                      (({**rec, "core": {**pin, "entry_id": "x"}}, pin, "h", "ab" * 32, "cd" * 32, "E", "S"), "pinned core"),
                      (({**rec, "kind": "UE"}, pin, "h", "ab" * 32, "cd" * 32, "E", "S"), "step record")):
        with pytest.raises(RuntimeError, match=msg):
            dc.check_inputs(*args)


def test_prepare_refuses_a_missing_record(dc, tmp_path):
    with pytest.raises(RuntimeError, match="run scripts/m17_results.py first"):
        dc.prepare(tmp_path)


# ---------------------------------------------------------------------------------------------------------------------------- main() with prepare faked
def _ctx(dc, setup, alpha=0.37, total=4.6e-12, n_inputs=120):
    enc, labels, codes = setup
    params = {"alpha": 0.37, "beta": 0.61, "headline_id": "h", "program_sha256": "ab" * 32, "core_program_sha256": "cd" * 32, "evaluator_sha256": "ef" * 32,
              "cx": 0, "compressed_json_gate_record": True}
    return {"qc": _ue(), "params": params, "headline_total_error": total, "n_inputs": n_inputs,
            "V": lambda: enc.inner_target("UE", alpha=alpha), "labels": lambda: labels, "codes": lambda: codes}


def test_main_partial_run_writes_a_partial_record_and_reuses_the_cache(dc, setup, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(dc, "prepare", lambda root: _ctx(dc, setup))
    out, cache = tmp_path / "out" / "compressed_direct_check.json", tmp_path / "cache"
    argv = ["--root", str(tmp_path), "--cache", str(cache), "--chunk", "40", "--sub", "16", "--jobs", "0", "--out", str(out)]
    rec = dc.main(argv)
    part = out.with_name("compressed_direct_check_partial.json")
    assert part.exists() and not out.exists()                                    # incomplete runs never write the gate file
    on_disk = json.loads(part.read_text())
    assert on_disk["complete"] is False and on_disk["result"]["n_inputs"] == 120 and rec["certificate"] is True
    assert on_disk["provenance"]["gate_record"] is False and on_disk["checks"]["error_plus_leak_le_tol"] and on_disk["checks"]["error_le_composition_bound"]
    assert len(list(cache.glob("chunk_*.npz"))) == 3
    assert "3 to simulate" in capsys.readouterr().out
    dc.main(argv)
    assert "0 to simulate" in capsys.readouterr().out                          # second run only reads the cache
    dc.main(argv + ["--chunks", "1"])
    assert json.loads(part.read_text())["result"]["n_inputs"] == 40


def test_main_fails_loudly_when_the_circuit_is_not_the_target(dc, setup, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(dc, "prepare", lambda root: _ctx(dc, setup, alpha=0.9))
    out = tmp_path / "o" / "compressed_direct_check.json"
    with pytest.raises(SystemExit) as ex:
        dc.main(["--root", str(tmp_path), "--cache", str(tmp_path / "c"), "--chunk", "40", "--jobs", "0", "--out", str(out)])
    assert ex.value.code == 3 and "FAIL" in capsys.readouterr().out
    rec = json.loads(out.with_name("compressed_direct_check_partial.json").read_text())      # the record is written, but flagged
    assert rec["checks"]["error_plus_leak_le_tol"] is False and rec["certificate"] is False


def test_main_workers_run_in_subprocesses_and_agree_with_in_process(dc, setup, tmp_path, monkeypatch):
    """One chunk of 40 codes through `--jobs 1` (a fresh worker process reads the QPY circuit from the cache) gives the same result as in process."""
    monkeypatch.setattr(dc, "prepare", lambda root: _ctx(dc, setup, n_inputs=None))
    a = dc.main(["--root", str(tmp_path), "--cache", str(tmp_path / "ca"), "--chunk", "40", "--sub", "8", "--chunks", "0", "--jobs", "0",
                 "--out", str(tmp_path / "a.json")])
    b = dc.main(["--root", str(tmp_path), "--cache", str(tmp_path / "cb"), "--chunk", "40", "--sub", "8", "--chunks", "0", "--jobs", "1",
                 "--out", str(tmp_path / "b.json")])
    assert list((tmp_path / "cb").glob("circuit_*.qpy")) and list((tmp_path / "cb").glob("chunk_00_*.npz"))
    for k in ("error", "error_schur", "leak", "dropped_quadrature", "n_inputs"):
        assert a["result"][k] == pytest.approx(b["result"][k], abs=1e-15)
    assert a["result"]["n_inputs"] == 40 and b["params"]["circuit_sha256"] == a["params"]["circuit_sha256"]
