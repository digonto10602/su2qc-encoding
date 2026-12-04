# Report 479 — M17 milestone gate, tester mode `full`

- Date: 2026-12-04
- Commit: `b4c53bd` (logged in `results/tester/479/progress.log` for every folder). The brief named HEAD `fd418a1`; the only later commit is `b4c53bd`, which changes only `notes/STATUS.md`, so code, tests and results are identical.
- Prompt in force: `prompts/505` (M17; M12-M16 by `prompts/500-504`). Lock on disk: acceptance-v27.
- Related: reports/tests/474 (previous full gate, procedure copied), 476-478 (M17 steps).
- Raw logs: `results/tester/479/` (`progress.log`, `drive.sh`, one `.log` per folder, `m17_G.log`, `rerun_candidate.log`, `git-status-after.txt`). Machine: omnicommander, 20 cores, shared slice cap 11 GiB, one stream at a time.

## Verdict: PASS

Unit 1633/1633. Acceptance m0-m17: 647 of 647 passed, 0 failed, 0 skipped, 0 pending (474: 605 for m0-m16; m17 adds 42). Collect clean (647 tests), lock OK, acceptance-check PASS (acceptance-v27). M17 provenance verified, G1-G5 pass, and the headline independently reproduced.

## Commands
```
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
tools/pytest-safe -n 8 -q -rfE tests/unit
tools/pytest-safe -n 3 -q -rfEs tests/acceptance/m2                 # alone
tools/pytest-safe -n 8 -q -rfEs tests/acceptance/<m>                # m0 m1 m2c m3 m3x m4 m5 m5x m6 m7 m8 m9 m10 m11 m12 m13 m14 m15 m16, sequential
tools/pytest-safe -n 4 -q -rfEs tests/acceptance/m17                # incl. slow tests (no -m filter)
python -m pytest --collect-only -q tests/acceptance
python tools/check_lock.py && ~/.claude/bin/acceptance-check
tools/pytest-safe -q -v tests/acceptance/m17 -k "G1 or G2 or G3 or G4 or G5"
PYTHONPATH=src tools/run-capped python -m su2plaq.j1.kswrap.loop candidate compress/programs/kslink_j1/F1-transcoder/004-split-3x3-mux-parallel-walk-cg92.py --full
```
(Driver: `results/tester/479/drive.sh`; no `-m` filter; Lean m3 ran alone in sequence.)

## Results

| folder | expected | passed | failed | wall | verdict |
|---|---|---|---|---|---|
| tests/unit | 0 failed | 1633 | 0 | 474 s | PASS (474: 1503; +130 new unit tests) |
| m2 (alone, -n 3) | all | 46 | 0 | 95 s | PASS |
| m0 | all | 34 | 0 | 15 s | PASS |
| m1 | all | 22 | 0 | 65 s | PASS |
| m2c | all | 28 | 0 | 57 s | PASS |
| m3 | all | 24 | 0 | 13 s | PASS |
| m3x | all | 4 | 0 | 6 s | PASS |
| m4 | all | 19 | 0 | 30 s | PASS |
| m5 | all | 56 | 0 | 862 s | PASS |
| m5x | all | 8 | 0 | 9 s | PASS |
| m6 | all | 33 | 0 | 1307 s | PASS |
| m7 | all | 29 | 0 | 11 s | PASS |
| m8 | all | 33 | 0 | 111 s | PASS |
| m9 | all | 28 | 0 | 966 s | PASS |
| m10 | all | 10 | 0 | 82 s | PASS |
| m11 | all | 33 | 0 | 57 s | PASS |
| m12 | all | 49 | 0 | 89 s | PASS |
| m13 | all | 30 | 0 | 265 s | PASS |
| m14 | all | 41 | 0 | 110 s | PASS |
| m15 | all | 23 | 0 | 43 s | PASS |
| m16 | all | 55 | 0 | 156 s | PASS |
| **m17** (-n 4, incl. slow) | all | 42 | 0 | 335 s | PASS |

Counts vs report 474: m0-m16 identical (sum 605); m17 new, 42 (647 total). Unit 1503 -> 1633.

