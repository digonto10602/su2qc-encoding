# Audit 318 — M18 gate: cross-encoding report at $j_{\max}=1$ (truncation code, Report 15, explainer section 8)

- Date: 2026-12-04
- Git commit audited: `88fbf3f` (HEAD); diff `672aca2..88fbf3f` (commits `5b95b74`, `9d7e26d`, `6e3d93a`, `0e073e5`, `88fbf3f`)
- Prompt in force: `prompts/506-jmax1-m18-report.md` (§1, §3, §7, §9, §10); methods `docs/METHODS.md` §2, §14.3, §14.15
- Related: `reports/tests/480-m18-steps-0-3.md`, `reports/tests/481-m18-gate-full.md` (full gate PASS, 670/670, unit 1696); audits `312`–`317`
- Auditor: Claude Opus 5.5 (high). Read-only except this file. Orientation by `graphify query/explain` on `truncation.py`, `mathieu_level`, `j1_report.py`.

## Verdict: FAIL (3 blocking wording issues; the code and the numbers are correct)

The physics code is correct. I re-derived the Mathieu limit and checked it with my own matrix (below). Every table number is generated, and the prose numbers I checked are in the three JSON files. The problems are in the report and page prose.
- **N1:** Report 15 gives the wrong magnetic coupling for the project Hamiltonian.
- **N2:** Two of the page's "honest limits" sentences are weaker than their audit notes.
- **N3:** Caveat C03 calls a 12-code spot check "covered".

Plan §9 makes a caveat that is weaker than its source a blocking issue. N1 is a wrong physics definition. All three fixes are one or two sentences each.

## Independent checks run (commands in the `coding` env, `OMP/OPENBLAS/MKL_NUM_THREADS=1`)

