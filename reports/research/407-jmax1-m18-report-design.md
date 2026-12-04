# Research 407 — Design of the cross-encoding report at $j_{\max}=1$ (milestone M18): what is compared, what is new, measured numbers

- Date: 2026-12-04. Author: planner (Claude Fable 5.2, high). Git commit: `696fc40` (branch `master`, clean at start).
- Prompt in force when written: `prompts/500-jmax1-plan.md` (roadmap row M18); this note belongs to the new plan `prompts/506-jmax1-m18-report.md`.
- Related: `reports/research/006-cross-encoding-spectra-and-final-tables.md` (the $j_{\max}=\tfrac12$ model, M11), `reports/audits/313`–`317` (notes that the report must state), `reports/research/403`–`406` (the $j_{\max}=1$ phase), `docs/METHODS.md` §14.15 (new, written in this run).
- Machine: omnicommander, `coding` env, every run through `tools/run-capped` with `OMP_NUM_THREADS=1`.

Words used once. *Truncation*: the largest spin $j_{\max}$ kept on a link. *Principal block*: a square sub-matrix on a subset of rows and the same columns. *Interlacing*: the ordering between the eigenvalues of a Hermitian matrix and those of a principal block. *Closed sector*: states with no flux on the 8 outer links. *Declined* (my label): the project simulator refuses a circuit because its amplitude budget ($5\times10^6$) would be exceeded; it returns "unsimulable", never "valid". *Second engine*: the independent term simulator `tests/acceptance/m13/_engine.py`. *Qubits acted on* (my label): qubits touched by at least one gate. *Shim*: a planner-only pytest plugin that serves prototype code under the production module names.

## 1. What was asked
Plan milestone M18: one report that puts the three $j_{\max}=1$ encodings side by side, compares them with $j_{\max}=\tfrac12$, carries the notes of audits 313–317, and has every table number traceable to a file and a commit; update the teaching page `docs/report-14-plaquette-explainer.html`.

## 2. What I did
1. Read STATUS, prompts 500/009/505, audits 313–317, the six result files under `results/j1/`, the three `robust.json` files, Report 11 and its generator `src/su2plaq/crosscheck/report.py` (oriented with `graphify query`).
2. Looked for what a comparison of the two truncations can state exactly (§3), and checked the literature for the one-plaquette limit (§4).
3. Re-measured the audit-313 statement on the 20 angle pairs for all three headlines (§5).
4. Found one inconsistency in the existing counts that the report has to state (qubit counts, §6).
5. Wrote prototypes of the two new modules and validated the locked tests against them (§7).

## 3. Candidate contents for "comparison with $j_{\max}=\tfrac12$"

