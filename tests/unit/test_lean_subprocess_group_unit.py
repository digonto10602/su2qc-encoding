"""Regression (reports/fixes, lean unit isolation): a `lake` call that times out must not leave its children running.

`lake env lean F` runs `lean` as a CHILD of `lake`.  `subprocess.run(timeout=...)` killed only `lake`, so the `lean` child was
orphaned and kept running (holding its mapped Mathlib pages and a CPU) after the lemma check had already returned "timeout";
in the memory-capped full unit run this made the next Mathlib-importing checks time out too.  A fake `lake` on PATH (no Lean
needed) spawns a long-lived child and waits for it, exactly like `lake env lean`.
"""
import os
import pathlib
import subprocess
import time

import pytest

from su2plaq.lean import lemmas, project


def _alive(pid: int) -> bool:
    try:
        state = pathlib.Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    except (FileNotFoundError, ProcessLookupError, IndexError):
        return False
    return state != "Z"


def _wait_dead(pid: int, seconds: float = 10.0) -> bool:
    t0 = time.time()
    while time.time() - t0 < seconds:
        if not _alive(pid):
            return True
        time.sleep(0.05)
    return False


@pytest.fixture
def fake_lake(tmp_path, monkeypatch):
    """`lake` = shell script that starts `sleep 300` in the background (its child, like lean), records the child's pid, waits."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    pidfile = tmp_path / "child.pid"
    lake = bin_dir / "lake"
    lake.write_text(f'#!/bin/sh\nsleep 300 &\necho $! > "{pidfile}"\nwait\n')
    lake.chmod(0o755)
    real_env = project._env
    monkeypatch.setattr(project, "_env", lambda: {**real_env(), "PATH": str(bin_dir) + os.pathsep + real_env()["PATH"]})
    return pidfile


def _child_pid(pidfile: pathlib.Path) -> int:
    t0 = time.time()
    while not (pidfile.exists() and pidfile.read_text().strip()) and time.time() - t0 < 10:
        time.sleep(0.02)
    return int(pidfile.read_text())


def test_lake_timeout_kills_the_child_processes_too(fake_lake):
    with pytest.raises(subprocess.TimeoutExpired):
        project.lake(["env", "lean", "X.lean"], timeout=1.0)
    pid = _child_pid(fake_lake)
    try:
        assert _wait_dead(pid), f"child {pid} of the timed-out lake call is still running (orphaned)"
    finally:
        if _alive(pid):
            os.kill(pid, 9)


def test_lemma_check_timeout_leaves_no_lean_process_and_no_temp_file(fake_lake, tmp_path):
    prog = tmp_path / "001-x.py"
    prog.write_text("# program\n")
    (tmp_path / "001-x.lean").write_text("import Su2Plaq\n\ntheorem fact_a : (2 : Nat) + 2 = 4 := by decide\n")
    r = lemmas.check_program_lemmas(prog, timeout=1.0)
    assert r["status"] == "failed" and r["message"].startswith("timeout after"), r
    pid = _child_pid(fake_lake)
    try:
        assert _wait_dead(pid), f"lean child {pid} survived the lemma-check timeout"
    finally:
        if _alive(pid):
            os.kill(pid, 9)
    assert not list(project.LEAN_DIR.glob(f"Lemma_{os.getpid()}_*.lean"))


def test_lake_returns_output_and_returncode_like_subprocess_run(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "lake").write_text('#!/bin/sh\necho "out $1 $2"\necho "err" >&2\nexit 3\n')
    (bin_dir / "lake").chmod(0o755)
    real_env = project._env
    monkeypatch.setattr(project, "_env", lambda: {**real_env(), "PATH": str(bin_dir) + os.pathsep + real_env()["PATH"]})
    r = project.lake(["env", "lean"], timeout=30)
    assert isinstance(r, subprocess.CompletedProcess)
    assert (r.returncode, r.stdout, r.stderr) == (3, "out env lean\n", "err\n")
    assert r.args == ["lake", "env", "lean"]
