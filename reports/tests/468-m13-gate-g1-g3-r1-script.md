# Tester report 468: M13 steps 13.9-13.11 (stop state, gate G1/G2/G3, `scripts/m13_results.py`, R1 trial)

- Date: 2026-12-03
- Git commit: f333667 (HEAD; the loop stopped at ca01a74, f333667 only adds one STATUS line). Untracked at test time: `scripts/m13_results.py`, `tests/unit/test_m13_results_unit.py`.
- Prompt in force: `prompts/501-jmax1-m13-spinnet-compression.md` (steps 13.9-13.11, §8; results schema §9; tolerances §10)
- Related reports: 458 (steps 13.0-13.3), 460 (steps 13.4-13.7)
- Mode: step
- Raw data: `results/tester/468/` (`gate_numbers.json`, `trial.out`, `m13-compressed.trial.json`, `refusals.out`, scripts)

**VERDICT: PASS** (no failures; one note on `git_dirty` semantics and one on a stop-state side effect, section 5).

## 1. Commands

```
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PYTHONPATH=src python -m su2plaq.j1.compress.loop stop-state
tools/pytest-safe -n 2 -m slow tests/acceptance/m13/test_j1_compress_gate.py -k 'G1 or G2 or G3' -q
tools/pytest-safe -n 4 tests/unit -k "m13_results or (j1 and compress)" -q
tools/run-capped python results/tester/468/gate_numbers.py        # re-runs check_g1/g2/g3 and saves the numbers
git worktree add scratch/wt13 HEAD ; cp the two untracked files in
cd scratch/wt13 && PYTHONPATH=src tools/run-capped python scripts/m13_results.py
cd scratch/wt13 && tools/pytest-safe -n 1 -m slow tests/acceptance/m13/test_j1_compress_gate.py -k R1 -q
tools/run-capped python results/tester/468/refusals.py            # five refusal paths on scratch copies of the archive
pytest --collect-only -q tests/acceptance ; python tools/check_lock.py && ~/.claude/bin/acceptance-check
```

## 2. Results

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| collect-only, acceptance | clean, 605 tests | 605 collected, no errors | exact | PASS |
| `check_lock.py` / `acceptance-check` | LOCK OK / PASS | `LOCK OK`; `PASS: tests/acceptance matches acceptance-v26` | exact | PASS |
| 13.9: `stop-state` | consistent with round files + archive | stop true, reason `max_sessions`, streak 0, sessions 20, 8 round entries (0..7), all `improved` true; headline r07-F3-valueflags-007, key (812, 411442, 0, 1022922, 50) | exact | PASS |
| 13.9: independent cross-check | round files = stop.json rounds; sessions from attempts log; archive index | 8 round files = stop.json rounds 0..7; sessions = 19 distinct (round, family) + ideation = 20 (3,3,3,3,3,2,2 per round 1..7); 21 archive entries = the 21 valid ids in the round files; `index.json` best = r07-F3-valueflags-007 = headline = archive best | exact | PASS |
| 13.9: stop reason sound | max_sessions needs sessions >= 20; max_rounds needs last round >= 8 | sessions 20, last round 7 (< 8), streak 0 (< 3) | exact | PASS |
| G1 (slow) | hashes, best + headline re-evaluate, robust key recomputed, T recount at pairs 0/7/19, headline <= seeds | passed (95 s) | err, Gauss <= 1e-10; keys exact | PASS |
| G2 (slow) | headline (= best) at nominal + 2 unseen pairs, independent target, project simulator and second engine | passed; see table 3 | total <= 1e-10 each engine | PASS |
| G3 (slow) | loop ended by rule; stop state consistent; lineage; wall <= 900 s | passed; stop true / max_sessions / streak 0 / sessions 20 / split error 0.67483 in [0.67, 0.68] | exact | PASS |
| gate run as one pytest | 3 tests | `3 passed in 108.80s` | | PASS |
| unit tests | all pass | 93 passed in 26.2 s (`m13_results or (j1 and compress)`) | | PASS |
| script review: no hard-coded entry ids / counts | none | none (ids come from `loop.headline`, round-0 file, archive); only constants are the labels, `TABLE_ROWS`, and the literal 20 for the number of measured T counts (see note 4) | | PASS |
| script review: SEM formula | $\sigma_{\bar T}=s/\sqrt n$, ddof 1 | `sem()` = sample std (n-1) / sqrt(n); trial value 17.2239; numpy `std(ddof=1)/sqrt(20)` = 17.2239 (agree to 1e-9 as R1 requires) | 1e-9 | PASS |
| script review: refusal paths | refuse bad inputs | see table 4 (5 of 5 refuse, none writes a file) | | PASS |
| trial run in clean worktree | runs end to end | rc 0, wall 35.3 s, peak RSS 1.39 GiB (largest child process), `git_dirty` false | cap 11 GiB | PASS |
| `test_M13_R1_results_file` on the trial output (worktree checkout) | pass | `1 passed in 8.23 s` (no root override exists; the fixture `root` is the checkout the tests live in, so pytest was run inside the worktree; `allow_dirty` was not needed) | exact; means 1e-9; reductions 1e-12 | PASS |

