"""Regression tests for reports/fixes/004: `spinnet.lean_export.certify` must not rewrite an existing certificate file whose
content equals the fresh export up to the per-run provenance keys (git commit, export wall time).  Before the fix every
acceptance run (m3 M3_L3, m4 M4_L1 / M4_L2, which call `certify` with the default out_dir = the tracked
results/spinnet/certs/) rewrote 5 tracked certificates with only `provenance.git_commit` / `export_seconds` changed.
The tests work on copies of the committed certificates in tmp_path; the tracked files are only read."""
import functools
import json
import shutil

import pytest

from su2plaq.circuits.spinnet import build_UB, build_UE, build_step, trotter_v2_circuit
from su2plaq.encodings.spinnet import SpinNet
from su2plaq.spinnet import lean_export as LE

NOMINAL = (0.37, 0.61)
# the committed certificates that the locked m3/m4 Lean tests re-export (reports/tests/481 "Tracked files rewritten")
COMMITTED = {
    "step": ("step", "spinnet-step-o1-b0a415d9322f.json", lambda: build_step(*NOMINAL, 1, with_outer=True)),
    "UE": ("UE", "spinnet-UE-o1-df0c79b22d3f.json", lambda: build_UE(NOMINAL[0], with_outer=True)),
    "UB": ("UB", "spinnet-UB-o1-458a39365261.json", lambda: build_UB(NOMINAL[1], with_outer=True)),
    "pairs9": ("UB", "spinnet-UB-o1-33d95284ebb7.json", lambda: trotter_v2_circuit("pairs9", NOMINAL[1], with_outer=True)),
}


@functools.lru_cache(maxsize=None)
def enc():
    return SpinNet()


def _cert(prov_extra=None, **top):
    d = {"schema": "su2plaq-cert-1", "circuit_id": "spinnet-UE-o1-000000000000", "gates": [[1, 2]], "phase": {"m": [0, 0]},
         "provenance": {"git_commit": "aaaaaaa", "export_seconds": 0.5, "alpha_nominal": 0.37, "float_phase_spread": 0.0}}
    d.update(top)
    d["provenance"].update(prov_extra or {})
    return d


def _write(p, d):
    p.write_text(json.dumps(d, separators=(",", ":")))
    return p


def test_same_certificate_ignores_only_per_run_provenance(tmp_path):
    old = _write(tmp_path / "old.json", _cert())
    assert LE.same_certificate(old, _write(tmp_path / "a.json", _cert({"git_commit": "bbbbbbb", "export_seconds": 9.0})))
    # any other difference, in provenance or in the checked content, is a different certificate
    assert not LE.same_certificate(old, _write(tmp_path / "b.json", _cert({"alpha_nominal": 0.38})))
    assert not LE.same_certificate(old, _write(tmp_path / "c.json", _cert({"float_phase_spread": 1e-16})))
    assert not LE.same_certificate(old, _write(tmp_path / "d.json", _cert(phase={"m": [1, 0]})))
    assert not LE.same_certificate(old, _write(tmp_path / "e.json", _cert(gates=[[1, 3]])))
    assert not LE.same_certificate(tmp_path / "missing.json", old)
    (tmp_path / "bad.json").write_text("{not json")
    assert not LE.same_certificate(tmp_path / "bad.json", old)


@pytest.fixture(scope="module")
def lean_ready():
    LE.checker_exe()
    return True


@pytest.mark.parametrize("label", sorted(COMMITTED))
def test_certify_keeps_committed_certificate_byte_identical(label, tmp_path, monkeypatch, lean_ready):
    """Re-certifying a committed circuit at a different commit leaves the existing file untouched (bytes and mtime), still
    `certified`, and leaves no pending file behind."""
    kind, name, build = COMMITTED[label]
    src = LE.CERT_DIR / name
    dst = tmp_path / name
    shutil.copy2(src, dst)
    before, mtime = dst.read_bytes(), dst.stat().st_mtime_ns
    monkeypatch.setattr(LE.C, "_git_commit", lambda: "fffffff")     # a commit that differs from the recorded one
    r = LE.certify(build(), enc(), kind, *NOMINAL, 1, out_dir=tmp_path)
    assert r["status"] == "certified", r
    assert r["cert_path"] == str(dst)
    assert dst.read_bytes() == before and dst.stat().st_mtime_ns == mtime
    assert dst.read_bytes() == src.read_bytes()
    assert sorted(p.name for p in tmp_path.iterdir()) == [name]       # the pending export was removed


def test_certify_replaces_a_stale_file_with_different_content(tmp_path, lean_ready):
    """The keep-rule never hides a wrong file: a file at the content address whose checked content differs (here the
    phase exponents) is replaced by the fresh export, which is then certified."""
    kind, name, build = COMMITTED["UE"]
    d = json.loads((LE.CERT_DIR / name).read_text())
    d["phase"]["m"] = [d["phase"]["m"][0] + 1, d["phase"]["m"][1]]
    _write(tmp_path / name, d)
    r = LE.certify(build(), enc(), kind, *NOMINAL, 1, out_dir=tmp_path)
    assert r["status"] == "certified", r
    fresh = json.loads((tmp_path / name).read_text())
    assert fresh["phase"] == json.loads((LE.CERT_DIR / name).read_text())["phase"] != d["phase"]
    assert sorted(p.name for p in tmp_path.iterdir()) == [name]
