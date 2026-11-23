# Report 453: tester, re-check of the revised paper `docs/paper` (numbers, edits of report 452, references)

- Date: 2026-11-23.
- Git commit: `622a152` (`git rev-parse --short HEAD`; the paper revision under test; previous draft `a9795f6`).
- Prompt in force: the user's paper request (final PRD-style paper from Reports 11 and 12, with `prompts/009` and `prompts/010`); no new plan.
- Mode: step, documents only (no source or test file edited, no paper file edited, nothing committed).
- Related: [`reports/tests/452-paper-number-check.md`](452-paper-number-check.md) (previous check, 204 of 211 matched, 13 edits), [`reports/audits/310-paper-physics-review.md`](../audits/310-paper-physics-review.md) (physics review, B1-B3 and notes N1-N32), `reports/tests/450`.
- Raw data and scripts: `results/tester/453/` (`check_table.json`, 94 rows; `numalign.txt`, `pardiff.txt`, `srcpaths.txt`, `provenance.json`; scripts `mk453.py`, `numtok.py`, `sentdiff.py`, `sentdiff2.py`, `pardiff.py`, `numalign.py`, `srcpaths.py`). No random numbers are involved (everything is re-computed deterministically from `results/**/*.json`).
- Limit of this check: no TeX installation exists on this machine (`pdflatex`, `xelatex`, `latexmk`, `bibtex` are all absent), so I could not recompile. Reference resolution was checked from `docs/paper/main.log` (written 18:08:34, newer than every `.tex` file, last edit 18:07), from the PDF text (`pdftotext`: no `[?]` and no `??`) and by a static label/cite analysis of the sources.

## Verdict: FAIL (minor): every number matches its source; one sentence introduced while applying edit 7 of report 452 is still inaccurate

Counts: 12 of the 13 edits of report 452 are applied correctly; edit 7 is applied but its new wording is still wrong (1 failing check). `check_table.json`: 88 PASS, 1 FAIL, 5 INFO (context rows). No number of the `a9795f6` draft was altered except by the 452 edits (section 3). All new or changed numbers trace to sources (section 2). All references and `% src:` paths resolve (section 4).

## Required edits (exact)

1. **`docs/paper/sections/appendices-a.tex`, lines 65-70** (paragraph "Software and machines", sentence on machines).
   - Old: "The final cross-check and all compression loops ran on one Linux workstation with 20 cores and 31 GiB of memory; the general circuits were produced on that machine's earlier installation (spin network, rishon), on a 12-core laptop (twelve) and on a 48-core host (fuzzy); the platform of every result file is recorded in its `provenance`."
   - Problem: the `provenance` blocks of the archived original loop rounds show three platforms, so "all compression loops ran on one workstation" is false for the original runs. Only the current top-level round files (`results/compress/<enc>/round-0NN.json`, the re-evaluations of the consolidation `prompts/008`/`prompts/204`) and the LSH loop (no `pre-*` directory) carry the 20-core workstation. This wording was my own suggestion in report 452 edit 7; I did not then check the round files.
   - New (suggested): "The final cross-check, the re-evaluated archives of the final evaluator and the LSH loop ran on one Linux workstation with 20 cores and 31 GiB of memory. The general circuits and the original rounds of the other loops were produced elsewhere: the twelve-qubit circuit and loop on a 12-core laptop, the fuzzy circuit and the first rounds of the two fuzzy loops on a 48-core host, and the spin-network and rishon unit circuits and their first rounds on the earlier installation of the workstation. The platform of every result file is recorded in its `provenance`."
   - Also adjust the `% src:` comment at line 71 to add `results/compress/{twelve,spinnet,rishon,fuzzy_ub,fuzzy_link}/pre-{008,204}/round-*.json` (`provenance.platform`, `cpu_count`; table in section 2.8).
   - Source (read from the files): `twelve/pre-008/round-000..005.json`: `Linux-7.2.11-arch1-1`, 12 cores (written 2026-11-06); `fuzzy_ub/pre-008/round-000..003.json` and `fuzzy_link/pre-008/round-000..002.json`: `Linux-5.15.0-139-generic`, 48 cores; `spinnet/pre-008/round-000..003.json` and `rishon/pre-204/round-000..004.json`: `Linux-7.0.0-38-generic`, 20 cores; `docs/report-2-twelve-qubit-compression.md` line 108 ("12 logical CPUs, shared machine"). Detail: `rishon/step3.json` (the three-layer general step) is `Linux-7.2.15-1-omarchy`, 20 cores, not the earlier installation, so "(spin network, rishon)" is true for `rishon/step.json` only.

