# Tester report 484 — M18 audit 318 N13/N3/N5/N15 follow-up (mode: step)

- Date: 2026-12-06
- Git commit: 27ed7fe (working tree = builder's uncommitted diff on top)
- Prompt in force: prompts/506 (jmax=1 M18 report)
- Related: reports/audits/318-m18-jmax1-report.md (N3, N5, N13, N15, R2), reports/tests/482-m18-audit-318-fix.md
- Raw numbers: `results/tester/484/split.json`

## Commands
```
tools/pytest-safe -n 8 -q tests/unit                                  # 1714 passed, 504 s
tools/pytest-safe -n 4 -q -m "not slow" tests/acceptance/m18          # 19 passed, 2 failed (D1, R1; expected)
python tools/check_lock.py && ~/.claude/bin/acceptance-check          # LOCK OK; PASS acceptance-v28
python /tmp/claude-1000/s/933190152596/scratchpad/indep.py            # independent rotation split
python /tmp/claude-1000/s/933190152596/scratchpad/render.py           # j1_report.gate_table(out=False) + _caveat_text of C01/C03/C12/C16
graphify update . ; graphify affected classify_rotations
```
`graphify affected classify_rotations` lists `measure_rotation_split` and `_caveats` (the only callers), both covered by the unit tests and by M18 G1/R1/D1/H1.

## Results

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| unit suite (all) | 1702 + new tests | 1714 passed (12 new: 11 in test_crosscheck_j1_report_unit.py, 1 slow in the split file) | 0 failures | PASS |
| new slow test `test_measure_rotation_split_...` | 321 + 112 + 16 | passed (inside the 1714) | exact | PASS |
| m18 not-slow | only D1, R1 fail ("block 'caveats' differs") | 19 pass; D1 fails with `block 'caveats' differs from j1_report.render()`, R1 fails at `all(blocks[k] in md ...)` | exactly these 2 | PASS (as expected, pending re-render) |
| check_lock / acceptance-check | pass | LOCK OK; PASS (acceptance-v28) | - | PASS |
| `git status --short` | only builder files | `M src/.../j1_report.py`, `M tests/unit/test_crosscheck_j1_report_unit.py`, `?? tests/unit/test_crosscheck_j1_report_split_unit.py` | - | PASS |
| KS-link headline r04-F1-transcoder-004, independent split at 5 pairs of my own choosing | 321 linear / 112 const synth / 16 const exact | 449 params: 321 / 112 / 16, 0 other (own lstsq, own constant test, own multiple-of-$\pi/4$ test on the nominal angles) | linear residual 1e-9, constant spread 1e-12 | PASS |
| builder `measure_rotation_split` | same | 321 / 112 / 16, linear_exact 0, idle 0 | exact | PASS |
| spin-network core r07-F3-valueflags-007 | 321 linear rotations | 321 params, all linear, 0 constant | exact | PASS |
| split vs archive | $n_{rot}=321+112=433$, $n_{const}=112+16=128$ | archive entry n_rot 433, n_const 128; `_caveats` raises ValueError otherwise (unit test `..._rejects_a_disagreement_with_the_archive` passes) | exact | PASS |
| `gate_table` recomputed from the committed files | tables unchanged except wording | rows identical to committed gate-table.json; only C06 numbers gain `n_params`, `measured: true` (linear/constant values identical 321/112/16) | - | PASS |

## Diff review (item 1)
- `SECOND_ENGINE_KS_CODES = 12`: equals the sample size of both locked tests (`tests/acceptance/m18/test_j1_report_gate.py:72` `choice(len(codes), size=12)`, and `m17/test_j1_kswrap_gate.py` `check_g3(n_inputs=12)`); locked `m18/test_j1_report_tables.py:376` asserts `second_engine_codes == 12`. Allowed. The new unit test also asserts constant == 12 == C07 value.
- No `except` / bare pass added (grep of the diff). Errors are ValueErrors: fewer than 3 pairs, shape mismatch, parameter neither linear nor constant, split disagrees with archive.
- Lean status now `entry["lean"]["status"]` from the archive entry (KeyError if absent, not defaulted); unit test flips it to "certified" and sees the change. All three headlines read `n_a`, so the rendered C12 text is unchanged ("No Lean certificate exists ...").
- `SPLIT_PAIRS = 3` is a measurement setting (three first pairs of `ANGLE_SET` plus the nominal pair), not a physics number. Builder measured at ANGLE_SET[0..2] + nominal; I used five different pairs and got the same split.
- Classification mirrors `j1.kswrap.robust.linear_or_constant` (no-intercept least squares, `LINEAR_TOL` 1e-9, `CONST_TOL` 1e-12), reusing the constants from `compress.robust`/`kswrap.robust`; the audit's suggestion of `angle_offsets` was not used, but the result is equal to my independent count.

## Rendered caveat wording (item 3)
Checked against the locked tests, METHODS and the audits:
- C03: "second engine ... on all 650 inner codes for the spin network and all 650 for LSH, but for the KS link basis on 12 seeded codes of 38 416 only ... spot check, not a certificate (METHODS §14.15(e))". Matches test_j1_report_gate.py V2 (650 / 650 / 12 of 38416; `U.N_INPUTS`) and METHODS §14.15(e) ("a spot check"). The only declined pair is pair 9 ($\beta=1.1817$) for all three encodings (robust-pairs.json), so "the second engine checks the core on all 650 codes at that pair" is correct; the KS-link core `entry_id` is `r07-F3-valueflags-007` = the spin-network headline (checked in compressed.json). "321 angle-linear, as many as the core has (321), plus 112 constant and 16 exact constant" matches my measurement and is labelled "an inference from these counts". "Composition verdict verifies the basis change at the accepted pairs" matches METHODS §14.15(e). The earlier word "covered" is gone.
- C01: "The order of the 16 class factors (class 0000 first, s = 0 to 15) is a convention of METHODS §14.3; no physics singles it out." Matches METHODS §14.3 (U_B = U_15...U_0, class 0000 first) and audit 312 N6(b).
- C16: "The round counts include the seed round 0 (the seeds, before any proposer round)." Matches audit 318 N5 (`stop.rounds` counts round 0; `last_round` = 4).
- C12: unchanged text while all statuses are `n_a`; branches otherwise.
Audit 318 R2 is closed by this change: the split behind the C03 note is now measured, not a formula.

## Failures
None. D1 and R1 fail only because the committed `tables.md` / report 15 blocks still carry the old caveat text; the coordinator's re-render after commit is expected to turn them green. Not verified here: the post-re-render state of D1/R1/H1, and the slow acceptance tests (V2, V3) were not run in step mode.

## Observations (not failures)
- Per-parameter classification assumes the headline skeleton is identical at all measured pairs; `_build`/`rotation_angles` would give a ragged array otherwise and numpy would raise; fine.
- One-line caveat: the "inference" in C03 (wrap adds only angle-independent rotations) rests on the equal counts 321 = 321, not on matching the same gate indices; the wording says so.

VERDICT: PASS
