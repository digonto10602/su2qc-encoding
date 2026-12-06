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

Sources: `results/j1/kslink/direct_check.json` @ `c20181f`; `results/j1/kslink/compressed_direct_check.json` @ `929227f`; `results/j1/crosscheck/robust-pairs.json` @ `4620b6d`.
<!-- m18:end table3 -->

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

Sources: `results/j1/crosscheck/truncation.json` @ `4620b6d`; `results/j1/spinnet/step.json` @ `d251d16` (recorded as 484d3c8).
<!-- m18:end table4 -->

<!-- m18:begin caveats -->
- **C01-class-product.** The magnetic layer at j_max = 1 is the ordered product over the 16 classes, not exp(-i beta H_B). Every count is for that target. Its distance from the exact exponential: 0.6748 at beta = 0.61; 0.1045 at beta = 0.23; 1.4653 at beta = 1.0. At j_max = 1/2 the layer is exact, so the growth factors compare an exact layer with a product formula. The order of the 16 class factors (class 0000 first, s = 0 to 15) is a convention of METHODS §14.3; no physics singles it out. A different order is a different product formula with its own split error, and every count here is for this order. Sources: docs/METHODS.md §14.3; results/j1/spinnet/step.json; reports/audits/312-m12-jmax1.md.
- **C02-shared-core.** The three j_max = 1 headlines are not three independent searches: all contain the same spin-network core r07-F3-valueflags-007 (812 CX). LSH adds 166 CX of basis change, the KS link basis 736 CX. The general LSH and KS-link steps are also the spin-network step between two basis changes (252 and 972 CX each, 0.99 % and 3.70 % of the CX), not independent designs. Sources: results/j1/lsh/compressed.json; results/j1/kslink/compressed.json; reports/audits/314-m14-lsh-jmax1.md (N6).
- **C03-simulator-limit.** The project simulator stores at most 5 000 000 amplitudes and declines a circuit above that (it never accepts it). At the 20 angle pairs used for the averaged T count it accepts 19 (kslink_j1), 19 (spinnet_j1), 19 (lsh_j1) pairs (largest total error 3.80e-12); declined: kslink_j1: pair 9 (beta = 1.1817, core:unsimulable); spinnet_j1: pair 9 (beta = 1.1817, unsimulable); lsh_j1: pair 9 (beta = 1.1817, unsimulable). The largest beta it accepted is 1.0783. At each declined pair (at the pair of largest beta if none is declined) the locked test M18-V2 runs a second engine, with no code shared with the project simulator: on all 650 inner codes for the spin network and all 650 for LSH, but for the KS link basis on 12 seeded codes of 38 416 only. For the KS link basis that is a spot check, not a certificate (METHODS §14.15(e)). The other evidence for the KS-link headline at a declined pair is indirect: its pinned core is the spin-network headline r07-F3-valueflags-007, which the second engine checks on all 650 codes at that pair; the measured rotation split of the KS-link headline (caveat C06) is 321 angle-linear rotations, as many as the core has (321), plus 112 constant and 16 exact constant rotations, so the basis change adds only angle-independent rotations (an inference from these counts); and the composition verdict verifies the basis change at the accepted pairs. The loops verify 3 angle pairs; the 20 pairs are cost points. The search was limited to circuits this simulator can check, so each headline is the best circuit found among those. Sources: results/j1/crosscheck/robust-pairs.json; reports/audits/313-m13-spinnet-j1-compression.md (N1); tests/acceptance/m18/test_j1_report_gate.py::test_M18_V2_declined_pairs_second_engine.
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
- **C16-best-found.** Every headline is the best circuit found, not a proven optimum. Loops stopped by: kslink_j1: max_rounds after 5 rounds, 10 sessions; spinnet_j1: max_sessions after 8 rounds, 20 sessions; lsh_j1: max_rounds after 5 rounds, 10 sessions. The round counts include the seed round 0 (the seeds, before any proposer round). Sources: results/j1/kslink/compressed.json; results/j1/spinnet/m13-compressed.json; results/j1/lsh/compressed.json.
<!-- m18:end caveats -->
