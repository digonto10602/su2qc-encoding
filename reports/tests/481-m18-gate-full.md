# Tester report 481 — M18 milestone gate, mode `full`

- Date: 2026-12-04
- Git commit: `0e073e5` (steps 18.0–18.7: 5b95b74, 9d7e26d, 6e3d93a, 0e073e5)
- Prompt in force (track): `prompts/506-jmax1-m18-report.md`; locked tests `tests/acceptance/m18`, tag `acceptance-v28`
- Related: `reports/tests/480-m18-steps-0-3.md`
- Mode: full (PENDING counts as FAIL; there were none)
- Machine: omnicommander, 20 cores, 31 GiB, `su2qc.slice` 11 GiB; `OMP/OPENBLAS/MKL_NUM_THREADS=1`; one stream at a time.

## Verdict: PASS

Unit 1696 passed; acceptance 670 passed, 0 failed, 0 pending, 0 skipped. `check_lock`, `acceptance-check` and collection all clean. No new failure.

## Commands

```
tools/pytest-safe -n 8 -q tests/unit
tools/pytest-safe -n 8 -q tests/acceptance/<dir>      # dir in m0 m1 m2c m3x m4 m5 m5x m6 m7 m8 m10 m11 m12 m13 m14 m15 m16 m17 m18
tools/pytest-safe -n 3 -q tests/acceptance/m2         # alone
tools/pytest-safe -n 1 -q tests/acceptance/m3         # alone (Lean suite)
tools/pytest-safe -n 8 -q tests/acceptance/m9         # last, alone
python -m pytest --collect-only -q tests/acceptance
python tools/check_lock.py && ~/.claude/bin/acceptance-check
graphify update .
```
No `-m` filter was used, so slow tests (m18 V2, V3; m5 `step` and Lean; m6) were included. Raw per-directory logs and the one-line summary were written to the session scratchpad (`.../scratchpad/gate/`), not to the project.

## Results per suite

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| tests/unit | all pass | 1696 passed, 154 warnings, 445 s | — | PASS |
| m0 | all pass | 34 passed, 15 s | — | PASS |
| m1 | all pass | 22 passed, 65 s | — | PASS |
| m2c | all pass | 28 passed, 35 s | — | PASS |
| m3x | all pass | 4 passed, 12 s | — | PASS |
| m4 | all pass | 19 passed, 30 s | — | PASS |
| m5 | all pass | 56 passed, 874 s | — | PASS |
| m5x | all pass | 8 passed, 8 s | — | PASS |
| m6 | all pass | 33 passed, 1316 s | — | PASS |
| m7 | all pass | 29 passed, 12 s | — | PASS |
| m8 | all pass | 33 passed, 111 s | — | PASS |
| m10 | all pass | 10 passed, 83 s | — | PASS |
| m11 | all pass | 33 passed, 56 s | — | PASS |
| m12 | all pass | 49 passed, 90 s | — | PASS |
| m13 | all pass | 30 passed, 265 s | — | PASS |
| m14 | all pass | 41 passed, 112 s | — | PASS |
| m15 | all pass | 23 passed, 43 s | — | PASS |
| m16 | all pass | 55 passed, 139 s | — | PASS |
| m17 | all pass | 42 passed, 233 s | — | PASS |
| m18 (incl. slow V2, V3) | all pass | 23 passed (21 not-slow + 2 slow), 107 s | — | PASS |
| m2 (`-n 3`, alone) | all pass | 46 passed, 88 s | — | PASS |
| m3 (`-n 1`, alone, Lean) | all pass | 24 passed, 18 s | — | PASS |
| m9 (alone) | all pass | 28 passed, 963 s | — | PASS |
| acceptance total | 670 | 670 passed (sum of the 22 rows above) | — | PASS |
| `pytest --collect-only -q tests/acceptance` | clean, 670 | 670 collected, no errors, 0.55 s | exact | PASS |
| `tools/check_lock.py` | LOCK OK | `LOCK OK` | — | PASS |
| `~/.claude/bin/acceptance-check` | PASS | `PASS: tests/acceptance matches acceptance-v28` | — | PASS |

Acceptance wall time summed over directories: about 3 640 s (about 61 min); unit 445 s.

## Step 18.7 extra check: explainer page

File `docs/report-14-plaquette-explainer.html`.

1. The page has one `<script type="application/json" id="m18-data">` block (schema, `git_commit`, `headline_rule`, `states`, `rows`, ...). Its rows have `j1.headline_cx`: KS link 1548, spin network 812, LSH 978; rishon and fuzzy have `j1: null` ("not applicable", Block B/C).
2. The numbers shown are not typed in the HTML. Every `<span class="k" data-m18="...">` is filled by the page script, which reads `JSON.parse(document.getElementById('m18-data').textContent)`, flattens it into `V['<encoding>.<key>']`, and throws if a key is missing.
3. Headless render (`chromium --headless=new --dump-dom`, virtual time 5 s, exit 0): the DOM contains `kslink_j1.headline_cx` = "1 548" (written with a space group separator, equal to 1548), `spinnet_j1.headline_cx` = 812, `lsh_j1.headline_cx` = 978; `spinnet_j1.half.headline_cx` = 31; no empty `data-m18` span remains (0 of them).
4. Independent source files: `results/j1/kslink/compressed.json` `headline.metrics.cx` = 1548 (summary core 812 + wrap 736); `results/j1/spinnet/m13-compressed.json` `headline.cx` = 812; `results/j1/lsh/compressed.json` `headline.metrics.cx` = 978 (812 + 166).

| value | data block | rendered page | results file | verdict |
|---|---|---|---|---|
| KS link headline CX | 1548 | 1548 ("1 548") | 1548 | PASS |
| spin network headline CX | 812 | 812 | 812 | PASS |
| LSH headline CX | 978 | 978 | 978 | PASS |

`test_M18_H1_explainer_page` also passed in m18.

Observation (not a failure): the page groups digits by a space from 1000 up ("1 548"), while the plan's table blocks in the Markdown report write 1548 without a space below 10 000. This does not violate any locked test; the value is identical.

## Tracked files rewritten by the run (known issue)

After the run `git status --short` showed exactly these 5 modified tracked files, the same known issue as in earlier gates (the spinnet cert rewrite by m3/m3x/m4 tests; `program_sha256` unchanged, only the JSON line differs):

```
results/spinnet/certs/spinnet-UB-o1-33d95284ebb7.json
results/spinnet/certs/spinnet-UB-o1-458a39365261.json
results/spinnet/certs/spinnet-UE-o1-df0c79b22d3f.json
results/spinnet/certs/spinnet-step-o1-066f66922ff8.json
results/spinnet/certs/spinnet-step-o1-b0a415d9322f.json
```
Restored with `git checkout -- <each file>`; `git status --short` is now empty. Nothing was deleted. Guess (label: guess): the Lean-certificate writer in the m3/m4 tests re-serialises the cert with a fresh field (timestamp or path) each run; worth a separate cleanup step so the tests do not write into tracked files.

## Other notes

- No test was skipped, xfailed or edited; no tolerance changed; no source, test or doc file was edited by this run.
- Other sessions' idle waiter processes and a Lean `AxiomCheck` job were visible on the machine at the start; peak load stayed inside the slice and no OOM kill occurred.
- Results are not new physics numbers, so no `results/` file was written; the counts above are reproducible from the commands listed.
