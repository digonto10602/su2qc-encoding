# Fix 003 — M18 audit 318: prose fixes in Report 15 and the explainer page (N1–N12, N15)

- Date: 2026-12-04
- Git commit: `57ed62b` (HEAD; edits uncommitted, the coordinator commits after the tester)
- Prompt in force: `prompts/506-jmax1-m18-report.md` (§7.1 prose rule, §7.3 page rule, §9 wording rule)
- Related: `reports/audits/318-m18-jmax1-report.md` (FAIL, the failure fixed here), `reports/tests/481-m18-gate-full.md` (full gate PASS before the audit); audits 312, 315, 316, 317 (sources of the caveat qualifiers)
- Fixer: Claude Opus 5.5 (high)

## 1. The failure

Audit 318 returned FAIL on prose only (code and numbers correct): N1 wrong magnetic coupling in Report 15 Terms; N2 two "Honest limits" sentences of the page weaker than their caveats; N3 caveat C03 calls the KS-link second-engine check (12 of 38 416 codes) "covered". Twelve non-blocking notes N4–N15.

Scope given by the coordinator: prose only, outside the `<!-- m18:begin/end -->` blocks of `docs/report-15-jmax1-cross-encoding.md` and outside the `m18-data` JSON block of `docs/report-14-plaquette-explainer.html`. No change to `src/su2plaq/crosscheck/j1_report.py` (N3 option (a)), no re-run of steps 18.5–18.7. N13 (code) and N14 (numpy / `CLAUDE.md`) are left for the coordinator.

## 2. Root cause

Not a code bug. The hand-written text around the generated blocks stated (i) the standard KS normalisation $\tfrac1{2g^2}H_B$ instead of the project's $H=\tfrac{g^2}2H_E+\tfrac1{g^2}H_B$, $H_B=-(\mathrm{Tr}\,U_P+\mathrm{Tr}\,U_P^\dagger)$ (METHODS §2), and (ii) several caveats in a stronger form than their audit notes. The generated caveat text C03 itself still says "covered"; per the coordinator's instruction it is qualified by a hand-written note right after the block, not by changing `render`.

## 3. Checks that the new prose is backed by files (no hypotheses needed: wording fix)