| other check | expected | got | PASS/FAIL |
|---|---|---|---|
| `pytest --collect-only -q tests/acceptance` | clean | 647 tests collected in 0.39 s, no errors | PASS |
| `tools/check_lock.py` | OK | `LOCK OK` | PASS |
| `acceptance-check` | PASS (v27) | `PASS: tests/acceptance matches acceptance-v27` | PASS |
| m17 G1 core pin, G2 archive/live headline, G3 second engine, G4 before/after, G5 direct whole-step check (alone) | pass | 5 passed, 37 deselected, 88.5 s | PASS |
| `results/j1/kslink/compressed.json` provenance | clean, gate record, from ba5e0a0 | `git_commit ba5e0a0`, `git_dirty false`, `gate_record true`, command `tools/run-capped python scripts/m17_results.py`, seeds trial 0 / angle_set 20261107 / generality 20261110, 2026-12-04T08:40:17Z | PASS |
| headline in file | 1548 CX | `r04-F1-transcoder-004`: CX 1548, 46 qubits, $T_{\rm fixed}=1042$, $N_{\rm rot}=433$, $T_\varepsilon=28208$, depth_CT 59596, $\bar T=28140.1\pm17.2$, robust key [1548, 562802, 0, 1191368, 46], program sha256 `7859af14...096b`; stop reason `max_rounds`, 10 sessions; seed r00-seed-000 2756 CX; reduction vs general: CX $-97.05\,\%$, $\bar T$ $-64.58\,\%$ | PASS |
| `compressed_direct_check.json` provenance | complete, gate record | `complete true`, `gate_record true`, `git_commit 929227f` (the commit holding compressed.json whose headline it checks; `git_dirty false`), command `tools/run-capped python scripts/m17_direct_check.py`, seed svds_v0 20261204, `compressed_json_commit ba5e0a0`, program sha256 equal to headline | PASS |
| direct check numbers | error and error+leak $\le 10^{-10}$, certificate true | 38 416 inputs: error $7.82\times10^{-14}$, Schur $5.39\times10^{-13}$, leak 0, dropped quadrature $6.60\times10^{-12}$, certificate true, error $\le$ composition bound true (bound $3.66\times10^{-12}$); 2296 core-s, peak RSS 1.03 GiB | PASS |
| independent re-run of the headline (`candidate ... --full`) | 1548 CX, total_error < 1e-10 | `valid: ok [full, kind step, 70.8 s]`, sha256 `7859af14f5ca` (equals file), CX 1548, $T_{\rm fixed}$ 1042, $N_{\rm rot}$ 433, $T_\varepsilon$ 28208, depth_CT 59596, 46 qubits, core calls 1; total_error $3.659\times10^{-12}$ (block $3.80\times10^{-13}$, pruning $2.85\times10^{-12}$, leak 0, span 0), gauss $1.46\times10^{-11}$, method composition, 38 416 inputs; alternate angle sets err $3.38\times10^{-12}$, $3.76\times10^{-12}$, skeleton_equal True | PASS |
| re-run vs committed verification | same | committed total_error 3.659311e-12, block 3.7957e-13, gauss 1.4637e-11: identical | PASS |
| memory | no OOM / lost worker | none in any log (`grep -i oom/killed/lost worker`: no hits) | PASS |

## Side effect: modified tracked files
After the run `git status --short` showed exactly the five spinnet cert files (the `-1.0` -> `+1.0` string in the serialised target; 5 insertions, 5 deletions), written by m3/m3x/m4 as in 469/474:
```
results/spinnet/certs/spinnet-UB-o1-33d95284ebb7.json
results/spinnet/certs/spinnet-UB-o1-458a39365261.json
results/spinnet/certs/spinnet-UE-o1-df0c79b22d3f.json
results/spinnet/certs/spinnet-step-o1-066f66922ff8.json
results/spinnet/certs/spinnet-step-o1-b0a415d9322f.json
```
All five restored with `git checkout -- <those files>`; nothing else restored. Tree is clean apart from the untracked `results/tester/479/`. The candidate re-run and G1-G5 re-run (done after the restore) modified no tracked file.

## Failures
None.

## Notes
- Wall times are within about 6 % of report 474 for the slow folders (m5 862 vs 919 s, m6 1307 vs 1349 s, m9 966 vs 987 s); no benchmark conclusion is drawn here (benchmark mode comes after the audit).
- The direct-check file records commit `929227f` (not `ba5e0a0`) because it was produced after the compressed.json commit; it references `ba5e0a0` through `compressed_json_commit`, consistent.
- Pending/skip: none; the slow m17 tests ran in the m17 stream.
