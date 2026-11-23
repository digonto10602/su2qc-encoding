# Audit 311 — Physics re-review of the revised PRD paper (follow-up to audit 310)

- Date: 2026-11-23
- Git commit reviewed: `622a152` (paper revision). `HEAD` is now `40e6037`. That commit only adds `docs/paper/short.tex` and `short.pdf`; `git diff --stat 622a152 HEAD -- docs/paper` shows no change to `main.tex` or `sections/`. **The short version was not reviewed.**
- Previous draft: `a9795f6`. Diff: `git diff a9795f6 622a152 -- docs/paper` (14 files, +1661/−1621).
- Prompt in force: the user's paper request, i.e. the PRD manuscript built from `prompts/009`/`010` (Report 12). There is no separate `prompts/` file for the paper.
- Related reports:
  - `reports/audits/310-paper-physics-review.md`: previous review, verdict FAIL on B1–B3, notes N1–N32.
  - `reports/tests/452`: number check of the draft.
  - `reports/research/402`: bibliography.
- Scope: read-only. I read every section file at `622a152` in full: `main.tex`, `abstract`, `intro-model-methods-part1/2`, `encodings-ks/other`, `results-a/b`, `compress-ks/other`, `appendices-a`, `app-details`, `app-loopstats`. I also checked the following:
  - the LaTeX log;
  - the PDF page count (`pdfinfo`: 31 pages);
  - unresolved references (`pdftotext`: no "??");
  - the text inside the figure;
  - one result file, `results/fuzzy/UB.json`.

## 1. What was asked

1. Check that B1–B3 are fixed exactly (abstract, Conclusions, embedded-link section).
2. Check that each note N1–N32 is either fixed or has a stated reason, and list any that are not.
3. Check that the symbol renames are applied consistently, with no old symbols left and no new clashes.
4. Check that the shortened Methods, Discussion and Conclusions, and the material moved to `sections/app-details.tex`, add no physics errors, overclaims or lost conditions.

## 2. Actions

- **Read the revision.** I read all 12 section files (3544 lines) in full and compared the passages that matter with `a9795f6` (`git show a9795f6:<file>`).
- **Re-derived by hand the formulas the revision touched or moved:**
  - spin-network Walsh angles $(\theta_{\rm c},\theta_0,\theta_1,\theta_2)=(-\tfrac72,-1,3,\tfrac32)\beta$ under the new flag names: they give $0,2\beta,-4\beta,-\beta$ on dark, ordinary, vacuum and alternating codes;
  - compressed spin-network coupling $\kappa=1-\chi(\tfrac94+\tfrac34Z_e)$: values $1,-2,-\tfrac12$;
  - Clifford-offset identity $R_z(\theta+k\tfrac\pi2)=e^{-ik\pi/4}R_z(\theta)S^k$;
  - fuzzy plaquette index contraction $\square=\sum_{ijkm}\mathcal U_{ij}(b)\mathcal U_{jk}(r)\mathcal U_{mk}(t)^\dagger\mathcal U_{im}(l)^\dagger=\mathrm{Tr}\,U_bU_rU_t^\dagger U_l^\dagger$;
  - fuzzy angles $\tfrac\alpha2\mathcal K_1$, $\alpha_2=r\alpha/2$, $U_B=e^{+2i\beta\square}$, link-unit angles $\pm\alpha/4$ and $\pm2\alpha_2$;
  - statement-B link levels with $c_1=1-\tfrac43c_2$, all five classes;
  - the B3 values $\mathcal K_2=8j(j+1)-4$ and $H_D^{\rm link}=2(P_+-P_-)$;
  - $c_E<0\Leftrightarrow L>\tfrac3{16}g^2$;
  - $\alpha_E=\alpha/2$, so $P_{\rm B}(3\alpha_E/2)=P(-3\alpha/4)$;
  - the $N_{\rm rot}$ penalty $3\log_2(22/13)=2.3$ $T$;
  - the KS gap values $26.7$ and $20.0$ at $g^2=0.15,0.2$, and the gap ratio $(0.2/0.15)^7=7.49$;
  - the Table XVIII closed levels (KS and rishon columns);
  - the rishon three-layer factors $40.9$ and $15.9$, and the shares $13\%$ and $37\%$;
  - fuzzy composition sums ($131$, $49$, $3214$, $3149.6$, $227$, $129$) and percentages;
  - all robust-key sums against $\bar T=\sum_iT_i/20$ in App. D.
