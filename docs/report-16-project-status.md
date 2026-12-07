# Report 16 — Where the project stands: one SU(2) plaquette, five encodings, two truncations

- **Date:** 2026-12-07.
- **Git commit:** `80c1232` (`master`, equal to `origin/master` after the push of 2026-12-07).
- **Plans in force:** `prompts/500-jmax1-plan.md` ($j_{\max}=1$ roadmap) with `prompts/506-jmax1-m18-report.md` (last milestone); `prompts/001-plaquette-five-encodings-plan.md` (whole project).
- **Related reports:** Report 11 (`docs/report-11-cross-encoding-comparison.md`, $j_{\max}=\tfrac12$ comparison), Report 12 (`docs/report-12-final-project-report.md`, $j_{\max}=\tfrac12$ final report), Report 15 (`docs/report-15-jmax1-cross-encoding.md`, $j_{\max}=1$ comparison), Report 14 (`docs/report-14-plaquette-explainer.html`, teaching page). Interactive companion of this report: `docs/report-16-project-status.html` (published privately at https://claude.ai/artifact/GykQd5gthqhkDuf2CxzLcp).
- **How the numbers were made:** nothing new was computed. Every number is copied from a committed file named beside it, or is a sum, ratio or percentage of such numbers (marked "arithmetic"). Per-round compression numbers were read from the archive entry files `compress/archive/<encoding>/entries/*.json` (field `key`, first entry = CX count) with a short read-only script.

---

## 1. What was asked

"Write me a full report, detailed, with explanation, and an interactive HTML to show me how things are going." This report is the written part; the HTML page shows the same numbers with charts you can click.

## 2. The answer in five sentences

1. Every milestone in the plan is done: 23 milestone tags from `milestone-0` (2026-11-04) to `milestone-18` (2026-12-04), all on GitHub since 2026-12-07.
2. At $j_{\max}=\tfrac12$ all **five** encodings have a verified general circuit and a verified compressed circuit; the compressed one-step circuits need 31 to 216 CX gates.
3. At $j_{\max}=1$ the **three** encodings that have such a truncation (spin network, loop-string-hadron, Kogut–Susskind link basis) are built, verified and compressed: 812, 978 and 1548 CX, from about 51 000 CX each before compression (−97 % to −98.4 %).
4. Rishon and fuzzy have no $j_{\max}=1$ version: their link space is fixed by the model (your decision of 2026-12-02, "not applicable").
5. Nothing is required any more; open items are one decision (Q1, which Kogut–Susskind circuit to quote) and three optional extensions (§10).

---

## 3. Words used in this report

| word | meaning here |
|---|---|
| **plaquette** | the smallest closed loop of a lattice: four links around a square. Ours has 4 inner links (the square) and 8 outer links (two sticking out at each corner), 12 links in total, and 4 corners where four links meet. |
| **link** | one edge of the lattice. In SU(2) gauge theory each link carries a quantum "rotor" whose states are labelled by a spin $j = 0, \tfrac12, 1, \dots$ |
| **$j_{\max}$ (truncation)** | the largest spin we keep on a link. The exact theory has infinitely many states per link; a quantum computer needs a finite number, so we cut at $j_{\max}$. $j_{\max}=\tfrac12$ keeps 5 states per link, $j_{\max}=1$ keeps 14 (`prompts/500` §1). |
| **Gauss law** | the rule that at every corner the flux going in matches the flux going out (in SU(2): the spins at a corner can be coupled to total spin 0). States that obey it are the **physical states**. |
| **encoding** | a way of writing the link states into qubits. Different encodings store the same physics in different registers. |
| **qubit** | a two-state quantum memory cell. |
| **gate** | one elementary operation on qubits. |
| **CX (CNOT)** | the standard two-qubit gate; on current hardware it is the expensive one, so we count it first. |
| **T gate** | a single-qubit gate that is expensive on future error-corrected machines. Any rotation by an arbitrary angle is approximated by a string of T and cheap gates; we count T with a per-rotation error $\varepsilon = 10^{-6}$ (tool: pygridsynth). |
| **$\bar T$ (T_avg)** | the T count averaged over 20 fixed pairs of step angles, because the number of T gates depends on the angle values. |
| **Hamiltonian** | the energy operator. Here $H=\tfrac{g^2}{2}H_E+\tfrac{1}{g^2}H_B$ with the electric part $H_E$ (sum of $j(j+1)$ over links) and the magnetic part $H_B=-(\mathrm{Tr}\,U_P+\mathrm{Tr}\,U_P^\dagger)$, where $U_P$ is the product of the four link matrices around the square; $g$ is the coupling. |
| **Trotter step** | one time step of the simulation, $U = U_B(\beta)\,U_E(\alpha)$, with $U_E=e^{-i\alpha H_E}$ and $U_B \approx e^{-i\beta H_B}$. The circuits in this project are this one step; nominal angles $(\alpha,\beta)=(0.37,0.61)$. |
| **general circuit** | the first, straightforward correct circuit for the step, built from the definitions. |
| **compressed circuit / headline** | the smallest correct circuit the compression loop found. "Headline" = the one we quote, chosen by the smallest **robust key** (CX first, then $\bar T$, then more tie-breaks). |
| **compression loop** | the search method of Gu, Kemeny, Yelin, Lukin (arXiv:2610.22367): in each **round**, several AI "proposer" agents each write a program that builds a circuit; a fixed **evaluator** checks it and counts gates; the best go into an **archive** and become parents for the next round. |
| **evaluator / verdict** | the program that simulates a candidate circuit on every relevant input state and accepts it only if its error is at most $10^{-10}$ (operator 2-norm on the physical subspace). |
| **Lean certificate** | an independent machine-checked proof (in the Lean proof assistant) that a circuit's gate algebra gives the target; exists for the $j_{\max}=\tfrac12$ headlines of four encodings. |
| **acceptance tests** | locked tests that define "correct" for each milestone; only the planner may change them, and each change is tagged `acceptance-vN`. |

---

## 4. The five encodings in one paragraph each

| # | encoding | what a link (or corner) becomes | block in the report tables |
|---|---|---|---|
| 1 | **Kogut–Susskind link basis** (Paulo's twelve-qubit register at $j_{\max}=\tfrac12$) | each link stores its spin and the two "magnetic" labels at its ends, $\lvert j,m_L,m_R\rangle$ | A |
| 2 | **spin network** | only the gauge-invariant labels are stored: link spins and the coupled spin at each corner; the Gauss law is built in | A |
| 3 | **rishon / quantum link model** | each link is a pair of fermions ("rishons") at its two ends; link space fixed at 6 states | B |
| 4 | **loop-string-hadron (LSH)** | integer loop and flux numbers on each link; Gauss law becomes a simple equality of integers | A |
| 5 | **fuzzy gauge theory** | each link is a 16-state spinor of SO(5) ("fuzzy sphere"); it is a different model with the same symmetry, not a truncation | C |

Block A (#1, #2, #4) are three ways of writing the **same** truncated theory; at a given $j_{\max}$ they must give the same physics, and the project checks that (Report 11, M11 cross-verdicts on all 433 physical states, errors $\le 2.7\times10^{-13}$). Blocks B and C are different models.

---

## 5. How a circuit becomes "verified"

Every number in §6 and §7 passed the same chain:

1. **Build** the general circuit from the definitions (one milestone per encoding).
2. **Simulate** it on every input that matters: at $j_{\max}=\tfrac12$ all 433 physical states; at $j_{\max}=1$ all 650 inner labels (spin network, LSH) or all 38 416 inner codes (Kogut–Susskind). Accept only if the total error is $\le 10^{-10}$ and nothing leaks out of the physical space.
3. **Check independently**: a second simulator (Qiskit Aer or a direct dense simulation), mutation tests (the tester deliberately breaks circuits and checks the evaluator rejects them), and at $j_{\max}=\tfrac12$ a Lean proof.
4. **Gate**: tester full run (all acceptance tests of all milestones) → auditor review of the physics → benchmark → tag.

Quality record (counted from the repository on 2026-12-07): 173 tester reports, 26 audit reports, 18 benchmark reports, 4 fixer reports, 24 research reports, 35 plans; 670 locked acceptance tests in 23 folders (`tests/acceptance/m0` … `m18`, LOCK `acceptance-v28`), 1714 unit tests (`reports/tests/484`); 687 commits since 2026-11-02 (`git rev-list --count HEAD` at `80c1232`).

---

## 6. Results at $j_{\max}=\tfrac12$ (all five encodings)

Source: `results/j1/crosscheck/tables.md` Table 1 (generated from `results/j1/crosscheck/gate-table.json` @ `4620b6d`; the $j_{\max}=\tfrac12$ rows are copied from Report 11).

| encoding | physical states | general CX | headline CX | CX saved | headline $\bar T$ | general T ($\varepsilon=10^{-6}$) | Lean |
|---|---:|---:|---:|---:|---:|---:|---|
| Kogut–Susskind (twelve) | 433 | 294 | 111 | 62.24 % | 927.4 | 952 | certified |
| spin network | 433 | 54 | **31** | 42.59 % | 1092.0 | 566 | certified |
| loop-string-hadron | 433 | 94 | 68 | 27.66 % | 1417.4 | 598 | certified |
| rishon | 38 432 | 10 134 | 216 | 97.87 % | 829.8 | 21 146 | certified |
| fuzzy | 101 197 218 | 1862 | 131 | 92.96 % | 3149.6 | 5398 | none |

Fuzzy headline = 83 CX (magnetic part, `fuzzy_ub` r10-F1-010) + 4 × 12 CX (link part, `fuzzy_link` r02-F2-001) = 131 (arithmetic). Lean status from the archive entries (`compress/archive/<enc>/entries/<headline>.json`, field `lean.status`).

**What it means.**
- The spin network is the cheapest encoding at $j_{\max}=\tfrac12$ (31 CX), because it stores only gauge-invariant labels.
- Rishon and fuzzy started much larger (more states) and the loop removed 93–98 % of their CX.
- Compressing for CX can **raise** T: spin network 566 → 1092 T and LSH 598 → 1417 T. The loop ranks CX first, so it accepted circuits with more arbitrary-angle rotations. This is a rule choice (prompts/001 §1), not an error.

**Round-by-round best CX** (archive `key[0]`, best valid entry up to that round; round 0 = the best seed, which may already be an off-the-shelf optimiser output):

| encoding | r0 | r1 | r2 | r3 | r4 | r5 | r6 | … | final |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| twelve | 162 | 126 | 120 | 112 | 111 | 111 | | | 111 |
| spin network | 34 | 32 | 31 | 31 | 31 | 31 | | | 31 |
| rishon | 6874 | 256 | 252 | 232 | 228 | 220 | 216 | | 216 |
| LSH | 71 | 71 | 71 | 70 | 68 | 68 | 68 | | 68 |
| fuzzy (magnetic part) | 1596 | 200 | 172 | 151 | 116 | 94 | 87 | r7 84, r8–r13 83 | 83 |
| fuzzy (link part) | 30 | 13 | 12 | | | | | | 12 |

Five of the six loops ended flat (no gain in their last round or rounds); rishon still gained 4 CX in its last round (220 → 216). At $j_{\max}=\tfrac12$ the search looks finished except perhaps for rishon.

---

## 7. Results at $j_{\max}=1$ (three encodings)

Raising $j_{\max}$ from $\tfrac12$ to 1 multiplies the physical states by 151 (433 → 65 250) and the general circuits grow from tens or hundreds of CX to about 51 000 CX.

Source: `results/j1/crosscheck/tables.md` Tables 1 and 2 (@ `4620b6d`).

| encoding | qubits (general → headline) | general CX | headline CX | CX saved | general $\bar T$ | headline $\bar T$ | $\bar T$ saved |
|---|---|---:|---:|---:|---:|---:|---:|
| spin network | 45 → 50 (34 acted on) | 50 574 | **812** | 98.39 % | 76 176.4 | 20 572.1 | 72.99 % |
| loop-string-hadron | 53 → 42 | 51 078 | 978 | 98.09 % | 76 696.4 | 20 692.1 | 73.02 % |
| Kogut–Susskind link | 57 → 46 | 52 518 | 1548 | 97.05 % | 79 448.4 | 28 140.1 | 64.58 % |
| rishon | — | — | — | — | — | — | not applicable |
| fuzzy | — | — | — | — | — | — | not applicable |

### 7.1 One search, two wraps

The three $j_{\max}=1$ headlines are **not** three independent searches (caveat C02 of Report 15):

$$
\underbrace{812}_{\text{spin network}} \;=\; 812 + 0,\qquad
\underbrace{978}_{\text{LSH}} \;=\; 812 + 166,\qquad
\underbrace{1548}_{\text{Kogut–Susskind}} \;=\; 812 + 736 .
$$

The spin-network circuit (the **core**) does the physics. LSH and Kogut–Susskind circuits translate their register into spin-network labels, run the core, and translate back (the **wrap**: 166 CX for LSH, 736 CX for Kogut–Susskind). So the core loop (M13) did most of the work, and the LSH (M15) and Kogut–Susskind (M17) loops only compressed the translation.

### 7.2 Round-by-round best CX

| loop | r0 (seed) | r1 | r2 | r3 | r4 | r5 | r6 | r7 | stop reason (Report 15, C16) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| spin-network core (`spinnet_j1`) | 42 698 | 1094 | 1028 | 973 | 911 | 840 | 821 | **812** | all 20 proposer sessions used |
| LSH wrap (`lsh_j1`) | 1316 | 994 | 984 | **978** | 978 | | | | 4 rounds done |
| Kogut–Susskind wrap (`kslink_j1`) | 2756 | 1804 | 1676 | **1548** | 1548 | | | | 4 rounds done |

The LSH and Kogut–Susskind seeds (1316, 2756) already contain the compressed core: they are 812 + an uncompressed wrap (Report 15 Table 2).

**What it means.** The two wrap loops ended flat. The core loop was still improving when its budget ran out (−19 CX in round 6, −9 CX in round 7), so more core rounds would probably shave a few more percent off all three encodings at once (my estimate, not measured).

### 7.3 CX versus T: two choices of headline

The loop keeps several "best" circuits that trade CX against T (the **Pareto front**: no circuit on it is beaten in both counts). Report 15 Table 2:

| encoding | headline (CX first) | lower-T alternative |
|---|---|---|
| spin network | 812 CX, $\bar T$ 20 572.1 | 1254 CX, $\bar T$ 14 581.8 (r01-F2-expreg-001) |
| loop-string-hadron | 978 CX, $\bar T$ 20 692.1 | same |
| Kogut–Susskind | 1548 CX, $\bar T$ 28 140.1 | 1748 CX, $\bar T$ 22 372.1 (r02-F3-tcount-002) |

The Kogut–Susskind headline has 18.0 % more $\bar T$ than its own seed (23 844.1), because its translation uses 112 rotations by constant angles that each cost T (Report 15, C06). This is open decision **Q1** (§10).

### 7.4 Verification at $j_{\max}=1$

Report 15 Table 3 (`results/j1/crosscheck/robust-pairs.json` @ `4620b6d`):

| headline | inputs checked | largest total error | accepted / declined of 20 angle pairs |
|---|---:|---:|---|
| spin network r07-F3-valueflags-007 | 650 labels | $5.34\times10^{-13}$ | 19 / 1 |
| LSH r04-F2-relaxed-004 | 650 labels | $5.75\times10^{-13}$ | 19 / 1 |
| Kogut–Susskind r04-F1-transcoder-004 | 38 416 codes | $3.76\times10^{-12}$ | 19 / 1 |

All errors are far below the tolerance $10^{-10}$. The one declined pair is pair 9, $(\alpha,\beta)=(1.0723, 1.1817)$, which the project simulator refuses because it would need more than $5\times10^6$ stored amplitudes. It is declined, never accepted wrongly, and a second engine accepts it (caveat C03; for Kogut–Susskind that second check covers 12 of 38 416 codes, a spot check). The Kogut–Susskind headline was also simulated whole on all 38 416 codes: error $7.82\times10^{-14}$, leak 0.

No Lean certificate exists at $j_{\max}=1$ (caveat C12).

---

## 8. Physics check: is $j_{\max}=1$ closer to the real theory?

The $j_{\max}=\tfrac12$ Hamiltonian is exactly a block of the $j_{\max}=1$ one (largest entry difference 0), so the lowest energy can only go down when the truncation is raised (**interlacing**). In the sector with no outer flux (closed sector) the exact answer is known from a Mathieu equation with $q=-16/g^4$. Report 15 Table 4 (`results/j1/crosscheck/truncation.json` @ `4620b6d`):

| $g^2$ | lowest level, $j_{\max}=\tfrac12$ | lowest level, $j_{\max}=1$ | exact (closed sector) | error at $\tfrac12$ | error at 1 |
|---:|---:|---:|---:|---:|---:|
| 0.5 | −3.642540 | −4.867213 | −5.330516 | 1.69 | 0.463 |
| 1.0 | −1.386001 | −1.643159 | −1.666764 | 0.281 | 0.0236 |
| 2.0 | −0.302776 | −0.313195 | −0.313280 | 0.0105 | 8.52 × 10⁻⁵ |

(Energies in units of the Hamiltonian above, dimensionless.) **What it means:** at strong coupling ($g^2=2$) $j_{\max}=\tfrac12$ is already good to about 1 %, and $j_{\max}=1$ to about $10^{-4}$. At weaker coupling ($g^2=0.5$) both are poor, $j_{\max}=1$ less so; this is why one goes to larger $j_{\max}$ and why the circuit cost growth in §7 matters.

**Caveat on the magnetic layer** (C01): at $j_{\max}=1$ the magnetic step is the ordered product of 16 commuting-within-class factors, not the exact $e^{-i\beta H_B}$. Its distance from the exact exponential is 0.6748 at $\beta=0.61$ (2-norm). All circuits implement that product exactly (to $10^{-10}$); the product itself is a Trotter-type approximation that you chose (decision of 2026-12-02).

---

## 9. Timeline

| date | milestone | what |
|---|---|---|
| 2026-11-02 | — | first commit |
| 2026-11-04 | M0 | geometry, Hamiltonian, physical states (433) |
| 2026-11-05 | M1 | Kogut–Susskind (twelve-qubit) general circuit |
| 2026-11-06 | M2, M3, M5, M5x, M9, M10, M2-gate | twelve compression; spin-network, rishon, fuzzy general circuits; fuzzy compression |
| 2026-11-13 | M4, M7, M5d | spin-network compression; LSH general; rishon with determinant term |
| 2026-11-19 | M2c, M6 | consolidation of the compression tools; rishon compression |
| 2026-11-20 | M8, M11 | LSH compression; cross-encoding comparison (Report 11) |
| 2026-12-02 | M12 | spin-network general circuit at $j_{\max}=1$ |
| 2026-12-03 | M13, M14, M15, M16 | core compression (812 CX); LSH general + wrap compression (978); Kogut–Susskind general |
| 2026-12-04 | M17, M18 | Kogut–Susskind wrap compression (1548); cross-encoding report at $j_{\max}=1$ (Report 15) |
| 2026-12-06 | — | follow-ups: certificate-file fix (`27ed7fe`), audit 318 clean-up (`4620b6d`), results regenerated (`89153e1`) |
| 2026-12-07 | — | history rewrite and all 54 tags pushed to GitHub |

Dates are the tag dates (`git for-each-ref refs/tags/milestone-*`).

---

## 10. What is left

**Required:** nothing.

**Decision for you**
- **Q1** (prompts/506): which Kogut–Susskind circuit to quote at $j_{\max}=1$: 1548 CX / $\bar T$ 28 140.1 (current, CX first) or 1748 CX / $\bar T$ 22 372.1 (lower T).

**Optional extensions** (each needs a planner run first: plan, locked tests, then rounds)
- **(a) More rounds on the 812-CX core.** It was still improving; every CX saved there is saved in all three encodings. Cost: the LSH and Kogut–Susskind wraps and Report 15 must be re-checked (Report 15 regeneration ≈ 14 min).
- **(b) Wrap the low-T core** (1254 CX, $\bar T$ 14 581.8) for LSH and Kogut–Susskind, to get a second, T-optimised headline set.
- **(c) Hand-optimise the rishon determinant layer** at $j_{\max}=\tfrac12$ (it holds 496 of the 1342 T of the three-layer rishon step; STATUS 2026-11-10).
- **(d) $j_{\max}=\tfrac32$** for block A: new research; general circuits would grow again by a large factor.

**Small technical gap:** a trial compression round run in a temporary folder can still write a Lean certificate file into the tracked folder `results/spinnet/certs/` if it finds a brand-new circuit (`spinnet.loop.lean_certify` ignores the round's root folder). It affects bookkeeping only, not results; fixing it changes a shared interface, so it waits for a planner decision.

---

## 11. Problems and assumptions

- The per-round tables in §6 and §7.2 were read from the archive entries with a read-only script; the dates written inside the $j_{\max}=\tfrac12$ entries are those of the 2026-11-18 replay (consolidation 008), not of the original rounds, so they are not used here.
- Round 0 is the best **seed**, and seeds include off-the-shelf optimiser outputs (for example Qiskit level 3); the reductions in the results tables are measured from the **general** circuit, not from round 0.
- "Probably a few percent more" for option (a) is my estimate from the last two rounds, not a measurement.
- The rishon $j_{\max}=\tfrac12$ headline counted here is the compression unit $U_B U_E$ (216 CX); the full three-layer step with the determinant layer is larger (Report 6).

## 12. Sources

- `results/j1/crosscheck/tables.md`, `gate-table.json`, `truncation.json`, `robust-pairs.json` (@ `4620b6d`, committed `89153e1`).
- `compress/archive/{twelve,spinnet,rishon,lsh,fuzzy_ub,fuzzy_link,spinnet_j1,lsh_j1,kslink_j1}/entries/*.json`.
- `docs/report-15-jmax1-cross-encoding.md` (caveats C01–C16), `docs/report-11-cross-encoding-comparison.md`, `docs/report-12-final-project-report.md`.
- `prompts/500-jmax1-plan.md` §1 (encodings at $j_{\max}=1$), §9 (Q4, Q5); `prompts/506-jmax1-m18-report.md` (Q1).
- `notes/STATUS.md` (milestones, open items).
- Gu, Kemeny, Yelin, Lukin, arXiv:2610.22367 (compression loop).
