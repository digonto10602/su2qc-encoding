# Report 15 — One plaquette at $j_{\max}=1$: three encodings, compressed, and compared with $j_{\max}=\tfrac12$

Date 2026-12-04 · numbers from clean commit `5b95b74` (result files committed as `9d7e26d`) · prompt in force `prompts/506-jmax1-m18-report.md` (prompts/506), on `prompts/500`–`prompts/505`.
Related: `docs/report-11-cross-encoding-comparison.md` (the $j_{\max}=\tfrac12$ comparison, Report 11), `docs/report-12-final-project-report.md` (Report 12), `docs/report-14-plaquette-explainer.html` (the teaching page; its section 8 summarises this report); audits `reports/audits/312-m12-jmax1.md`, `313-m13-spinnet-j1-compression.md`, `314-m14-lsh-jmax1.md`, `315-m16-kslink-jmax1.md`, `316-m15-lsh-compression.md`, `317-m17-kslink-compression.md`; research `reports/research/403`–`407`.

Every number in the tables and in the caveat list is written by `scripts/m18_results.py` into the three files `results/j1/crosscheck/gate-table.json`, `results/j1/crosscheck/truncation.json` and `results/j1/crosscheck/robust-pairs.json` (all three from commit `5b95b74`, clean tree), and copied into this file between the `m18:begin` / `m18:end` markers by `python scripts/m18_results.py --embed docs/report-15-jmax1-cross-encoding.md`. No table number is typed by hand. The figures are `results/j1/crosscheck/growth.pdf`, `results/j1/crosscheck/tradeoff.pdf` and `results/j1/crosscheck/truncation.pdf`.

## Terms (each defined once)

