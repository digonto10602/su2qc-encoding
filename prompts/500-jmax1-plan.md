# 500 — Plan for the truncation $j_{\max}=1$: what it means for each encoding, milestone M12 (exact reference + spin-network general circuits + counts), and the road to compression

- Date: 2026-12-02 · Author: planner (Claude Fable 5.2, high) · Git commit at writing: `e40e917` (branch `merge-desktop-tracks`, host omnicommander; tree: `docs/METHODS.md` modified and `tests/acceptance/m12/`, `reports/research/403-*`, this file untracked — all by this planner run).
- Trigger: new user goal of 2026-12-02 (via the coordinator): *"Start building all the encodings for jmax=1 and then perform the compression … continue your work for jmax up to 1."* Not an escalation: no fixer or tester failure is open (`notes/STATUS.md`: M0–M11 closed at $j_{\max}=\tfrac12$).
- Number: `~/.claude/bin/next-num prompts` would propose 403; the coordinator asked for a new range **500–599** for the $j_{\max}=1$ phase (same convention as the per-track ranges of the project `CLAUDE.md`), so this file is `prompts/500-jmax1-plan.md`.
- Research: `reports/research/403-jmax1-definitions-feasibility.md` (every "measured" number below comes from it). Methods: `docs/METHODS.md` §14 (new). Locked tests added: `tests/acceptance/m12/` (49 tests; no test of an earlier milestone is changed).
- Plan in force after locking: all per-track plans of `notes/STATUS.md` stay in force for $j_{\max}=\tfrac12$; **this file for the $j_{\max}=1$ phase (M12 in detail; M13–M18 as a roadmap that needs one planner run per milestone before building).**
- Related: `prompts/001-plaquette-five-encodings-plan.md` (the five encodings), `prompts/104` (spin-network M3/M4), `prompts/400`/`401` (LSH), `prompts/008` (registry, headline rule, replay), `prompts/204` (precedent: encoding-specific pruning cap).

Words, once. *$j_{\max}$*: the largest spin kept on a link (a link keeps $j\in\{0,\tfrac12,\dots,j_{\max}\}$). *Inner label*: the eight numbers $((j_b,j_r,j_t,j_l),(J_0,\dots,J_3))$ — the spins of the four plaquette links and the intermediate spin at each corner. *Matching*: a symmetric matrix with at most one non-zero entry per column, i.e. a set of disjoint pairs of basis states; its exponential is a set of independent two-level rotations. *Class* $\sigma\in\{0,1\}^4$: for each inner link one pair of adjacent spins ($\sigma_\ell=0$: $\{0,\tfrac12\}$; $\sigma_\ell=1$: $\{\tfrac12,1\}$). *Split error* (my label): the distance between the product-of-classes magnetic layer and the exact exponential. *Thermometer code*: $0\to00$, $1\to01$, $2\to11$ on two bits. *Flux cap*: a bound on $N_\ell=2j_\ell$. *G0* (my label): the baseline general circuit of §3.4. *Block evaluator*: the verifier of §3.5 that never forms a matrix of the size of the physical space. *Shim*: a local test aid that serves prototype code under the production module names.

## 0. Environment and commands (the memory rule of the project `CLAUDE.md` is hard)
```bash
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
cd /home/digimonk/Projects/su2qc-encoding; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
tools/pytest-safe -n 8 -q tests/unit -k j1                              # fast check after every edit (builder)
tools/pytest-safe -n 8 -q -m "not slow" tests/acceptance/m12            # step acceptance; add -k "<id>" for one id
tools/pytest-safe -n 4 -q -m slow tests/acceptance/m12                  # the 4 slow ids (E2, B2[0.23], B2[1.0], T2), about 1 min
tools/pytest-safe -n 8 -q tests/acceptance                              # milestone gate (never bare `pytest -n auto`)
python -m pytest --collect-only -q tests/acceptance                     # 456 tests at lock time, must stay clean
python tools/check_lock.py && ~/.claude/bin/acceptance-check
tools/run-capped python scripts/m12_results.py                          # step 12.10
graphify update .                                                       # after code changes; orient with graphify before reading files
```
Every script and every long run through `tools/run-capped`. Builder and tester briefs must repeat: graphify first; `tools/pytest-safe` / `tools/run-capped` only; never allocate an array with a dimension of 65 250 or 38 416 squared (68 GB / 24 GB).

## 1. What "$j_{\max}=1$" means, encoding by encoding (decision; sources in research 403 §6, METHODS §14.8)

| # | encoding | status at $j_{\max}=1$ | definition used | register (data + outer qubits) | source |
|---|---|---|---|---|---|
| 2 | spin network | **defined, standard** | labels $(j_\ell\le1,\ J_c\le2)$, plaquette = product of four $F$-symbols | 16 + 16 | arXiv:2304.02527 Eq. (2) |
| 4 | loop-string-hadron (LSH) | **defined, standard** | flux cap $N=2j\le2$ on physical links (not a cap on loop numbers); loop numbers in $\{0,1,2\}$ | 24 + 24 | arXiv:2009.11802 Sec. III, III.D; arXiv:1912.06133 Sec. III |
| 1 | KS link basis (generalises Paulo's twelve-qubit register) | **defined, standard** (it is the Kogut–Susskind truncation itself) | 14 states $\lvert j,m_L,m_R\rangle$ per link | 24 + 32 with two-qubit fields $(j,m_L,m_R)$ / $(j,m_{\rm near})$; or 16 + 32 = 48 with a compact four-qubit link code (the 48 of Digonto's note §5); choice at M16 | METHODS §3, §14.8 |
| 3 | rishon / quantum link model with determinant term | **no $j_{\max}$ exists** | — (link space fixed at 6 by the fermionic-rishon construction) | — | arXiv:hep-th/9704106 Eqs. (4.5)–(4.7) |
| 5 | fuzzy gauge theory | **no $j_{\max}$ exists** | — (link space fixed at 16 by the spinor irrep of SO(5); contains no $j=1$ KS states) | — | arXiv:2308.05253 Sec. III, Eqs. (30)–(31) |

