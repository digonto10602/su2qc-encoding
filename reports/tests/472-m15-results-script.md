# Report 472 — M15 step 15.9: `scripts/m15_results.py` (mode: step)

Date 2026-12-03. Git commit of the real tree when written: `c649857` (the dry-run clone is at `40ad574`, the commit current when I started; the script and its unit file are the uncommitted builder files). Plan in force: `prompts/504-jmax1-m15-lsh-compression.md` §4, §5 (15.9), §6 (G1–G4). Related: reports/tests/465, 468.

## Commands
```
tools/pytest-safe -n 4 tests/unit/test_m15_results_unit.py tests/unit/test_j1_wrap_unit.py tests/unit/test_j1_wrap_loop_unit.py
git clone -q . scratch/tester-m15clone            # throw-away clone; the two builder files copied in
tools/run-capped python scripts/m15_results.py --root <clone> --reuse-archive-verdicts     # stop false -> refusal
(clone stop.json edited: stop=true, reason=max_rounds)
tools/run-capped python scripts/m15_results.py --root <clone>                              # fresh full evaluation (run twice: 55 s, 41 s)
tools/pytest-safe -n 1 tests/acceptance/m15/test_j1_wrap_gate.py   # inside the clone: G1-G4 against the script's output
three refusal probes in the clone (stale pin, stale stop headline, tampered seed program)
```
Raw copy of the clone's output: `results/tester/472/clone-compressed-seed-only.json` (seed-only loop, stop faked, NOT a real result; seeds trial 0, angle_set 20261107, generality 20261110).

## Results
| check | expected | got | tol | verdict |
|---|---|---|---|---|
| unit tests (3 files) | all pass | 76 passed in 62.9 s | - | PASS |
| refuses when stop.json stop=false | error, no file | RuntimeError "loop has not ended...", no `compressed.json` | - | PASS |
| run with stop faked true, fresh evaluation | succeeds | 41-55 s wall, peak RSS 1.50 GiB, headline = r00-seed-000 | - | PASS |
| core CX (pin / M13 entry) | 812 | 812 | exact | PASS |
| seed = wrapped CX | 1316 = 812 + 2 x 252 | 1316 (round-000.json best_key[0] = 1316) | exact | PASS |
| overhead / native gain | 504 / 0 | 504 / 0 | exact | PASS |
| headline robust key vs round-000 | [1316, 421842, 0, 1033807, 42] | identical | exact | PASS |
| $\bar T$ | 421842/20 = 21092.1 | 21092.1 (sem 17.2, 20 pairs) | 1e-9 | PASS |
| fresh verdicts at 3 angle pairs | ok, certified, error <= 1e-10 | total_error 4.7e-13, 3.8e-13, 5.7e-13; Gauss 0; 650 inputs | 1e-10 | PASS |
| split error at $\beta=0.61$ | 0.67-0.68 | 0.67483 | - | PASS |
| general (M14) row | 51 078 CX, $\bar T$ 76 696.4 | 51 078 / 76 696.4 (re-counted via `build_step`) | exact | PASS |
| acceptance G1-G4 on the script's output (clone, stop faked) | 4 pass | 4 passed in 47 s | - | PASS |
| refuse: stale pin (robust_key edited) | RuntimeError | "pin file differs from the rule ... new pin" | - | PASS |
| refuse: stale stop headline | RuntimeError | "stale stop state" | - | PASS |
| refuse: tampered program, fresh mode | RuntimeError | "program file differs from the archived sha256" | - | PASS |
| refuse: tampered program, `--reuse-archive-verdicts` | RuntimeError | no refusal, file written (marked dry_run) | - | note 2 |
| refuse: dirty git tree | RuntimeError unless allow flag | no refusal: WARNING printed, `compressed.json` written with `git_dirty: true` | - | FAIL (gap 1) |

## Fields required by the plan versus written
All keys of the §4 schema are written: `encoding, kind, jmax, provenance, core (= pin), headline{id, program_sha256, robust_key, t_mean, metrics{cx, qubits, n_rot, t_fixed, t_eps, depth_ct}}, summary, split_error_nominal, stop{reason, last_round, sessions}, general{cx, t_bar}`. Missing required fields: none (extras: t_mean_sem, verification, seed, archive_best, reduction, round_history).

## Refusal conditions: enforced and unit-tested?
| condition | enforced in code | unit-tested | probed in clone |
|---|---|---|---|
| stale pin | yes (`check_pin`, re-derive with `CORE.choose`) | yes | yes |
| stop false | yes | yes | yes |
| stale stop.json (round list, headline) | yes | yes | yes (headline) |
| wrapped-CX identity | yes (`check_summary`) | yes | - |
| headline CX < core CX | yes | yes | - |
| headline CX > seed CX | yes | yes | - |
| tampered program | fresh mode only (headline / archive best sha compared in `verify`); `Archive.load` strict does not check program hashes | no (it lives in `main`) | fresh yes; reuse mode no |
| dirty tree | NOT enforced (warning only) | no | confirmed |
| evaluator / spec hash drift of archive entries | yes (loop in `main`) | no | - |

## Findings
1. Gap 1: a dirty tree is not refused. The plan says "on a clean commit"; the brief says refuse unless an explicit allow flag. The script only warns and still writes a non-dry-run `compressed.json` with `git_dirty: true`. Acceptance G2 only checks `len(git_commit) >= 7`, so a dirty record would pass the gate. Guess: the builder treated it as a provenance warning. Suggested change for the builder: refuse unless `--allow-dirty` (or `--allow-running`), plus a unit test.
2. In `--reuse-archive-verdicts` mode a tampered headline program is not detected (mode is flagged `dry_run` in provenance; low severity). Only headline and archive-best programs are hash-checked by the script; the rest only by G2.
3. `main()` refusals (tampered program, hash drift, unrankable, seed count) have no unit test; the pure helpers are well tested on synthetic data and the real flow is covered by the clone run plus G1-G4.
4. The stop check trusts `stop.json`: it compares the round list and the last headline, but does not recompute `stop_state`. An entry added after the last round that leaves the headline unchanged would not be flagged. Low severity.

## Real tree
After my run `git status` shows only the two builder files (plus the coordinator's own round files); no `results/j1/lsh/compressed.json` exists in the real tree. I did not touch `results/compress/lsh_j1/` or `compress/archive/lsh_j1/`. The clone stays at `scratch/tester-m15clone` (gitignored); only one capped process ran at a time.

## Verdict: FAIL (one required refusal, the dirty tree, is missing); numbers and all other checks PASS