- **Plaquette.** The smallest closed loop of a square lattice: four corners (vertices) joined by four inner links. Here one isolated plaquette with 8 outer links (two at each corner), 12 links in all.
- **SU(2) gauge theory, Kogut–Susskind (KS) Hamiltonian.** The lattice model of this project (METHODS §2, Paulo's normalisation):
  $$H=\frac{g^2}{2}H_E+\frac{1}{g^2}H_B,\qquad H_E=\sum_\ell j_\ell(j_\ell+1),\qquad H_B=-\big(\mathrm{Tr}\,U_P+\mathrm{Tr}\,U_P^\dagger\big),$$
  with $H_E$ the electric energy (one Casimir per link), $U_P$ the product of the four inner-link operators around the plaquette, and $H_B$ the magnetic (plaquette) term that changes the four inner-link spins together. $g^2$ is the coupling. Standard KS texts use $\tfrac{1}{2g^2}$ in front of $H_B$; only the map from $(g^2,dt)$ to the angles $(\alpha,\beta)$ changes (METHODS §2). Table 4 and the Mathieu limit below are for the form written here.
- **Spin $j$ of a link, truncation $j_{\max}$.** Each link carries an SU(2) spin $j=0,\tfrac12,1,\dots$; a computer must stop at some $j_{\max}$. Reports 1–14 used $j_{\max}=\tfrac12$; this report is about $j_{\max}=1$.
- **Gauss law, physical states.** At each corner the spins must couple to total spin zero (no static charges). The states that obey this at every corner are the physical states: 433 at $j_{\max}=\tfrac12$ and 65 250 at $j_{\max}=1$.
- **Corner spin $J_c$.** With two outer links at a corner, the outer pair couples to an intermediate spin $J_c$; the inner pair must couple to the same $J_c$. $J_c$ is conserved by $H_B$, which is why a wrap may leave anything that depends only on $J_c$ (see *core / wrap*; for the KS link basis also functions of magnetic labels that every class conserves; this is a sufficient condition, not a necessary one, METHODS §14.13(c), audit 316 N2).
- **Encoding.** A rule that writes the physical states into qubits. The three with a $j_{\max}=1$ version here: the **KS link basis** (each link written by its electric labels; at $j_{\max}=1$ three two-qubit fields per inner link, the register chosen in prompts/503 §2 and §9 Q2; the generalisation of Paulo's 12-qubit register `twelve`), the **spin network** basis (one label per link plus one per corner), and the **loop-string-hadron (LSH)** basis (integer loop numbers per corner site, Abelian Gauss law between sites). **Rishon** and **fuzzy** are two other models of the earlier reports; they have no $j_{\max}$ (caveat C14).
- **Trotter step, $U_E$, $U_B$.** The circuit approximates one step of time evolution as $U_B(\beta)\,U_E(\alpha)$: an electric layer on the inner links, $U_E(\alpha)=e^{-i\alpha H_E^{\rm inner}}$ (the outer electric energy commutes with everything and is not part of the counted step, METHODS §2), and a magnetic layer $U_B(\beta)$. Nominal angles $(\alpha,\beta)=(0.37, 0.61)$.
- **Class product / split error.** At $j_{\max}=1$ the magnetic layer is not $e^{-i\beta H_B}$ itself but the ordered product over 16 classes of transitions, each exact. The distance $\lVert U_B-e^{-i\beta H_B}\rVert_2$ (largest singular value) is the *split error*; it is reported with every count (decision Q1 of `prompts/500`; caveat C01). At $j_{\max}=\tfrac12$ the layer is exact.
- **CX, T, $\bar T$.** CX is the two-qubit CNOT gate, the usual cost of a circuit. T is the non-Clifford single-qubit gate that is expensive on error-corrected hardware. Each rotation is replaced by a Clifford+T word with error $\varepsilon=10^{-6}$ (tool `pygridsynth`); the T count depends on the angle, so $\bar T$ (written T_avg in the tables) is the mean over 20 fixed random angle pairs.
- **General circuit.** The first, straightforward circuit for the step of an encoding (milestones M12, M14, M16), built to be correct, not short.
- **Compression loop, proposer, archive.** The Gu–Kemeny–Yelin–Lukin style search (arXiv:2610.22367): language-model agents (*proposers*) write circuit-building programs, a deterministic evaluator checks each one on every input code and counts its gates, and every valid program is kept in an *archive*. Families F1, F2, F3 are three directions given to the proposers each round.
- **Robust key, headline, T-first pick, Pareto front.** Entries are ranked by the tuple (CX, $\bar T$, angle rule, depth, qubits), CX first. The *headline* is the entry with the smallest key; the *T-first pick* swaps the first two components. The *Pareto front* is the set of entries that no other entry beats in both CX and $\bar T$.
- **Core / wrap.** The M13 spin-network headline, `r07-F3-valueflags-007`, is the *core*. The LSH and KS-link loops did not search from scratch: they kept this core fixed (*pinned*) and searched for the circuits before and after it (the *wrap*) that change basis into and out of the spin-network code. The wrap is exact when everything it leaves behind depends only on the corner spins $J_c$ (for the KS link basis also on magnetic labels that every class conserves). This is a sufficient condition; the necessary and sufficient one is that the leftovers are constant on each connected component of the support graph of the target, where two labels are connected when the target has a non-zero entry between them (METHODS §14.13(c), audit 316 N2).
- **Verdict, total error, leak, pruning bound.** The evaluator's *verdict* states the largest operator-norm distance between the circuit and its target on the physical inputs (*total error*), the amplitude that leaves the code space or the clean ancillas (*leak*), and the error the sparse simulator may have made by dropping tiny amplitudes (*pruning bound*, included in the total).
- **Layered / composition / inner_span verdict.** Three ways to reach a verdict: *inner_span* simulates the circuit on the span of all inner codes; *layered* checks layer by layer; *composition* simulates the wrap pieces, inserts the ideal core and adds the core's own certified error once.
- **Declined.** A circuit whose simulation would need more than the simulator's amplitude cap is *declined*: it gets no verdict at that angle pair (never a false accept).
- **Second engine.** An independent simulator (dense, electric-basis reference) used in the locked tests to check what the project simulator declines. For the spin network and LSH it checks all inner codes; for the KS link basis only a seeded sample of them, so there it is a *spot check* (section 4, note on C03).
- **Gauss residual.** How far an output state is from obeying the Gauss law; for the KS link basis it is bounded by $4\times$ the total error.
- **Closed sector, ground level, interlacing.** The *closed sector* is the set of states with all outer links at $j=0$; its lowest energy is the *ground level*. *Interlacing* (Cauchy): the eigenvalues of a principal block of a Hermitian matrix lie between those of the full matrix, so raising $j_{\max}$ can only lower the ground level (Horn and Johnson, *Matrix Analysis*, 2nd ed., Theorem 4.3.28; METHODS §14.15(b)).
- **Mathieu limit.** With no truncation, the closed sector of one SU(2) plaquette reduces to a Mathieu equation; its characteristic values $b_{2k+2}$ give the exact levels $E_k=\tfrac{g^2}{8}\bigl(b_{2k+2}(16/g^4)-4\bigr)$, which Table 4 uses as the "no truncation" column. Sources: DLMF §28.2, Eqs. 28.2.1 and 28.2.28 (https://dlmf.nist.gov/28.2) for $b_n$ and its symmetry $b_{2n}(-q)=b_{2n}(q)$; the same reduction with another normalisation of the magnetic term ($q=-8/g^4$) in Bauer, D'Andrea, Freytsis, Grabowska, arXiv:2307.11829, App. B; this form, for the Hamiltonian written above ($q=-16/g^4$), derived in METHODS §14.15(d) and re-derived independently in audit 318.
- **Lean certificate.** A machine-checked proof (Lean 4) that a given circuit equals its target on all inputs; used at $j_{\max}=\tfrac12$, not available at $j_{\max}=1$ (caveat C12).

## 1. What was asked

Digonto asked (2026-12-02): list where the project stands and draw the plaquette; write a teaching page with the diagrams, the encodings and how the compression was done (which savings come from physics, which from generic circuit optimisation); then "do the planning you need to do to include jmax=1, then build the circuits where jmax=1, do the compression", for every encoding where $j_{\max}=1$ makes sense, and compare with $j_{\max}=\tfrac12$. His decisions of 2026-12-02: the magnetic layer is the ordered 16-class product with the split error reported (Q1 of `prompts/500`); rishon and fuzzy are not applicable (Q4, Q5); order spin network → LSH → KS link basis (Q6). This report closes milestone M18 of `prompts/506`.

## 2. What was done

**What $j_{\max}=1$ means per encoding.** Each link may now carry $j\in\{0,\tfrac12,1\}$ instead of $\{0,\tfrac12\}$, and each corner spin $J_c$ ranges over the couplings of two such links. The physical space grows from 433 to 65 250 states (Table 4). In the spin-network encoding every link and corner label gets a second (high) bit. In the LSH encoding the loop numbers per site go up to 2 (two thermometer bits each), and the Abelian Gauss law ties neighbouring sites. In the KS link basis each inner link holds its spin and two magnetic labels, three two-qubit fields per link (the register of prompts/503 §2, §9 Q2). Rishon and fuzzy are not truncations of the KS model: their link space is fixed by the model, so there is nothing to raise (caveat C14); their $j_{\max}=\tfrac12$ rows of Report 11 stand.

**General circuits (M12, M14, M16).** M12 built the spin-network step: the exact electric layer plus the 16-class magnetic product, verified on all 650 inner codes. M14 built the LSH step as the spin-network step between two basis changes (a site-by-site transcoder and its inverse), and M16 the KS-link step the same way, with a Clebsch–Gordan change of basis at each corner. So the three general circuits share their magnetic layer and differ only in the basis change around it (caveat C02).

**Search (M13) and two wraps (M15, M17).** M13 ran the compression loop on the spin-network step (8 rounds counting the seed round 0, 20 proposer sessions); its headline `r07-F3-valueflags-007` became the core. M15 and M17 pinned that core and ran smaller loops on the wrap only: what was searched there is the cheapest exact basis change between the LSH (or KS-link) register and the spin-network code, using the rule that anything left behind may depend on the corner spins $J_c$ but on no link spin (for the KS link basis also on magnetic labels that every class conserves; a sufficient condition, see *core / wrap*). Most of the saving of the core is generic circuit work (sharing intermediate values, reusing flags across the 16 classes, lifetime matching of helper qubits); the wrap savings use physics directly (the Gauss law that ties neighbouring LSH sites, the corner-spin rule, and for the KS link basis the reflection structure of each Clebsch–Gordan block).

**How every circuit was verified.** The evaluator simulates each candidate on every inner input code at three angle pairs and compares block by block with an exact reference, adding the pruning bound and counting leaks (Table 3 gives the method per row). The KS-link headline also has a composition verdict and a whole-circuit simulation on all 38 416 inner codes (caveat C07). The 20 angle pairs used for $\bar T$ were simulated again for each headline (column "20 robust pairs"); the project simulator declines one of them for every headline, and the second engine checks that pair in the locked test M18-V2 (caveat C03): on all 650 inner codes for the spin network and LSH, but only on 12 seeded codes of 38 416 for the KS link basis, which is a spot check (METHODS §14.15(e); see the note on C03 in section 4).

**What M18 added.** No new circuits. M18 collected the final rows into one table set (`src/su2plaq/crosscheck/j1_report.py`), simulated the three headlines at all 20 pairs, computed what the larger truncation buys physically (`src/su2plaq/crosscheck/truncation.py`: exact block relation, interlacing, Mathieu limit), drew the three figures, and wrote the caveats from audits 312–317.

## 3. Results and what they mean

### 3.1 Table 1 — gate counts at both truncations

<!-- m18:begin table1 -->
Unit: first-order step U_B(beta) U_E(alpha) on the inner links at the nominal angles (0.37, 0.61); U_B = ordered product over the 16 classes; T at eps = 1e-6 per rotation (pygridsynth); T_avg = mean over the 20 locked angle pairs; headline = smallest robust key (CX first); T-first = the same with the first two key components exchanged.

| block | encoding | truncation | physical states | general: qubits | general: CX | general: rotations | general: fixed T | general: T(1e-6) | headline entry | headline: qubits (acted on) | headline: CX | headline: rotations | headline: T nominal | headline: T_avg | CX reduction | T_avg reduction | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | KS link basis (`twelve`) | j_max = 1/2 | 433 | 34 | 294 | 10 | 312 | 952 | r05-F2-005 | 31 | 111 | - | 912 | 927.4 | 62.24 % | - | Report 11 |
| A | KS link basis (`kslink_j1`) | j_max = 1 | 65 250 | 57 | 52 518 | 175 | 68 472 | 79 548 | r04-F1-transcoder-004 | 46 (46) | 1548 | 433 | 28 208 | 28 140.1 | 97.05 % | 64.58 % | final |
| A | spin network (`spinnet`) | j_max = 1/2 | 433 | 15 | 54 | 8 | 56 | 566 | r02-F1-002 | 17 | 31 | - | 1086 | 1092.0 | 42.59 % | - | Report 11 |
| A | spin network (`spinnet_j1`) | j_max = 1 | 65 250 | 45 | 50 574 | 159 | 66 160 | 76 276 | r07-F3-valueflags-007 | 50 (34) | 812 | 321 | 20 640 | 20 572.1 | 98.39 % | 72.99 % | final |
| A | loop-string-hadron (`lsh`) | j_max = 1/2 | 433 | 19 | 94 | 8 | 88 | 598 | r05-F3-005 | 24 | 68 | - | 1396 | 1417.4 | 27.66 % | - | Report 11 |
| A | loop-string-hadron (`lsh_j1`) | j_max = 1 | 65 250 | 53 | 51 078 | 159 | 66 680 | 76 796 | r04-F2-relaxed-004 | 42 (42) | 978 | 321 | 20 760 | 20 692.1 | 98.09 % | 73.02 % | final |
| B | rishon (`rishon`) | j_max = 1/2 | 38 432 | 26 | 10 134 | 174 | 10 218 | 21 146 | r06-F3-006 | 52 | 216 | - | 832 | 829.8 | 97.87 % | - | Report 11 |
| B | rishon | j_max = 1 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | not applicable: the model has no j_max (prompts/500 §1; decided by Digonto 2026-12-02) |
| C | fuzzy (`fuzzy`) | j_max = 1/2 | 101 197 218 | 23 | 1862 | 56 | 1826 | 5398 | fuzzy_ub:r10-F1-010 + 4 x fuzzy_link:r02-F2-001 | - | 131 | - | 3214 | 3149.6 | 92.96 % | - | Report 11 |
| C | fuzzy | j_max = 1 | - | - | - | - | - | - | - | - | - | - | - | - | - | - | not applicable: the model has no j_max (prompts/500 §1; decided by Digonto 2026-12-02) |

Growth from j_max = 1/2 to j_max = 1 (same encoding; the magnetic layer is exact at 1/2 and a 16-class product at 1, caveat C01):

| encoding | physical states | general CX | general T(1e-6) | headline CX | headline T_avg |
|---|---|---|---|---|---|
| KS link basis | x 151 | x 179 | x 83.6 | x 13.9 | x 30.3 |
| spin network | x 151 | x 937 | x 135 | x 26.2 | x 18.8 |
| loop-string-hadron | x 151 | x 543 | x 128 | x 14.4 | x 14.6 |

Sources: `results/j1/kslink/step.json` @ `8a2065c`; `results/j1/kslink/compressed.json` @ `ba5e0a0`; `results/j1/spinnet/step.json` @ `d251d16` (recorded as 484d3c8); `results/j1/spinnet/m13-compressed.json` @ `80493cc`; `results/j1/lsh/step.json` @ `b3f7bca` (recorded as e3361a9); `results/j1/lsh/compressed.json` @ `75f605b`; `results/crosscheck/gate-table.json` @ `328e071`.
<!-- m18:end table1 -->

Figure: `results/j1/crosscheck/growth.pdf` (CX from general to headline, both truncations, log axis). The growth factors compare an exact magnetic layer at $j_{\max}=\tfrac12$ with a 16-class product formula at $j_{\max}=1$, so they are not a like-for-like scaling law (caveat C01).

What it means: compression matters far more at $j_{\max}=1$. The general circuits are dominated by the magnetic layer and are nearly the same size in all three encodings; the loops remove about 97–98 % of their CX. The headline of every encoding still grows by more than an order of magnitude from $j_{\max}=\tfrac12$ to $j_{\max}=1$, while the physical space grows by a factor of about 151.

### 3.2 Table 2 — CX first against T first

<!-- m18:begin table2 -->
Headline rule in force: `cx_first` (CX first, prompts/001 §1; METHODS §12.4).

| encoding | general (CX, T_avg) | seed of the loop (entry, CX, T_avg) | headline (entry, CX, T_avg) | T-first pick (entry, CX, T_avg) | Pareto front (CX, T_avg) | core CX + wrap CX |
|---|---|---|---|---|---|---|
| KS link basis | 52 518, 79 448.4 | r00-seed-000, 2756, 23 844.1 | r04-F1-transcoder-004, 1548, 28 140.1 | r02-F3-tcount-002, 1748, 22 372.1 | (1548, 28 140.1); (1660, 27 260.1); (1716, 22 388.1); (1748, 22 372.1) | 812 + 736 |
| spin network | 50 574, 76 176.4 | r00-seed-010, 42 698, 65 696.4 | r07-F3-valueflags-007, 812, 20 572.1 | r01-F2-expreg-001, 1254, 14 581.8 | (812, 20 572.1); (816, 20 200.1); (827, 20 080.9); (859, 19 714.0); (1254, 14 581.8) | 812 + 0 |
| loop-string-hadron | 51 078, 76 696.4 | r00-seed-000, 1316, 21 092.1 | r04-F2-relaxed-004, 978, 20 692.1 | r04-F2-relaxed-004, 978, 20 692.1 (= headline) | (978, 20 692.1) | 812 + 166 |

External comparison (not archived): Qiskit level 3 on the general spin-network step: 45 310 CX, 1289 rotations, T estimate 134 777, total error 3.57e-11.

Sources: `results/compress/kslink_j1/robust.json` @ `ba5e0a0`; `results/compress/spinnet_j1/robust.json` @ `ca01a74`; `results/compress/lsh_j1/robust.json` @ `75f605b`.
<!-- m18:end table2 -->

Figure: `results/j1/crosscheck/tradeoff.pdf` (CX against $\bar T$ for every archive entry, Pareto front, headline and T-first pick).

**Open decision (Q1 of prompts/506).** The KS-link headline by the project's CX-first rule is `r04-F1-transcoder-004`, 1548 CX, $\bar T=28\,140.1$. The lower-T entry of the same archive is `r02-F3-tcount-002`, 1748 CX, $\bar T=22\,372.1$. Both are verified. Which one to quote as "the" $j_{\max}=1$ KS-link circuit is Digonto's choice; until he decides, the CX-first entry is the headline and both are shown (caveat C06).

What it means: CX and T pull in different directions at $j_{\max}=1$. For the spin network the T-first entry of the archive has more CX (1254 against 812) and a lower $\bar T$ (14 581.8 against 20 572.1); for LSH one entry is best in both. The LSH and KS-link T-first picks are T-first only within archives that all wrap the CX-first core (caveat C15).

### 3.3 Table 3 — the verification behind every row

<!-- m18:begin table3 -->
| encoding | circuit | method | inputs | pairs verified | largest total error | synthesis bound N_rot x eps | 20 robust pairs: accepted / declined |
|---|---|---|---|---|---|---|---|
| KS link basis | general | layered | 38 416 | 1 | 3.06e-11 | 1.75e-04 | - |
| KS link basis | headline r04-F1-transcoder-004 | composition | 38 416 | 3 | 3.76e-12 | 4.33e-04 | 19 / 1 (largest 3.80e-12) |
| spin network | general | inner_span | 650 | 1 | 2.08e-11 | 1.59e-04 | - |
| spin network | headline r07-F3-valueflags-007 | inner_span | 650 | 3 | 5.34e-13 | 3.21e-04 | 19 / 1 (largest 5.83e-13) |
| loop-string-hadron | general | inner_span | 650 | 1 | 2.06e-11 | 1.59e-04 | - |
| loop-string-hadron | headline r04-F2-relaxed-004 | inner_span | 650 | 3 | 5.75e-13 | 3.21e-04 | 19 / 1 (largest 6.17e-13) |

Whole-circuit simulation of the KS-link circuits on all 38 416 inner codes: general error 3.42e-12, leak 0, pruning bound 1.84e-10; headline error 7.82e-14, leak 0, pruning bound 6.60e-12 (caveat C07).

Declined pairs (simulator limit, caveat C03): kslink_j1: pair 9 (alpha 1.0723, beta 1.1817, core:unsimulable); spinnet_j1: pair 9 (alpha 1.0723, beta 1.1817, unsimulable); lsh_j1: pair 9 (alpha 1.0723, beta 1.1817, unsimulable).

Sources: `results/j1/kslink/direct_check.json` @ `c20181f`; `results/j1/kslink/compressed_direct_check.json` @ `929227f`; `results/j1/crosscheck/robust-pairs.json` @ `5b95b74`.
<!-- m18:end table3 -->

What it means: every count in Tables 1 and 2 belongs to a circuit that was simulated on every inner input code at the angle pairs of the "pairs verified" column and matched its target (the class-product step, caveat C01, not $e^{-i\beta H_B}$) to about $10^{-11}$ or better, with no leak. The Clifford+T versions behind the T counts are not simulated; they are within the synthesis bound of the verified circuits (caveat C08).

### 3.4 Table 4 — what the larger truncation changes

<!-- m18:begin table4 -->
| quantity | j_max = 1/2 | j_max = 1 |
|---|---|---|
| physical states | 433 | 65 250 |
| closed-sector states | 2 | 3 |
| inner labels | 47 | 650 |
| outer patterns / largest block | 128 / 17 | 3281 / 152 |

The j_max = 1/2 operator is a principal block of the j_max = 1 operator: largest entry difference 0; coupling of that block to the new states (2-norm) 2.1082.

| g^2 | lowest level, 1/2 | lowest level, 1 | no truncation (closed sector) | error at 1/2 | error at 1 | closed-sector gap, 1/2 | gap, 1 | gap, no truncation | interlacing margin (>= 0) |
|---|---|---|---|---|---|---|---|---|---|
| 0.5 | -3.642540 | -4.867213 | -5.330516 | 1.69e+00 | 4.63e-01 | 8.0351 | 5.8596 | 3.6636 | 1.22e+00 |
| 1.0 | -1.386001 | -1.643159 | -1.666764 | 2.81e-01 | 2.36e-02 | 4.2720 | 3.4773 | 3.2691 | 2.57e-01 |
| 2.0 | -0.302776 | -0.313195 | -0.313280 | 1.05e-02 | 8.52e-05 | 3.6056 | 3.4293 | 3.4263 | 1.04e-02 |

Split error of the 16-class magnetic layer, ||U_B - exp(-i beta H_B)||_2: beta = 0.61: 0.6748; beta = 0.23: 0.1045; beta = 1.0: 1.4653 (at j_max = 1/2 the layer is exact).

Sources: `results/j1/crosscheck/truncation.json` @ `5b95b74`; `results/j1/spinnet/step.json` @ `d251d16` (recorded as 484d3c8).
<!-- m18:end table4 -->

Figure: `results/j1/crosscheck/truncation.pdf` (closed-sector ground-level error against $j_{\max}$ at three couplings).

What it means: read Table 4 against Table 1 as accuracy against cost. At $g^2=1$ the error of the closed-sector ground level falls from 2.81e-01 at $j_{\max}=\tfrac12$ to 2.36e-02 at $j_{\max}=1$, while the best-found spin-network step grows from 31 to 812 CX. At weak coupling ($g^2=0.5$) even $j_{\max}=1$ is far from converged; at strong coupling ($g^2=2$) $j_{\max}=\tfrac12$ is already close. This is one isolated plaquette; no statement about the continuum limit follows from it. The $j_{\max}=\tfrac12$ operator is an exact principal block of the $j_{\max}=1$ operator, so the interlacing margins in the table must be non-negative, and they are.

### 3.5 How each headline works

**Spin network, `r07-F3-valueflags-007` (the core, 812 CX).**
1. The 16 classes of the magnetic product are each a rotation walk controlled by flags that say which class a state belongs to.
2. Flags and parities that several classes need are computed once and kept alive ("forever nodes") instead of recomputed per class.
3. A shared parity frame lets each class act through a common pivot qubit; the frame is re-tuned class by class.
4. Where each helper is computed and released was chosen by a matching over helper lifetimes plus a local search over placements.
5. Physics used: the class structure of $H_B$ and the conservation of the corner spins; the rest is generic circuit sharing.

**LSH, `r04-F2-relaxed-004` (812 + 166 CX).**
1. The pinned core sits between a transcoder (LSH → spin-network code) and its inverse.
2. Each transcoder reads the link flux of a site from the previous site instead of recomputing it: that is the Abelian Gauss law $N_p(c)=N_n(c-1)$ at work.
3. Every AND is a T-gate relative-phase gadget ($H\,T\,{\rm CX}\,T^\dagger\,{\rm CX}\cdots T\,{\rm CX}\,T^\dagger H$ on the target), which may take an XOR of several wires as its control, cheaper in CX than computing that XOR first (discovery of `r03-F3-native-003`). Its leftover phases are removed by S, Z or CZ gates on values the wires already hold (the "Z4 phase fix" of the entry's SUMMARY), or are corner-spin phases that the core conserves. (The earlier "known target" rule of `r01-F1-transcoder-001` is not what the headline uses: with phases free, any AND target is allowed, discovery of `r02-F3-native-002`.)
4. The parity of the corner spins needs only a few extra CX (taps), because $\sum_c Y_c \equiv \sum_c J_c \pmod 2$.
5. The proposers proved by exhaustive search that this site skeleton cannot be made cheaper; the last round only shortened depth.

**KS link basis, `r04-F1-transcoder-004` (812 + 736 CX).**
1. The pinned core sits between a per-corner Clebsch–Gordan basis change and its inverse.
2. Each 2×2 Clebsch–Gordan block is a reflection $R_y(\theta)Z$ with one of three angles, so a whole corner is one uniformly controlled $R_y$ (a multiplexor) walked with CZ gates.
3. The multiplexor angles are written per Walsh mask as $\tfrac{\pi}{8}k+\tfrac{\varphi}{4}d$ modulo $4\pi$ (integers $k,d$; $\varphi$ the Clebsch–Gordan angle with $\cos(\varphi/2)=\sqrt{2/3}$), and the Walsh coefficients were solved as congruences (elimination over $\mathbb Z/32$, plus a small mixed-integer program for the feasible frame sets) so that as many masks as possible need no rotation (discoveries r03-F2, r03-F3, r04-F1 in `compress/discoveries/kslink_j1.md`).
4. The 3×3 block's doubly controlled rotation is split around the main walk so that both run in parallel.
5. The transcoder leaves only functions of the corner spins and magnetic labels that every class conserves (Schur's lemma), which is what makes the wrap exact.

Sources: the `SUMMARY` and `DISCOVERY` lines of `compress/programs/spinnet_j1/F3-valueflags/007-c15-carries-forever-nodes-to-step-end.py`, `compress/programs/lsh_j1/F2-relaxed/004-reordered-gauss-sites-depth.py`, `compress/programs/kslink_j1/F1-transcoder/004-split-3x3-mux-parallel-walk-cg92.py`, and `compress/discoveries/{spinnet_j1,lsh_j1,kslink_j1}.md`.

### 3.6 What can and cannot be compared

- **Within $j_{\max}=1$** the three rows are like for like (same target, same verification), but they are one search and two wraps: all contain the same core, so the differences between rows are the cost of the basis change, not of three independent designs (caveat C02).
- **Between truncations** the model is the same but the magnetic layer is not: exact at $j_{\max}=\tfrac12$, a 16-class product at $j_{\max}=1$ (caveat C01).
- **Rishon and fuzzy** are other models with no $j_{\max}$; their Report 11 rows are not part of the growth comparison (caveat C14).

## 4. Problems and assumptions

<!-- m18:begin caveats -->
- **C01-class-product.** The magnetic layer at j_max = 1 is the ordered product over the 16 classes, not exp(-i beta H_B). Every count is for that target. Its distance from the exact exponential: 0.6748 at beta = 0.61; 0.1045 at beta = 0.23; 1.4653 at beta = 1.0. At j_max = 1/2 the layer is exact, so the growth factors compare an exact layer with a product formula. Sources: docs/METHODS.md §14.3; results/j1/spinnet/step.json; reports/audits/312-m12-jmax1.md.
- **C02-shared-core.** The three j_max = 1 headlines are not three independent searches: all contain the same spin-network core r07-F3-valueflags-007 (812 CX). LSH adds 166 CX of basis change, the KS link basis 736 CX. The general LSH and KS-link steps are also the spin-network step between two basis changes (252 and 972 CX each, 0.99 % and 3.70 % of the CX), not independent designs. Sources: results/j1/lsh/compressed.json; results/j1/kslink/compressed.json; reports/audits/314-m14-lsh-jmax1.md (N6).
- **C03-simulator-limit.** The project simulator stores at most 5 000 000 amplitudes and declines a circuit above that (it never accepts it). At the 20 angle pairs used for the averaged T count it accepts 19 (kslink_j1), 19 (spinnet_j1), 19 (lsh_j1) pairs (largest total error 3.80e-12); declined: kslink_j1: pair 9 (beta = 1.1817, core:unsimulable); spinnet_j1: pair 9 (beta = 1.1817, unsimulable); lsh_j1: pair 9 (beta = 1.1817, unsimulable). The largest beta it accepted is 1.0783. The declined pairs are covered by the second engine in a locked test (M18-V2). The loops verify 3 angle pairs; the 20 pairs are cost points. The search was limited to circuits this simulator can check, so each headline is the best circuit found among those. Sources: results/j1/crosscheck/robust-pairs.json; reports/audits/313-m13-spinnet-j1-compression.md (N1); tests/acceptance/m18/test_j1_report_gate.py::test_M18_V2_declined_pairs_second_engine.
- **C04-lsh-masks.** For the LSH register the evaluator's admissibility masks ignore the corner spin fixed by the outer register, so its span-leak and Gauss numbers are not an independent Gauss-law check. The Gauss-law statement for LSH rests on the full block comparison on all 650 inner codes (largest block error 3.55e-14). Sources: reports/audits/314-m14-lsh-jmax1.md (N1); reports/audits/316-m15-lsh-compression.md (N4); docs/METHODS.md §14.11(f).
- **C05-gauss.** KS link basis: the Gauss-law residual is bounded by 4 x total error. For the general step this bound is 1.22e-10, above the tolerance 1.00e-10; its verdict rests on the core's label-space residual. For the headline the bound is 1.50e-11. The bound speaks for the part of the output inside the code space; amplitude outside it is counted as leak (0 for the headline). Sources: results/j1/kslink/step.json; results/j1/kslink/compressed.json; reports/audits/315-m16-kslink-jmax1.md (N1); reports/audits/317-m17-kslink-compression.md (N6); docs/METHODS.md §14.12(d), §14.14(d).
- **C06-tbar-above-seed.** KS link basis: the headline r04-F1-transcoder-004 (1548 CX) has T_avg 28 140.1, +18.0 % against the seed of its loop (2756 CX, T_avg 23 844.1): 433 synthesised rotations (321 linear in the angles + 112 constant; 16 more constants are exact Clifford+T) against 337, fixed T 1042 against 2730. CX ranks first, so this is the headline. Lower-T entry of the same archive: r02-F3-tcount-002, 1748 CX (+12.9 %), T_avg 22 372.1 (-6.2 % against the seed, -20.5 % against the headline), 337 rotations. Sources: results/j1/kslink/compressed.json; results/compress/kslink_j1/robust.json; reports/audits/317-m17-kslink-compression.md (§4.6, N2, N3).
- **C07-direct-check.** KS link basis: the headline was also simulated whole on all 38 416 inner codes: error 7.82e-14 (Schur bound 5.39e-13), leak 0, pruning bound 6.60e-12: a second certificate. It shares with the composition verdict: T_ref (frame table), V (inner_target), sparse simulator. Evidence that shares none of these: the second engine with the electric-basis reference on 12 seeded codes (locked test M17-G3). The same simulation of the general step: error 3.42e-12, pruning bound 1.84e-10: a cross-check, not a certificate. Sources: results/j1/kslink/compressed_direct_check.json; results/j1/kslink/direct_check.json; reports/audits/317-m17-kslink-compression.md (§4.3, N4); tests/acceptance/m17/test_j1_kswrap_gate.py::test_M17_G3_second_engine.
- **C08-synthesis-bound.** T counts are for circuits with every rotation replaced by a Clifford+T word of error 1e-06. Those circuits are not simulated; they are within N_rot x 1e-06 of the verified exact-angle circuits: general 1.75e-04 (kslink_j1), 1.59e-04 (spinnet_j1), 1.59e-04 (lsh_j1); headline 4.33e-04 (kslink_j1), 3.21e-04 (spinnet_j1), 3.21e-04 (lsh_j1). Sources: docs/METHODS.md §14.7; reports/audits/314-m14-lsh-jmax1.md (N5).
- **C09-pruning.** The certified errors are mostly the simulator's own pruning bounds: 84.52 % of the general spin-network verdict and 77.79 % of the KS-link headline verdict. The composition bound omits a second-order product of pruning bounds of size 2.62e-24. Sources: results/j1/spinnet/step.json; results/j1/kslink/compressed.json; reports/audits/315-m16-kslink-jmax1.md (N5); reports/audits/317-m17-kslink-compression.md (N1).
- **C10-qubit-counts.** Qubit counts in the ranking key are register sizes: 46 (kslink_j1), 50 (spinnet_j1), 42 (lsh_j1). Qubits a gate acts on: 46 (kslink_j1), 34 (spinnet_j1), 42 (lsh_j1). Counts of idle outer qubits (register size minus qubits acted on): 0 (kslink_j1), 16 (spinnet_j1), 0 (lsh_j1). Sources: results/j1/spinnet/m13-compressed.json; docs/METHODS.md §14.10.
- **C11-provenance.** Files stamped with commit ids from before the history rewrite of 2026-12-02: `results/j1/spinnet/step.json` 484d3c8 -> d251d16; `results/j1/lsh/step.json` e3361a9 -> b3f7bca (map: `notes/commit-map-2026-12-02.txt`). Round files written from a tree with uncommitted changes: 4 (kslink_j1), 7 (spinnet_j1), 4 (lsh_j1); every number of this report comes from a later evaluation on a clean commit. numpy recorded in the result files: 2.5.4. Sources: notes/commit-map-2026-12-02.txt; reports/audits/314-m14-lsh-jmax1.md (N3); reports/audits/313-m13-spinnet-j1-compression.md (N4); reports/audits/317-m17-kslink-compression.md (N5); reports/audits/315-m16-kslink-jmax1.md (N6).
- **C12-no-lean.** No Lean certificate exists at j_max = 1 (status n_a (kslink_j1), n_a (spinnet_j1), n_a (lsh_j1)); the Lean status of the j_max = 1/2 partners is certified (twelve), certified (spinnet), certified (lsh). Sources: docs/METHODS.md §14.9.
- **C13-lineage.** Declared parents of the headlines, newest first: kslink_j1: r04-F1-transcoder-004 <- r03-F1-transcoder-003 <- r02-F2-relaxed-002 <- r01-F2-relaxed-001; spinnet_j1: r07-F3-valueflags-007 <- r06-F3-valueflags-006 <- r05-F2-expreg-005 <- r04-F2-expreg-004 <- r02-F2-expreg-002 <- r01-F2-expreg-001; lsh_j1: r04-F2-relaxed-004 <- r03-F3-native-003 <- r02-F3-native-002 <- r01-F3-native-001. The family name in an entry id is the session that wrote it, not its ancestry. Sources: reports/audits/313-m13-spinnet-j1-compression.md (N3); reports/audits/316-m15-lsh-compression.md (N5).
- **C14-not-applicable.** No j_max = 1 row for: rishon, fuzzy. Their link space is fixed by the model, so there is no truncation to raise; the j_max = 1/2 rows of Report 11 stand unchanged. Sources: prompts/500-jmax1-plan.md §1, §9 (Q4, Q5); notes/STATUS.md (decisions of 2026-12-02).
- **C15-t-first-core.** The LSH and KS-link loops wrapped one core, pinned CX first (r07-F3-valueflags-007: 812 CX, T_avg 20 572.1). The T-first entry of the core archive (r01-F2-expreg-001: 1254 CX, T_avg 14 581.8) was never wrapped, so the T-first picks of those two rows are T-first only within their own archives. Sources: results/compress/spinnet_j1/robust.json.
- **C16-best-found.** Every headline is the best circuit found, not a proven optimum. Loops stopped by: kslink_j1: max_rounds after 5 rounds, 10 sessions; spinnet_j1: max_sessions after 8 rounds, 20 sessions; lsh_j1: max_rounds after 5 rounds, 10 sessions. Sources: results/j1/kslink/compressed.json; results/j1/spinnet/m13-compressed.json; results/j1/lsh/compressed.json.
<!-- m18:end caveats -->

**Notes on the caveats (written by hand; they qualify the generated text above and add no new result).**

- **C01, class order.** The order of the 16 class factors (class $0000$ acting first, $s=0\to15$) is a convention of METHODS §14.3; no physics singles it out. A different order is a different product formula with its own split error, and every count above is for this order (audit 312 N6(b)).
- **C03, what the second engine covers.** The sentence "the declined pairs are covered by the second engine" in C03 is too strong for the KS link basis. At the declined pair 9 the locked test M18-V2 runs the second engine on all 650 inner codes for the spin network and for LSH, but for the KS link basis on 12 seeded codes of 38 416 only: that is a *spot check*, not a certificate (METHODS §14.15(e); audit 315 N2; audit 318 N3). The other evidence for the KS-link headline at that pair is indirect: its pinned core is the spin-network headline (same program hash in `robust-pairs.json`), which the second engine checks on all 650 codes at that pair (spin-network row); and its wrap contains only angle-independent rotations (caveat C06: 112 constant + 16 exact; audit 317 N3), and the wrap is verified by the composition verdict at the 19 accepted pairs. The glossary entry "Declined" on the explainer page is qualified in the same way.
- **C16, round counts.** The round counts in C16 include the seed round 0: "after 5 rounds" for the LSH and KS-link loops means round 0 (the seeds) plus the proposer rounds, so it is one more than the proposer-round limit in the decisions table below and in METHODS §14.13(a); the same holds for the 8 rounds of the spin-network loop (§2).

**Decisions and defaults in force.**

| Plan | Item | Status |
|---|---|---|
| prompts/500 | Q1 magnetic layer = ordered 16-class product, split error reported | decided by Digonto 2026-12-02 |
| prompts/500 | Q2 evaluator pruning cap `PRUNE_FRACTION_J1` = 0.5 (plan parameter, prompts/500 §6 T2 and §9 Q2); Q3 Gauss check in label space | decided by Digonto 2026-12-02 |
| prompts/500 | Q4 rishon, Q5 fuzzy: not applicable, rows kept | decided by Digonto 2026-12-02 |
| prompts/500 | Q6 order spin network → LSH → KS link basis | decided by Digonto 2026-12-02 |
| prompts/501–502 | loop budgets and register choices of M13 and M14 | defaults (stated in those plans) |
| prompts/503 | Q1 four frame qubits; Q2 three two-qubit fields per link (plan parameters, prompts/503 §9); Q3 "linear or constant" angle rule; Q4 one full direct run as cross-check | defaults |
| prompts/504 | Q1 own package `su2plaq.j1.wrap`; Q2 small loop (4 proposer rounds / 2 without gain / 10 sessions; plan parameters, prompts/504 §2 item 6 and §10 Q2); Q3 pin the best outer-blind core | defaults |
| prompts/505 | Q1 the M15 budget; Q2 certified Gauss bound $4\times$ total error $\le10^{-10}$; Q3 $\rho=0$ for linear-or-constant angles; Q4 direct check required; Q5 own package `su2plaq.j1.kswrap` | defaults |
| prompts/506 | Q1 KS-link headline CX-first (lower-T entry shown beside it); Q2 physics table included; Q3 one report for the phase; Q4 `twelve` paired with the KS link basis; Q5 T-first core not wrapped; Q6 Reports 12 and 13 left unchanged | defaults, open for Digonto |

## 5. How to reproduce

```bash
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
cd /home/digimonk/Projects/su2qc-encoding; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
tools/run-capped python scripts/m18_results.py                                  # the three JSON files and figures (about 14 min, 1.9 GB, one process: planning estimate of prompts/506 §0 and §9, not a result)
tools/run-capped python scripts/m18_results.py --embed docs/report-15-jmax1-cross-encoding.md   # refill the blocks of this report
tools/pytest-safe -n 4 -q -m "not slow" tests/acceptance/m18                    # report and table checks
tools/pytest-safe -n 2 -q -m slow tests/acceptance/m18                          # second engine on the declined pairs
tools/pytest-safe -n 8 -q tests/acceptance                                      # full gate (never bare pytest -n auto on this machine)
```

## 6. Sources

- Results: `results/j1/crosscheck/gate-table.json`, `results/j1/crosscheck/truncation.json`, `results/j1/crosscheck/robust-pairs.json` (commit `5b95b74`); per-encoding files named in the source line of each block.
- Code: `scripts/m18_results.py`, `src/su2plaq/crosscheck/j1_report.py`, `src/su2plaq/crosscheck/truncation.py`; loops `src/su2plaq/j1/`.
- Methods: `docs/METHODS.md` §14 (the $j_{\max}=1$ methods, §14.3 class product, §14.7 synthesis bound, §14.9 Lean, §14.10 qubit counts, §14.11–14.14 wraps).
- Plans: `prompts/500-jmax1-plan.md`, `prompts/501`–`505`, `prompts/506-jmax1-m18-report.md`.
- Reviews: audits 312–317 and tests 455–480 in `reports/`.
- Literature: Kogut and Susskind, Phys. Rev. D 11, 395 (1975); Gu, Kemeny, Yelin, Lukin, arXiv:2610.22367 (compression loop); Jiang, Klco, Di Matteo, arXiv:2506.10945, Sec. II.1, Eq. (7) (class-product structure of the magnetic layer; METHODS §14.3); Raychowdhury and Stryker, Phys. Rev. D 101, 114502 (2020), arXiv:1912.06133 (loop-string-hadron basis); Ross and Selinger, arXiv:1403.2975 (Clifford+T synthesis, implemented in `pygridsynth`); DLMF §28.2, Eqs. 28.2.1, 28.2.28, https://dlmf.nist.gov/28.2 (Mathieu characteristic values); Bauer, D'Andrea, Freytsis, Grabowska, arXiv:2307.11829, App. B, Eqs. (B5)–(B7) (one-plaquette reduction to Mathieu's equation, other normalisation); Ligterink, Walet, Bishop, arXiv:hep-lat/0001028 (one-plaquette problem for SU($N$)); Horn and Johnson, *Matrix Analysis*, 2nd ed., Theorem 4.3.28 (Cauchy interlacing). These attributions are taken from `docs/METHODS.md` §2, §14.3, §14.15 and `reports/research/404`; audit 318 N7 found them consistent but could not check them online, and they were not re-checked online for this report.