Plainly: for the rishon and fuzzy models **there is no standard "$j_{\max}=1$" version**. Their link spaces are not truncations of the Kogut–Susskind link; they are fixed by the construction, and that was the point of the block B and C comparison at $j_{\max}=\tfrac12$. Making them "bigger" means choosing a different model (a higher representation), with its own Hamiltonian, Gauss sector and physics, which none of the opened sources works out for SU(2) plaquettes. I did not invent one. The options are listed in §9 (Q4, Q5) for Digonto; until he decides, the $j_{\max}=1$ phase covers the three block-A encodings, and the tables of the final report carry the existing rishon and fuzzy rows unchanged with the remark "model has no $j_{\max}$".

**Order of work (default; Q6).** Spin network first (M12, this plan), then LSH, then KS link basis — not KS-link first as first suggested. Reason: at $j_{\max}=1$ both other circuits are "basis change ∘ spin-network label circuit ∘ inverse basis change" (the LSH site transcoder; the Clebsch–Gordan change of basis at each corner for the KS link register, the structure of Paulo's Sec. IV.A circuit), so the spin-network core, its exact reference and its evaluator are prerequisites of both, and the KS-link verification is the hardest of the three (§3.6).

## 2. Feasibility numbers (research 403 §§1–5; commands there)

| quantity | value | produced by |
|---|---|---|
| physical states, far ends fixed | $65\,250$ (was 433) | `proto_counts.py`; equals $\mathrm{Tr}M^4$, $M=\big[\begin{smallmatrix}3&4&4\\4&7&6\\4&6&8\end{smallmatrix}\big]$; Digonto's note §5 |
| closed sector | 3 states (was 2) | same |
| inner labels / dark | 650 / 217 (was 47 / 31) | same |
| outer spin patterns with support / max. states per pattern | 3281 / 152 | same |
| far-end weighted dimension | $33\,083\,923$ | same; Digonto's note §5 |
| route A vs. route B (electric vs. recoupling plaquette) | equal up to basis signs, residual $3.1\times10^{-15}$ | `proto_ref.py` |
| existing `evaluate()` | **does not scale**: dense $65\,250^2$ complex = 68 GB vs. the 11 GiB job cap | reading `evaluate/evaluator.py` |
| block evaluator prototype | 5 s, 0.29 GB per verdict of a 50 574-CX circuit (650 inputs); 16 s with the outer register (65 250 states) | `proto_circuit.py`, shim run |
| sparse simulator limit | 62 qubits including the outer register: spin network 16+16+29 = 61 fits; LSH 24+24 leaves 14 ancillas; KS link 24+32 leaves 6 (16+32 leaves 14) | `evaluate/sparse_sim.py` |
| baseline general step G0 (spin network) | 50 574 CX, 159 rotations, $T_{\rm fixed}=66\,160$, $T(10^{-6})=76\,276$, $\bar T=76\,176\pm15$, 29 ancillas | `shim/metrics_table.py` |
| Lean | counts: trivial; circuit certificates: need a five-variable extension of the checker; G0 itself too large, compressed circuits feasible | research 403 §7 |
| locked M12 suite | not-slow 67 s at `-n 8`; peak RSS 0.6 GB (not-slow) and 1.0 GB (slow), single process | research 403 §8 |

## 3. Method

Conventions of METHODS §§1–7 hold unchanged: $H=\tfrac{g^2}{2}H_E+\tfrac1{g^2}H_B$, $H_E=\sum_\ell j_\ell(j_\ell+1)$, $H_B=-(\mathrm{Tr}\,U_P+\mathrm{h.c.})$; first-order step $U_1=U_B(\beta)\,U_E(\alpha)$, electric layer first; nominal angles $(\alpha,\beta)=(0.37,0.61)$, alternates $(0.91,0.23)$ and $(1.70,1.00)$; inner links $b,r,t,l=0..3$, corners $0..3$, outer links $o_0..o_7$; exact-angle acceptance `total_error` $\le10^{-10}$, Gauss $\le10^{-10}$, ancilla weight $\le10^{-20}$; T counts by pygridsynth (Ross–Selinger, arXiv:1403.2975) at $\varepsilon=10^{-6}$ per rotation; $\bar T$ over the 20 locked pairs `compress.robust.ANGLE_SET`.

### 3.1 Exact reference (METHODS §14.1–14.2)
Link: 14 states, $j(j+1)\in\{0,\tfrac34,2\}$. Corner spins $J_c\in\{0,\tfrac12,1,\tfrac32,2\}$. `su2plaq.exact.spinnet.{labels, inner_labels, K_inner}` already work at $j_{\max}=1$ and are **the** production reference; M12 adds the counts, the class split, the targets and one-state-at-a-time electric states in a new package `src/su2plaq/j1/`. $K=-(\mathcal P+\mathcal P^{\mathsf T})$ on 650 labels: 376 pairs, 345 components of size up to 8, $\|K\|_2=2\sqrt2$. Closed sector
$$H_{\rm closed}=\begin{pmatrix}0&-2/g^2&0\\-2/g^2&3g^2/2&-2/g^2\\0&-2/g^2&4g^2\end{pmatrix}\ \text{(up to basis signs)},\qquad \mathrm{spec}\,H_B^{\rm closed}=\{0,\pm2\sqrt2\}.$$

### 3.2 Magnetic layer = ordered product over 16 classes (METHODS §14.3; default of Q1)
At $j_{\max}=1$ the plaquette operator is **not** a matching, so $e^{-i\beta H_B}$ is not a set of independent two-level rotations. Following the qutrit construction of Jiang, Klco, Di Matteo (arXiv:2506.10945: operators between adjacent levels, $(d-1)^4=16$ strings for $d=3$, product in Eq. (7), ordering = an additional layer of Trotter error, Fig. 3 caption):
$$H_B=\sum_{\sigma\in\{0,1\}^4}H_\sigma,\quad H_\sigma=\Pi_\sigma H_B\Pi_\sigma,\quad \Pi_\sigma=\bigotimes_{\ell}\big(P^{(\ell)}_{j=\sigma_\ell/2}+P^{(\ell)}_{j=(\sigma_\ell+1)/2}\big),$$
$$\boxed{U_B(\beta):=U_{15}(\beta)\cdots U_1(\beta)U_0(\beta),\quad U_s=e^{-i\beta H_{\sigma(s)}},\quad s=\sigma_b+2\sigma_r+4\sigma_t+8\sigma_l\ \ (\text{class }0000\text{ acts first})}$$
The sum is exact; every $H_\sigma$ is gauge invariant and is a matching on the labels (8 to 128 pairs, couplings in $\mathbb Q\cdot\{1,\sqrt2,\sqrt3,\sqrt6\}$); no two classes commute. Split error $\|U_B(\beta)-e^{-i\beta H_B}\|_2=2.00\,\beta^2+O(\beta^3)$: $0.105$, $0.675$, $1.465$ at $\beta=0.23$, $0.61$, $1.0$. The step stays first order in $H$. **Every table that quotes a gate count of this step also quotes the split error** (results key `extra.split_error_nominal`). Only the first-order step is defined at $j_{\max}=1$. The exact exponential is available as reference target `"UBexact"`; no circuit is built for it under the default.

### 3.3 Spin-network register (METHODS §14.4)
Data `d[0..15]`: `d[l]` $=[j_\ell\ge\tfrac12]$, `d[8+l]` $=[j_\ell=1]$ ($\ell=b,r,t,l$); `d[4+c]` $=[\lfloor J_c\rfloor\ge1]$, `d[12+c]` $=[\lfloor J_c\rfloor=2]$. Outer `o[0..15]`: `o[k]` $=[j_{o_k}\ge\tfrac12]$, `o[8+k]` $=[j_{o_k}=1]$. Ancillas in any further register. The low eight bits of each register are the $j_{\max}=\tfrac12$ register. 650 valid data codes; 65 250 physical codes, each a single 32-bit computational-basis state (data in bits 0–15, outer in bits 16–31). Electric layer: `p(-3α/4)` on `d[l]`, `p(-5α/4)` on `d[8+l]`: 8 rotations, 0 CX. Outer electric row (separate, optional): the same on `o` (16 rotations).

### 3.4 General circuit G0 for a class factor (METHODS §14.5; prototype `scratch/planner/j1/shim/proto/spinnet_circuits.py`, 102 lines — copy, do not re-derive)
For class $\sigma$: toggle bit $t_\ell$ = `d[l]` if $\sigma_\ell=0$ else `d[8+l]`; condition bit = the other bit of the link, required value $\sigma_\ell$. (1) `cx(t_r,t_l); cx(t_b,t_r); cx(t_b,t_t)`: the pair flip becomes $X$ on $q_0=t_b$. (2) Condition flag $A$. (3) One flag per distinct signed coupling value $v$: XOR over the pairs with that value of a 12-control Toffoli on ($A$, the three frame bits, the eight corner bits), each a ladder of `rccx` into clean ancillas with one `ccx` on the flag. (4) `h(q0)`; `rz(β Σ_v v)` on $q_0$; per value `cx(f_v,q0); rz(-β v); cx(f_v,q0)`; `h(q0)`. (5) Uncompute. Rotation is exactly zero on dark labels, labels outside the class and invalid codes, so nothing leaks. Coupling tables come from `class_hamiltonians` at build time (computed, never typed in). The builder may improve on G0 (share ladders, fewer flags) as long as the locked tests hold; G0 is the guaranteed fallback. Measured: §2.

### 3.5 Block evaluator `evaluate_j1` (METHODS §14.6; prototype `shim/proto/evaluate.py`, 134 lines)
Target = a $650\times650$ unitary on the inner labels. Same decomposition and tolerances as METHODS §6, computed per outer-pattern block: `total_error` $=$ `block_error` $+$ `dropped_total` $+$ `leak_amplitude` $+$ `span_leak`, one global phase for the whole physical space. Methods: `inner_span` (no outer qubit read: 650 inputs, rigorous for all 65 250 states because every physical block is a restriction of the inner target and the inner target conserves $J_c$) and `physical` (outer register present: grouped by the read outer bits, all 65 250 states); `auto` picks `inner_span` iff no outer qubit is read. Gauss criterion: label-space residual $r_G=\max_k\|(1-\Pi_{\rm phys})U\psi_k\|_2$ (electric-basis residual $\le4r_G$); the tie between labels and electric states is tested once (G2, G3), not per verdict. Safety-net cap on the certified pruning bound: `PRUNE_FRACTION_J1 = 0.5` (§6 T2). The module **imports** helpers of the shared evaluator (`Verdict`, `_canonical_perm`, `_outer_reads`, `_early`, `sparse_sim._translate/run_batch/encoded_block`) and **edits none** of the 21 hashed files (test H1).

### 3.6 The other two encodings (roadmap level; each gets its own plan and locked tests)
- **LSH** (`lsh_j1`): per point-split site three loop numbers in $\{0,1,2\}$, thermometer-coded (6 qubits); 14 valid site codes; relation to the labels $N_p=\ell_{pn}+\ell_{vp}$, $N_n=\ell_{pn}+\ell_{nv}$, $2J_c=\ell_{nv}+\ell_{vp}$ (METHODS-lsh L1–L2). Circuit: site transcoder to the spin-network bits, the spin-network label circuit, inverse transcoder. Verified by `evaluate_j1` with an LSH codec on the 650 inner codes. With the outer register only 14 ancillas fit under the 62-qubit limit, so whole-space runs with the outer register need a circuit with $\le14$ ancillas or the `inner_span` method plus a structural "touches no outer qubit" test.
- **KS link basis** (`kslink_j1`): per inner link fields $(j,m_L,m_R)$, 2 qubits each; outer links $(j,m_{\rm near})$. Circuit: Clebsch–Gordan change of basis at each corner (two inner link ends $\to(J_c,M_c)$, controlled on the two $j$ fields; fixed non-Clifford angles for $\tfrac12\otimes1$ and $1\otimes1$), label circuit on $(j,J)$, inverse. The inner code space is the full $14^4=38\,416$; a whole-circuit run of a 50 000-CX circuit on 38 416 inputs is not feasible. Verification is **layered**: (i) basis change $T$ on all 38 416 codes against the Clebsch–Gordan table; (ii) label circuit on 650 codes with `evaluate_j1` plus a structural test that it touches no $M$ qubit; (iii) composition by the triangle inequality, error $\le2\,\mathrm{err}(T)+\mathrm{err}(\text{core})$.

## 4. Milestones and steps

### M12 — exact reference, spin-network general circuits, CX and T counts at $j_{\max}=1$ (locked: `tests/acceptance/m12/`)
One builder call per step; tester (mode `step`) verifies the listed ids; commit after PASS; `graphify update .` after every builder step. Test ids are relative to `tests/acceptance/m12/`. Ids marked (slow) run with `-m slow`.

| step | what | done-check: these ids turn green (all earlier ones stay green) |
|---|---|---|
| 12.0 | Stubs: package `src/su2plaq/j1/` with every name of §5 raising `NotImplementedError`; `scripts/m12_results.py` stub; no edit elsewhere. | collect-only clean (456); `test_j1_spinnet_codec.py::test_M12_H1_shared_evaluator_files_untouched` and the six reference locks (`test_j1_reference.py::test_M12_C3_*`, `::test_M12_X1_*`, `::test_M12_X2_closed_sector[0.5]`, `[1.0]`, `[2.0]`, `::test_M12_G1_*`) pass; the other 42 fail with `NotImplementedError` (the three `R1` ids with "missing file") |
| 12.1 | `j1.exact.counts`, `transfer_count`. | `test_j1_reference.py::test_M12_C1_state_counts[0.5-expected0]`, `[1.0-expected1]`, `::test_M12_C2_transfer_matrix[0.5-433]`, `[1.0-65250]` |
| 12.2 | `CLASS_ORDER`, `class_hamiltonians`, `inner_target` (kinds `UE`, `UB`, `UBexact`, `class`, `step`). | `test_j1_reference.py::test_M12_X3_class_split`, `::test_M12_X4_targets` |
| 12.3 | `physical_state(label)`: one electric-basis state at a time (highest-weight inner label states coupled to the outer pairs with far ends at the first $m$ value). | `test_j1_gauge.py::test_M12_G2_physical_states_obey_gauss_law`, `::test_M12_G3_labels_are_electric_states` |
| 12.4 | `j1.spinnet.SpinNetJ1` (codec, physical codes, layout). | `test_j1_spinnet_codec.py::test_M12_K1_inner_codec`, `::test_M12_K2_physical_codes_and_layout` |
| 12.5 | `j1.evaluate.evaluate_j1`, `PRUNE_FRACTION_J1`. | `test_j1_evaluator.py::test_M12_V1_accepts_identity_and_electric_phases`, `::test_M12_V2_rejections`, `::test_M12_V3_interface_and_prune_cap` |
| 12.6 | `build_UE` (inner, and with the outer row). | `test_j1_spinnet_circuits.py::test_M12_E1_electric_layer[0.37]`, `[0.91]`, `::test_M12_E2_outer_electric_row` (slow) |
| — | **Decision point Q1 (§9): the coordinator has Digonto's answer, or his explicit "use the default", before step 12.7.** | — |
| 12.7 | `build_class`, `build_UB`. | `test_j1_spinnet_circuits.py::test_M12_B1_class_factor[0]` … `[15]`, `::test_M12_B2_magnetic_layer[0.61]`, `[0.23]` (slow), `[1.0]` (slow) |
| 12.8 | `build_step` (with and without the outer register). | `test_j1_spinnet_circuits.py::test_M12_S1_step_three_angle_pairs`, `::test_M12_S2_all_physical_states_with_outer_register` |
| 12.9 | `j1.metrics.t_count`, `t_bar`. | `test_j1_spinnet_metrics.py::test_M12_T1_logical_counts_and_t_count`, `::test_M12_T2_t_bar_over_locked_angle_set` (slow) |
| 12.10 | `scripts/m12_results.py` → `results/j1/spinnet/{UE,UB,step}.json` (run through `tools/run-capped`; keys as in the R1 docstring: `encoding`, `kind`, `jmax`, `provenance{git_commit,seeds,versions}`, `params{alpha,beta}`, `verification{ok,certified,engine,total_error,gauss_residual,n_inputs}`, `metrics{logical{cx,n_rot,t_fixed,depth,qubits,ancilla}, "t_1e-6"{t_total}, t_bar{values,mean}}`, `extra{split_error_nominal}`). | `test_j1_spinnet_metrics.py::test_M12_R1_results_files[UE]`, `[UB]`, `[step]` |

Gate of M12 (global rules): tester `full` (acceptance m0…m12, unit tests, `acceptance-check`), auditor on the M12 diff, benchmark (new rows: `build_step` time, `evaluate_j1` time of the step by `inner_span` and by `physical`, `t_bar` time; planner prototype values 0.4 s, 5 s, 16 s, 48 s), commit, tag `milestone-12`, short report to Digonto including the split error and the open decisions of §9.

### Roadmap after M12 (not locked here; **one planner run per milestone writes its tests before building**)
| milestone | content | notes for that planner run |
|---|---|---|
| M13 | Compression of the spin-network step at $j_{\max}=1$ (Gu-et-al.-style loop, Report) | Registry entry for `spinnet_j1` wired to `evaluate_j1`: either a shared hashed edit with the replay of METHODS §12.3 (then test H1 is replaced in the same plan) or a separate $j_{\max}=1$ registry that leaves the shared hash alone. Headline = robust key of `prompts/008` §6 with $\bar T$. Seed: G0. The 16 class factors are independent sub-targets (8–128 pairs), a natural unit for proposer briefs; the order of the factors is part of the target and may not be changed. Split error reported with every headline. |
| M14 | LSH general circuit at $j_{\max}=1$ | §3.6; decide transcoder and ancilla budget against the 62-qubit limit. |
| M15 | LSH compression | wrapped M13 headline as round-0 seed (as M8 did with M4). |
| M16 | KS-link-basis general circuit at $j_{\max}=1$ | §3.6; layered verification; decide 6-qubit fields vs. compact 4-qubit link code. |
| M17 | KS-link-basis compression | unit of compression and evaluator cost to be planned after M16 numbers exist. |
| M18 | Cross-encoding report at $j_{\max}=1$, comparison with $j_{\max}=\tfrac12$ | rows for rishon and fuzzy per the decision on Q4, Q5. |
| optional | Lean: counts ($\mathrm{Tr}M^4$ by `decide`), five-variable Laurent checker, certificates of compressed circuits | research 403 §7; only if Digonto wants machine-checked $j_{\max}=1$ results. |

Execution order (default): M12 → M14 → M16 give "all encodings built", then M13 → M15 → M17 → M18. M13 depends only on M12, so the coordinator may start it while M14 is being built if that suits Digonto (Q6).

## 5. Interface (builder: stubs raising `NotImplementedError` first; the locked tests call exactly these)

```python
# src/su2plaq/j1/__init__.py   (empty)

# src/su2plaq/j1/exact.py
CLASS_ORDER: tuple            # the 16 tuples (s_b, s_r, s_t, s_l), sorted by s_b + 2 s_r + 4 s_t + 8 s_l
def counts(jmax: float) -> dict
    # keys: dim, closed, link_strings, ambiguous, far_end_weighted, inner_labels, outer_patterns, max_states_per_outer_pattern
def transfer_count(jmax: float) -> int                       # Tr M^4, integer arithmetic
def class_hamiltonians(jmax: float = 1.0) -> list            # 16 real symmetric 650x650 arrays, order CLASS_ORDER, sum == K_inner(jmax)
def inner_target(kind, alpha=None, beta=None, sigma=None, jmax: float = 1.0) -> np.ndarray
    # 650x650 complex, label order of exact.spinnet.inner_labels(1.0).  kind in {"UE","UB","UBexact","class","step"};
    # "class" needs sigma; unknown kind or missing argument -> ValueError.  "step" = UB(beta) @ UE(alpha).
def physical_state(label, jmax: float = 1.0) -> tuple        # (keys int64, amps complex128)
    # label = (12 link spins (b,r,t,l,o_0..o_7), 4 corner spins), an element of exact.spinnet.labels(None, 1.0);
    # key = sum_i s_i 14**i, s_i = local index of link i in the order of su2.algebra.LinkSpace(1.0);
    # far end of every outer link at its first m value; unit norm; sorted unique keys.

# src/su2plaq/j1/spinnet.py
class SpinNetJ1:
    name = "spinnet_j1"; jmax = 1.0; n_data = 16; n_outer = 16
    def inner_labels(self) -> list            # == exact.spinnet.inner_labels(1.0)
    def inner_codes(self) -> np.ndarray       # int64, shape (650,), same order
    def code_of_label(self, label) -> int
    def label_of_code(self, code: int)        # label, or None for the 64 886 other 16-bit patterns
    def physical_codes(self) -> np.ndarray    # int64, shape (65250,), order of exact.spinnet.labels(None, 1.0); data bits 0-15, outer bits 16-31
    def inner_target(self, kind, alpha=None, beta=None, sigma=None) -> np.ndarray     # delegates to exact.inner_target
    def layout_of(self, qc) -> "su2plaq.encodings.base.Layout"   # by register name: "d" data, "o" outer, every other register ancilla

# src/su2plaq/j1/spinnet_circuits.py      (QuantumCircuit; registers d[16], then o[16] if with_outer, then ancillas)
def build_UE(alpha, with_outer=False, include_outer_electric=False)   # include_outer_electric without with_outer -> ValueError
def build_class(sigma, beta, with_outer=False)
def build_UB(beta, with_outer=False)
def build_step(alpha, beta, with_outer=False)

# src/su2plaq/j1/evaluate.py
PRUNE_FRACTION_J1 = 0.5
def evaluate_j1(qc, enc, target, *, tol_err: float = 1e-10, tol_gauss: float | None = None, method: str = "auto",
                prune_fraction: float | None = None, cap: int = 5_000_000,
                outer_electric_alpha: float | None = None) -> "su2plaq.evaluate.evaluator.Verdict"
    # method in {"auto","inner_span","physical"}; other -> ValueError; wrong target shape -> ValueError;
    # "inner_span" on a circuit that reads an outer qubit -> ValueError.  Verdict fields used by the tests: ok, reason
    # ("ok" | "error" | "writes_outer" | ...), method, engine == "sparse", certified, n_inputs (650 | 65250), n_blocks
    # (number of read-bit groups), outer_bits_read, total_error, op_norm_error, block_error, dropped_total, leak_amplitude,
    # span_leak, gauss_residual, dirty_ancilla, tolerances == {"tol_err":..., "tol_gauss":...}, extra["gauss"] == "label_space".

# src/su2plaq/j1/metrics.py
def t_count(qc, eps: float) -> dict      # t_fixed, n_rot, t_total, t_estimate (= t_fixed + 3 log2(1/eps) n_rot)
def t_bar(build, eps: float = 1e-6) -> dict   # pairs (== ANGLE_SET), values (20 ints), mean, sem (ddof=1); skeleton change -> ValueError

# scripts/m12_results.py   -> results/j1/spinnet/{UE,UB,step}.json
```
Existing functions the tests call and M12 must not change: `su2plaq.exact.spinnet:{labels, inner_labels, K_inner}`, `su2plaq.evaluate.sparse_sim:{run_batch, encoded_block}`, `su2plaq.metrics.logical:logical_metrics`, `su2plaq.metrics.cliffordt:pygridsynth_tcount`, `su2plaq.compress.robust:ANGLE_SET`, `su2plaq.compress.provenance:code_hash`. Allowed gate names in the circuits: `x z h s sdg t tdg rz p cx cz ccx rccx ccz swap ch crz crx cp`.

Prototypes (local, git-ignored, planner-validated against the locked tests): `scratch/planner/j1/shim/proto/{exact,spinnet,spinnet_circuits,evaluate,metrics}.py`. The builder may copy them; the unit tests and the layout in `src/` are the builder's. The tester must **not** use the shim (`-p shim_plugin`); it exists only so that the planner could check the tests before any production code existed.

## 6. Acceptance tests added (49; none changed) and tolerances

Files: `tests/acceptance/m12/_ref.py` (independent reference: link algebra from sympy Clebsch–Gordan coefficients, electric plaquette, enumeration, codec rule; no import of `su2plaq`), `test_j1_reference.py` (C1 ×2, C2 ×2, C3, X1, X2 ×3, X3, X4, G1), `test_j1_gauge.py` (G2, G3), `test_j1_spinnet_codec.py` (K1, K2, H1), `test_j1_evaluator.py` (V1, V2, V3), `test_j1_spinnet_circuits.py` (E1 ×2, E2, B1 ×16, B2 ×3, S1, S2), `test_j1_spinnet_metrics.py` (T1, T2, R1 ×3). Seeds: fixture `seed` = 20261104; angle set seed 20261107. Peak RSS: 0.6 GB for the whole not-slow set in one process, 1.0 GB for the slow set (research 403 §8) — inside the 2.2 GB rule.

Coverage of the request: state counts (C1, C2, K2); Hamiltonian agreement with an independent dense reference, closed sector included (X1, X2, G3); gauge invariance (G1, G2, V2e, S2); Trotter step of the general circuit (E1, E2, B1, B2, S1, S2); CX and T counting (T1, T2, R1).

| id | limit | why this number |
|---|---|---|
| T1 | `total_error` $\le10^{-10}$, Gauss $\le10^{-10}$, ancilla weight $\le10^{-20}$ for exact-angle circuits (E, B, S, V1) | the unchanged project rule (METHODS §6). Measured on G0: block $3.2\times10^{-12}$ + certified pruning bound $1.7\times10^{-11}$ = $2.1\times10^{-11}$, headroom 4.8; at the largest size the tests allow (2.2 × G0) about $4\times10^{-11}$. |
| T2 | `PRUNE_FRACTION_J1 == 0.5` (V3) | the safety-net verdict `pruning_bound` fires when the certified bound exceeds this fraction of `tol_err`. The bound is a Frobenius sum over 650 columns that grows linearly with the gate count ($6\times10^{-16}$ per macro gate on G0, $1.7\times10^{-11}$ in total). The $j_{\max}=\tfrac12$ cap ($10^{-2}$ of the tolerance, i.e. $10^{-12}$) is 17 times below what the correct circuit G0 accumulates, so it would reject G0 on the safety net alone. Soundness does not rest on the cap: the bound is added to the judged error, which must still be $\le10^{-10}$. Precedent: rishon cap 10 %, `prompts/204`. This is a new constant for a new evaluator, not a change of any existing tolerance; it is still listed as Q2. |
| T3 | $10^{-10}$ for the agreement of two independent constructions (X1, X3, X4, G3, B1 direct block); $10^{-12}$ for norms, overlaps, closed-sector spectra (X2, G2) | project rule (`prompts/001` §1); measured $3.1\times10^{-15}$ (X1), $\le5\times10^{-15}$ elsewhere: at least four orders of headroom over float64 rounding of sums with up to 130 321 terms. |
| T4 | Gauss residual of the electric states $\le10^{-10}$ (G2) | the project's Gauss tolerance; measured $\le10^{-15}$. |
| T5 | rejection tests (V2): injected defect $\delta=10^{-6}$ must give a measured term in $(10^{-7},2\times10^{-6})$ and a not-ok verdict | the evaluator must resolve a defect $10^4$ times the tolerance to within a factor 10 either way (exact values: between $5\times10^{-7}$ and $10^{-6}$ for a phase $10^{-6}$ on one qubit, depending on where the trace-fitted global phase falls, and $10^{-6}$ for `ry(2e-6)`); order-one defects must read $>0.99$ or $>1.9$ (exact values 1 and 2). |
| T6 | wrong targets are rejected with `block_error` $>10^{-3}$ (B1, B2, S1) | smallest measured wrong-target distance is $0.105$ (product vs. exact exponential at $\beta=0.23$); the others are $0.21$–$2.0$ (research 403 §4). $10^{-3}$ is 100 times below the smallest and $10^7$ times above the tolerance. |
| T7 | cost guards on `build_UB` (B2): CX $\le111\,000$, $16\le n_{\rm rot}\le350$, ancillas $\le30$; `build_step(with_outer=True)` has $\le62$ qubits (S2) | not correctness limits. $2.2\times$ the prototype (50 574 CX, 151 rotations) keeps a verdict under about 15 s and the pruning bound under $4\times10^{-11}$; 30 ancillas + 32 register qubits = the simulator's 62-qubit limit; at least one rotation per class (16). A circuit beyond these needs a planner amendment, not a silent pass. |
| T8 | angle structure (B1, S1): identical gate skeleton at all angles; rotation angles linear, $c_\alpha\alpha+c_\beta\beta$, reproduced on a third pair to $10^{-9}$ | required by the $\bar T$ definition and by any later certificate; $10^{-9}$ is float64 rounding of a $2\times2$ solve with angles of order one, with six orders of headroom. |
| T9 | each generic rotation's T count inside the Ross–Selinger band of `_api.ross_selinger_band(1e-6)`; sums exact (T1, T2); `t_estimate` to $10^{-6}$ | existing project band (METHODS §7); integer identities. |
| T10 | results (R1): verdict fields as T1; logical counts equal to a live recount (exact); split error at $\beta=0.61$ in $[0.67,0.68]$ | measured $0.6748$; the window is $\pm0.005$, far above any rounding and far below the distance to the values at other angles. |

Golden values and their provenance: the counts tables `COUNTS_J1`, `COUNTS_HALF`, `COMPONENT_HIST_J1`, `CLASS_PAIRS_J1` in `_ref.py` (from `proto_counts.py` / `proto_ref.py` at `e40e917`; each is also recomputed inside the tests by an independent route, and 65 250 and 33 083 923 are in Digonto's note §5); `HASH_AT_PLAN` in H1 (`provenance.code_hash()` at `e40e917`). No synthesised circuit is simulated at M12: with 159 rotations the second-order error branches exceed the simulator's cap of $5\times10^6$ amplitudes; the synthesised step is bounded by $N_{\rm rot}\varepsilon=1.6\times10^{-4}$ in operator norm through the triangle inequality (METHODS §6), which is a statement about the count, not a test.

## 7. Do-not-retry
1. **The existing `evaluate()` / `physical_basis()` path at $j_{\max}=1$**: dense $65\,250^2$ (68 GB) and $1.1\times10^8$ stored components (2.7 GB). Use the block evaluator and one-state-at-a-time electric states.
2. **Treating $H_B$ as a matching** (the $j_{\max}=\tfrac12$ circuit pattern "one rotation per pair" applied to $K$ directly): wrong at $j_{\max}=1$, components have up to 8 states; the result is neither the exact exponential nor the class product.
3. **Cutting corner spins at $J_c\le j_{\max}$**: a different truncation; gives the wrong count.
4. **A uniform cap on LSH loop numbers** instead of the flux cap: drops states such as $(j_p,j_n,J)=(1,1,0)$.
5. **Editing any of the 21 shared evaluator files in M12** (stales every $j_{\max}=\tfrac12$ archive; H1 fails). Import, do not edit.
6. **Simulating the synthesised (Clifford+T) G0 step**: branch count exceeds the cap; use the bound.
7. **Whole-circuit verification of a KS-link circuit on 38 416 inputs**: about $2.5\times10^7$ amplitudes times $10^5$ gates; use the layered scheme of §3.6.
8. **Loosening `tol_err` if a correct circuit fails on `dropped_total` alone**: see §8.

## 8. Risks and stop conditions
- **Q1 changes the target.** If Digonto chooses the exact exponential, steps 12.7–12.10 and their 26 tests (B1 ×16, B2 ×3, S1, S2, T1, T2, R1 ×3) are re-planned; steps 12.0–12.6 and their 23 tests stay. Hence the decision point before 12.7.
- **Pruning bound is the largest error term.** If a circuit that is exact in exact arithmetic fails only because `dropped_total` pushes `total_error` over $10^{-10}$ (expected only above about 5 × the G0 gate count): do not loosen; first reduce the gate count (shared ladders), otherwise return to the planner (the fix would be a pruning-threshold parameter in the simulator, which is a shared hashed file and needs a replay).
- **62-qubit limit.** A builder design with more than 30 ancillas fails B2/S2 by construction; reuse ancillas across classes (G0 does).
- **Sign gauge.** Labels and electric states agree only up to a diagonal sign matrix; any new cross-check must fit the signs (as `_ref.sign_gauge` does) instead of asserting entry-wise equality. The "$-\beta$ rejected" checks pin the codec's signs, not physics ($U_B(-\beta)=Z_lU_B(\beta)Z_l$).
- **Stop and ask Digonto** (global rules) if: any agent believes a locked M12 test or tolerance is wrong; the route-A/route-B agreement (X1, G3) fails on production code with no bug found; the M12 gate would need a shared-file edit; a decision of §9 is needed and not yet given at its decision point.
- Escalation counters as in the global rules (3 builder attempts / 2 tester rounds / physics check unexplained → fixer; fixer NOT FIXED – METHOD → planner).

## 9. Open decisions for Digonto (defaults are in force until he says otherwise)
- **Q1 — What is the magnetic layer at $j_{\max}=1$?** (a) *default*: the ordered product over the 16 classes (arXiv:2506.10945 structure); exact gates with angles linear in $\beta$; extra second-order "split error" ($0.675$ at $\beta=0.61$, $0.105$ at $0.23$), reported with every count. (b) the exact exponential $e^{-i\beta H_B}$: no split error, but needs about 245 fixed irrational basis rotations each way, is not angle-linear, cannot be Lean-certified with the present checker, and has no prototype. (c) both, (a) first. *Needed before step 12.7.*
- **Q2 — Pruning cap of the new evaluator.** Accept `PRUNE_FRACTION_J1 = 0.5` (§6 T2)? Alternative: keep $10^{-2}$ and extend the simulator with a tunable pruning threshold (shared-file edit + replay of all archives). *Needed before step 12.5 is committed; the default lets work continue.*
- **Q3 — Gauss criterion.** Accept the label-space Gauss residual (with the label/electric tie tested once on sample states) as the Gauss check of every $j_{\max}=1$ verdict? Alternative: an electric-basis residual on all 65 250 states per verdict (2.7 GB and minutes per circuit — not usable inside a compression loop).
- **Q4 — Rishon / quantum link model.** (a) *recommended*: not applicable — the model has no $j_{\max}$; keep the existing rows. (b) define a new, larger quantum link model (a higher representation of SU(4)/SO(5), or more rishon flavours) — a new model whose Hamiltonian and Gauss sector must first be specified by Digonto or taken from a paper he names. (c) the $\{5\}$-representation model of arXiv:2602.23213 — a different 5-state link, not a $j_{\max}=1$ analogue.
- **Q5 — Fuzzy gauge theory.** (a) *recommended*: not applicable; keep the existing rows. (b) a fuzzy model on another SO(5) irrep (the 5-dimensional vector irrep would give a 25-state link) — not worked out in arXiv:2308.05253; new research.
- **Q6 — Order.** Spin network → LSH → KS link basis (default, §1), with all three built before compression starts; or allow spin-network compression (M13) in parallel with the LSH build?

## 10. Expected cost
| step | wall time | peak memory |
|---|---|---|
| 12.1–12.3 reference | `counts(1.0)` 1.7 s; `class_hamiltonians` 1.6 s; `inner_target("step")` 3.8 s; largest electric state (130 321 components) 0.01 s (`scratch/planner/j1/timing_table.json`); the tests X1 and X4 that use them: 27 s | 0.25 GB for the production functions; 0.6 GB for the test process (independent $W$ of `_ref.py`) |
| 12.4–12.5 codec, evaluator | `inner_span` verdict 5 s per 50 000 CX; `physical` 16 s | 0.3 GB |
| 12.6–12.8 circuits | build 0.4 s; B1 1–6 s per class; B2 40 s; S1 44 s; S2 17 s | $<1$ GB |
| 12.9–12.10 metrics, results | `t_count` 1.5 s; `t_bar` 48 s; results script about 2 min | 0.3 GB |
| locked suite | not-slow 67 s at `-n 8`; slow 135 s single process | 0.6 GB / 1.0 GB |
Builder effort: 11 small steps; prototypes exist for all of them (402 lines in total).

## 11. Coordinator
Run `~/.claude/bin/acceptance-lock "prompts/500-jmax1-plan.md"`, reset the counters in `notes/STATUS.md`, add the row "jmax = 1 | 500–599 | prompts/500 | m12" to the plans table, put Q1–Q6 to Digonto, start step 12.0.
