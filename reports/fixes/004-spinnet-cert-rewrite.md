# Fix 004 — spin-network certificate files rewritten by every acceptance run

- Date: 2026-12-06
- Git commit: 44fc238 (fix uncommitted on top)
- Prompt in force: prompts/104-spinnet-m4-plan.md (spinnet track)
- Related: reports/tests/481-m18-gate-full.md ("Tracked files rewritten by the run"), earlier gates with the same note
  (e.g. reports/tests/474, 461); reports/fixes/002 (an earlier, similar isolation fix for a unit test, `test_spinnet_loop_unit`).

## 1. The failure

This is not a failing test. It is a side effect: after a full acceptance run, `git status --short` showed 5 modified tracked files:

```
results/spinnet/certs/spinnet-UB-o1-33d95284ebb7.json
results/spinnet/certs/spinnet-UB-o1-458a39365261.json
results/spinnet/certs/spinnet-UE-o1-df0c79b22d3f.json
results/spinnet/certs/spinnet-step-o1-066f66922ff8.json
results/spinnet/certs/spinnet-step-o1-b0a415d9322f.json
```

Testers restored them with `git checkout --` at every gate.

## 2. Reproduction (smallest selection)

All tests were run with `tools/pytest-safe`, with no other test job running.

| selection | time | files rewritten |
|---|---|---|
| `tests/acceptance/m4/test_spinnet_compress_lean.py -k M4_L1` | 3.5 s | `UB-…33d9`, `UB-…458a`, `UE-…df0c`, `step-…b0a4` |
| `tests/acceptance/m4/test_spinnet_compress_lean.py -k M4_L2` | 11.4 s | `step-…066f`, `step-…b0a4` |

`tests/acceptance/m3/test_spinnet_lean.py::test_M3_L3_…` certifies the same `build_step(0.37, 0.61, 1, with_outer=True)`
circuit as M4_L1, so it rewrites `step-…b0a4` too. Together these runs account for all 5 files.

The diff of each rewritten file is in the `provenance` object only (the provenance object is metadata about the export run:
which commit, how long, which nominal angles). Example for `spinnet-UB-o1-33d95284ebb7.json`:

```
< "provenance":{"git_commit":"d5d306b", ..., "export_seconds":0.08199024200439453}}
> "provenance":{"git_commit":"44fc238", ..., "export_seconds":0.023954391479492188}}
```

`scratch/certfix/export_diff.py` exports the 4 circuits of M4_L1 to a scratch directory and compares them key by key with the
committed files. The only differing top-level key is `provenance`, and inside it only `git_commit` and `export_seconds` differ.
`float_phase_spread` (the spread of the fitted global phase over the three angle pairs, $\le 1.1\times10^{-16}$) is identical.

## 3. Hypotheses and experiments

| # | hypothesis | experiment | result |
|---|---|---|---|
| H1 | the locked tests call `spinnet.lean_export.certify` without `out_dir`, so certificates go to the default `CERT_DIR = results/spinnet/certs/` (tracked) | read the calls: m3 `test_spinnet_lean.py:129,135`; m4 `test_spinnet_compress_lean.py:82–101` call `LE.certify(...)` without `out_dir`; M4_L2 → `seed_round(root=tmp_path, lean=True)` → `spinnet.loop.lean_certify` (`loop.py:554`) → `certify(...)` without `out_dir`, so `root` is ignored for certificates | **confirmed**: these are the writers |
| H2 | the writer is not deterministic: per-run fields go into the file | export diff above | **confirmed**: `provenance.git_commit` (current HEAD) and `provenance.export_seconds` (wall time) change on every run; everything the checker reads is identical |
| H3 | non-deterministic serialisation (key order, float repr, absolute paths) | same diff: byte-level differences only inside these two values | **rejected** |
| H4 | a unit test writes into the tracked directory | all unit callers pass `tmp_path` (`test_spinnet_lean_cert_unit.py`, `test_spinnet_loop_unit.py` monkeypatches `CERT_DIR`, reports/fixes/002) | **rejected** |

## 4. Root cause

`certify` (`src/su2plaq/spinnet/lean_export.py`) always moves the fresh export onto the content-addressed path
`<out_dir>/<circuit_id>.json`, where $\text{circuit\_id} = \text{spinnet-}\langle\text{kind}\rangle\text{-o}\langle\text{order}\rangle\text{-}\mathrm{sha256}(\text{gates})[:12]$.
The fresh export carries per-run provenance (`git_commit`, `export_seconds`). The locked m3/m4 tests use the default
`out_dir`, which is the tracked `results/spinnet/certs/`. So every run replaced a committed certificate with an equivalent
one that records a different commit and timing.

This does more than make noise. Two of the files (`step-…b0a4`, `step-…066f`) are cited by the archive entries
`compress/archive/spinnet/entries/r00-seed-000.json` and `r00-seed-001.json`. Theorem files such as
`lean/certs/spinnet-best-step.lean` pin the sha256 of the certificate they embed. Rewriting a cited certificate with a new
commit falsifies the record of where it was produced and breaks any pinned hash.