### 3. G2 numbers (re-run of `check_g2` from `results/tester/468/gate_numbers.py`, 42.9 s; headline = archive best, so one circuit)

Total $=\|{\rm block}\|_2+{\rm leak}+{\rm dropped}$, tolerance $10^{-10}$. 650 inputs, no outer qubits read.

| pair $(\alpha,\beta)$ | engine | block error | leak | pruning bound | total | max terms |
|---|---|---|---|---|---|---|
| (0.37, 0.61) nominal | project sparse sim | 2.2e-14 | 0 | 4.11e-13 | 4.33e-13 | |
| (0.37, 0.61) | second engine | 2.2e-14 | 0 | 8.9e-14 | 1.12e-13 | 9 043 968 |
| (1.27085, 0.78340) unseen | project | 2.6e-14 | 0 | 4.49e-13 | 4.75e-13 | |
| (1.27085, 0.78340) | second engine | 2.7e-14 | 0 | 1.11e-13 | 1.38e-13 | 9 043 968 |
| (0.32713, 0.65333) unseen | project | 2.4e-14 | 0 | 4.26e-13 | 4.50e-13 | |
| (0.32713, 0.65333) | second engine | 2.4e-14 | 0 | 9.6e-14 | 1.20e-13 | 9 043 968 |

The two engines agree on the block error to 1e-15 and both are about $2\times10^{2}$ to $10^{3}$ times below the tolerance. The prototype in the plan had $1.25\times10^{-11}$ and $2.4\times10^{-12}$, so the real circuit is tighter.

### 4. Refusal paths of `scripts/m13_results.py` (scratch copies of the real archive, `results/tester/468/refusals.out`)

| scenario | result | file written |
|---|---|---|
| A: `stop.json` says stop false | `RuntimeError: the loop has not ended by its stop rule ... use --allow-running` | no |
| A2: same, with `--allow-running --reuse-archive-verdicts` | rc 0, 6 s (dry run, provenance gets `dry_run: true`) | yes (scratch only) |
| B: `stop.json` lacks the last round | `RuntimeError: stop.json lists rounds [0..6], round files are [0..7]: run stop-state first` | no |
| C: last `headline_id` altered | `RuntimeError: stop.json headline r06-F2-expreg-006 ... differs from the archive headline r07-...: stale stop state` | no |
| D: round-000 has no `external` row | `RuntimeError: round-000.json has no external qiskit_l3 row` | no |
| E: headline program file altered | `RuntimeError: r07-F3-valueflags-007: program file differs from the archived sha256` | no |

## 5. Headline numbers of the trial run (`results/tester/468/m13-compressed.trial.json`, commit f333667, trial only)

Headline r07-F3-valueflags-007 (family F3-valueflags, round 7), 50 qubits, robust key $(812, 411442, 0, 1022922, 50)$:

