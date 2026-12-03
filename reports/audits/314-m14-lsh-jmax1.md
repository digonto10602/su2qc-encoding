# Audit 314 — M14: loop-string-hadron (LSH) encoding at $j_{\max}=1$, general circuits

- Date: 2026-12-03. Auditor (Opus 5.5, high effort). Read-only review; this report is the only file written.
- Git commit at audit: `ea43380` (HEAD; tester gate report at `8478a43`). Commit range reviewed: `acceptance-v25..8478a43`, restricted to the M14 files (commits `bcfdff4`, `fdbec6c`, `b3f7bca`, `5ff4807`; pre-rewrite IDs `332b183`, `a44b061`, `e3361a9`, `d46c300` per `notes/commit-map-2026-12-02.txt`). Note: the M14 commits come before tag `milestone-12`, so `milestone-12..HEAD` does not contain them.
- Plan in force: `prompts/502-jmax1-m14-lsh-general.md` (with `reports/research/404`, `docs/METHODS.md` §14.8(a), §14.11, `docs/METHODS-lsh.md` L1–L4).
- Related: `reports/tests/457`, `reports/tests/459`, `reports/tests/469` (full gate: m14 41/41 incl. slow), `reports/audits/312` (M12 audit, notes N1/N3/N5 carry over).
- Number note: `next-num` returned 313; the coordinator assigned 314 because parallel audits are running.

