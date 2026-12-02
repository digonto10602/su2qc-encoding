"""tests/unit: tests that make Lean import Mathlib run alone (reports/fixes, "lean unit isolation").

Why.  `lake env lean F` on a file that imports `Su2Plaq` (every `lean/Su2Plaq/*.lean` does `import Mathlib`) keeps about
2 GiB of memory-mapped Mathlib .olean pages in use.  Measured alone (scratch/leaniso/cap_exp.sh, olean pages evicted first)
under a memory cap of 3 GiB / 2.5 GiB / 2 GiB / 1.5 GiB the same lemma check takes 6.0 / 10.9 / 23.5 / 69.7 s.  The full
suite (`tools/pytest-safe -n 8 tests/unit`) runs in the 11 GiB su2qc.slice where the 8 workers and their subprocesses hold
6-8 GiB of anonymous memory (not reclaimable: no swap) with multi-GiB transient spikes, so those file pages are the only
thing the kernel can reclaim: the Mathlib import thrashed (303-406 s, 85 M file refaults) and the 120 s lemma budget expired
in three tests in every full run, while they passed alone or in subsets.

What.  Tests marked `lean_mathlib`
  1. are moved to the front of the collection, so that they start while the workers are still small, and
  2. under xdist take an EXCLUSIVE cross-worker lock while every other unit test holds a SHARED one, so no other unit test
     (no allocation spike, no page-cache churn) runs while Mathlib is being imported.
A turnstile lock gives the exclusive request priority (flock alone would let a stream of shared holders starve it).
The tests themselves, their inputs and their time budgets are unchanged.
"""
from __future__ import annotations

import contextlib
import fcntl
import os
import pathlib
import tempfile

import pytest

MARK = "lean_mathlib"
_HERE = pathlib.Path(__file__).resolve().parent


def pytest_configure(config):
    config.addinivalue_line("markers", f"{MARK}: runs `lake env lean` on a file that imports Su2Plaq / Mathlib; runs alone "
                                       "(tests/unit/conftest.py)")


def _in_unit(item) -> bool:
    return _HERE in pathlib.Path(str(item.path)).resolve().parents


def pytest_collection_modifyitems(session, config, items):
    first = [it for it in items if _in_unit(it) and it.get_closest_marker(MARK)]
    if first:
        ids = {id(it) for it in first}
        items[:] = first + [it for it in items if id(it) not in ids]


def _lock_dir(config) -> pathlib.Path | None:
    """Per-run directory shared by the xdist workers of one run; None without xdist (nothing runs beside a test then)."""
    uid = os.environ.get("PYTEST_XDIST_TESTRUNUID")
    if not hasattr(config, "workerinput") or not uid:
        return None
    d = pathlib.Path(tempfile.gettempdir()) / f"su2plaq-unit-locks-{uid}"
    d.mkdir(exist_ok=True)
    return d


@contextlib.contextmanager
def _flock(path: pathlib.Path, mode: int):
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, mode)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    d = _lock_dir(item.config) if _in_unit(item) else None
    if d is None:
        yield
        return
    gate, rw = d / "gate.lock", d / "rw.lock"
    if item.get_closest_marker(MARK):
        with _flock(gate, fcntl.LOCK_EX), _flock(rw, fcntl.LOCK_EX):     # wait for the running tests, block new ones
            yield
    else:
        with _flock(gate, fcntl.LOCK_SH):                                 # turnstile: wait while an exclusive test is queued
            pass
        with _flock(rw, fcntl.LOCK_SH):
            yield
