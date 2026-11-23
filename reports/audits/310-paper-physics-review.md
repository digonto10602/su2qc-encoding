# Audit 310 — Physics and presentation review of the draft paper (docs/paper)

- Date: 2026-11-23
- Git commit: `1086649` (branch `merge-desktop-tracks`). **The paper itself is untracked** (`?? docs/paper/` in `git status`): the reviewed text has no commit yet.
- Reviewed: `docs/paper/main.tex`, `docs/paper/sections/*.tex` (11 files, 3504 lines), compiled `docs/paper/main.pdf` (**32 pages** by `pdfinfo`, not 31), `docs/paper/main.log`.
- Prompt in force: `prompts/009` (final report M11; with `prompts/010` headline rule).
- Related: `reports/audits/305` (consolidation; hand re-derivation of $\tfrac{13}{4g^4}$), `reports/audits/308` (LSH M8; Gauss reliance), `reports/audits/309` (M11; N4, N5, N9, N11 wording), `reports/tests/450` (Report 12 check). Running in parallel and not duplicated here: `reports/tests/452` (every number against its source) and the planner's bibliography check.
- Scope: read-only review of physics, overreach, internal consistency and PRD presentation. No code was run except `grep`, `pdfinfo`, and the LaTeX log. One code read: `src/su2plaq/evaluate/sparse_sim.py:7-41`, to check how the pruning bound adds up.

## 1. What was asked

1. Check every equation and physics statement: the Hamiltonian, Gauss law, truncation, Trotter step and angle conventions, the five constructions, the Clifford+T cost model, the Lean claims, the cross-check, the rishon limit and its $\tfrac{13}{4g^4}$ coefficient, and fuzzy statements A and B.
2. Find overreach.
3. Check internal consistency across the four writers, and the length.
4. Check PRD presentation: how the AI workflow is described, and whether the reproducibility appendix is adequate.

## 2. Actions

- Read all 11 section files in full and rendered pages 3 and 21–23 of the PDF.
- Re-derived by hand the following:
  - closed blocks of KS and rishon (Eq. 6, Sec. III D);
  - spin-network Walsh angles (Eq. 10);
  - LSH flux cap and transcoder truth table (Eqs. 11–13);
  - rishon $\det U$ identity, det gadget, and the $S$ map that sends $H_D\to-H_D$;
  - $\mathcal K_1$ spectrum and flavour relations;
  - fuzzy layer angles;
  - embedding phase $c=i$ for $(A-B)/\sqrt2$;
  - Schrieffer–Wolff coefficient $\tfrac{13}{4g^4}$ and the three predicted values in Table XIII;
  - statement B link levels;
  - negative-control value $2\times10^{-6}$;
  - strong-coupling fuzzy gap $2g^2$;
  - the $-\beta$ rejection value 1.878.
- Checked the stop rule against `docs/METHODS.md` §9, the rishon F1 frame against `docs/report-6-rishon-compression.md:165,217`, the audit verdicts claimed in App. A against `reports/audits/*`, and the 16 overfull boxes in `main.log`.

## 3. Checklist

