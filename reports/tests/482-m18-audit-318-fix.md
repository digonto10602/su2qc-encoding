# Tester report 482 — M18 audit-318 prose fix (mode: step)

- Date: 2026-12-04
- Git commit: `57ed62b` (HEAD); working tree uncommitted: `docs/report-14-plaquette-explainer.html`, `docs/report-15-jmax1-cross-encoding.md`, `reports/fixes/003-m18-audit-318-prose.md`
- Prompt in force: `prompts/506-jmax1-m18-report.md`
- Related: `reports/audits/318-m18-jmax1-report.md` (FAIL, N1-N3 prose), `reports/fixes/003-m18-audit-318-prose.md`, `reports/tests/481-m18-gate-full.md`
- Raw numbers: `results/tester/482-m18-audit318-fix.json`
- Note: during the run `reports/audits/318-...md` got an appended re-check section (not by the tester; audit-side edit, not a source of this verdict).

## Verdict: PASS (one minor reference error in a hand-written line, see D1)

## Commands run

```
git diff --stat; git status --short
tools/pytest-safe -n 4 -q -m "not slow" -rA tests/acceptance/m18          # twice (before and after writing results/tester)
tools/pytest-safe -n 8 -q tests/unit -k "m18 or truncation or j1_report"
tools/run-capped python scripts/m18_results.py --embed docs/report-15-jmax1-cross-encoding.md
tools/run-capped python scripts/m18_results.py --html  docs/report-14-plaquette-explainer.html
sha256sum results/j1/crosscheck/*.json   (before and after)
python tools/check_lock.py && ~/.claude/bin/acceptance-check
python (html.parser) + node --check on the inline scripts; chromium --headless=new --dump-dom
```

## Results

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| 1. diff scope | only the 2 docs + fix report; nothing in `tests/acceptance`, `src/`, `results/` | `git diff --stat`: report-14 (12 lines), report-15 (46 lines); untracked fix report 003; `git diff --stat -- tests/acceptance src results` empty. All 4 HTML hunks are in the body/style (lines 296-366), before the first `<script>` (373); none in `m18-data` (423-570) | exact | PASS |
| 2. m18 acceptance, not slow | all pass, D1, G1, H1 named | 21 passed in 25 s; `M18_D1_report_document`, `M18_G1_final_inputs_complete`, `M18_H1_explainer_page`, `H0_no_hashed_file_changed`, `R1_render_blocks`, `S1`, `C1`, `T1-T3`, `V1`, `P1`, `F1`, `X1-X4` all PASSED | - | PASS |
| 3. unit `-k "m18 or truncation or j1_report"` | pass | 63 passed in 9 s | - | PASS |
| 4a. `--embed` Report 15 | prints False | `embed docs/report-15-jmax1-cross-encoding.md False` | - | PASS |
| 4b. `--html` page | prints False | `embed docs/report-14-plaquette-explainer.html False` | - | PASS |
| 4c. result JSON sha256 | unchanged | identical before/after: gate-table `867fd7cd...f093f84a`, robust-pairs `7c7129ae...8d03`, truncation `de0af255...4358` | exact | PASS |
| 5. lock | LOCK OK + acceptance-check PASS | `LOCK OK`; `PASS: tests/acceptance matches acceptance-v28`, rc=0 | - | PASS |
| 6a. HTML well-formed | no tag mismatch | 0 mismatches, 0 unclosed (stdlib `html.parser`) | - | PASS |
| 6b. inline JS | `node --check` ok | 4 inline `<script>` blocks pass (the external MathJax tag and the `application/json` `m18-data` block excluded; `m18-data` parses with `json.loads`) | - | PASS |
| 6c. headless render | no empty `data-m18` span | chromium 8 s virtual time: 15 `data-m18` spans, 0 empty (e.g. 1 548, 812, 978, 65 250, 433, 22 372.1); chromium stderr has no errors | - | PASS |

## 7. Independent scan of Report 15 prose outside the `m18` blocks

The 6 `m18:begin/end` blocks were cut out (script in the session scratchpad); every number in the remaining text was compared with `results/j1/crosscheck/{gate-table,truncation,robust-pairs}.json`, the plans, METHODS, `compress/discoveries`, `src/.../render.py`, and `tests/acceptance/m18`.

Agree with the data files:

| prose number | source | value |
|---|---|---|
| 433 and 65 250 physical states; "about 151" growth | gate-table rows | 433, 65250, ratio 150.69 |
| 650 inner codes (spin network, LSH), 38 416 (KS link), 12 seeded codes | gate-table verification; `robust-pairs` `n_inputs`; test M18-V2 (`size=12`, `arange(650)`) | exact |
| 20 angle pairs, 19 accepted, pair 9 declined for all three | C03 / `robust-pairs` (`n_ok`=19, pair index 9, reason `core:unsimulable` for KS) | exact |
| "loops remove about 97-98 % of CX" | `reduction.cx` | 97.05 %, 98.39 %, 98.09 % |
| "general circuits nearly the same size" | general CX | 52 518, 50 574, 51 078 |
| "headline grows by more than an order of magnitude" | `growth.cx_headline` | 13.9, 26.2, 14.4 |
| spin network 31 to 812 CX | `half.headline.cx`, headline | 31, 812 |
| 1548 / 28 140.1 and 1748 / 22 372.1 | headline / `t_first` | exact |
| 812 + 166, 812 + 736 | `core_cx`, `wrap_cx` | exact |
| "LSH: one entry best in both" | LSH `t_first.is_headline` | True |
| 2.81e-01 to 2.36e-02 at $g^2=1$ | `closed["1.0"].error_e0` for $j_{\max}=\tfrac12,1$ | 0.28076, 0.023605 |
| $g^2=0.5$ "far from converged", $g^2=2$ "close" | `error_e0` at $j_{\max}=1$ | 0.463, 8.5e-5 |
| interlacing margins non-negative | `levels[*].interlace_low_min`, `interlace_up_min` | min 0.0104 > 0 |
| 112 constant + 16 exact rotations (C06) | C06 `rotations` | 112, 16 |
| factor 4 Gauss bound, $10^{-10}$ | C05 | 4.0, 1e-10 |
| 20 sessions / 8 rounds (spin network); 10 sessions / 5 rounds (KS, LSH) | C16 | exact |
| wrap verified by the composition verdict at the 19 accepted pairs | KS `robust-pairs` methods | all 20 records `composition`, 19 `ok` |
| KS core = spin-network headline (same program hash) | `core_program_sha256` of KS and LSH = `program_sha256` of spinnet = `676d5da7...` | exact |
| three verified angle pairs (0.37,0.61), (0.91,0.23), (1.7,1.0) | gate-table `verification.headline` | exact |
| $\cos(\varphi/2)=\sqrt{2/3}$ | `src/su2plaq/j1/kswrap/render.py:60` | exact |
| $q=-16/g^4$, $E_k=\tfrac{g^2}{8}(b_{2k+2}(16/g^4)-4)$, DLMF 28.2.28, Bauer et al. $q=-8/g^4$ | METHODS §14.15(d) | matches line for line |
| Horn-Johnson Thm 4.3.28, §14.13(c), §14.15(b),(e) | METHODS §14.15 | match |
| Z/32 elimination, $\tfrac{\pi}{8}k+\tfrac{\varphi}{4}d$ mod $4\pi$, $\sum_c Y_c\equiv\sum_c J_c$ mod 2, Z4 phase fix | `compress/discoveries/{kslink,lsh}_j1.md`, program SUMMARY lines | match |
| Plan references: prompts/500 §6 T2 and §9 Q2 (`PRUNE_FRACTION_J1=0.5`), Q1-Q6 of 500 and 506, 503 §2/§9 Q1-Q4, 504 §10 Q1-Q3, 505 §10 Q1-Q5, stop rule 4/2/10 | prompts | match (except D1 below) |
| "about 14 min, 1.9 GB" (section 5) | prompts/506 §0 and §9 | prompts/506 planning estimate; the text labels it as such |
| structural numbers: 16 classes, 12 links, 8 outer links, 2 at each corner, $2\times2$ CG block, 3 two-qubit fields per link | METHODS / prompts | structure, not a measurement |

Doubtful items:

- **D1 (minor, hand-written, cites a wrong location).** Decisions table, row `prompts/504`: "plan parameters, prompts/504 §3 item 6 and §10 Q2". The stop rule (4 rounds / 2 without gain / 10 sessions) is item 6 of `## 2. Decisions taken in this plan` in `prompts/504-jmax1-m15-lsh-compression.md` (line 32); `## 3` is "Method". It should read §2 item 6. The numbers themselves (4 / 2 / 10) are right. (A wrong section reference, not a wrong number.)
- **D2 (wording, no action required).** Section 3.2: for the spin network the T-first entry has "many more CX but far fewer T": 1254 vs 812 CX (+54 %), $\bar T$ 14 581.8 vs 20 572.1 (-29 %). Soft wording, not wrong.
- **D3 (not run, step mode).** The claims about the second engine at pair 9 ("all 650 codes", "12 seeded codes") are backed by the code of the slow test `M18_V2` (read, not executed; slow tests are outside step mode). They were green in `reports/tests/481` (full gate).

## Observations

- No new failures versus `reports/tests/481` (unit 1696 / acceptance 670 at the gate). This step reran only the m18 subset and the selected unit tests.
- No PENDING tests in the m18 run.
- I added no tests. Only `results/tester/482-m18-audit318-fix.json` is new (untracked); it is not under any hashed path, and `M18_H0_no_hashed_file_changed` passes with it present.

## Failures

None. D1 is a documentation reference error that the coordinator may want fixed with the next prose pass; it does not change any number or physics claim.