Words used once: *transcoder* (the project's own label) = a reversible classical circuit that rewrites the LSH code of a state into the spin-network code of the same state; *wrap* = $T^\dagger C_{\rm sn} T$; *mask* = the set of inner labels that the evaluator treats as allowed for one outer-register pattern; *AGL* = Abelian Gauss law (both ends of a link carry the same flux $N$); *split error* = $\|U_B^{\rm ordered}(\beta)-e^{-i\beta K}\|_2$.

## 1. What was asked

Milestone gate step 2 for M14: look for physics or numerics errors that the passing tests would miss. Specifically: the LSH↔spin-network map, transcoder exactness and ancilla cleanliness, whether the step is checked against the real target, how the evaluator is used (keys after D3), T counting, provenance, and doc claims that no test backs.

## 2. What I did

1. Read `src/su2plaq/j1/lsh.py`, `src/su2plaq/j1/lsh_circuits.py`, `scripts/m14_results.py`, `src/su2plaq/j1/evaluate.py`, `src/su2plaq/j1/spinnet.py`, the four locked m14 test files plus `_ref.py`, the two unit-test files, METHODS §14.8(a) and §14.11, and plan 502.
2. Ran my own checks (`coding` env, script `/tmp/claude-1000/-home-digimonk-Projects-su2qc-encoding/c0852fe6-e8f0-4e38-bdd5-b42d861ef247/scratchpad/a1.py`, single thread):
   - `RCCXGate` in qiskit 2.5.2 squares to the identity: $\max|M^2-I| = 0$. So the inverse transcoder, written as the gate list in reverse, is the exact inverse.
   - A classical bit-by-bit replay of `transcoder_ops()` on all 650 production `LSHJ1().inner_codes()`, compared with the production `SpinNetJ1.code_of_label` placed on `SN_WIRE`: **0 mismatches**. Spare wires and the ancilla are 0 on every code.
   - Evaluator masks: `_blocks(LSHJ1())` has 19 144 outer keys (D3 keying `code >> 24` works) and 656 distinct masks, the same as `spinnet_j1` (3 281 keys, 656 masks). Against the true physical blocks (from `physical_codes()`), the mask is **strictly larger** for 18 831 of 19 144 LSH outer patterns. The masks sum to 647 795 (label, pattern) pairs, but there are only 65 250 physical states. See N1.
   - The step target is block-diagonal in the corner spins $J$: $\max|V_{ab}|$ over pairs with $J_a\ne J_b$ is $0.0$.
   - The low 12 bits of the $j_{\max}=1$ data and outer registers equal the production $j_{\max}=\tfrac12$ code (`su2plaq.lsh.operators.code_of_label`) on all 433 $j_{\max}=\tfrac12$ physical labels: **0 mismatches**.
3. Provenance: compared the results' `git_commit` with HEAD's history and diffed the code used.

## 3. Checklist

| Item | Verdict | Where |
|---|---|---|
| Equations match METHODS: site fluxes $N_1=\ell_{31}+\ell_{12}$, $N_2=\ell_{12}+\ell_{23}$, $N_3=\ell_{23}+\ell_{31}$; $\ell_{12}=j_1+j_2-j_3$ | OK | `j1/lsh.py:30-52` |
| Flux cap on the two physical legs only ($N_1,N_2\le2$), virtual leg uncapped (arXiv:2009.11802 Sec. III) | OK | `j1/lsh.py:36-43`; C1 |
| AGL on inner links $N_n(c)=N_p(c+1)$ and virtual links $N_3^{\rm in}=N_3^{\rm out}$; outer links carry none | OK | `j1/lsh.py:99-140`; K3 (set equality with an independent enumeration) |
| Plaquette $K_{\rm LSH}=-(\mathcal P+\mathcal P^{\mathsf T})$, out-of-cap terms dropped, no intermediate states (each site acted on once) | OK | `j1/lsh.py:144-165`; X1 entry by entry against $K_{6j}$, **no sign gauge** |
| Ladder factors vs Schwinger bosons | OK | K1 (56 cases, production `ladder_amplitude`) |
| LSH↔spin-network map is the correct map of physical states (the label bijection with no extra phases) | OK | X1 (entry by entry, so the identity on labels is the intertwiner) + X2 + K2/K3 |
| Electric layer: $j(j+1)=\tfrac34(a_1+b_1)+\tfrac54(a_2+b_2)+\tfrac12a_1b_1$, sign $e^{-i\alpha j(j+1)}$, `p(θ)=diag(1,e^{iθ})` | OK | `lsh_circuits.py:99-121`; I checked all 4 cases $(0,0),(1,0),(1,1),(2,0)$; E1 probes; E2 on all 65 250 codes |
| Inner link read once per corner (as $n(c)$), outer legs $(2,0)$/$(0,1)$ | OK | `lsh_circuits.py:116-120` |
| Time ordering: step $=U_B(\beta)U_E(\alpha)$ (electric first), ordered 16-class $U_B$ | OK | S1 rejects $U_EU_B$; B2 rejects reversed class order, $-\beta$, and $e^{-i\beta K}$ |
| Qubit / bit ordering: `d[3c+k]`, `d[12+3c+k]`; `SN_WIRE` against `SpinNetJ1._code` (bit $l$ = link $n(l)$, `_CORNER_INNER`) | OK | `lsh_circuits.py:26-28`; T1 (independent `_ref`) + my replay with production codecs |
| Transcoder exact, one common phase, ancilla and spare wires clean; `rccx` in compute/uncompute pairs (the two computes are mutually exclusive) | OK | T1; my replay; `rccx`$^2=I$ |
| Wrap shares `a[0]` between the transcoder and the spin-network ancillas | OK | `lsh_circuits.py:80-96`. The $g$ sandwich returns $g$ to its input value, so $T^\dagger$ cannot hide dirt that $C_{\rm sn}$ leaves on `a[0]`. V1 (ancilla in $\lvert1\rangle$ rejected) |
| Global phase carried through `compose` | OK | evaluator fits one global phase anyway |
| Truncation consistent with plan (flux cap, not loop cap) | OK | C1 (82 vs 650 vs 47) |
| Verified against the true target with split error reported | OK | target `j1.exact.inner_target`; split error 0.6748 at $\beta=0.61$ in the results (N2: also written into `UE.json`) |
| Evaluator use: `inner_span`, 650 inputs; D3 keys 19 144 | OK for M14 | `j1/evaluate.py:19-38`; `physical` mode would be over-strict for `lsh_j1` → **N1** |
| Normalisation; real/unitary checks | OK | T1 checks $\lvert\text{amp}\rvert=1$; evaluator compares unitaries |
| Precision: float64/complex128 throughout | OK | `evaluate_j1`, `expm` in float64 |
| T counting: `ccx` = 7 T / 6 CX, `rccx` = 4 T / 3 CX; transcoder $4\times61+8=252$ CX, $4\times65=260$ T; step $=50\,574+504$ CX, $66\,160+520$ $T_{\rm fixed}$, 159 rotations unchanged | OK | M1 (exact), M2 (pair by pair offset 520). Synthesis bound note → **N5** |
| Randomness: seeds recorded (`angle_set` 20261107, `tests` 20261104); $\bar T$ has a standard error | OK | results `provenance.seeds` |
| Tests exercise the production path (not a duplicate) | OK | `api(...)` calls production modules; `_ref` is used only as the independent reference; R1 recounts live |
| No hard-coded answers in source | OK | the constants 0.75/1.25/0.5 are $j(j+1)$ coefficients, not expected outputs |
| Forbidden files untouched by M14 | OK | the M14 commits touch only `j1/lsh*.py`, unit tests, the script and results; H1 hash equal |
| Provenance: commit, parameters, seed | OK with note | `git_commit e3361a9` (pre-rewrite) → **N3** |
| Doc claims backed by tests | OK with notes | stale "16-bit" reason → **N1**; "low 12 bits = $j_{\max}=\tfrac12$ register" tested only against a formula → **N4** |

## 4. Issues

No BLOCKING issues.

### N1 (NON-BLOCKING) — `physical` mode with `lsh_j1`: the stated reason is stale after D3, and the real remaining defect is that the masks ignore the corner spin fixed by the LSH outer register

- Where: `src/su2plaq/j1/evaluate.py:27-35` (masks); stated reason in `docs/METHODS.md` §14.11(f) ("The method `physical` assumes a 16-bit data register"), `prompts/502` §3.6 and §7, `prompts/504:160`.
- What: since D3 the outer key is `code >> enc.n_data`, so the 16-bit assumption no longer holds. But `_blocks` builds each mask from the **outer link spins only**: `triangle(j_{o1}, j_{o2}, J)` for every allowed $J$. In LSH the outer register stores the out-site loop numbers, which also fix the virtual flux, $N_3^{\rm out}(c)=2J_c$, through the AGL on the virtual link. The true admissible set of an LSH outer pattern $o$ is
$$A_o=\{\text{inner labels with } J_c = \tfrac12 N_3^{\rm out}(c)\ \forall c\},$$
  while the evaluator uses $M_o=\bigcup_J A_{(o_{\rm spins},J)}\supsetneq A_o$ for 18 831 of 19 144 patterns. The masks sum to 647 795 entries instead of 65 250.
- Effect: in `inner_span` mode (all of M14) there is none. That mode uses all 650 inputs and the full $650\times650$ `block_error`; the target is $J$-block-diagonal (measured 0.0 off-block), so coarse masks only move error from `span`/`gauss` into `block_error`. That is conservative. In `physical` mode (an LSH circuit that reads outer qubits, e.g. a future M15 program that reads the out-site virtual bits to learn $J_c$) the verdict would be **over-strict**: it would demand correct action on inner states with the wrong $J_c$, which are unphysical for that outer pattern. It would also report `n_inputs` = 647 795 instead of 65 250. It cannot accept a wrong circuit, but it could reject a correct one.
- Fix (docs only, now): change the reason in METHODS §14.11(f) (and in a 504 erratum, if the planner agrees) to "the admissibility masks of `_blocks` are computed from outer link spins only and ignore the $J_c$ fixed by the LSH outer register; `physical` would be over-strict". Before anyone allows outer-reading LSH circuits: give the encoding object an optional `outer_mask(o)` hook, or build masks from `physical_codes()` directly (group inner positions by `code >> n_data`). Add a test that the masks equal the true blocks for both encodings. That changes the M13 code hash, so timing as in plan 502 §8.

### N2 (NON-BLOCKING) — split error written into `UE.json`

- Where: `scripts/m14_results.py:80-82` (copied from `m12_results.py`; audit 312 N1).
- What: `extra.split_error_nominal = 0.6748` and the $U_B$ note are written for `kind = "UE"`, which has no magnetic layer.
- Fix: write these fields only for `UB` and `step` at the next regeneration. No number changes.

### N3 (NON-BLOCKING) — results stamped with a pre-rewrite commit ID

- Where: `results/j1/lsh/{UE,UB,step}.json`, `provenance.git_commit = "e3361a9"`, `git_dirty = false`.
- What: `e3361a9` is not an ancestor of `master`. It survives on `backup/pre-paper-strip-20261202`, `origin/master` (remote-tracking ref) and the worktree `scratch/wt14`. The map gives `e3361a9 → b3f7bca`. I checked `git diff e3361a9 b3f7bca -- src scripts tests`: empty. Between `e3361a9` and HEAD, the only change in code these results use is the D3 line in `j1/evaluate.py` (keys only; `inner_span` verdicts do not depend on keys). So the numbers are current.
- Risk: removing `scratch/wt14` and the backup branch, followed by `git gc`, would make the stamp resolvable only through the side file.
- Fix: keep the backup branch (STATUS already says so), or regenerate the three files at the `milestone-14` commit. Do not delete `scratch/wt14` before one of these is done.

### N4 (NON-BLOCKING) — "the low 12 bits are the $j_{\max}=\tfrac12$ register" is tested against a formula, not the production $j_{\max}=\tfrac12$ codec

- Where: claim in METHODS §14.11(b), plan 502 §3.2. Test M14-K2 compares with `bit 3c+k = ℓ_k`, inner part only.
- What: I checked it against `su2plaq.lsh.operators.code_of_label` on all 433 $j_{\max}=\tfrac12$ physical labels, data **and** outer parts: 0 mismatches. The claim is true. A unit test (builder-owned) with this comparison would make it regression-safe.

### N5 (NON-BLOCKING, carried from audit 312 N5) — T counts refer to a synthesised circuit certified only to $N_{\rm rot}\varepsilon$

$T(10^{-6})=76\,796$ and $\bar T=76\,696.4\pm15.1$ (standard error over the 20 locked angle pairs, i.e. spread of synthesis lengths, not a measurement error) refer to a circuit with
$$\|U_{\rm synth}-U_{\rm exact\ angles}\|_2\le N_{\rm rot}\,\varepsilon=159\times10^{-6}=1.59\times10^{-4}$$
(triangle inequality; Ross–Selinger, arXiv:1403.2975), not to `total_error` $2.06\times10^{-11}$, which is the exact-angle verdict. Put the bound in the same row of any M14 report table.

### N6 (NON-BLOCKING, observation) — the "general" LSH step is the spin-network step in disguise

By construction (plan 502 §4.2), the step contains no native LSH magnetic circuit. The one physics statement it adds beyond M12 is that the label bijection is the correct intertwiner, and X1 proves that entry by entry with no sign gauge. Any report that compares encodings should say that the LSH row is "spin-network step + 2 transcoders (1.0 % of CX)". It is not an independent LSH circuit design.

## 5. What the result means

The LSH model at $j_{\max}=1$ (14 site codes, 650 inner and 65 250 physical codes, 19 144 outer patterns) is the correct truncation: a flux cap, not a loop-number cap. Its plaquette operator, built from loop-number arithmetic alone, equals the 6j operator entry by entry, so the label map that the transcoder implements is the correct unitary map of physical states with no hidden signs. The transcoder is exact: 650/650 codes, one common phase, clean ancilla and spare wires, and an exact inverse. The step is verified against the ordered 16-class target $U_B(\beta)U_E(\alpha)$, and wrong orderings and the exact exponential are rejected. The evaluator's coarse masks are conservative for the `inner_span` mode used here. The counts follow exactly from spin-network + $2\times$ transcoder. The results are reproducible from current code.

## 6. Verdict

**PASS WITH NOTES.** No blocking issue. N1 (docs wording now; evaluator masks before any outer-reading LSH circuit is allowed), N2–N5 at the next regeneration or report, N6 for report wording.