| # | Item | Status | Where |
|---|---|---|---|
| C1 | KS Hamiltonian, normalisation, $\alpha=g^2\delta t/2$, $\beta=\delta t/g^2$, $\alpha_P=2\beta$, $e^{-3i\alpha/4}$ | OK | `intro-model-methods-part1.tex:229-249,336-355` |
| C2 | Link operator (Eq. 4), CG phase, $[L^a,U]=-T^aU$, $[R^a,U]=UT^a$, Gauss law (Eq. 5) | OK; index clash (N20) | `part1:260-282` |
| C3 | Closed block, $H_B$ multiplicities ($16+96+16+177+16+96+16=433$) | OK | `part1:304-313` |
| C4 | Trotter order ($U_1=U_BU_E$, electric first), $U_2$, local-error slopes | OK | `part1:340-350`, `encodings-ks.tex:256-262`, `encodings-other.tex:147-153` |
| C5 | Spin-network frame, couplings, Walsh angles $(-\tfrac72,-1,3,\tfrac32)\beta$ | OK (all four code classes re-derived) | `encodings-ks.tex:211-239` |
| C6 | LSH flux cap, transcoder (all five site codes), 5 CX + 4 T per site, statement that CX alone cannot give an $X$ | OK | `encodings-ks.tex:311-381` |
| C7 | Rishon: $\det U=2U_{11}U_{22}$, $S$ map, closed levels $\tfrac34g^2\pm(\tfrac9{16}g^4+32g^{-4})^{1/2}$, det gadget, JW locality | OK; frame wording (N12) | `encodings-other.tex:39-189` |
| C8 | Fuzzy: $\mathcal K_1$ spectrum, $\tfrac{g^2}{4}\mathcal K_1=\tfrac38g^2$, $\kappa_2=r\alpha/2$, $U_B=e^{2i\beta\square}$, sector decomposition, $F=Z_3$ | OK; index clash in $\square$ (N20) | `encodings-other.tex:307-424` |
| C9 | Cost model: macro costs, $k$-control Toffoli formula, Ross–Selinger scaling, $\bar T$ standard error | OK; per-rotation $\varepsilon$ caveat (N8) | `part2:118-165` |
| C10 | Evaluator bound (Eq. 24), leak judged as an amplitude, pruning bound | OK; wording "weight" (N9); trace phase (N8) | `part2:38-81`; code `sparse_sim.py:7-10` adds $\sqrt{\text{weight}}$ per gate (triangle inequality), so the bound is rigorous |
| C11 | Lean levels (kernel / native / composition), certificate limits | OK in Sec. IV C; overstated in intro (N6) | `part2:180-255`, `part1:73-77,131-136` |
| C12 | Cross-check: sign transport, cross-verdicts, negative control, triangle inequality | OK | `results-b.tex:207-240` |
| C13 | Bauer–Fike statement | **ISSUE (N1)**: inclusion is one-sided, interpretation is two-sided | `part2:95-102`, `results-b.tex:243-253` |
| C14 | Embedding identities, $c=1,i$ for the rishon link | OK; **ISSUE B3**: the "both models have exactly KS $H_E$" sentence | `results-b.tex:259-289` |
| C15 | Rishon limit: link levels, band, SW order, $\tfrac{13}{4g^4}$, Table XIV | OK (re-derived; predictions 7.107, 2.1957, 0.7443 reproduced from $w_{\rm upper}$); wording (N15) | `results-b.tex:314-385` |
| C16 | Fuzzy A and B (wording of audit 309 N11) | OK in Sec. VI D; **ISSUE B2** in abstract and conclusions (no $r=0$) | `results-b.tex:391-431`, `abstract.tex:24`, `results-b.tex:578` |
| C17 | Overreach in headline places | **ISSUE B1, B2**; notes N2–N5 | abstract, intro, discussion, conclusions |
| C18 | Internal consistency, duplication, notation | ISSUES N10–N24 | §5 |
| C19 | PRD presentation, AI workflow, reproducibility | ISSUES N25–N31 | §5 |
| C20 | Provenance of the quoted numbers | ISSUE N29: the paper is untracked; one number comes from a prototype | §5 |

## 4. BLOCKING issues (fix before the paper leaves the project)

### B1 — The abstract claims full verification that the body denies

- **Where.** `abstract.tex:11-13`: "Every circuit is checked exactly against its target on all physical states (operator-norm tolerance $10^{-10}$); most are also certified with Lean 4."
- **Why it is wrong.** The body says the opposite for the composed fuzzy steps. The general step is "*sampled*, not certified" (`encodings-other.tex:453-459`). The compressed step is "sampled, not certified, exactly as the general one" (`compress-other.tex:343-345`). Both were checked on 40 seeded inputs (`results-a.tex:117-120`, `results-b.tex:536-538`). The rishon Gauss law is checked on 273 sampled states. The intro (item 1, `part1:95-100`) and Sec. VII state the scope correctly, so the abstract contradicts the paper.
- **Fix (replacement text):**
  > "Every unit circuit is checked exactly against its target on all physical states (operator-norm tolerance $10^{-10}$); the composed fuzzy step is certified layer by layer and checked as a whole on 40 seeded inputs. Most circuits also carry exact Lean 4 certificates."

### B2 — Abstract and conclusions state the fuzzy and rishon relations without their conditions

- **Where.** `abstract.tex:22-25` and `results-b.tex:577-580`.
- **The fuzzy statement.** "only 2 of 16 fuzzy flavor sectors reproduce the Kogut–Susskind closed sector" has no "$r=0$".
  - Flavour sectors exist only at $r=0$: $\mathcal K_2$ anticommutes with $F$ (`encodings-other.tex:335-336`).
  - The circuits simulate $r=1$, where flavour is not conserved and there are no 16 sectors.
  - The intro (`part1:126`) and Sec. VI D both say "$r=0$". The abstract and conclusions do not.
- **The rishon statement.** "the quantum link model reaches the Kogut–Susskind spectrum in a large-determinant limit" has no qualifier. The limit needs the three-coupling family with $c_E=\tfrac{g^2}2-\tfrac{8L}3<0$ once $L>\tfrac3{16}g^2$ (`results-b.tex:379-381`). It is not a limit of the model as simulated.
- **Fix, abstract (from "the quantum link model reaches" on):**
  > "in a three-coupling family the quantum link model reaches the Kogut–Susskind spectrum in a large-determinant limit (with a negative electric coupling), with level shifts $-13\,w_k/(4g^4L)$, confirmed to within $0.3\%$; with only the first fuzzy kinetic term ($r=0$), 2 of the 16 flavor sectors reproduce the Kogut–Susskind closed sector; and no limit exists in the fuzzy kinetic family $a\mathcal K_1+b\mathcal K_2$."
