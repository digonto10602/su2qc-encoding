# Report 473 — M15 step 15.9 re-verification of `scripts/m15_results.py` (mode: step)

Date 2026-12-03. Real-tree commit `8a29036` (builder files still uncommitted); clone `scratch/tester-m15clone2` made from `8a29036`, plus one local commit `f379baf` in the clone only (builder files + faked `stop.json`: stop true, reason no_gain). Plan: `prompts/504` §4-§6. Previous report: `reports/tests/472-m15-results-script.md` (FAIL: no dirty-tree refusal).

## Commands
```
tools/pytest-safe -n 4 tests/unit/test_m15_results_unit.py tests/unit/test_j1_wrap_unit.py tests/unit/test_j1_wrap_loop_unit.py
git clone -q . scratch/tester-m15clone2; copy the 2 builder files; fake stop.json; git commit (clone only)
tools/run-capped python scripts/m15_results.py --root <clone2>            # clean tree, fresh full evaluation
tools/pytest-safe -n 1 tests/acceptance/m15/test_j1_wrap_gate.py          # in the clone: G1-G4
probes in the clone: dirty tree, --allow-dirty (+ --reuse-archive-verdicts), extra archive entries, attempts line, index.json
```
Raw output of the clean clone run (seed + 3 round-1 candidates, stop faked, NOT a real result): `results/tester/473/clone2-compressed-faked-stop.json`.

## Results
| check | expected | got | tol | verdict |
|---|---|---|---|---|
| 3 unit files | all pass | 84 passed in 61 s (was 76) | - | PASS |
| clean clone, fresh mode | writes file, `gate_record` true | written, `gate_record: true`, `git_dirty: false`, commit `f379baf` (git state read from the clone, while the real tree is dirty), 55 s, peak RSS 1.49 GiB | - | PASS |
| headline vs round-001.json | r01-F1-transcoder-001, key [994, 20784, 51506, 42] | identical; robust key [994, 414322, 0, 1029490, 42] | exact | PASS |
| summary | core 812, wrapped 1316, headline 994, gain 322, overhead 182 | 812 / 1316 / 994 / 322 / 182 | exact | PASS |
| $\bar T$ | 414322/20 = 20716.1 | 20716.1 (sem 17.2) | 1e-9 | PASS |
| fresh verdicts at 3 angle pairs | error <= 1e-10 | 5.0e-13, 4.1e-13, 6.0e-13 | 1e-10 | PASS |
| other round-1 candidates | consistent | F2 1012 CX, F3 996 CX in round file; archive best = headline | exact | PASS |
| acceptance G1-G4 on that output | 4 pass | 4 passed in 47 s | - | PASS |
| dirty tree (tracked edit in clone) | refuse | RuntimeError "git tree under --root is dirty ... --allow-dirty", no file | - | PASS |
| `--allow-dirty` | writes, gate_record false | `gate_record: false, git_dirty: true, dirty_allowed: true` (fresh and reuse modes; reuse also `dry_run: true`) | - | PASS |
| extra archive entry from round 2 (untracked file) | refuse | "archive entries ['r02-F2-fake-002'] are from a round later than the last round 1" | - | PASS |
| extra round-1 entry not in round files | refuse | "archive entry ids differ from the round files: only in the archive ['r01-F2-fake-009']" | - | PASS |
| attempts line from round 2 (committed) | refuse | "attempts.jsonl has attempts from round 2, later than ... last round 1" | - | PASS |
| index.json n_entries off by one (committed) | refuse | "archive index.json (n_entries 5 ...) does not match the 4 entry files" | - | PASS |
| tampered headline program, `--reuse-archive-verdicts` | (not required; builder says not done) | not detected, as stated by the coordinator | - | known, dry-run only |

## Observations (not failures)
1. A run that needs robust keys the cache lacks (my fake entries) writes them into the tracked `results/compress/lsh_j1/robust.json` (via `loop.headline`) and the tree is then dirty for the next call. In the real flow the cache is already full after `loop stop`/`headline`, so the real run did not change the tree; still, run `python -m su2plaq.j1.wrap.loop headline` and commit before the clean run.
2. The dirty check uses `--untracked-files=no`; untracked files (e.g. a stray program or `compressed.json`) do not dirty the tree, but `check_loop_state` and G2 cover stray archive entries.
3. A probe with a fake entry took 100-300 s because the robust cache had to build 20 keys for it; the refusal itself comes after that build, so it is slow but correct.
4. The new `check_loop_state` refusals are probed here end to end; the 8 new unit tests cover the helpers.

## Real tree
`git status`: only `scripts/m15_results.py`, `tests/unit/test_m15_results_unit.py`, my `results/tester/473/` and this report. `results/j1/lsh/` has no `compressed.json`. `results/compress/lsh_j1/` and `compress/archive/lsh_j1/` untouched. One capped process at a time. Clones left in `scratch/` (gitignored).

## Verdict: PASS (84 unit tests, G1-G4 on the clone output, all refusals incl. the new ones verified; report 472's FAIL resolved)
