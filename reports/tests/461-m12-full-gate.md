# Report 461 — M12 milestone gate, tester mode `full`

- Date: 2026-12-02
- Target commit: `26d3dc2` (M12 results regenerated). Live tree HEAD at the end of the run: `84a1733` (master) — see "Tree drift" below.
- Prompt in force: `prompts/500-jmax1-plan.md`. Lock on disk: **acceptance-v25** (the caller said v24; v25 = v24 + m13/m14 only, see check 9).
- Related: reports/tests/455, 456 (M12 step reports, PASS). Numbered 461 because 457 was taken by another agent (m14-steps-0-3).
- Raw numbers: `results/tester/457_m12_full_gate.json` (name kept from the original assignment).
- Machine: omnicommander, 20 cores, 31 GiB. Other agents were running (load average 5 -> 17); no OOM kill, no worker lost.

## Verdict: FAIL (unit suite: 3 Lean lemma tests fail in every full-suite run; all acceptance PASS)

## Tree drift (read first)
The repository was NOT static while I ran. Between 12:09 and 13:30 other agents committed on the same working tree
(`acceptance-v25` lock 12:09; M14 steps 12:16-12:55; M13 steps 12:25-13:19; checkout of `master` at 13:19; docs/paper history strip 13:28).
Consequences:
- Acceptance m0-m8 ran 11:05-12:45, mostly before any src change. The only change to an existing src file in `26d3dc2..HEAD` is a 2-line edit in
  `src/su2plaq/j1/evaluate.py` (`>> 16` -> `>> enc.n_data`; identical for the 16-qubit spinnet code); everything else is new `src/su2plaq/j1/{lsh,lsh_circuits}.py`, `j1/compress/*`, `scripts/m14_results.py`.
- m9-m12 and the first unit run ran after 12:45 on a tree that already contained those additions.
- To remove this ambiguity I re-ran **m12** and the **full unit suite** in an isolated `git worktree` at exactly `26d3dc2` (since removed). Results below.
- Also seen: a unit test (one of the spinnet cert/loop tests) rewrites `results/spinnet/certs/spinnet-step-o1-b0a415d9322f.json` on every run (it happened in 3 separate runs). I restored it with `git checkout` each time; `git status` of the live tree is clean now apart from another agent's untracked `compress/ideation/spinnet_j1.md`.

## Commands
```
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
tools/pytest-safe -n 3 -q tests/acceptance/m2                 # run FIRST and ALONE
tools/pytest-safe -n 8 -q tests/acceptance/<m>                # m0 m1 m2c m3 m3x m4 m5 m5x m6 m7 m8 m9 m10 m11 m12, sequentially, no -m filter (slow included)
tools/pytest-safe -n 8 -q -rfE tests/unit                     # live tree; again in worktree @26d3dc2 with -vv --tb=short
tools/pytest-safe -n 8 -vv -rf --tb=short tests/unit -k "lean or cert"
tools/pytest-safe -n 8 tests/unit/test_{registry,spinnet_loop,rishon_compress_baselines,lean_project,lean_round}_unit.py
tools/pytest-safe -q <the 3 failing unit ids>                  # alone
python -m pytest --collect-only -q tests/acceptance ; python tools/check_lock.py ; ~/.claude/bin/acceptance-check
git worktree add --detach <scratch>/wt 26d3dc2 ; (m12 + unit there)
```

## Results

| # | check | expected | got | tolerance | PASS/FAIL |
|---|---|---|---|---|---|
| 1 | acceptance m0 | all pass | 34 passed, 19 s | tests' own | PASS |
| 1 | m1 | all pass | 22 passed, 146 s | | PASS |
| 1 | m2 (alone, `-n 3`) | all pass | 46 passed, 116 s | | PASS |
| 1 | m2c | all pass | 28 passed, 38 s | | PASS |
| 1 | m3 (incl. Lean) | all pass | 24 passed, 17 s | | PASS |
| 1 | m3x | all pass | 4 passed, 9 s | | PASS |
| 1 | m4 | all pass | 19 passed, 40 s | | PASS |
| 1 | m5 | all pass | 56 passed, 2157 s (36 min) | | PASS |
| 1 | m5x | all pass | 8 passed, 33 s | | PASS |
| 1 | m6 | all pass | 33 passed, 3223 s (54 min) | | PASS |
| 1 | m7 | all pass | 29 passed, 22 s | | PASS |
| 1 | m8 | all pass | 33 passed, 173 s | | PASS |
| 1 | m9 | all pass | 28 passed, 1531 s (26 min) | | PASS |
| 1 | m10 | all pass | 10 passed, 248 s | | PASS |
| 1 | m11 | all pass | 33 passed, 134 s | | PASS |
| 1 | m12 (live tree) | all pass | 49 passed, 162 s | | PASS |
| 1 | m12 (isolated worktree @26d3dc2) | all pass | 49 passed, 168 s | | PASS |
| 1 | total m0-m12 | 0 failed, 0 pending, 0 skipped/xfail | 456 passed, 0 failed, 0 skipped, 0 xfailed | | PASS |
| 2 | `tests/unit`, live tree | 0 failed | 1357 passed, **3 failed**, 1169 s | | FAIL |
| 2 | `tests/unit`, worktree @26d3dc2 | 0 failed | 1262 passed, **3 failed**, 1351 s | | FAIL |
| 3 | collect-only | clean | 527 collected (m13+m14 included), no errors | | PASS |
| 3 | `tools/check_lock.py` | OK | `LOCK OK` | | PASS |
| 3 | `acceptance-check` | PASS | `PASS: tests/acceptance matches acceptance-v25` | | PASS |
| 4 | `results/j1/spinnet/{UE,UB,step}.json` provenance | commit 484d3c8, git_dirty false | all three: `git_commit: 484d3c8`, `git_dirty: false`, seeds angle_set 20261107 / tests 20261104; `git diff 484d3c8 HEAD` adds only the three JSONs | | PASS |

