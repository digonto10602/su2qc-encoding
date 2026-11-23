# Report 452: tester, number and claim check of the draft paper `docs/paper/sections/*.tex`

- Date: 2026-11-23.
- Git commit: `a9795f6` (`git rev-parse --short HEAD` at writing; the paper was committed there). I started at `1086649` with `docs/paper/` untracked. While I worked another agent edited `docs/paper/refs.bib` (0 bytes at 11:15, 13 884 bytes at 11:23), `compress-other.tex` and `intro-model-methods-part1.tex` (11:26) and rebuilt `main.pdf` (11:24). All line numbers below refer to the files as committed in `a9795f6`.
- Prompt in force: `prompts/009` (final cross-encoding report) with `prompts/010`.
- Mode: step (document check; read only; no tests, no evaluations, nothing committed, no `.tex`, `src/` or test file edited).
- Related: `reports/tests/450` (check of Report 12, the authority for the paper), `reports/audits/309`, `docs/report-11-cross-encoding-comparison.md`, `docs/report-12-final-project-report.md`.
- Raw data: `results/tester/452/check_table.json` (211 checks, each with location, claim, source value, paper value, tolerance, source, status). Generator: `results/tester/452/mk452.py` (re-runnable: `cd <repo>; python results/tester/452/mk452.py`).

## Verdict: FAIL (minor): 204 of 211 checks match; 13 text edits needed (none changes a table value)

Every table of the paper was recomputed from the result JSON, not copied from Report 11 or 12: `tab:general`, `tab:headline`, `tab:compare`, `tab:tradeoff`, `tab:ks-teps`, `tab:ks-registers`, `tab:ks-rounds`, `tab:rishon-general`, `tab:rishon-rounds`, `tab:fuzzy-general`, `tab:fuzzy-rounds`, `tab:loops`, `tab:loops-rounds`, `tab:rel-embed`, `tab:rel-limit`, `tab:rel-closed`. All gate counts, rotation counts, $T$ values, $\bar T\pm$ standard errors (all 12 recomputed from the 20 values `t_eps` in `results/compress/<enc>/robust.json` as $s/\sqrt{20}$), percentages, ratios, round-by-round keys (all 43 round entries read from `results/compress/*/round-0NN.json::best_key`), robust keys, Pareto fronts (recomputed), T-first picks (recomputed), ranked-entry counts, state counts, spectra and cross-verdicts, slopes, coefficients, tolerances, commits, tags and software versions agree with their sources. No wrong number was found in any table. The 13 findings are one wrong magnitude statement, one wrong word, three overstated or unscoped sentences, one internal inconsistency, one wrong provenance sentence and a few wording or documentation points.

Twelve-qubit $U_B$ gate structure (checked against `src/su2plaq/circuits/twelve.py`, `_paulo_ub`, lines 73-206): with `alpha = 2.0 * beta` (line 76) the three rotations are `crx(-2.0*alpha, ...)` and `crx(-1.0*alpha, ...)` (each through `rccx(active, ctl, h) - crx - rccx(active, ctl, h)`, lines 181-187) and `crx(-0.5*alpha, gq, side)` (line 188), i.e. angles $-4\beta$, $-2\beta$, $-\beta$, all on the single qubit `side = j[3]`. Ancilla registers `p4 e4 w7 g3 tmp3 h1` (lines 67, `_registers`) are $4+4+7+3+3+1=22$. Each `crx` lowers to 2 CX and 2 rotations, so $U_B$ has 6 rotations and the step $6+4=10$ ($\texttt{step.json}$: `n_rot` 10). The paper text (`encodings-ks.tex:115-124`) is correct. The "eight-input AND chain" is also right (`conds = xs + e`, 8 inputs, 7 `rccx`).

## Required edits (exact; file:line of the committed `.tex`)

1. **`results-a.tex:26-27`**, "Every error below lies under the pass tolerance $10^{-10}$ by at least three orders of magnitude."
   - Correct: at least *two* orders. The largest errors in the paper are $5.0\times10^{-13}$ (rishon three-layer general step), $4.1\times10^{-13}$ (rishon unit, general) and $2.7\times10^{-13}$ (twelve): $10^{-10}/5.0\times10^{-13}=200$, i.e. 2.3 orders (the largest headline error $1.54\times10^{-13}$ gives 650, 2.8 orders).
   - Fix: "by at least two orders of magnitude".
   - Source: `results/summary/encodings-gate-counts.md` Table 1 (errors); `results/compress/rishon/three-layer.json`.