No other required edit.

## 1. The 13 edits of report 452

| # | Edit (452) | Where now | Result |
|---|---|---|---|
| 1 | "three orders" -> factor | `results-a.tex:21-22` "by a factor of at least 200"; `% src` line 25 | PASS. Largest error: `results/rishon/step3.json` 4.980e-13, $10^{-10}/4.98\times10^{-13}=200.8$; the other largest are 4.12e-13 (rishon unit), 2.69e-13 (twelve). No quoted error in Sec. V exceeds 5.0e-13 (the only larger numbers, $3.8\times10^{-12}$, $4.2\times10^{-12}$ in App. C, are a pruning bound and the error of the unlimited-time Qiskit seed, not table errors) |
| 2 | "four-digit" -> five | `results-a.tex:92` "five-digit" | PASS (10 102 has 5 digits) |
| 3 | abstract and conclusions scope | `abstract.tex:6-8`; `results-b.tex:469-473`, `:495-497`; intro item 1 | PASS. `results/fuzzy/step.json` `method = blocks_certified_composition_sampled`; `compressed_step_headline.json` `mode = layers`, `n_inputs = 40` |
| 4 | "19 programs of rounds 0-4" | `app-details.tex:404-406` "same 19 candidates (5 seeds and 14 proposer programs) of rounds 0-4" | PASS. `replay-204.json` entries 19; round files: candidates per round [5, 4, 4, 3, 3, 3, 2], rounds 0-4 give 19, rounds 1-6 give 19 programs, 24 candidates, 23 valid |
| 5 | fuzzy T-first "$-126$" | `compress-other.tex:216` "net $-124$ ... ($-114.4$ in $\bar T$)"; `% src` line 219 | PASS. `robust.json` `laptop_key` $(83,638,1546,10)\to(89,514,1242,10)$: $-124$; $\bar T$ $634.4\to520.0$: $-114.4$; archive entry `r13-F3-013`: 89 CX (+6), $T_{\rm fixed}$ 80 (+8), 7 rotations (9 to 7) |
| 6 | $T_r$ "62 to 64" | `intro-model-methods-part2.tex:149-150` "mean of $T_r$ per circuit lies between 62 and 66"; `% src` line 160 | PASS. Mean $T_r$ per circuit from `t_table` at $10^{-6}$ (`t_rot_pygridsynth/n_rot`) and headlines: min 62.00 (fuzzy $U_K$, rishon $U_D$), max 66.00 (fuzzy $U_E$, 1584/24); all 22 circuits and headlines tested inside $[62,66]$ |
| 7 | "one workstation, 20 cores" | `appendices-a.tex:65-70` | **FAIL (partial)**: new wording still inaccurate, see required edit 1 |
| 8 | "outer register read as controls" | `results-a.tex:31-32` "a read-only register; most circuits read none of its qubits" | PASS |
| 9 | fuzzy $U_B$ 15 vs 23 qubits | `results-a.tex:58`, `:77` "15 (8+0+7)$^{e}$"; `app-details.tex:125-128` caption "(15, Table~\ref{tab:general})" | PASS |
| 10 | headroom scope | `intro-model-methods-part2.tex:80` "exact-angle twelve-qubit circuits"; `% src` names `results/twelve/*.json @ 0495049` | PASS |
| 11 | caption of `tab:compare` | `results-b.tex:74-80` caption and rows | PASS. Rows equal Report 11 Table 1c and `results/rishon/m6-compressed.json` `extra.before_after[16,17]` (rishon electric row 24 CX, 12 rot., $T=768$; det row 96 CX, 24 rot., $T=1488$, both for 12 links); twelve 8 outer links $T=512$; spin network 12-link row $T=768$ (outer 512); LSH 20 rot., $T=1280$; fuzzy 8-link kinetic row 288 CX, 80 rot., $T=5152$, compressed $8\times12=96$ CX |
| 12 | `% src` comments of the abstract | `abstract.tex:10`, `:15`, `:24` | PASS: each comment follows the sentence it sources; line 24 cites `spectra.json` (`ks.cross_verdicts` max 2.72e-13, `rishon_ks_limit.closed` 0.30 %, `fuzzy.flavour_blocks` 2 of 16) |
| 13 | attribution of the 14-CX bound | `compress-other.tex:149` (Welch et al., `arx1306.3991`), `% src` line 160 now states the discrepancy | PASS for the paper (bib entry 1306.3991 is Welch, Greenbaum, Mostame, Aspuru-Guzik, "Efficient quantum circuits for diagonal unitaries without ancillas", $2^n-2$ CX; the number 14 is unchanged). `docs/METHODS-fuzzy.md` F9 (line 145) still names Amy-Maslov-Mosca (note N1) |

