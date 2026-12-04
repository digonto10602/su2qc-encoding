# Benchmark report 311 - milestone 17 gate, step 3 (mode benchmark): KS-link compression at $j_{\max}=1$ (`kslink_j1` wrap loop)

- Date: 2026-12-04 (runs 05:48-06:38 local). Benchmarked commit `33ba620` (master HEAD, tree clean), clean detached worktree `scratch/wt517-new` (with a copy of the gitignored `compress/cache`, 334 MB). A/B control: tag `milestone-15` = `63544be` in `scratch/wt517-old` (same cache copy). Both worktrees removed with `git worktree remove --force` (nothing left behind; `git worktree list` shows no `wt517`).
- Prompt in force: `prompts/505` (M17), locked tests acceptance-v27.
- Related: previous benchmark `reports/benchmarks/310-m15-lsh-j1.md` (same method); gate step 1 `reports/tests/479` (PASS); audit `reports/audits/317` (PASS WITH NOTES).
- Raw numbers: `results/benchmarks/m17/summary_ab.json` (all 60 A/B rows), `results/benchmarks/m17/summary_m17_new.json` (new M17 baselines), per-process files `results/benchmarks/m17/raw/{ab,m13,m14,m16,wrap,compose}/`, logs `raw/run_m17.log`, `raw/run_ab.log` (1-, 5-, 15-minute load printed before every process), drivers and workers `results/benchmarks/m17/scripts/` (`run_m17.sh`, `run_ab.sh`, `w_*.py`, `summarize_*.py`; `w_cs.py` is new).
- Machine: `omnicommander` (i7-12700KF, 20 logical CPUs, 31 GiB, no GPU, governor `powersave`), kernel 7.2.15, python 3.12, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONHASHSEED=20261104`. Every timed job: `tools/run-capped taskset -c 2 python ...` (one P-core thread, one job at a time, fresh process). Parameters $(\alpha,\beta)=(0.37,0.61)$, $\varepsilon=10^{-6}$, $\mathrm{tol}_{\rm err}=10^{-10}$, float64/complex128. Nothing stochastic is timed.
- **Machine load: moderately quiet, quieter than report 310.** 1-minute load average before the 102 A/B jobs: min 1.09, median 1.54, max 2.28 (310: 2.47-5.46, median 4.16); before the 9 M17 baseline jobs: 1.32-1.86. Load before the first job: 0.68/1.05/2.19 (1/5/15 min). Only an interactive `btop` (about 36 % of one core, not on CPU 2) and idle desktop processes were running; no other project's jobs. Interleaved A/B (old/new alternate within each repetition, order swapped between repetitions) as in 310.

## Verdict: PASS

1. **No regression of any existing quantity.** HEAD `33ba620` vs `milestone-15` (same session, same core, interleaved, 3 fresh processes per version and task): 50 relevant quantities (median > 10 ms) have ratio new/old between 0.983 and 1.025. The largest is `class_hamiltonians` later calls (10.4 ms vs 10.7 ms, ranges [5.1, 12.5] ms vs [5.5, 12.1] ms, overlapping: noise); the largest of the real builds and evaluators is 1.017 (`LSHJ1` `build_UB` later calls, 52.7 vs 53.6 ms) and 1.015 (KS `build_step` first call, 54.0 vs 54.8 ms). Every evaluator-scale quantity ($\ge$ 0.19 s) lies in 0.983-1.012. Sub-10-ms items (10 of 60 rows, 25 microsecond to 3 ms): ratios 0.89-1.043, below the noise floor. Peak RSS ratios 0.997-1.009. Threshold 1.10: worst ratio 1.025 (noise) $<$ 1.10.
2. **Cause of "no change" is as expected from the diff.** `git diff --stat milestone-15 HEAD -- src scripts tools compress/specs`: 15 files, 2757 insertions, 0 deletions: the new package `src/su2plaq/j1/kswrap/` (11 files), `scripts/m17_results.py`, `scripts/m17_direct_check.py` and the new pin file `compress/specs/kslink_j1-core.json`; no existing module is modified, and no timed A/B quantity imports `kswrap`.
3. **Physics output unchanged.** 36 verdicts / CLI outputs (spin network $U_B$, $U_E$, step, physical; LSH; KS link; M13 candidate `--trial`/`--full`) are identical old vs new in every field except the timing fields, e.g. spin-network step total error $2.0765\times10^{-11}$, M13 candidate `total_error` $4.332\times10^{-13}$, CX 812, $N_{\rm rot}=321$.
4. **New M17 baselines recorded** (section 2): `candidate --full` of the headline 71.1 s, of the seed 83.1 s (both peak RSS about 1.55 GB); one composition verdict on the headline 11.35 s (16.0 s with the core verdict computed inside the call).

## 1. A/B: HEAD `33ba620` (new) vs `milestone-15` `63544be` (old)

Median [min, max] over all calls; "first" = first call in a fresh process, "later" = all later calls pooled (3 processes x 2-6 calls). Complete rows in `summary_ab.json`.

| quantity | old (milestone-15) | new (HEAD) | new / old | verdict |
|---|---|---|---|---|
| spin net `build_UB` first / later | 2.4725 / 0.05261 s | 2.4683 / 0.05224 | 0.998 / 0.993 | ok |
| spin net `build_step` first / later | 0.05175 / 0.05186 | 0.05232 / 0.05177 | 1.011 / 0.998 | ok |
| `build_step(with_outer)` later | 0.05206 | 0.05167 | 0.992 | ok |
| `SpinNetJ1()` first / later | 0.7802 / 0.7727 | 0.7874 / 0.7703 | 1.009 / 0.997 | ok |
| `exact._K` cold | 1.5787 | 1.5772 | 0.999 | ok |
| `inner_target('step')` first / later | 3.832 / 3.839 | 3.844 / 3.834 | 1.003 / 0.999 | ok |
| `inner_target('UB')` first / later | 3.812 / 3.809 | 3.818 / 3.807 | 1.002 / 1.000 | ok |
| `exact.counts` | 1.738 | 1.722 | 0.991 | ok |
| `evaluate_j1` $U_B$ first / later | 8.058 / 5.940 | 8.068 / 5.994 | 1.001 / 1.009 | ok |
| `evaluate_j1` step first / later | 8.038 / 5.956 | 8.100 / 5.962 | 1.008 / 1.001 | ok |
| `evaluate_j1` $U_E$ first / later | 1.948 / 0.1947 | 1.938 / 0.1914 | 0.994 / 0.983 | ok |
| `evaluate_j1` step `physical` (65 250 inputs) first / later | 13.02 / 10.86 | 12.95 / 10.86 | 0.995 / 1.000 | ok |
| M13 `candidate F3-valueflags/007 --full` (n=3) | 31.92 [31.69, 32.18] | 31.72 [31.71, 31.87] | 0.994 | ok |
| M13 `candidate ... --trial` (n=3) | 15.73 [15.65, 15.74] | 15.68 [15.63, 15.75] | 0.997 | ok |
| M14 LSH `build_UB` first / later | 2.4738 / 0.05272 | 2.4711 / 0.05364 | 0.999 / 1.017 | ok (worst build; ranges [0.05168, 0.05478] vs [0.05198, 0.05836]) |
| M14 LSH `build_step` first / later | 0.05334 / 0.05289 | 0.05376 / 0.05336 | 1.008 / 1.009 | ok |
| M14 `LSHJ1()` first / later | 0.7944 / 0.7772 | 0.7846 / 0.7685 | 0.988 / 0.989 | ok |
| M14 `evaluate_j1` $U_E$ first / later | 3.368 / 0.636 | 3.388 / 0.644 | 1.006 / 1.012 | ok |
| M14 `evaluate_j1` $U_B$ first / later | 14.45 / 11.39 | 14.41 / 11.34 | 0.997 / 0.996 | ok |
| **M14 `evaluate_j1` LSH step first / later** | 14.42 / 11.33 | 14.42 / 11.35 | 1.000 / 1.002 | ok |
| M16 `build_UB` / `build_step` later | 0.05405 / 0.05446 | 0.05464 / 0.05524 | 1.011 / 1.014 | ok |
| M16 `frame_table()` cold / `basis_change_error()` cold | 0.4824 / 5.525 | 0.4741 / 5.489 | 0.983 / 0.994 | ok |
| M16 `evaluate_kslink` $U_E$ first / later | 3.489 / 3.500 | 3.469 / 3.494 | 0.994 / 0.998 | ok |
| M16 `evaluate_kslink` $U_B$ first / later | 15.29 / 9.396 | 15.30 / 9.424 | 1.001 / 1.003 | ok |
| **M16 `evaluate_kslink` step first / later** | 15.30 / 9.405 | 15.30 / 9.388 | 1.000 / 0.998 | ok |
| `class_hamiltonians` later (10.4 ms) | 10.44 ms [5.14, 12.5] | 10.70 ms [5.47, 12.1] | 1.025 | ok (worst of all 50; spread of the single call is a factor 2.4: noise) |
| peak RSS: spin net build / eval step / physical; LSH step eval; KS step eval; M13 `--full` | 232 / 350 / 492; 366; 373; 1438 MB | 232 / 349 / 492; 366; 373; 1451 MB | 1.00 / 1.00 / 1.00; 1.00; 1.00; 1.009 | ok |

Sub-10-ms rows (`build_UE`, `inner_target('UE')`, `basis_change()`, `class_hamiltonians` first call is 29 ms and is in the relevant set) are in `summary_ab.json`; ratios 0.89-1.043 on 25 microsecond to 3 ms calls: below the noise floor and irrelevant at the scale of a build, an evaluator call or a round.

Comparison with report 310 (HEAD of that report, load 2.5-5.5; not like-for-like): evaluator step later 11.35 s now vs 11.80 s (0.96), spin-network step evaluator later 5.96 vs 6.23 (0.96), M13 `--full` 31.7 vs 36.0 s (0.88), M16 step later 9.39 vs 9.67 (0.97). The machine is 4-12 % faster now than in 310 because it is quieter; the interleaved old/new control accounts for the comparison.

## 2. New M17 baselines (first measurements, no previous value)

### 2.1 (a), (b) KS-link wrap-loop evaluator per candidate

Command (cwd = `scratch/wt517-new` = clean HEAD, 3 repeats per program, alternating seed/headline, fresh process, pinned to CPU 2, synthesis cache warm):
`PYTHONPATH=src tools/run-capped taskset -c 2 python -m su2plaq.j1.kswrap.loop candidate <program> --full` (the timing wrapper `w_cmd.py` runs this as a subprocess and reads `ru_maxrss` of the child and `memory.peak` of the scope).

| program | wall (3 runs) | CLI-reported time (run 1) | peak RSS child / cgroup peak | result |
|---|---|---|---|---|
| (b) `compress/programs/kslink_j1/seed/000-wrap-general.py` | **83.1 s** (82.97, 83.56, 83.11) | 82.6 s | 1522 / 1474 MB (1517-1539 / 1469-1495) | valid; total error $4.613\times10^{-12}$ (block $5.75\times10^{-13}$, pruning $3.61\times10^{-12}$), Gauss $1.85\times10^{-11}$, alternates $4.24\times10^{-12}$, $4.72\times10^{-12}$, method composition on 38 416 codes; CX 2756, $T_{\rm fixed}$ 2730, $N_{\rm rot}$ 337, $T_\varepsilon=23\,912$, depth$_{CT}$ 56 366, 46 qubits |
| (a) `compress/programs/kslink_j1/F1-transcoder/004-split-3x3-mux-parallel-walk-cg92.py` (headline) | **71.1 s** (71.12, 71.08, 71.39) | 70.7 s | 1548 / 1500 MB (1526-1548 / 1479-1501) | valid; total error $3.659\times10^{-12}$ (block $3.80\times10^{-13}$, pruning $2.85\times10^{-12}$), Gauss $1.46\times10^{-11}$, alternates $3.38\times10^{-12}$, $3.76\times10^{-12}$; CX 1548, $T_{\rm fixed}$ 1042, $N_{\rm rot}$ 433, $T_\varepsilon=28\,208$, depth$_{CT}$ 59 596, 46 qubits |

Repeat spread 0.3-0.7 % (quiet machine). The numbers equal those recorded in `notes/STATUS.md` (seed 2756 CX, $4.61\times10^{-12}$; headline 1548 CX, $3.66\times10^{-12}$). The headline is 15 % faster than the seed (guess, not tested: its wrap has fewer CX, 736 against 1944, so the simulated wrap parts are cheaper).

Relation to earlier baselines: LSH wrap `--full` (report 310, load 5-8) was 37.5-38.6 s; the KS-link one is about 1.9-2.2 times that, (guess: the larger code space of 38 416 inner codes and three composition verdicts (nominal + two alternate-angle pairs, about 11.4 s each plus 6.3 s core verdict plus 5.4 s oracle target) per `--full`).

### 2.2 (c) One composition verdict, `kswrap.compose.evaluate_wrap` on the headline

Worker `scripts/w_cs.py`, 3 fresh processes, CPU 2, load 1.47-1.80. Circuit 3283 gates, 46 qubits, one core call. Build (outside the verdict) is done in a subprocess by `kswrap.evaluate.build_circuits`.

| step (one call per process unless stated) | median [min, max] over 3 processes |
|---|---|
| import of `kswrap` | 0.257 s [0.257, 0.259] |
| build of circuit and core (`build_circuits`, not part of the verdict) | 6.75 s [6.749, 6.762] |
| `oracle.target(spec)` (first call, builds the 650 x 650 target) | 5.45 s [5.441, 5.484] |
| `core.core_verdict` (M13 `evaluate_j1` of the stripped core on 650 codes) | 6.28 s [6.262, 6.293] |
| **`evaluate_wrap` with the core verdict handed in (composition proper, first call)** | **11.35 s** [11.31, 11.36] |
| the same call again, warm | 9.76 s [9.704, 9.785] |
| **`evaluate_wrap(core_verdict=None)` (core verdict included, memo cleared)** | **16.01 s** [15.96, 16.02] |
| peak RSS (self) / cgroup peak | 1521 MB [1518, 1525] / 1472 MB [1462, 1472] |

Output identical in all 3 processes: `ok` true, method composition, certified true, 38 416 inputs, total error $3.659311\times10^{-12}$, dropped (pruning) $2.8466\times10^{-12}$, Gauss residual $1.4637\times10^{-11}$, leak 0, outer bits read 0. Check: 11.35 s + 6.28 s = 17.6 s against 16.0 s measured with the core verdict inside; the 1.6 s difference is not explained (guess: warm caches shared between the core verdict and the composition).

### 2.3 (d) Recorded times from the loop logs (not re-run)

From `scratch/m17_seed.log`, `scratch/m17_round{1..4}.log` (`rc=0 wall=...`; machine load during those runs not recorded; a round runs the candidates' evaluations, robust-key metrics for 20 angle pairs, `--trial`/`--full` and session overhead):

| item | recorded wall | candidates | per candidate | vs `candidate --full` now (headline 71.1 s) |
|---|---|---|---|---|
| seed round | 209 s | 1 (seed) | 209 s | 2.5 x the seed's 83.1 s (synthesis cache cold, robust key) |
| round 1 | 575 s | 3 | 192 s | 2.7 |
| round 2 | 404 s | 3 | 135 s | 1.9 |
| round 3 | 430 s | 3 | 143 s | 2.0 |
| round 4 | 170 s | 1 | 170 s | 2.4 |
| direct check (`scripts/m17_direct_check.py`, `--jobs 2`; `scratch/m17_direct.log`) | 1216 s wall, 2296 core-s (log line); resume totals in `direct_check.json` resources: chunk wall 100-237 s x 19 chunks, `core_seconds_total` 3371.5 s over all invocations | all 38 416 codes | - | peak RSS 1.03 GiB (log) |

A round costs 1.9-2.7 times one `--full` evaluation per candidate, the same range as in 310 (2.3-3.1) and in 309. The direct check was not re-run, as requested.

## 3. Threshold check summary

| comparison | worst ratio | threshold | result |
|---|---|---|---|
| A/B, 50 relevant quantities (builds, `evaluate_j1`, `evaluate_kslink`, M13 candidate `--full/--trial`), new vs milestone-15 | 1.025 (`class_hamiltonians` later, 10 ms, ranges overlap); next 1.017 (LSH `build_UB`, 53 ms) | 1.10 | PASS |
| evaluator-scale quantities ($\ge$ 0.19 s) | 1.012 | 1.10 | PASS |
| memory, A/B | 1.009 | 1.10 | PASS |
| physics output (36 verdicts / CLI outputs, every field except timing) | identical | exact | PASS |
| M17 new quantities | no previous value | - | new baselines (section 2) |

## Caveats

- Load was 1.1-2.3 (1-minute), not 0: `btop` was open and idle desktop processes ran on other cores; CPU 2 was not shared. Spread between repeats is 0.3-1 % for the evaluators, so shifts above about 2 % would be detectable; the millisecond quantities are noisier (factor 1.2-3 between min and max).
- The M17 baselines have no earlier version to A/B against (`kswrap` does not exist at `milestone-15`). Round and direct-check times are recorded values with unknown load, not re-run.
- `--full` times depend on the on-disk synthesis cache; both worktrees received the same copy of `compress/cache`, so they are warm. Worker `w_cs.py` is new (written for this benchmark, in `results/benchmarks/m17/scripts/`); it calls the same functions as `kswrap.evaluate.one_verdict`.
- The statement in 2.1 about why the headline is faster than the seed is a guess (not tested).
- Nothing in `src/`, `tests/`, `compress/`, `notes/` was edited; nothing committed. New untracked: `results/benchmarks/m17/` and this report.

## Commands

```
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
git worktree add --detach scratch/wt517-new HEAD            # 33ba620
git worktree add --detach scratch/wt517-old milestone-15    # 63544be
cp -r compress/cache scratch/wt517-new/compress/cache; cp -r compress/cache scratch/wt517-old/compress/cache
results/benchmarks/m17/scripts/run_m17.sh    # candidate --full (seed, headline) x3, w_cs.py compose x3; each job tools/run-capped taskset -c 2 python ...
results/benchmarks/m17/scripts/run_ab.sh     # 17 task groups x 3 reps x (old, new), alternating order
python results/benchmarks/m17/scripts/summarize_m17.py; python results/benchmarks/m17/scripts/summarize_ab.py
git worktree remove --force scratch/wt517-new; git worktree remove --force scratch/wt517-old
```
