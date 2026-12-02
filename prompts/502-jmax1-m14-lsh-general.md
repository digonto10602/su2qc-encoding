# 502 — M14: loop-string-hadron (LSH) encoding at $j_{\max}=1$: register, codec, transcoder, general circuit

- Date: 2026-12-02. Planner (Fable). Git commit at writing: `26d3dc2` (branch `merge-desktop-tracks`).
- Plan in force for the $j_{\max}=1$ phase: `prompts/500-jmax1-plan.md` (M12, spin network), `prompts/501-jmax1-m13-spinnet-compression.md` (M13), and this plan (M14). M13 and M14 run in parallel (user decision Q6 of 2026-12-02).
- Research note: `reports/research/404-jmax1-m13-m14-compression-lsh.md`. Earlier: `reports/research/403-jmax1-definitions-feasibility.md`, `reports/research/400-lsh-model.md`.
- Methods: `docs/METHODS.md` §14.8(a) (definition), §14.11 (new, this plan); `docs/METHODS-lsh.md` L1–L8 ($j_{\max}=\tfrac12$).
- Locked tests: `tests/acceptance/m14/` (41 tests, 5 of them slow).

Jargon used below, once. *LSH* (loop-string-hadron) = the formulation of SU(2) lattice gauge theory by Raychowdhury and Stryker in which every three-legged lattice site carries three non-negative integers, the *loop numbers*; *flux* $N$ of a leg = the sum of the two loop numbers that pass through it, equal to twice the spin on that leg; *Abelian Gauss law* (AGL) = the condition that the two ends of a link carry the same flux; *thermometer code* = the two-bit code $0\to00$, $1\to01$, $2\to11$ of a three-valued number; *transcoder* (our label, as at $j_{\max}=\tfrac12$) = a reversible classical circuit that rewrites one encoding's code of a state into another encoding's code of the same state; *wrap* (our label) = conjugate a circuit of the other encoding by the transcoder; *inner label* / *class* / *split error* as in METHODS §14.

## 1. Trigger

The user decided on 2026-12-02 (answers to `prompts/500` §9): Q1 the magnetic layer is the ordered product over the 16 classes and the split error is reported beside every count; Q2 `PRUNE_FRACTION_J1 = 0.5`; Q3 the Gauss check in label space is accepted; Q4/Q5 rishon and fuzzy have no $j_{\max}=1$ version (their rows stay as they are); Q6 the order is spin network → LSH → Kogut–Susskind link basis, with M13 in parallel to M14. `prompts/500` §9 is therefore closed; nothing else in 500 changes.

State: M12 steps 12.0–12.10 are committed (`484d3c8`, `26d3dc2`; `reports/tests/455`, `456`). The modules `src/su2plaq/j1/{exact,spinnet,evaluate,metrics,spinnet_circuits}.py` exist and are used here **unmodified**.

## 2. What M14 delivers

1. The LSH model at $j_{\max}=1$ (site codes, counts, plaquette operator from loop-number arithmetic) with the proof-by-test that it is the same operator as the spin-network one.
2. The 24 + 24 qubit register and its codec (`lsh_j1`).
3. The transcoder to the spin-network code and its inverse.
4. General circuits: electric layer (native), class factor, magnetic layer, Trotter step (wrapped spin-network general circuit G0), verified by the M12 block evaluator on all valid codes.
5. CX and T counts, $\bar T$, results files `results/j1/lsh/{UE,UB,step}.json`.

Not in M14: compression of the LSH step (a later milestone, after M13 has shown what the loop can do at this size), a native LSH magnetic circuit, Lean.

## 3. Method

### 3.1 Model and truncation

Geometry and pairing as `docs/METHODS-lsh.md` L1–L2: each four-valent corner $c$ of the plaquette is split into an *in* site with legs $(p(c),n(c),v)$ — the two inner links at the corner, $(p,n)=(l,b),(b,r),(r,t),(t,l)$ for $c=0..3$, and a virtual link $v$ — and an *out* site with legs (outer 1, outer 2, $v$). A site with legs $(1,2,3)$ has loop numbers $\ell=(\ell_{12},\ell_{23},\ell_{31})$ and

$$N_1=\ell_{31}+\ell_{12},\quad N_2=\ell_{12}+\ell_{23},\quad N_3=\ell_{23}+\ell_{31},\qquad j_i=\tfrac12N_i,\qquad \ell_{12}=j_1+j_2-j_3\ \text{(cyclic)}.$$

