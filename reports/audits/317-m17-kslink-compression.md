# Audit 317 — M17 KS-link compression at $j_{\max}=1$ (`su2plaq.j1.kswrap`)

- Date: 2026-12-04
- Auditor: auditor agent (Opus 5.5, high)
- Git commit audited: `b16ffae` (HEAD); diff range `milestone-15` (`63544be`) .. `b16ffae`
- Plan in force: `prompts/505-jmax1-m17-kslink-compression.md`; methods `docs/METHODS.md` §14.12, §14.14; design `reports/research/406`
- Related reports: tests 476, 477, 478, 479 (full gate PASS, 647/647); audits 315 (M16, N1 Gauss wording), 316 (M15 wrap rule), 313 N4 (dirty round files)
- Verdict: **PASS WITH NOTES** (no blocking issue)

## 1. What was asked

Gate step 2 for M17: look for physics or numerical errors that pass the tests. The caller listed six points: (1) is the
composition verdict a true upper bound on the error of the whole step; (2) does the headline obey the wrap rule, and does
the verdict catch a phase that depends on a link spin; (3) is the direct check independent and is its norm estimate honest;
(4) is the Gauss factor 4 justified; (5) robust key, angle rule, stop rule, headline choice, provenance, reductions;
(6) is the higher $\bar T$ of the headline compared with the seed reported honestly.

