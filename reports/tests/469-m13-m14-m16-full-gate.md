# Report 469 — M13 + M14 + M16 milestone gate, tester mode `full`

- Date: 2026-12-03
- Target commit: `c7850ab` (HEAD at start and at end; no drift, see below)
- Prompt in force: `prompts/501` (M13), `prompts/502` (M14), `prompts/503` (M16); M15 `prompts/504` run for information only. Lock on disk: **acceptance-v26** (`acceptance-check` PASS).
- Related: reports/tests/461 (M12 full gate, procedure copied), 462, 468 (M13 steps 13.9-13.11), 457/459 (M14), 464/466 (M16), 465/467 (M15 steps)
- Raw logs: `results/tester/469/` (`progress.log`, one `.log` per folder, `summary.json`). Machine: omnicommander, 20 cores, 31 GiB, shared slice cap 11 GiB, nothing else running.

## Verdict: PASS

All acceptance folders m0-m14 and m16 pass (582 of 582, no skips/xfails). Unit suite 1473 of 1473. Lock check PASS. m15 has 4 failures, all EXPECTED-PENDING (nothing REAL). `test_M13_R1_results_file` passes on the committed `results/j1/spinnet/m13-compressed.json`.

## Tree drift
None. `git rev-parse --short HEAD` was `c7850ab` before every folder and after the last one (logged in `progress.log`). No commits, no new untracked files except `results/tester/469/`.
Side effect (restored with `git checkout results/spinnet/certs/`, not committed): the acceptance runs m3/m3x/m4 rewrite FIVE cert files, not just the one listed in the brief:
`results/spinnet/certs/spinnet-{UB-o1-33d95284ebb7, UB-o1-458a39365261, UE-o1-df0c79b22d3f, step-o1-066f66922ff8, step-o1-b0a415d9322f}.json`.
The only content change is one fragment of the embedded target text (word-diff shows `...-1.0))` becoming `...+1.0))`, 1 line changed per file; a sign string inside the serialised target). It first appeared after m3 (step-b0a4 only) and the other four after m4, so the writer is in the spinnet acceptance/lib path, not only a unit test. `git status` is clean now (apart from the new log folder).

## Commands
```
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
tools/pytest-safe -n 3 -q tests/acceptance/m2                      # first, alone
tools/pytest-safe -n 8 -q -rfEs tests/acceptance/<m>               # m0 m1 m2c m3 m3x m4 m5 m5x m6 m7 m8 m9 m10 m11 m12 m13 m14 m16 m15, sequential, no -m
tools/pytest-safe -n 8 -q -rfE tests/unit
python -m pytest --collect-only -q tests/acceptance
python tools/check_lock.py && ~/.claude/bin/acceptance-check
tools/pytest-safe -q -v tests/acceptance/m13 -k R1                 # single-id confirmation of M13_R1
```
(driver script ran these in order with the log/progress capture; `stop-state` NOT run.)

## Results per folder

| folder | expected | passed | failed | wall | verdict |
|---|---|---|---|---|---|
| m2 (alone, `-n 3`) | all pass | 46 | 0 | 90 s | PASS |
| m0 | all pass | 34 | 0 | 15 s | PASS |
| m1 | all pass | 22 | 0 | 59 s | PASS |
| m2c | all pass | 28 | 0 | 32 s | PASS |
| m3 (incl. Lean) | all pass | 24 | 0 | 8 s | PASS |
| m3x | all pass | 4 | 0 | 6 s | PASS |
| m4 | all pass | 19 | 0 | 29 s | PASS |
| m5 | all pass | 56 | 0 | 814 s | PASS |
| m5x | all pass | 8 | 0 | 8 s | PASS |
| m6 | all pass | 33 | 0 | 1272 s | PASS |
| m7 | all pass | 29 | 0 | 9 s | PASS |
| m8 | all pass | 33 | 0 | 109 s | PASS |
| m9 | all pass | 28 | 0 | 956 s | PASS |
| m10 | all pass | 10 | 0 | 77 s | PASS |
| m11 | all pass | 33 | 0 | 64 s | PASS |
| m12 | all pass | 49 | 0 | 65 s | PASS |
| **m13** | all pass | 30 | 0 | 257 s | PASS |
| **m14** | all pass | 41 | 0 | 109 s | PASS |
| **m16** | all pass | 55 | 0 | 117 s | PASS |
| m15 (informational) | see sorting | 19 | 4 | 30 s | 4 EXPECTED-PENDING, 0 REAL |
| `tests/unit` | 0 failed | 1473 | 0 | 392 s | PASS |