- **Searched for leftover old symbols** in non-comment lines (`grep`): `U_BU_EU_D`, `\epsilon_{\rm tot}`, `dt`, `\kappa_2`, `\mathcal T^A`, `\mathcal W`, `\theta_F`, `p(\lambda)`, `a\mathcal K_1`, `V^\dagger V`, `locked`, `coordinator`, `certified rounding`. Then I listed every remaining use of $\kappa$, $K$, $w$, $P$, $d$ and the adjoint index $a$.
- **Checked the log:** 1 overfull hbox (4.6 pt) and 2 overfull vbox (7.25 pt, bibliography), against 16 before.
- **Checked one wording against data:** "weight outside the row space" against `results/fuzzy/UB.json` (`verification.extra.max_span_leak = 1.11e-16`, `leak_amplitude = 0`).

## 3. Checklist

| # | Item | Status | Where |
|---|---|---|---|
| 1 | B1 (abstract: verification scope) | OK, resolved | `abstract.tex:6-9` |
| 2 | B2 abstract (three-coupling family, negative $c_E$, $r=0$) | OK, resolved (exact replacement, with $c_1,c_2$) | `abstract.tex:18-22` |
| 3 | B2 Conclusions | OK, resolved | `results-b.tex:510-514` |
| 4 | B3 (embedded-link sentence) | OK, resolved; one precision note (R1) | `results-b.tex:248-252` |
| 5 | N1–N32 | Addressed or reason stated, except the residuals in §4.2 | §4.2 |
| 6 | Symbol renames: old symbols left | None in non-comment lines | grep, §2 |
| 7 | Symbol renames: consistency and new clashes | ISSUE (non-blocking): R2–R5 | §5 |
| 8 | Condensed and moved text: physics errors | None found | all sections |
| 9 | Condensed and moved text: overclaims | None. One mislabel (R6, an *under*-statement) and one overly broad scope sentence (R8) | `part1:99-101`, `results-b.tex:484-486` |
| 10 | Conditions kept: $r=0$ for 2/16 | OK everywhere | `abstract.tex:21`, `part1:127`, `results-b.tex:373-375,512`, `results-b.tex:485` |
| 11 | Conditions kept: negative $c_E$, three-coupling family | OK | `abstract.tex:18-20`, `part1:124-127`, `results-b.tex:361-363,510-511` |
| 12 | Conditions kept: 40 seeded inputs for the fuzzy composed step | OK in all 8 places | `abstract.tex:7-8`, `part1:101`, `encodings-other.tex:375-378`, `part2:92-93`, `compress-other.tex:140-142,227-229`, `results-b.tex:18-19,472-473,496-497`, `app-details.tex:151-153` |
| 13 | Conditions kept: one-sided Bauer–Fike | OK | `part2:96-107`, `results-b.tex:226-227` |
| 14 | Conditions kept: Lean limits (native, hash-pinned, family read at nominal angles, rishon by written argument) | OK | `part1:73-77,136-146`, `part2:276-283`, `results-b.tex:476-479` |
| 15 | Numbers in moved material | OK (arithmetic re-checked, §2) | `app-details.tex`, `app-loopstats.tex` |
| 16 | Compile quality | 1 overfull hbox (4.6 pt, Eq. 23), 2 vbox (7.25 pt); 31 pp; no unresolved references | `main.log:649,931,934` |

## 4. Findings by item

### 4.1 B1–B3: resolved

- **B1.** `abstract.tex:6-9` now reads: "Every unit circuit is checked exactly … ; the composed fuzzy step is verified layer by layer and checked as a whole on 40 seeded inputs. Most circuits also carry exact Lean 4 certificates."
  - This matches the body.
  - It uses the revision's own distinction: "verified" for the evaluator, "certified" for Lean (`part2:199-200`).
  - The Conclusions (`results-b.tex:495-498`) carry the same scope.