Minor wording items of 452 also applied: "about 5.4 times the spin-network CX count" (`encodings-ks.tex:335-336`, $294/54=5.44$); source of $2\times48+15=111$ is now `compress/discoveries/twelve.md` (line 41: "48 forward CX per side, total 111"; line 27 the 15-CX walk).

## 2. New or changed numbers

Method: `git diff --word-diff a9795f6 622a152` per file, plus three automatic alignments (sentence-level, paragraph-level, number-overlap, `results/tester/453/*.py`), plus `mk453.py` recomputation from the JSON files. Moved text (tables and paragraphs relocated to `app-details.tex` and `app-loopstats.tex`) is treated as unchanged when its numeric tokens are identical to the old text.

| # | Item | Expected (source) | Got (paper) | Tol. | Result |
|---|---|---|---|---|---|
| 2.1 | `tab:commits`: 12 commit hashes | `provenance.git_commit` of `twelve/step.json` a9702e5; `crosscheck/gate-table.json` 328e071; `spinnet/step.json` d82a472; `spinnet/m4-compressed.json` 5bbaf0f; `lsh/step.json` 76fd221; `lsh/m8-compressed.json` b422e78; `rishon/step.json` b4c1917; `rishon/m6-compressed.json` 072cdfe; `rishon/step3.json` 6fea036; `compress/rishon/three-layer.json` 086c0fd; `fuzzy/step.json` 8e71c38; `fuzzy/compressed_step_headline.json` cd468e2; `spectra.json` 328e071 | identical in all 12 cells and the "all" row; summary tables 941e2f0 = commit "Summary table ..." (`git log`) | exact | PASS (all hashes exist, `git cat-file -t` = commit) |
| 2.2 | `tab:commits` caption: "all clean trees except the general fuzzy step" | `provenance.git_dirty`: False in 12 files, True in `fuzzy/step.json` only | as caption | exact | PASS |
| 2.3 | `tab:loops-rounds`: all 43 non-dash cells (CX, $T$; full 4-key for rishon and fuzzy $U_B$) incl. the "=" cells and cells moved from the three removed tables | `results/compress/<enc>/round-0NN.json::best_key` | all equal (e.g. rishon (6874,17694,31954,58) ... (216,832,1350,52); fuzzy $U_B$ (1596,2682,4912,15) ... (83,638,1517,10); round 9 (83,638,1522,11); twelve 162,126,120,112,111,111) | exact | PASS (43/43) |
| 2.4 | `tab:loops`: programs / candidates / valid, rounds | `summary.json` and round files: (17,22,22,6), (16,23,23,6), (19,24,23,7), (19,29,29,7), (-,42,41,14), (-,5,4,3) | equal; round files per loop 6, 6, 7, 7, 14, 3 | exact | PASS |
| 2.5 | Ranked entries 21 of 22 (twelve), 28 of 29 (LSH), others all ranked; unranked = Qiskit seed | `len(robust.json entries)` vs `summary.json n_valid`: 21/22, 23/23, 28/29, 23/23, 41/41, 4/4; Report 11 Sec. 3.3 (seed `r00-seed-qiskit_l3`) | `results-b.tex:119-122` | exact | PASS |
| 2.6 | `tab:tradeoff` rows moved/reflowed (spin network and LSH Pareto fronts) | recomputed from `robust.json` (CX, `t_mean`) | (31,1092.0)...(46,486.7); (68,1417.4)...(84,585.1) | 0.05 | PASS |
| 2.7 | Search-effort statements: "2 to 13 proposer rounds; two loops closed by decision, one by the no-gain rule, two at the session limit, one after an exhaustive search" | rounds 5, 5, 6, 6, 13, 2; stop reasons in `tab:loops` (twelve, fuzzy $U_B$ decision; spin network rule; LSH, rishon limit; link exhaustive) | `results-b.tex` Sec. VII "Limits of the search" | exact | PASS |
| 2.8 | Platforms in App. A | see required edit 1 | | | FAIL (1 check) |
| 2.9 | `tab:lean` (new) | Report 11 Tables 1a/1b Lean column; METHODS 11.3 (a) counts kernel-checked, (b) exact structure certificate native (twelve); Reports 3, 5, 7, 9, 10 | twelve K,N,N,N; spin network K,K,N ($U_B$: K),N; LSH K,K,N,N; rishon unit K,"K, N",N,N; rishon three-layer C,C; fuzzy K,K,--,-- | -- | PASS (every cell agrees with the cited source and with the text of App. C `app:details-lean`; spin network general "N" instead of Report 11's "certified (compiled checker)" is the same level, audit 310 N21) |
| 2.10 | `eq:bauerfike` (new) | Bauer-Fike for normal $B=e^{i\varphi}V$: every eigenvalue $\mu$ of $A=B+E$ satisfies $\min_\lambda\lvert\mu-\lambda\rvert\le\lVert E\rVert_2$; $\lVert E\rVert\le\delta_{\rm tot}$ by the verdict | as written, one-sided (audit 310 N1) | -- | PASS (derivation re-done; wording note N3) |
| 2.11 | New text numbers: $5.4$ times, "factor of at least 200", $-124$ and $-114.4$, $T_r\le66$, $96$ of $227$ CX, 21/22 and 28/29, 2 to 13 rounds, 13 and 22 rotations in the $\varepsilon$ remark | sections 1 and 2.5-2.7; $3\log_2 22-3\log_2 13=2.3\ T$ per rotation ("2-3") | as written | | PASS |
| 2.12 | New rejection values quoted for the spin network ($1.878$ nominal, $0.515$, $0.869$, $0.888$ minima) | `reports/tests/102` lines 60-76: $0.515$ (swapped order), $0.990$ nominal and $0.869$ at (0.91,0.23) (reversed product), $1.878$ nominal and $0.888$ at (0.91,0.23) ($-\beta$); $2\sin(1.22)=1.8782$, $2\sin(0.46)=0.8879$ | `app-details.tex:34-53` | 3 digits | PASS |
| 2.13 | Versions in App. A: Python 3.12.16, NumPy 2.5.4, SciPy 1.18.1, Qiskit 2.5.2, Aer 0.17.2, pygridsynth 1.2.0 | `results/crosscheck/gate-table.json` `provenance.versions` | equal | exact | PASS |
| 2.14 | Moved text in `app-details.tex` (errors, Lean details, search narratives, fuzzy gap, closed-sector table) | numeric tokens identical to the `a9795f6` text (section 3); sources verified in report 452 | | | PASS (unchanged) |
| 2.15 | Qubit counts in `tab:general`/App. | `results/*/step.json metrics.logical.qubits` 34, 15, 19, 26, 23 (+16, 8, 12, 32 outer) | 50, 23, 31, 58, 23 and text "34 qubits (12 data and 22 helpers)" | exact | PASS |

## 3. Numbers of the `a9795f6` draft: were any altered?

`results/tester/453/numalign.txt` (script `numalign.py`, tokens = numbers with at least 3 digits or a decimal point, comments, labels and `\,` removed):

- Tokens in the old text and absent from the new text: only `6.4` (a `p{6.4cm}` column width in the loop table). No physics number was dropped.
- Tokens in the new text and absent from the old text: `124`, `114.4` (edit 5), `6.2` and `0.92` (`p{6.2cm}` and figure width), and the hash fragments `702`, `917`, `072`, `086`, `941` (the new `tab:commits`). Two-digit `66` (edit 6) is the only other new token. Every one is accounted for by edits 5, 6, layout or the new table.
- Sentence-level alignment (old vs new sentences with at least 3 numbers, `numalign.py`): all differences are re-wrapping or the 452 and audit-310 edits; no number was replaced by another one. Paragraph-level alignment (`pardiff.txt`, 57 paragraphs with additions) shows only: relocated text, the restructured `tab:loops-rounds` (merged `tab:ks-rounds`, `tab:rishon-rounds`, `tab:fuzzy-rounds`; every cell checked in 2.3), the edits of report 452, and the new tables.
- Presence tests cannot see a change to a number that also occurs elsewhere. For that case every table value of the old draft was already recomputed in report 452 (211 checks), and the unchanged table rows were re-read here word by word (`git diff --word-diff`: `tab:general`, `tab:headline`, `tab:compare`, `tab:tradeoff`, `tab:ks-registers` differ only in the Lean column, a layer label `U_BU_EU_D` -> `U_BU_DU_E` (order of the commuting layers; $[U_D,U_E]=0$), and the footnotes).

## 4. References, citations, `% src:` paths

| check | got | result |
|---|---|---|
| `main.log` (18:08:34, newer than all `.tex`): undefined references or citations | none; no "multiply defined" | PASS |
| Static analysis (`\ref`, `\eqref`, `\cite`) of all 12 sources: 93 labels, 0 duplicates, 0 undefined refs | 31 distinct cite keys, 32 in `refs.bib`, 0 missing keys | PASS |
| PDF text (`pdftotext`, 31 pages, created 18:08:34) | no `[?]`, no `??` | PASS |
| `% src:` paths (all comment lines, braces expanded, line suffixes stripped) | 464 paths, 0 missing (number-only forms such as `reports/tests/452` resolve to `452-*.md`) | PASS |
| `figures/tradeoff.pdf` | byte-identical to `results/crosscheck/tradeoff.pdf` | PASS |

LaTeX warnings (not errors): "A float is stuck (cannot be placed)" twice at `intro-model-methods-part1.tex` input line 240 and "Deferred float stuck during \clearpage" (the float is output, page 3); 3 overfull boxes (largest 4.6 pt, one at line 46); the `main.blg` warning `jnrlst` is a style note.

## Notes (not required edits)

- N1. `docs/METHODS-fuzzy.md` F9 (line 145) still attributes the $2^4-2=14$ CX bound to Amy-Maslov-Mosca (arXiv:1303.2042), the paper to Welch et al. (1306.3991). The paper's comment documents this; make METHODS-fuzzy consistent when convenient. Bib key `arx1303.2042` is uncited (not printed).
- N2. Guess: `compress-other.tex:148-150` says the CX count of $U_{EK}$ ("one Clifford frame plus a phase polynomial") is bounded by 14; if the frame CX gates are counted, the total bound is larger (14 for the diagonal part plus the frame, at most about 18). The found value 12 is below both. The only source of 14 is METHODS-fuzzy F9 (not Report 10).
- N3. `results-b.tex:226-227` says "every eigenvalue of each verified step circuit"; Eq. (`eq:bauerfike`) is stated for the physical block $A$ (Sec. IV, `intro-model-methods-part2.tex:95-98`). Say "of the circuit's physical block" for consistency.
- N4. `docs/paper/short.tex` and `short.pdf` are untracked files in the paper folder (not referenced by `main.tex`).
- N5. The intro item 1 range "$3.4\times10^{-15}$ to $4.1\times10^{-13}$" is for the unit circuits of the tables; the layers $U_E$ (1.1e-16 rishon, 4.3e-16 fuzzy) and $U_D$ (2.8e-15) in App. C are smaller (unchanged from `a9795f6`, checked PASS in 452).

## Commands run

```
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding   (not needed: standard library + json only)
cd /home/digimonk/Projects/su2qc-encoding
git diff --stat a9795f6 622a152 -- docs/paper
git diff --word-diff=plain -U0 --word-diff-regex='[^[:space:]]+' a9795f6 622a152 -- docs/paper/sections/<file>.tex   (all 12 files)
python results/tester/453/numalign.py <old sections from git show a9795f6:...> docs/paper/sections
python results/tester/453/pardiff.py  <old> docs/paper/sections
python results/tester/453/srcpaths.py
python results/tester/453/mk453.py                      # 94 rows -> results/tester/453/check_table.json (88 PASS, 1 FAIL, 5 INFO)
python (label/cite static analysis), pdftotext docs/paper/main.pdf, pdfinfo, grep docs/paper/main.log
graphify query "paper numbers tables app-details tab:commits tab:lean"    (orientation; no source changed, nothing to `affected`)
```

No unit or acceptance tests were run (no code changed; `acceptance-check` is unaffected by documents-only commits).
