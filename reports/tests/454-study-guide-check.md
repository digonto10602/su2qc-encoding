# Report 454: tester, check of the study guide `docs/report-13-study-guide.md` (numbers, paths, consistency, wording)

- Date: 2026-11-30.
- Git commit: `50323b6` (`git rev-parse --short HEAD`, branch `merge-desktop-tracks`). The guide is untracked (`?? docs/report-13-study-guide.md`, 3519 lines, 291 358 bytes).
- Prompt in force: the user's request of 2026-11-30, "write me a full report which includes all the information of this project and repository, i am going to study this" (a document request; no `prompts/` file). Plans per track: `notes/STATUS.md`.
- Mode: step, documents only. No source, test, paper or guide file was edited. No acceptance test was run (only `pytest --collect-only -q`).
- Related reports: `reports/tests/450` (Report 12 number check), `reports/tests/452` (paper number check), `reports/tests/453` (paper re-check).
- Raw data: `results/tester/454/check_table.json` (281 rows, each with chapter, guide line, claim, source, status; one row can bundle several numbers of one table row) and the generator `results/tester/454/mk454.py`. No random numbers are involved; the check is deterministic (reads committed files and git).

## Verdict: FAIL (minor): no number of Report 11/12 or of the paper is wrong in the guide, but 2 factual statements are wrong (E2, E6) and 4 wording problems re-introduce overclaims that audits 310/311 removed or state a review that did not happen (E1, E3, E4, E5)

Counts: 281 check rows, 264 PASS, 9 FAIL (6 required edits E1 to E6 below), 8 NOTE (low-priority edits E8 to E13; E7 is intentionally unused). More than 400 individual numbers were compared (front matter and master tables: every number; stratified sample: front matter 24, Chapter 1 about 110, Chapter 2 about 140, Chapter 3 about 90, Chapter 4 about 110). New failures against the last report on this document: none (first report on this guide).

## Commands run

```
git rev-parse --short HEAD ; git log --format=%ad --date=short | sort | uniq -c ; git rev-list --count HEAD
git for-each-ref refs/tags --format='%(refname:short) %(taggerdate:short) %(creatordate:short) %(objectname:short) %(*objectname:short)'
git tag -n1 ; git branch -avv ; git worktree list ; git ls-files <dir> | wc -l   (src/su2plaq tests lean results compress scripts tools docs notes refs env scratch reports prompts)
find <dir> -type f | wc -l ; du -sh results compress/cache lean/.lake scratch should-be-deleted graphify-out
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding ; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
pytest --collect-only -q tests/unit ; pytest --collect-only -q tests/acceptance ; pytest --collect-only -q -m slow tests/acceptance
python tools/check_lock.py ; ~/.claude/bin/acceptance-check ; graphify god-nodes ; pdfinfo docs/paper/{main,short}.pdf
python results/tester/454/mk454.py          # writes results/tester/454/check_table.json
(scratch scripts in the session scratchpad: backtick-path existence, unicode-math scan, plain-text-math scan, source greps)
```

## Check 1: front matter table and Chapter 2 §5 master tables against Report 11 Tables 1a to 1c, Report 12 §3.1, paper tab:general / tab:headline / tab:compare

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| front-matter table (6 rows x 3 to 4 numbers, l.74 to 79) | Report 11 Tables 1a/1b, Report 12 §3.1 | identical (CX, $\bar T\pm$s.e., error) | exact | PASS |
| front-matter block table (433; 38 432; 101 197 218) | Report 11 §3.1 | identical | exact | PASS |
| Ch.2 §5.1 general table (8 rows x 8 fields, l.1767 to 1774) | Report 11 Table 1a, paper `results-a.tex:67-78`, Report 12 §3.1 | identical, including qubit splits (50, 23, 31, 58, 23, 15, 4) and errors | exact | PASS |
| Ch.2 §5.1 headline table (8 rows x 9 fields, l.1780 to 1787) | Report 11 Table 1b, paper `results-b.tex:49-60` | identical, including entries, qubit splits, errors and Lean letters | exact | PASS |
| Ch.2 §5.1 change table (7 rows) and outer-row example | Report 11 Table 1c, paper `results-b.tex:86-92` | identical; ratios recomputed ($294/111=2.65$, $54/31=1.74$, $94/68=1.38$, $10\,134/248=40.9$, $1862/131=14.2$) | exact | PASS |
| Ch.2 §6.2 CX-first against T-first table (6 rows) | Report 11 Table 2, paper `results-b.tex:138-143` | identical (21/23/28/23/41/4 ranked entries; all Pareto points) | exact | PASS |
| Ch.1 §12 one-page table, Ch.1 §§5 to 9 count tables | Report 11 Table 1a, Report 12 §2.2 | identical; fuzzy rows add up ($72+72+1718=1862$ CX, $24+16+16=56$ rotations, $1584+992+2822=5398$ T) | exact | PASS |
| `results/compress/*/summary.json` (rounds, candidates, valid, global best, headline) against Ch.3 §5.1 table | 6 rows | identical | exact | PASS |
| `results/crosscheck/gate-table.json` rows against the guide's master table | Report 11 | identical (general-row qubits 34, 15, 19, 26 as stated in "Known inconsistencies" 1) | exact | PASS |

