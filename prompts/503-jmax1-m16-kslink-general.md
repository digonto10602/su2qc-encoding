# 503 — M16: Kogut–Susskind link basis at $j_{\max}=1$ (`kslink_j1`): register, Clebsch–Gordan basis change, general circuit, layered verification

- Date: 2026-12-02. Git commit at planning time: `d2d413f`. Author: planner.
- Trigger: roadmap of `prompts/500-jmax1-plan.md` (§3.6, table "Roadmap after M12", row M16); coordinator request of 2026-12-02. Not an escalation: nothing failed before.
- Builds on: `prompts/500` (M12, done, tag `milestone-12`), `prompts/502` (M14, built). Research: `reports/research/405-jmax1-m15-m16-kslink-lsh-compression.md` (sources, measurements), `reports/research/403`. Audit notes addressed: N1 and N7 of `reports/audits/312-m12-jmax1.md`.
- Methods text: `docs/METHODS.md` §14.12 (new). Locked tests: `tests/acceptance/m16/` (55 tests, new).
- **Frozen files.** The nine files hashed by M13 (`exact/spinnet.py`, `j1/exact.py`, `j1/spinnet.py`, `j1/evaluate.py`, `j1/compress/{registry,spec,builder,oracle,evaluate}.py`) are frozen until the M13 gate. **This plan edits none of them, before or after that gate**: M16 adds four new files and imports the frozen modules. It can be built while the M13 loop runs (memory: §10).

Jargon, once. *KS link basis* = every link stored as $|j,m_L,m_R\rangle$ (Kogut–Susskind electric basis; register of Byrnes–Yamamoto, arXiv:quant-ph/0510027, SU(2) section). *CG transform* = Clebsch–Gordan transform, the unitary from product states $|j_1\mu_1\rangle|j_2\mu_2\rangle$ to coupled states $|(j_1j_2)JM\rangle$. *Frame* (our label) = the basis $|{\bf j};J_c,M_c\rangle$ of the four inner links after a CG transform at each corner. *Frame qubit* (our label) = one extra clean qubit per corner needed to store $M_c$. *Layered verdict* (our label) = the error bound of §3.4. *Thermometer code* = $0\to00$, $1\to01$, $2\to11$ (low bit first).

## 1. What is built
One first-order Trotter step $U_1=U_B(\beta)U_E(\alpha)$, the same operator as M12/M14 ($U_B$ = ordered product over the 16 classes, class 0000 first; split error $0.675$ at $\beta=0.61$, a property of the target), now acting on the register that stores $m_L,m_R$ explicitly. Circuit: $T^\dagger\,C\,T$ with $T$ = CG transform at the four corners and $C$ = the M12 spin-network label circuit. Result: exact gate counts in `results/j1/kslink/{UE,UB,step}.json`.

Planner prototype (verified, `scratch/planner/j1/shim16/proto/`): $T$ = 972 CX, 8 fixed-angle rotations, 1 156 fixed T, 13 scratch qubits; step = **52 518 CX** (= 50 574 + 2·972), 175 rotations (159 + 16), 68 472 fixed T, $T(10^{-6})=79\,548$, $\bar T=79\,448\pm15$, depth 91 109, **57 qubits** (24 data + 4 frame + 29 scratch; 89 with the 32 outer qubits), `total_error` $3.06\times10^{-11}$.

