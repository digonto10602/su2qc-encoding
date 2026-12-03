# Report 474 — M15 milestone gate, tester mode `full`

- Date: 2026-12-03
- Commit: `af76917` at start and end of every folder (logged in `results/tester/474/progress.log`). The brief named `c235b7a`; the only commit after it is `af76917` ("STATUS: M15 loop stopped..."), which touches only `notes/STATUS.md`, so code, tests and results are identical.
- Prompt in force: `prompts/504` (M15; M12-M14, M16 by `prompts/500-503`). Lock on disk: acceptance-v26.
- Related: reports/tests/469 (previous full gate, procedure copied), 471-473 (M15 steps).
- Raw logs: `results/tester/474/` (`progress.log`, one `.log` per folder, `m15_G.log`, `rerun_candidate.log`, `summary.json`, `git-status-after.txt`). Machine: omnicommander, 20 cores, shared slice cap 11 GiB, one stream at a time.

## Verdict: PASS

Unit 1503/1503. Acceptance m0-m16: 605 of 605 passed, 0 failed, 0 skipped, 0 pending (469 had m15 at 19/23 with 4 expected-pending; now 23/23). Collect clean, lock OK, acceptance-check PASS. M15 provenance verified and the headline independently reproduced.

## Commands
```
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
tools/pytest-safe -n 8 -q -rfE tests/unit
tools/pytest-safe -n 3 -q -rfEs tests/acceptance/m2                 # alone
tools/pytest-safe -n 8 -q -rfEs tests/acceptance/<m>                # m0 m1 m2c m3 m3x m4 m5 m5x m6 m7 m8 m9 m10 m11 m12 m13 m14 m15 m16, sequential
python -m pytest --collect-only -q tests/acceptance
python tools/check_lock.py && ~/.claude/bin/acceptance-check
tools/pytest-safe -q -v tests/acceptance/m15 -k "G1 or G2 or G3 or G4"
PYTHONPATH=src tools/run-capped python -m su2plaq.j1.wrap.loop candidate compress/programs/lsh_j1/F2-relaxed/004-reordered-gauss-sites-depth.py --full
```
(Driver: scratchpad `drive.sh`, no `-m` filter.) The first attempt of the candidate re-run failed at once with `No module named 'su2plaq'` because `PYTHONPATH=src` was not set (pytest sets it through `pythonpath = src`); it was repeated with `PYTHONPATH=src`, no code touched.

## Results

| folder | expected | passed | failed | wall | verdict |
|---|---|---|---|---|---|
| tests/unit | 0 failed | 1503 | 0 | 477 s | PASS (469: 1473; +30 new unit tests) |
| m2 (alone, -n 3) | all | 46 | 0 | 91 s | PASS |
| m0 | all | 34 | 0 | 15 s | PASS |
| m1 | all | 22 | 0 | 108 s | PASS |
| m2c | all | 28 | 0 | 64 s | PASS |
| m3 | all | 24 | 0 | 11 s | PASS |
| m3x | all | 4 | 0 | 6 s | PASS |
| m4 | all | 19 | 0 | 34 s | PASS |
| m5 | all | 56 | 0 | 919 s | PASS |
| m5x | all | 8 | 0 | 6 s | PASS |
| m6 | all | 33 | 0 | 1349 s | PASS |
| m7 | all | 29 | 0 | 18 s | PASS |
| m8 | all | 33 | 0 | 115 s | PASS |
| m9 | all | 28 | 0 | 987 s | PASS |
| m10 | all | 10 | 0 | 89 s | PASS |
| m11 | all | 33 | 0 | 70 s | PASS |
| m12 | all | 49 | 0 | 92 s | PASS |
| m13 | all | 30 | 0 | 274 s | PASS |
| m14 | all | 41 | 0 | 114 s | PASS |
| **m15** | all | 23 | 0 | 46 s | PASS (469: 19 + 4 pending) |
| m16 | all | 55 | 0 | 161 s | PASS |

Counts vs report 469: every folder identical (m0-m14, m16); only m15 changed (19 -> 23) and unit (1473 -> 1503). Total acceptance 605 passed, 0 failed.

| other check | expected | got | PASS/FAIL |
|---|---|---|---|
| `pytest --collect-only -q tests/acceptance` | clean | 605 tests collected in 0.42 s, no errors | PASS |
| `tools/check_lock.py` | OK | `LOCK OK` | PASS |
| `acceptance-check` | PASS | `PASS: tests/acceptance matches acceptance-v26` | PASS |
| m15 G1, G2, G3, G4 (alone) | pass | 4 passed, 19 deselected, 47.9 s | PASS |
| `results/j1/lsh/compressed.json` provenance | clean, gate record, commit 75f605b | `git_commit 75f605b`, `git_dirty false`, `gate_record true`, command `tools/run-capped python scripts/m15_results.py`, seeds trial 0 / angle_set 20261107 / generality 20261110, 2026-12-03T21:06:23Z | PASS |
| headline in file | 978 CX | `r04-F2-relaxed-004`: CX 978 (core 812 + wrap 166, native gain 338, seed 1316), 42 qubits, $T_{\rm fixed}=538$, $N_{\rm rot}=321$, $T_\varepsilon=20760$, $\bar T=20692.1\pm17.2$, stop reason `max_rounds`, 10 sessions | PASS |
| independent re-run of the headline (`candidate ... --full`) | 978 CX, total_error < 1e-10 | `valid: ok [full, 36.7 s]`, sha256 `f1717f06e0db` (equals file), CX 978, $T_{\rm fixed}$ 538, $N_{\rm rot}$ 321, $T_\varepsilon$ 20760, depth_CT 51276, 42 qubits; total_error $4.75\times10^{-13}$ (block $2.8\times10^{-14}$, pruning $4.47\times10^{-13}$, leak 0, span 0), gauss 0; alternate angle sets err $3.83\times10^{-13}$, $5.75\times10^{-13}$, skeleton_equal True | PASS |
| re-run vs committed verification | same | committed total_error 4.750048e-13 (nominal), 3.83e-13, 5.75e-13: identical to the re-run | PASS |
| memory | no OOM / lost worker | none in any log | PASS |

## Side effect: modified tracked files
After the run `git status --short` showed exactly the five spinnet cert files (the `-1.0` -> `+1.0` string inside the serialised target; 5 insertions, 5 deletions):
```
results/spinnet/certs/spinnet-UB-o1-33d95284ebb7.json
results/spinnet/certs/spinnet-UB-o1-458a39365261.json
results/spinnet/certs/spinnet-UE-o1-df0c79b22d3f.json
results/spinnet/certs/spinnet-step-o1-066f66922ff8.json
results/spinnet/certs/spinnet-step-o1-b0a415d9322f.json
```
All five restored with `git checkout -- <those files>`; nothing else restored. Tree now clean apart from the new untracked `results/tester/474/`. Same behaviour as in 469 (the writer should be fixed to skip identical content or the committed certs regenerated; does not affect any verdict).

## Failures
None.

## Notes
- Wall times are within 4-10 % above report 469 for the slow folders (m5 919 vs 814 s, m6 1349 vs 1272 s, m9 987 vs 956 s) because the m15 gate was run with the machine otherwise idle; no benchmark conclusion is drawn here (benchmark mode comes after the audit).
- `--full` candidate needs `PYTHONPATH=src` when invoked outside pytest.