- **B2.**
  - Abstract, `abstract.tex:18-22`: the replacement of audit 310 is used word for word, with $a,b\to c_1,c_2$.
  - Conclusions, `results-b.tex:510-514`: "In a three-coupling family … With only the $\mathcal K_1$ term ($r=0$), 2 of the 16 …".
  - Discussion, `results-b.tex:484-486`: repeats the restriction.
- **B3.** `results-b.tex:248-252` uses the replacement word for word. The physics is right. R1 below adds one precision point (couplings and the sign).

### 4.2 Notes N1–N32

| Note | Status | Where / remark |
|---|---|---|
| N1 Bauer–Fike | Addressed | The text is now explicitly one-sided ("This inclusion is one-sided", `part2:105-107`; `results-b.tex:226-227`). Because no two-sided claim is made, the Bhatia–Davis–McIntosh reference is no longer needed. $\delta_{\rm tot}$ is now used everywhere. |
| N2 | Addressed | `results-b.tex:416-417`, `app-details.tex:472-473` |
| N3 | Addressed | `results-b.tex:415-416`, `app-details.tex:457-459` |
| N4 | Addressed | `part1:130-134`, `results-b.tex:183-186` |
| N5 | Addressed | `part1:106-107`, `results-b.tex:436-437,503-504` |
| N6 | Addressed | `part1:73-77,136-146` |
| N7 | Addressed | `compress-other.tex:99-100,113-117` |
| N8 (a), (b) | Addressed | `part2:64-67`, `part2:152-157` |
| N9 | Addressed | `part2:71-74`, `compress-other.tex:17`, `encodings-other.tex:216` |
| N10 | Addressed | `results-a.tex:21-22` |
| N11 | Addressed | `compress-other.tex:39-40` |
| N12 | Addressed | `compress-other.tex:103` |
| N13 | Addressed | `compress-other.tex:151-153`, `compress-ks.tex:225-227` |
| N14 | Addressed | `encodings-other.tex:181-183` |
| N15 | Addressed | `results-b.tex:330-332` |
| N16 | Addressed | `results-b.tex:266-268` |
| N17 | Addressed | `results-b.tex:376-379,389-391`, `app-details.tex:485-492` |
| N18 | Addressed | `encodings-other.tex:185-189`, Table VIII caption `results-b.tex:76-79` |
| N19 | Addressed | `app-details.tex:20-23,33-38,52-54` |
| N20 | **Mostly addressed. Residual:** Sec. VI B still mixes colour index $a$ and adjoint index $a$ in one equation (R2), and Sec. II uses two letters for the adjoint index (R2). All other sub-items are fixed: $\square$ indices, $\mathcal J$, $\Omega$/$\mathcal H$/$w$, $\iota$, $\mathbb K$, $u$, $q_\star$, $P(\lambda)$, $\delta t$, $\delta_{\rm tot}$, $\alpha_E$, $U_D=e^{-i\eta H_D}$, $U_BU_DU_E$, $\ell_{2v}(0)$ defined, bit order stated. | §5 |
| N21 | Addressed | `part2:199-200`; Table V footnote $a$; Table VII footnote $c$ |
| N22 | Addressed | `part2:338-347` (and `\ref{sec:compress-fuzzy}`) |
| N23 | Addressed | `part2:357-361` |
| N24 | (a) handled by moving material to appendices (known). (b), (c), (d), (e) addressed. | (c): the subsection is now "CX first against $T$ first" (Sec. V D) |
| N25 | Partly addressed; no reason needed (style) | Still repeated: (iv) the fuzzy $\bar T$ sum-of-means caveat (Table V fn $c$, Table VII fn $e$, `results-b.tex:65-70`, `compress-other.tex:225-226`); (v) LSH Gauss reliance, 3×; (vi) "different models", about 7×. (i), (iii), (vii), (viii) fixed. |
| N26 | Mostly addressed | 1 overfull hbox (4.6 pt, Eq. 23 at `part2:39-46`) and 2 vbox (7.25 pt). Not visible as clipping. |
| N27 | Addressed | Roles defined in `appendices-a.tex:101-112`; "pre-registered" defined (`part2:175-177`); no "locked" or "coordinator" left |
| N28 | Addressed | `main.tex:40` |
| N29 | (a) **open**: URL placeholder (`appendices-a.tex:12-13`, known). (b) addressed (committed at `622a152`). (c) addressed (Table VI). (d) addressed with a stated reason ("uncommitted prototype … not verified as a step", `compress-other.tex:234-236`, `results-b.tex:165-167`). (e) addressed. (f) **open**: no environment lock file (known). | |
| N30 | Addressed | `appendices-a.tex:120-124` |
| N31 | Addressed | src comments now follow their paragraphs (`app-loopstats.tex:96,103,109,114`) |
| N32 | Addressed | `part1:82-84`, `part1:24-26` |

