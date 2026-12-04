# Report 478 — M17 steps 17.10 / 17.11: `scripts/m17_results.py` and `scripts/m17_direct_check.py` (mode: step)

Date 2026-12-04. Real-tree commit `fa51174` (the four builder files are still untracked). Plan in force: `prompts/505` §4-§6 (rows 17.10, 17.11). Related: `reports/tests/472` / `473` (M15 analogue: dirty-tree refusal, loop-state cross-check), `reports/tests/477` (M17 steps 3-6).

## Commands
```
tools/pytest-safe -n 4 tests/unit/test_m17_results_unit.py tests/unit/test_m17_direct_check_unit.py
pytest --collect-only -q tests/acceptance ; python tools/check_lock.py ; ~/.claude/bin/acceptance-check
git clone -q . scratch/tester-m17clone ; copy the 4 builder files ; fake results/compress/kslink_j1/stop.json (stop true, reason no_gain) ; commit in the clone only -> 5d808e3
tools/run-capped python scripts/m17_results.py --root <clone>                         # fresh mode, clean tree
tools/run-capped python results/tester/m17-results-scripts/run_gates_on_clone.py <clone> g2 g3 g4   # the locked check_g2/g3/g4 functions with root = clone
tools/run-capped python scripts/m17_direct_check.py --root <clone> --jobs 2 --chunks 0,7            # partial direct check, 2 of 19 chunks
tools/run-capped python results/tester/m17-results-scripts/dense_norm_check.py                       # independent dense 2-norm of the partial E
python results/tester/m17-results-scripts/g5_partial.py <clone>                                     # locked check_g5 minus the 3 completeness asserts, on the partial record
tools/run-capped bash results/tester/m17-results-scripts/probes.sh ; probes2.sh                    # refusal probes in the clone
```
The real tree was not written (only this report and `results/tester/m17-results-scripts/`). `results/compress/kslink_j1/` and `compress/archive/kslink_j1/` untouched. One capped process at a time. The locked tests take `root` from a fixture fixed to the real tree, so I called their `check_g2..g4` functions with `root = clone` (the test file itself is unchanged; the driver is in `results/tester/m17-results-scripts/`).

## Results
| check | expected | got | tol | verdict |
|---|---|---|---|---|
| 2 unit files | all pass | 48 passed in 6.6 s (30 + 18) | - | PASS |
| collect-only acceptance | 647, clean | 647 collected | - | PASS |
| `check_lock.py`, `acceptance-check` | OK | LOCK OK; matches acceptance-v27 | - | PASS |
| clean-clone fresh run | writes file, `gate_record` true, git state of the clone | written; `git_commit 5d808e3`, `git_dirty false`, `gate_record true`; wall 94 s, peak RSS 1.52 GiB | - | PASS |
| headline = round-3 state | r03-F1-transcoder-003, key [1548, 562802, 0, 1214808, 46] | identical; 1548 CX, 46 qubits, 433 rot, 1042 T fixed | exact | PASS |
| summary | core 812, wrapped 2756, headline 1548, gain 1208, overhead 736 | 812 / 2756 / 1548 / 1208 / 736 | exact | PASS |
| $\bar T$ | 562802/20 = 28140.1 | 28140.1 (sem 17.2) | 1e-9 | PASS |
| fresh verdicts at 3 pairs | total_error <= 1e-10, gauss bound <= 1e-10 | total 3.69e-12, 3.42e-12, 3.79e-12 (pruning 2.88e-12 each; the plan quoted 7.9e-12 for the seed); gauss bound 1.48e-11, 1.37e-11, 1.52e-11 | 1e-10 | PASS |
| reduction vs M16 general | 52518 CX, T-bar 79448.4 | CX 0.9705, T-bar 0.6458 | 1e-12 | PASS |
| locked G2 on the clone output | pass | `check_g2` PASS (95 s) | - | PASS |
| locked G3 (second engine) | pass | `check_g3` PASS (10 s) | 1e-10 | PASS |
| locked G4 | pass | `check_g4` PASS (2 s) | - | PASS |
| partial direct check, 2 chunks | runs, workers in subprocesses, partial file | `compressed_direct_check_partial.json`, `complete: false`; chunk walls 71 s and 127 s, worker peak RSS 0.58 / 1.03 GiB; 2 min 28 s wall for the two chunks on 2 jobs | - | PASS |
| partial: error, Schur, leak | error <= Schur; Schur + leak <= 1e-10 | error 7.60e-14, Schur 3.30e-13, Frobenius 4.56e-12, leak 0, dropped quadrature 2.17e-12; composition total_error 3.69e-12 | 1e-10 | PASS |
| honesty of `error` (independent) | `error` = exact $\|E\|_2$ | dense Gram eigenvalue of the same E (4096 columns): 7.604918e-14; script `error` 7.604910e-14 (relative diff 1.0e-6); raw ARPACK svds 7.604025e-14 (1.2e-4 below exact, clamped up by the chunk norm); phase fitted identical | 1e-6 rel | PASS |
| locked `check_g5` on the partial record (without the 3 completeness asserts) | pass | passes: error <= Schur, Schur + leak <= 1e-10, error <= 2 total_error + dropped + 1e-12, `certificate` flag equals the formula | - | PASS |
| refusal: dirty tracked file | RuntimeError, no file | "git tree under --root is dirty ..." exit 1, no file | - | PASS |
| `--allow-dirty` (+ reuse) | writes, not a gate record | `git_dirty true, gate_record false, dirty_allowed true, dry_run true` | - | PASS |
| refusal: loop not stopped | RuntimeError; `--allow-running` writes a dry run | RuntimeError "stop false"; `--allow-running`: `gate_record false, dry_run true` | - | PASS |
| refusal: stale stop (round list short) | RuntimeError | "stop.json lists rounds [0,1,2], round files are [0,1,2,3]" | - | PASS |
| refusal: stale stop (headline id differs) | RuntimeError | "stop.json headline r02-F2-relaxed-002 ... differs from the archive headline r03-F1-transcoder-003" | - | PASS |
| refusal: stale pin | RuntimeError | "the pin file differs from the rule of prompts/505 §2.6 ... (fields ['robust_key'])" | - | PASS |
| refusal: attempts line from a later round | RuntimeError | "attempts from round 4, later than the last round 3" | - | PASS |
| refusal: archive entry from a later round | RuntimeError | "archive entries ['r04-F2-fake-004'] are from a round later than the last round 3" | - | PASS |
| refusal: hash drift (entry stamped with a wrong evaluator hash) | RuntimeError | "archive entry r03-F2-relaxed-003 is invalid or stale (evaluator / spec hash differs ...)" | - | PASS |
| refusal: tampered headline program, fresh mode | RuntimeError | "r03-F1-transcoder-003: program file differs from the archived sha256", no file | - | PASS |
| tampered headline program, `--reuse-archive-verdicts` | (not required) | not detected; file written with `dry_run true` (same as M15, dry run only) | - | known, not a failure |