- **Fix, conclusions (`results-b.tex:577-579`):**
  > "In a three-coupling family the quantum link model reaches Kogut–Susskind in a large-determinant limit with level shifts $-13w_k/(4g^4L)$. With only the $\mathcal K_1$ term ($r=0$), 2 of the 16 fuzzy flavor sectors reproduce the Kogut–Susskind closed block."

### B3 — "Both models therefore have exactly the KS $H_E$ and $H_B$" is false for the models as defined

- **Where.** `results-b.tex:273-274`.
- **What is true.** The identities of Eq. (33) hold for the *operators* $H_E^{\rm link}=\tfrac12(L^2+R^2)$ and $\tfrac12\mathcal K_1$.
- **The fuzzy model at $r=1$.** Its electric term also contains $\mathcal K_2$. On the $\tfrac12\mathbb 1$ copy, $\mathcal K_2=8j(j+1)-4$ (the paper's own statement B, `results-b.tex:416`). The projected electric part is therefore
  $$\tfrac{g^2}{4}(\mathcal K_1+\mathcal K_2)\big|_{\rm embedded}=\tfrac{5g^2}{2}\,j(j+1)-g^2 ,$$
  i.e. five times the KS electric coupling. On the $\tfrac12\Gamma_5$ copy it is $g^2-\tfrac{g^2}{2}j(j+1)$: a negative electric coupling.
- **The rishon model.** With $\lambda_D\neq0$, $H_D$ adds $2\lambda_D(1-n_Q)$ per link, an affine function of the Casimir.
- **Consequence.** A reader would conclude that the fuzzy model studied ($r=1$) restricted to the 433 embedded states *is* KS. It is not, and Sec. VI D exists to say exactly that.
- **Fix (replacement text):**
  > "Restricted to the 433 embedded states, the operators $H_E^{\rm link}$ and $H_B$ of both models therefore equal the KS $H_E$ and $H_B$. The full model Hamiltonians do not reduce to KS: the rishon det term adds $2\lambda_D$ per singlet link, and the fuzzy $\mathcal K_2$ term adds $8j(j+1)-4$ on the $\tfrac12\mathbb 1$ copy and $4-8j(j+1)$ on the $\tfrac12\Gamma_5$ copy (Sec. VI D)."

## 5. NON-BLOCKING notes

### Physics and mathematics

- **N1 — Bauer–Fike is one-sided** (`part2:95-102`, `results-b.tex:243-253`).
  - Bauer–Fike for normal $B=e^{i\varphi}V$ gives: every eigenvalue $\mu$ of $A$ lies within $\|A-B\|_2$ of *some* eigenvalue of $B$. The inequality as written is correct.
  - "certifies the eigenphases of the step" and "the eigenphases of every verified step circuit therefore agree with those of …" read as a two-sided match with multiplicities. Bauer–Fike does not give that.
  - The two-sided statement does hold here, for a different reason. $A=\Psi^\dagger U\Psi$ satisfies $A^\dagger A=\mathbb 1-X^\dagger X-S^\dagger S$, so $A$ is unitary up to the leak. For two unitaries the optimal matching distance of the spectra is at most $\|A-B\|_2$ (Bhatia, Davis and McIntosh, Linear Algebra Appl. 52/53, 45 (1983); the planner should confirm the reference).
  - Replacement:
    > "…every eigenvalue $\mu$ of $A$ satisfies $\min_\lambda|\mu-\lambda|\le\|A-e^{i\varphi}V\|_2$. Since the leaked amplitude is zero to rounding, $A$ is unitary to rounding, and for two unitary matrices the eigenvalues can be matched one to one, with multiplicity, within the same distance [Bhatia–Davis–McIntosh]. A passing verdict therefore fixes the eigenphases of the step to within $\delta_{\rm tot}$, up to one common phase."
  - Also unify the notation: $\delta_{\rm tot}$ (Eq. 24) against $\epsilon_{\rm tot}$ (Eq. 32).
- **N2 — "this is why no KS limit exists"** (`results-b.tex:448-450`). The no-limit result follows from the link levels (statement B). The weak-coupling gap is a separate property. Replace with "This is consistent with the absence of a KS limit inside the family."
- **N3 — Credit for the gap exponent** (`results-b.tex:433-446`). `docs/METHODS.md` §13.4(b) records that the slope 7 and the fourth-order dependence on $\mathcal K_2$ are stated in arXiv:2308.05253 (Sec. IV B, Fig. 3). The paper credits the reference only for the twofold degeneracy. Add "in agreement with the slope of 7 and the fourth-order dependence reported in Ref. [2308.05253]", so that the reproduction is not read as a new result.
- **N4 — Novelty claim for the link embedding** (`results-b.tex:199-201`, `part1:129`). Ref. hep-th/9704106 already gives the content of the six-state two-rishon SU(2) link: two singlets and one $(\tfrac12,\tfrac12)$ quartet. What is new in this work is the explicit isometry with the exact operator identities and the leak values. Suggested: "…the explicit isometric embedding of the KS link (with its exact identities and leaks), the rishon limit, and statements A and B…; we found none of these derivations in the literature we searched". The planner should check related truncation and rishon literature before submission.
- **N5 — Overreach on "encoding fixes the cost" and "cheapest encoding"** (`results-b.tex:488-492,571`; `part1:105-106`).
  - The evidence is the best circuit found by one search per encoding, with no proven optimum.
  - Replace "Within block A the encoding fixes the cost, before and after compression" with "Within block A the ranking of the encodings was the same before and after compression".
  - Replace "the spin-network encoding is the cheapest Kogut–Susskind encoding both before and after compression" with "the cheapest Kogut–Susskind circuits we found, before and after compression, are in the spin-network encoding".
- **N6 — Lean scope in the intro** (`part1:76-77,131-136`).
  - "certificates that hold for all values of the Trotter angles" omits two limits that Sec. IV C (`part2:247-255`) states: "of the angle-linear gate family read off at the nominal angles", and "relative to exact target data generated in Python and pinned by hash".
  - Item 5 also does not say that these certificates are *native* (compiled code, trust root includes the compiler).
  - For the rishon they hold on the 1296 inner codes. Coverage of the physical states then follows from Eq. (19), a written argument.
  - Suggested item 5:
    > "Native Lean 4 certificates (checked by compiled Lean code) establish, relative to exact target data generated in Python and pinned by hash, the exact action of… for all angles of the angle-linear gate family read off at the nominal angles…".
- **N7 — Rishon three-layer composition** (`compress-other.tex:181-184`). The written argument also needs $[U_D,U_E]=0$ to identify $[U_BU_E]U_D$ with $U_BU_DU_E$ (Eq. 18). Line 167 states this, but the Lean status sentence should cite it: "the composite follows by linearity and by $[H_D,H_E]=0$ (both written arguments)".
- **N8 — Two caveats on the synthesis budget** (`part2:61-66,145-146`).
  - (a) The triangle bound $N_{\rm rot}\varepsilon$ holds for the best global phase. The evaluator uses $\varphi=\arg\mathrm{tr}(V^\dagger A)$, which can add up to about $\|E\|_2$ more. Worst case is about $2N_{\rm rot}\varepsilon$, which would only cause false rejections (none occurred: 0.017–0.36 of budget used). One clause suffices.
  - (b) A fixed $\varepsilon$ per rotation gives circuits with 13, 17 and 22 rotations different total accuracies. At a fixed total budget each rotation needs about $3\log_2(N_{\rm rot})$ more $T$, i.e. about 2–3 $T$ per rotation between the KS headlines. State this once in Sec. IV B so that the $T$ comparisons in Sec. V I are read correctly.
- **N9 — Pruning wording** (`part2:71-72`). "tallies the dropped $L^2$ weight $d_c$" suggests a squared norm. The code (`sparse_sim.py:7-10`) adds the *norm* of the dropped amplitudes at every gate, by the triangle inequality. Replace with "adds, by the triangle inequality, the $L^2$ norm of the amplitudes dropped at every gate to a per-column bound $d_c$". Also replace "certified rounding bound" (`compress-other.tex:38`) with "certified pruning bound".
- **N10 — "Every error below lies under the pass tolerance by at least three orders of magnitude"** (`results-a.tex:26-27`). This is false for the rishon general rows: $4.1\times10^{-13}$ and $5.0\times10^{-13}$ are a factor 200–240 below $10^{-10}$. Replace with "by a factor of at least 200".
- **N11 — Rishon F1 frame** (`compress-other.tex:88-95`). The text says the CX/Toffoli frame maps *every* bright pair to two codes. The closed pair ($\kappa=4\sqrt2$) consists of superpositions of codes, so a permutation frame cannot do that. Report 6 says the closed pair "needs its own 16-CX gadget" (`docs/report-6-rishon-compression.md:217`). Add "(the closed pair, whose members are superpositions of codes, is handled by a separate 16-CX gadget)".
- **N12 — "could save at most 8 CX"** (`compress-other.tex:169-171`). This is an unproven bound; merging could also restructure the gadget. Write "merging it with $U_E$ was not tried".
- **N13 — Uniqueness claims in a restricted model.**
  - "The rotation count, 10, is fixed by the Hamiltonian" (`compress-other.tex:229-231`) and "$U_E$ needs four rotations in this register" (`compress-ks.tex:332-335`) hold for CX+$R_z$ phase-polynomial circuits on the data qubits.
  - Add "in a CX+$R_z$ phase-polynomial circuit" to both.
- **N14 — The "minimum" of two det-gadget rotations** (`encodings-other.tex:181-183`) is correct for a fixed gate skeleton whose angles depend on $\eta$. The argument: $U(\eta)U(\eta')^\dagger$ with one rotation would have two distinct eigenphases, but $e^{-2i(\eta-\eta')X_{AB}}$ has three. State the assumption "for a fixed skeleton".
- **N15 — "to all digits shown"** (`results-b.tex:349-351`). Table XIII shows $L\cdot{\rm dev}=7.0947$ against Pred. $7.1067$. These differ. The sentence means the 17-dimensional closed-sector deviation at the same $L$. Replace with "equals the deviation computed in the 17-dimensional closed sector alone at the same $L$, to all digits shown".
- **N16 — Undefined distance** (`results-b.tex:286-287,462`). "operator-norm distance 1.990 from the KS step" compares unitaries on different spaces. Define it, for example $\|P\,U^{\rm rishon}P-V^{\otimes12}U^{\KS}V^{\otimes12\dagger}\|_2$ on the embedded subspace, or whatever `ks_projection.json` computes.
- **N17 — "Closed sector" means two things** (`results-b.tex:394-397` against Table XIV caption, `results-b.tex:469-471`). In statement A the 16 per-pattern cyclic spaces have dimensions 2, 4 and 3 (48 states in total). Table XIV gives "fuzzy 9 ($r=0$) or 12 ($r=1$)", which must be the cyclic space from $\bigotimes\tfrac12\mathbb 1$. Define this in the caption. Also replace "an earlier observation" (`results-b.tex:406`), which refers to Report 9 and not to the paper, with "the fact that…".
- **N18 — The rishon outer rows are described as 8 links but the counts are for 12** (`encodings-other.tex:185-189`). "The electric and det terms of the 8 outer links … (24 CX and 12 rotations for the electric row over all 12 links, 96 CX and 24 rotations for the det row)". $96=12\times8$ and $24=12\times2$, so both rows cover 12 links. Table X also mixes units: twelve has 8 outer phases, spin network and LSH have "12-link" rows, rishon has 12-link rows. State one convention: either outer links only, or all 12 links with the inner part flagged.
- **N19 — Rejection controls quoted differently** (`encodings-ks.tex:248-250,389-390`).
  - "Swapped Trotter order" and "the reversed product $U_EU_B$" are listed as two different controls. Name the first precisely (it appears to be the second-order target).
  - Spin network quotes the minimum over three angle pairs ($\ge0.888$, which equals $2\sin(2\cdot0.23)$ at $(0.91,0.23)$). LSH quotes the nominal pair (1.878, which equals $2\sin(1.22)$). These are the same physics. Quote both at the nominal pair.