Unaddressed, beyond the three the editor already named: **none of substance.** N20 has a residual (R2) and N25 is only partly done (style only).

## 5. Remarks found in this pass (all NON-BLOCKING)

Each remark gives file:line and the exact old → new text.

### R1 — B3 sentence: state the couplings, and the sign set by the choice of $s$ (precision)

- **Where.** `results-b.tex:250-252`.
- **Why.** The rishon clause quotes an energy ($2\lambda_D$, coupling included). The fuzzy clause quotes the bare operator value of $\mathcal K_2$ (coupling not included).
  - In the Hamiltonian, Eq. (16), the term is $\tfrac{g^2}{4}r\,\mathcal K_2$.
  - On a link, $H_D^{\rm link}=2(P_+-P_-)$ (`results-b.tex:301`). The rishon shift is therefore $+2\lambda_D$ for $s=(A+B)/\sqrt2$ and $-2\lambda_D$ for $s=(A-B)/\sqrt2$, and Table XVI lists both embeddings.
- **Old.**
  > the rishon det term adds $2\lambda_D$ per singlet link, and the fuzzy $\mathcal K_2$ term adds $8j(j+1)-4$ on the $\tfrac12\mathbb 1$ copy and $4-8j(j+1)$ on the $\tfrac12\Gamma_5$ copy
- **New.**
  > the rishon det term $\lambda_DH_D$ adds $\pm2\lambda_D$ per singlet link for $s=(A\pm B)/\sqrt2$, and the fuzzy term $\tfrac{g^2}{4}r\,\mathcal K_2$ adds $\tfrac{g^2}{4}r\,[8j(j+1)-4]$ per link on the $\tfrac12\mathbb 1$ copy and $\tfrac{g^2}{4}r\,[4-8j(j+1)]$ on the $\tfrac12\Gamma_5$ copy

### R2 — Colour index and adjoint index clash again in Sec. VI B (residual of N20, first sub-item)

- **Where.** `results-b.tex:233-243` (Eq. 33), `results-b.tex:259-260`.
- **Why.** Sec. II renamed the adjoint index to $d$ "to keep it apart from the colour indices" (`part1:278-282`). Eq. (33) nevertheless writes $\iota^\dagger U_{ab}\iota=c\,U^{\KS}_{ab}$ next to $\iota^\dagger L_a\iota=L^{\KS}_a$, so $a$ is a colour index and an adjoint index in the same display.
  - Sec. II itself is also inconsistent: $L^a_\ell$, $R^a_\ell$ "($a=1,2,3$)" at `part1:235-236` and $G^a_c$ in Eq. (5) (`part1:291-293`), then $L^d$, $R^d$, $T^d$ at `part1:278-282`.
- **Minimal fix (Sec. VI B only).**
  - `results-b.tex:233`: `$L^{\KS}_a$ and $R^{\KS}_a$` → `$L^{\KS}_d$ and $R^{\KS}_d$`.
  - `results-b.tex:234`: `$L_a$, $R_a$` → `$L_d$, $R_d$`.
  - `results-b.tex:241-243`: every `L_a`, `R_a`, `L^{\KS}_a`, `R^{\KS}_a` → the same with subscript `d`.
  - `results-b.tex:259-260`: `$L_a\iota=\iota L_a^{\KS}$` and `$R_a\iota=\iota R_a^{\KS}$` → subscript `d`.