2. **`results-a.tex:110`**, "This gives the four-digit CX count of the rishon row."
   - Correct: five-digit ($U_B$: 10 094; step: 10 102).
   - Source: `results/rishon/step.json`.
3. **`abstract.tex:11-13`** "Every circuit is checked exactly against its target on all physical states (operator-norm tolerance $10^{-10}$)" and **`results-b.tex:563-565`** "Every circuit is exact on the physical subspace of its model".
   - Overstated: the composed fuzzy step (general and compressed) is verified layer by layer exactly but as a whole only on 40 seeded inputs (the paper says so itself at `intro-model-methods-part1.tex:98-100`, `results-b.tex:17-19`, `results-b.tex:537-538`); rishon is covered by a proved inequality on 1296 inner codes (stated elsewhere).
   - Fix: "Every circuit except the composed fuzzy step is checked exactly against its target on all physical states ...; the composed fuzzy step is checked layer by layer exactly and as a whole on 40 seeded inputs." Same qualifier at `results-b.tex:563-565`.
   - Source: `results/fuzzy/step.json` (`method: blocks_certified_composition_sampled`), `results/fuzzy/compressed_step_headline.json` (`mode: layers`, `n_inputs: 40`), Report 12 Sec. 4.
4. **`compress-other.tex:42-43`**, "the same 19 programs of rounds 0--4 were re-evaluated" contradicts `compress-other.tex:61` "19 programs in total" (rounds 1 to 6).
   - Correct: 19 *candidates* (5 seeds and 14 proposer programs: rounds 1 to 4 have 4+4+3+3). The 19 proposer programs are those of rounds 1 to 6 (4+4+3+3+3+2).
   - Fix: "the same 19 candidates (5 seeds and 14 proposer programs) of rounds 0--4".
   - Source: `results/compress/rishon/replay-204.json` (`entries: 19`), round files, Report 6 Sec. 2.
5. **`compress-other.tex:328-330`**, "removes two rotations, about $-126$ $T$ gates at the nominal angles".
   - Correct: net $-124$ at the nominal angles ($638\to514$, `laptop_key` of `r13-F3-013`); $-114.4$ in $\bar T$ ($634.4\to520.0$). The $-126$ is the proposer's estimate (two rotations of about 63 $T$ each) before the $+8$ fixed $T$ (`compress/discoveries/fuzzy_ub.md`, r11-F2-011).
   - Fix: "net $-124$ $T$ gates at the nominal angles ($-114.4$ in $\bar T$)". Also change the `% src` comment at line 332.
   - Source: `results/compress/fuzzy_ub/robust.json`.
6. **`intro-model-methods-part2.tex:145`**, "at $\varepsilon=10^{-6}$ we measure $T_r$ between 62 and 64."
   - Correct for the KS circuits (METHODS Sec. 7 quotes 62-64), not for all circuits in the paper: the mean per rotation of the fuzzy $U_E$ circuit is $1584/24=66.0$ ($U_K$: 62.0; fuzzy link and outer row 64.4; rishon 62.8).
   - Fix: "between 62 and 66 (mean per rotation of each circuit)" or restrict to "for the KS circuits".
   - Source: `results/fuzzy/UE.json` `t_table`.
7. **`appendices-a.tex:37-38`**, "Computations ran on one Linux workstation with 20 cores and 31 GiB of memory."
   - Wrong for the provenance of the results: `provenance` in the result files records at least four platforms. Twelve general step: Arch Linux, 12 cores (`Linux-7.2.11-arch1-1`). Spin-network and rishon general steps: 20 cores, `Linux-7.0.0-38-generic`, glibc 2.39. Fuzzy general circuit: 48 cores, `Linux-5.15.0-139-generic`, glibc 2.31. LSH general step, all compression loops, `spectra.json`, `m4/m6/m8-compressed.json`: 20 cores, `Linux-7.2.15-1-omarchy` (the machine named in `CLAUDE.md`).
   - Fix: "The final cross-check and all compression loops ran on one Linux workstation with 20 cores and 31 GiB of memory; the general circuits were produced on that machine's earlier installation (spin network, rishon), on a 12-core laptop (twelve) and on a 48-core host (fuzzy); the platform of every result file is recorded in its `provenance`."
   - Source: `provenance.platform`/`cpu_count` in `results/{twelve,spinnet,lsh,rishon,fuzzy}/step.json`, `results/crosscheck/spectra.json`.
