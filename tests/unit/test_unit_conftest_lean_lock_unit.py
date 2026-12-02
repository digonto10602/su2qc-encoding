"""Regression (reports/fixes, lean unit isolation): tests/unit/conftest.py runs `lean_mathlib` tests first and alone.

An inner pytest run (`-n 3`, xdist) on a scratch copy of the conftest: a marked test records whether any other test was running
while it ran.  Without the conftest the marked test overlaps the others (the inner run fails); with it, it is collected first
and never overlaps."""
import pathlib
import shutil
import subprocess
import sys
import textwrap

CONFTEST = pathlib.Path(__file__).with_name("conftest.py")

INNER = textwrap.dedent('''
    import os, pathlib, time
    import pytest

    LOG = pathlib.Path(__file__).with_name("events.log")

    def _ev(kind, name):
        with open(LOG, "a") as fh:
            fh.write(f"{time.time():.6f} {kind} {name}\\n")

    def _active(me):
        started, ended = set(), set()
        for line in LOG.read_text().splitlines():
            _, kind, name = line.split()
            (started if kind == "start" else ended).add(name)
        return sorted(started - ended - {me})

    @pytest.mark.parametrize("k", range(12))
    def test_plain(k):
        _ev("start", f"plain{k}")
        time.sleep(0.4)
        _ev("end", f"plain{k}")

    @pytest.mark.lean_mathlib
    def test_heavy():
        _ev("start", "heavy")
        try:
            seen = set(_active("heavy"))
            for _ in range(10):
                time.sleep(0.1)
                seen |= set(_active("heavy"))
            assert not seen, f"other tests ran beside the heavy one: {sorted(seen)}"
        finally:
            _ev("end", "heavy")

    @pytest.mark.parametrize("k", range(12))
    def test_plain_after(k):
        _ev("start", f"after{k}")
        time.sleep(0.4)
        _ev("end", f"after{k}")
''')


def _inner(tmp_path, with_conftest):
    d = tmp_path / ("with" if with_conftest else "without")
    d.mkdir()
    (d / "pytest.ini").write_text("[pytest]\nmarkers =\n    lean_mathlib: test marker\n")
    (d / "test_inner.py").write_text(INNER)
    if with_conftest:
        shutil.copy(CONFTEST, d / "conftest.py")
    run = lambda *a: subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", *a], cwd=d,
                                    capture_output=True, text=True, timeout=300)
    collected = [l for l in run("--collect-only").stdout.splitlines() if "::" in l]
    return run("-p", "xdist", "-n", "3"), collected


def test_lean_mathlib_tests_run_first_and_alone(tmp_path):
    r, collected = _inner(tmp_path, with_conftest=True)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    assert collected[0].endswith("test_heavy"), collected[:3]


def test_without_the_conftest_the_heavy_test_overlaps(tmp_path):
    """Control: the inner check does detect overlap (so the test above is not vacuous)."""
    r, collected = _inner(tmp_path, with_conftest=False)
    assert r.returncode != 0 and "other tests ran beside the heavy one" in r.stdout, r.stdout[-3000:]
    assert not collected[0].endswith("test_heavy")