### Internal consistency, notation, structure

- **N20 — Notation clashes:**
  - The index $a$ is both the colour index and the adjoint index in one formula: "$[L^a,U_{ab}]=-(T^aU)_{ab}$" (`part1:269`). Use $[L^c,U_{ab}]=-(T^cU)_{ab}$.
  - In $\square=\sum_{abcd}\mathcal U_{ab}(b)\,\mathcal U_{bc}(r)\cdots$ (`encodings-other.tex:344`), $b$ is both a colour index and the bottom link. Use $\sum_{ijkm}\mathcal U_{ij}(b)\,\mathcal U_{jk}(r)\,\mathcal U_{mk}(t)^\dagger\,\mathcal U_{im}(l)^\dagger$.
  - $\mathcal T$ is both the LSH transcoder and the fuzzy generators $\mathcal T^A_{L,R}$.
  - $W$ is the plaquette loop (rishon, Sec. VI), the phase walk $\mathcal W$ (Eq. 13), the controlled-Hadamard product (`compress-other.tex:101`) and the Clifford+$T$ word (App. B).
  - $V$ is both the target and the isometry (Sec. VI A and B are adjacent).
  - $K$ is the $47\times47$ matrix and also the field $\mathbb Q(i,\sqrt2,\sqrt3)$.
  - $\kappa$ is the bright coupling, $\kappa_p$, $\kappa_2$, and the Lean unit $\kappa$.
  - $F$ is the flavour, the flag, the pivot qubit, and the families F1–F5.
  - The phase gate is written $p(\lambda)$ in Sec. III and $P(\lambda)$ in App. B.
  - The time step is $\delta t$ in Sec. II and $dt$ in Sec. III D.
  - $a,b$ are the coefficients of $a\mathcal K_1+b\mathcal K_2$ while $b$ is also a link.
  - $\delta_{\rm tot}$ against $\epsilon_{\rm tot}$ (N1).
  - $\alpha_E$ is undefined (`appendices-a.tex:124-127`); define $\alpha_E=\alpha/2$.
  - $U_D(\eta)$ is never written as $e^{-i\eta H_D}$; add it at `encodings-other.tex:143`.
  - The layer-order label is "$U_BU_DU_E$" (Eq. 18, Table III) but "$U_BU_EU_D$" (Tables V, IX, X). Use one label and cite $[U_D,U_E]=0$ once.
  - The out-site leg labels $\ell_{2v}(0)$, $\ell_{v1}(0)$ (`compress-ks.tex:292-296`) are never defined.
  - Bit strings are written MSB-first for twelve (`encodings-ks.tex:87`) but in mode order for rishon ($A=1100$, `encodings-other.tex:107`).