Truncation (METHODS §14.8(a); Davoudi, Raychowdhury, Shaw, arXiv:2009.11802, Sec. III and III.D; Raychowdhury, Stryker, arXiv:1912.06133, Sec. III.B): a **flux cap** $N\le2j_{\max}=2$ on the two physical legs of every site. The virtual leg is not capped ($N_3\le4$ follows). This is not a cap on the loop numbers.

Counts (planner prototype `scratch/planner/j1/lsh/proto_lsh_counts.py`, commit `837ceae`; all recomputed in the locked tests):

| quantity | value |
|---|---|
| valid site codes (triples with $N_1,N_2\le2$) | 14 (3, 4, 4, 2, 1 of them at $N_3=0..4$) |
| inner codes (four in-sites + AGL on the inner links) | 650 |
| physical codes (in + out sites, AGL on inner and virtual links) | 65 250 |
| distinct outer-register patterns | 19 144 |
| inner codes under a uniform cap $\ell\le1$ (a different truncation) | 82 |
| inner codes under flux cap 1 ($j_{\max}=\tfrac12$) | 47 |

The 14 site codes are in bijection with the spin triples $(j_1,j_2,J)$, $j_1,j_2\le1$, that satisfy the triangle rule; e.g. $(1,1,0)\leftrightarrow\ell=(2,0,0)$, which a uniform cap $\ell\le1$ would lose.

### 3.2 Register (`lsh_j1`)

Data register `d[0..23]`, outer register `o[0..23]`, thermometer code per loop number:

$$\texttt{d[3c+k]}=[\ell_k(c)\ge1],\qquad \texttt{d[12+3c+k]}=[\ell_k(c)=2],\qquad k=0,1,2\leftrightarrow(\ell_{pn},\ell_{nv},\ell_{vp})\ \text{of the in site of corner }c,$$

and the same for the out sites on `o` with $k\leftrightarrow(\ell_{12},\ell_{2v},\ell_{v1})$. The low 12 bits of each register are exactly the $j_{\max}=\tfrac12$ LSH register (METHODS-lsh L2): the 47 labels with all $j\le\tfrac12$ have codes $<4096$ equal to the old codes. Every physical state is one computational-basis code on 48 qubits. Label order everywhere: `exact.spinnet.inner_labels(1.0)` (650) and `exact.spinnet.labels(None, 1.0)` (65 250), the same as `spinnet_j1`, so the $650\times650$ targets of `j1.exact.inner_target` are the targets of this encoding without any permutation.

### 3.3 Plaquette operator in LSH variables

Dressed ladder factors (the factorisation table of arXiv:1912.06133, quoted in METHODS-lsh L4), $S=\ell_{12}+\ell_{23}+\ell_{31}$, legs $(1,2)=(p,n)$:

$$\mathcal L^{++}|\ell\rangle=\sqrt{(\ell_{12}+1)(S+2)}\,|\ell_{12}+1\rangle,\qquad \mathcal L^{--}|\ell\rangle=\sqrt{\ell_{12}(S+1)}\,|\ell_{12}-1\rangle,$$
$$\mathcal L^{+-}|\ell\rangle=-\sqrt{(\ell_{31}+1)\,\ell_{23}}\,|\ell_{31}+1,\ell_{23}-1\rangle,\qquad \mathcal L^{-+}|\ell\rangle=-\sqrt{\ell_{31}(\ell_{23}+1)}\,|\ell_{31}-1,\ell_{23}+1\rangle,$$

vertex factor $=\langle\ell'|(N_n+1)^{-1/2}\,\mathcal L^{\sigma_p\sigma_n}\,(N_p+1)^{-1/2}|\ell\rangle$ with $N_p$ read on $|\ell\rangle$ and $N_n$ on $|\ell'\rangle$. With the $2\times2$ vertex matrices `VERTEX` of `su2plaq.lsh.operators` (signs of the loop $U_bU_rU_t^\dagger U_l^\dagger$),

$$\mathcal P=\sum_{i_0..i_3\in\{0,1\}}\ \prod_{c=0}^{3}\big[\texttt{VERTEX}_c\big]_{i_c\,i_{c+1}},\qquad K_{\rm LSH}=-(\mathcal P+\mathcal P^{\mathsf T}),$$

