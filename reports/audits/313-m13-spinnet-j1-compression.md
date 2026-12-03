# Audit 313 — M13: spin-network compression loop at $j_{\max}=1$ (milestone gate step 2)

- Date: 2026-12-03. Auditor (Opus 5.5).
- Git commit audited: `8478a43` (HEAD at the end of the audit is `ea43380`, which changes only `notes/STATUS.md`).
- Commit range: `milestone-12..8478a43` as briefed. Most of the M13 package (`src/su2plaq/j1/compress/*`, commit `e91399c`) was committed **before** the `milestone-12` tag and was not reviewed by audit 312, so this audit also covers `acceptance-v25 (49395ed)..8478a43` for `src/su2plaq/j1/compress/`, `src/su2plaq/j1/evaluate.py` (edit D3) and the whole archive.
- Plan in force: `prompts/501-jmax1-m13-spinnet-compression.md` (research `reports/research/404`; `docs/METHODS.md` §14.3, §14.6, §14.7, §14.10).
- Related reports: `reports/tests/458`, `460`, `463`, `468`, `469`; `reports/audits/312`.

Words used below, defined once. *Proposer program* = a Python file written by a language-model agent that builds a circuit. *Worker* = the separate Python process that runs a proposer program and writes its circuit to a file (QPY = Qiskit's binary circuit file format). *Verdict* = the evaluator's accept/reject decision with its error numbers. *Sparse simulator* = the project's simulator that stores only the non-zero amplitudes; it stops with "unsimulable" when more than $5\times10^6$ amplitudes would be stored. *Second engine* = the planner's independent simulator in `tests/acceptance/m13/_engine.py`. *Robust key* = the ranking key over 20 fixed random angle pairs (METHODS §12.4). *Split error* (project label) $=\|U_B(\beta)-e^{-i\beta H_B}\|_2$, a property of the target, not of any circuit.

## 1. What was asked

Review the M13 diff for physics and numerics errors that tests can miss, in particular: is every candidate judged against the true target $U_1=U_B(\beta)U_E(\alpha)$ with $U_B=U_{15}\cdots U_0$, on every physical state, with the outer register untouched; can a program influence the target, the angle set or the verdict; the robust key ($\rho$, T counting, standard error); the electric constants $0.75/1.25$; the D3 edit; the amplitude cap and pruning; the hash freeze; and the results file.

## 2. Actions

1. Oriented with `graphify query` (evaluator, target, loop), then read `src/su2plaq/j1/compress/{registry,spec,builder,oracle,evaluate,loop}.py`, `src/su2plaq/j1/{evaluate,exact,spinnet}.py`, `scripts/m13_results.py` (relevant parts), the diffs of `loop.py` and the unit tests, METHODS §14.3–14.10, and skimmed the headline program `compress/programs/spinnet_j1/F3-valueflags/007-c15-carries-forever-nodes-to-step-end.py` (2 318 lines).
2. Recomputed `registry.code_hash("spinnet_j1")` and the shared hash at HEAD; checked every round file, every archive entry and `robust.json` for the hash; checked `git diff e91399c..HEAD` on the nine frozen files.
3. Recomputed $\bar T$ and its standard error from `results/compress/spinnet_j1/robust.json`, and the reductions in `results/j1/spinnet/m13-compressed.json`.
4. Independent spot checks (my own scripts, run with `tools/run-capped`, outputs in the scratchpad, not committed):
   - `spot.py`: the headline rebuilt at $(\alpha,\beta)=(1.93,0.07)$ and judged by `evaluate_j1` against a target I built from `exact.class_hamiltonians` with `scipy.linalg.expm`: ordered product accepted ($3.1\times10^{-13}$); reversed class order rejected (block error $0.020$), exact exponential rejected ($0.010$), wrong layer order $U_EU_B$ rejected ($0.29$). Split error at $\beta=0.07$: $0.00979$ against $2\beta^2=0.00980$ (METHODS §14.3).
   - `spot3.py`: the headline verdict at **all 20 robust-key angle pairs** (seed 20261107): 19 pairs `ok`, total error $3.3$–$5.8\times10^{-13}$, about 7 s each; pair 9, $(1.0723,1.1817)$, `unsimulable`. The second engine (`engine_check` of the locked gate test) on pair 9: total $1.9\times10^{-13}$ (pruning bound $1.6\times10^{-13}$, leak 0, 650 inputs, $9.04\times10^6$ peak terms, 8.8 s). Extra pairs with the project simulator: $(0.37,1.10)$ ok $6.1\times10^{-13}$, $(0.37,1.00)$ ok $5.3\times10^{-13}$; $(0.05,1.18)$, $(0.37,1.18)$, $(1.0,1.15)$ `unsimulable`.

## 3. Checklist

| # | Item | Status | Where |
|---|---|---|---|
| 1 | Target = METHODS §14.3: $U_B=U_{15}\cdots U_0$, $U_s=e^{-i\beta H_{\sigma(s)}}$, $s=\sigma_b+2\sigma_r+4\sigma_t+8\sigma_l$, step $U_BU_E$, $U_E=\mathrm{diag}\,e^{-i\alpha\sum_\ell j_\ell(j_\ell+1)}$ | OK | `j1/exact.py:16,49-53,63-80`; `j1/compress/oracle.py:41-51` |
| 2 | Target built only in the parent process, independent of programs | OK | `j1/compress/evaluate.py:76-81` (verdict in parent), `:220-248` (program runs only in the worker); `load_program` is called only by `_worker` (`:238`) |
| 3 | Evaluator: every physical state, one global phase, operator-norm block error, leak, span leak, label-space Gauss residual, outer register untouched | OK | `j1/evaluate.py:55-133`; `evaluator.py:61-81` (any gate touching an outer qubit is a read; non-diagonal = `writes_outer`); headline: method `inner_span`, 650 inputs, 0 outer bits read |
| 4 | Time-evolution sign and order | OK | electric phase `p(-α·c)` with $c$ fitted (headline `:1344-1352`) = $e^{-i\alpha E}$; walk rotations $R_z(2\beta w)$ (`:732`, `:905`) give $e^{-i\beta gX}$; wrong orders rejected (spot check, §2.4) |
| 5 | Basis and index conventions; D3 edit `code >> enc.n_data` | OK | `j1/evaluate.py:28`; `SpinNetJ1.n_data = 16` (`j1/spinnet.py:129`), so the edit is bit-identical for this encoding; outer bit $q$ ↔ `pats >> (q - nd)` (`:70`) consistent with outer bits 16–31 (`spinnet.py:123-124`) |
| 6 | Truncation | N/A | $j_{\max}=1$ is the plan's definition; the loop has no cut-off parameter; $\varepsilon=10^{-6}$ fixed |
| 7 | Normalisation; real/complex | OK | operator norms on $650\times650$ blocks; target unitary (oracle CLI prints $\|U^\dagger U-1\|$) |
| 8 | Precision | OK | complex128 throughout; no float32 path |
| 9 | Randomness: seeds fixed and recorded; error bars | OK | angle set 20261107, unseen pairs 20261110, `trial_seed` 0, transpiler 12345, gridsynth 0 (`m13-compressed.json` provenance); program-internal seeds fixed (`_synth_best(seed=1)`, `RELABEL_SEED`); $\bar T$ standard error with ddof 1 |
| 10 | Robust key: $\rho$, T count, standard error | OK (note N5) | `loop.py:330-358`; headline `angle_linear: true`, all 321 offsets 0, skeleton equal over 21 builds; $\bar T=20\,572.1$, $s/\sqrt{20}=17.22$ recomputed |
| 11 | Unsimulable → invalid, never silently valid | OK (note N1) | `j1/evaluate.py:85-86` → `evaluator.py:242-246` (`ok=False`, errors $\infty$) → `_classify` (`compress/evaluate.py:206-213`) |
| 12 | Pruning bound inside `total_error`; cap $0.5\cdot$`tol_err` | OK | `j1/evaluate.py:88,126-128`; headline pruning bound $4.1\times10^{-13}$ of total $4.3\times10^{-13}$, cap $5\times10^{-11}$ |
| 13 | Hash freeze | OK | `code_hash` at HEAD = `e5412ae9…94082`; identical in round files 000–007, all 21 archive entries (`evaluator_sha256` and `encoding_sha256`), `robust.json`, results file; nine frozen files unchanged since `e91399c`; shared hash `99663fa6…2b3e37` unchanged |
| 14 | Sandbox / static scan; forging of metrics | OK (note N6) | metrics and verdict computed in the parent from the QPY circuit (`evaluate.py:100-134`); the worker can only write the two allowed files; known limitation of the audit hook unchanged |
| 15 | Electric constants $0.75/1.25$ | OK (note N2) | headline fits them from `oracle.electric_energies` (`:1344-1352`, residual asserted $<10^{-12}$); typed only in the seed (allowed) and in `r01-F1-flagmux-001` |
| 16 | Tests test the claim | OK | G1/G2 run the production loop and evaluator; G2 adds an independent target (LSH arithmetic + M12 tables) and the second engine on 2 unseen pairs (`reports/tests/468` §3) |
| 17 | Provenance of results | OK (note N4) | `m13-compressed.json`: commit `80493cc`, `git_dirty: false`, versions, seeds, command; numbers match archive, `robust.json`, `round-000.json`; reductions $1-812/50\,574=0.98394$, $1-20\,572.1/76\,176.4=0.72994$ recomputed |
| 18 | Split error reported beside counts | OK | 0.674825 in every round file, `stop.json`, headline, results file |
| 19 | Stop rule | OK (note N3) | `stop.json`: `max_sessions`, 20 sessions = 1 ideation + 19 (round, family) pairs, streak 0; every round improved (CX strictly decreasing, so the $20N_{\rm rot}$ tie band never applied) |

No BLOCKING issue.

## 4. Notes (all NON-BLOCKING)

**N1 — The project simulator cannot certify the headline for $\beta\gtrsim1.15$; the circuit is still correct there.** At robust pair 9, $(\alpha,\beta)=(1.0723,1.1817)$, and at three more pairs with $\beta\ge1.15$, `evaluate_j1` returns `unsimulable` (more than $5\times10^6$ stored amplitudes; the amplitude count depends on the angles). This is the correct, safe behaviour (invalid, never silently valid; checklist 11). The second engine finds total error $1.9\times10^{-13}$ at pair 9, and the project simulator accepts the other 19 pairs with $\le5.8\times10^{-13}$. So the headline is verified at all 20 robust pairs, the nominal pair, the two alternate pairs and the two G2 pairs, but the project's own certificate covers only $\beta\lesssim1.1$. Two consequences for Report 13: (a) state that the robust pairs are cost points that the loop does not verify, and quote this check (19 pairs by the project simulator, 1 by the second engine; command: `tools/run-capped python <scratchpad>/spot3.py` with `PYTHONPATH=src:.`); (b) the proposers designed around the cap (DISCOVERY of `F2-expreg/005…`: "capping the qubits held in the Hadamard basis at 12" to stay simulable), so the 812-CX headline is the best *simulable* circuit found, and the cap acts as a hidden constraint on the search. Suggested follow-up (planner, optional): a gate check that the headline is accepted at all 20 robust pairs by at least one engine.

**N2 — `r01-F1-flagmux-001` types the electric constants.** `compress/programs/spinnet_j1/F1-flagmux/001-flagtree-gatedmux.py:335-336`: `p(-0.75·α)`, `p(-1.25·α)`, against the brief rule "angles computed from `spec.alpha`, `spec.beta` and the oracle, never typed in" (`prompts/501` §6). The values are the exact increments $j(j+1)\in\{0,\tfrac34,2\}$ of METHODS §14.4, the evaluator judges the result against the target, and the entry is not the headline, so no number changes. The headline and all later programs fit them from `oracle.electric_energies` by least squares, which is permitted (the energies are physics in the task specification, not verdict internals). The seed `seeds.GENERAL_PROGRAM` (`seeds.py:77`) also types them; that is allowed because the seed is G0.

**N3 — Declared parents differ from the briefs' parents.** `r05-F3-valueflags-005` declares `PARENT = r04-F4-sharedparity-001` (brief: `r04-F3-valueflags-004`); `r06-F3-valueflags-006` declares `r05-F2-expreg-005` (brief: `r05-F3-valueflags-005`). The loop checks only the §7 rule (parent is an archive entry of an earlier round), which holds. The declarations appear to be honest (the SUMMARY lines describe the ports), so the recorded lineage is better than the brief's. But the family label is not a lineage: the headline descends `r01-F2-001 → r02-F2-002 → r04-F2-004 → r05-F2-005 → r06-F3-006 → r07-F3-007`. Report 13 should describe it that way. The plan's §6 rule "PARENT is the entry id given in the brief" is not enforced by code.

**N4 — Round files 001–007 record `git_dirty: true`.** Tracked files were modified at evaluation time (`round-00r.json` → `provenance`). The verdict-deciding code is pinned by the identical `evaluator_sha256`, and every program file matches its archived sha256 (checked for all 21 entries), so traceability holds. The headline numbers come from the clean results run at `80493cc`.

**N5 — The robust key ranks on $\sum T$ before $\rho$, and its 20 pairs are not verified (design carried over from METHODS §12.4).** A program whose angles are not angle-linear could lower $\sum T$ at unverified pairs and still rank first. This does not affect the headline: $\rho=0$, every offset is 0, and N1 verifies all 20 pairs. Raise with the planner only if the rule is reused.

**N6 — Sandbox: the known limitation still holds, and no route to the verdict was found.** The audit hook is not a sandbox. Attribute chains from the allowed `oracle` module reach the whole package (`oracle.registry`, `oracle.exact`), and `numpy` reaches `ctypes`. However, the target, the verdict, the metrics and the angle set (`compress.robust.ANGLE_SET`, sha `769caec1…`) are all computed in the parent process from the QPY circuit. The meta file supplies only discovery text. The only route to a forged result is a forged cache file written by escaping the hook. `scripts/m13_results.py:219` re-evaluates the headline with `cache=False`, and G1/G2 re-check it, so the reported headline does not depend on the cache.

## 5. What the result means

The 812-CX headline is an exact circuit (error $\le6\times10^{-13}$, against `tol_err` $=10^{-10}$) for the ordered 16-class step $U_{15}\cdots U_0\,U_E$ that the user chose (Q1). It is checked on all 650 inner labels, and therefore on all 65 250 physical states, with the outer register untouched. I found no physics or numerics error in the evaluator path, the target, the robust key, the hash freeze or the results file. The size order of the three errors that must be reported together is
$$\underbrace{4.3\times10^{-13}}_{\text{circuit vs target}}\ \ll\ \underbrace{N_{\rm rot}\varepsilon=3.21\times10^{-4}}_{\text{synthesis bound}}\ \ll\ \underbrace{0.6748}_{\text{split error at }\beta=0.61}.$$
The T reduction comes from $T_{\rm fixed}$ ($66\,160\to418$). The rotation count rose from 159 to 321, so about 98 % of $\bar T$ is now rotation synthesis.

## 6. Verdict

**PASS WITH NOTES.** No blocking issue. N1 and N3 should be reflected in the Report 13 wording; N2, N4, N5 and N6 are informational.