- **N21 — "Certified" means three things.** Lean (native), the evaluator ("these are certified", `encodings-other.tex:453`), and Clifford+T rows "not certified" (`encodings-other.tex:257`). Use "verified" for the evaluator and "Lean-certified" for Lean. Table V labels the spin network "certified$^a$ (compiled checker)" but twelve and LSH "native-certified", which is the same level by the definition in `part2:184-186`. Use "native-certified" for all three, and add "($U_B$ also kernel-checked)" for the spin network. Footnote $c$ of Table IX, "Checker run at three angle pairs", is unclear.
- **N22 — The stop rule is stated three different ways.**
  - Methods (`part2:316-322`): "8 rounds (6 for the first encoding), three rounds without a better key, or 20 sessions".
  - App. C Table XV caption (`app-loopstats.tex:20-21`): "three rounds without a better *robust* key and 20 sessions", with no round cap.
  - Fuzzy $U_B$ ran 13 rounds with about 40 sessions, past both the 8-round and the 20-session caps. Methods presents it as "closed by decision once they had stopped improving", which hides that it was resumed past the caps (`compress-other.tex:359-363` says "later resumed").
  - Suggested Methods sentence:
    > "The fuzzy plaquette loop was resumed after its first three rounds and run past the round and session caps; it and the twelve-qubit loop were closed by decision."
  - Also replace `\ref{sec:compress}` at `part2:322` with `\ref{sec:compress-fuzzy}`.