## 2. Conventions (all locked in `tests/acceptance/m16/_ref.py`)
- Geometry, link order, generators: as M12 (`tests/acceptance/m12/_ref.py`): inner links $b,r,t,l=0..3$; corner $c$ joins the inner ends `CORNER_INNER[c]` $=(p(c),n(c))$: $c_0=(l{:}L,\ b{:}L)$, $c_1=(b{:}R,\ r{:}L)$, $c_2=(r{:}R,\ t{:}R)$, $c_3=(t{:}L,\ l{:}R)$; `L` = the link starts at the corner (index $m_L$, generator $L_a=-J_a^{\mathsf T}$), `R` = it ends there (index $m_R$, generator $R_a=+J_a$).
- **Register.** Inner link $\ell$: three two-qubit fields, thermometer code: field 0 $=2j$, field 1 $=k_L=j+m_L$, field 2 $=k_R=j-m_R$; low bit on `d[3ℓ+f]`, high bit on `d[12+3ℓ+f]`. 24 data qubits; the $14^4=38\,416$ inner electric states are **all** code words (no gauge condition exists on the inner links alone). Outer link $k=0..7$ (link $4+k$): fields $(2j,k_{\rm near})$ on `o[2k+f]`, `o[16+2k+f]`; far end at its first $m$ value ($+j$). 32 outer qubits. The codec has no sign.
- $k$ counts lowering steps from the highest weight of the end's own generator, so $\mu=j-k$ labels a standard basis for both kinds of end: `R` end $|j,\mu\rangle=|j,m_R=\mu\rangle$; `L` end $|j,\mu\rangle=(-1)^{j+\mu}|j,m_L=-\mu\rangle=(-1)^{2j-k_L}|\ldots\rangle$.
- **Frame.** $|(j_pj_n)JM\rangle=\sum\langle j_p\mu_p,j_n\mu_n|JM\rangle\,|j_p\mu_p\rangle|j_n\mu_n\rangle$, Condon–Shortley coefficients (SymPy `clebsch_gordan`, Edmonds' relation to the $3j$ symbol; both defining properties checked, M16-X4), loop order $(p,n)$. Frame code: $j$ fields unchanged; the $m$ field of the $p$ end, wires $(P_1,P_2)$, holds the thermometer code of $\lfloor J_c\rfloor$; the $m$ field of the $n$ end $(N_1,N_2)$ and the frame qubit `f[c]` hold $\kappa_c=J_c-M_c\in\{0..4\}$ in binary, least significant first. Wires: $c_0$: $P=(10,22)$, $N=(1,13)$; $c_1$: $P=(2,14)$, $N=(4,16)$; $c_2$: $P=(5,17)$, $N=(8,20)$; $c_3$: $P=(7,19)$, $N=(11,23)$.
- `SN_WIRE` (spin-network data qubit $s$ → frame wire): $(0,3,6,9,\ 10,2,5,7,\ 12,15,18,21,\ 22,14,17,19)$ = $j$ low bits, corner low bits, $j$ high bits, corner high bits (METHODS §14.4 order). `KAPPA_WIRE[c]` $=(N_1,N_2,24+c)$. "Frame wire" $w$: $0..23$ = `d[w]`, $24..27$ = `f[w-24]`.
- Registers of every circuit, in this order: `d[24]`, `o[32]` only if `with_outer`, `f[4]` (if the circuit has a basis change), `a[n]` scratch. `f` and `a` start and end in $|0\rangle$.
- Allowed gates: `x z h s sdg t tdg rz p cx cz ccx rccx ccz swap ch crz crx cp`. Counting rules: METHODS §7, §14.7.

## 3. Method

### 3.1 Why the frame works (locked: M16-X1..X4)
With $T_{\rm ref}$ the orthogonal $38\,416\times38\,416$ matrix of §2 and $W$ the electric plaquette of M12,
$$T_{\rm ref}\,W\,T_{\rm ref}^{\mathsf T}=\mathcal P\otimes 1_M,\qquad K=-(\mathcal P+\mathcal P^{\mathsf T}),$$
entry by entry with the production $K$ (measured $2.7\times10^{-15}$; no sign matrix — this removes the diagonal sign matrix $D$ of M12-X1, audit note N7). Because $\Pi_\sigma$ is diagonal in ${\bf j}$ and $T_{\rm ref}$ keeps ${\bf j}$,
$$T_{\rm ref}^{\mathsf T}\,(H_\sigma\otimes1_M)\,T_{\rm ref}=\Pi_\sigma H_B\Pi_\sigma\quad\text{for all 16 classes},$$
so the target of a KS-link circuit of kind $X$ is $T_{\rm ref}^{\mathsf T}(V_X\otimes1_M)T_{\rm ref}$ with the $650\times650$ targets $V_X$ of M12 (`j1.exact.inner_target`). The inner Gauss generators act on the frame as spin-$J_c$ matrices on $M_c$ (X4), so "the circuit does not touch an $M$ wire" is gauge invariance.

### 3.2 Basis change $T$
$T$ = 16 `z` gates (the left-end signs $(-1)^{2j-k_L}$: `z` on `d[3ℓ]`, `d[12+3ℓ]`, `d[3ℓ+1]`, `d[12+3ℓ+1]`), then one corner transform per corner. The corner transform is the CG transform of Bacon–Chuang–Harrow (arXiv:quant-ph/0601001, Sec. IV A Eqs. (30)–(31), Sec. V B and Fig. 5: rotations controlled by the irrep labels), written out for $j\le1$. It acts on the two $m$ fields and `f[c]`, controlled by the two $j$ fields, in four stages:
1. **Adder.** $n=k_p+k_n$ ($M=j_p+j_n-n$ is conserved by the CG transform) into $(N_1,N_2,f)$ in binary; the $P$ pair keeps $k_p$.
2. **Slot index.** Inside a block of fixed $(j_p,j_n,n)$ the states are numbered $i=k_p-\max(0,n-2j_n)$ on the $P$ pair.
3. **Rotations.** Every block is $1\times1$, $2\times2$ or (for $j_p=j_n=1$, $n=2$) $3\times3$. Hadamard for $\tfrac12\otimes\tfrac12$ and the two-state blocks of $1\otimes1$ (`ch`); for $\tfrac12\otimes1$, $1\otimes\tfrac12$ the rotation $G_A=R_y(\varphi)Z$ with $\cos(\varphi/2)=\sqrt{2/3}$, $\varphi=2\arctan(1/\sqrt2)=1.2309594173407747$ (and $Z\,G_A\,X$ for the mirrored block), implemented as `ry(-φ/2); cz(flag); ry(φ/2)` with `ry(θ)` = `sdg; h; rz(θ); h; s`; the $3\times3$ block as two of these.
4. **Frame code.** $\kappa=n-\delta$ and corner bits $=\lfloor J_{\max}\rfloor-\delta$, $\delta$ = position of $J$ below $J_{\max}=j_p+j_n$.
Flags are computed with relative-phase Toffolis (`rccx`, Maslov arXiv:1508.03273) in compute/uncompute sandwiches (lemma of METHODS §11.1(g)). The verified prototype gate list of one corner is Appendix A (243 CX, 2 rotations, 289 fixed T, 13 scratch qubits). The builder may use it verbatim or improve it; the tests fix the operator and three cost guards, not the gate list.

$\sqrt{2/3}\notin\mathbb Z[1/\sqrt2,i]$ (its square is rational and not dyadic), so by Giles–Selinger (arXiv:1212.0506, main theorem) these rotations have no exact Clifford+T form: the step has 16 rotations whose angle is a constant, in addition to the 159 angle-linear ones.

### 3.3 Circuits
- `build_UE(alpha)`: native, no basis change ($T$ keeps the $j$ fields): `p(-3α/4)` on `d[3ℓ]`, `p(-5α/4)` on `d[12+3ℓ]`. Outer row (optional): the same on `o[2k]`, `o[16+2k]`.
- `wrap_core(C)` $=T^\dagger CT$: data qubit $s$ of the spin-network circuit $C$ on frame wire `SN_WIRE[s]`, its ancillas on `a` (shared with the scratch of $T$); $T^\dagger$ = the gate-for-gate inverse of $T$.
- `build_class`, `build_UB`, `build_step` = `wrap_core` of the M12 circuits (`j1.spinnet_circuits`). The electric layer of the step sits inside the wrap (it commutes with $T$).

### 3.4 Layered verdict (`evaluate_kslink`) — the certificate
$P$ = projector on the inner codes with `f`, `a` clean; $Q$ = projector on the frame codes with `a` clean; $T_c,C_c$ the circuits' unitaries; $T_r$ the partial isometry $T_{\rm ref}$ ($T_r^\dagger T_r=P$, $T_rT_r^\dagger=Q$); $C_r=(V\otimes1_M)$ on $Q$. With
$$\varepsilon_b\ge\|(T_c-e^{i\phi}T_r)P\|_2,\qquad\varepsilon_c\ge\|(C_c-C_r)Q\|_2,$$
$$\big\|(T_c^\dagger C_cT_c-T_r^\dagger C_rT_r)P\big\|_2\le2\,\varepsilon_b+\varepsilon_c ,$$
because $(T_c^\dagger C_cT_c-T_r^\dagger C_rT_r)P=T_c^\dagger C_c(T_cP-T_r)+T_c^\dagger(C_c-C_r)T_r+(T_c^\dagger Q-T_r^\dagger)C_rT_r$ and $T_c^\dagger Q-T_r^\dagger=T_c^\dagger(T_r-T_cP)T_r^\dagger$ (the phase $\phi$ cancels between $T$ and $T^\dagger$). Conditions, checked structurally by `split_layers`: (i) the last layer of the circuit is gate for gate the inverse of its first layer, and the first layer is the production `basis_change()`; (ii) the middle layer touches only `SN_WIRE` and scratch qubits — then $(C_c-C_r)Q=((c-V)P_{650})\otimes1_\kappa$ and $\varepsilon_c$ = `total_error` of `evaluate_j1` for the middle layer on the 650 spin-network codes.
- $\varepsilon_b$ = `basis_change_error()["error"]`, computed once per process by running $T$ on all 38 416 codes (4 096 per chunk) against the CG table: $E=T_c-e^{i\phi}T_r$ is block diagonal in the 81 spin sectors up to a part `off`, so $\varepsilon_b=\max_{\bf j}\|E_{\bf jj}\|_F+\|E_{\rm off}\|_F+\|X\|_F+\sqrt{\sum_{\rm chunks}{\rm dropped}^2}$ ($X$ = amplitude outside the frame codes or with dirty scratch). Measured $4.9\times10^{-12}$ (block $3.1\times10^{-12}$, off 0, leak 0, dropped $1.8\times10^{-12}$).
- A circuit of diagonal gates on the eight $j$ wires alone (the native electric layer) commutes with $T$: method `"j_diagonal"`, error = core error, no basis error.
- Anything else (a gate on an $M$ wire, a missing or altered basis change, an outer qubit touched): `ValueError` — not a verdict.
- Acceptance: `total_error` $=2\varepsilon_b+\varepsilon_c\le10^{-10}$ (METHODS §6 rule, unchanged). Gauss: the core's label-space residual (decision Q3 of plan 500) and `gauss_bound` $=4\cdot$`total_error` (an upper bound for the electric-basis residual of every physical state, $\|G^a_c\|\le4$); the electric-basis Gauss law is in addition **measured** on evolved physical states in M16-S3 and S5.
- The circuit with the outer register (89 qubits) is judged by the same function (the structural checks ignore idle wires) and never simulated.

### 3.5 Independent evidence beside the layered verdict (locked)
Direct simulation of whole circuits on seeded inner codes against `scipy.sparse.linalg.expm_multiply` applied class by class to the electric-basis $\Pi_\sigma H_B\Pi_\sigma$ (no label basis, no CG table): class factors (B3), step (S4, 48 codes); the closed sector analytically (S3):
$$U_1\chi_0=c\,\chi_0+i\,sc\,\chi_{1/2}-s^2\chi_1,\quad U_1\chi_{1/2}=e^{-3i\alpha}\big(is\,\chi_0+c^2\chi_{1/2}+i\,sc\,\chi_1\big),\quad c=\cos2\beta,\ s=\sin2\beta$$
(only the classes 0000 and 1111 act on the closed-loop states $\chi_j$, as $e^{2i\beta X}$ on $\{\chi_0,\chi_{1/2}\}$ and $\{\chi_{1/2},\chi_1\}$); the Gauss law on evolved open-flux states (S5).

## 4. Steps (one builder call each; tester mode `step` with the listed ids; ids are under `tests/acceptance/m16/`)
Commands: `tools/pytest-safe -n 4 -m "not slow" tests/acceptance/m16 -k "<id>"`; never `-n` above 4 while compression jobs run (§10).

| step | content | done-check (must be green) |
|---|---|---|
| 16.0 | Stubs: `src/su2plaq/j1/kslink.py`, `kslink_circuits.py`, `kslink_evaluate.py`, `scripts/m16_results.py`, every function of §5 raising `NotImplementedError`. | `pytest --collect-only -q tests/acceptance` clean (605); `test_j1_kslink_reference.py` 4/4 green (they need no new code); all other m16 tests fail with `PENDING` or "missing results file". |
| 16.1 | Codec and encoding object (`kslink.py`). Unit tests: round trip of all 14 link codes, 50 invalid patterns. | `test_j1_kslink_codec.py::test_M16_K1_register_and_inner_codec`, `::test_M16_K2_physical_vectors_obey_gauss_law`, `::test_M16_K3_layout`, `::test_M16_H1_shared_hash_and_frozen_files_untouched` |
| 16.2 | Corner transform and `basis_change` (Appendix A). Unit test (builder): exhaustive check of one corner on its 36 input codes against a CG table, all four corner orientations. | `test_j1_kslink_circuits.py::test_M16_T1_basis_change_on_all_inner_codes`, `::test_M16_T2_inverse_and_outer_register` |
| 16.3 | `wrap_core`, `build_UE`, `build_class`, `build_UB`, `build_step`. | `test_j1_kslink_circuits.py::test_M16_E2_outer_electric_row` (the others need the evaluator) |
| 16.4 | Evaluator `kslink_evaluate.py` (§3.4). | `test_j1_kslink_evaluator.py::test_M16_V1_basis_change_error_is_an_upper_bound`, `::test_M16_V2_basis_change_error_rejects_a_wrong_basis_change`, `::test_M16_V3_split_layers`, `::test_M16_V4_evaluator_is_discriminating`; `test_j1_kslink_circuits.py::test_M16_E1_electric_layer` (2), `::test_M16_W1_wrap_core` |
| 16.5 | Class factors. | `::test_M16_B1_class_factor` (16), `::test_M16_B3_class_factor_direct` (3) |
| 16.6 | Magnetic layer and step. | `::test_M16_B2_magnetic_layer[0.61]`, `::test_M16_S1_step[0]`, `::test_M16_S2_skeleton_angles_and_outer_register`, `::test_M16_S3_closed_sector_analytic`, `::test_M16_S4_step_direct_and_bound_is_honest[0]`, `::test_M16_S5_gauss_law_measured_on_evolved_open_flux_states` (3); slow: `B2[0.23]`, `B2[1.0]`, `S1[1]`, `S1[2]`, `S4[1]` |
| 16.7 | Metrics. | `test_j1_kslink_metrics.py::test_M16_M1_counts_bounded_by_spinnet_plus_two_basis_changes`; slow: `::test_M16_M2_t_bar_over_locked_angle_set` |
| 16.8 | `scripts/m16_results.py` → `results/j1/kslink/{UE,UB,step}.json` on a clean commit (`tools/run-capped python scripts/m16_results.py`; format: R1 docstring and `results/j1/lsh/*.json`; keys `verification.{method,total_error,basis_error,core_error,n_inputs,n_core_inputs,gauss_residual_core,gauss_bound}`, `metrics.logical.qubits_with_outer`, `extra.basis_change.{cx,t_fixed,n_rot,qubits,error}`, `extra.outer_register_simulated=false`; `extra.split_error_nominal` for UB and step only — audit N1). | `::test_M16_R1_results_files` (3) |
| 16.9 | Docs: fill the measured production numbers into METHODS §14.12 (marked "prototype" now); `graphify update .`. | text review by the tester |
| 16.10 (optional, not a gate condition) | Direct run of the whole step on all 38 416 codes in 19 chunks of 2 048 (`tools/run-capped`, 2 jobs at a time), compared with $T_{\rm ref}^{\mathsf T}(V\otimes1)T_{\rm ref}$; record error, leak and the quadrature sum of the dropped bounds in `results/j1/kslink/direct_check.json`. Expected about 1.6 core-hours, 0.3 GB per job, bound about $2\times10^{-10}$ (above `tol_err`: a cross-check, not a certificate; see §7 item 1). Run only if Digonto wants it (Q4). | file exists, error + leak $\le10^{-10}$, stated bound |
| gate | Milestone gate as in the global rules: tester `full` (m0..m16 that are locked), auditor on the M16 diff, benchmark (verdict time of the step, `basis_change_error` time, m16 suite wall time), tag `milestone-16`. | |

## 5. Interface (stubs first; the tests call exactly these)
```python
# src/su2plaq/j1/kslink.py
N_DATA, N_OUTER, N_FRAME, D_LINK = 24, 32, 4, 14
CORNER_INNER, CORNER_OUTER            # as tests/acceptance/m12/_ref.py
def link_code(j, mL, mR) -> int       # 6 bits: bit f low, bit 3 + f high; ValueError if not a link state
def link_state(code) -> tuple | None  # (j, mL, mR) or None for the 50 other patterns
class KSLinkJ1:
    name, jmax, n_data, n_outer = "kslink_j1", 1.0, 24, 32
    def inner_labels(self); def full_labels(self)                       # those of exact.spinnet at jmax = 1 (650, 65 250)
    def inner_target(self, kind, alpha=None, beta=None, sigma=None)      # = j1.exact.inner_target
    def inner_codes(self) -> np.ndarray                                  # int64[38416], index = electric key sum_l s_l 14^l
    def key_of_code(self, code: int) -> int | None
    def physical_vector(self, label) -> tuple[np.ndarray, np.ndarray]    # (56-bit codes sorted, amps); from j1.exact.physical_state
    def layout_of(self, qc) -> Layout                                    # data = d, outer = o (optional), ancilla = the rest; ValueError

# src/su2plaq/j1/kslink_circuits.py   (QuantumCircuit; registers d[24], o[32] if with_outer, f[4], a[n])
PHI: float                             # 2 atan2(sqrt(1/3), sqrt(2/3))
SN_WIRE: tuple; KAPPA_WIRE: tuple      # the values of §2
def basis_change(inverse=False, with_outer=False) -> QuantumCircuit
def wrap_core(sn_qc, with_outer=False) -> QuantumCircuit                 # ValueError if sn_qc has a register "o" or no d[16]
def build_UE(alpha, with_outer=False, include_outer_electric=False)      # ValueError if include_outer_electric without with_outer
def build_class(sigma, beta, with_outer=False); def build_UB(beta, with_outer=False); def build_step(alpha, beta, with_outer=False)

# src/su2plaq/j1/kslink_evaluate.py
@dataclass
class LayeredVerdict:
    ok: bool; reason: str; method: str            # "layered" | "j_diagonal"
    total_error: float; basis_error: float; core_error: float
    core: object                                  # the evaluate_j1 Verdict of the middle layer
    n_inputs: int = 38416; n_core_inputs: int = 650
    gauss_bound: float = 0.0                      # 4 * total_error
    certified: bool = True; engine: str = "sparse"
    tolerances: dict; extra: dict
def basis_change_error(qc=None, chunk=4096) -> dict   # {"error","block","off","leak","dropped","frobenius","n_inputs",...}; qc=None: production T, cached;
                                                      # ValueError unless registers are d[24], f[4], scratch (no outer register)
def split_layers(qc) -> QuantumCircuit                # middle layer on d[16] (+ a); ValueError if qc is not T^dagger C T as in §3.4
def evaluate_kslink(qc, target, *, tol_err=1e-10, tol_gauss=None, prune_fraction=None, cap=5_000_000) -> LayeredVerdict
                                                      # target 650 x 650 (ValueError otherwise); ValueError for a circuit that is neither form

# scripts/m16_results.py  -> results/j1/kslink/{UE,UB,step}.json
```
No exception is caught silently anywhere; `ok=False` verdicts carry the core's reason or `"error"`.

## 6. Acceptance tests added (55; none changed) and tolerances
Files: `tests/acceptance/m16/_ref.py` (independent CG frame, codec, electric references), `_util.py`, `test_j1_kslink_reference.py` (X1–X4), `test_j1_kslink_codec.py` (K1–K3, H1), `test_j1_kslink_circuits.py` (T1, T2, E1 ×2, E2, W1, B1 ×16, B2 ×3, B3 ×3, S1 ×3, S2, S3, S4 ×2, S5 ×3), `test_j1_kslink_evaluator.py` (V1–V4), `test_j1_kslink_metrics.py` (M1, M2, R1 ×3). Slow: B2 ×2, S1 ×2, S4[1], M2.

| quantity | tolerance | justification (measured on the prototype, script in research 405 §3) |
|---|---|---|
| reference identities X1–X4 | $10^{-12}$ | products of $\le4$ CG coefficients, sums of $\le81$ terms in float64; measured $2.3\times10^{-15}$, $2.7\times10^{-15}$, $2.8\times10^{-16}$, $7.1\times10^{-15}$ |
| verdict `total_error` (B1, B2, S1, S2, W1, E1, V4) | $10^{-10}$ | the project's exact-angle rule (METHODS §6), unchanged; measured $3.06\times10^{-11}$ for the step |
| $T$ per column (T1) | $10^{-12}$ | about 250 gates per corner at $10^{-16}$ each; measured $4.3\times10^{-14}$ |
| $T$ Frobenius over all columns, dropped (T1); `basis_change_error` (V1, `good`) | $2\times10^{-11}$ | the bound needs $2\varepsilon_b+\varepsilon_c\le10^{-10}$ with $\varepsilon_c=2.1\times10^{-11}$, i.e. $\varepsilon_b\le3.9\times10^{-11}$; measured $7.7\times10^{-12}$, $1.8\times10^{-12}$, $4.9\times10^{-12}$ |
| direct simulation vs electric reference (W1, B3, S3, S4), leak | $10^{-10}$ | same rule; measured $\le1.2\times10^{-12}$ (classes), $3.2\times10^{-12}$ (closed sector), $1.5\times10^{-11}$ (step, 48 columns) |
| "bound is honest" (S4) | measured error $\le$ `total_error` $+10^{-12}$ | $10^{-12}$ covers the error of the reference itself (16 Taylor/Krylov exponentials at relative $2^{-53}$) |
| Gauss residual, measured (K2, S3, S5) | $10^{-10}$ | the project's Gauss tolerance; measured $1.5\times10^{-15}$ (states), $7\times10^{-16}$, $3\times10^{-14}$–$8\times10^{-13}$ (evolved) |
| wrong-target rejections | error $>10^{-3}$; one phase of $10^{-6}$: $(10^{-7},2\times10^{-6})$; tampered $T$: $>0.5$, and $(5\times10^{-7},10^{-4})$ for a $10^{-6}$ phase | $2\sin(\theta/4)=5\times10^{-7}$; sector-Frobenius bound overestimates by at most $\sqrt{729}$; measured $2.5\times10^{-5}$ and 93.5 |
| cost guards | $T$: CX $\le1500$, rotations $\le16$, scratch $\le29$; step qubits $\le62$; UE: 0 CX, $\le8$ rotations | pair $T,T^\dagger$ stays below 6 % of the 50 574 CX of the wrapped step, so the "general" row describes the same construction for all three encodings; 29 = scratch of the M12 step, so the qubit total is $24+4+29=57$; prototype 972 / 8 / 13 |
| rotation angles (B1, S2) | linear in $(\alpha,\beta)$ to $10^{-9}$, **or** constant to $10^{-12}$ (at most 32, exactly $2N_{\rm rot}(T)$ in the step) | the CG angle is a constant of the basis change (§3.2) |
The 4 reference tests X1–X4 are green before any build (they lock facts about existing code and the new reference). M16-R1 fails with "missing results file" until step 16.8.

## 7. Do-not-retry / corrections
1. **Plan 500 do-not-retry item 7 is corrected.** "Whole-circuit run on 38 416 inputs is not feasible" was an estimate. Measured: 2 048 inputs take 240–350 s at 0.29 GB, so all inputs take about 1.6 core-hours; but the certified pruning bound is $4.5\times10^{-11}$ per chunk and about $2\times10^{-10}$ in total, above `tol_err`. So: feasible as a cross-check (step 16.10), **not** as the certificate. Do not replace the layered verdict by it, and do not loosen `tol_err` for it.
2. Leaving $m$ of one end "in place" as the code of $M$: the code would depend on $j$, and the label circuit, which changes $j$ at fixed $(J,M)$, would map code words to non-code words.
3. Storing $M_c$ on 2 qubits: $J_c\le2$ has 5 values of $\kappa$; 3 wires are needed, hence the frame qubit.
4. Putting signs into the codec instead of the 16 `z` gates of $T$: the codec must stay sign-free (K2 compares component by component with the M12 electric states).
5. Evaluating a KS-link circuit with `evaluate_j1(..., KSLinkJ1())`: that evaluator assumes label codes (650 inputs); the inner space here has 38 416 codes.
6. Editing a frozen or shared hashed file (H1 fails; every archive goes stale).

## 8. Risks and stop conditions
- **Margin of the bound.** `total_error` of the step is $3.1\times10^{-11}$ against $10^{-10}$. A builder variant of $T$ with many more gates raises $\varepsilon_b$ (guard: $2\times10^{-11}$). If a correct circuit fails only on this bound: reduce the gate count of $T$ first; otherwise back to the planner. Never loosen.
- **`rccx` sandwiches.** A relative-phase Toffoli whose phase is not undone inside the same sandwich gives a wrong sign on some columns; T1 catches it per column. If T1 fails with errors of order 1 on a subset of columns and the builder cannot name the gate after one attempt → fixer (physics trigger).
- **Qubit limit.** 57 of 62. A design with more than 29 scratch qubits fails T1/S1 by construction.
- **Stop and ask Digonto** if: an agent believes a locked M16 test, the frame convention or a tolerance is wrong; X1–X4 fail on unchanged code; the step cannot be brought under `tol_err` without changing the method; a decision of §9 is wanted before its default applies.
- Escalation counters as in the global rules.

## 9. Decisions for Digonto (defaults in force until he says otherwise)
- **Q1 — Four frame qubits.** The KS-link step uses 4 clean qubits that hold part of $M_c$ during the gate (57 qubits in total; 89 with the outer register, which is never simulated). Alternative without them does not exist in this register (§7 item 3). *Default: accept.*
- **Q2 — Register.** Three two-qubit fields per inner link (24 + 32 qubits; built and verified) or a compact 4-qubit code per link (16 + 32; same 57 qubits during the gate, extra codec gates, not prototyped). *Recommended: fields; mention the compact code in the report as an option, build it only on request.*
- **Q3 — Constant rotations in the headline rule (matters at M17).** The 16 CG rotations are constants, so the robust-key flag "angle-linear" of the compression loops would mark every KS-link circuit as non-linear. *Recommended: for `kslink_j1` the flag means "every angle is linear in $(\alpha,\beta)$ or constant".* To be fixed in the M17 plan.
- **Q4 — Optional full direct run** (step 16.10, about 1.6 core-hours). *Recommended: run it once at the gate and quote it as a cross-check.*

## 10. Expected cost
- Memory: every m16 test below 1 GB (whole suite in one process incl. slow: 865 MB peak, 658 s). Use `tools/pytest-safe -n 4` at most while the M13 loop runs (the slice has 11 GiB for everything).
- Time: `basis_change_error` 10 s once per process; verdicts 5–25 s (step 16–26 s, UB up to 50 s); m16 not-slow at `-n 4` about 3 minutes; slow tests about 5 minutes; results script a few minutes (its $\bar T$ part: 73 s measured).
- Builder effort: `kslink.py` 122 lines, `kslink_circuits.py` 150, `kslink_evaluate.py` 194 (prototype sizes).

## 11. After this milestone
M17 (KS-link compression) is a separate plan. Numbers it will start from: with a compressed core of about 1 000 CX the two basis changes (1 944 CX) dominate, so the natural unit is the corner transform (36 input codes, exhaustively checkable in milliseconds) and the wrap around the pinned core — the package `su2plaq.j1.wrap` of plan 504 is designed to take `kslink_j1` as a second entry.

## 12. Coordinator
Run `~/.claude/bin/acceptance-lock "prompts/503-jmax1-m16-kslink-general.md"`, reset counters in STATUS, start step 16.0.

## Appendix A — verified prototype of one corner transform
Arguments: `ap1, ap2` / `an1, an2` = low, high wire of the $2j$ field of the $p$ / $n$ link; `P1, P2, N1, N2` = the $m$ fields; `Z` = frame qubit; `s` = 13 clean scratch wires. `_ry(th, q)` = `sdg(q); h(q); rz(th, q); h(q); s(q)`. $T$ = `z` on the 16 sign wires, then `corner_ops(3p, 12+3p, 3n, 12+3n, P1, P2, N1, N2, 24+c, scratch)` for $c=0..3$ ($p,n$ = link indices of `CORNER_INNER[c]`). The inverse reverses the list, negates `rz` angles and swaps `s`↔`sdg`.
```python
def corner_ops(ap1, ap2, an1, an2, P1, P2, N1, N2, Z, s):
    L1, L2, w, t = s[0], s[1], s[2], s[3]
    ops = [("cx", N2, N1), ("ccx", P1, N1, N2), ("cx", P1, N1),
           ("rccx", P2, N1, t), ("ccx", t, N2, Z), ("cx", t, N2), ("rccx", P2, N1, t), ("cx", P2, N1)]
    pred = [("x", an2), ("rccx", an1, an2, w), ("x", an2), ("rccx", N1, N2, t), ("x", an1),
            ("rccx", an1, N1, L1), ("rccx", an1, N2, L1), ("rccx", an1, N2, L2), ("x", an1),
            ("rccx", w, N2, L1), ("rccx", w, t, L2), ("rccx", an2, t, L1), ("rccx", an2, Z, L1), ("rccx", an2, Z, L2)]
    ops += pred + [("x", P2), ("ccx", L1, P2, P1), ("x", P2), ("ccx", L1, P1, P2), ("cx", L2, P1)] + pred[::-1]
    q, t1, t2, fH, fT, m1, m2, fB, m3, m4, F3, tb, tg = s[0:13]
    flags = [("cx", ap2, an2), ("cx", N1, N2), ("rccx", ap1, an1, q),
             ("x", an2), ("rccx", q, an2, t2), ("x", an2), ("rccx", q, an2, t1),
             ("rccx", t2, N1, fH), ("rccx", t1, N2, fT),
             ("rccx", fT, ap2, m1), ("rccx", m1, N1, fB),
             ("x", ap2), ("x", N1), ("rccx", fT, ap2, m2), ("rccx", m2, N1, fB), ("x", N1), ("x", ap2),
             ("rccx", t2, ap2, m3), ("x", N1), ("rccx", m3, N1, m4), ("x", N1), ("rccx", m4, N2, F3)]
    ops += flags
    ops += [("x", P2), ("ccx", F3, P2, P1), ("x", P2), ("rccx", F3, P1, tb), ("ch", tb, P2), ("rccx", F3, P1, tb)]
    ops += [("ch", fH, P1), ("cx", fB, P1), ("x", P2), ("rccx", F3, P2, tg), ("x", P2)]
    ops += _ry(-PHI / 2, P1) + [("cz", fT, P1), ("cz", tg, P1)] + _ry(PHI / 2, P1) + [("cz", tg, P1), ("cz", fB, P1)]
    ops += [("x", P2), ("rccx", F3, P2, tg), ("x", P2), ("ccx", F3, P1, P2)]
    ops += flags[::-1]
    s11 = s[0]
    ops += [("cx", P1, N1), ("ccx", P1, N1, N2), ("cx", P2, N1), ("rccx", ap2, an2, s11),
            ("cx", P2, P1), ("ccx", s11, P1, P2), ("cx", P2, P1), ("cx", s11, P2), ("rccx", ap2, an2, s11),
            ("ccx", ap1, an1, P1), ("x", an1), ("ccx", ap2, an1, P1), ("x", an1), ("x", ap1), ("ccx", ap1, an2, P1), ("x", ap1)]
    return ops
```
The full prototype modules (codec, circuits, evaluator; 466 lines) are in `scratch/planner/j1/shim16/proto/` on this machine (gitignored; not production code). Shim used by the planner only: `PYTHONPATH=scratch/planner/j1/shim16 tools/pytest-safe -p shim16_plugin -n 4 tests/acceptance/m16`.