- CX 812, $T_{\rm fixed}$ 418, $N_{\rm rot}$ 321, nominal $T$ 20 640 (measured, $\epsilon=10^{-6}$).
- $\bar T=20\,572.1\pm17.2$ (mean over the 20 locked angle pairs, standard error with ddof 1; per-pair range 20 358 to 20 664; sum 411 442).
- Verification (fresh full evaluation, `inner_span`, sparse engine, 650 inputs each, fresh evaluation wall 29 s):

| $(\alpha,\beta)$ | ok | total error | Gauss residual | pruning bound |
|---|---|---|---|---|
| (0.37, 0.61) | true | 4.33e-13 | 0 | 4.11e-13 |
| (0.91, 0.23) | true | 3.41e-13 | 0 | 3.18e-13 |
| (1.70, 1.00) | true | 5.34e-13 | 0 | 5.04e-13 |

- Synthesis: simulated false, bound $N_{\rm rot}\epsilon=3.21\times10^{-4}$. Split error of the target at nominal $\beta$: 0.67483.
- Stop block: stop true, reason `max_sessions`, streak 0, sessions 20, rounds 8.

| row | id | CX | $T_{\rm fixed}$ | $N_{\rm rot}$ | qubits | nominal $T$ | $\bar T$ | verified |
|---|---|---|---|---|---|---|---|---|
| general | r00-seed-000 | 50 574 | 66 160 | 159 | 61 | 76 276 | 76 176.4 | true |
| general+polish | r00-seed-010 | 42 698 | 55 680 | 159 | 61 | 65 796 | 65 696.4 | true |
| qiskit_l3 (external, not archived) | none | 45 310 | 57 702 | 1289 | 61 | 134 777 (estimate) | none | true (error 3.57e-11, 968 s) |
| global_best | r07-F3-valueflags-007 | 812 | 418 | 321 | 50 | 20 640 | 20 572.1 | true |
| headline | r07-F3-valueflags-007 | 812 | 418 | 321 | 50 | 20 640 | 20 572.1 | true |

Reductions of the headline against the general circuit: CX $1-812/50574=0.98394$ (98.4 %); $\bar T$ $1-20572.1/76176.4=0.72994$ (73.0 %). The headline CX is far below the planner's yardstick of 33 870 CX (prompts/501 §12), so no yardstick report is needed.

Run cost: wall 35.3 s, peak RSS 1.39 GiB (script process; docstring says below 1.5 GiB). The headline is also the archive best, so only one fresh evaluation ran. Peak memory of the gate test run was not measured (the gate ran inside the 11 GiB slice with nothing else heavy; no OOM).

## 6. Notes (not failures)

1. **`git_dirty` ignores untracked files.** `su2plaq.metrics.provenance` uses `git status --porcelain --untracked-files=no`. So in the worktree the copied (untracked) script and test did NOT make the provenance dirty (`git_dirty` false, commit f333667), contrary to what the brief expected. Consequence for the real run: if `scripts/m13_results.py` is still untracked when it is run, the file will say clean while the script is not in the recorded commit. Commit the script and its unit test first, then run.
2. **`stop-state` has a side effect.** Running `... loop stop-state` re-writes the tracked file `results/compress/spinnet_j1/stop.json` with a new `written_utc` (only that line changed; rounds are cached, not recomputed). I restored the committed version with `git checkout -- results/compress/spinnet_j1/stop.json`; the tree now shows only the two untracked source files plus `results/tester/468/`. Do not run `stop-state` before the real results run, or `git_dirty` becomes true.
3. R1 as run here is a trial of the checkout in the worktree; the real run on the committed script is still step 13.11 proper (then R1 must be re-run on the real tree).
4. `m13_results.py` checks `len(t_eps) == 20` with a literal 20 instead of `loop.N_ANGLE_PAIRS`; harmless (same value, R1 also asserts 20), cosmetic.
5. The headline equals the archive best in every ranking, so `global_best` and `headline` rows coincide; this is correct but means the two-evaluation path (`ver_best` different from `ver_head`) was not exercised on real data (it is covered only by the unit test of `build_record`).

## 7. Failures

None. New failures vs. report 460: none.