- **Optional, for uniformity.**
  - `part1:235-236`: `$L^a_\ell$ and $R^a_\ell$ ($a=1,2,3$)` and `\sum_a L^a_\ell L^a_\ell=\sum_aR^a_\ell R^a_\ell` → index $d$.
  - `part1:291-293`, `part2:58`, `appendices-a.tex:176`: `G^a_c`, `L^a_\ell`, `R^a_\ell`, `(a=1,2,3;` → index $d$.
  - Then shorten `part1:279-280` to "with $T^d=\sigma^d/2$".
  - The rishon section (`encodings-other.tex:34-35,53,65,72,98`) has no colour index named $a$ (its colour indices are $i,j$), so it can stay or follow.

### R3 — New clash from the rename $a,b\to c_1,c_2$: the corners are also $c_1,c_2$

- **Where.** The corners $c_0,\dots,c_3$ are defined in Fig. 1 and `part1:220`. The coefficients $c_1,c_2$ appear in:
  - `abstract.tex:22`;
  - `part1:130`;
  - `results-b.tex:394,401-413,514`;
  - `app-details.tex:452`.
- **Why.** Writing $c_1\mathcal K_1+c_2\mathcal K_2$ in a paper whose corner $c_1$ sits in Gauss's law (Eq. 5, "$c=0,\dots,3$") is a new clash. Sec. VI also already uses $c$ for the embedding phase and $c_E,c_B$ for the rishon couplings. The symbol $\xi$ is not used anywhere in the paper.
- **Fix.** Replace $c_1,c_2$ by $\xi_1,\xi_2$ at all the lines above. For example, `results-b.tex:394`: `inside $c_1\mathcal K_1+c_2\mathcal K_2$` → `inside $\xi_1\mathcal K_1+\xi_2\mathcal K_2$`, and `results-b.tex:407`: `with $c_1=1-\tfrac43c_2$` → `with $\xi_1=1-\tfrac43\xi_2$`.

### R4 — New clash: the spin-network flags $g_0,g_1,g_2$ against the coupling $g$

- **Where.** `encodings-ks.tex:188-192` (Eq. 9).
- **Why.** $g$ is the gauge coupling everywhere ($g^2$, $g^{-4}$). The fuzzy section already calls a flag qubit $f$ (`encodings-other.tex:344`).
- **Fix.**
  - `encodings-ks.tex:188-189`: `the flags $g_0$ (bright), $g_1$ (vacuum pair) and $g_2$` → `the flags $f_0$ (bright), $f_1$ (vacuum pair) and $f_2$`.
  - Eq. (9): `(-1)^{g_0(y)}`, `(-1)^{g_1(y)}`, `(-1)^{g_2(y)}` → `(-1)^{f_0(y)}`, `(-1)^{f_1(y)}`, `(-1)^{f_2(y)}`.
  - Cosmetic.

### R5 — Letters that now carry several meanings (cosmetic; no fix required)

- **$d$:** pruning bound $d$ and $d_c$ (`part2:47,74-76`); adjoint index (`part1:278-282`); target encoding in $T_{s\to d}$ (`results-b.tex:195`); angle denominators $d_\alpha$, $d$ (`part2:257`, `compress-other.tex:25`).
- **$w$:** LSH parity $w(s)$, $w_c$ (`encodings-ks.tex:275,293`); loop weight $w_k$ (`results-b.tex:322`); Clifford$+T$ word $w$ (`appendices-a.tex:142`).
- **$P$:** phase gate $P(\lambda)$; projectors $P$, $P_\pm$, $P_Q$. Also the undefined $P,Q$ of the Schrieffer–Wolff term (`results-b.tex:312`), where $Q$ also names the quartet and $P_Q$ in the same subsection. This one was already in `a9795f6`.
  - Suggested: `$-g^{-4}\,PH_BQ(H_0-E)^{-1}QH_BP$` → `$-g^{-4}\,PH_B\bar P(H_0-E)^{-1}\bar PH_BP$, with $P$ the projector on the band, $\bar P=\mathbb 1-P$, $H_0=c_EH_E+\lambda_DH_D$ and $E$ the band energy`.