- Second-engine coverage: `tests/acceptance/m18/test_j1_report_gate.py:57-72` (spin network and LSH `cols = np.arange(650)`; KS link `choice(len(codes), size=12)`), METHODS §14.15(e) ("a spot check").
- KS-link core = spin-network headline: `robust-pairs.json` `records.kslink_j1.core_program_sha256` = `records.spinnet_j1.program_sha256` = `676d5da7…`.
- Wrap rotations angle-independent: C06 numbers in `gate-table.json` (`rotations`: 321 linear, 112 constant synthesised, 16 constant exact) and audit 317 N3.
- Every result number added outside the blocks is in the three JSON files (script check in this session: 650, 12, 38 416, 112, 16, 19, 9, 5, 8, 0.5 all present). Plan parameters are attributed to their plan sections (N6).
- Literature attributions only from `docs/METHODS.md` §2, §14.3, §14.15 and `reports/research/404` (Jiang, Klco, Di Matteo for arXiv:2506.10945; DLMF §28.2; Bauer, D'Andrea, Freytsis, Grabowska arXiv:2307.11829 App. B; Ligterink, Walet, Bishop hep-lat/0001028; Horn and Johnson Thm 4.3.28). Not checked online; the report says so.
- LSH and KS mechanisms (N4): `compress/discoveries/lsh_j1.md` (r02-F3-native-002, r03-F3-native-003), the SUMMARY of `compress/programs/lsh_j1/F2-relaxed/004-…py` ("Z4 phase fix"), `compress/discoveries/kslink_j1.md` (r03-F2, r03-F3, r04-F1: $\tfrac\pi8k+\tfrac\varphi4d$ mod $4\pi$, $\mathbb Z/32$, MILP for frame sets), $\cos(\varphi/2)=\sqrt{2/3}$ from `compress/programs/kslink_j1/F1-transcoder/004-…py:15`.

## 4. Per-note table

| Note | Status | Change (file:line after the edit) |
|---|---|---|
| N1 (blocking) | done | report:11-13 — METHODS §2 Hamiltonian with explicit $H_B$, $U_P$ defined, "standard KS texts use $\tfrac1{2g^2}$; only the angle map changes" |
| N2 (blocking) | done | page:341 (C03: "the search could only keep circuits this simulator can check; each headline is the best such circuit found"); page:342 (C06: "$\bar T$ also higher than that of the seed its loop started from (Report 15, C06)"); no number typed |
| N3 (blocking) | done, option (a) | report:210 note on C03 after the caveats block (12 of 38 416 seeded codes = spot check; 650 codes for spin network and LSH; core = spin-network headline by hash; wrap angle-independent, 112 + 16; composition verdict at the 19 accepted pairs); report:28 (Terms "Second engine"); report:46 (§2 "How every circuit was verified"); page:341 (C03); page:367 (glossary "Declined"); page text uses "a seeded sample" (no typed number, §7.3) |
| N4 | done | report:167 (LSH line 3: 4-T relative-phase AND gadget with XOR control, Z4 phase fix or corner-spin phases; r01-F1 rule marked as not used); report:174 (KS line 3: Walsh-mask congruences, $\mathbb Z/32$, MILP for frame sets) |
| N5 | done (prose) | report:211 note on C16 (round counts include seed round 0); report:44 ("8 rounds counting the seed round 0"); report:223 ("4 proposer rounds"). Rendered C16 text unchanged (needs a re-render) |
| N6 | done | report:218 (`PRUNE_FRACTION_J1` → prompts/500 §6 T2, §9 Q2); report:222 (prompts/503 §9); report:223 (prompts/504 §3 item 6, §10 Q2); report:232 (14 min / 1.9 GB → planning estimate, prompts/506 §0, §9); report:17 and 40 ("three two-qubit fields" → prompts/503 §2, §9 Q2). Note: the audit named "prompts/503 §10"; the decisions are in §9 of that plan (§10 is the cost) |
| N7 | done | report:30 (Horn–Johnson Thm 4.3.28), report:31 (DLMF §28.2, Eqs. 28.2.1, 28.2.28; Bauer et al. arXiv:2307.11829 App. B, $q=-8/g^4$), report:246 (Jiang, Klco, Di Matteo for arXiv:2506.10945; DLMF; Bauer et al.; Ligterink–Walet–Bishop; Horn–Johnson; statement that attributions were not re-checked online) |
| N8 | done | report:18 ($U_E(\alpha)=e^{-i\alpha H_E^{\rm inner}}$, outer electric energy commutes, METHODS §2) |
| N9 | done | report:126 ("at the angle pairs of the 'pairs verified' column … its target (the class-product step, caveat C01, not $e^{-i\beta H_B}$)"); page:308 ("Every headline was verified on every physical input at three angle pairs …; Clifford+T versions bounded, not simulated; one cost pair declined") |
| N10 | done | page:366 (Core = "the compressed spin-network step $U_B(\beta)U_E(\alpha)$") |
| N11 | done | page:296 ("two spin-1 links"; general case $J\in\{0,\tfrac12,1,\tfrac32,2\}$ with the parity of $2J$ fixed by the link spins) |
| N12 | done | report:16 (Terms "Corner spin"), report:24 (Terms "Core / wrap": KS magnetic labels; sufficient condition; necessary-and-sufficient form from METHODS §14.13(c), audit 316 N2), report:44 (§2) |
| N13 | not done | code (`j1_report.py:276`, `:386-387`); out of scope (would change hashed/generator code and force 18.5–18.7) — coordinator |
| N14 | not done | numpy 2.5.4 vs `CLAUDE.md` 2.5.2 — coordinator (edit `CLAUDE.md` or environment, record in STATUS) |
| N15 | done (prose) | report:209 note on C01 (class order $s=0\to15$ is a convention; audit 312 N6(b)); rendered C01 unchanged |

## 5. Diff summary

- `docs/report-15-jmax1-cross-encoding.md`: Terms (Hamiltonian, corner spin, encoding, Trotter step, core/wrap, second engine, interlacing, Mathieu), §2 (register source, round counting, wrap rule, second-engine coverage), §3.3 (target wording), §3.5 (LSH line 3, KS line 3), §4 (new "Notes on the caveats" with C01, C03, C16 after `<!-- m18:end caveats -->`; plan attributions in the decisions table), §5 (cost attribution), §6 (literature). No byte inside the five marker blocks changed.
- `docs/report-14-plaquette-explainer.html`: section 8 lines 296, 308, 341, 342; glossary lines 366, 367. The `m18-data` block is unchanged.
- No source, test, or result file changed. No regression test added: the change is prose; the locked D1 and H1 already pin the blocks and the data element, and the prose rules (§7.1, §7.3) are auditor checks, not tests.

## 6. Commands and output (env `coding`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`)

```
tools/run-capped python scripts/m18_results.py --embed docs/report-15-jmax1-cross-encoding.md   -> embed docs/report-15-jmax1-cross-encoding.md False
tools/run-capped python scripts/m18_results.py --html docs/report-14-plaquette-explainer.html   -> embed docs/report-14-plaquette-explainer.html False
tools/pytest-safe -n 4 -q -m "not slow" tests/acceptance/m18                                     -> 21 passed in 25.52s
tools/pytest-safe -n 0 -rA -m "not slow" tests/acceptance/m18 -k "D1 or G1 or H1"                -> G1, D1, H1 PASSED (3 passed, 20 deselected)
tools/pytest-safe -n 8 -q tests/unit -k "m18 or truncation or j1_report"                         -> 63 passed in 9.00s
pytest --collect-only -q tests/acceptance                                                        -> 670 tests collected
HTML: html.parser tag balance clean; m18-data JSON parses; node --check on the 3 inline scripts -> ok
graphify update .                                                                                -> code graph updated
```

## 7. Verdict

FIXED (prose). Blocking N1, N2, N3 and non-blocking N4–N12, N15 done in prose; N13, N14 left for the coordinator. Recommended: tester `step` on D1/H1 and a re-read of the new section-4 notes by the auditor (re-audit of N1–N3), then commit. If the blocks are ever re-rendered, fold N3 (C03 qualifier), N5 (rounds 0–4) and N15 into `_caveat_text` at the same time so the hand notes can be dropped.