1. **Mathieu closed-sector limit, own derivation and own matrix.** I used the closed-sector loop states $|j\rangle$ with $H_E$ diagonal $2g^2j(j+1)$ (four inner links) and $\tfrac1{g^2}H_B=-\tfrac{2}{g^2}{\rm Tr}U$, which has off-diagonal $-2/g^2$ since ${\rm Tr}U\chi_j=\chi_{j-1/2}+\chi_{j+1/2}$. With $f=\sin\varphi\,\psi$ this gives $Hf=-\tfrac{g^2}{2}f''-\tfrac{g^2}{2}f-\tfrac4{g^2}\cos\varphi f$. Setting $\varphi=2z$ gives $a=8E/g^2+4$ and $q=-16/g^4$ on the odd, period-$\pi$ functions ${\rm se}_{2n}$. Using $b_{2n}(-q)=b_{2n}(q)$ (DLMF Eq. 28.2.28):
   $$E_k=\frac{g^2}{8}\Big(b_{2k+2}\big(16/g^4\big)-4\Big).$$
   This matches METHODS §14.15(d) and `truncation.py:121-127`. Numerical check: a 60-mode sine basis on $[0,\pi]$ (a different matrix from the project's) agrees with `closed_exact` for $k=0,1$ at $g^2=0.5,1,2$ to all printed digits:
   - lowest levels: $-5.33051586$, $-1.66676372$, $-0.31327974$;
   - truncation errors: $1.68798$/$0.46330$, $0.28076$/$0.023605$, $1.0504\times10^{-2}$/$8.522\times10^{-5}$ at $j_{\max}=\tfrac12$/$1$.

   These equal `truncation.json` and Table 4. (Inline script, scratchpad only.)
2. **Normalisation of $K$ against the project Hamiltonian.** The closed block of `physical_blocks(1.0)` (outer pattern all 0) is the $3\times3$ matrix with $-2$ on the off-diagonals and $0$ on the diagonal, on the labels $j=0,\tfrac12,1$. This is exactly $H_B=-({\rm Tr}U_P+{\rm h.c.})$ with the $\tfrac1{g^2}$ coupling of METHODS §2.
3. **Interlacing at $g^2=1$.** I recomputed the margins from `physical_levels`: $\min_k[\lambda_k(H^{(1/2)})-\lambda_k(H^{(1)})]=0.2572$ and $\min_k[\lambda_{k+64\,817}(H^{(1)})-\lambda_k(H^{(1/2)})]=7.423$. Both equal METHODS §14.15(b).
4. **Prose numbers of Report 15 outside the five blocks.** I extracted every numeric token outside the markers and searched for it in the three JSON files. Every result number is present, or is a rounding of a stored value: 2.81e-01 and 2.36e-02 are `closed.1.0.error_e0`, "about 151" is `growth.states` = 150.69, and "97–98 %" is `reduction.cx`. The exceptions are plan parameters (N6).

## Checklist

| Item | Verdict | Where |
|---|---|---|
| Equations in code = METHODS §14.15 term by term: principal block, leak $\lVert(1-P)KP\rVert_2$, outer-pattern blocks $\tfrac1{g^2}K[A_o,A_o]+\tfrac{g^2}2{\rm diag}(\cdot)$, tridiagonal closed sector, Mathieu value | OK | `truncation.py:60-127`; METHODS §14.15(b)–(d) |
| Mathieu formula and normalisation against $H=\tfrac{g^2}2H_E+\tfrac1{g^2}H_B$ | OK in code and METHODS; **ISSUE in Report 15 Terms** | `truncation.py:121-127`; report line 11 → **N1** |
| Interlacing statement and margins (lower and upper, $k+65\,250-433$) | OK | `j1_report.py:221`; METHODS §14.15(b) |
| Trace sum rule ($K$ has zero diagonal) | OK | locked X2; METHODS §14.15(c) |
| Split error $\lVert U_B-e^{-i\beta H_B}\rVert_2$: copied from `step.json`, not recomputed | OK (audited in 312 N6) | `j1_report.py:233` |
| Time-evolution sign and ordering ($U_1=U_B(\beta)U_E(\alpha)$, 16-class order) | N/A (no new circuit); report wording N8 | — |
| Basis / index conventions (outer-pattern grouping, inner labels, little-endian) | OK | `truncation.py:48-57` (labels from `exact.spinnet`) |
| Truncation choices ($j_{\max}=\tfrac12,1$ built; closed sector any half-integer) | OK | `truncation.py:37-41, 106-118` |
| Normalisation of states and observables | OK | levels real (`eigvalsh`) |
| Precision float64 | OK | all of `truncation.py`; JSON floats |
| Randomness: angle set seeded (20261107, sha recorded), second-engine codes seeded (`ENGINE_SEED`) | OK | `j1_report.py:200`; `tests/acceptance/m18/test_j1_report_gate.py:72` |
| Tests exercise production code (`robust_pairs` uses each loop's own `one_verdict` and `build_circuits`; D1/H1 compare with the generator) | OK | `j1_report.py:134-145, 168-204` |
| Tolerances justified | OK | plan §6 |
| No hard-coded answers in source | OK with note (Lean status typed) | `j1_report.py:276` → N13 |
| Picks: headline / T-first / Pareto definitions = METHODS §14.15(f), §13.6 | OK | `j1_report.py:301-314` |
| Growth and reduction factors | OK | `j1_report.py:462-466` |
| Provenance (clean commit `5b95b74`, command, commit map) | OK | G1, S1 green (tests 481) |
| Report 15 (a): prose numbers in the three JSON files | OK except plan parameters | → N6 |
| Report 15 (b): consistent with audits 312–317 | ISSUE | C03 "covered" → **N3**; C01 → N15; C16 rounds → N5 |
| Report 15 (c): Terms definitions | ISSUE | Hamiltonian → **N1**; $U_E$ → N8; wrap rule → N12 |
| Report 15 (d): §3.5 = SUMMARY / DISCOVERY of the headlines | ISSUE (minor) | LSH line 3, KS line 3 → N4 |
| Report 15 (e): literature | OK where checkable; missing sources | → N7 |
| Explainer section 8 and glossary | ISSUE | C03 and C06 sentences → **N2**; overclaim and glossary → N9, N10, N11 |
| METHODS §14.15 vs code | OK | — |

## Blocking issues

**N1 (BLOCKING) — Report 15 states the wrong magnetic coupling.**
`docs/report-15-jmax1-cross-encoding.md:11` reads "$H=\tfrac{g^2}{2}H_E+\tfrac{1}{2g^2}H_B$" and leaves $H_B$ undefined. The project Hamiltonian (METHODS §2, `docs/METHODS.md:14`; Paulo's Eq. 16) is
$$H=\frac{g^2}{2}H_E+\frac{1}{g^2}H_B,\qquad H_B=-\big(\mathrm{Tr}\,U_P+\mathrm{Tr}\,U_P^\dagger\big).$$
The code uses this form (`truncation.py:72-73`, closed off-diagonal $-2/g^2$), and so does the explainer (`report-14-plaquette-explainer.html:130`). The form $\tfrac1{2g^2}$ is the standard Kogut–Susskind one, which METHODS §2 notes is different. With it, the closed-sector off-diagonal becomes $-1/g^2$, the Mathieu parameter becomes $q=-8/g^4$ instead of $-16/g^4$, and the energies change. So Table 4 and the Mathieu term on line 29 do not follow from the Hamiltonian the report states. A reader cannot reproduce them.
*Fix:* replace the formula on line 11 with the METHODS §2 form, including the explicit $H_B$, and add "standard KS texts use $\tfrac1{2g^2}$; only the angle map changes (METHODS §2)". This is prose outside the blocks, so no re-render is needed.

**N2 (BLOCKING) — Two "Honest limits" sentences on the page are weaker than their caveats and audit notes.**
`docs/report-14-plaquette-explainer.html:341` (C03) and `:342` (C06).
- *C03* leaves out the consequence that audit 313 N1(b) and the plan's C03 content (prompts/506 §3.5: "headline = best circuit the simulator can check") require: the amplitude cap was a hidden constraint of the search, so each headline is the best circuit the simulator can check, not the best circuit found among all circuits.
- *C06* leaves out the fact that defines this caveat (id `C06-tbar-above-seed`; audit 317 N2): the KS-link headline's $\bar T$ is 18.0 % above the seed its own loop started from. The page says only that it is above the lower-T entry.

*Fix:* add one clause to each, without numbers, so that no figure is typed into the HTML.
- C03: "…so the search could only keep circuits this simulator can check; each headline is the best such circuit found."
- C06: "…; its $\bar T$ is also higher than that of the seed its loop started from (Report 15, C06)."

Re-run `--html` only if the data block changes; it does not.

**N3 (BLOCKING) — Caveat C03 calls a 12-code spot check "covered".**
Locations:
- `src/su2plaq/crosscheck/j1_report.py:634`, rendered at `docs/report-15-jmax1-cross-encoding.md:189`: "The declined pairs are covered by the second engine in a locked test (M18-V2)".
- The same claim at report line 44, page line 341, and the glossary "Declined" at page line 367: "a second engine checks it separately".

For `kslink_j1`, M18-V2 simulates **12 of 38 416** inner codes (`tests/acceptance/m18/test_j1_report_gate.py:72`). METHODS §14.15(e) calls this "a spot check". Audit 315 N2 asks that sampled checks be called spot checks wherever they are quoted. For spin network and LSH the second engine does cover all 650 codes. The caveat states the stronger claim for all three encodings.

*Fix (choose one):*
- (a) Prose right after the `caveats` block, or in §2 line 44 and the page: "For the KS link basis the second engine checks 12 seeded codes at the declined pair (a spot check). Its pinned core is checked on all 650 codes at that pair (spin-network row), and its wrap has only angle-independent rotations (caveat C06: 112 constant + 16 exact), verified by the composition verdict at the 19 accepted pairs."
- (b) Put the same qualifier into `_caveat_text` C03. That changes `render`, so `tables.md` must be regenerated and the plan §9 procedure re-run (18.5–18.7) to keep G1, R1 and D1 green.

Option (a) is cheaper and sufficient. If (b) is chosen, fold N5 into the same re-run.

## Non-blocking notes

**N4 — §3.5 LSH line 3 describes an ancestor's mechanism, not the headline's** (`docs/report-15-jmax1-cross-encoding.md:165`).
- *What the report says:* "replaced by a relative-phase Toffoli with an S / S† correction, exact because on valid codes its target is known". This is the r01-F1 discovery (`compress/discoveries/lsh_j1.md`, r01-F1-transcoder-001, "target constant whenever exactly one control fires").
- *What the headline does:* `r04-F2-relaxed-004` builds on `r03-F3-native-003`. It uses 4-T AND gadgets `H T CX Tdg CX… T CX Tdg H`, an XOR of controls that is free, and a **Z4 phase fix**. Its SUMMARY says "Z4 phase fix". The r02-F3 discovery says "With phases free, any AND target is legal (no constancy condition on the target)".
- *Fix:* "Every AND is a 4-T relative-phase gadget, which may take an XOR of wires as control. Its leftover phases are removed by S/Z/CZ on values the wires already hold (Z4 phase fix), or are corner-spin phases that the core conserves."
- *KS line 3* (`:172`): "a grid of multiples of a fixed small angle" is imprecise. The discoveries (r03-F2, r03-F3, r04-F1) solve the Walsh coefficients as congruences on angles of the form $(\pi/8)k+(\phi/4)d$ mod $4\pi$ (elimination over $\mathbb Z/32$, plus a small mixed-integer program for frame sets), so that as many masks as possible need no rotation. Reword to that.

**N5 — "rounds" includes round 0.** C16 (`j1_report.py:681`, rendered at report line 202) says "max_rounds after 5 rounds" for LSH and KS link. The decisions table (line 215) says "4 rounds", and METHODS §14.13(a) says "round 4 of 4". `compressed.json` `stop.rounds` = 5 counts the seed round 0 (`last_round` = 4). Line 42 ("8 rounds" for M13) also counts round 0.
*Fix:* render "rounds 0–4 (round 0 = seeds)" from `last_round`, or say so in prose. Only needed when the blocks are re-rendered anyway.

**N6 — Prose numbers that are plan parameters, not in the three JSON files** (plan §7.1 rule taken literally):
- line 210: `PRUNE_FRACTION_J1` = 0.5;
- line 214: "four frame qubits", "three two-qubit fields" (also on line 15);
- line 215: "4 rounds / 2 without gain / 10 sessions";
- line 224: "about 14 min, 1.9 GB".

None is a result. *Fix:* give the source after each, for example "(prompts/500 §9 Q2)", "(prompts/503 §10)", "(prompts/504 §10)", "(prompts/506 §9)", or accept them as plan citations.

**N7 — Missing or incomplete literature in Report 15 §6.**
- The Terms "Mathieu limit" and "interlacing" have no source. Add DLMF §28.2 (Eq. 28.2.1, 28.2.28; https://dlmf.nist.gov/28.2), Bauer, D'Andrea, Freytsis, Grabowska, arXiv:2307.11829, App. B (the same reduction with $q=-8/g^4$), and Horn and Johnson, *Matrix Analysis*, 2nd ed., Theorem 4.3.28, as in METHODS §14.15.
- arXiv:2506.10945 is cited without authors. METHODS §14.3 names Jiang, Klco, Di Matteo.
- Checked against `refs/`: Gu, Kemeny, Yelin, Lukin, arXiv:2610.22367 (`refs/2610.22367v1.txt:3,24`).
- Consistent with my knowledge but not verified online (no web access in this audit): Kogut–Susskind PRD 11, 395 (1975); Raychowdhury–Stryker PRD 101, 114502 (2020), arXiv:1912.06133; Ross–Selinger arXiv:1403.2975; the arXiv:2307.11829 and hep-lat/0001028 attributions in METHODS.

**N8 — Electric layer on the inner links only** (report line 16). The report writes $U_E(\alpha)=e^{-i\alpha H_E}$. METHODS §2 has $e^{-i\alpha H_E^{\rm inner}}$, and the Table 1 unit says "on the inner links". Add "inner".

**N9 — Over-claims of verification in prose.**
- Report line 124: "matched its exact target". At $j_{\max}=1$ the target is the class product. Reword to "its target (the class-product step, caveat C01)".
- Page line 308: "Every circuit was simulated exactly on every physical input". The Clifford+T versions are not simulated (C08), and pair 9 is declined (C03). Reword to "Every headline was verified on every physical input at three angle pairs".

**N10 — Glossary "Core"** (page line 366): "the spin-network magnetic circuit". The core is the whole compressed spin-network step $U_B(\beta)U_E(\alpha)$. Its SUMMARY reads "313 walk rotations + 8 electric phases". Reword to "the compressed spin-network step".

**N11 — Corner couplings** (page line 296, wording kept from the old page): "two links can couple to $J\in\{0,1,2\}$". This holds only for two spin-1 links. In general $J\in\{0,\tfrac12,1,\tfrac32,2\}$, and the parity of $2J$ is fixed by the two link spins. Say "two spin-1 links".

**N12 — Wrap rule** (report lines 14, 22, 42). The report says a wrap may leave anything that "depends only on $J_c$ … but on no link spin". For the KS link basis the wrap also leaves functions of magnetic labels that every class conserves (§3.5 KS line 5; discovery r02-F2-relaxed-002). The $J$-only condition is also only sufficient (audit 316 N2). Add "(KS link: and magnetic labels conserved by every class; a sufficient condition)".

**N13 — Code observations, no number changes.**
- (a) `j1_report.py:276` types `"lean": "n_a"`, but the entry loaded on line 272 already holds `lean.status`, which is `n_a` for all three headlines. Read it from the entry.
- (b) The C06 rotation split (`j1_report.py:386-387`) is computed by formula: core rotations are taken as angle-linear and wrap rotations as constant. It agrees with the measurement in audit 317 N3 (321 + 112, + 16 exact) and with locked C1. A future wrap with angle-linear rotations would be mislabelled silently. Classify with `compress.robust.angle_offsets` if this code is reused.

**N14 — numpy version** (C11, report line 197). The result files record numpy 2.5.4. The project `CLAUDE.md` still says "numpy 2.5.2 … never upgrade". This is audit 315 N6(b), still open. The coordinator should update `CLAUDE.md`, or the environment, and say which in STATUS.

**N15 — C01 omits audit 312 N6(b).** The class order $s=0\to15$ is a convention; no physics singles it out. Add half a sentence the next time the blocks are rendered. The plan's C01 list does not require it, so this is non-blocking.

## What the result means

The new code computes what METHODS §14.15 says, and the physics is right:
- the $j_{\max}=\tfrac12$ operator is an exact principal block of the $j_{\max}=1$ operator;
- the interlacing margins are non-negative;
- the closed-sector Mathieu limit is correct in form and normalisation for this project's $H$ (independently re-derived and re-computed);
- the 60 robust-pair verdicts come from each loop's own evaluator.

The tables and caveat numbers are generated and traceable. What fails the gate is prose. Report 15 states a Hamiltonian with half the project's magnetic coupling (N1). The page's short caveats for C03 and C06 drop the facts that make those caveats matter (N2). C03 counts a 12-code spot check as coverage for the KS-link row (N3). N1 and N2 are pure prose edits. N3 option (a) is prose too. After the edits, D1 and H1 should be re-run, since the report and page text change (blocks and data untouched).
