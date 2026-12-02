# Fix report 002 — Lean lemma unit tests fail only in the full unit suite (memory thrash + orphaned `lean`), and a unit test rewrites a tracked certificate

- Date: 2026-12-02
- Commit at start: `be51f08`; tree HEAD when written: `2696903` (other agents committed M13/M14 work meanwhile; none of their files is touched here). Not committed (coordinator commits after the tester).
- Prompt in force: `prompts/500-jmax1-plan.md`
- Related: `reports/tests/461-m12-full-gate.md` (the gate FAIL this fixes); `notes/STATUS.md` "Known issues" / log 2026-12-02 (earlier sightings under load).
- Raw data (gitignored scratch): `scratch/leaniso/` — `lean.jsonl`, `lean2.jsonl` (every `lake` call: test, start, duration, return code, output tail), `mem2.jsonl`, `mem3.jsonl` (2 s samples of the pytest cgroup), `cap_sweep*.txt`, `run1.txt`, `run2.txt`, `full1.txt`, `full2.txt`; scripts `leanlog.py` (pytest plugin, `-p leanlog`), `sampler.py`, `one_lemma.py`, `cap_exp.sh`, `attrib.py`, `memsum.py`.

## 1. The failure
`tools/pytest-safe -n 8 tests/unit` failed in every full run, while the same three tests passed alone and in subsets:
- `tests/unit/test_lean_project_unit.py::test_program_lemma_files`
- `tests/unit/test_lean_project_unit.py::test_lemma_files_with_side_effects_or_no_theorem`
- `tests/unit/test_lean_round_unit.py::test_round_lean_default_records_certificate_and_lemma_check`

Second symptom: `results/spinnet/certs/spinnet-step-o1-b0a415d9322f.json` (tracked) was rewritten by every run.

## 2. Reproduction and the hidden message
The result dict's `message` was cut off in pytest's output, so I wrapped `su2plaq.lean.project.lake` and `lemmas.check_program_lemmas` from a scratch pytest plugin (`-p leanlog`; no test edited) and reran the full suite (run A, unchanged code): **3 failed, 1357 passed, 1390 s**. All three messages were

    timeout after 120 s

The `lake` log for the worker that ran them (times in s from session start, `scratch/leaniso/lean.jsonl`):

| test | Lean call | start | duration |
|---|---|---|---|
| `test_print_axioms_real_and_unknown` | `lake env lean AxiomCheck_*.lean` (`import Su2Plaq`) | 67 | **405.8 s** (budget 600 s, passed) |
| `test_polish_rules_table_and_theorems` | same | 473 | **303.1 s** (budget 600 s, passed) |
| `test_program_lemma_files` | `lake env lean Lemma_*.lean` (`import Su2Plaq`) | 776 | > 120 s, timeout |
| `test_lemma_files_with_side_effects_or_no_theorem` | same | 897 | > 120 s, timeout |
| `test_round_lean_default_...` | same (via `round._check_lemmas`) | 1031 | > 120 s, timeout |

Over the same period, every `lake env lean` call that does **not** import Mathlib (Su2PlaqCert / SpinNet / Rishon checks) took 2–5 s, and the `lake build` calls took 1.5–5 s. Every `lean/Su2Plaq/*.lean` starts with `import Mathlib`, so `import Su2Plaq` loads all of Mathlib.

## 3. Hypotheses and experiments