every term that leaves the flux cap dropped. The existing functions `lsh.operators.ladder_amplitude` and `VERTEX` are general in the loop numbers and are reused. Measured: $\max|K_{\rm LSH}-K_{6j}|=1.8\times10^{-15}$ **entry by entry** (no sign gauge), 752 non-zero entries, on the 650 codes (`proto_lsh_model.py`). The ladder formulas at loop numbers up to 2 are checked against Schwinger-boson operators in the Fock space of a site by the locked test M14-K1 (56 cases), so they are not taken on trust.

### 3.4 Transcoder

Per in site write $X=\ell_{pn}$, $Y=\ell_{nv}$, $Z=\ell_{vp}$ (thermometer pairs $(x_1,x_2)$ etc.). Then $N_p=Z+X$, $N_n=X+Y$, $N_v=Y+Z=2J_c$. The spin-network code needs, per corner, the link bits $[N_n\ge1],[N_n=2]$ and the corner bits $[\lfloor J_c\rfloor\ge1],[\lfloor J_c\rfloor=2]$ (METHODS §14.4). In-place steps, each a reversible map on valid codes:

1. $Z\leftarrow X+Z$ (now $Z=N_p\le2$);
2. $X\leftarrow X+Y$ (now $X=N_n\le2$);
3. $Y\leftarrow\lfloor J_c\rfloor=\big\lfloor\tfrac12(Y+Z_{\rm old})\big\rfloor=Y-[N_n>N_p]+[N_n=0\wedge N_p=2]$ (checked case by case: $Y>Z_{\rm old}$ gives $Y-1$; $Y=Z_{\rm old}$ gives $Y$; $(Y,Z_{\rm old})=(0,2)$, i.e. $N_n=0,N_p=2$, gives $Y+1$; $(0,1)$ and $(1,2)$ give $Y$); the comparison bit $g=[N_n>N_p]$ is computed into one ancilla and uncomputed;
4. after all four sites: the $Z$ pair of site $c$ holds $N_p(c)=N_n(c-1)$ (the AGL on the inner link), which is the $X$ pair of site $c-1$: two `cx` per site zero it.

Result: spin-network data bit $s$ sits on LSH data wire

$$\texttt{SN\_WIRE}=(0,3,6,9,\ 1,4,7,10,\ 12,15,18,21,\ 13,16,19,22),$$

and the eight spare wires $(2,5,8,11,14,17,20,23)$ and the ancilla are $|0\rangle$. Gate list of the prototype for one site (thermometer adders from Toffolis; `rccx` = relative-phase Toffoli, Maslov, arXiv:1508.03273, used only in compute/uncompute pairs):

```
ccx(x1,z1,z2); cx(x1,z1); ccx(x1,z2,z1); cx(x2,z2)      # Z <- X + Z
ccx(y1,x1,x2); cx(y1,x1); ccx(y1,x2,x1); cx(y2,x2)      # X <- X + Y
x(z1); x(z2); cx(x2,x1); rccx(x1,z1,g); rccx(x2,z2,g)   # g = [N_n > N_p]
ccx(g,y2,y1); cx(g,y1); ccx(g,y1,y2)                    # Y <- Y - 1 if g
rccx(x2,z2,g); rccx(x1,z1,g); cx(x2,x1); x(z2); x(z1)   # uncompute g
x(x1); ccx(x1,z2,y1); x(x1)                             # Y <- Y + 1 if N_n = 0 and N_p = 2
```
then `cx(d[3((c-1)%4)], d[3c+2])` and `cx(d[12+3((c-1)%4)], d[12+3c+2])` for $c=0..3$.

Measured (`proto_lsh_circuit.py`): all 650 codes mapped exactly with one common phase; 252 CX, 260 fixed T, 0 rotations, 1 ancilla, depth 273. This construction is the planner's own (no literature source); its correctness rests on the exhaustive test M14-T1. The builder may use any other circuit that passes T1.

Difference to $j_{\max}=\tfrac12$: there the third bit of a site was a site-local invariant (METHODS-lsh L8); here the redundant quantity $N_p(c)$ is fixed by the neighbouring site, so step 4 is non-local. A site-local residual does not exist (14 site codes carry $N_p$, $N_n$, $J$ independently).

### 3.5 Circuits

