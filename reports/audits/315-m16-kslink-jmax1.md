# Audit 315 — M16: Kogut–Susskind link (angular-momentum) basis at $j_{\max}=1$, general circuits

- Date: 2026-12-03. Auditor (Opus 5.5, high effort). Read-only review; this report is the only file written.
- Git commit at audit: `ea43380` (HEAD; differs from the gate target `8478a43` only by one line in `notes/STATUS.md`). Commit range reviewed: `4aac101` (acceptance-v26 lock) `..8478a43`, restricted to the M16 files (commits `bd0a324`, `9cc8d57`, `8a2065c`, `866ff71`).
- Plan in force: `prompts/503-jmax1-m16-kslink-general.md` (with `reports/research/405`, `docs/METHODS.md` §14.12; §14.13 is M15 and was only read for context).
- Related: `reports/tests/464`, `reports/tests/466`, `reports/tests/469` (full gate: m16 55/55), `reports/audits/312` (M12 audit; N1 and N7 addressed by this plan), `reports/audits/314` (M14 audit, same day).

Words used once: *KS link basis* = every link stored as $|j,m_L,m_R\rangle$ (the Kogut–Susskind electric basis); *CG transform* = Clebsch–Gordan transform, the change of basis from two spins $|j_1\mu_1\rangle|j_2\mu_2\rangle$ to their coupled states $|(j_1j_2)JM\rangle$; *frame* (the project's label) = the basis $|{\bf j};J_c,M_c\rangle$ reached after a CG transform at each corner; *frame qubit* (project label) = one extra clean qubit per corner holding the top bit of $\kappa_c=J_c-M_c$; *layered verdict* (project label) = the error bound $2\varepsilon_b+\varepsilon_c$ below; *pruning* = the sparse simulator's dropping of amplitudes below $10^{-14}$ of the column maximum, with a certified bound on what was dropped; *split error* = $\|U_B^{\rm ordered}(\beta)-e^{-i\beta K}\|_2$.

## 1. What was asked

Milestone gate step 2 for M16: find physics or numerics errors that passing tests would miss. Focus items from the coordinator: CG conventions (Condon–Shortley phases, $m_L$/$m_R$ signs, which end is $p$/$n$ at each corner), whether $T$ maps the KS basis to the spin-network basis on the whole gauge-invariant space, whether $2\,{\rm err}(T)+{\rm err}(C)$ is a true upper bound including leakage out of the frame, the scope of the "300 codes" direct check, the ordered 16-class target with split error, frame-qubit cleanliness, T counting, provenance, and doc claims without a test.

## 2. What I did

1. Read `src/su2plaq/j1/kslink.py`, `kslink_circuits.py`, `kslink_evaluate.py`, `scripts/m16_results.py`, the relevant parts of `src/su2plaq/j1/evaluate.py`, `src/su2plaq/j1/spinnet.py`, `src/su2plaq/evaluate/sparse_sim.py` (Batch, pruning), the locked `tests/acceptance/m16/_ref.py`, `test_j1_kslink_reference.py`, `test_j1_kslink_circuits.py` (T1, T2, E1), `test_j1_kslink_evaluator.py` (V1, V2), METHODS §14.12 and §6, plan 503, tester reports 466 and 469, and the three results files.
2. Re-derived the layered bound by hand (§4) and listed every condition it needs.
3. Own checks (`coding` env, single thread, via `tools/run-capped`; inline scripts, nothing written to the project):
   - `RCCXGate` in qiskit 2.5.2: $R^2=I$ and $R=R^\dagger$ exactly, so the gate-for-gate inverse $T^\dagger$ really is $T_c^{-1}$.
   - Gate census of `basis_change_ops()`: 208 `rccx`, 44 `ccx`, 60 `cx`, 16 `cz`, 8 `ch`, 8 `rz`, 16 `z`, 144 `x`, 16 `h`, 8 `s`, 8 `sdg`. With the METHODS §7 costs (`ccx` 6 CX/7 T, `rccx` 3/4, `ch` 1/2, `cz` 1/0): **972 CX, 1 156 fixed T, 8 rotations**, the same as the results files. $\cos^2(\varphi/2)=0.6666666666666666$ for `PHI`.
   - **Exhaustive check, all 38 416 frame rows:** the 16 frame wires `SN_WIRE` of the locked `_ref` frame code of row (label $a$, $M$) equal `SpinNetJ1.code_of_label(labels[a])`, the production code the core is judged on: **0 mismatches**. The $\kappa$ wires hold $J_c-M_c\le2J_c$ on every row. The production `frame_table()` equals the locked sympy-based `_ref.Frame` to $8.9\times10^{-16}$.
   - The production targets `inner_target("UB", beta=0.61)` and `inner_target("step", 0.37, 0.61)` are block-diagonal in $(J_0,\dots,J_3)$: no non-zero entry links two different $J$ vectors. Unitarity error $\le5.6\times10^{-16}$.
   - Robustness probe: `split_layers` / `evaluate_kslink` on a circuit with registers `d[24]`, `f[4]`, `a[5]` raise `IndexError`, not the documented `ValueError` (N4).
4. Provenance: the results carry `git_commit 8a2065c`, `git_dirty false`, seeds, versions and the command; `git diff 8a2065c..8478a43` over every source file the results depend on (`j1/kslink*`, `j1/spinnet_circuits.py`, `j1/evaluate.py`, `j1/exact.py`, `exact/spinnet.py`, `evaluate/`, `metrics/`, `j1/metrics.py`, `su2/`, `scripts/m16_results.py`) is empty.

## 3. Checklist

| Item | Verdict | Where |
|---|---|---|
| Electric layer: $j(j+1)\in\{0,\tfrac34,2\}$ as `p(-3α/4)` on the low and `p(-5α/4)` on the high thermometer bit, $U_E=e^{-i\alpha H_E}$ | OK | `kslink_circuits.py:174-176`; E1 checks all 38 416 codes |
| Magnetic layer: $H_B=-(W+W^{\mathsf T})$, class factors $e^{-i\beta\Pi_\sigma H_B\Pi_\sigma}$, ordered product with class 0000 first; same operator as M12/M14 | OK | target `j1.exact.inner_target`; lifted to the electric basis by X3 (all 16 classes); independent electric-basis reference `_ref.reference_columns` (S4, B3) |
| Closed-sector formula $U_1\chi_0=c\chi_0+isc\chi_{1/2}-s^2\chi_1$, $U_1\chi_{1/2}=e^{-3i\alpha}(is\chi_0+c^2\chi_{1/2}+isc\chi_1)$ | OK (re-derived: only classes 0000, 1111 act, each as $e^{2i\beta X}$; $E(\chi_{1/2})=4\cdot\tfrac34=3$) | plan §3.5, METHODS §14.12(e); S3 |
| CG convention: Condon–Shortley, SymPy/Edmonds $\langle j_1m_1j_2m_2|j_3m_3\rangle=(-1)^{j_1-j_2+m_3}\sqrt{2j_3+1}\begin{pmatrix}j_1&j_2&j_3\\m_1&m_2&-m_3\end{pmatrix}$ | OK | `kslink_evaluate.py:81`; X4 checks $\langle j_1j_1,j_2\,J{-}j_1|JJ\rangle>0$ and positive ladder elements |
| Left-end standard basis $|j,\mu\rangle=(-1)^{j+\mu}|j,m_L=-\mu\rangle$; sign $(-1)^{2j-k_L}$ by 16 `z` gates | OK (re-derived: with $L_a=-J_a^{\mathsf T}$, $L_+=-J_-$, and this sign makes $L_+|\mu\rangle=+\sqrt{j(j+1)-\mu(\mu+1)}\,|\mu+1\rangle$) | `kslink_circuits.py:48`, `kslink_evaluate.py:84-85`; X4 (spin matrices on $M$) |
| Corner ends $(p,n)$ = (previous, next) link in loop order $c_0\to c_1\to c_2\to c_3$; each of the 8 inner ends used once | OK | `kslink.py:26`; coupling order fixed by X2 with no sign matrix (a swapped order would give $(-1)^{j_p+j_n-J}$) |
| Register, thermometer code, wire tables (`SN_WIRE`, `KAPPA_WIRE`), key order $\sum_l s_l14^l$ | OK | `kslink.py:45-55, 105-113`; `kslink_circuits.py:44-48`; K1, K3, T1; my exhaustive frame-code check |
| $T$ correct on the whole inner space (hence on every physical state, which is a superposition of inner codes times outer codes) | OK | T1: all 38 416 codes against the locked sympy frame, per column $\le10^{-12}$ |
| Layered bound $\|(T_c^\dagger C_cT_c-T_r^\dagger C_rT_r)P\|_2\le2\varepsilon_b+\varepsilon_c$, incl. leakage | OK, with one condition the code does not check (N3) | §4 below; `kslink_evaluate.py:171-199, 220-239` |
| $\varepsilon_b$ estimator (sector-block Frobenius max + off-sector + leak + pruning, all 38 416 columns) | OK | `kslink_evaluate.py:125-163`; V1 checks it against lower bounds |
| $\varepsilon_c$ = `evaluate_j1` `total_error` on the 650 codes, includes leak amplitude and dirty scratch | OK | `j1/evaluate.py:84-131` |
| Frame qubits / scratch start and end clean | OK | covered by the bound (the target maps $P$ into $P$); S4 measures leak 0 |
| Split error reported for UB and step, not UE (audit 312 N1) | OK | `scripts/m16_results.py:99-101`; 0.675 / 0.105 / 1.465 |
| Gauss law | ISSUE (NON-BLOCKING, N1) | `kslink_evaluate.py:238`; `results/j1/kslink/step.json` `gauss_bound` |
| Truncation $j\le1$, $J_c\le2$, $\kappa\le4$ on 3 wires | OK | plan §7 item 3; X1 count $\sum\prod(2J_c+1)=38\,416$ |
| Normalisation: $T_{\rm ref}$ orthogonal; targets unitary | OK | X1; my check $5.6\times10^{-16}$ |
| Precision: float64/complex128 throughout, no GPU path | OK / N/A | |
| Randomness: seeds fixed and recorded | OK | tests `20261104+k`; results `seeds` |
| Tests exercise the production path, independent references | OK | T1, S4, B3 run production circuits against sympy/`expm_multiply` references written independently; tester 466 §4 confirmed non-self-reference |
| No hard-coded answers in source | OK (the constants 0.75 and 1.25 are the $j(j+1)$ steps, not results) | `kslink_circuits.py:175-181` |
| No silently caught exceptions | OK | none in the three new modules |
| T counting | OK | my census = 972 CX / 1 156 T / 8 rot per $T$; step $50\,574+2\cdot972=52\,518$ CX; 175 = 159 + 16 rotations |
| Provenance | OK | clean commit `8a2065c`, no code drift to HEAD |
| Doc claims backed by tests | ISSUE (NON-BLOCKING, N2, N4) | METHODS §14.12(d), plan §5 |

## 4. The layered bound (re-derived)

Let $P$ = projector on the 38 416 inner codes with `f`, `a` clean; $T_r$ the partial isometry of $T_{\rm ref}$ with $T_r^\dagger T_r=P$, $T_rT_r^\dagger=Q$; $T_r'=e^{i\phi}T_r$; $C_r=V\otimes1_M$ on $Q$. Then, using $T_c^\dagger T_c=1$ and $T_r^\dagger=PT_r^\dagger$,
$$(T_c^\dagger C_cT_c-T_r'^\dagger C_rT_r')P=T_c^\dagger C_c(T_cP-T_r')+T_c^\dagger(C_c-C_r)T_r'+T_c^\dagger(T_r'-T_cP)T_r'^\dagger C_rT_r' ,$$
and the last term needs $QC_rT_r'=C_rT_r'$, i.e. **$C_r$ maps $Q$ into $Q$**. With $\|T_c\|=\|C_c\|=1$ the three norms are $\le\varepsilon_b,\ \varepsilon_c,\ \varepsilon_b$. The left side is the full-register operator restricted to $P$, so amplitude that ends with a dirty frame qubit or scratch qubit, or outside the codes, is inside it: leakage in the intermediate frame is covered.

Conditions and where they are enforced:
1. The last layer is exactly $T_c^{-1}$: `split_layers` compares name, wires and float parameters with `basis_change_ops(True)`; `rccx`, `ch`, `cz` are self-inverse (checked). Enforced.
2. $C_c=c\otimes1$ on the $\kappa$ wires and frame qubits: `split_layers` refuses any middle gate off `SN_WIRE` + scratch. Enforced.
3. $\varepsilon_c\ge\|(C_c-C_r)Q\|$: $Q$ is not a tensor product (the range of $\kappa_c$ depends on $J_c$), but for each fixed $\kappa$ vector the restriction is $(c-V)P_{S_\kappa}\otimes|\kappa\rangle$ with $S_\kappa\subseteq$ the 650 labels, and different $\kappa$ give orthogonal outputs, so $\|(C_c-C_r)Q\|=\max_\kappa\|(c-V)P_{S_\kappa}\|\le\|(c-V)P_{650}\|$. Needs the SN projection of every frame code to be the production code of its label: **verified exhaustively** (§2.3).
4. $C_r$ maps $Q$ into $Q$: holds iff $V$ conserves every $J_c$. True for all production targets (checked for UB and step; trivially for class factors and $U_E$), and physically required (the plaquette operator acts on the inner pair at a corner as an SU(2)-invariant, so it commutes with that pair's total spin). **Not checked by `evaluate_kslink`** (N3).
5. Phases: $\phi$ cancels between $T$ and $T^\dagger$; the core's own fitted phase $\phi_c$ multiplies the whole target, which is the project's one-global-phase rule (METHODS §6).

So the bound is a true upper bound on $\|(U_{\rm circuit}-U_{\rm target})P\|_2$ for every target the project uses. The `j_diagonal` route for $U_E$ is also sound for any $V$: $T_{\rm ref}$ keeps ${\bf j}$ exactly, so a function of the $j$ wires $D$ satisfies $T_r^\dagger(D\otimes1)T_r=D$ and $\|(D-T_r^\dagger(V\otimes1)T_r)P\|\le\|(D-V)P_{650}\|$.

## 5. Issues (all NON-BLOCKING)

**N1 — The certified electric-basis Gauss bound of the step is above the Gauss tolerance, and nothing says so.** `results/j1/kslink/step.json`: `gauss_bound` $=4\cdot3.06\times10^{-11}=1.22\times10^{-10}>$ `tol_gauss` $=10^{-10}$; the verdict is `ok` because the acceptance criterion is the core's label-space residual (0.0) (`kslink_evaluate.py:234-238`, plan §3.4). In this register the label-space residual only speaks for the core $C$; a gauge-breaking error in $T$ shows up only in $\varepsilon_b$. Physics of the bound: for a physical $\psi$ ($G^a_c\psi=0$) and a gauge-invariant target, $\|G^a_cU_{\rm circ}\psi\|=\|G^a_c(U_{\rm circ}-U_{\rm t})\psi\|\le\|G^a_c\|\,\texttt{total\_error}$ with $\|G^a_c\|\le4$ at $j_{\max}=1$ (four ends of spin $\le1$) — correct constant (METHODS §6 uses 2 at $j_{\max}=\tfrac12$). Splitting $G=G_{\rm in}+G_{\rm out}$ does not improve the constant. The measured residuals (S3, S5: $\le8\times10^{-13}$) are far below the tolerance, so there is no physics problem — this is a wording gap. METHODS §14.12(d) lists "the bound $4\cdot$`total_error`" as Gauss evidence without saying it exceeds $10^{-10}$. Smallest fix: one sentence in METHODS §14.12(d) and in the M16 report: "certified electric Gauss bound $1.2\times10^{-10}$ (above `tol_gauss` by 22 %); acceptance uses the label-space residual (decision Q3) plus `total_error`; measured $\le8\times10^{-13}$". Any change to what is accepted goes through the planner.

**N2 — The optional exhaustive direct run (step 16.10) has not been done, although its default was adopted.** STATUS (2026-12-02 planner entry) lists the default "optional 1.6 core-h direct run at gate"; `results/j1/kslink/direct_check.json` does not exist. The evidence besides the certificate is sampled: 48 codes in locked S4 and 300 codes (seed 20261203, the tester's own dictionary simulator, max column error $6.2\times10^{-15}$, `results/tester/466/`) out of 38 416, i.e. 0.78 %. This is a spot check, not a certificate, and should be called that wherever "direct sim 6.2e-15 on 300 codes" is quoted (STATUS line of 2026-12-02). The certificate itself is exhaustive ($T$ on all 38 416 codes, core on all 650 labels), so correctness does not depend on 16.10. Fix: run 16.10 (`tools/run-capped`, 2 jobs, 0.3 GB each) or record in STATUS that it is skipped.

**N3 — One condition of the bound is not checked at run time: $V$ must conserve the corner spins.** `kslink_evaluate.py:224-226` accepts any $650\times650$ target. If a target mixed different $J$ vectors, $V\otimes1_M$ would send frame codes to $\kappa>2J'$ (non-frame codes), condition 4 of §4 would fail, and a small `total_error` would no longer bound anything physical. Today every production target conserves $J$ (checked), so no result is affected; the risk is M17, where targets or cores may be built differently. Fix: in `evaluate_kslink`, `ValueError` if $\max\{|V_{ab}|: J_a\ne J_b\}>0$ (labels from `SpinNetJ1().inner_labels()`, one vectorised comparison); unit test with a permuted target.

**N4 — `split_layers` and `evaluate_kslink` raise `IndexError`, not `ValueError`, when the scratch register has fewer than 13 qubits.** `kslink_evaluate.py:182-186` (`wires[w]` inside `want`). Plan §5 and METHODS §14.12(d) say every malformed circuit is a `ValueError`. Reproduced with registers `d[24]`, `f[4]`, `a[5]`. Harmless now; in an M17 loop a proposer circuit with a short `a` register would crash the evaluator instead of being refused. Fix: `if len(wires) < ks.N_DATA + ks.N_FRAME + kc.N_ANC_T: raise ValueError(...)` before `want`; add the case to V3 or a unit test.

**N5 — Informational: the certificate is dominated by the simulator's pruning bounds.** Of the step's $3.06\times10^{-11}$, $2\cdot1.79\times10^{-12}+1.76\times10^{-11}=2.11\times10^{-11}$ (69 %) is certified pruning; the true error on samples is about $6\times10^{-15}$. Margin to `tol_err` is a factor 3.3. A larger $T$ (M17 variants) or a deeper core could fail the bound while being correct; plan §8 already says what to do (shrink $T$ first, never loosen).

**N6 — Out of scope, passed on.** (a) Tester 469 found that acceptance runs of m3/m3x/m4 rewrite five tracked files `results/spinnet/certs/*.json` (a sign string inside the serialised target flips): a test path writes tracked results — spinnet track, not M16. (b) `CLAUDE.md` says numpy 2.5.2 ("never upgrade"); 125 results files, including M16, record numpy 2.5.4. Update the doc or the environment.

## 6. Answers to the specific questions

- **CG conventions:** correct and locked (Condon–Shortley via SymPy; X4; production table = locked sympy table to $8.9\times10^{-16}$). $m_L$ enters as $\mu=-m_L$ with sign $(-1)^{2j-k_L}$, $m_R$ as $\mu=m_R$; the $(p,n)$ order matches the M12 labels with no sign matrix (X2).
- **$T$ on the gauge-invariant space:** exhaustively correct on all 38 416 inner codes; physical states lie in their span (times outer codes, which $T$ does not touch).
- **Bound $2\,{\rm err}(T)+{\rm err}(C)$:** a true operator-norm upper bound on the physical (indeed full inner) space, including leakage in the intermediate frame and dirty frame/scratch qubits, under conditions 1–5 of §4; 1–3 are enforced or verified, 4 holds for every production target but is not enforced (N3).
- **300-code check:** a 0.78 % random sample with an independent simulator; supporting evidence only (N2).
- **Target and split error:** ordered 16-class $U_B$ times $U_E$, the same as M12/M14 (X3, S4); split error in UB and step records only. OK.
- **Frame qubits:** clean at the end on every input, covered by the bound; 57 qubits = 24 + 4 + 29.
- **T counting:** re-counted from the gate list, matches. The 16 constant CG rotations are synthesised like the others at $\varepsilon=10^{-6}$; how the compression headline treats them is open decision Q3 (M17).
- **Provenance:** clean commit, seeds, versions, command; no code drift to HEAD.

## 7. Verdict

**PASS WITH NOTES.** No blocking issue. The physics (conventions, frame identity, target, error bound) is correct and the tests exercise the production path against independent references. Notes N1–N4 are documentation or robustness fixes; N5 and N6 are informational.