- **N23 — Methods says Lean certificates were made for "the final best of each loop"** (`part2:332-335`). No fuzzy loop has one. Add "(twelve-qubit, spin-network, LSH and rishon loops)". Item 5 of the intro, in contrast, is correct.
- **N24 — Structure.**
  - (a) Sec. III (encodings) comes before Sec. IV (methods) but cites Eqs. (24) and (25) and the Lean levels forward many times. Put Methods (evaluator, cost, Lean) before the encodings, or move the per-encoding "Verification" and "Lean status" paragraphs after Methods.
  - (b) The compression subsections V C–V G have the same titles as III A–III E ("Twelve-qubit encoding"…). Retitle them "Compression of the twelve-qubit circuit", and so on, or make them subsubsections of V B.
  - (c) The subsection $\ref{sec:tradeoff}$ prints as "Section V I" (`results-b.tex:111`; PDF p. 22), which reads as Section VI. Rename, or reference it as "Sec. V I (CX first against $T$ first)".
  - (d) The abstract and intro use "block" both for the model groups A, B, C and for "built block by block" (`results-a.tex:114-115`, `results-b.tex:113-114`). Write "pair by pair (rishon) and sector by sector (fuzzy)".
  - (e) The fuzzy general $U_B$ *did* exploit structure (parity sectors with Clifford sector unitaries). "without exploiting further structure" (`results-a.tex:114`) is too strong. Write "without exploiting structure shared between pairs or sectors".
- **N25 — Duplicated material, merge into one place each:**
  - (i) round-by-round tables appear twice: Tables VI, VII and VIII duplicate App. C Table XVI column by column;
  - (ii) the general-circuit counts appear three times: Sec. III "Gate counts" paragraphs, Tables II–IV, and Table V;
  - (iii) the Clifford-offset identity is stated inline in Sec. IV E (`part2:376`) and again as Eq. (31);
  - (iv) the warning that the fuzzy $\bar T$ is a sum of per-unit means appears four times (Table V fn. c, `compress-other.tex:338-341`, `results-b.tex:67-71`, `results-b.tex:520-521`);
  - (v) the LSH Gauss-law reliance appears three times;
  - (vi) "different models, not efficiency comparisons" appears about nine times (abstract, intro twice, Secs. II, III, V A, V H, VI E, VII, VIII);
  - (vii) the stop reasons appear five times (Sec. IV D, V B, each V subsection, App. C, Sec. VII);
  - (viii) the rishon inner-code verification appears four times.

### Length (32 pages): what to cut or move

Estimated saving 7–9 pages:

1. Delete Tables VI, VII and VIII (per-round keys) from the main text; App. C Table XVI has all of them. About 1 page.
2. Move Table II ($T$ at four $\varepsilon$) and the rishon and fuzzy per-layer tables (Tables III and IV) to an appendix. Keep Table V as the only general-circuit table. About 1 page.
3. Replace the per-encoding "Verification" paragraphs (negative controls, Aer cross-checks, synthesis budgets) with one appendix table (circuit; error at three pairs; leak; Gauss; second engine; mutants; synthesized error/budget). About 2 pages.
4. Replace the scattered "Lean status" paragraphs with one table in Sec. IV C (rows: encoding × {counts, structure, general step, headline}; entries: kernel / native / composition / none). About 1 page.
5. Shorten the round-by-round search narratives (twelve "Search", LSH rounds 1–6, rishon "Seeds, the prune cap and the replay", the fuzzy Clifford-offset paragraph) to the discovery that mattered, and move the process detail to App. C. About 1.5 pages.
6. Move "The fuzzy gap on one plaquette" (VI D, last part) and Table XIV ("values are not expected to agree") to an appendix or drop them. Neither supports a headline claim. About 0.7 page.
7. Cut Sec. VII to the limits not already stated in the results. About 0.5 page.