The tests are locked and must call `certify` this way, so the fix belongs in the writer.

## 5. Fix (source only)

`src/su2plaq/spinnet/lean_export.py`:

- L652–676 (new): `_PER_RUN_PROVENANCE = ("git_commit", "export_seconds")` and `same_certificate(existing, fresh)`.
  `same_certificate` returns true only if `existing` is a file and the two JSON objects are equal after these two provenance
  keys are removed. Every other key must match, both inside `provenance` and outside it (gates, states, target, base,
  phase, circuit_id, …). If the existing file is missing or unreadable, it returns false and the old overwrite behaviour
  applies.
- L700–703 in `certify`: if `same_certificate(final, pending)` is true, the pending export (a temporary file this call just
  created) is unlinked and the existing file is kept byte for byte. Otherwise the pending file replaces `final` as before.
  The Lean checker then runs on `final` in both cases. The content it checks is identical to the fresh export, because the
  checker does not read `provenance` (no `provenance` field is parsed under `lean/Su2PlaqCert/`).
- Docstring of `certify` updated.

Nothing the tests verify changes. Status, schema, `circuit_id`, states, target blocks, phase and checker hash are as before.
A file at the content address whose checked content differs is still replaced and re-checked; see the regression test below.

What is not changed (a recommendation for the planner/coordinator, not done here): `spinnet.loop.lean_certify` ignores
the round's `root`, so `seed_round(root=tmp_path, lean=True)` still certifies into the repository's
`results/spinnet/certs/`. With this fix that is harmless for circuits already committed, but a new seed circuit would add
an untracked file there. Fixing it needs a hook-interface change (an `out_dir`/`root` argument, as `lsh.loop.lean_certify`
already has), which touches the registry shared by all tracks.

## 6. Regression test

`tests/unit/test_spinnet_cert_idempotent_unit.py` (6 tests):

- `test_same_certificate_ignores_only_per_run_provenance`: synthetic certificates. A different commit or timing counts as
  the same certificate. A different `alpha_nominal`, `float_phase_spread`, phase or gate counts as a different one. A
  missing file and malformed JSON both give false.
- `test_certify_keeps_committed_certificate_byte_identical[step|UE|UB|pairs9]`: copies each committed certificate into
  `tmp_path`, monkeypatches `C._git_commit` to `"fffffff"`, and calls `certify(..., out_dir=tmp_path)`. It asserts
  `certified`, the same bytes and the same `st_mtime_ns` (modification time in nanoseconds), and that no pending file is left.
- `test_certify_replaces_a_stale_file_with_different_content`: a copy with tampered phase exponents is replaced by the
  fresh export, which is certified.

Before the fix (HEAD version of `lean_export.py`): **5 failed, 1 passed** (3.1 s). After: **6 passed** (2.6 s).

## 7. Verification (after the fix)

All runs used `tools/pytest-safe` in the `coding` environment with `OMP/OPENBLAS/MKL_NUM_THREADS=1`. No two test streams ran
at the same time. `git status --short` was checked after each run.

| command | result | tracked certificates rewritten |
|---|---|---|
| `tools/pytest-safe -q tests/unit/test_spinnet_cert_idempotent_unit.py` | 6 passed, 2.6 s (HEAD source: 5 failed, 1 passed) | none |
| `tools/pytest-safe -q tests/acceptance/m4/test_spinnet_compress_lean.py -k "M4_L1 or M4_L2"` (the reproducing selection) | 2 passed, 20.6 s | **none** (before the fix: all 5) |
| `tools/pytest-safe -n 8 -q tests/unit` | 1702 passed, 453 s (1696 before + 6 new) | none |
| `tools/pytest-safe -n 8 -q tests/acceptance/m3x tests/acceptance/m4` (slow tests included; 23 collected) | 23 passed, 30.6 s | none |
| `tools/pytest-safe -n 1 -q tests/acceptance/m3` (alone, Lean) | 24 passed, 17.0 s | none |
| `python tools/check_lock.py && ~/.claude/bin/acceptance-check` | `LOCK OK`; `PASS: tests/acceptance matches acceptance-v28` | — |
| `pytest --collect-only -q tests/acceptance` | 670 tests collected, clean | — |

After all runs, `git status --short` shows only the intended changes: `M src/su2plaq/spinnet/lean_export.py`,
`?? tests/unit/test_spinnet_cert_idempotent_unit.py`, `?? reports/fixes/004-spinnet-cert-rewrite.md`. The reproduction step
rewrote the certificates before the fix; they were restored with `git checkout -- results/spinnet/certs/`. `graphify update .` was run.
No locked test, tolerance or skip was touched.

## 8. Verdict

**FIXED.** The root cause was the writer: `certify` replaced content-addressed certificate files with re-exports that
carried per-run provenance. The fix is in source, and the locked tests are unchanged. A follow-up (optional, interface change):
give `spinnet.loop.lean_certify` an `out_dir`/`root` argument so dry rounds under `tmp_path` do not certify into the repository
at all (section 5).
