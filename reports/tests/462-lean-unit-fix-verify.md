# Tester report 462 — verification of the Lean-unit-isolation fix (reports/fixes/002)

- Date: 2026-12-02; commit `ce6259b` plus the uncommitted working-tree fix (src/su2plaq/lean/project.py, tests/unit/conftest.py, 4 edited + 2 new unit-test files, doc-only CLAUDE.md / tools comments)
- Prompt in force: `prompts/500-jmax1-plan.md` (jmax=1 track; unit-suite gate of M12)
- Mode: step. Related: `reports/tests/461-m12-full-gate.md` (the FAIL this addresses), `reports/fixes/002-lean-unit-isolation.md`
- Raw outputs: `results/tester/462/` (`targeted.txt`, `full1.txt`, `full2.txt`, `hashes.txt`, `collect_lock.txt`, `oldproject_regression.txt`, `certs_before.md5`). No stochastic tests involved (no seeds).
- Machine: omnicommander, 20 cores, 31 GiB; load average 14-19 during the runs because compression proposers were evaluating in the same 11 GiB `su2qc.slice`.

## Commands
```
graphify update . ; graphify query/affected "lake"
PYTHONPATH=src python -c "from su2plaq.compress import provenance as P; print(P.EVALUATOR_FILES, P.code_hash())"
PYTHONPATH=src python -c "from su2plaq.j1.compress import registry as R; print(R.code_hash('spinnet_j1'))"
tools/pytest-safe -n 4 tests/unit/test_lean_project_unit.py tests/unit/test_lean_round_unit.py tests/unit/test_lean_subprocess_group_unit.py tests/unit/test_unit_conftest_lean_lock_unit.py tests/unit/test_spinnet_loop_unit.py
tools/pytest-safe -n 8 -rfE --durations=12 tests/unit      # twice
pytest --collect-only -q tests/acceptance ; python tools/check_lock.py ; ~/.claude/bin/acceptance-check
git worktree add --detach <scratchpad>/wt462 HEAD   # old project.py, new regression test copied in; removed afterwards
```

## Results
| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| diff review: three originally failing tests | only `@pytest.mark.lean_mathlib` added | exactly that (5 marker lines in total, incl. 2 other Mathlib tests); no timeout (600 / 120 s), assertion or input changed | none | PASS |
| conftest cannot skip/deselect | no skip/xfail/deselect | hooks only reorder `items` (`first + rest`, same set) and take flocks around `pytest_runtest_protocol`; applies to items under `tests/unit` only | none | PASS |
| `project.lake()` interface | same return type and exceptions | still returns `CompletedProcess` (text mode), raises `subprocess.TimeoutExpired` with partial output; callers (build, print_axioms, rishon/spinnet `lean_eval`, `check_hb`, `checker_exe` x2) exercised by the unit suite | none | PASS |
| `lean/project.py` in `EVALUATOR_FILES` | not a member | 21 files, none under `lean/`; also absent from `j1 registry.evaluator_files('spinnet_j1')` | exact | PASS |
| shared `code_hash()` | `99663fa6…2b3e37` | `99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37` | exact | PASS |
| `code_hash('spinnet_j1')` (`su2plaq.j1.compress.registry`) | `e5412ae9…94082` | `e5412ae996aa8434551b71d4cfa2a906695be19a484969acad7855c95dd94082` | exact | PASS |
| targeted 5 files, `-n 4` | all pass | 65 passed, 0 failed, 197.9 s (lemma test 42.6 s under load) | none | PASS |
| full unit suite, run 1, `-n 8` | all pass | 1365 passed, 0 failed, 2 warnings (pre-existing fork DeprecationWarning), 821.9 s | none | PASS |
| full unit suite, run 2, `-n 8` | all pass | 1365 passed, 0 failed, 2 warnings, 838.6 s | none | PASS |
| tracked results after run 1 and run 2 | no modified tracked file | `git status --short results/` shows only untracked `results/tester/462/`; `md5sum -c` of the 7 `results/spinnet/certs/*.json` (list taken before): 0 mismatches both times | exact | PASS |
| `pytest --collect-only -q tests/acceptance` | 527, clean | 527 tests collected, no errors | exact | PASS |
| `python tools/check_lock.py` | OK | LOCK OK | | PASS |
| `~/.claude/bin/acceptance-check` | PASS | PASS: matches acceptance-v25 | | PASS |
| regression tests catch the old code (throwaway worktree at HEAD, old `project.py`, `run_group` absent) | `test_lean_subprocess_group_unit` fails | 2 failed (`test_lake_timeout_kills_the_child_processes_too`: "child ... still running (orphaned)"; `test_lemma_check_timeout_leaves_no_lean_process_and_no_temp_file`), 1 passed (interface test, as expected) | | PASS |
| worktree cleanup | removed | `git worktree remove` done; absent from `git worktree list`; the orphaned `sleep 300` that the old code left behind was killed by hand | | PASS |

## Observations (not failures)
- Memory: cgroup scope peaks from the journal were 8.4 G (targeted run), 9.1 G (full run 1) and 10.7 G (full run 2) against the 11 G cap, with other proposer jobs sharing the slice. No OOM kill or "out of memory" line was found for these runs. The suite sits close to the cap, as the fixer noted.
- Lock cost: the first-test `setup` of three workers shows 172-375 s (`test_rishon_compress_replay_unit::test_replay_record_and_backup` 319 s / 375 s, `test_compress_replay_unit::test_record_schema_backup_and_hashes` 219 / 210 s, `test_rishon_results_unit::test_quick_result_files[UE]` 185 / 172 s in run 1 / run 2). This is the wait on the exclusive Mathlib lock (counted as setup), longer than the fixer's 1-2 min because the machine was loaded. Total wall time 822 s and 839 s, versus 1390 s before the fix (fix report run A) — different load, so not an exact comparison.
- The conftest protects one pytest run only (lock directory per `PYTEST_XDIST_TESTRUNUID`); a second concurrent pytest stream in the slice is not covered (the fixer's own caveat).
- `lean/AxiomCheck_86496.lean` is an old untracked leftover (2026-11-16), not produced by these runs.
- `-p no:cacheprovider` was used; tests/independent was not collected.

## Verdict
PASS. 0 failures, 0 pending; new failures vs. report 461: none (the three Lean failures and the tracked-certificate rewrite are gone).