### PRD presentation, AI workflow, reproducibility

- **N26 — Overflowing tables and equations.** `main.log` has 16 overfull boxes. Text is visibly cut at the page edge in Table X (last column: "(outer par", "compressed: 8 × 1") and Table XI (Pareto column: "(72, 87"), PDF p. 23. Table IX, Table XV (loops), Eq. (5) (Gauss law, 101 pt, clipped "c"), Eq. (7), Eqs. (14), (15), (17), (18), (21), (22) and Eq. (33) also overflow. Use `p{}` columns or split columns, and `\begin{split}` for equations.
- **N27 — Workflow terms used without definition:**
  - "the coordinator's judgement" (`results-a.tex:145`, `results-b.tex:499`, `app-loopstats.tex:27`). "Coordinator" is not among the roles listed in App. A (`appendices-a.tex:71-74`).
  - "the physics audit" (`compress-ks.tex:68,347`) and "testers" (more than 10 times).
  - "locked" ("20 locked angle pairs", "locked bound of 0.5", "locked Aer check", "locked test"; `results-a.tex:17`, `results-b.tex:401`, `compress-ks.tex:342`, `part2:250`).
  - Fix:
    - define all roles once in App. A, including the coordinating session;
    - at first use in the main text write "an independent verification session (App. A)";
    - replace "coordinator's judgement" with "our decision, approved by the author";
    - replace "locked" with "pre-registered" and define it once: acceptance thresholds fixed before the computation and pinned by hash.
  - The quoted acceptance tolerances ("tolerance $7\pm0.06$", "$16\pm0.32$", "acceptance window") then read correctly as pre-registered thresholds.
- **N28 — AI disclosure.** The Acknowledgments and App. A disclose LLM use for the search, code, tests and audits. They do not say that the manuscript text was drafted by LLM writer sessions (the W1–W4 headers in the sources). Before submission, add one sentence on AI-assisted drafting that follows current APS policy; the author should check that policy. The phrasing "Claude Code, with the Claude Opus 5.5 model" (`part2:270`) is appropriate.
- **N29 — Provenance and reproducibility** (`appendices-a.tex:10-31`):
  - (a) No public repository URL or archive DOI is given; the coordinator placeholder is still in the source. PRD readers cannot reproduce without one.
  - (b) The paper source is untracked at `1086649`. Commit it so that every number in it traces to one commit.
  - (c) The paper quotes result files from several commits (`328e071`, `072cdfe`, `086c0fd`, `cd468e2`, the dirty `8e71c38`, `941e2f0`), but App. A names only `328e071`. Add a short table "result file → commit" or regenerate all of them at one tag.
  - (d) The $T$-first fuzzy step (137 CX, $\bar T=3035.2$; `compress-other.tex:349-350`, `results-b.tex:182-183`) comes from "reports/research/007 §3 prototype (not a committed result file)" (src comment `compress-other.tex:352`). This breaks the rule that every number leaving the project traces to a commit, command and parameters. Produce a result JSON or drop the number. Tester 452 should confirm.
  - (e) State that the LLM search itself cannot be replayed (sampling, model version), while every archived program, verdict and brief can be (name `compress/briefs`).
  - (f) Ship an environment lock file (conda export).
- **N30 — "tolerances were never loosened to make a test pass"** (`appendices-a.tex:81-82`). Three verification rules were changed with the author's approval:
  - the rishon prune cap $10^{-12}\to10^{-11}$, after exact seeds were rejected;
  - M6-S3 now accepts `eval_budget` (prompts/205);
  - M8-G2 was amended because the LSH headline failed the old form (prompts/402).
  The body reports the prune cap honestly (`compress-other.tex:36-51`). Replacement:
  > "the error tolerance $10^{-10}$ was never changed; three verification rules were amended with the author's approval and are reported where they apply (the rishon pruning cap, an evaluator time-out rule, and the outer-qubit check of the LSH headline)".
  The statement that all audits returned "pass with notes" is correct: I checked `reports/audits/001`–`309`.
- **N31 — Misplaced src comments** in `app-loopstats.tex:85,91,96,100`. Each one names the source of the *previous* paragraph: for example, the spin-network robust keys are attributed to the LSH report. They are invisible in the PDF but break traceability; shift each comment down one paragraph.
- **N32 — Intro (iv) and "the same rules"** (`part1:64-66,82-83`). The effort was not comparable: 2 to 13 rounds per loop, about 17 to 40 sessions, and different stop reasons. Replace "The search runs for the five encodings under the same rules" with "The search runs for the five encodings with the same evaluator, cost key and validity rule; how long each search ran differed and is reported in App. C". The intro also motivates $T$ as the dominant fault-tolerant cost (`part1:19-23`) while the search ranks CX first. Add half a sentence of reason, or point to Sec. V I.