8. **`results-a.tex:48-49`**, "the whole outer-link register (whose qubits are read as controls)".
   - Inaccurate (same point as tester 450 edit 1): the whole outer register is counted whether or not the circuit reads it. Only the twelve headline (4 qubits) and the LSH headline (2) read outer qubits; the general circuits, spin-network, rishon and fuzzy circuits read none.
   - Fix: "(a read-only register; most circuits read none of its qubits)".
   - Source: `results/crosscheck/spectra.json` `outer_bits_read` (0, 0, 0, 4, 0, 0, 2, 2 in `cross_verdicts`), Report 6 Sec. 2 rule (v), Report 12 Sec. 2.2.
9. **Fuzzy $U_B$ qubits, internal inconsistency:** `results-a.tex:92` gives 15, `encodings-other.tex:436` gives 23, both unlabeled.
   - Both are legitimate: 15 = 8 row qubits + 7 work qubits (the unit register, summary Table 2, `robust.json`); 23 = 16 inner data qubits + 7 work qubits (`results/fuzzy/UB.json`).
   - Fix: write "15 (8+0+7)" in `results-a.tex:92` and add to the caption of `tab:fuzzy-general` (`encodings-other.tex:427-429`): "$U_B$ as a stand-alone unit uses 8 row qubits and 7 work qubits (15, Table~\ref{tab:general})".
10. **`intro-model-methods-part2.tex:77-78`**, "the measured headroom on the exact-angle KS circuits is a factor 6.6 to 8.3".
    - Scope: METHODS Sec. 6 measured 8.3/6.8/6.6 on the twelve-qubit $U_B$/step1/step2 only (`results/twelve/*.json`, commit `0495049`).
    - Fix: "on the exact-angle twelve-qubit circuits".
11. **`results-b.tex:86-87` (caption of `tab:compare`)**, "The last column gives the electric rows of the outer links".
    - The column also holds the rishon det row (96 CX, 24 rotations), the fuzzy kinetic row (288 CX, 80 rotations; compressed $8\times12=96$ CX), and it mixes bases (twelve: the 8 outer links, $T=512$; spin network and LSH: the 12-link row, $T=768$ and 1280).
    - Fix: "the outer-link rows (electric; for rishon also the det row, for fuzzy the kinetic row; twelve is quoted for the 8 outer links, spin network and LSH for all 12 links)". Values are correct (Report 11 Table 1c).
12. **`abstract.tex:14, 19` and `abstract.tex:20-26`** (documentation, not text): the `% src` comment at line 14 ("Tables 1a/1b; gate-table.json") follows the state-count/exactness sentence (source: Report 11 Sec. 3.1, Tables 1a/1b Lean column); the comment at line 19 ("Sec. 3.4; spectra.json") follows the CX-reduction sentence (source: `gate-table.json`, Tables 1a-1c). The sentences of lines 20-26 ($3\times10^{-13}$, $-13\,w_k/(4g^4L)$, $0.3\%$, 2 of 16) have no `% src` comment; correct source: `spectra.json` (`ks.cross_verdicts` max $2.72\times10^{-13}$; `rishon_ks_limit.closed` $0.30\%$; `fuzzy.flavour_blocks`).
13. **`compress-other.tex:226-227` (attribution changed during my check):** the bound $2^4-2=14$ CX is now attributed to "the ancilla-free construction for diagonal unitaries of Ref. arx1306.3991", while `docs/METHODS-fuzzy.md` F9 and the `% src` comment at line 237 attribute it to Amy-Maslov-Mosca parity-network synthesis (arXiv:1303.2042; that bib key is now uncited). The number 14 is unchanged and correct; make the `% src` comment and METHODS-fuzzy F9 consistent with whichever reference the authors intend.

Minor wording, no edit required: `encodings-ks.tex:449` "needs about five times the CX count" is $294/54=5.4$ relative to the spin network (3.1 relative to LSH); say "about 5.4 times the spin-network CX count". `compress-ks.tex:93` cites Report 2 Sec. 5 for "$2\times48+15=111$"; the source is `compress/discoveries/twelve.md` (r04-F4-004: "48 forward CX per side, total 111"; r03-F2-003: 15-CX walk).

## Numbers with no `% src` comment