| candidate | guarantee | cost | verdict |
|---|---|---|---|
| A. Gate-count growth factors only (CX, $T$ of general and headline, per encoding) | numbers copied from locked result files | none | **kept**, but not enough alone: it says what the larger truncation costs and nothing about what it buys; and the two magnetic layers are not the same kind of object (exact at $\tfrac12$, product formula at 1) |
| B. Exact relation between the two Hamiltonians: $H^{(1/2)}=P\,H^{(1)}P$ (principal block), hence Cauchy interlacing of all 433 levels | exact identity, testable at $10^{-12}$ / $10^{-10}$ | 0.2 s per coupling (block-diagonal in the outer spins, largest block 152) | **kept** — the preferred kind of acceptance test (identity) |
| C. Analytic limit of the closed sector ($j_{\max}\to\infty$): Mathieu characteristic value | exact formula, checked against a 41-state matrix | milliseconds | **kept** — gives "truncation error of the ground level" at each coupling |
| D. Cross-verdicts at $j_{\max}=1$ (headline of one encoding against the target built by another encoding's code), as M11-K4 | would repeat locked evidence: M12-X1 (electric basis vs. 6j), M14-X1 (LSH operator = 6j operator entry by entry), M16-X2..X4 and M17-G3/G5 | 3 × 10–25 s, new code | **dropped**: the three targets are already tied entry by entry by locked tests, and the three headlines share one core, so a cross-verdict would add no independent information |
| E. Trotter error of the whole step against $e^{-iH\delta t}$ at both truncations | a number, but dominated by the split error of 14.3 and by the choice of angles | cheap | **not included** as a table: the split error by $\beta$ (already in the result files) is the honest statement; anything more is a study of its own |

Measured for B (`tools/run-capped python scratch/planner/m18/proto_truncation.py`, 5.1 s, output `scratch/planner/m18/truncation.json`):

- inner labels 47 ⊂ 650; $\max|K^{(1)}[S,S]-K^{(1/2)}|=0.0$; physical 433 ⊂ 65 250, 128 of 3281 outer patterns, largest blocks 17 and 152;
- leak $\|(1-P)K^{(1)}P\|_2=2.108185$ (its square is $4.4444444444$; equal to $40/9$ to 15 digits — an observation, not derived, and not used);
- interlacing margins $\min_k[\lambda_k(H^{(1/2)})-\lambda_k(H^{(1)})]=1.2247,\ 0.2572,\ 0.0104$ and $\min_k[\lambda_{k+64817}(H^{(1)})-\lambda_k(H^{(1/2)})]=4.232,\ 7.423,\ 14.894$ at $g^2=0.5,1,2$;
- lowest level of the physical space: $-3.642540\to-4.867213$ ($g^2=0.5$), $-1.386001\to-1.643159$ ($g^2=1$), $-0.302776\to-0.313195$ ($g^2=2$); it equals the closed-sector level to $2\times10^{-15}$;
- trace sum rule against an independent enumeration (${\rm Tr}H_E=2283$ and $872\,037$): equal to the last bit; $j_{\max}=\tfrac12$ levels against `crosscheck.ks.ks_hamiltonian("twelve", …)`: $2.8\times10^{-14}$.

## 4. The one-plaquette limit (literature and own check)
- Opened: Bauer, D'Andrea, Freytsis, Grabowska, "A new basis for Hamiltonian SU(2) simulations", arXiv:2307.11829, Appendix B: the gauge-invariant ($\ell=0$) radial equation (B5) is a Mathieu equation; with $z=\omega/4$ they get $a=4+8\lambda/g^2-16/g^4$, $q=-8/g^4$ (B7), boundary conditions $u(0)=u(2\pi)=0$, levels from the characteristic numbers $b_n$ with $n$ even. Their magnetic term is normalised differently from ours (hence $q=-8/g^4$ and the constant shift).
- Opened: DLMF §28.2 (https://dlmf.nist.gov/28.2): standard form Eq. 28.2.1; Table 28.2.2 ($b_{2n+2}\leftrightarrow{\rm se}_{2n+2}$, odd, period $\pi$); Eq. 28.2.28 ($b_{2n+2}(-q)=b_{2n+2}(q)$).
- Abstract only: Ligterink, Walet, Bishop, arXiv:hep-lat/0001028 (Annals Phys. 284 (2000) 215): the one-plaquette problem for SU($N$) mapped to an $N$-fermion problem. Cited only as "treats the one-plaquette problem", nothing else is taken from it.
- Cauchy interlacing for principal blocks: Horn and Johnson, *Matrix Analysis* (2nd ed.), Theorem 4.3.28. I confirmed the theorem number through secondary citations (e.g. arXiv:1910.01966), not from the book itself.
- Own derivation for this project's normalisation ($H=\tfrac{g^2}2H_E-\tfrac1{g^2}({\rm Tr}U_P+{\rm h.c.})$, four inner links): METHODS §14.15(d), $E_k=\tfrac{g^2}8\big(b_{2k+2}(16/g^4)-4\big)$. Check: 41-state tridiagonal matrix against `scipy.special.mathieu_b`, $k=0,1$, $g^2=0.5,1,2$: largest difference $4.4\times10^{-16}$ (command in §7, item 2).
- Truncation error of the closed-sector ground level, $j_{\max}=\tfrac12\to1$: $1.688\to0.4633$ ($g^2=0.5$), $0.2808\to0.0236$ ($g^2=1$), $1.05\times10^{-2}\to8.5\times10^{-5}$ ($g^2=2$); closed-sector gap at $g^2=1$: $4.272\to3.477$, untruncated $3.269$.

## 5. The headlines at the 20 angle pairs (audit 313 N1, re-measured and extended)
Commands: `PYTHONPATH=src:. tools/run-capped python scratch/planner/m18/proto_robust_pairs.py` (179 s, peak RSS 1.58 GB) and `… proto_robust_pairs_wraps.py` (647 s, 1.90 GB); outputs `scratch/planner/m18/robust_pairs.json`, `robust_pairs_wraps.json`.

| headline | evaluator | accepted | largest `total_error` | declined | second engine at the declined pair |
|---|---|---|---|---|---|
| `spinnet_j1` r07-F3-valueflags-007 | `evaluate_j1`, inner_span, 650 inputs, 7–10 s per pair | 19 / 20 | $5.83\times10^{-13}$ | pair 9, $(1.0723, 1.1817)$, `unsimulable` | all 650 codes: $1.91\times10^{-13}$, 9.0 s, 9.0 M terms at most |
| `lsh_j1` r04-F2-relaxed-004 | same, 8 s per pair | 19 / 20 | $6.17\times10^{-13}$ | pair 9, `unsimulable` | all 650 codes: $1.96\times10^{-13}$, 9.0 s |
| `kslink_j1` r04-F1-transcoder-004 | composition verdict, 38 416 inputs, 19–20 s per pair | 19 / 20 | $3.80\times10^{-12}$ | pair 9, `core:unsimulable` | 12 seeded codes against the electric-basis reference: $1.28\times10^{-13}$, 2.6 s |

The largest accepted $\beta$ is $1.0783$ (pair 14). $\alpha$ only enters diagonal phases, so the size of the simulated state depends on $\beta$ alone; every loop verified $\beta=1.0$ (third locked pair). Hence the locked rule "a decline is allowed only for $\beta>1.0$, and only with the reason `unsimulable` / `core:unsimulable`".

## 6. Things found that the report has to state
1. **Qubit counts are not like for like.** The robust key of `spinnet_j1` counts the register `d[16] + o[16] + anc[18] = 50`; the 16 outer qubits are idle (the headline reads none). Qubits acted on: 34 (spin network), 42 (LSH), 46 (KS link). Checked by rebuilding the M13 headline (register list and touched qubits; command in §7 item 3). The table gives both numbers.
2. **The three headlines are one search plus two wraps.** Core 812 CX in all three; LSH +166, KS link +736 (`summary.overhead_cx`).
3. **T-first picks.** `spinnet_j1`: `r01-F2-expreg-001`, 1254 CX, $\bar T=14\,581.8$ (headline: 812 CX, $20\,572.1$). `lsh_j1`: the headline itself. `kslink_j1`: `r02-F3-tcount-002`, 1748 CX, $\bar T=22\,372.1$ (headline 1548 CX, $28\,140.1$). The wraps were built around the CX-first core only, so the T-first picks of the LSH and KS-link rows are T-first only inside their own archives; a wrap of the 1254-CX core was never built, and no number is claimed for it.
4. **Pre-rewrite commit ids** in two source files (`results/j1/spinnet/step.json` `484d3c8` → `d251d16`; `results/j1/lsh/step.json` `e3361a9` → `b3f7bca`); the mapped ids are ancestors of HEAD, the recorded ones are not. The traceability test goes through `notes/commit-map-2026-12-02.txt` and does not require the old ids to resolve (they would not in a fresh clone).
5. **No per-milestone reports exist for M12–M17** (`docs/` ends at Report 14); the audits address their notes to "Report 13 / 15 / 17". Report 15 of this plan takes all of them.

## 7. Prototype and validation of the locked tests
1. Prototype modules (the builder may copy them): `scratch/planner/m18/shim/proto/truncation.py` (95 lines), `scratch/planner/m18/shim/proto/j1_report.py` (about 520 lines), script `scratch/planner/m18/shim/m18_results.py`; plugin `scratch/planner/m18/shim/shim_plugin.py` (serves them as `su2plaq.crosscheck.*` and points the tests at `scratch/planner/m18/out/`).
2. `PYTHONPATH=scratch/planner/m18/shim tools/pytest-safe -p shim_plugin -q tests/acceptance/m18/test_j1_truncation.py` → 8 passed in 4.3 s.
3. Results of the full validation run (files, tests, wall time, memory): see `prompts/506` §6 and §9, which quote the final run.
4. Without the plugin every M18 test except H0 fails with `PENDING` (module or file missing); `python -m pytest --collect-only -q tests/acceptance` stays clean.

## 8. Problems and assumptions
- The Mathieu form is my own derivation for this normalisation; the reference has a different normalisation. It is tested, not just cited.
- "Ground state lies in the closed sector" is measured at $g^2=0.5,1,2$, not proven for all couplings; the tests assert it at these three values only.
- The KS-link check at the declined pair is a spot check on 12 of 38 416 codes; exhaustive verification there would need the second engine on all codes (hours) or a larger amplitude budget (a shared-file edit). The report says "spot check".
- `40/9` for the squared leak is an observation; not used anywhere.
