# Audit 316 — M15: LSH compression at $j_{\max}=1$ (`su2plaq.j1.wrap`), milestone gate step 2

- Date: 2026-12-03. Auditor (Opus 5.5, high).
- Commit range: `milestone-16` (970fc1b) .. `e65ea5d` (HEAD at audit time).
- Plan in force: `prompts/504-jmax1-m15-lsh-compression.md` (on 500/501/502); methods: `docs/METHODS.md` §14.2, §14.6, §14.10, §14.13.
- Related: `reports/tests/471` (pin), `472`/`473` (results script), `474` (full gate PASS, 605/605); previous audits `reports/audits/313` (M13), `314` (M14, its N1), `315` (M16).

Words used once: *wrap* (project label) = a circuit post · core · pre on the 24 LSH data qubits; *core* (project label) = the pinned M13 spin-network step circuit (`r07-F3-valueflags-007`, 812 CX); *garbage* = what pre leaves on the 8 data wires that do not carry the spin-network code; *mutant* = a deliberately broken copy of a program, used to check that the evaluator rejects it; *$J_c$* = the intermediate (corner) spin at corner $c$; *$X_c,Y_c,Z_c$* = the loop numbers $(\ell_{pn},\ell_{nv},\ell_{vp})$ of the "in" site of corner $c$ (`j1/lsh.py:1-10`).

## 1. What was asked
Look for silent physics or numerics errors in the M15 diff that the passing tests would miss, in particular: (1) the exactness rule for wraps and whether the evaluator, not only docstrings, enforces it; (2) the Gauss-law identity $G=\sum_c[Y_c=1]=\sum_cJ_c \bmod 2$ used to drop one Toffoli; (3) whether a relative phase between labels of equal $J_c$ would be caught (one global phase per block, not per $J$ sector); (4) headline selection, robust key, stop rule, session count, provenance of `results/j1/lsh/compressed.json`, reductions vs the general circuit; (5) whether anything depends on the cross-family `PARENT` of the round-4 headline.

## 2. What I did
All runs in the `coding` env through `tools/run-capped`, one thread; scripts in `/tmp/claude-1000/-home-digimonk-Projects-su2qc-encoding/c0852fe6-e8f0-4e38-bdd5-b42d861ef247/scratchpad/`.

