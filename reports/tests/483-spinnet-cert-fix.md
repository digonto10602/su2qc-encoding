# Tester report 483 — spinnet certificate-file rewrite fix (reports/fixes/004)

- Date: 2026-12-06
- Git commit: 44fc238 (fix uncommitted on top: `src/su2plaq/spinnet/lean_export.py`, `tests/unit/test_spinnet_cert_idempotent_unit.py`)
- Prompt in force: prompts/104 (spinnet track)
- Mode: step
- Related: reports/fixes/004-spinnet-cert-rewrite.md, reports/tests/481-m18-gate-full.md

## Diff review

`same_certificate(existing, fresh)` returns true only if `existing` is a file, both parse as JSON objects, and the two are equal
after removing `provenance.git_commit` and `provenance.export_seconds`. Every other key is compared, inside and outside
`provenance`. A missing file, an `OSError`/`ValueError`, or a non-dict gives false, which falls back to the old overwrite.
The one `except` is only for reading the *existing* file, and its fallback is overwrite, so it cannot hide a wrong certificate.
In `certify` the fresh export is unlinked only if `same_certificate` is true. In both branches `check_certificate(final)` runs,
so Lean checks the file that stays on disk. The kept file is byte-identical to the content the checker would read, because
`provenance` is not parsed by the checker (author's claim; not re-derived by me, but the mutation check below shows every
non-provenance change forces a rewrite). Other callers of `lean_export.certify`: only `spinnet.loop.lean_certify` (loop.py:554) and
the locked m3/m4 tests (graphify + grep). No unrelated track is affected (rishon/LSH/fuzzy use their own `lean_cert`/`lean` modules).

## Commands (all via `tools/pytest-safe` / `tools/run-capped`, one stream at a time, env `coding`, threads = 1)

1. `sha256sum results/spinnet/certs/*.json` (7 files) saved in `scratch/testercert/sha_before.txt` before any run.
2. `tools/pytest-safe -n 2 -q tests/acceptance/m4 -k "M4_L1 or M4_L2"`
3. `tools/pytest-safe -n 8 -q tests/acceptance/m3x tests/acceptance/m4`
4. `tools/pytest-safe -n 1 -q tests/acceptance/m3`
5. `tools/pytest-safe -n 8 -q tests/unit`
6. Old-source check: copy of `src/` in `scratch/testercert/oldroot2/` with `lean_export.py` = `git show HEAD:...`, run
   `tools/pytest-safe -q -o pythonpath=<oldroot2>/src tests/unit/test_spinnet_cert_idempotent_unit.py`
7. Mutation script `scratch/testercert/mutate.py` (copies of the UE certificate in temp dirs under `scratch/testercert/`).
8. `python tools/check_lock.py && ~/.claude/bin/acceptance-check`; `pytest --collect-only -q tests/acceptance`.

## Results

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| m4 `M4_L1 or M4_L2` | pass, certs untouched | 2 passed, 11.3 s | exact | PASS |
| `git status --short` after (2) | only 2 changed files + fix report | exactly those 3 lines | exact | PASS |
| sha256 of 7 certs after (2) | identical | identical | exact | PASS |
| m3x + m4 (slow included) | all pass | 23 passed, 30.5 s | exact | PASS |
| status / sha256 after (3) | as above | as above | exact | PASS |
| m3 alone (Lean) | all pass | 24 passed, 16.9 s | exact | PASS |
| status / sha256 after (4) | as above | as above | exact | PASS |
| unit suite | 1702 passed | 1702 passed, 500 s (8:20) | exact | PASS |
| status / sha256 after (5) | as above | as above | exact | PASS |
| new test file vs HEAD `lean_export.py` | fails | 5 failed, 1 passed (`AttributeError: no attribute same_certificate` for the synthetic test; byte/mtime assertion at test line 76 for UB, UE, pairs9, step; the stale-content test passes with old code, as it should) | exact | PASS |
| mutation: `phase.m[0] += 1` | rewritten, certified | rewritten, `certified` | exact | PASS |
| mutation: `provenance.alpha_nominal` 0.37 -> 0.38 | rewritten, certified | rewritten, `certified` | exact | PASS |
| mutation: `provenance.float_phase_spread` -> 0.5 | rewritten, certified | rewritten, `certified` | exact | PASS |
| mutation: drop last gate | rewritten, certified | rewritten, `certified` | exact | PASS |
| mutation: only `git_commit` / `export_seconds` changed | kept as is, certified | kept (bytes unchanged), `certified`, no pending file left | exact | PASS |
| `tools/check_lock.py`, `acceptance-check` | PASS | `LOCK OK`; `PASS: matches acceptance-v28` | exact | PASS |
| `pytest --collect-only -q tests/acceptance` | clean | 670 collected | exact | PASS |

In the mutation rows the last row's kept file still carries the tampered provenance (`zzzzzzz`, 99 s); that is the intended
rule (per-run keys are ignored on purpose).

PENDING: none. New failures vs. report 481: none. Tracked files rewritten by the runs: none (nothing to restore; before the fix
report 481 recorded 5).

## Notes (not failures)

- The fix leaves `spinnet.loop.lean_certify` ignoring `root` (documented in fixes/004 section 5): a brand-new seed circuit
  certified in a dry round would add an untracked file in `results/spinnet/certs/`. Not exercised by these tests.
- `scratch/testercert/` holds temp files (gitignored `scratch/`).

## Verdict

PASS.