All tables and nearly all paragraphs carry a source comment. Numbers whose own paragraph has none (all verified here):
- `abstract.tex:20-26`: $3\times10^{-13}$, $-13\,w_k/(4g^4L)$, $0.3\%$, 2 of 16 (see edit 12; all correct).
- `results-b.tex:568-584` (conclusions): 294, 54, 94 to 111, 31, 68; 10 102 to 216 (248); 1862 to 131; four of six archives; $(31,1092.0)$ to $(46,486.7)$; $-13w_k/(4g^4L)$; 2 of 16 (all correct, same values as Sec. V and VI).
- `intro-model-methods-part2.tex:24-26` (evaluator step 2): the $10^{-12}$ commutator test, and `:17` the $433\times433$ target (correct, METHODS Sec. 6).
- `encodings-other.tex:192-195`: 81 rotations, 16-qubit register (correct, METHODS-rishon R4, R2).
- `intro-model-methods-part1.tex:52-66` and the TikZ figure block (`:178-219`): no data. I checked the figure against the text: inner link directions $b,r,t,l$, outer links $o_0,o_1$ entering $c_0$, $o_3$ entering and $o_2$ leaving $c_1$, $o_4,o_5$ leaving $c_2$, $o_6$ entering and $o_7$ leaving $c_3$ all agree with `intro-model-methods-part1.tex:162-171`.
- `compress-ks.tex:37-42`: labels only.

## Internal consistency between sections (checked, all consistent unless listed above)

Same values in the abstract, introduction findings, Sec. V tables, Sec. VI tables, Sec. VII and the conclusions for: 294/54/94, 111/31/68, 10 102, 216, 248, 1862, 131, 227, 2150, the six $\bar T$ pairs, the percentages, the 40 seeded inputs, 273 sampled states, 1296 inner codes, 433/38 432/101 197 218, tolerance $10^{-10}$, errors $3.4\times10^{-15}$ to $4.1\times10^{-13}$ (and $5.0\times10^{-13}$ for the three-layer step), Pareto fronts, 21/23/28/23/41/4 ranked entries. Qubit counts 50/23/31/58/23 (evaluator register, `tab:general`, `tab:compare`) and 34/15/19/26/23 (`step.json`, `encodings-*.tex`, `tab:rishon-general`, `tab:fuzzy-general`) are both present and labeled; the only unlabeled clash is edit 9. Stop reasons agree in `results-a.tex:143-148`, `compress-*.tex`, `results-b.tex:498-502`, `app-loopstats.tex` and the loop table.

## Notes (no edit needed)