Acceptance totals: m0-m14 + m16 = 582 passed, 0 failed, 0 skipped, 0 xfailed; plus m15 23 collected = 605.
Cross-check with report 461: m0-m12 = 456 passed (same count), m13+m14 raise it to 527 (461 collected 527 then), m16 55 → 582, m15 23 → 605.

| other check | expected | got | PASS/FAIL |
|---|---|---|---|
| `pytest --collect-only -q tests/acceptance` | clean, 605 | 605 tests collected in 0.38 s, no errors | PASS |
| `python tools/check_lock.py` | OK | `LOCK OK` | PASS |
| `~/.claude/bin/acceptance-check` | PASS | `PASS: tests/acceptance matches acceptance-v26` | PASS |
| `test_M13_R1_results_file` (alone, -v) | pass | `1 passed, 29 deselected in 7.84 s` (also inside the m13 run) | PASS |
| R1 file provenance, `results/j1/spinnet/m13-compressed.json` | clean commit 80493cc | `git_commit: 80493cc`, `git_dirty: false`, seeds trial 0 / angle_set 20261107 / generality 20261110, command `tools/run-capped python scripts/m13_results.py`, timestamp 2026-12-03T06:09:30Z | PASS |
| R1 headline numbers | 812 CX, $\bar T$ 20 572.1 ± 17.2, 50 q | `r07-F3-valueflags-007`: cx 812, t_bar 20572.1, sem 17.22, qubits 50, $T_{\rm fixed}=418$, 321 rotations, angle-linear; reduction vs general step: CX ×0.984, $\bar T$ ×0.730 | PASS |
| memory | no OOM kill / lost worker | none in any log | PASS |

## m15 sorting (prompts/504; steps 15.6+ intentionally not built)
19 of 23 pass: all of `test_j1_wrap_machinery.py` (R1, R2, C1, C2, B1, E1 x2, E2 x7, E3, E4, E5, L1, L2). The 4 failures are the whole of `test_j1_wrap_gate.py` and all raise a missing-file assertion:

| test | failing assertion (from `m15.log`) | class |
|---|---|---|
| `test_M15_G1_core_pin` | `missing compress/specs/lsh_j1-core.json` (the pinned core, written once after tag milestone-13) | EXPECTED-PENDING (needs the pinned core) |
| `test_M15_G2_archive_summary_and_live_headline` | `missing compress/specs/lsh_j1-core.json` | EXPECTED-PENDING (pinned core + M15 rounds) |
| `test_M15_G3_second_engine` | `missing compress/specs/lsh_j1-core.json` | EXPECTED-PENDING (pinned core) |
| `test_M15_G4_before_after` | `missing results/j1/lsh/compressed.json` | EXPECTED-PENDING (M15 results file) |

REAL m15 failures: **none**. Note the pinned core may only be written after tag `milestone-13` (test G1 asserts this), so these four stay red until this gate is tagged.

## Failures
None that count. (Guess-free: every m15 failure is a missing-file assertion for an artifact that the plan creates after this gate.)

## Notes for the coordinator
- Unit suite was green here (1473/1473, 392 s) versus the 3 Lean failures seen in 461; consistent with the reports/fixes/002 fix verified in 462.
- m5 (814 s), m6 (1272 s), m9 (956 s) were all much faster than in 461 (2157 s, 3223 s, 1531 s), likely because the machine was otherwise idle; no benchmark conclusion should be drawn from these.
- The cert-file rewrite side effect is broader than briefed (5 files, from m3/m4 acceptance as well as unit tests). Someone should decide whether the writer should skip identical-content or whether the committed certs should be regenerated; it does not affect any verdict.
- Raw numbers: `results/tester/469/summary.json`; logs: `results/tester/469/*.log`.