## Reading of the two scripts against §5 and G2-G5
- 17.10: the record has every field G2-G4 read (`encoding, kind, jmax, provenance, core (= pin), evaluator_sha256, spec_sha256, headline{id, robust_key, t_mean, metrics, core_calls, verification{total_error, method, ...}}, summary, split_error_nominal, stop{reason, last_round, sessions}, general{cx, t_fixed, n_rot, qubits, t_bar, basis_change_cx, source}, reduction`), confirmed by running the locked G2/G3/G4 functions on the output. Nothing numeric is typed into the script: pin re-derived with `core.choose`, headline from `loop.headline`, summary from `loop.summary_numbers`, M16 counts re-counted from `build_step`.
- Refusals all fire and are covered both by unit tests (`test_main_refuses_*`, 8 of them) and by my end-to-end probes above. Provenance is read once, first, from the tree under `--root`, so a dirty real tree does not poison a clean clone (and vice versa).
- 17.11, error estimate: `error` = ARPACK `svds` of the whole $E$, clamped into $[\max_{\rm chunk}\|E_c\|_2,\ \min(\text{Schur},\text{Frobenius})]$. The lower end is a genuine lower bound of $\|E\|_2$ (a column block cannot have a larger norm than the full matrix) and the upper end a genuine upper bound, so the clamp only moves the estimate toward the truth. The reported `error` is therefore an honest value (measured: within $10^{-6}$ relative of the exact dense 2-norm on the 2-chunk partial), but it is not itself a certified bound.
- Which quantity decides pass/fail: the exit status 3 and the `error_plus_leak_le_tol` flag use `error_schur + leak` (rigorous Schur bound) against $10^{-10}$; the `certificate` flag uses `error_schur + leak + dropped_quadrature`. Only the "composition bound is honest" test, $\text{error}\le 2\,\text{total\_error}+\text{dropped}+10^{-12}$, uses the estimate `error`; that is what locked G5 specifies (it asks for `res["error"]`), and the observed margin is about 50 (7.6e-14 against 3.7e-12 + 2.2e-12).

## Observations (not failures)
1. Only 2 of 19 chunks were run, as instructed. The final assembly step (`svds` on the full 38 416 x 38 416 sparse $E$) was exercised on 38 416 x 4 096 only; its cost on the full matrix is untested here (the M16 analogue ran it).
2. Cost per chunk: 71 s and 127 s (chunk 7 has fewer, longer amplitudes: 25 983 vs 65 251 stored amplitudes; so chunk time varies). Extrapolating from two samples (about 99 s mean) gives roughly 31 core-minutes for all 19 chunks, i.e. about 16-20 min with `--jobs 2`; the plan's estimate for the seed was 1 847 core-seconds. Worker peak RSS 1.03 GiB max (fits the 11 G cap with 2 workers + parent).
3. The direct check has no dirty-tree refusal of its own: it records `git_dirty` and sets `gate_record` false unless the tree is clean, the run complete and `compressed.json` is itself a gate record. It does not look at `stop.json`; the staleness protection is that it demands the live headline id, program hash, core hash, evaluator hash and spec hash to equal the ones in `compressed.json`. This is consistent with the plan (G5 reads the record and compares with the headline) and was not required to refuse more.
4. When a refusal probe adds a fake archive entry, `loop.headline` writes new keys into the tracked `robust.json` of the clone (same remark as report 473). In the real flow the cache is full after `loop stop`.
5. The faked stop (reason `no_gain`, `streak 0`, sessions 9) is not the real final state; the round-4 run will change headline/robust files, so `compressed.json` must be regenerated from the final commit and the 19-chunk direct check run against that headline (the chunk cache key is content-based, so only a changed circuit forces recomputation).

## Real tree
`git status`: the four untracked builder files, `results/tester/m17-results-scripts/` (driver scripts, probe scripts, raw JSON: `clone-compressed-faked-stop.json`, `clone-direct-partial-chunks-0-7.json`, `dense_norm_check.json`) and this report. `results/j1/kslink/` contains no `compressed*.json`. The clone `scratch/tester-m17clone` (gitignored) remains, with its own cache `scratch/tester-m17clone/scratch/m17_direct`. Not run: the full 19-chunk direct check and the tests G5 against a complete record (it needs the complete run; the partial form passes).

## Verdict: PASS (48 unit tests, locked G2/G3/G4 pass on the clone output, G5 logic passes on the partial record, all required refusals verified end to end)