- `results-b.tex:398` "$1.8\times10^{-15}$" for the two matching flavour sectors is the tester 422 F1 value; `spectra.json` stores $\le8.9\times10^{-16}$. Both are far below $10^{-10}$ (tester 450 noted the same).
- Spin-network general step error: `step.json` has $1.147\times10^{-14}$, printed $1.1\times10^{-14}$ in the paper; Report 3 prints $1.15\times10^{-14}$ and summary Table 2 prints $1.2\times10^{-14}$ for the same circuit. Paper is consistent with Reports 11 and 12.
- Fuzzy link headline error: paper $5.5\times10^{-15}$ (archive entry $5.502\times10^{-15}$); Report 10 prints $5.6\times10^{-15}$ (already noted in the paper's `% src`).
- `results-b.tex:77-80` and `:534-536`: the "up to 2.0 on non-physical inputs" statement is for the LSH headline only; the paper does not claim it for the twelve headline.
- Fuzzy $\bar T$ error bars $\pm16$ and $\pm17$ recomputed in quadrature: 15.5 and 16.7.
- `refs.bib`: empty (0 bytes) when I first read the PDF (every citation printed "[?]"); fixed at 11:23 by another agent (32 keys, 31 cited, no missing key). Not a number issue.

## Check table (condensed; all 211 rows in `results/tester/452/check_table.json`)

| check | expected (source) | got (paper) | tolerance | result |
|---|---|---|---|---|
| General steps: CX, rotations, $T_{\rm fixed}$, $T(10^{-6})$ (5 rows) | `results/*/step.json` | 294/10/312/952; 54/8/56/566; 94/8/88/598; 10 102/166/10 218/20 650; 1862/56/1826/5398 | exact | PASS |
| General step errors (5), Gauss residuals (4) | `step.json` | $2.7\times10^{-13}$, $1.1\times10^{-14}$, $1.6\times10^{-14}$, $4.1\times10^{-13}$, $1.0\times10^{-14}$; $3.9\times10^{-15}$, $5.5\times10^{-16}$, $5.4\times10^{-16}$, $5.2\times10^{-15}$ | 2 digits | PASS |
| $\bar T\pm$ s.e. (12 entries) | `robust.json` `t_eps`, $s/\sqrt{20}$ | 943.2±2.3, 927.4±2.7, 560.6±1.6, 1092.0±3.1, 592.6±1.6, 1417.4±8.0, 20 620.2±58.8, 829.8±2.2, 634.4±3.2, 628.8±3.8, 2821.0, 628.8 | 0.05 / 0.05 | PASS |
| Composed fuzzy $\bar T$ and errors | sums of unit means; quadrature | 5336.2±17, 3149.6±16, 3035.2 | 0.05 / 0.5 | PASS |
| 17 percentages, 8 ratios | recomputed | $-62.2,-42.6,-27.7,-97.9,-97.6,-93.0,-89.4,-1.7,+94.8,+139.2,-96.0,-93.7,-41.0,-95.2,-77.4,-22.4,+7.7\,\%$; $\times2.65,1.74,1.38,40.9,14.2,46.8,31.8,15.9$ | 0.05 | PASS |
| Headlines (6): entry, CX, nominal $T$, qubits | `summary.json`, `robust.json` | `r05-F2-005` 111/912/31; `r02-F1-002` 31/1086/17; `r05-F3-005` 68/1396/24; `r06-F3-006` 216/832/52; `r10-F1-010` 83/638/10; `r02-F2-001` 12/644/4 | exact | PASS |
| Round best keys: 43 entries in 6 loops (CX, $T$; full 4-tuples for rishon and fuzzy $U_B$) | `round-0NN.json::best_key` | all 7+14 4-tuples and all (CX,$T$) pairs of `tab:ks-rounds`, `tab:rishon-rounds`, `tab:fuzzy-rounds`, `tab:loops-rounds` equal | exact | PASS |
| Loop table: candidates/valid/rounds, programs, LSH stop | `summary.json`, rounds, `stop.json` | (22,22,6), (23,23,6), (24,23,7), (29,29,7), (42,41,14), (5,4,3); programs 17/16/19/19; LSH 20 sessions, `max_sessions` | exact | PASS |
| Robust keys quoted in `app-loopstats.tex` (19 keys) | `robust.json` | all equal; $\rho=1$ for `r03-F1-003`, `r04-F1-004` | exact | PASS |
| Fuzzy offsets: 11 of 41; $\sum T=12\,688$ both; depth 1517/1546, 30 908/30 902 | `fuzzy_ub/robust.json` | equal | exact | PASS |
| Pareto fronts (6) and T-first picks (6); ranked counts 21/23/28/23/41/4 | recomputed from `robust.json` | equal | 0.05 | PASS |
| Spectra: level deviations, multiplicities, transported targets, 9 cross-verdicts, negative control | `spectra.json` | $2.8,1.2,2.7\times10^{-14}$; 16,96,16,177,16,96,16; $3.04\times10^{-15}$; $2.7\times10^{-13}$ ... $1.3\times10^{-14}$; $2.0000000012/18/34\times10^{-6}$ | rounding | PASS |
| Embedding residuals and leaks; step distance | `spectra.json` | $4.7,3.1,4.7\times10^{-16}$; (1/2,15), (1/2,33/8), (1,4); 1.990 | $10^{-12}$ / 3 digits | PASS |
| Rishon limit table: slopes, $L\cdot$dev, gaps; coefficient agreement; $w_{\rm upper}$; closed sector | `spectra.json` | $-0.9973,-1.0010,-1.0043$; 7.0814/7.0947 ...; 0.17/0.08/0.30 %; 0.5467/0.6756/0.9160; 0.17 % at $L=256$, 0.04 % at $L=1024$ | 0.005 / 0.006 % | PASS |
| Fuzzy: flavour dims and distances; gap exponents; closed-sector table | `spectra.json` | dims 2,2,4,4,3 x12; 3.69/1.48/0.608, 4.17/2.27/1.15; 7.0004, 7.0286, 0.9999973; table of 12 lowest levels | 6e-4 | PASS |
| Fuzzy composed step; rishon three-layer; rishon headline error | `compressed_step_headline.json`, `three-layer.json`, `m6-compressed.json` | 131/49/72/18, 227/129/151/50, $1.2\times10^{-14}$, $5.9\times10^{-15}$; 248/1328/1676/52, $1.54,1.59,1.57\times10^{-13}$; $1.35\times10^{-13}$, $7.4\times10^{-16}$ | exact / 2 digits | PASS |
| Commits (5 step files, `m4-compressed`), `gate-table` clean at `328e071`, versions, `acceptance-v1..v23`, `milestone-11` at `9b83d10` | `provenance`, `git tag`, `git rev-list` | equal | exact | PASS |
| Twelve $U_B$: angles $-4\beta,-2\beta,-\beta$, 22 ancillas, 6 rotations | `src/su2plaq/circuits/twelve.py` lines 73-206 | as written in `encodings-ks.tex` | exact | PASS |
| Hand-checked against reports (not in the JSON table): twelve 662 vs 1162 $T$, 14 to 6 rotations, 16 extra fixed $T$, $1.08\times10^{-5}$; spin-network errors, slopes 1.977/2.980, Paulo 68 CX/316 $T$/depth 90; LSH 5920, $1.78\times10^{-15}$, 0.515/1.878/0.990; rishon 1.994/2.994, 0.71-1.75, $4352=2^8\times17$, 990 dark, $T_{\rm fixed}=10\,218$; fuzzy 1.989, 246 Toffoli + 52 controlled-H, 31 000 CX estimate, 1.0 commutator, 18 + 5 Lean theorems; Report 2 floors, 48+15 = 111; Report 4 1784, 22.4 %, 46 104 vs 46 024; Report 6 130+78+8 = 216, 578 mutants, 1994 certificates; Report 8 9.81e9 + 9.55e7 nodes, 5.79/4.24/3.00; tests 421/422 values (1.9e-14, 2.7e-14, 5.3e-4, 7.1e-15, 16.0029) | Reports 1-11, tests 421/422 | as quoted | each | PASS |
| `results-a.tex:26` orders of magnitude | $\ge2.3$ | "at least three" | n/a | FAIL (edit 1) |
| `results-a.tex:110` digits of 10 102 | 5 | "four-digit" | n/a | FAIL (edit 2) |
| abstract / conclusion "every circuit exact on all physical states" | fuzzy composed step: 40 inputs | "every circuit" | n/a | FAIL (edit 3) |
| `compress-other.tex:42` "19 programs of rounds 0-4" | 19 candidates (5 seeds + 14 programs) | "19 programs" | n/a | FAIL (edit 4) |
| fuzzy T-first: "about $-126$ $T$" nominal | $-124$ ($638\to514$) | $-126$ | exact | FAIL (edit 5) |
| $T_r$ "between 62 and 64" | 62.0 to 66.0 (fuzzy $U_E$ 66.0) | 62-64 | exact | FAIL (edit 6) |
| "one Linux workstation, 20 cores" | 4 distinct (platform, cores) pairs in provenance | 1 | exact | FAIL (edit 7) |
| fuzzy $U_B$ qubits 15 vs 23 | same unit, two registers | unlabeled | n/a | FAIL (edit 9) |

Failure causes (guesses): edits 1 and 2 are slips of wording written without recomputing (the largest error is $5.0\times10^{-13}$; $10\,102$ has five digits). Edit 3 is the abstract shortening a qualified statement. Edit 4 is "programs" used loosely for "candidates". Edit 5 copies a proposer estimate instead of the measured difference. Edit 6 extends the KS-only range of METHODS Sec. 7. Edit 7 assumes the cross-check machine for all runs. Edit 9 is two registers for one unit.

## Commands

Environment: `source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding; export PYTHONPATH=src`. `graphify query "twelve-qubit U_B plaquette circuit controlled rotations ancillas"` (orientation). Reading: `Read` of all 11 `.tex` files, `docs/report-11-...md`, `docs/report-12-...md`, `reports/tests/450-...md`, `docs/METHODS*.md` sections 2, 6, 7, 9, 11, 12.4, 13, Reports 1-10 (targeted substring searches with a small helper script), `reports/tests/421`, `422`, `reports/benchmarks/301`. Computation: `python results/tester/452/mk452.py` (reads `results/crosscheck/{gate-table,spectra}.json`, `results/compress/*/{summary,robust,stop,replay-204,three-layer}.json`, `results/compress/*/round-0NN.json`, `results/*/step.json`, `results/fuzzy/{UE,UK,UB,outer_row,compressed_step_headline}.json`, `results/rishon/{m6-compressed,step3_order2}.json`, `git tag`, `git rev-list`). `pdftotext docs/paper/main.pdf` for the citation check. No test, evaluation or compression round was run.