Jargon, once (labels marked "project label" are this project's own names, not standard terms):
*core* (project label) = the fixed spin-network step circuit pinned from M13 (812 CX);
*wrap* (project label) = a circuit pre · core · post on the 24 KS-link data qubits;
*composition verdict* (project label) = the certificate of METHODS §14.14(c);
*direct method* = simulating the whole circuit on every input code;
*Schur test* = the bound $\|E\|_2\le\sqrt{\|E\|_1\|E\|_\infty}$;
*pruning bound* = the simulator's certified bound on the amplitude it threw away;
*ARPACK / svds* = iterative sparse solver for the largest singular value;
*mutant* = a deliberately broken copy of a circuit, used to check that the verdict rejects it.

## 2. Actions

1. Read `notes/STATUS.md`, prompts/505, METHODS §14.6, §14.12, §14.13, §14.14, tester reports 478 and 479; oriented with
   `graphify query` / `graphify explain evaluate_j1`.
2. Read `src/su2plaq/j1/kswrap/compose.py` (whole), `core.py`, the verdict path of `evaluate.py`, `robust.py`, the
   headline / stop part of `loop.py`, `src/su2plaq/j1/evaluate.py` (the core verdict), the pruning bound of
   `evaluate/sparse_sim.py`, the Gauss residual definition `exact/physical.py:200-219`, `scripts/m17_direct_check.py`,
   the `Reference`/`frame_matrix`/`lift` code of `scripts/m16_direct_check.py`, locked tests
   `tests/acceptance/m17/test_j1_kswrap_compose.py` and `test_j1_kswrap_gate.py` (G3, G5), and the headline program
   `compress/programs/kslink_j1/F1-transcoder/004-split-3x3-mux-parallel-walk-cg92.py`.
3. Re-derived the composition bound term by term (Section 4, item 1).
4. Ran my own mutants of the **headline** on the composition path (script in Appendix A; command
   `tools/run-capped python <scratchpad>/mutants.py`, about 10 s and 1.5 GiB per verdict).
5. Counted constant and Clifford-angle parameters of the headline (Appendix A, second script).
6. Checked `results/j1/kslink/compressed.json`, `compressed_direct_check.json`, `results/compress/kslink_j1/robust.json`,
   `stop.json` and the round files.

## 3. Checklist

| Item | Status | Where |
|---|---|---|
| Equations in code = METHODS §14.14(c) term by term (block = min(Frobenius, Schur), leaks, core error once, pruning in quadrature, phase product) | OK | `compose.py:234-256`, `:214-221`, `:309-388` |
| Composition bound is a true upper bound of $\|UP-e^{i(\varphi+\varphi_c)}{\rm Tgt}\|_2$ | OK (to first order; second-order terms $\sim10^{-24}$, note N1) | `compose.py:338-388` |
| Core error $\varepsilon_c$ covers all 650 labels with one phase (not only admissible sub-blocks) | OK: `inner_span` takes the 2-norm of the full $650\times650$ block plus leak plus pruning | `j1/evaluate.py:98-131` |
| Time-evolution sign / ordering | OK: target $V=U_B(\beta)U_E(\alpha)$ from `inner_target`; negative controls at $-\beta$ (M17-V1, G3) | `test_j1_kswrap_compose.py:96-98`, `test_j1_kswrap_gate.py:172` |
| Basis / index conventions (wire maps `_bits`/`_place`, `SN_WIRE`, frame rows (label, $\kappa$)) | OK; confirmed by mutants on the headline and by the direct check | `compose.py:45-62`, `:178-191`, `:343-359` |
| Wrap rule (Schur's lemma, §14.14(e)) vs the headline | OK: after pre, the non-core wires hold exactly 625 patterns (the $\kappa$ register; `n_rest` = 625), no link-spin garbage; post = gate-for-gate inverse of pre | `compressed.json` `verification.extra.n_rest`; program lines 142-175 |
| Verdict catches link-spin-dependent phase on the composition path | OK: locked mutants (M17-V3) and my headline mutants (Appendix A) | `test_j1_kswrap_compose.py:121-161` |
| Truncation | N/A ($j_{\max}=1$ fixed by plan; no new cut-off) | — |
| Normalisation / phase | OK: fitted phase $-1$ in both the composition verdict and the direct check; $\|{\rm Tgt}\|_2=1$ | `compressed.json`, `compressed_direct_check.json` |
| Precision | OK: complex128 / float64 everywhere | `compose.py`, `m17_direct_check.py` |
| Randomness | OK: svds seed 20261204, angle set 20261107, generality 20261110, trial 0 recorded; robust.json lacks transpiler / gridsynth seeds (tester 477 N1, known) | provenance blocks |
| Gauss factor 4 | OK (note N6 on wording) | `compose.py:38`, `exact/physical.py:200-219` |
| Direct check independent and honest | OK with a caveat on what is shared (note N4) | `scripts/m17_direct_check.py:200-243` |
| Tests exercise production code | OK: tests call `compose.evaluate_wrap`, `evaluate.evaluate_program`, `build_circuits`; G3 uses an engine and reference that share no code with the project | `test_j1_kswrap_gate.py:148-173` |
| No hard-coded answers | OK: general counts read from `results/j1/kslink/step.json`; only constant `BASIS_CHANGE_CX = 972` (recounted by locked M17-E1) | `scripts/m17_results.py:176-203`, `loop.py:40` |
| Robust key, angle rule, stop rule, headline choice | OK | `robust.py:13-36`, `loop.py:295-441`, `robust.json`, `stop.json` |
| Provenance | OK for final records (clean `ba5e0a0`, direct check clean `929227f`); round files 1-4 are `git_dirty: true` (note N5) | `results/compress/kslink_j1/round-00[1-4].json` |
| $\bar T$ above the seed reported honestly | Recorded in `compressed.json` and STATUS, not yet in METHODS or a report (note N2) | `compressed.json` `seed.t_mean` |

## 4. Findings on the six focus points

### 4.1 Is the composition verdict a true upper bound? — Yes.

Write $A_{\rm true}=W_{\rm pre}P$ and the simulated $A=A_{\rm true}-\Delta$ with $\|\Delta\|_2\le\|\Delta\|_F\le d_{\rm pre}$
(`sparse_sim.py:39-41`: per-column certified dropped norm, quadrature over columns, then over chunks in `_run_chunks`).
With $C\,\Pi=(e^{i\varphi_c}V\otimes1+E_c\otimes1)\Pi$, $\|E_c\Pi_{650}\|_2\le\varepsilon_c$, and $B$ the simulated post on
the span of the basis states of Mid ($\|(W_{\rm post}-B)|_{\rm span}\|_2\le d_{\rm post}$):
$$UP=W_{\rm post}C\Delta+W_{\rm post}C(1-\Pi)A+W_{\rm post}(E_c\otimes1)\Pi A+e^{i\varphi_c}\big[(W_{\rm post}-B)\,{\rm Mid}+(1-P)B\,{\rm Mid}+PB\,{\rm Mid}\big],$$
so
$$\|UP-e^{i(\varphi+\varphi_c)}{\rm Tgt}\|_2\le d_{\rm pre}+\text{leak}_{\rm pre}+\varepsilon_c\|\Pi A\|+d_{\rm post}\|{\rm Mid}\|+\text{leak}_{\rm post}+\|E\|_2 ,$$
with $\|\Pi A\|,\|{\rm Mid}\|\le1+d_{\rm pre}$. This is the METHODS formula up to the products $d_{\rm pre}\varepsilon_c$ and
$d_{\rm pre}d_{\rm post}$ (about $10^{-24}$; note N1). Frobenius norms of the leak blocks bound their 2-norms, and both
$\|E\|_F$ and $\sqrt{\|E\|_1\|E\|_\infty}$ bound $\|E\|_2$, so their minimum does too.

The caller's specific question: **amplitude that pre leaves outside $\Pi$** (core wires not holding one of the 650
spin-network codes, or a core ancilla not $|0\rangle$) is removed from Mid (`compose.py:346-347`) and charged in full as
`leak_pre` (Frobenius norm); the ideal core is never applied to it. That is conservative and correct, because the core
verdict says nothing about the core outside $\Pi$. Locked mutant `DIRTY_CORE_ANCILLA` exercises this (`reason == "leak"`).
For the headline, `leak_pre = leak_post = 0.0` exactly.

$\varepsilon_c$ is the full-block quantity: for a circuit with no outer register `evaluate_j1` uses `inner_span`, with
`block_error` $=\|M-\varphi V\|_2$ over the full $650\times650$ block, plus the leak 2-norm, the pruning bound and the span
term (`j1/evaluate.py:98-131`), so it bounds $\|(C-e^{i\varphi_c}V)\Pi_{650}\|_2$ over all labels with one phase. The core
verdict is memoised per (gate list, kind, angles) and recomputed for each alternate angle pair
(`kswrap/core.py:71-75`, `kswrap/evaluate.py:143-152`).

### 4.2 Wrap rule vs the headline; does the verdict catch a link-spin phase? — Yes.

Headline structure (program lines 110-175): pre = sign $Z$s + four per-corner CG transforms whose flag ancillas (`W`,
`X`, `T1`, `Y`, `F3`; `X`, `T1`, `Y` are link-spin functions) are all uncomputed inside pre (`inverse(f3)`,
`inverse(wc)`, `inverse(fl)`); post is `inverse(pre_ops)`. The verdict record shows `n_rest = 625` = $5^4$: after pre the
non-core wires carry exactly the $\kappa$ register and nothing else, so no link-spin-dependent garbage exists. The fitted
phase is a global $-1$.

Mutants on the **headline** (composition method, nominal pair, all 38 416 codes; Appendix A):

| Mutant | Expected | Result |
|---|---|---|
| unmodified | valid | ok, total $3.66\times10^{-12}$ |
| $S$ on core wire 0 (a link-spin bit) after pre, $S^\dagger$ before post | invalid | `error`, total $9.33$ |
| $S$ on core wire 4 (a $J_0$ bit) after pre, $S^\dagger$ before post | valid | ok, total $3.65\times10^{-12}$ |
| $S$ on `d[0]` before pre, $S^\dagger$ after post | invalid | `error`, total $9.33$ |
| $Z$ on a $\kappa$ wire (`KAPPA_WIRE[0][0]`) after pre, not undone | invalid | `error`, total $12.0$ |
| $p(10^{-6})$ on core wire 0 after pre | invalid, error of order $10^{-6}$ | `error`, total $3.60\times10^{-6}$ |

(Totals above 2 are the Schur bound overestimating; the true 2-norm distance is at most 2.) The locked M17-V3 set covers
the same classes on the reference wrap, including a post that is not the gate-for-gate inverse and superposed $\kappa$
garbage.

### 4.3 Direct check: independence and the clamp — honest, partly independent.

`scripts/m17_direct_check.py` imports nothing from `kswrap.compose`; it simulates the whole headline (no split, no core
verdict) and compares with `Reference` from `scripts/m16_direct_check.py`, which decodes every frame code into
(label, $\kappa$) from the physics (`RHO`, `FLOOR_J`, the half-integer rule; lines 141-164) and lifts $V$ with an explicit
check that $V$ keeps $J_c$ and that the $\kappa$ sets agree (lines 167-185). `compose._frame` instead matches the 16
`SN_WIRE` bits against the spin-network code list, so the two label maps are independent implementations. **Shared** by
both: `kslink_evaluate.frame_table()` ($T_{\rm ref}$), `inner_target` ($V$) and the sparse simulator. Those three are
checked elsewhere: $T_{\rm ref}$ by locked M16-X2..X4, the target and the simulator by M17-G3 (second engine
`tests/acceptance/m13/_engine.py`, electric-basis `expm_multiply` reference, 12 seeded codes) and M17-V2. See note N4.

Clamp (`m17_direct_check.py:223-232`): `error = min(max(svds, max chunk norm), Schur, Frobenius)`. A column block's 2-norm
is at most the full 2-norm, so the lower clamp is legitimate. The upper clamps are rigorous bounds. The record labels the
value as an estimate from below. The **certificate** uses the Schur bound, not the estimate:
$5.39\times10^{-13}+0+6.60\times10^{-12}=7.1\times10^{-12}\le10^{-10}$. Measured: svds $7.82\times10^{-14}$,
largest chunk $7.73\times10^{-14}$ (consistent), Frobenius $1.40\times10^{-11}$, phase $-1$ (equal to the composition
verdict's). The G5 relation "error $\le2\,$total + pruning + $10^{-12}$" is a consistency check: it compares an estimate
from below with an upper bound. The factor 2 is right to first order, because the trace-fitted phase differs by at most
$\arcsin(\|D\|_F/\|{\rm Tgt}\|_F)\approx\|D\|_2$.

### 4.4 Gauss factor 4 — justified.

The electric-basis residual of the project is $\max_{c,\,a\in\{x,y,z\}}\|\sum_{\text{ends of }c}G^a\psi\|$
(`exact/physical.py:200-219`), i.e. Cartesian components. Each of the four ends at a corner has spin $\le1$, so
$\|J^a\|\le1$ and $\|G^a_c\|\le4$ (it equals 4 when all four ends have spin 1). This is consistent with the factor 2 at
$j_{\max}=\tfrac12$ in METHODS §6. ${\rm Tgt}$ commutes with $G^a_c$: the outer ends are untouched, and the coupled inner
generator acts on $M_c$ at fixed $J_c$, which $V\otimes1_M$ conserves. So
$\|G^a_cU\psi\|=\|G^a_c(U-e^{i\varphi}{\rm Tgt})\psi\|\le4\,$`total_error`. Headline: $1.46\times10^{-11}$ at the
nominal pair ($\le1.52\times10^{-11}$ at all three pairs). This closes audit 315 N1 for M17. Wording caveat in N6.

### 4.5 Robust key, angle rule, stop rule, headline, provenance, reductions — correct.

- Angle rule (`robust.py:13-36`): a parameter passes if it is linear in $(\alpha,\beta)$ with no intercept (residual
  $\le10^{-9}$) or constant (spread $\le10^{-12}$). An affine $c+a\alpha$ fails both, as it should. The headline has 449
  gate parameters: 321 linear (the core) and 128 constant. 16 of the constants are $\pm\pi/4$ (exact Clifford+T), so the
  synthesised rotations are $433=321+112$. All 433 are charged in $\sum T$ (measured with gridsynth at
  $\varepsilon=10^{-6}$) and in the synthesis bound $433\varepsilon$.
- Ranking (`robust.json`, 11 entries, all valid, all `skeleton_equal`, all rule-OK): the smallest key is
  `r04-F1-transcoder-004` $(1548,562802,0,1191368,46)$. It ties `r03-F1-transcoder-003` on CX and $\sum T$ and wins on
  depth (1 191 368 vs 1 214 808).
- Stop (`stop.json`): rounds 0-4, round 4 `improved: false` (depth only; `improves` ignores depth), sessions $=9+1=10$,
  reason `max_rounds` (it takes precedence over `max_sessions`; both limits were reached). Matches prompts/505.
- Reductions: $1-1548/52518=0.97052$ and $1-28140.1/79448.4=0.64581$, read from `results/j1/kslink/step.json`
  (`m17_results.py:176-203`). Summary identities: $812+2\cdot972=2756$; gain $2756-1548=1208$; overhead $1548-812=736$
  $=8\times92$ CX per corner transform.
- Provenance: `compressed.json` from clean `ba5e0a0` (`gate_record: true`, fresh full evaluation, three pairs, totals
  $3.38$-$3.76\times10^{-12}$); direct check from clean `929227f`, all 19 chunks simulated at `929227f`, not dirty. Round
  files 1-4 are dirty (N5).

### 4.6 $\bar T$ above the seed — recorded, not yet stated where readers will look.

The headline has $\bar T=28\,140.1\pm17.2$ against the seed's $23\,844.1$, i.e. **18.0 % higher**. Cause: 433 synthesised
rotations (112 constant CG-type) against the seed's 337, while $T_{\rm fixed}$ fell from 2 730 to 1 042. CX ranks first,
so by the plan's rule this is the correct headline. `compressed.json` records both $\bar T$ values (`headline.t_mean`,
`seed.t_mean`) and STATUS says so in one line. METHODS §14.14 still carries only planning-time numbers, and no report yet
says it. A T-lean alternative exists in the archive: `r02-F3-tcount-002`, 1 748 CX, $\bar T=22\,372.1$ (6.2 % below the
seed, 20.5 % below the headline), 337 rotations. See N2.

## 5. Issues

No BLOCKING issue.

**N1 (NON-BLOCKING, wording).** METHODS §14.14(c) and `compose.py:14` state the bound as exact. Strictly, the simulated
$A$ is not an isometry: $\|\Pi A\|_2\le1+d_{\rm pre}$. The rigorous form is
$$\text{total}'=\text{block}+\text{leak}_{\rm pre}+\text{leak}_{\rm post}+(1+d_{\rm pre})(\varepsilon_c+d_{\rm post})+d_{\rm pre}.$$
The difference is $d_{\rm pre}(\varepsilon_c+d_{\rm post})\approx2\times10^{-24}$ for the headline, so no number changes.
Fix: add "up to second-order products of the pruning bounds" to METHODS §14.14(c), or add the term in `_verdict`.

**N2 (NON-BLOCKING, reporting).** The $\bar T$ increase over the seed (+18.0 %) and the T-lean archive entry
`r02-F3-tcount-002` (1 748 CX, $\bar T$ 22 372.1) appear only in STATUS. METHODS §14.14 has no "Final" paragraph like
§14.13(a). Fix: when writing the final numbers into METHODS §14.14 and the M17 report, state headline vs seed $\bar T$
(28 140.1 vs 23 844.1, +18.0 %), $T_{\rm fixed}$ (1 042 vs 2 730) and rotations (433 vs 337), and name the T-lean
alternative, as was done for the fuzzy T-lean elite.

**N3 (NON-BLOCKING, wording).** STATUS line 2026-12-04 says "433 rot (128 constant)". Measured: 449 parameters = 321
linear + 128 constant, of which 16 are $\pm\pi/4$ (exact Clifford+T). So the 433 synthesised rotations are 321 linear +
112 constant. Use this split in the report.

**N4 (NON-BLOCKING, wording).** The direct check is independent of `compose.py` (decomposition, core verdict, label
decoding) but shares $T_{\rm ref}$ (`frame_table`), $V$ (`inner_target`) and the sparse simulator. The fully independent
evidence for the headline (second engine plus electric-basis reference) is M17-G3 on 12 seeded codes at the nominal pair.
The M17 report should say this rather than call the direct check "independent" without qualification. Optional: run G3 on
more codes, e.g. 256 seeded codes spread over the 81 link-spin sectors.

**N5 (NON-BLOCKING, provenance; repeats audit 313 N4).** `results/compress/kslink_j1/round-001..004.json` carry
`git_dirty: true`. The final numbers come from a fresh evaluation on clean `ba5e0a0`, so no reported number depends on the
dirty records. Fix (process): commit briefs and programs before writing the round file.

**N6 (NON-BLOCKING, wording).** The Gauss bound $4\,$`total_error` (METHODS §14.14(d)) is stated for $G^a_cU\psi$. The
generators are defined only on the code space, and `total_error` includes the leak, which goes to non-code bit patterns.
The precise statement is: the code-space part of $U\psi$ has residual $\le4\,$`total_error`, and the non-code part has
norm $\le$ `leak` $\le$ `total_error`. Leak is exactly 0 for the headline, so nothing changes.

## 6. What the result means

The composition verdict is sound. It makes no assumption about pre and post. Amplitude outside the core's certified
domain is charged in full, not passed through an ideal core. The core error is a full-block, one-phase 2-norm bound. The
Gauss bound uses the correct generator norm. The headline `r04-F1-transcoder-004` (1 548 CX, 46 qubits,
`total_error` $3.66\times10^{-12}$, direct Schur bound $5.39\times10^{-13}$, leak 0) is an exact KS-link step: pre leaves
only the $\kappa$ register on the spare wires, and both the locked mutants and my headline mutants show that a
link-spin-dependent or uncancelled $M$-dependent phase is rejected with an error of order one.

## Appendix A — auditor scripts (not committed; run with `tools/run-capped`)

`mutants.py` (about 70 s total, 1.5 GiB): builds the headline with `kswrap.evaluate.build_circuits` from
`compressed.json`'s program path and the pinned core (`loop.spec("step", None, ROOT, loop.core_file(ROOT))`), splits it
with `compose.split_wrap` (block at instructions 700..2583, core wires `[0,3,6,9,10,2,5,7,12,15,18,21,22,14,17,19]`),
inserts the gates of the mutant table at the block boundaries or at the circuit ends, and calls
`compose.evaluate_wrap(m, core, oracle.target(spec), core.core_verdict(core, spec))`. Core verdict
$4.33\times10^{-13}$, ok.

`consts.py`: builds the headline at $(0.37,0.61)$ and $(0.91,0.23)$ and compares `compress.robust.rotation_angles`:
449 parameters, 128 constant non-zero, 16 of them $\pm\pi/4$.