## 6. What I verified and found correct (no action)

- **Closed blocks.** KS $\bigl[\begin{smallmatrix}0&-2/g^2\\-2/g^2&3g^2/2\end{smallmatrix}\bigr]$; lowest levels $-3.6425,-1.3860,-0.3028$. Rishon $\tfrac34g^2\pm(\tfrac9{16}g^4+32g^{-4})^{1/2}$ from $\langle\ell|W|{\rm vac}_A\rangle=4$, giving a $\sqrt2\cdot4/g^2$ coupling to the symmetric vacuum.
- **Spin-network walk.** $\theta=0,2,-4,-1$ (times $\beta$) on the dark, ordinary, vacuum and alternating classes.
- **LSH.** The cap allows exactly $\{000,001,010,100,110\}$ with leg 3 virtual. The transcoder gives $y'=[J_c=1]$ on all five codes.
- **Rishon.**
  - $U_{12}U_{21}=-U_{11}U_{22}$, hence $\det U=2U_{11}U_{22}$.
  - $S\det US^\dagger=-\det U$ and $S\,\mathrm{Tr}U_PS^\dagger=\mathrm{Tr}U_P$ (phases $i\cdot i\cdot(-i)\cdot(-i)=1$).
  - The det gadget is exact on valid codes: $Z_{L_2}=+1$ on the framed $A,B$; $-1$ on all framed quartet codes.
  - The JW Gauss generators reproduce the KS commutator signs.
- **Fuzzy.**
  - $\mathcal K_1\in\{0^{(2)},\tfrac32^{(8)},2^{(6)}\}$, from $XX-YY+ZZ\in\{3,-1^{(3)}\}$.
  - $\tfrac{g^2}4\mathcal K_1=\tfrac38g^2$ on flux.
  - $\kappa_2=r\alpha/2$; $U_B=e^{2i\beta\square}$; the sector circuit identity $C_p^\dagger\square_pC_p=X_f\otimes\Sigma_p$.
  - $F=Z_3$ anticommutes with every $\mathcal K_2$ string.
- **Embedding.** $c=i$ is forced for $s=(A-B)/\sqrt2$, because $c^2=-1$ from the two matrix elements.
- **$\tfrac{13}{4g^4}$.** $H_B|\ell\rangle=-4(|{\rm vac}_A\rangle+|{\rm vac}_B\rangle)$. Its projection on $\{P_\pm\}^{\otimes4}$ has amplitude $\pm2$ on the 8 patterns with $x_1+x_2\equiv x_3+x_4$: one in the band (giving the KS $-2/g^2$), six at $8L$, one at $16L$. This gives $(2c_B)^2(\tfrac68+\tfrac1{16})=\tfrac{13}{4g^4}$. The predictions $13w_{\rm upper}/(4g^4)=7.107,2.1957,0.7443$ follow from $w=1/(1+4g^{-4}/\lambda_+^2)$.
- **Statement B.** The levels $\{0,\tfrac32^{\times4},(2+\tfrac43b)^{\times6},(\tfrac32+4b)^{\times4},8b\}$ are correct. The no-limit argument is complete at link level: the gaps to the $\Gamma_5$ flux copy and to the spin-1 states need $b\to-\infty$, the $\Gamma_5$ singlet needs $b\to+\infty$. Optionally replace the scan sentence by this three-line argument.
- **Negative control.** $2\sin(\|H_B\|\delta/2)=2\times10^{-6}$, with trace phase 0 because $\mathrm{tr}\,H_B=0$.
- **Fuzzy strong-coupling gap.** $2g^2$, from the $\tfrac12\mathbb1\to\tfrac12\Gamma_5$ singlet flip ($\Delta(\mathcal K_1+\mathcal K_2)=8$).
- **Cross-verdict logic.** The triangle-inequality remark (audit 309 N5) is present. The Gauss-reliance sentence (audit 309 N4) is present. The statement-B wording follows audit 309 N11.
- **Overreach handled well.** The paper never claims optimality, says "search results, not proofs" for every floor, keeps blocks apart in every table, states one plaquette at $j_{\max}=\tfrac12$ in the title, and hedges the novelty claims ("in the literature we searched").

## 7. Problems and assumptions

- I did not recompute numbers from result files (tester 452 does) or check references (planner). A number I re-derived by hand is marked as such above.
- The Bhatia–Davis–McIntosh reference in N1 is from memory. The planner should verify it before it goes in the paper.
- B3 assumes the reader takes "both models" to mean the model Hamiltonians as simulated ($r=1$, $\lambda_D=0.43$). If the authors intend the link operators only, B3 becomes wording, but the same replacement fixes it.
- Page count: `pdfinfo` gives 32 pages for the current `main.pdf`, not 31.
