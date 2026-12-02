# Research 403 — truncation $j_{\max}=1$: what it means for each of the five encodings, sizes, and what the existing machinery can and cannot do

- Date: 2026-12-02 · Author: planner (Claude Fable 5.2, high) · Git commit at writing: `e40e917` (branch `merge-desktop-tracks`, host omnicommander; tree: `docs/METHODS.md` modified and `tests/acceptance/m12/` untracked, both by this run).
- Prompt in force at writing: per-track plans of `notes/STATUS.md` (all $j_{\max}=\tfrac12$ milestones M0–M11 closed). This note feeds `prompts/500-jmax1-plan.md`, `docs/METHODS.md` §14 and the locked tests `tests/acceptance/m12/`.
- Related: `prompts/001-plaquette-five-encodings-plan.md`; `refs/su2_plaquette_truncations_encodings.md` §5 (Digonto's note; counts at $j_{\max}=1$); `reports/research/100-spinnet-m3-encoding-gauge-general-circuit.md`; `reports/research/400-lsh-model.md`; `reports/research/200-rishon-qlm-model-and-verification.md`; `reports/research/300-fuzzy-m9-research.md`; `reports/research/203-rishon-det-term-prune-cap.md` (precedent for an encoding-specific pruning cap).
- Prototypes (every "measured" number below; `coding` env: python 3.12, qiskit 2.5.2, numpy 2.5.2, scipy 1.18, sympy 1.14, pygridsynth 1.2.0; all through `tools/run-capped`, one thread):
  `scratch/planner/j1/proto_counts.py` → `proto_counts.json`; `proto_ref.py` → `proto_ref.json`; `proto_nnz.py` → `proto_nnz.json`; `proto_circuit.py` → `proto_circuit.json`; `scratch/planner/j1/shim/metrics_table.py` → `scratch/planner/j1/metrics_table.json`; `scratch/planner/j1/shim/wrong_targets.py` → `scratch/planner/j1/wrong_targets.json`; `scratch/planner/j1/shim/timing_table.py` → `scratch/planner/j1/timing_table.json`; prototype implementation of the whole M12 interface in `scratch/planner/j1/shim/proto/{exact,spinnet,spinnet_circuits,evaluate,metrics}.py` (served under the production names by `scratch/planner/j1/shim/shim_plugin.py`; `scratch/` is git-ignored, so these files are a local aid, not provenance for a report).

Words used below, once. *Inner label*: the eight quantum numbers $((j_b,j_r,j_t,j_l),(J_0,\dots,J_3))$ of the four inner links and the four corners. *Matching*: a symmetric matrix with at most one non-zero entry per column. *Class* $\sigma\in\{0,1\}^4$: one pair of adjacent spins per inner link ($\sigma_\ell=0$: $\{0,\tfrac12\}$, $\sigma_\ell=1$: $\{\tfrac12,1\}$). *Split error* (my label): $\|U_B-e^{-i\beta H_B}\|_2$ for the product-of-classes magnetic layer. *Flux cap*: a bound on the link flux $N_\ell=2j_\ell$. *G0* (my label): the baseline general circuit of §4.

## 0. Summary

1. **Sizes (three independent routes agree).** $65\,250$ physical states with fixed far ends, closed sector $3$; these are also the numbers in Digonto's note. The four corners form a ring, so the count is $\mathrm{Tr}\,M^4$ of a $3\times3$ integer matrix.
2. **The existing recoupling code (`exact.spinnet`, the 6j route B) already works at $j_{\max}=1$** and agrees with an independent electric-basis construction to $3\times10^{-15}$ up to basis signs. Nothing has to be invented for the Hamiltonian.
3. **New at $j_{\max}=1$: the plaquette operator is no longer a matching.** $e^{-i\beta H_B}$ is not a product of commuting two-level rotations. The literature's answer for qutrit links (arXiv:2506.10945) is to split the plaquette operator into $(d-1)^4=16$ terms, one per class, and Trotterise them. Each term is a matching again. This is a method choice with a physics consequence (an extra second-order error), so it is put to the user (Q1 in `prompts/500` §9) with the 16-class product as default.
4. **The existing evaluator does not scale** (it allocates dense $65\,250^2$ complex matrices, 68 GB). A block evaluator that works on the $650\times650$ inner target and the outer-pattern blocks does (prototype: 5 s, 0.3 GB per verdict).
5. **Encodings.** Spin network: defined, prototype general circuit verified (50 574 CX, 159 rotations, $T(10^{-6})=76\,276$). LSH: defined by a flux cap (sources below), 48 qubits. KS link basis: defined, 48 qubits, verification must be layered. Rishon/QLM and fuzzy: **no $j_{\max}$ exists in these models**; a "$j_{\max}=1$ version" would be a new model (options for the user: Q4, Q5).

## 1. Counts (`proto_counts.py`; the production-style `counts(1.0)` of the prototype takes 1.7 s, `scratch/planner/j1/timing_table.json`)

Route B enumeration (`su2plaq.exact.spinnet.labels(None, 1.0)`), an independent enumeration (now `tests/acceptance/m12/_ref.py::enumerate_counts`) and the transfer matrix agree:

| quantity | $j_{\max}=\tfrac12$ | $j_{\max}=1$ |
|---|---|---|
| physical states (far ends fixed) | 433 | 65 250 |
| closed sector | 2 | 3 |
| link-spin strings with support / with $\ge2$ states | 256 / 95 | 23 667 / 14 640 |
| far-end weighted dimension $\sum\prod_k(2j_{o_k}+1)$ | 17 362 | 33 083 923 |
| inner labels | 47 | 650 |
| outer spin patterns with support | 128 | 3281 |
| max. states per outer pattern | 17 | 152 |

Transfer matrix: $M_{j_pj_n}=\sum_{j_1,j_2}|T(j_p,j_n)\cap T(j_1,j_2)|$ ($T$ = set of total spins of two spins), $N=\mathrm{Tr}\,M^4$; $M=\big[\begin{smallmatrix}3&4&4\\4&7&6\\4&6&8\end{smallmatrix}\big]$ at $j_{\max}=1$, $\mathrm{Tr}M^4=65\,250$; $M=\big[\begin{smallmatrix}2&2\\2&3\end{smallmatrix}\big]$ at $\tfrac12$, $\mathrm{Tr}M^4=433$. Intermediate corner spins run to $J_c\le2j_{\max}=2$ (the Kogut–Susskind truncation cuts link spins only).

## 2. The plaquette operator at $j_{\max}=1$ (`proto_counts.py`, `proto_ref.py`)

- `K_inner(1.0)` (product of four $F$-symbols, arXiv:2304.02527 Eq. (2)): $650\times650$, real symmetric, 752 non-zero entries (376 pairs), 345 connected components with sizes $\{1{:}217,\,2{:}43,\,3{:}33,\,4{:}28,\,5{:}16,\,6{:}2,\,7{:}4,\,8{:}2\}$, 217 dark labels, 59 distinct eigenvalues (mostly irrational), $\|K\|_2=2\sqrt2$. At $j_{\max}=\tfrac12$ all components had size $\le2$ and the eigenvalues were $0,\pm\tfrac12,\pm1,\pm2$.
- Closed sector: the three loop states $j=0,\tfrac12,1$ form a chain with $H_B^{\rm closed}=-\big[\begin{smallmatrix}0&2&0\\2&0&2\\0&2&0\end{smallmatrix}\big]$ up to signs, eigenvalues $0,\pm2\sqrt2$ — the character rule $\mathrm{Tr}U\,\chi_j=\chi_{j-1/2}+\chi_{j+1/2}$ cut at $j=1$.
- Independent electric-basis check (`proto_ref.py`, 31 s, peak RSS 0.22 GB): link algebra from sympy Clebsch–Gordan coefficients, $W=\mathrm{Tr}(U_bU_rU_t^\dagger U_l^\dagger)$ on $14^4=38\,416$ inner states (160 000 non-zeros), 650 highest-weight label states. Result: $-(\Psi^{\mathsf T}W\Psi+\mathrm{h.c.})=DKD$ with a diagonal sign matrix $D$ (154 minus signs), residual $3.1\times10^{-15}$; spectra agree to $10^{-14}$; $W$ leaves the span by $1.8\times10^{-15}$.
- Electric storage (`proto_nnz.py`): the 65 250 states have $1.12\times10^8$ components in total (2.7 GB as key+amplitude), the largest 130 321. A dense $65\,250^2$ complex matrix is 68.1 GB; the dense inner electric block $38\,416^2$ is 23.6 GB. Neither is ever needed.

## 3. Options for the magnetic layer

| | S: ordered product over 16 classes (default) | E: exact $e^{-i\beta H_B}$ |
|---|---|---|
| definition | $U_B=U_{15}\cdots U_0$, $U_s=e^{-i\beta\,\Pi_\sigma H_B\Pi_\sigma}$ | $e^{-i\beta H_B}$ |
| source | arXiv:2506.10945: $\mathcal X_{xy}$ between adjacent levels, 16 strings for $d=3$, Eq. (7) product, Fig. 3 caption (ordering = extra Trotter error) | generalises the $j_{\max}=\tfrac12$ target literally |
| structure | each factor a matching (8–128 pairs); angles $c\,\beta$, $c\in\mathbb Q\cdot\{1,\sqrt2,\sqrt3,\sqrt6\}$ | 128 non-trivial blocks of size 2–8 to diagonalise: about 245 fixed irrational Givens rotations each way |
| error vs. $e^{-i\beta H_B}$ | second order: $0.105$ / $0.675$ / $1.465$ at $\beta=0.23$ / $0.61$ / $1.0$; slope $1.9994$ | none |
| Trotter order of the step | still first order in $H$ | first order |
| angle-linear, Lean-checkable | yes (five Laurent variables) | no (eigenvalues outside $\mathbb Q(\sqrt2,\sqrt3)$, constant angles) |
| prototype | built and verified | not built |

Measured for S: all $\binom{16}{2}=120$ class pairs fail to commute; pairs per class in the order $s=\sigma_b+2\sigma_r+4\sigma_t+8\sigma_l$: $8,8,8,16,8,8,16,32,8,16,8,32,16,32,32,128$ (sum 376); 28 distinct $|$couplings$|$; 135 (class, signed value) combinations. The split error at the nominal $\beta=0.61$ is of order one. That is not a defect of the circuit — the electric/magnetic Trotter error of the step at the nominal angles is of order one too — but every table must quote it, and a physics run would use small $\beta$ or a symmetrised order. A hybrid (exact inside each component, which needs E-type rotations) was not examined further.

## 4. Spin-network register and baseline circuit G0 (`proto_circuit.py`, `shim/proto/spinnet_circuits.py`)

Register (thermometer code, two qubits per label; low bits = the $j_{\max}=\tfrac12$ register): 16 data + 16 outer qubits. Compare Digonto's note §5: 36 qubits with $\lceil\log_2 3\rceil$/$\lceil\log_2 5\rceil$ bits; here the corner needs 2 bits, not 3, because the parity of $2J_c$ is fixed by the two inner links (32 qubits).

G0 per class: frame of three CX on the toggle bits; one condition flag; one flag per distinct signed coupling value, each the XOR of 12-control Toffolis (one per pair) built from relative-phase Toffolis (arXiv:1508.03273); `h`, Walsh walk on the frame qubit (arXiv:1306.3991), `h`; uncompute. Measured (`metrics_table.json`, `proto_circuit.json`):

| circuit | CX | rotations | $T_{\rm fixed}$ | $T(10^{-6})$ | depth | qubits (ancillas) |
|---|---|---|---|---|---|---|
| $U_E(0.37)$ | 0 | 8 | 0 | 520 | 1 | 16 (0) |
| $U_B(0.61)$ | 50 574 | 151 | 66 160 | 75 756 | 88 384 | 45 (29) |
| step | 50 574 | 159 | 66 160 | 76 276 | 88 384 | 45 (29); 61 with outer |

$\bar T(\text{step})=76\,176\pm15$ (mean ± standard error, 20 locked pairs; range 76 012–76 288). Verification on the project's sparse simulator: block error $3.2\times10^{-12}$, $3.1\times10^{-12}$, $3.1\times10^{-12}$ at $(0.37,0.61)$, $(0.91,0.23)$, $(1.70,1.00)$; leak 0; certified pruning bound $1.7\times10^{-11}$; 5 s and 285 MB per verdict. For scale: the $j_{\max}=\tfrac12$ spin-network general step had 480 CX. G0 is deliberately naive (one ladder per pair); it exists to have a certainly-correct starting point.

Wrong-target sizes used by the rejection tests (`wrong_targets.json`, spectral norm after the best global phase): product vs. exact exponential $0.105$ / $0.675$ / $1.465$; $\beta\to-\beta$: $1.19$ / $1.99$ / $2.00$; reversed class order: $0.21$ / $1.24$ / $2.00$ (at $\beta=0.23$ / $0.61$ / $1.0$); $U_EU_B$ instead of $U_BU_E$ at the nominal pair: $1.93$; single class, $\beta\to-\beta$: $\ge1.59$.

## 5. Evaluator

`evaluate.evaluator.evaluate` builds dense `dim × dim` arrays: impossible at 65 250. The physical operator of a circuit that is diagonal on the outer register is block-diagonal in the outer pattern, and the target block is the restriction of the inner target, so the norms of METHODS §6 are maxima over blocks of size $\le152$ (prototype `shim/proto/evaluate.py`; equations in METHODS §14.6). Gauss check: label-space residual $r_G=\max_k\|(1-\Pi_{\rm phys})U\psi_k\|$, with $g\le4r_G$ for the electric-basis residual; the label/electric tie is tested separately on sample states (M12-G2, G3) because building all 65 250 electric states per verdict would cost 2.7 GB and minutes. Pruning cap: the old safety-net cap ($10^{-2}$ of the tolerance) is below what a 28 000-gate exact circuit accumulates in the certified bound ($1.7\times10^{-11}$), so the $j_{\max}=1$ evaluator uses $0.5$; the bound stays inside the judged error. Simulator limit: 62 qubits. Shared evaluator files (21, `provenance.code_hash` `99663fa6…3e37`) are not edited at M12, so no archive entry goes stale.

## 6. What $j_{\max}=1$ means per encoding (sources opened and read)

- **Spin network.** Same labels with $j\le1$; Zache, González-Cuadra, Zoller, arXiv:2304.02527 (Eq. (2) for the plaquette matrix elements; qudit register per link/vertex). Register choice: §4.
- **LSH.** Raychowdhury, Stryker, arXiv:1912.06133, Sec. III (loop numbers from Schwinger bosons; KS cutoff ⇔ occupation cutoff). Davoudi, Raychowdhury, Shaw, arXiv:2009.11802, Sec. III: "we impose $J_L,J_R\le J_{\max}$ and denote the cutoff as $\Lambda=2J_{\max}$"; Sec. III.D: with a cutoff the LSH space keeps the configurations with $0\le N_{L/R}(x)\le\Lambda$, in one-to-one correspondence with the angular-momentum basis (1+1 dimensions with matter; used here only for the form of the cutoff). So: flux cap $N\le2$ on physical legs, loop numbers in $\{0,1,2\}$, 14 valid codes per point-split site ($\#\{(a,b,c):a+c\le2,\ a+b\le2\}=9+4+1$), 24+24 qubits. A uniform cap on the loop numbers would be a different truncation.
- **KS link basis** (generalisation of the twelve-qubit register of `refs/paulo/`): 14 states per link; fields $(j,m_L,m_R)$; Digonto's note §5 lists 48 qubits for the "full electric" register.
- **Rishon / quantum link model.** Brower, Chandrasekharan, Wiese, arXiv:hep-th/9704106, Sec. 4, Eqs. (4.5)–(4.7): the determinant term is non-zero only "with exactly $\mathcal N=N$ fermionic rishons on each link" — for SU(2) the 6-dimensional link of M5. The link dimension is fixed by the model; there is no $j_{\max}$. Larger links = other representations of the embedding algebra (Sec. 2: any representation of SU(2N); Ludwig, Jakobs, Urbach, arXiv:2602.23213: $\{5\}$ of SO(5), target recovered "by dimensional reduction" or $N_r\to\infty$, "larger representations of SO(5)" as outlook). D-theory review: Brower et al., arXiv:hep-lat/0309182. None of these is "the QLM at $j_{\max}=1$"; each is a new model with its own Hamiltonian and Gauss sector.
- **Fuzzy.** Alexandru et al., arXiv:2308.05253, Sec. III: the construction is given for an irrep of SO(5), worked out for the four-dimensional spinor irrep, Eqs. (30)–(31): "a 16-dimensional Hilbert space (per link)". SU(2)$\times$SU(2) content $2(0,0)\oplus2(\tfrac12,\tfrac12)\oplus(1,0)\oplus(0,1)$ (METHODS-fuzzy F2): no $(1,1)$, i.e. no KS $j=1$ states. A link space built on the five-dimensional vector irrep (25 states) would contain $(1,1)$ by my own branching arithmetic ($5\to(\tfrac12,\tfrac12)\oplus(0,0)$, squared), but the paper does not work it out; it would be new research, not a truncation step.

## 7. Lean (feasibility only)

`decide` for $\mathrm{Tr}M^4=65\,250$ and label counts: trivial. $K$ entries: signed square roots of rationals in $\mathbb Q(\sqrt2,\sqrt3)$. Circuit certificates for option S: Laurent polynomials in five variables ($z_\alpha$ and $e^{i\beta c/18}$ for $c\in\{1,\sqrt2,\sqrt3,\sqrt6\}$) — a checker and exporter extension; G0 itself (about $2\times10^5$ lowered gates × 650 inputs) is too large for exact replay, compressed circuits of a few thousand gates are not. Option E is not certifiable with this checker.

## 8. Validation of the locked tests against the prototype

`PYTHONPATH=scratch/planner/j1/shim tools/pytest-safe -p shim_plugin -n 8 -q -m "not slow" tests/acceptance/m12`: 42 passed, 3 failed (the three `test_M12_R1_results_files` cases: results files do not exist yet), 67 s. `tools/run-capped python scratch/planner/j1/shim/run_rss.py -m slow tests/acceptance/m12`: 4 passed, 135 s, peak RSS 988 MB (single process). The same with `-m "not slow"`: 42 passed, 3 failed (R1), 189 s, peak RSS 605 MB. Without the shim (`tools/pytest-safe -n 8 -q -m "not slow" tests/acceptance/m12`): 7 passed (reference locks C3, X1, X2 ×3, G1, H1), 38 failed with the PENDING message or the missing-file message, 4 s; the 4 slow cases are PENDING too. `pytest --collect-only -q tests/acceptance`: 456 tests, no errors.

## 9. Not done / uncertain

- Option E was not prototyped; its gate estimate (245 Givens rotations each way) is a count of block dimensions, not a circuit.
- No LSH or KS-link circuit was prototyped at $j_{\max}=1$; their qubit counts are register arithmetic. The KS-link verification cost estimate ($2.5\times10^7$ amplitudes for 38 416 inputs) is an upper estimate from the label-state sizes.
- The pruning bound grows with gate count; a correct circuit about five times larger than G0 would exceed $10^{-10}$ on the bound alone (plan §8 says what to do then).