- **Electric layer, native.** For a link with $N=a+b\le2$ ($a,b$ the two loop numbers through it, thermometer bits $a_1,a_2,b_1,b_2$): $j(j+1)=\tfrac34(a_1+b_1)+\tfrac54(a_2+b_2)+\tfrac12a_1b_1$ (values $0,\tfrac34,2$ for $N=0,1,2$; both ways of making $N=2$ give 2). Per inner link $n(c)$: `p(-3α/4)` on the two low bits, `p(-5α/4)` on the two high bits, `cp(-α/2)` between the low bits. 16 phase gates + 4 controlled phases = 8 CX, 28 rotations, no ancilla. Outer row (separate, `include_outer_electric=True`): the same on the legs 1 and 2 of the out sites.
- **Class factor, magnetic layer, step:** $T^\dagger\,C_{\rm sn}\,T$ with $C_{\rm sn}$ the M12 circuit `j1.spinnet_circuits.build_class / build_UB / build_step` **without** its outer register, its data qubit $s$ placed on wire `SN_WIRE[s]`, its ancillas on the ancilla register (the transcoder's ancilla is shared). The step is wrapped as a whole (one $T$, one $T^\dagger$), so its electric layer is the spin-network one inside the wrap.
- `with_outer=True` adds the idle register `o[24]` between `d` and the ancillas; no gate touches it.

Measured (prototype, commit `26d3dc2`, `scratch/planner/j1/lsh/proto_m14_results.py`):

| circuit | CX | $N_{\rm rot}$ | $T_{\rm fixed}$ | $T(10^{-6})$ at (0.37, 0.61) | $\bar T$ (20 pairs) | qubits | `total_error` |
|---|---|---|---|---|---|---|---|
| transcoder | 252 | 0 | 260 | 260 | — | 25 | exact map |
| `UE` (native) | 8 | 28 | 0 | 1 832 | $1760.0\pm6.6$ | 24 | $5.0\times10^{-16}$ |
| `UB` | 51 078 | 151 | 66 680 | 76 276 | $76\,193.2\pm14.9$ | 53 | $1.35\times10^{-11}$ |
| `step` | 51 078 | 159 | 66 680 | 76 796 | $76\,696.4\pm15.1$ | 53 | $2.06\times10^{-11}$ |

(step = spin-network step 50 574 CX + $2\times252$; the transcoder is 1.0 % of the CX count. Split error of the target at $\beta=0.61$: 0.675, as for `spinnet_j1`.)

### 3.6 Verification

`j1.evaluate.evaluate_j1(qc, LSHJ1(), target)` **unmodified**, method `inner_span` (chosen automatically when no outer qubit is read): the 650 inner codes are run, `total_error` $\le10^{-10}$, Gauss residual $\le10^{-10}$, ancilla weight $\le10^{-20}$ (METHODS §6, §14.6). Why this covers all 65 250 physical states: the circuit touches no outer qubit, the target is block-diagonal in the outer pattern and every block is a restriction of the $650\times650$ inner target (METHODS §14.2, §14.6).

Two facts about the evaluator that the builder and the tester must know:

- In `inner_span` mode the evaluator takes from the encoding object `inner_codes()`, `n_data`, `layout_of`, `inner_labels()` and — for the span-leak and Gauss bounds — the distinct admissibility masks, which `_blocks` computes from the **outer spins** of `full_labels()`. The dictionary key `code >> 16` in `_blocks` is wrong for a 24-qubit data register, but only the keys are affected, not the masks; the set of distinct masks is the same as for `spinnet_j1`. Measured: wrapped step accepted with `block_error` $3.3\times10^{-12}$, `dropped_total` $1.7\times10^{-11}$, and every wrong target rejected with error $>10^{-3}$.
- The method `physical` (and any circuit that reads an outer qubit) uses the bit positions `code >> 16` and is **not valid** for `lsh_j1`. It must not be used in M14. The circuit with the outer register has $24+24+29=77$ qubits, beyond the 62-qubit key of the sparse simulator, so it is never simulated: test M14-S2 proves instead that it is gate for gate the verified circuit with 24 idle wires inserted. The outer electric row (48 qubits, diagonal) is checked directly on all 65 250 codes (M14-E2).

Files that M14 must not edit: `src/su2plaq/j1/{exact,spinnet,evaluate,metrics,spinnet_circuits}.py`, `src/su2plaq/exact/spinnet.py`, everything under `src/su2plaq/j1/compress/` (M13), and the 21 shared evaluator files (`provenance.EVALUATOR_FILES`). No additive import into those files is needed either: the new modules import them, not the other way round. Reason beyond ownership: four of those files are inside the code hash that stamps the M13 archive (`prompts/501` §2.2); an edit during the M13 loop would make every archive entry stale.

## 4. Interface (the builder creates stubs raising `NotImplementedError` first)

`src/su2plaq/j1/lsh.py`
```python
FLUX_CAP = 2; N_DATA = 24; N_OUTER = 24
VALID_SITES: tuple                                  # the 14 loop-number triples
def site_flux(l) -> tuple                           # (N_1, N_2, N_3)
def site_valid(l) -> bool                           # min(l) >= 0 and N_1 <= 2 and N_2 <= 2
def site_loops(j1, j2, j3) -> tuple                 # loop numbers of a spin triple
def inner_codes_sorted() -> np.ndarray              # the 650 data codes, ascending, integer dtype
def K_lsh() -> np.ndarray                           # 650 x 650, order of inner_codes_sorted(), from loop arithmetic only
def is_physical_code(code: int) -> bool             # 48-bit code: thermometer rule, site validity, AGL on inner and virtual links
class LSHJ1:                                        # duck-typed like j1.spinnet.SpinNetJ1
    name = "lsh_j1"; jmax = 1.0; n_data = 24; n_outer = 24
    def inner_labels(self) -> list                  # == exact.spinnet.inner_labels(1.0)
    def inner_codes(self) -> np.ndarray             # int64, label order
    def code_of_label(self, label) -> int           # inner (4 spins) or full (12 spins) label
    def label_of_code(self, code) -> label | None   # inverse on the 650 data codes, None otherwise
    def full_labels(self) -> list                   # == exact.spinnet.labels(None, 1.0)
    def physical_codes(self) -> np.ndarray          # 65 250 int64, order of full_labels()
    def inner_target(self, kind, alpha=None, beta=None, sigma=None) -> np.ndarray   # == j1.exact.inner_target
    def layout_of(self, qc) -> Layout               # registers by name: d -> data, o -> outer, others -> ancilla
```
`src/su2plaq/j1/lsh_circuits.py`
```python
SN_WIRE: tuple                                      # 16 distinct data wires; spin-network bit s -> wire SN_WIRE[s]
def transcoder(inverse=False, with_outer=False) -> QuantumCircuit        # d[24] (+ o[24]) + ancillas
def wrap_spinnet(sn_qc, with_outer=False) -> QuantumCircuit              # ValueError if sn_qc has a register "o"
def build_UE(alpha, with_outer=False, include_outer_electric=False)      # ValueError: include_outer_electric without with_outer
def build_class(sigma, beta, with_outer=False)      # sigma = (s_b, s_r, s_t, s_l)
def build_UB(beta, with_outer=False)
def build_step(alpha, beta, with_outer=False)
```
`scripts/m14_results.py` → `results/j1/lsh/{UE,UB,step}.json` (format of `scripts/m12_results.py`, `encoding="lsh_j1"`, `metrics.logical.qubits = qc.num_qubits`, `ancilla = qubits - 24`, `extra.transcoder = {cx, t_fixed, n_rot, ...}`, `extra.outer_register_simulated = false`, `extra.split_error_nominal`).

Existing code used as is: `su2plaq.lsh.operators` (`ladder_amplitude`, `VERTEX`, `CORNER_PN`, `CORNER_OUT`), `su2plaq.exact.spinnet`, `su2plaq.j1.exact`, `su2plaq.j1.evaluate.evaluate_j1`, `su2plaq.j1.metrics` (`t_count`, `t_bar`), `su2plaq.j1.spinnet_circuits`, `su2plaq.metrics.logical.logical_metrics`, `su2plaq.evaluate.sparse_sim`.

## 5. Steps

Run tests with `tools/pytest-safe -n 8 -m "not slow" tests/acceptance/m14 -k <id>`; never bare `pytest -n auto`. After each step `graphify update .`.

| step | work | done-check (acceptance ids that must turn green) |
|---|---|---|
| 14.0 | stubs of §4 | `pytest --collect-only -q tests/acceptance` clean (527 tests); m14 fails only as `PENDING` (or "missing results file" for R1); `M14_H1`, `M14_K1` pass already |
| 14.1 | site model, `inner_codes_sorted` | `test_j1_lsh_model.py::test_M14_C1_site_codes_and_counts` |
| 14.2 | `K_lsh` | `test_j1_lsh_model.py::test_M14_X1_plaquette_from_loop_arithmetic` (and `test_M14_K1_ladder_factors_from_prepotentials` stays green) |
| 14.3 | `LSHJ1`, `is_physical_code` | `test_j1_lsh_codec.py::test_M14_K2_inner_codec`, `::test_M14_K3_physical_codes_gauss_law_and_layout`, `::test_M14_H1_shared_evaluator_files_untouched`, `test_j1_lsh_model.py::test_M14_X2_targets_in_lsh_variables` |
| 14.4 | `transcoder`, `SN_WIRE` | `test_j1_lsh_circuits.py::test_M14_T1_transcoder` |
| 14.5 | `build_UE` (native, outer row) | `::test_M14_E1_electric_layer[0.37]`, `[0.91]`, `::test_M14_E2_outer_electric_row` |
| 14.6 | `wrap_spinnet`, `build_class` | `::test_M14_W1_wrap_spinnet`, `::test_M14_B1_class_factor[0]`…`[15]`, `::test_M14_V1_evaluator_is_discriminating_for_this_encoding` |
| 14.7 | `build_UB`, `build_step` | `::test_M14_B2_magnetic_layer[0.61]`, `::test_M14_S1_step[0]`, `::test_M14_S2_skeleton_angles_and_outer_register`; slow: `B2[0.23]`, `B2[1.0]`, `S1[1]`, `S1[2]` |
| 14.8 | counts | `test_j1_lsh_metrics.py::test_M14_M1_counts_bounded_by_spinnet_plus_two_transcoders`; slow: `::test_M14_M2_t_bar_over_locked_angle_set` |
| 14.9 | `scripts/m14_results.py`, run it on a clean commit through `tools/run-capped` | `::test_M14_R1_results_files[UE]`, `[UB]`, `[step]` |
| gate | tester `full` (m0..m14 that exist, unit tests, `acceptance-check`), auditor, benchmark (build time of `lsh_circuits.build_step`, evaluator time per verdict), tag `milestone-14` | all of the above |

Unit tests (builder, `tests/unit/`): at least the site adder steps of the transcoder on all 14 site codes, and `wrap_spinnet` qubit mapping on a hand-made circuit.

## 6. Acceptance tests and tolerances

| id | what | tolerance | justification |
|---|---|---|---|
| C1, K2, K3 | counts, codes, Gauss-law set | exact integers | enumeration |
| K1 | ladder factors vs Fock space (56 cases) | $10^{-12}$ | float64 overlaps of states with at most 4 bosons per mode; measured $\le2\times10^{-15}$ |
| X1 | $K_{\rm LSH}$ vs `_ref.plaquette()` vs $K_{6j}$, entry by entry | $10^{-12}$ | sums of at most 16 products of four square roots; measured $1.8\times10^{-15}$ |
| X1 | $\|K\|_2=2\sqrt2$ | $10^{-10}$ | eigenvalue routine |
| X2 | targets from LSH variables vs `inner_target` | $10^{-10}$ | two independent matrix exponentials (project rule, `prompts/500` §6 T3); measured $\le5\times10^{-15}$ |
| T1 | transcoder image and common phase | exact keys; amplitudes $10^{-12}$ | a classical reversible circuit has unit amplitudes; `rccx` phases must cancel in pairs |
| T1 | cost guard CX $\le600$, ancillas $\le4$, no rotation | — | prototype 252 CX, 1 ancilla; the guard keeps $2\,{\rm CX}_T$ below 2.5 % of the 50 574 CX step so that the general row stays a statement about the step; a rotation in a permutation circuit would add synthesis error for nothing |
| E1 | native electric layer; CX $\le16$, rotations $\le40$ | `total_error` $\le10^{-10}$; single-link phases $10^{-12}$ | exact-angle rule (METHODS §6); guard = "native, not wrapped" (wrapping costs 504 CX); prototype 8 CX, 28 rotations |
| E2 | outer electric row on all 65 250 codes | $10^{-12}$ per amplitude | product of at most 56 unit phases in float64 |
| W1, B1, B2, S1, V1 | evaluator verdicts | `total_error` $\le10^{-10}$, Gauss $\le10^{-10}$, ancilla $\le10^{-20}$; rejections with `block_error` $>10^{-3}$ | METHODS §6; wrong targets differ by $\ge0.1$ (split error 0.105 at the smallest $\beta$) |
| B1 | direct $650\times650$ block | $10^{-10}$, leak weight $10^{-12}$ | as M12-B1 |
| B1, S2 | angle-linear rotations | $10^{-9}$ (ratio / linear prediction) | angles are float64 products of $\beta$ with constants, relative rounding $10^{-15}$; as M12 |
| V1 | $10^{-6}$ phase perturbation rejected with error in $(10^{-7},2\times10^{-6})$ | — | $2\sin(\theta/4)=5\times10^{-7}$ for one phase $\theta$ on one bit after the best global phase: shows that the tolerance is not vacuous for this encoding object |
| M1 | CX $\le$ CX$_{\rm sn}+2\,$CX$_T$, $T_{\rm fixed}\le\ldots$, $N_{\rm rot}$ equal, generic-rotation T equal | exact integers | conjugation by a classical circuit changes no rotation angle; pygridsynth is deterministic |
| M2 (slow) | $\bar T$ record; $T-T_{\rm fixed}$ equal to the spin-network step pair by pair | exact; mean/sem $10^{-9}$ | same angles |
| R1 | results files | as M12-R1 | — |

Run times measured under the prototype shim on the loaded machine (`tools/pytest-safe -n 6`, load 16–20): the 34 tests of the circuit and metrics files, slow ones included, in 183 s wall; longest non-slow tests `B2[0.61]` 69–106 s (four verdicts of a 51 000-CX circuit), `S1[0]` 39–61 s, `B1[s]` 14–28 s; model and codec files 32 s; all non-slow tests of m13 and m14 together (59) in 226 s. Peak RSS: 0.60 GB for the largest pytest worker, 3.0 GB summed over the six workers (sampled once per second; justification of "< 1 GB per test" in the docstrings).

## 7. Do-not-retry

- A uniform cap on the loop numbers ($\ell\le1$ or $\ell\le2$) as "$j_{\max}=1$": it is a different truncation (82 inner codes for $\ell\le1$), METHODS §14.8(a).
- A site-local transcoder that leaves a residual bit per site, as at $j_{\max}=\tfrac12$: the residual $N_p(c)$ is not a function of the site; it is cleared with the neighbouring site's bits.
- `evaluate_j1(..., method="physical")` or any outer-reading circuit with `lsh_j1`: the block assembly assumes a 16-bit data register.
- Simulating the circuit with the outer register (77 qubits): the sparse simulator stores basis states in 62-bit keys.
- Wrapping the electric layer (504 CX for a diagonal layer): build it natively.
- Editing `j1/evaluate.py` or any other file inside the M13 code hash while the M13 loop runs.

## 8. Risks and stop conditions

- **Evaluator generalisation (decision D2 in the planner's return message).** A later LSH compression at $j_{\max}=1$ would need outer-reading circuits and therefore `code >> enc.n_data` in `j1.evaluate._blocks`. That one-line change is behaviour-preserving for `spinnet_j1` but changes the M13 code hash. If the user wants it, it must be done **before** M13 round 0 (step 13.8) or after the M13 loop has ended (then the M13 archive is replayed). M14 itself does not need it.
- **Parallel builders.** M13 and M14 touch disjoint files (`j1/compress/` vs `j1/lsh*.py`, `scripts/m13_*` vs `scripts/m14_*`). The coordinator commits them separately; `docs/METHODS.md` §14.10/§14.11 are already written.
- Stop and ask Digonto if: `M14_X1` fails entry by entry but passes up to a sign gauge (would mean the codec's sign convention differs from $j_{\max}=\tfrac12$ — a physics-convention question, not a bug to patch around); any agent believes a tolerance of §6 is wrong; the standard stop rules of the loop.

## 9. Expected cost

Building: 14.1–14.3 minutes of CPU; `K_lsh` < 1 s; `physical_codes` about 3 s; transcoder check < 1 s; a class verdict 5–25 s, a step verdict about 14 s (prototype; up to 40 s on the loaded machine), a wrapped-step build 3 s. `scripts/m14_results.py`: about 2–4 minutes (three verdicts, three $\bar T$ records of 20 pairs each), peak RSS 0.45 GB. Whole m14 suite including slow tests: about 5 minutes at `-n 6`. No job above 1 GB.

Coordinator: run `~/.claude/bin/acceptance-lock "prompts/502-jmax1-m14-lsh-general.md"`, reset counters in STATUS, start step 1 of the plan.
