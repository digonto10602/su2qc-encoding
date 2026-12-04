# Benchmark report 312 - milestone 18 gate, step 3 (mode benchmark): $j_{\max}=1$ cross-encoding report (`scripts/m18_results.py`) and the M17 quantities of report 311

- Date: 2026-12-04 (runs 10:20-10:53 local). Benchmarked commit `dbd4f21` (master HEAD, main tree clean at start and end except this report and `results/benchmarks/m18/`), clean detached worktree `scratch/wt18` (copy of the gitignored `compress/cache`, 334 MB). Control worktree `scratch/wt18-ctl` = `33ba620` (the commit benchmarked in 311), same cache copy.
- Prompt in force: `prompts/506` (M18), locked tests `tests/acceptance/m18/` (23 tests).
- Related: previous benchmark `reports/benchmarks/311-m17-kslink-j1.md`; gate step 1 `reports/tests/481` (PASS); post-audit tester `reports/tests/482` (PASS); audit `reports/audits/318` (PASS WITH NOTES).
- Raw numbers: `results/benchmarks/m18/summary.json` (all quantities, commit, machine, loads), per-process files `results/benchmarks/m18/raw/{wrap,compose,m18,ctl}/`, logs `raw/run_m18.log`, `raw/run_ctl.log` (1/5/15-minute load printed before every job), drivers and workers `results/benchmarks/m18/scripts/` (`run_m18.sh`, `run_ctl.sh`, `summarize.py`; `w_cmd.py`, `w_cs.py`, `common.py` copied unchanged from `results/benchmarks/m17/scripts/`).
- Machine: `omnicommander` (i7-12700KF, 20 logical CPUs, 31 GiB, no GPU, governor `powersave`), kernel 7.2.15, python 3.12, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONHASHSEED=20261104`. Every timed job: `tools/run-capped taskset -c 2 python ...` (one P-core thread; the `tools/pytest-safe` run is the exception, 4 xdist workers), one job at a time, fresh process. Parameters $(\alpha,\beta)=(0.37,0.61)$, $\varepsilon=10^{-6}$, $\mathrm{tol}_{\rm err}=10^{-10}$, float64/complex128. Nothing stochastic is timed.
- **Machine load: same as report 311, slightly higher on average.** 1-minute load average before each job: 0.74-2.67 (median about 1.8) in the M17-quantity block, 1.48-1.82 for the M18 jobs, 1.08-1.76 for the interleaved control (311: 1.09-2.28, median 1.54). Only an interactive `btop` (about 38 % of one core, not on CPU 2), a browser and idle desktop processes were running; no other project job. Memory before start: 31 GiB total, 10 GiB free, 16 GiB available.

## Verdict: PASS

1. **No regression of any quantity of report 311.** `candidate --full` on the kslink_j1 headline: 73.57 s now against 71.1 s in 311 (ratio 1.035, first block of runs); the seed 84.97 against 83.1 s (1.022); one composition verdict 11.65 against 11.35 s (1.026), with the core verdict inside 16.44 against 16.01 s (1.027); peak RSS 1531 MB against 1548 MB (0.99). All below the 10 % threshold. The 2-4 % excess over 311 is not code: `git diff --stat 33ba620 dbd4f21 -- src scripts tools compress/specs` lists only 3 files, all new for M18 (`scripts/m18_results.py`, `src/su2plaq/crosscheck/j1_report.py`, `src/su2plaq/crosscheck/truncation.py`; 1002 insertions, 0 deletions), and no `kswrap` code imports them. An interleaved A/B control run afterwards (headline `--full`, `33ba620` against `dbd4f21`, 3 repetitions each, alternating, same core) gives **71.13 s against 71.13 s (medians; ratio 1.0004)**, individual runs 71.08-71.21 s and 71.13-71.31 s. So the earlier 73.6 s (and the other 2-3 % excesses) came from machine state during that block (load before the three headline runs 1.20, 1.86, 2.67 against 1.08-1.76 in the control), not from the commit.
2. **New M18 quantity.** `scripts/m18_results.py` (results mode, one process, root = clean worktree): **833.4 s wall, peak RSS 1966 MB (cgroup peak 1927 MB)**. Reference from the 18.4/18.5 run (commit 9d7e26d message): 826 s: ratio **1.009**. Prompt estimate "about 14 min, 1.9 GB": 13.9 min, 1.92 GiB-class: consistent. `--skip-robust-pairs`: 21.7 s, 243 MB. Embed modes `--embed ... --html ...` (three repetitions): 0.063-0.074 s, 35 MB. m18 acceptance not-slow: 21 passed in 25.1 s wall (pytest-reported 25.08 s, 4 workers; cgroup peak 6.7 GB over the xdist workers; the slow tests V2, V3 were not run: not part of the request).
3. **Physics output unchanged.** After the full run in the clean worktree, `robust-pairs.json` and `truncation.json` equal the committed files in every field except provenance (0 differing values); `gate-table.json` differs only in provenance and source-hash fields (the `sha256` / `recorded_commit` / `recorded_dirty` of the source entries that point at the regenerated files; 9 differences, none a number); `tables.md` differs in two "Sources: ... @ commit" lines (`5b95b74` -> `dbd4f21`, because the files were regenerated at `dbd4f21`). `--embed`/`--html` on the committed tree rewrote nothing (`False` for both files, as the committed pages are already in sync). The kslink headline verdict is identical in all 3 composition processes: `ok` true, method composition, certified, 38 416 inputs, total error $3.659311\times10^{-12}$ (block $3.7957\times10^{-13}$, pruning $2.8466\times10^{-12}$), Gauss residual $1.4637\times10^{-11}$, leak 0, outer bits read 0 (311: identical numbers).

## 1. M17 quantities, same commands as report 311 (3 fresh processes each; HEAD `dbd4f21`)

Command (cwd `scratch/wt18`): `PYTHONPATH=src tools/run-capped taskset -c 2 python w_cmd.py ... -- python -m su2plaq.j1.kswrap.loop candidate compress/programs/kslink_j1/<program> --full`, runs alternating seed / headline / compose.

| quantity | 311 (`33ba620`) | now (`dbd4f21`), median [min, max] | now / 311 | threshold | verdict |
|---|---|---|---|---|---|
| (a) `candidate --full` headline `F1-transcoder/004-split-3x3-mux-parallel-walk-cg92.py` | 71.1 s (71.08-71.39) | 73.57 s [72.64, 73.85] | 1.035 | 1.10 | PASS; load effect, control 1.000 below |
| (b) `candidate --full` seed `seed/000-wrap-general.py` | 83.1 s (82.97-83.56) | 84.97 s [83.19, 85.86] | 1.022 | 1.10 | PASS |
| (c) `evaluate_wrap`, core verdict handed in (first call) | 11.35 s | 11.65 s [11.35, 11.69] | 1.026 | 1.10 | PASS |
| (c) the same, warm second call | 9.76 s | 10.08 s [9.86, 10.27] | 1.033 | 1.10 | PASS |
| (c) `evaluate_wrap(core_verdict=None)`, memo cleared | 16.01 s | 16.44 s [16.19, 16.69] | 1.027 | 1.10 | PASS |
| (c) `core.core_verdict` / `oracle.target` / `build_circuits` | 6.28 / 5.45 / 6.75 s | 6.30 / 5.50 / 6.83 s | 1.003 / 1.008 / 1.012 | 1.10 | PASS |
| peak RSS headline `--full` (child / cgroup) | 1548 / 1500 MB | 1531 / 1486 MB | 0.99 | 1.10 | PASS |
| peak RSS seed `--full` | 1522 / 1474 MB | 1535 / 1487 MB | 1.01 | 1.10 | PASS |
| peak RSS compose | 1521 / 1472 MB | 1511 / 1456 MB | 0.99 | 1.10 | PASS |

Repeat spread inside this session is larger than in 311 (headline 1.7 %, seed 3.2 %, against 0.3-0.7 %), consistent with the higher and more variable load (0.74-2.67).

### 1.1 A/B control for the headline `--full` (interleaved, same core, run directly after the block above)

Command: `results/benchmarks/m18/scripts/run_ctl.sh`; order ctl, new, ctl, new, ctl, new; each run `candidate <headline> --full` in `scratch/wt18-ctl` (`33ba620`) or `scratch/wt18` (`dbd4f21`) with the same cache copy.

| version | wall (3 runs) | median | peak RSS (child) | load before |
|---|---|---|---|---|
| `33ba620` (control) | 71.13, 71.21, 71.08 s | 71.13 s | 1518-1526 MB | 1.08, 1.67, 1.45 |
| `dbd4f21` (HEAD) | 71.13, 71.16, 71.31 s | 71.16 s | 1532-1549 MB | 1.45, 1.27, 1.76 |
| ratio new / control | | **1.0004** | 1.006 | |

The two runs agree to 0.04 %. The headline timing of 311 (71.1 s) is reproduced exactly on the new commit; the 73.6 s above is session noise.

## 2. New M18 quantities (first measurements for the script; reference = commit message of 9d7e26d)

Commands (cwd `scratch/wt18` = clean `dbd4f21`; `--root` = the worktree, so the committed files of the main tree were not touched; `git status --short` in the main tree: only `?? results/benchmarks/m18/` before and after):

```
PYTHONPATH=src tools/run-capped taskset -c 2 python w_cmd.py m18_full -- python scripts/m18_results.py --root $W
... --skip-robust-pairs
... --embed docs/report-15-jmax1-cross-encoding.md --html docs/report-14-plaquette-explainer.html      (3 times, last)
tools/pytest-safe -n 4 -q -m "not slow" tests/acceptance/m18                                         (main tree)
```

| quantity | value | reference | ratio | tolerance | repetitions | load before | verdict |
|---|---|---|---|---|---|---|---|
| `m18_results.py` results mode, wall | **833.4 s** (13.9 min) | 826 s (9d7e26d) | 1.009 | 1.10 | 1 | 1.82 / 1.86 / 1.82 | PASS |
| same, peak RSS (child / cgroup) | 1966 MB / 1927 MB | "1.9 GB" (prompts/506 §0) | about 1.0 | - | 1 | | PASS |
| `--skip-robust-pairs`, wall / RSS | 21.7 s / 243 MB (cgroup 303 MB) | none (new) | - | - | 1 | 1.67 / 1.71 / 1.77 | new baseline |
| embed modes `--embed` + `--html`, wall / RSS | 0.074, 0.066, 0.063 s / 35 MB | prompts/506: "about 1 s" | - | - | 3 | 1.82, 1.48, 1.48 | new baseline |
| m18 acceptance not-slow (21 tests), wall / worker RSS | 25.3 s (pytest: 25.08 s) / cgroup peak 6.7 GB over 4 workers | none (new) | - | - | 1 | 1.48 / 1.66 / 1.75 | 21 passed; new baseline |

The full run had no second job beside it (only the idle desktop); exit code 0 for every job; 21/21 acceptance tests passed. The two slow tests (V2 about 50 s, V3 about 100 s) were not timed.

## 3. Threshold check summary

| comparison | worst ratio | threshold | result |
|---|---|---|---|
| 311 quantities (timings), first block | 1.035 (headline `--full`, load effect) | 1.10 | PASS |
| 311 headline `--full`, interleaved control at the same load | 1.0004 | 1.10 | PASS |
| memory (RSS) vs 311 | 1.01 | 1.10 | PASS |
| `m18_results.py` full run vs 826 s of the 18.4/18.5 run | 1.009 | 1.10 | PASS |
| physics output (3 result files, headline verdict) | identical except provenance / commit hashes | exact | PASS |
| new quantities (skip, embed, acceptance not-slow) | no previous value | - | baselines |

## Caveats

- The first-block times in section 1 are 2-4 % above 311, with larger repeat spread; the interleaved control shows no difference between `33ba620` and `dbd4f21`. The attribution to load is therefore supported by the control, not only a guess. Fewer than 2 % effects of a code change cannot be excluded for the other quantities (the control covers only the headline `--full`), but the diff contains no change to those code paths.
- `m18_results.py` was timed once (as was the 826 s reference); the time is dominated by `robust_pairs` (about 811 s; `--skip-robust-pairs` is 21.7 s). The pinned core (`taskset -c 2`) was assumed to match the reference run; the commit message of 9d7e26d does not say how that run was pinned.
- The embed times are below the resolution of the CLI's own printed output; they are wall times of a whole Python process including interpreter start-up.
- The worktree `scratch/wt18` became dirty (regenerated result files with a new commit hash; embed rewrites). `git worktree remove` would need `--force`, so it was moved (not deleted) to `should-be-deleted/worktrees/bench318-m18-wt18` and `git worktree prune` run; `git worktree list` shows no `wt18` entry. `scratch/wt18-ctl` (clean) was removed with `git worktree remove` (no force). Nothing in `src/`, `tests/`, `compress/`, `notes/`, `docs/` of the main tree was edited; nothing committed. New untracked: `results/benchmarks/m18/` and this report.

## Commands

```
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=20261104
git worktree add --detach scratch/wt18 dbd4f21; cp -r compress/cache scratch/wt18/compress/cache
results/benchmarks/m18/scripts/run_m18.sh     # section 1 (3x seed, headline, compose), section 2 (embed, full, skip, embed x2, acceptance)
git worktree add --detach scratch/wt18-ctl 33ba620; cp -r compress/cache scratch/wt18-ctl/compress/cache
results/benchmarks/m18/scripts/run_ctl.sh     # section 1.1
python results/benchmarks/m18/scripts/summarize.py    # -> results/benchmarks/m18/summary.json (control block appended by an inline script)
git worktree remove scratch/wt18-ctl; mv scratch/wt18 should-be-deleted/worktrees/bench318-m18-wt18; git worktree prune
```