- **$Z_E$:** `compress-other.tex:50` writes $\mathcal H Z_E\mathcal H$ without defining $E$, while $E$ means "electric" elsewhere. Already in `a9795f6`. Suggested: `$\mathcal H Z_E\mathcal H$` → `$\mathcal H Z_{\rm t}\mathcal H$, with $Z_{\rm t}$ on the test qubit,`.

### R6 — Intro item 1 mislabels how the rishon three-layer step was checked (wording; already in `a9795f6`, but now inconsistent with the paper's new definitions)

- **Where.** `part1:99-101`.
- **Why.** The revision defines "verified" as "a passing evaluator verdict" (`part2:199-200`). The three-layer step has its own evaluator verdicts on all 1296 inner codes:
  - general: $5.0\times10^{-13}$ (`app-details.tex:108`), which is the number quoted in this very sentence;
  - compressed: $1.54$–$1.59\times10^{-13}$ (`compress-other.tex:107-108`).

  Only the *Lean* certificate is by composition (Table IV, `results-b.tex:17-18`).
- **Old.**
  > The composed rishon step with the determinant layer (error $\le5.0\times10^{-13}$) is verified by composition of verified layers, and the composed fuzzy step on 40 seeded inputs.
- **New.**
  > The composed rishon step with the determinant layer is verified directly on all 1296 inner codes (error $\le5.0\times10^{-13}$) and Lean-certified by composition of two certificates; the composed fuzzy step is verified layer by layer and checked as a whole on 40 seeded inputs.

### R7 — "weight outside the row space" is really an amplitude (moved material)

- **Where.** `app-details.tex:150-151`.
- **Why.** The quoted $1.1\times10^{-16}$ is `verification.extra.max_span_leak` in `results/fuzzy/UB.json`, i.e. the span leak $\|S\|_2$ of Eq. (23), which is an amplitude (`leak_amplitude = 0`). Methods says explicitly that leakage "is judged as an amplitude, not as a weight" (`part2:50-51`). Read as a weight, $1.1\times10^{-16}$ would mean an amplitude of $\approx10^{-8}$, above the tolerance.
- **Old.** `(error $3.8\times10^{-14}$, weight outside the row space $1.1\times10^{-16}$)`
- **New.** `(error $3.8\times10^{-14}$, leaked amplitude 0, span leak $\|S\|_2=1.1\times10^{-16}$)`

### R8 — The Discussion states the scope of the exact relations too broadly (already in `a9795f6`)

- **Where.** `results-b.tex:484-486`.
- **Why.** Neither of the following needs the three-coupling family or $r=0$:
  - the embedding identities (Sec. VI B) hold for the link operators at any coupling;
  - statement B is a no-go for the whole family $\xi_1\mathcal K_1+\xi_2\mathcal K_2$, including $r=1$.

  Only the rishon limit and statement A carry the restrictions.
- **Old.**
  > The exact relations of Sec.~\ref{sec:relations} hold for the three-coupling rishon family and the $r=0$ fuzzy flavor sectors, not at the nominal points of the circuits,
- **New.**
  > The KS limit of Sec.~\ref{sec:rel-rishon} holds only in the three-coupling rishon family and statement A only for the $r=0$ fuzzy flavor sectors; neither holds at the nominal points of the circuits,

### R9 — "proved inequality" against "written argument"

- **Where.** `results-b.tex:475-476`.
- **Why.** Intro item 5 (`part1:140-141`) correctly calls the rishon coverage argument "a written argument". The Discussion says "the proved inequality (17)", which a reader can take as Lean-proved. The kernel-checked chain (`part2:227-229`) is the generic Eq. (23), not Eq. (17).
- **Old.** `rests on the proved inequality~\eqref{eq:rishon-inner}`
- **New.** `rests on the inequality~\eqref{eq:rishon-inner}, a written argument`

### R10 — An ambiguous reference after the move

- **Where.** `app-details.tex:468-469`.
- **Why.** "at the same couplings" now follows a sentence about $g^2=16$. The values $26.7$ and $20.0$ belong to $g^2=0.15$ and $0.2$ (re-derived: $2\sqrt{\tfrac9{16}g^4+4g^{-4}}=26.67$ and $20.00$).
- **Old.** `is $26.7$ and $20.0$ at the same couplings.`
- **New.** `is $26.7$ and $20.0$ at $g^2=0.15$ and $0.2$.`