Notes on check 3/9: the caller wrote acceptance-v24; the lock now on disk is v25 (commit 49395ed, 12:09), which adds only `tests/acceptance/m13`, `m14` and `tests/unit/test_j1_unit.py`; m0-m12 acceptance files are unchanged by it.

## The three unit failures (Lean lemma checks)
Failing in BOTH full runs, same three tests, at ~97 % of the run:
```
FAILED tests/unit/test_lean_project_unit.py::test_program_lemma_files
  E AssertionError: {'status': 'failed', 'file': '.../001-x.lean', 'theorems': ['fact_a','fact_b'], 'axioms_ok': False, ...}   (line 89, expected 'proved')
FAILED tests/unit/test_lean_project_unit.py::test_lemma_files_with_side_effects_or_no_theorem
  E AssertionError: assert 'failed' == 'proved'                                                                               (line 120)
FAILED tests/unit/test_lean_round_unit.py::test_round_lean_default_records_certificate_and_lemma_check
  E AssertionError: assert ('failed' == 'proved' ...                                                                          (line 35)
```
The `message` field of the result dict (which would say timeout vs. Lean error) is cut off by pytest's repr truncation even with `-vv`; I could not capture it from the full-run output.
Facts that narrow it (all measured):
- alone: `3 passed in 64.7 s`.
- `-n 8` on `-k "lean or cert"`: 267 passed, 210 s.
- `-n 8` on the 3 non-Lean-named files that touch lean/ (registry, spinnet_loop, rishon_compress_baselines) + the two failing files: 95 passed, 99 s.
- 8 concurrent direct calls to `lemmas.check_program_lemmas` (same text as the test, timeout 120 s) under load average ~17: all `proved`, 7.0-8.1 s each. So plain CPU load / 120 s timeout is not obviously the cause.
- Fails in the whole-suite run only, on two different trees (live and `26d3dc2` worktree; in the worktree `lean/.lake` was a symlink to the live build, so the worktree run is not fully independent for Lean).
Guess (label: guess): some earlier test in the full suite leaves state that breaks `lake env lean` for a later lemma check (e.g. stale/partial `lean/.lake` build artefact, a leftover `lean/Lemma_*.lean`/`AxiomCheck_86496.lean` (the latter is an untracked, gitignored leftover dated 2026-11-16), or a lake lock held by a concurrent test). This is a test-isolation issue, not a physics error; no physics result depends on it, but the gate rule says unit tests must PASS, so I report FAIL and leave the decision to the coordinator.

## Memory and timing
- Measured only coarsely: sampled `su2qc.slice` `MemoryCurrent` every 5 s and system `free`. The slice number saturates at 11.0 GiB (the per-job cap; it counts page cache), so it is an upper bound, not RSS. No `systemd` OOM kill, no worker lost, every stream finished.
- System-wide used memory peaked at 22.8 GiB (during m5; includes other agents' ~10 GB and the planner); during m2 at `-n 3` alone: 12.97 GiB system used, slice 10.98 GiB (cap 11 G, not exceeded in a way that killed anything).
- Total acceptance wall: about 8 800 s (2 h 27 min), dominated by m6 (54 min), m5 (36 min), m9 (26 min). Unit: 19.5 min (live), 22.5 min (worktree).

## Not run / caveats
- No new tests added. Per-worker RSS not measured (no `/usr/bin/time` on this machine).
- m13/m14 acceptance tests (locked in v25) were not part of this gate and were not run.