**H1 — timeout under load: page-cache thrashing of the Mathlib `.olean` files inside the memory cap. CONFIRMED (primary cause).**
- *Cap sweep* (`scratch/leaniso/cap_exp.sh`, alone, inside `su2qc.slice` via `tools/run-capped`; all `.olean` pages first evicted with `posix_fadvise(DONTNEED)` so they are charged to the test's own cgroup). The exact lemma text of `test_program_lemma_files`, 300 s budget:

  | memory cap $M$ | wall time | file refaults | status |
  |---|---|---|---|
  | 11 GiB | 7.1 s | 0 | proved |
  | 8 GiB | 8.2 s | 0 | proved |
  | 5 GiB | 6.4 s | 0 | proved |
  | 3 GiB | 6.0 s | 0 | proved |
  | 2.5 GiB | 10.9 s | 13 763 | proved |
  | 2 GiB | 23.5 s | 854 326 | proved |
  | 1.5 GiB | 69.7 s | 7 587 454 | proved |

  So the check needs about $2.2$–$2.5$ GiB of memory headroom (peak charged 2.2–2.5 GiB). Below that, wall time grows steeply ($t(1.5\,\mathrm{GiB})/t(3\,\mathrm{GiB}) \approx 12$). (A "refault" is a page the kernel evicted and then had to read back from disk.)
- *What the full suite leaves.* `tools/pytest-safe` runs pytest in one scope of `su2qc.slice`, capped at `MemoryMax=11G`. The slice unit file `~/.config/systemd/user/su2qc.slice` also says `MemoryMax=11G`; it was lowered from 24G on 2026-11-16 (STATUS log), and CLAUDE.md still says 24G. With no swap, anonymous memory (heap) cannot be reclaimed, so the kernel can only evict file pages. Measured in the pytest scope during the failing runs (`scratch/leaniso/mem2.jsonl`, run B):
  - anon was 5.5–7.9 GiB while the Mathlib imports ran, and the scope stayed at 10.5–10.75 GiB of 11 GiB;
  - file refaults rose from 4.6 k (t = 90 s) to 9.36 M (t = 240 s) while one `print_axioms` was running;
  - at the end of run A, the scope's counters were `workingset_refault_file` = 85.2 M (about $85.2\times10^6 \times 4\,\mathrm{KiB} \approx 325$ GiB re-read from disk) and 1.73 M major faults.
  - Several test files cause multi-GiB transient anon growth: per-worker RSS increments matched to the tests running at that moment (`attrib.py`) give `test_fuzzy_verify` 5.2 GiB, `test_compress_replay_unit` 3.4 GiB, `test_compress_evaluate_unit` 2.5 GiB, `test_evaluator_unit` 2.0 GiB (cumulative growth, an upper bound).
- Alone or in subsets the workers are small, the headroom is above 2.5 GiB, and the tests pass. That explains "passes alone / in subsets, fails in the full suite, at about 97 % of the run", and why the gate tester's 8 direct concurrent calls outside the cap all passed in 7–8 s.

**H2 — orphaned `lean` after a timeout. CONFIRMED (amplifier).** `subprocess.run(["lake", ...], timeout=...)` kills only `lake`, but `lake env lean F` runs `lean` as a **child** process. In run A, after `test_lemma_files_with_side_effects_or_no_theorem` had already returned "timeout", `lean Lemma_1490775_87473374.lean` (pid 1600747, RSS 1.17 GB) was still running, with its parent pid now 1561 (the systemd user manager). It competed for the same pages and CPU with the next test's `lean`. Regression tests (§5) fail on the old code: the child of a timed-out fake `lake` survives.

**H3 — shared Lean build dir / lake lock contention / stale artefacts. REFUTED.** No `lake build` ran during the slow calls. The slow `lake env lean AxiomCheck` calls exited with rc 0 (or with the expected rc 1 for the deliberately unknown name), i.e. they were just slow, not broken. Mathlib-free Lean calls in the same window were normal (2–5 s). The messages say "timeout", not an elaboration error.

**H4 — leftover lemma files, environment variables, cwd, xdist ordering of state. REFUTED.** Temp names are per-pid (`Lemma_<pid>_<hash>.lean`, `AxiomCheck_<pid>.lean`) and are deleted in `finally`. The only leftover, `lean/AxiomCheck_86496.lean` (2026-11-16, untracked), is never imported. Ordering matters only through *when* the Mathlib import happens relative to the workers' memory growth (H1).

**Fix with H2 only (run B, `scratch/leaniso/run2.txt`): still 3 failed.** `print_axioms` took 380 s and 265 s, then three 120 s timeouts. The orphans were gone (each `lean` disappeared within 2 s of its timeout), which shows H1 is the primary cause.

**Certificate rewrite — separate cause, CONFIRMED.** The mtime watcher plus the checker log show that `tests/unit/test_spinnet_loop_unit.py::test_real_spinnet_certificate_goes_through_the_shared_certify` calls the real exporter `spinnet.lean_export.certify`, whose default `out_dir` is the module constant `CERT_DIR = results/spinnet/certs/` (checker invoked on `/…/results/spinnet/certs/spinnet-step-o1-b0a415d9322f.json`, t = 39454.8). The other tests that "saw" the change were on other workers. This is not the same bug as the Lean failures.

## 4. Root cause
1. **Primary (environment × test scheduling).** One Lean process importing `Su2Plaq` (hence all of Mathlib) needs about 2.2–2.5 GiB of reclaimable `.olean` page cache. In the full `-n 8` unit run, the 8 workers and their subprocesses hold 5.5–9.3 GiB of non-reclaimable anon memory (no swap) inside the 11 GiB `su2qc.slice`. Whenever a Mathlib-importing test runs mid-suite, its pages are evicted continuously, the import takes 265–406 s instead of 6 s, and the 120 s lemma budget expires. The code under test is correct.
2. **Secondary (code bug in `su2plaq.lean.project.lake`).** On a timeout only `lake` was killed and its `lean` child was orphaned, which made the following Lean checks slower still.
3. **Certificate rewrite (test isolation).** One unit test wrote its certificate into the exporter's default, tracked directory.

## 5. Fix (diff summary)
Nothing in `EVALUATOR_FILES` or the frozen j1/spinnet files was touched. No test input, tolerance or time budget changed: the lemma checks keep their 120 s and `print_axioms` keeps its 600 s.
- `src/su2plaq/lean/project.py` (not hashed): new `run_group(cmd, cwd, env, timeout)`. It starts the command in its own process group (`start_new_session=True`); on a timeout, or any interruption, it SIGKILLs the whole group (`os.killpg`) and then raises `subprocess.TimeoutExpired` with the partial output, as `subprocess.run` does. `lake()` uses it; its return type and exceptions are unchanged for all callers (`build`, `print_axioms`, `lemmas`, the rishon/spinnet `lean_eval` and `check_hb` helpers, `checker_exe`). There is no group kill after a normal exit, because the pid may already be reused then.
- `tests/unit/conftest.py` (new): marker `lean_mathlib`. Marked tests (a) are moved to the front of the collection, so they start while the workers are small, and (b) under xdist hold an exclusive cross-worker `flock` while every other unit test holds a shared one. A turnstile lock gives the exclusive request priority. The result: no other unit test runs while Mathlib is imported. Lock files live in `$TMPDIR/su2plaq-unit-locks-<PYTEST_XDIST_TESTRUNUID>/` (per run). Without xdist nothing is locked. The hooks apply to items under `tests/unit` only; the acceptance suite is unaffected.
- `tests/unit/test_lean_project_unit.py` (4 tests) and `tests/unit/test_lean_round_unit.py` (1 test): `@pytest.mark.lean_mathlib` on the five tests that run `lake env lean` on a file importing `Su2Plaq`. These are the only five slow Lean calls in the logs.
- `tests/unit/test_spinnet_loop_unit.py::test_real_spinnet_certificate_goes_through_the_shared_certify`: `monkeypatch.setattr(lean_export, "CERT_DIR", tmp_path / "certs")`, plus an assert that the certificate was written there. It still uses the real compiled checker.

## 6. Regression tests
- `tests/unit/test_lean_subprocess_group_unit.py`
  - `test_lake_timeout_kills_the_child_processes_too`: a fake `lake` on PATH starts a child and waits; after `project.lake(..., timeout=1)` the child must be dead.
  - `test_lemma_check_timeout_leaves_no_lean_process_and_no_temp_file`: the same through `lemmas.check_program_lemmas`, with status `failed`, message "timeout after", and no `Lemma_<pid>_*.lean` left behind.
  - `test_lake_returns_output_and_returncode_like_subprocess_run`: the interface is unchanged.
  - **Before the fix** (old `project.py` in a throwaway `git worktree` at HEAD): 2 failed, 1 passed (the child survived: `_wait_dead(1683992)` was False). **After:** 3 passed (2.0 s).
- `tests/unit/test_unit_conftest_lean_lock_unit.py` (inner pytest `-n 3` on a scratch copy of the conftest):
  - `test_lean_mathlib_tests_run_first_and_alone`: the marked test is collected first and no other test runs beside it.
  - `test_without_the_conftest_the_heavy_test_overlaps`: control showing that the same inner suite does detect overlap without the conftest, i.e. it fails without the fix.
  - Both pass (16.7 s together with the next item).
- `test_real_spinnet_certificate_goes_through_the_shared_certify` now asserts that the certificate went to `tmp_path`. Before the fix it wrote the tracked file; after, the md5 of all `results/spinnet/certs/*.json` is unchanged.

## 7. Results after the fix
Same command as the gate, `tools/pytest-safe -n 8 -rfE --durations=12 tests/unit`. The machine was shared with three compression proposers running evaluator jobs in the same slice.

| run | result | wall | tracked certs |
|---|---|---|---|
| before (run A, instrumented) | 3 failed, 1357 passed | 1390 s | rewritten |
| H2 fix only (run B, instrumented) | 3 failed | ~1200 s | rewritten |
| **after, full run 1** | **1365 passed, 0 failed** | **831 s** | unchanged (md5 check) |
| **after, full run 2** | **1365 passed, 0 failed** | **716 s** | unchanged (md5 check) |

In full run 1 (`scratch/leaniso/mem3.jsonl`), the five Mathlib checks ran in the first ~100 s, each `lean` alive for ≤ 6 s. Only 16 file refaults occurred in the first 70 s and 46.5 k in the whole run (vs 85.2 M before). The suite's anon later peaked at 9.30 GiB, which is why a Mathlib import late in the run cannot fit. Other checks: `-n 8` on `test_lean_project_unit.py` + `test_lean_round_unit.py`: 13 passed (lemma test 17.7 s, `print_axioms` 12.5 s). `pytest --collect-only -q tests/acceptance`: 527 collected, clean. Collecting the whole `tests/` tree shows 3 errors that predate this fix and are unrelated: two `tests/independent/*` scripts run at import (and `tests/independent/lean_2l4/{gates_test,r2/lower_test}.py` write `gt-*.json` / `low-*.json` into the cwd when collected — I deleted the 15 files my collect-only created), and the basename `test_fuzzy_circuits.py` exists in both `tests/unit` and `tests/acceptance/m9`.

### 7.1 Second full run
`scratch/leaniso/full2.txt`: `1365 passed, 2 warnings in 716.42s` (the 2 warnings are the existing fork DeprecationWarning in `test_robust_atomic_unit.py`); `md5sum -c` on `results/spinnet/certs/*.json`: unchanged. `graphify update .` run after the code changes.

## 8. Verdict and notes for the coordinator
**FIXED.**
- Cost of the fix: the Mathlib phase pauses the other 7 workers for about 1–2 min at the start of the unit run. The run was still faster overall (831 s vs 1390 s), because the 300–400 s thrashing imports are gone.
- Remaining exposure (not a code bug; recommendation only): the full unit suite peaks at 9.3 GiB of anon in an 11 GiB slice that other su2qc jobs share. A further-growing suite, or a second pytest stream in the slice at the same time (the lock is per run), can bring back thrashing or OOM kills (OOM = the kernel killing a process when the memory cap is hit). CLAUDE.md says the slice is 24G but it is 11G (a known inconsistency, STATUS 2026-11-30). If the heavy unit files listed in H1 keep growing, consider `-n 4`, as STATUS 2026-11-16 prescribed for 11G.
- The `lake` group-kill also protects the compression loop: a proposer's lemma file that times out no longer leaves a `lean` process behind.