### R11 — Figure labels (presentation; already in `a9795f6`)

- **Where.** `figures/tradeoff.pdf`.
- **Why.** The axis reads "T_avg (eps = 1e-6, 20 angle pairs)" and the panels are titled with code ids (`lsh`, `fuzzy_ub`). The paper uses $\bar T$ and "LSH", "fuzzy $U_B$".
- **Fix.** Regenerate the figure with axis label $\bar T$ ($\varepsilon=10^{-6}$, 20 angle pairs) and the paper's panel names, in `scripts/m11_results.py` or a paper-only copy.

## 6. What I verified and found correct (no action)

- **Lost conditions: none.** Every place that states the fuzzy 2/16 result carries $r=0$. Every place that states the rishon limit carries the three-coupling family, and the main statements carry the negative $c_E$. All 8 mentions of the composed fuzzy step say "40 seeded inputs". Bauer–Fike is one-sided in both places.
- **Moved material (`app-details.tex`).** The following match the earlier text, and their arithmetic re-checks:
  - verification numbers, rejection controls and Lean details;
  - search narratives;
  - the fuzzy gap paragraph (exponent 7, ratio $16.003$, strong-coupling $2g^2$ from $\Delta\mathcal K_2=8$);
  - Table XVIII (KS $0.75-\sqrt{0.5625+4}=-1.386$; rishon $0.75-\sqrt{0.5625+32}=-4.956$, $-10.945$, $-1.702$).
- **Condensed Methods.**
  - The new trace-phase clause and fixed-$\varepsilon$ clause are correct: $3\log_2(22/13)=2.28$ $T$ per rotation.
  - The Lean table agrees with App. C.
  - The stop-rule text agrees with Table XIX and the Discussion ("2 to 13 proposer rounds; two closed by decision, one no-gain, two session limit, one exhaustive").
- **Renames: no old symbol is left** in any non-comment line. The new forms are applied in the following places:
  - $\Omega$, $\mathcal H$, $\iota$, $\mathbb K$, $u$: Eq. (12), `compress-other.tex:50`, Eq. (33), `part2:256-265`;
  - $q_\star$ and $\chi$: `compress-ks.tex:42,99`, `compress-other.tex:39`;
  - $\ell,\ell',o,o'$: Eq. (19);
  - $\alpha_2$: `encodings-other.tex:317`, `compress-other.tex:128`, `appendices-a.tex:207`;
  - $\mathcal J^A$: `encodings-other.tex:259`, `compress-other.tex:138`, `app-details.tex:295`;
  - $P(\lambda)$, $P_{\rm B}$: `encodings-ks.tex:97-98`, `appendices-a.tex:138,167`;
  - $U_BU_DU_E$ in every table;
  - $\delta t$: `encodings-other.tex:152`.
- **Headline numbers** re-checked against App. D robust keys: $\bar T=\sum_iT_i/20$ for twelve, spin network, LSH, rishon (both picks), fuzzy $U_B$ (both picks) and fuzzy link.

## 7. What the result means

All three blocking issues of audit 310 are fixed with the exact replacement text. No physics error, overclaim or lost condition was added by the condensation or by the move to the appendices. What remains is notation and wording:

- R2: one leftover clash of the old index type;
- R3 and R4: two new clashes created by the renames ($c_1,c_2$ against the corners, $g_0,g_1,g_2$ against the coupling);
- R6–R10: five wording fixes. R7 is the most important of these, because it calls an amplitude a "weight" in a paper that insists on the difference.

None of these changes a number or a claim.

## 8. Problems and assumptions

- I did not re-check numbers that did not move (tester 452 did that), nor the bibliography (research 402).
- `docs/paper/short.tex` (commit `40e6037`) was not part of this review. If it is meant to be submitted, it needs its own check: it was condensed from `622a152`, so R1–R10 may apply to it too.
- R6, R8 and R11 and parts of R5 were already present in `a9795f6` and were missed by audit 310. I list them here because the revision's new terminology ("verified" against "certified") now makes R6 an internal inconsistency.

**VERDICT: PASS WITH NOTES**