## Check 2: stratified sample of other numbers (traced to the cited source)

Representative rows (the full list is in `check_table.json`; "PASS" = the guide's number equals the source number).

| chapter | example checks | result |
|---|---|---|
| 1 physics (about 110 numbers) | 433, 256, 95, 2, 17 362, 3153/6561, 625/3471, 65 250 (METHODS §4); 60 to 70 s kernel time (METHODS §11.3); slopes 1.977/2.980; 5920 and 400 vs 256 (METHODS-lsh); 252 gates; 74 to 94 CX; 1296 inner codes, 81 pairs 32/48/1, 990 untouched codes, 4352 (METHODS-rishon); fuzzy counts 50/12 800/101 197 218/6 767 266 914; 31 000 CX, 37 000 rotations, 1.989; $\sqrt{28}$; embedding table (4.7e-16, 3.1e-16, 15, 33/8, 4); limit table at $L=128$ with slopes and coefficients; 0.17 % at $L=256$, 0.04 % at $L=1024$; flavour distances 3.69/1.48/0.608 and 4.17/2.27/1.15; gap exponents 7.0004/7.0286/16.003; closed-level table; arithmetic done independently: $g^2=1.1014$, $\delta t=0.6719$, $\lambda_D=0.4316$, $13/16\times4=13/4$, $c_E<0$ for $L>3g^2/16$, level shifts $24L$, scan levels for $\xi_1=1-\tfrac43\xi_2$ | PASS (62 rows) |
| 2 methods and results (about 140 numbers) | pruning headroom 6.6 to 8.3 at `0495049`; per-gate prune $5\times10^{-16}$ to $1.1\times10^{-15}$, $2.7$ to $3.8\times10^{-12}$, $1.96\times10^{-13}$; budgets 300+120+120+120 s, 32 qubits; T table (12 values); 12 to 53 T scatter, $-24$/$+13.2\pm2.3$; 432/87/215/252 gates, 1994 mutants; per-round tables of all six loops; sessions 17/18/20/20; 11 of 41 offsets; $2312$, $1784$, $1456$, $+26.1\%$, $+538.0$, $9.81\times10^9+9.55\times10^7$; fuzzy $1517/1546$, $30\,908/30\,902$, $-124/-114.4$, $3035.2$, 144 of 227; ratios 1.95, 2.39, 22.4 %, 31.8 | PASS (79 rows) |
| 3 repository (about 90 numbers) | tracked-file counts (110, 268, 94, 63, 3096, 556, 16, 7, 37, 194 = 142+19+19+13+1, 28, 11, 12, 2, 11); on-disk counts (148 961, 12 676, 12 033, 245 625, 460 vs 459); sizes (53 MB, 48 MB, 7.8 GB, 2.2 GB, 26 GB, 257 MB); **unit tests 92 files, 1247 tests; acceptance 407 = 342 not slow + 65 slow; all 15 per-folder counts (34, 22, 46, 28, 24, 4, 19, 56, 8, 33, 29, 33, 28, 10, 33)** (`pytest --collect-only -q`); LOCK.json 83 files + 15 milestones; `LOCK OK`; `PASS: tests/acceptance matches acceptance-v23`; 23 tag hashes and dates; installed versions; graphify god nodes; slice 11G against 24G/22G comments | PASS (59 rows) |
| 4 process and history (about 110 numbers) | 545 commits and all 20 per-day counts; 17 milestone/archive tag commits and dates; 23 lock hashes and dates; all 28 prompt dates; report counts and number blocks (142/19/13/1/19); audit table (19 rows); tester 450/452/453 counts (96 of 106, 204 of 211, 13 edits); OOM and GParted times; usage-pause times; 52 070 s; commits of the paper rounds; agent models | PASS (54 rows) |

## Check 3: backtick file paths

Script: every backtick span that looks like a path was resolved against the working tree (full path, then basename anywhere in the repo, then suffix match).

Result: PASS. All existing-file paths resolve. The residual hits are not errors: placeholders (`NNN-short-slug.md`, `mN-before-after.md`, `round-rrr.json`, `.py`, `.lean`), shorthand plan or report numbers that resolve to a file (`prompts/001`, `reports/tests/421`, `reports/audits/310`, `reports/benchmarks/200`, and so on), files outside the repository that are marked as such (`START_HERE.md` of the desktop package, `auditor.md` etc. in `~/.claude/agents`, memory notes `machine-omnicommander.md`, `oom-crash-acceptance-tests.md`, `usage-limit-pause.md`), git ref names (`origin/master`, ...), `graph.json` and `GRAPH_REPORT.md` in `graphify-out/` (excluded from my file list, exist), and the field name `Entry.lean`.

## Check 4: internal consistency and contradictions with Report 11/12 and the reviewed paper

| check | expected | got | result |
|---|---|---|---|
| same quantity in two chapters: qubit counts, CX, T, errors, sessions, rounds, tags | equal | equal (two qubit-count conventions are stated and used consistently) | PASS |
| T per rotation at $\varepsilon=10^{-6}$ | one value | Ch.1 l.401 "62 to 64" (METHODS §7, KS circuits), Ch.2 l.1428 "62 and 66" (paper, includes fuzzy 66.0) | NOTE (E8) |
| Lean label of the spin-network general step | one label | Ch.1 l.533, l.1105 "certified (compiled checker)" (Report 11 wording); Ch.2 l.1768, l.1568 "N" (paper: certified (compiled checker) = native-certified, audit 310 N21) | NOTE (E12) |
| overclaim "every circuit verified on all (physical) states" (audit 310 B1) | absent or qualified | present unqualified at l.202 and l.215; softer forms at l.56, l.404, l.1748, l.3468 | FAIL (E3, E4) |
| overclaim "cheapest encoding / circuit" (audit 310 N5) | "we found" | l.2003 "The spin network is the cheapest KS circuit in CX"; l.461 heading "the most expensive KS circuit" | FAIL (E5) |
| "optimal / proven optimum" | only as negated or qualified | all uses are "no proven optimum" or "not proved minimal" | PASS |
| rishon limit stated with the three-coupling family and negative electric coupling (audit 310 B2) | yes | l.83, l.1019, l.2068 yes; l.2084 table says "three-coupling family only" without "needs $c_E<0$" | PASS (E13 optional) |
| fuzzy "2 of 16" stated with $r=0$ (audit 310 B2) | yes | l.84, l.1023, l.2070, l.2085 all with $r=0$ | PASS |
| B3 "both models have exactly the KS $H_E$ and $H_B$" | not stated | l.956 uses the paper's replacement text and l.957 adds the det term and $\mathcal K_2$ corrections | PASS |
| "reviewed" status of the papers | long paper: audits 310/311, tests 452/453; short paper: neither | l.9, l.94 claim both are reviewed; short paper was "not part of this review" (audit 311 §8, l.269) and tests 453 tested `622a152`, before `short.tex` existed (`40e6037`) | FAIL (E1) |
| statement "adds no new physics and no new numbers" (l.16) | no unsourced physics | l.1046 "My own observation, not stated in the sources" (unsourced claim, not checked) | NOTE (E9) |
| unicode math outside code spans and `$...$` | none | none (only section sign, en dash, em dash, ellipsis, one accented letter); no plain-text math (`x^2`, `<=`, `->`) in prose | PASS |

## Failing checks (guess of cause is labelled)

1. Worktree count (l.2698, l.3519): `git worktree list` has 16 lines, one of them the main checkout, so 15 extra worktrees. Guess: the writer counted lines of the command output.
2. Counts.lean memory (l.2372, l.2705, l.3496): the guide says the "~15 GB" of `CLAUDE.md` is only a plan limit, not a measurement. `reports/tests/028` l.32 and l.62 measured 15.3 GB peak RSS for `Counts.lean` in a clean `lake build` (about 6.9 GB mapped Mathlib, the module adds about 8.4 GB). The 8.30 and 8.43 GB of benchmarks 200/303 are for `Rishon/Counts.lean` only. Guess: the writer saw only the benchmark reports.
3. Overclaims l.202, l.215 and softer l.56 (and l.404, l.1748, l.3468): rishon is checked on 1296 inner codes (a written inequality extends this to all 38 432 states) and the composed fuzzy step only on 40 seeded inputs, which is exactly what audit 310 B1 removed from the abstract. l.215 has no source at all. Guess: Chapter 1 was written from METHODS §6 and Report 12 Terms before the paper revision.
4. Overclaim l.2003 and heading l.461: the paper (results-b.tex l.98, l.443, l.509; audit 310 N5) says "the cheapest KS circuits we found" and "the cheapest general circuit we built". Guess: copied from Report 12 §3.1, which has the unqualified sentence; l.1144 says the paper's corrected wording is used.
5. Short paper "reviewed" (l.9, l.94, l.3010): see Check 4. Guess: the paper rounds were summarised as one review history.

## Required edits (exact; guide line, old, new, source)

E1. l.9. Old: "`docs/paper/main.pdf` (31 pages) and `docs/paper/short.pdf` (5 pages): the Phys. Rev. D–style papers, reviewed in `reports/audits/310` and `311` and number-checked in `reports/tests/452` and `453`." New: "`docs/paper/main.pdf` (31 pages): the Phys. Rev. D–style paper, reviewed in `reports/audits/310` and `311` and number-checked in `reports/tests/452` and `453` (tested at `622a152`). `docs/paper/short.pdf` (5 pages, commit `40e6037`) was condensed from it and has had no review and no number check (`reports/audits/311` §8, last sentence of the first item)." Also: l.94 "The paper is written and reviewed." to "The long paper is written and reviewed; the 5-page short version has had no separate review or number check." Also: l.3010, add to the last cell "(short version: not covered by audit 311 or tests 453)". Also: add to "Open items" (after item 7): "8. **Short paper.** `docs/paper/short.tex` needs its own physics review and number check before use (audit 311 §8; edits R1 to R10 may apply)." Source: `reports/audits/311-paper-rereview.md` l.4 and l.269; `reports/tests/453-paper-recheck.md` l.3.

E2. l.2698 and l.3519. Old: "shows 16 extra worktrees" and "holds 16 registered git worktrees". New: "shows 15 extra worktrees (16 lines including the main checkout)" and "holds 15 registered git worktrees". Source: `git worktree list | tail -n +2 | wc -l` = 15. (Also l.2191 and Chapter 4 do not state a number; no change needed there.)

E3. l.202. Old: "The project's evaluator therefore checks every circuit on all physical states and nowhere else [METHODS §6]." New: "The project's evaluator therefore judges a circuit on the physical states only. For the three KS encodings it checks all 433 of them; for the rishon circuits it checks the 1296 inner codes, and a written inequality extends this to all 38 432 states; for the fuzzy step it checks each layer exactly and the composed step only on 40 seeded inputs (Chapter 2 §§1.8 to 1.9; audit 310 B1) [METHODS §6; METHODS-rishon R6]." Same softening, shorter, at l.404 ("on all physical states" add "(KS encodings; see Chapter 2 §§1.8, 1.9 for rishon and fuzzy)"), l.1748 (table cell "full operators on all physical states" add "(fuzzy: per layer)"), l.3468 (glossary) and l.56 ("check it exactly on every physical (gauge-invariant) state" add "(rishon: via the inner codes; composed fuzzy step: on 40 seeded inputs)"). Source: audit 310 B1; `docs/METHODS-rishon.md` R6; Report 12 §4.

E4. l.215. Old last sentence: "The smallest non-trivial truncation keeps every circuit exactly checkable on all physical states." New: delete it (no source; the fuzzy model has about $10^8$ physical states and they are never enumerated). If a reason is wanted: "For the three KS encodings the 433 physical states can be enumerated, so every KS circuit is checked against all of them." Source: Chapter 2 §1.9; METHODS-fuzzy F4.

E5. l.2003 and l.461. Old (l.2003): "The spin network is the cheapest KS circuit in CX, before (54) and after (31) compression." New: "The cheapest KS circuits we found, before (54) and after (31) compression, are in the spin-network encoding (one search per encoding, no proven optimum)." Old (l.461 heading): "### 5.5 Why it is the most expensive KS circuit" New: "### 5.5 Why it is the most expensive general KS circuit we built". Source: `docs/paper/sections/results-b.tex` l.98, l.443, l.509 and `encodings-ks.tex` l.331; `reports/audits/310` N5.

E6. l.2372, l.2705, l.3496 (Counts.lean). Old (l.2372): "The "Counts.lean ~15 GB" figure in `CLAUDE.md` is the *plan's limit*, not a measurement: `reports/benchmarks/200-m5-rishon.md` measured `lake env lean Rishon/Counts.lean` from source at 8.04 s and 8.30 GB peak memory (8.43 GB in `reports/benchmarks/303`)." New: "The "Counts.lean ~15 GB" figure in `CLAUDE.md` is a measurement: `reports/tests/028` (l.32 and l.62) recorded a peak resident memory of 15.3 GB for the module of the 433-state count in a clean `lake build` (about 6.9 GB of it is memory-mapped Mathlib; the module adds about 8.4 GB). The smaller `Rishon/Counts.lean`, elaborated from source with `lake env lean`, measured 8.04 s and 8.30 GB (`reports/benchmarks/200`; 8.43 GB in `reports/benchmarks/303`) against a plan limit of 15 GB." Old (l.2705, inconsistency 2): "**"Counts.lean ~15 GB"** in CLAUDE.md is the plan's limit. The measured peak is 8.3 GB (`reports/benchmarks/200`, `303`)." New: delete this item (it is not an inconsistency), or replace by: "The 15 GB of CLAUDE.md is the clean-build peak of the 433-state `Counts.lean` (`reports/tests/028`); 8.3 GB is the peak of `Rishon/Counts.lean` (benchmarks 200, 303); they are different modules." Old (l.3496, item 9): "**Lean build memory.** "Counts.lean about 15 GB" is the plan's budget; the measured value is 8.3–8.4 GB [`reports/benchmarks/200`, `303`]." New: same replacement or delete, and renumber items 10 to 16 if deleted. Source: `reports/tests/028-m2-steps-2l2-2l3-lean-theorems.md` l.32, l.62; `reports/benchmarks/200` l.56; `reports/benchmarks/303` l.90.

Low-priority edits (NOTE rows; no number is wrong, they remove avoidable confusion):

E8. l.401. Old: "62–64 measured at $\varepsilon=10^{-6}$ [METHODS §7]". New: "62–64 measured for the KS circuits at $\varepsilon=10^{-6}$ [METHODS §7]; the per-circuit mean is 62 to 66 over all five encodings (fuzzy $U_E$: 66.0) [paper §IV.B]". Source: `docs/paper/sections/intro-model-methods-part2.tex` l.150 and l.160.

E9. l.106 and l.16, l.1046. Old (l.106): "except two one-line checks of arithmetic that are marked "(arithmetic)"". New: "except three one-line checks of arithmetic that are marked "(arithmetic)" (§1.9, §1.10, §3.3), the arithmetic in §11.2, and one marked remark in §11.3". Old (l.16): "It adds no new physics and no new numbers." New: "It adds no new numbers; its only unsourced physical remark is marked in §11.3." Old (l.1046): "My own observation, not stated in the sources: ..." New: either delete the bullet or prefix "Remark by the guide's author, not in any source and not checked:". Source: guide l.245, l.257, l.361, l.1046.

E10. l.2483 (results table, column "Files"). The counts 682 (spinnet), 726 (rishon), 385 (benchmarks) are `find` counts on disk, while the section heading says tracked files. Old: "`twelve/`, `spinnet/`, `rishon/`, `lsh/`, `fuzzy/` | 13 / 682 / 726 / 23 / 19" and "`benchmarks/` | 385". New: "13 / 680 / 721 / 23 / 19" and "384" (tracked), or state "on disk (tracked: 680, 721, 384)". Source: `git ls-files results/<dir> | wc -l`.

E11. l.2688. Old: "2026-11-08 / 11-06". New: "heads 2026-11-08 (`5a6decd`, `101a45e`); their `master` is `a2ec571` (2026-11-05) and `laptop-master` is `5111d69` (2026-11-06)". Source: `git log -1` of each ref.

E12. l.533 and l.1105. After "certified (compiled checker)" add "(= native-certified; paper tab:lean, audit 310 N21)". Source: `docs/paper/sections/app-details.tex` l.247.

E13. l.2084. Old: "limit of a three-coupling family only". New: "limit of a three-coupling family only (needs $c_E<0$)". Source: audit 310 B2; Report 11 §3.4 3c.

## Problems and assumptions

- Checked only against committed files and git; no circuit was evaluated and no acceptance test was run. Test counts come from `pytest --collect-only -q` (unit 1247 in 92 files; acceptance 407 = 342 + 65 slow, per-folder counts all equal).
- The guide quotes the on-disk file count of `tests/` as 459; I measure 460 after my own collection run (pytest wrote a bytecode file). Not counted as a failure.
- The statements of the form "the paper says" were compared with `docs/paper/sections/*.tex` as committed at `50323b6` (the version after audit 311 and tests 453).
- I did not re-derive physics beyond the arithmetic named above (closed-level algebra, scan levels, $13/4g^4$, $c_E<0$); the physics was reviewed in audits 305, 310, 311.
- The `Fable 5.1` model statement (l.2780) is true for the plans that name a model (003 to 006, 100 to 104, 200, 202, 203, 300 to 302); plans 201, 204 and 205 name none. Left as is.