1. Read `src/su2plaq/j1/wrap/{evaluate,builder,oracle,core,loop}.py`, `src/su2plaq/j1/evaluate.py`, `src/su2plaq/j1/lsh.py` (codec), the headline program `compress/programs/lsh_j1/F2-relaxed/004-reordered-gauss-sites-depth.py`, `scripts/m15_results.py`, the locked m15 tests, the unit-test diff, the pin, stop, robust and result files.
2. `g_check.py`: on the 650 inner codes, decoded the loop numbers from the 24 data bits, checked $N_v(c)=2J_c$ at every site, and tested the identity of item (2); checked that the step target $V$ has no entry between different $J$ tuples.
3. `build_head.py` + `mysim.py`: built the headline circuits at the three angle pairs with the production build worker (`wrap.evaluate.build_circuits`), then simulated all 650 inputs with my own sparse simulator (written for this audit; independent of `su2plaq.evaluate.sparse_sim`), fitted one global phase and computed $\|M-\varphi V\|_2$ and the ancilla leak.
4. `precheck.py`: simulated only pre (the program's own `Plan(spec).build_ops()`) for the headline and its round-3 predecessor, and checked: output on the spin-network wires = `core_codes`, garbage and phase functions of $(J_0..J_3)$ only.
5. `mutants.py`: six mutants of the headline, each evaluated by the production `wrap.evaluate.evaluate_program` (mode trial, real pinned core, kind step).
6. Recomputed $\bar T$, its standard error, the robust ranking and the reductions from the committed JSON files; checked commits after the provenance commit and the hash stamps of all 11 archive entries.

## 3. Results of my own checks

**Identity (item 2).** On all 650 codes: $\sum_c Y_c=\sum_c J_c$ holds **exactly** (not only mod 2), $\sum_c 2J_c$ is always even, and $G=\sum_c[Y_c=1]\bmod 2$ is a function of $(J_0..J_3)$ on all 305 $J$ sectors (`g_check.py`: "G is a J-function: True", "sum Y == sum J (exact)? True"). Derivation (mine, from the Abelian Gauss law of METHODS-lsh L2 / `j1/lsh.py:99-140`): with $N_p=Z+X$, $N_n=X+Y$, $N_v=Y+Z$ and $N_n(c)=N_p(c+1)$ around the closed plaquette,
$$\sum_c(X_c+Y_c)=\sum_c(Z_{c+1}+X_{c+1})\ \Rightarrow\ \sum_cY_c=\sum_cZ_c,\qquad \sum_c2J_c=\sum_cN_v(c)=\sum_c(Y_c+Z_c)=2\sum_cY_c .$$
Since $[Y=1]=Y\bmod2$ for $Y\in\{0,1,2\}$, $G=\sum_cJ_c\bmod2$. The claim is correct.

**Target conserves $J$.** $\max|V_{ab}|$ over $J(a)\ne J(b)$ is exactly $0.0$; $\|V^\dagger V-1\|_{\max}=5.6\times10^{-16}$.

**Headline, independent engine, all 650 codes** (`mysim.py`, 30 s):

| $(\alpha,\beta)$ | $\|M-\varphi V\|_2$ | ancilla leak | dropped weight |
|---|---|---|---|
| (0.37, 0.61) | $2.8\times10^{-14}$ | $2.5\times10^{-15}$ | $8\times10^{-27}$ |
| (0.91, 0.23) | $2.9\times10^{-14}$ | 0 | $2\times10^{-27}$ |
| (1.70, 1.00) | $3.5\times10^{-14}$ | $4.1\times10^{-15}$ | $2\times10^{-26}$ |

The production record gives `block_error` $2.80\times10^{-14}$, `total_error` $4.75\times10^{-13}$ (the difference is the pruning bound `dropped_total` $4.47\times10^{-13}$). Built circuit: 42 qubits (`d[24]` + 18 core ancillas, no `o`), 978 CX, one core call.

**Pre of the headline (item 1, §3.3 against the headline).** `precheck.py`: pre is a monomial map (one basis state with a unit-modulus amplitude per code), the 16 chosen wires carry exactly the spin-network code, the 8 other data wires hold 54 distinct garbage values and the amplitude 5 distinct phases, **both functions of $(J_0..J_3)$ only**; same for `r03-F3-native-003`. Post is the gate-by-gate inverse (`build`: reversed list, $T\leftrightarrow T^\dagger$, $S\leftrightarrow S^\dagger$).

**Mutants through the production evaluator (item 3)** (`mutants.py`, real core, kind step, nominal pair):

| mutant | expected | verdict | `total_error` |
|---|---|---|---|
| $S$ on a link-low wire before the core, $S^\dagger$ after ($\theta$ depends on $j_b$) | invalid | invalid, `error` | 1.33 |
| $T$/$T^\dagger$ the same on a link-high wire | invalid | invalid, `error` | 0.72 |
| $S$/$S^\dagger$ on a corner-low wire ($\theta=f(J)$) | valid | **valid**, `ok` | $4.7\times10^{-13}$ |
| $S$ on a corner-low wire after the core only (output phase depends on $J$) | invalid | invalid, `error` | 0.86 |
| $Z$ on a corner-high wire after the core only | invalid | invalid, `error` | 2.00 |
| a link bit XOR-ed into a garbage wire across the core | invalid | invalid, `leak` | 1.88 |

So the evaluator fits **one** global phase for the whole $650\times650$ block (`j1/evaluate.py:107,113`: `tr` summed over the full block, `phi = tr/|tr|`, `block_error = ‖A − φV‖₂`), not one per $J$ sector: a $J$-dependent phase that is not undone is an error of order one, while a $J$-dependent phase that pre and post cancel is (correctly) accepted.

## 4. Checklist

| Item | Verdict | Where |
|---|---|---|
| Exactness rule of §3.3 / METHODS §14.13(c) is correct physics: if pre$\,|a\rangle=e^{i\theta_a}|{\rm sn}(a)\rangle|g_a\rangle$, post = pre$^{-1}$, then post·core·pre$\,|a\rangle=\sum_bV_{ba}e^{i(\theta_a-\theta_b)}|b\rangle$ when $g_a=g_b$ on ${\rm supp}\,V$; $V_{ba}\ne0\Rightarrow J(a)=J(b)$ (measured: 0.0 off-sector); the core never touches the garbage wires (they are not in `wires`, its ancillas are fresh: `wrap/builder.py:52-61`) | OK | §3 above; note N2 on wording |
| Rule enforced by the whole-step verdict on all 650 codes, not by docstrings | OK | `wrap/evaluate.py:122-171` → `j1/evaluate.py:41-137`, method `inner_span`; mutants above |
| One global phase per block, not per $J$ sector | OK | `j1/evaluate.py:107,113` |
| Gauss identity $\sum_cY_c=\sum_cJ_c$ (hence $G=\sum_cJ_c\bmod2$) | OK (exact) | `g_check.py`; derivation in §3; not in METHODS → N1 |
| Headline pre: sn code exact, garbage and phase $J$-only | OK | `precheck.py` |
| Equations vs METHODS: target = `LSHJ1.inner_target` (M12 matrices, $U_B$ ordered 16-class product, split error 0.675 quoted) | OK | `wrap/oracle.py:63-72`; `compressed.json: split_error_nominal` |
| Time-evolution sign / ordering | N/A (inherited from M12/M13 targets; unchanged) | — |
| Qubit ordering: code bit $w$ = qubit $w$ of `d` (Qiskit little-endian); site $c$ wires $(3c,3c{+}1,3c{+}2,12{+}3c,\dots)$; core layout of §14.4 | OK | `j1/lsh.py:7-10`; my simulator used the same convention and reproduces the verdict |
| No outer register in wrap circuits; audit 314 N1 (LSH masks ignore $J_c$) | OK for M15 | contract check `wrap/evaluate.py:131-134`; no `o` → `R` empty → `inner_span`; block error is taken over the full $650\times650$ block, so any cross-$J$ amplitude is counted there regardless of the masks → N4 |
| Truncation: $j_{\max}=1$ flux cap $N\le2$, 650 inner codes | OK | unchanged from M14 |
| Normalisation; unitarity | OK | $V$ unitary to $5.6\times10^{-16}$; pre amplitudes $|a|=1$ |
| Precision: float64/complex128 | OK | `j1/evaluate.py`, my simulator |
| Second engine | OK | locked G3 (12 seeded codes) + my own engine on all 650 codes at three pairs |
| Randomness: seeds recorded (`trial_seed` 0, `angle_set` 20261107, gridsynth 0) | OK | `compressed.json: provenance.seeds`; `wrap/evaluate.py:111-114` |
| Robust key and headline: $(978,\ 413\,842,\ 0,\ 1\,024\,825,\ 42)$ smallest; r03-F3-native-003 differs only in depth sum (1 024 967) | OK | `results/compress/lsh_j1/robust.json`; recomputed |
| $\bar T=413\,842/20=20\,692.1$, standard error 17.2 | OK | recomputed from `t_eps_per_pair` |
| $\sum T$ structure: core 411 442 + $20\times120$ (15 AND gadgets × 4 T × 2) = 413 842; seed 411 442 + $20\times520$ = 421 842 | OK | stop.json records, `t_fixed` 538 = 418 + 120, 938 = 418 + 520 |
| Summary numbers: core 812, wrapped 1 316 = 812 + 2·252, headline 978, native gain 338, overhead 166 | OK | `compressed.json: summary`; `check_summary` in `scripts/m15_results.py` |
| Reductions vs general (51 078 CX, $\bar T$ 76 696.4 ± 15.1): CX $1-978/51078=98.09\,\%$, $\bar T$ $1-20692.1/76696.4=73.02\,\%$ | OK | recomputed |
| Stop rule: 4 rounds reached (`max_rounds`), 10 sessions (3+3+3+1), streak 1; round 4 `improved: false` (depth only, as the M13 `improves` rule) | OK | `wrap/loop.py:380-442`, `stop.json` |
| Provenance: record from clean 75f605b, `gate_record: true`; no src/scripts/programs/specs change between 75f605b and HEAD; the commit c235b7a adds only the JSON | OK | `git diff 75f605b HEAD --stat` empty for code |
| Archive: 11 entries, all valid, all stamped with the current wrap hash 8b88a5f0… | OK | checked live |
| Frozen files: none of the nine M13-hashed files changed since `milestone-13`; only `wrap/core.py` changed in src, committed before the pin and the seed round | OK | `git log milestone-13..HEAD -- <nine files>` empty |
| Tests test the claim through production code; no weakened test | OK | G2 re-evaluates the headline live; unit-test diff replaces the "pin not implemented" test by pin tests on synthetic roots |
| Parent lineage (item 5) | OK | `PARENT` is metadata only: checked to be an earlier archive entry (`wrap/loop.py:197-200`), stored in the entry and attempts log; no key, cell, ranking, stop or result number reads it → N5 |
| No hard-coded answers in source | OK | the headline program derives everything from `oracle` (codes, core codes, corner spins); its gate lists are circuit structure, not expected outputs |
| Doc claims backed by tests | OK with notes | N1, N2, N3 |

## 5. Issues (all NON-BLOCKING)

**N1 — the Gauss identity is used by the headline but not written in METHODS.** The headline saves one Toffoli per transcoder with $\sum_c[Y_c=1]\equiv\sum_cJ_c\pmod 2$; it is stated only in proposer docstrings and `compress/discoveries/lsh_j1.md`, partly in a confusing form ("$\sum_cJ_c \bmod 2$" while single $J_c$ are half-integers). It is correct, and in fact exact: $\sum_cY_c=\sum_cJ_c$ (an integer, because $\sum_c2J_c$ is even). Suggested fix: one sentence in METHODS §14.13(c) with the two-line derivation of §3 (source: the Abelian Gauss law $N_n(c)=N_p(c+1)$, METHODS-lsh L2), and a unit test asserting `2*sum_c Y_c == sum_c 2J_c` on the 650 codes.

**N2 — wording of METHODS §14.13(c) / plan §3.3.** The $J$-only condition is *sufficient*; the necessary and sufficient condition is that $g_a$ and $\theta_a$ are constant on each connected component of the support graph of $V$ (two labels connected when $V_{ab}\ne0$). The plan says "constant on the supports of $V$", METHODS says only the sufficient form. The argument also silently needs (i) the garbage wires to be disjoint from the 16 core wires and from the core's ancillas (guaranteed by `Builder.core`, `wrap/builder.py:52-61`) and (ii) post = pre$^{-1}$ exactly; for any other post only the whole-step verdict decides (which is what the code does). Suggested fix: add these two conditions and the "connected component" form to §14.13(c). No result changes.

**N3 — no locked or unit test for phase variants.** M15-E2 covers garbage copies (corner valid, link invalid) but no phase variant. My mutants show the evaluator does the right thing (table in §3), but nothing in the test suite would notice if a future evaluator change fitted a phase per $J$ sector. Suggested test (builder unit test, stand-in core, class 0): $S$/$S^\dagger$ sandwich on a corner wire → valid; on a link wire → invalid ($>10^{-3}$); $S$ on a corner wire after the core only → invalid.

**N4 — carry-over of audit 314 N1, harmless here.** For `lsh_j1` the evaluator's admissibility masks are wider than the true LSH blocks (the LSH outer pattern fixes $J_c$ through the virtual leg, the mask only applies the triangle rule). In `inner_span` they are used only for `span_leak` and `gauss_residual`, so the reported `span_leak: 0.0` and `gauss_residual: 0.0` for the M15 headline are computed against those wider masks and carry little information. The verdict is unaffected: `block_error` compares the full $650\times650$ block with $V$, which is exactly zero across $J$ sectors, so every cross-$J$ amplitude is counted there. Suggested fix (report wording only): Report 15 should not quote the span-leak / Gauss numbers as an independent Gauss-law check for `lsh_j1`; the Gauss-law statement rests on `block_error`.

**N5 — round-4 parent.** `r04-F2-relaxed-004` declares `PARENT = "r03-F3-native-003"` (another family) although its brief offered the F2 best. The lineage rule only requires an earlier archive entry, which it is; the parent is stored as metadata and read by nothing that ranks, stops or reports. Report 15 should state the headline's lineage as declared (an F3 construction re-ordered for depth by an F2 session), not as an F2 lineage.

**N6 — stale "measured" numbers in METHODS §14.13(a).** They are the planner's plan-time numbers (core 1 028 CX, wrapped 1 532 CX, 37 qubits). Final numbers are 812 / 1 316 / 978 CX, 42 qubits (the pinned core uses 18 ancillas, more than the round-2 core). Suggested fix: mark them "at planning time" and add the final row from `results/j1/lsh/compressed.json`.

## 6. Verdict
**PASS WITH NOTES.** No blocking issue. The exactness argument is correct, the evaluator enforces it on all 650 codes with one global phase per block, the Gauss identity holds exactly, the headline is exact to $3\times10^{-14}$ (independent engine, three angle pairs), and the reported numbers, stop state and provenance are consistent with the committed files.
