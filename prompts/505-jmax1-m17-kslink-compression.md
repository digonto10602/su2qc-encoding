# 505 — M17: compression of the KS-link step at $j_{\max}=1$ (`kslink_j1`): a wrap loop around the pinned M13 core, judged as a whole step by a "composition verdict"

- Date: 2026-12-03. Git commit at planning time: `420dc42`. Author: planner.
- Trigger: roadmap of `prompts/500-jmax1-plan.md` (row M17: compression of the KS-link step); coordinator request of 2026-12-03 after the gates of M13, M15 and M16 (`notes/STATUS.md`). Not an escalation.
- Builds on: `prompts/503` (M16: `j1/kslink.py`, `j1/kslink_circuits.py`, `j1/kslink_evaluate.py`; general step 52 518 CX, `results/j1/kslink/step.json`, direct check `results/j1/kslink/direct_check.json`), `prompts/504` (M15: the wrap loop `su2plaq.j1.wrap`, headline 978 CX), `prompts/501` (M13: the core, 812 CX). Audit notes addressed: `reports/audits/315-m16-kslink-general.md` N1 (Gauss residual was a duplicate of another number), N2 (direct run), N3 (target must conserve the corner spins).
- Research and measurements: `reports/research/406-jmax1-m17-kslink-compression-design.md`. Methods text: `docs/METHODS.md` §14.14 (new). Locked tests: `tests/acceptance/m17/` (42 tests, new; none changed elsewhere).
- **Rule for every agent that touches code under this plan: `graphify-out/graph.json` exists — orient with `graphify query "<question>"`, `graphify explain "<symbol>"`, `graphify path "<A>" "<B>"`, `graphify affected "<symbol>"` before grepping or reading many files, and run `graphify update .` after changing code. Put this rule into every sub-brief.**

Jargon, once. *KS link basis* = the register that stores every link as $|j,m_L,m_R\rangle$: 24 data qubits for the four inner links, 38 416 $=14^4$ inner codes (METHODS §14.12). *CG transform* = Clebsch–Gordan change of basis from two angular momenta to their coupled states $|JM\rangle$. *Basis change* $T$ = the M16 circuit that applies a CG transform at each of the four corners (972 CX). *Frame* (our label) = the basis reached after $T$: spin-network label $a=({\bf j},J_0..J_3)$ (650 values) on 16 wires, and $\kappa_c=J_c-M_c$ on the rest (625 $=5^4$ patterns; "the $M$ space"). *Core* (our label) = the pinned spin-network step circuit of M13 (812 CX). *Wrap* (our label) = a circuit post · core · pre. *Pin* (our label) = the file that names the core. *Stand-in core* = the general spin-network program of the M13 seed, used by the machinery tests. *Composition verdict* (our label) = the certificate of §3.2. *Direct method* = simulating the whole circuit on every code. *Robust key* $=(\mathrm{CX},\sum T,\rho,\sum\mathrm{depth}_{CT},\mathrm{qubits})$ over the 20 locked angle pairs (METHODS §12, §14.10).

## 0. Frozen files — what this plan may touch
- **Never edited by this plan:** the nine files hashed by M13; the files of `src/su2plaq/j1/wrap/` (hashed by the LSH archive of M15); `j1/kslink.py`, `j1/kslink_circuits.py`, `j1/kslink_evaluate.py` (M16); the shared files of `provenance.EVALUATOR_FILES`. Locked as M17-R2 with the three plan-time hashes: shared `99663fa6…`, M13 `e5412ae9…`, LSH wrap `8b88a5f0…`.
- **Added:** one package `src/su2plaq/j1/kswrap/` (imports the above), `scripts/m17_results.py`, `scripts/m17_direct_check.py`, unit tests under `tests/unit/`.
- After step 17.7 (the pin) an edit of any file in the KS wrap hash makes the `kslink_j1` archive stale; do not edit them during Phase 1.

## 1. The honest answer first
The KS-link general step is $T^\dagger$ · spin-network step · $T$. The spin-network step was compressed by M13 (50 574 → 812 CX). Measured with the prototype (`scratch/planner/j1/m17/p1_wrap_core.py`, `scratch/planner/j1/shim17/smoke.py`), the pinned core between the M16 basis change and its inverse is already a valid KS-link step:

| | CX | rotations | $T_{\rm fixed}$ | $T(10^{-6})$ | qubits | certified `total_error` |
|---|---|---|---|---|---|---|
| M16 general KS-link step | 52 518 | 175 | 68 472 | $\bar T=79\,448.4\pm15.1$ | 57 | $3.06\times10^{-11}$ |
| pinned core `r07-F3-valueflags-007` (spin-network register) | 812 | 321 | 418 | $\bar T=20\,572.1\pm17.2$ | 34 | $4.3\times10^{-13}$ |
| **seed = $T^\dagger$ · core · $T$** | **2 756** $=812+2\cdot972$ | 337 | 2 730 | 23 912 at $(0.37,0.61)$; $\bar T=23\,844.1\pm17.2$ | 46 | $4.61\times10^{-12}$ ($4.24$, $4.72\times10^{-12}$ at the alternates) |

So before any proposer runs, the KS-link row is $1-2756/52\,518=94.75\,\%$ below the general circuit in CX and $1-23\,844.1/79\,448.4=69.99\,\%$ below it in $\bar T$ (seed robust key $(2756,\ 476\,882,\ 0,\ 1\,126\,702,\ 46)$ with the angle rule of §3.6; of the 3 272 T above the core, 2 312 are fixed gates of the two basis changes and 960 are the 16 constant rotations at 60 T each). What is left for the loop is the wrap: **1 944 of 2 756 CX (70.5 %) and 2 312 of 2 730 fixed T gates** — in M15 the wrap was 38 % of the seed; here it is the larger part, and it contains the only rotations with constant angles (16, the CG angle $\cos(\phi/2)=\sqrt{2/3}$). M17 is therefore a wrap loop like M15, with one new piece: an evaluator that can judge *any* wrap as a whole KS-link step on all 38 416 codes in tens of seconds.

## 2. Decisions taken in this plan (alternatives and Digonto's decisions in §10)
1. **Design (a): wrap loop around the pinned M13 core; not a native loop.** Evidence (research note §3.1, §6): a candidate that does not contain the core can only be judged by simulating it whole — measured 1 847 core-seconds (0.51 core-h) per verdict for a circuit of the seed's size, in chunks of 32 codes (256 codes exceed the simulator cap of $5\times10^6$ amplitudes), against 13–40 s for a composition verdict; a full evaluation is three verdicts and a round has dozens of candidates. And a native candidate would have to rediscover the 812-CX magnetic circuit inside a register where each code branches into up to 81 frame states. "Both families" (c) survives only as a fallback: a program that does not call the core is judged by the direct method under the same 300 s budget, which admits small native circuits (the electric layer: 8 phase gates) and nothing of step size.
2. **Unit of compression: the whole KS-link step, with the core available as one macro.** A program writes pre and post and calls `b.core(wires)` at most once. Every candidate is judged as a whole step. Not "the basis change alone": §3.4 shows a correct wrap need not contain a correct basis change.
3. **Evaluator: the composition verdict** (§3.2) on all 38 416 inner codes, with the direct method (§3.3) as fallback. Not the layered bound $2\,{\rm err}(T)+{\rm err}(C)$ of M16: it presupposes that pre is exactly $T_{\rm ref}$ and post its gate-for-gate inverse, i.e. it rejects every relaxed wrap of §3.4, and it is looser ($1.02\times10^{-11}$ against $4.61\times10^{-12}$ for the seed).
4. **Exactness rule:** `total_error` $\le10^{-10}$ after one global phase at $(0.37,0.61)$ and, with one gate skeleton, at $(0.91,0.23)$ and $(1.70,1.00)$; ancillas clean (leak terms are part of `total_error`); **certified Gauss bound** `gauss_residual` $:=4\times$`total_error` $\le10^{-10}$ (§3.5; closes audit 315 N1).
5. **Own package `su2plaq.j1.kswrap`, own registry.** `prompts/504` foresaw M17 as "a second table entry" of `j1/wrap/registry.py`. Not done: that file and `wrap/{spec,builder,oracle,evaluate}.py` are in the hash of the LSH archive (`8b88a5f0…`), so any edit makes the 978-CX archive stale and needs a replay; and the verdict, the builder (core wires on ancillas), the oracle and the angle rule all differ. `kswrap` imports the functions `choose`, `core_circuits`, `sha256`, `strip_outer` of `j1/wrap/core.py` (that file is not edited) and lists it in its own hash.
6. **Core = the core of M15**: the M13 archive entry with the smallest robust key among the outer-blind entries, i.e. `r07-F3-valueflags-007` (812 CX), pinned in a file of its own, `compress/specs/kslink_j1-core.json`, equal to the LSH pin in every field but `encoding` (locked: G1).
7. **Stop rule: the budget of M15** — at most 4 rounds, stop after 2 rounds without a gain, at most 10 proposer sessions; `improves` is the M13 rule. (Alternative budget: §10 Q1.)
8. **Seed (round 0):** one, `wrap-general` = M16 basis change, core, inverse (2 756 CX). The M16 general circuit is the "before" row of the report, not an archive entry.
9. **Ranking: the robust key, with $\rho$ from a new angle rule** (§3.6): $\rho=0$ iff every gate parameter is linear in $(\alpha,\beta)$ **or** a constant. The existing rule (linear, no constant) fails every KS-link circuit because of the CG angle; this is decision Q3 of `prompts/503`. Headline = smallest robust key.
10. **Gate cross-check: one direct run of the headline on all 38 416 codes** (step 17.11; half a core-hour for the seed). Its pruning bound for the seed is $7.9\times10^{-12}$, so — unlike the M16 direct run ($1.84\times10^{-10}$) — it is a second certificate when `error_schur + leak + dropped` $\le10^{-10}$.

## 3. Method

### 3.1 Target and conventions
Register, codes and frame: METHODS §14.12 unchanged (three thermometer fields $2j,k_L,k_R$ per inner link; low bit `d[3l+f]`, high bit `d[12+3l+f]`; `SN_WIRE` $=(0,3,6,9,10,2,5,7,12,15,18,21,22,14,17,19)$ carries the spin-network bit $s$ after $T$; $\kappa_c$ on `KAPPA_WIRE[c]`). Target on the 38 416 codes:
$${\rm Tgt}=T_{\rm ref}^{\mathsf T}\,(V\otimes1_M)\,T_{\rm ref},\qquad V=U_B(\beta)\,U_E(\alpha)\ \ (650\times650,\ \texttt{j1.exact.inner\_target}),$$
with $T_{\rm ref}$ the exact real orthogonal frame table `kslink_evaluate.frame_table()` (344 047 non-zeros). $V$ must be diagonal in the corner spins $J_c$ (true for every class factor, METHODS §14.2); a target that is not is refused with `ValueError` (audit 315 N3). Class order and split error as M12: split error 0.675 at $\beta=0.61$ is quoted with every count. Index convention: row/column $k$ of Tgt = position in `KSLinkJ1().inner_codes()` (= electric key).

### 3.2 The composition verdict (own derivation; research note §4; locked in M17-V1..V4, V6, V7)
Input: a circuit `qc` on `d[24]` + ancillas (no register `o`, at most 62 qubits), the stripped core circuit `core` (`d[16]` + its ancillas) and $V$.
1. **Find the core.** `find_core_blocks`: all windows of `len(core.data)` consecutive instructions of `qc` whose (name, parameters) equal the core's instruction by instruction and whose qubits are the core's under one injective map. Exactly one block that touches all 16 core data qubits → continue; none (or a block that leaves a core data qubit untouched, as for the electric layer: no wire map) → direct method (§3.3); more than one → `ValueError`. The map gives the 16 core wires $w_s$ and the core's ancilla wires; pre and post are the instructions before and after the block, on all qubits of `qc`.
2. **Pre.** Simulate pre on the 38 416 codes with `evaluate.sparse_sim.run_batch` (chunks of 4 096 inputs; on `SimCapExceeded` halve the chunk, down to 64, then reason `unsimulable`) → sparse $A$ (basis state × input), pruning bound $d_{\rm pre}$ (quadrature sum of the chunks' `dropped_total`). Let $\Pi$ project on: the 16 core wires hold one of the 650 spin-network codes, the core's ancilla wires are $|0\rangle$; the other wires ("rest") are free. $\text{leak}_{\rm pre}=\|(1-\Pi)A\|_F$.
3. **Core, ideal.** ${\rm Mid}=(V\otimes1_{\rm rest})\,\Pi A$ by a sparse matrix product, rows = (label, rest pattern). If no row survives, the remaining steps run on empty sets (the verdict is then decided by $\text{leak}_{\rm pre}$; no exception). If Mid has more than `MAX_MID` $=8\times38\,416$ distinct rows → reason `unsimulable`.
4. **Post.** Simulate post **forward** on the distinct basis states of Mid → $B$, bound $d_{\rm post}$. $M=B\,{\rm Mid}$.
5. **Compare.** $P$ = projector on (valid KS code on `d`) ⊗ (all ancillas $|0\rangle$). $e^{i\varphi}={\rm tr}({\rm Tgt}^\dagger PM)/|\cdot|$, $E=PM-e^{i\varphi}{\rm Tgt}$,
$$\text{block}=\min\!\Big(\|E\|_F,\ \sqrt{\|E\|_1\,\|E\|_\infty}\Big),\qquad \text{leak}_{\rm post}=\|(1-P)M\|_F,$$
$\|E\|_1$ = largest absolute column sum, $\|E\|_\infty$ = largest absolute row sum. Both are upper bounds of $\|E\|_2$: Frobenius trivially, the second by the Schur test $\|E\|_2^2=\rho(E^\dagger E)\le\|E^\dagger E\|_1\le\|E\|_\infty\|E\|_1$.
6. **Core, real.** $\varepsilon_c$ = `total_error` of `evaluate_j1(core, SpinNetJ1(), V, method="inner_span")` (METHODS §14.6) — the same for every candidate of a task and angle pair, memoised per process; if that verdict is not ok, the wrap verdict has reason `core:<reason>`. (Early verdicts — `core:…`, `unsimulable` — carry `inf` in every error field and `n_inputs = 0`; they are verdicts, not exceptions.)
7. **Verdict.**
$$\texttt{total\_error}=\text{block}+\text{leak}_{\rm pre}+\text{leak}_{\rm post}+\varepsilon_c+d_{\rm pre}+d_{\rm post}\ \ \ge\ \ \big\|\,U P-e^{i(\varphi+\varphi_c)}\,{\rm Tgt}\,\big\|_2,$$
by the triangle inequality and unitarity only (the core never touches a rest wire, so its error operator is $E_c\otimes1_{\rm rest}$). Reasons, first that applies: `pruning_bound` ($d_{\rm pre}+d_{\rm post}>0.5\times$`tol_err`, the M12 safety net `PRUNE_FRACTION_J1`), `leak` (leaks $>$ `tol_err`), `error` (total $>$ `tol_err`), `gauss` ($4\times$total $>$ `tol_gauss`), else `ok`. Returned as the shared dataclass `su2plaq.evaluate.evaluator.Verdict` with `method="composition"`, `engine="sparse"`, `certified=True`, `n_inputs=38416`, `outer_bits_read=0`, `phase` $=e^{i(\varphi+\varphi_c)}$, `block_error`, `leak_amplitude` $=\text{leak}_{\rm pre}+\text{leak}_{\rm post}$, `dropped_total` $=d_{\rm pre}+d_{\rm post}$, `gauss_residual` $=4\times$total, and `extra` = {`core_error`, `leak_pre`, `leak_post`, `dropped_pre`, `dropped_post`, `frobenius`, `schur`, `n_mid`, `n_rest`, `n_core_inputs` (650), `gauss`: `"bound_4x_total_error"`, `prune_fraction`}.

No assumption is made about what pre and post are; post need not be an inverse of pre. Measured for the seed: block $5.75\times10^{-13}$ (Schur; Frobenius $1.53\times10^{-11}$; `svds` estimate $8.6\times10^{-14}$), $\varepsilon_c=4.33\times10^{-13}$, $d_{\rm pre}=1.79\times10^{-12}$, $d_{\rm post}=1.82\times10^{-12}$, leaks 0, `n_mid` 38 416, `n_rest` 625; 13 s at machine load 4, 40 s at load 17, peak RSS 1.4–1.5 GiB (step target; 0.4–0.5 GiB for one class factor).

### 3.3 The direct method (fallback, and the gate cross-check)
The whole circuit simulated on the 38 416 codes, $E=PM-e^{i\varphi}{\rm Tgt}$, block as above, $\text{leak}_{\rm post}=\|(1-P)M\|_F$, $d_{\rm post}$ = the pruning bound; `method="direct"`, `core_error = leak_pre = dropped_pre = 0`, `n_core_inputs = 0`. Used by the evaluator when there is no usable core block, and by `scripts/m17_direct_check.py` on the headline (there with the ARPACK largest singular value in addition). Measured for the seed (scripts `p5_direct_seed.py`, `p6_assemble.py`): 2-norm $1.1\times10^{-13}$, Schur bound $7.1\times10^{-13}$, Frobenius $1.96\times10^{-11}$, leak 0, pruning bound $7.9\times10^{-12}$, 1 847 core-seconds, peak RSS 1.07 GiB.

### 3.4 What a wrap must satisfy (own derivation by Schur's lemma; research note §5; locked in M17-V3, E2)
With pre $=(1\otimes G)\,T_{\rm ref}$ and post $=$ pre$^\dagger$, the wrap equals Tgt for **any** isometry $G$ of the $M$ space into the non-core wires, and $G$ may depend on the corner spins $J_c$ — because the core is $V\otimes1$ and $V$ commutes with every function of the $J_c$. Consequences:
- **Allowed:** garbage that is a function of $(J_c,M_c)$ left on spare wires during the core (also in superposition); a phase that depends on $J_c$ only, or any $M$-dependent phase/recoding that post undoes; a post that is not the gate-for-gate inverse of pre; core wires on ancillas.
- **Not allowed (error of order one):** garbage, a phase, or a recoding of the $M$ space that depends on a **link** spin (the core changes link spins); an $M$-dependent phase that is not undone; exchanged core wires; a core ancilla that is not $|0\rangle$ at the block.
- Measured with the pinned core (`p4_variants.py`): reference, corner-bit copy, $S$ on a corner wire, $J$-controlled recoding of $\kappa$: $4.6\times10^{-12}$ (valid); link-bit copy 41, $S$ on a link wire 9.3, link-controlled recoding 28.6, $Z$ on a $\kappa$ wire not undone 12, exchanged wires 114, no inverse 188 (invalid; Frobenius-type bounds over 38 416 columns, hence $>2$).
The rule is a guide for proposers; **only the whole-step verdict decides.**

### 3.5 Gauss law (audit 315 N1)
A KS code state is not gauge invariant by itself, so the statement is "Gauss-law states stay Gauss-law states": for $G^a_c\psi=0$, $\|G^a_c\,U\psi\|=\|G^a_c(U-e^{i\varphi}{\rm Tgt})\psi\|\le\|G^a_c\|\cdot$`total_error`, because Tgt commutes with $G^a_c$ (the generators act on the $M$ space at fixed $J_c$). Four ends of spin $\le1$ meet at a corner, so $\|G^a_c\|\le4$. Hence `gauss_residual` $:=4\times$`total_error`, required $\le$ `tol_gauss` $=10^{-10}$, i.e. effectively `total_error` $\le2.5\times10^{-11}$. Seed: $1.7$–$1.9\times10^{-11}$ at the three pairs (margin factor 5.3).

### 3.6 Costs and the angle rule
`compress.metrics.metrics` unchanged (CX, $T_\varepsilon$ by pygridsynth at $\varepsilon=10^{-6}$, depth, qubits) plus `core_calls` = the number of `Builder.core` calls reported by the build worker (0 or 1). `robust.linear_or_constant(circuits, pairs)`: circuits at the 20 locked pairs first, the nominal pair after; every gate parameter must be $c_a\alpha+c_b\beta$ (least squares on the 20 pairs, residual $\le10^{-9}$ at all pairs, the existing `LINEAR_TOL`) **or** the same number at all pairs (spread $\le$ `CONST_TOL` $=10^{-12}$); returns `(ok, "ok" | reason, n_const)` with `n_const` the number of constant non-zero parameters. $\rho=0$ iff ok. The constant rotations cannot be removed exactly in Clifford+T ($\sqrt{2/3}\notin\mathbb Z[1/\sqrt2,i]$; Giles–Selinger, arXiv:1212.0506) and are charged through $\sum T$.

### 3.7 Report numbers
`summary_numbers(core_cx, wrapped_cx, headline_cx)`: `core_cx` 812; `wrapped_cx` = CX of the seed = core + 2·972 = 2 756; `headline_cx`; `native_gain_cx` = wrapped − headline ($\ge0$); `overhead_cx` = headline − core (the price of the KS-link register over the spin-network register). With them: $\bar T\pm$ standard error over the 20 pairs, qubits, rotations (linear + constant), `total_error` and its split (block, core, leaks, pruning) at the three pairs, the certified Gauss bound, the direct-check numbers, the split error 0.675, and the reductions against the M16 general circuit: `cx_vs_general` $=1-{\rm CX}_{\rm headline}/52\,518$, `t_bar_vs_general` $=1-\bar T_{\rm headline}/79\,448.4$.

## 4. Interface (stubs first; the locked tests call exactly these)
```python
# src/su2plaq/j1/kswrap/__init__.py (docstring only)
# src/su2plaq/j1/kswrap/registry.py
KSWRAP_FILES = ("registry.py", "spec.py", "core.py", "builder.py", "oracle.py", "compose.py", "evaluate.py", "robust.py")
@dataclass(frozen=True)
class KSWrapInfo: name; factory="su2plaq.j1.kslink:KSLinkJ1"; core_encoding="spinnet_j1"; kinds=("step","UB","UE","class")
                  loop_kind="step"; evaluator_files=(); registers=(); max_qubits=62; nominal=(0.37, 0.61)
def names() -> tuple                   # ("kslink_j1",)
def info(name) -> KSWrapInfo           # ValueError for an unknown name (also "lsh_j1", "spinnet_j1")
def get(name)                          # the encoding object, built once (KSLinkJ1)
def evaluator_files(name) -> list      # j1.compress.registry.evaluator_files("spinnet_j1") + j1/kslink.py, j1/kslink_circuits.py,
                                       # j1/kslink_evaluate.py, j1/wrap/core.py + the eight KSWRAP_FILES; FileNotFoundError if one is missing
def code_hash(name) -> str             # provenance.code_hash(files=evaluator_files(name))
# registers of kslink_j1: link l = (3l, 3l+1, 3l+2, 12+3l, 12+3l+1, 12+3l+2); corner c = (P1, P2, N1, N2) of kslink_circuits.CORNER_WIRES[c]

# src/su2plaq/j1/kswrap/spec.py
@dataclass
class KSWrapSpec: encoding; kind; alpha; beta; sigma=None; core_sha256=""; alt_angles=ALT_ANGLES; tol_err=1e-10; tol_gauss=1e-10
                  eps=1e-6; eval_budget_s=300.0; support_cap=5_000_000; max_qubits=None; cell_k=8; trial_seed=0
    def to_dict(self); def sha256(self); def with_angles(self, a, b); def peak_qubit_cap(self)
    def core_spec(self)                # j1.compress.spec.J1Spec("spinnet_j1", same kind / angles / sigma)
def default_spec(encoding="kslink_j1", kind="step", sigma=None, core_sha256="") -> KSWrapSpec
# ValueError: unknown encoding or kind; kind "class" without sigma in 0..15; sigma with another kind

# src/su2plaq/j1/kswrap/core.py
from su2plaq.j1.wrap.core import core_circuits, sha256, strip_outer     # re-exported, not re-implemented
PIN_FILE = "compress/specs/kslink_j1-core.json"
def choose(root=None) -> dict          # wrap.core.choose(root) with "encoding": "kslink_j1"
def pin(root=None, require_tag=True) -> dict     # step 17.7; refuses to overwrite; needs git tag milestone-13
def pinned(root=None) -> dict
def core_verdict(qc, spec) -> Verdict  # evaluate_j1(qc, SpinNetJ1(), oracle.target(spec), method="inner_span"), memoised per process

# src/su2plaq/j1/kswrap/builder.py
BASIS, MACROS, MACRO_COST, BuilderError                # re-exported from su2plaq.compress.builder
def set_core(spec, qc) -> None; def seal() -> None     # called by the build worker only
class Builder(su2plaq.compress.builder.Builder):       # Builder(spec): 24 fixed qubits; registers d, link0..3, corner0..3; no "o"
    core_calls: int
    def core(self, wires) -> None      # core data qubit s on wires[s]; each wire a data qubit or a currently allocated ancilla; the core's
                                       # ancillas on fresh qubits, freed afterwards.  BuilderError: no core installed, a second call,
                                       # not 16 distinct valid wires

# src/su2plaq/j1/kswrap/oracle.py   (what programs may import, with .builder and numpy)
def labels(spec); def codes(spec); def core_codes(spec); def corner_spins(spec); def target(spec)     # as j1.wrap.oracle; codes = 38 416
def link_states() -> tuple             # ((j, m_L, m_R, 6-bit code), ...) for the 14 link states, LinkSpace(1.0) order
def corner_geometry() -> dict          # {"corner_inner", "corner_wires", "j_wires", "sign_wires"}
def corner_cg(c) -> tuple              # rows (2j_p, k_p, 2j_n, k_n, 2J, J-M, amplitude incl. the left-end signs), k = value of the m field
def reference_basis_change() -> dict   # {"ops", "sn_wire", "kappa_wire", "n_frame": 4, "n_scratch": 13, "phi"}; ops on wires 0..23 data,
                                       # 24..27 frame, 28..40 scratch: (name, wires...) or ("rz", angle, wire)

# src/su2plaq/j1/kswrap/robust.py
CONST_TOL = 1e-12
def linear_or_constant(circuits, pairs) -> tuple       # (ok, "ok" | reason, n_const); §3.6

# src/su2plaq/j1/kswrap/compose.py
N_CODES = 38416; GAUSS_FACTOR = 4.0; MAX_MID = 8 * N_CODES; MIN_CHUNK = 64
def find_core_blocks(qc, core) -> list; def count_core_blocks(qc, core) -> int
def split_wrap(qc, core) -> dict       # {"pre", "post" (circuits on all qubits of qc), "wires" (16), "ancilla" (sorted), "start", "stop"};
                                       # ValueError unless exactly one block that touches all 16 core data qubits
def target_matrix(target) -> scipy.sparse.csr_matrix   # Tgt (38 416 square); ValueError: not 650 x 650, or changes a corner spin
def evaluate_direct(qc, target, *, tol_err=1e-10, tol_gauss=1e-10, cap=5_000_000, chunk=4096, prune_fraction=None) -> Verdict
def evaluate_wrap(qc, core, target, core_verdict=None, *, tol_err=1e-10, tol_gauss=1e-10, cap=5_000_000, chunk=4096,
                  prune_fraction=None) -> Verdict      # §3.2; core None or no usable block -> §3.3.  ValueError: first register not d[24],
                                                       # a register o, more than 62 qubits, bad target, more than one core block

# src/su2plaq/j1/kswrap/evaluate.py
ALLOWED_PROJECT_IMPORTS = {"su2plaq.j1.kswrap.oracle", "su2plaq.j1.kswrap.builder"}
def scan_source(source: str) -> dict                   # program header; ContractError
def evaluate_circuit(qc, spec, mode="full", alt_circuits=None, *, cores=None, core_calls=None, ...) -> ProgramResult
def build_circuits(source: bytes, specs, core_source: bytes, timeout=120.0) -> (circuits, discoveries, core_calls, cores)
def evaluate_program(path, spec, mode="full", *, core) -> ProgramResult   # ValueError: bad mode, sha256(core) != spec.core_sha256
# worker: python -m su2plaq.j1.kswrap.evaluate --worker <program> <specs.json> <core.qpy> <out.qpy> <meta.json>

# src/su2plaq/j1/kswrap/loop.py
STOP_MAX_ROUNDS, STOP_NO_GAIN_ROUNDS, STOP_MAX_SESSIONS = 4, 2, 10
SEED_FAMILY, SEED_LABELS = "seed", ("wrap-general",); BASIS_CHANGE_CX = 972
SEED_PROGRAM: str                                      # text of compress/programs/kslink_j1/seed/000-wrap-general.py (gate list from the oracle)
def improves(new, old) -> bool; def summary_numbers(core_cx, wrapped_cx, headline_cx) -> dict
def seed_round(root=None, dry_run=False); def run_round(round, ...); def robust_metrics(program_path, root=None)
def headline(root=None, refresh=False); def stop_state(root=None); def make_brief(round, family, root=None)
# CLI: tools/run-capped python -m su2plaq.j1.kswrap.loop {pin | seed | candidate <program> --trial|--full | round N | headline | stop | brief N F}

# src/su2plaq/j1/kswrap/render.py   (unhashed texts: register description, task specification, brief note)
# scripts/m17_results.py       -> results/j1/kslink/compressed.json
# scripts/m17_direct_check.py  -> results/j1/kslink/compressed_direct_check.json
```
`evaluate.py`, `loop.py` and `render.py` follow `j1/wrap/{evaluate,loop,render}.py` function by function (program scan and audit guard, build worker, modes `trial` = nominal verdict only / `full` = three pairs + skeleton + measured T count, rounds, attempts log, shared `compress.archive.Archive`, entries stamped with `kswrap.registry.code_hash`, Lean field `n_a`, robust cache in the M13 format built in chunks of 3 specs, stop state file), with these differences: the verdict is `compose.evaluate_wrap(qc, cores[i], oracle.target(spec), core.core_verdict(cores[i], spec))` under the time limit `eval_budget_s`; a circuit with more than one core block is reason `contract`; `SimCapExceeded`/`MAX_MID` give reason `unsimulable`; the robust record carries `"angle_rule": "linear_or_constant"`, `"angle_linear_or_constant": bool`, `"n_const": int` and $\rho$ from §3.6; the brief contains the register description, §3.4, the three summary numbers and the evaluation cost. No exception is caught silently; the worker reports failures of proposer code as in M13/M15. A planner prototype of the locked surface exists in `scratch/planner/j1/shim17/proto/kswrap/` (gitignored; it passes the 37 non-gate tests and, on a prototype root, the five gate checks). It may be read as a worked example; production code and its unit tests are the builder's.

Program contract: one file `compress/programs/kslink_j1/<family>/NNN-slug.py`; docstring `SUMMARY:` (+ at most 3 `DISCOVERY:` lines); `FAMILY`, `PARENT`; `def build(spec) -> Builder` (`from su2plaq.j1.kswrap.builder import Builder`); must handle `spec.kind == "step"`; allowed project imports: `su2plaq.j1.kswrap.oracle`, `su2plaq.j1.kswrap.builder`.

Artefacts: `compress/specs/kslink_j1-core.json` (the eleven keys of the LSH pin, `encoding = "kslink_j1"`); `compress/programs/kslink_j1/`; `compress/briefs/kslink_j1/`; `compress/attempts/kslink_j1.jsonl`; `compress/archive/kslink_j1/`; `results/compress/kslink_j1/{round-NNN.json,robust.json,stop.json}`;
- `results/j1/kslink/compressed.json`: the keys of `results/j1/lsh/compressed.json` — `encoding, kind, jmax, provenance, core (= the pin), evaluator_sha256, shared_evaluator_sha256, angle_set_sha256, spec_sha256, params, headline, archive_best, seed, summary, split_error_nominal, stop {reason, last_round, sessions, …}, round_history, general, reduction, extra` — with `headline` = {`id, family, round, program_path, program_sha256, robust_key, t_mean, t_mean_sem, metrics {cx, qubits, n_rot, t_fixed, t_eps, depth_ct}, t_eps_per_pair, angle_rule, n_const, core_calls, verification {method, total_error, gauss_residual, block_error, extra, alternates}, verification_basis: "fresh_full_evaluation", synthesis`}, `general` = {`cx, t_fixed, n_rot, qubits, t_bar, t_bar_sem, source: "results/j1/kslink/step.json", basis_change_cx: 972`}, `reduction` = {`cx_vs_general, t_bar_vs_general`} (§3.7).
- `results/j1/kslink/compressed_direct_check.json` (script modelled on `scripts/m16_direct_check.py`: content-keyed chunk cache, resumable, `--jobs 2`; sub-batches of 32 codes, halved on `SimCapExceeded`): `encoding, kind: "compressed_step_direct_check", jmax, provenance, complete, certificate, params {alpha, beta, headline_id, program_sha256, core_program_sha256, evaluator_sha256, …}, result {n_inputs, error (ARPACK largest singular value of E, seeded), error_schur, error_frobenius, leak, dropped_quadrature, phase}, checks {tol: 1e-10, error_plus_leak (= error_schur + leak), headline_total_error}, chunks [{start, stop, dropped_total, …}], resources`.

## 5. Steps (ids under `tests/acceptance/m17/`; `tools/pytest-safe -n 4`; at most two capped processes at a time)

**Phase 0 — machinery, with the stand-in core.**

| step | content | done-check (must be green) |
|---|---|---|
| 17.0 | Stubs for every name of §4 (`NotImplementedError`), the eight hashed module files present. | `pytest --collect-only -q tests/acceptance` clean (647 tests); every m17 test fails with `PENDING` or "missing … file". |
| 17.1 | `compose.py`: `find_core_blocks`, `count_core_blocks`, `split_wrap`, `target_matrix`. | `test_j1_kswrap_compose.py::test_M17_C1_split_wrap` |
| 17.2 | `compose.py`: `evaluate_wrap`, `evaluate_direct` (§3.2, §3.3). Builder unit tests required: empty mid set; chunk halving on a forced small cap; `MAX_MID`; reasons `pruning_bound`, `leak`, `error`, `gauss`, `core:…`; the phase of the verdict; a Schur-test property test ($\sqrt{\Vert E\Vert _1\Vert E\Vert _\infty}\ge\Vert E\Vert _2$ on seeded random sparse matrices). | `::test_M17_V1_reference_wrap[0]`, `::test_M17_V2_bound_is_honest_and_independent_reference`, `::test_M17_V3_whole_step_verdict_decides` (11), `::test_M17_V4_small_defect_is_resolved`, `::test_M17_V5_direct_method`, `::test_M17_V7_refusals`; slow: `::test_M17_V1_reference_wrap[15]`, `::test_M17_V6_direct_equals_composition_on_all_codes` |
| 17.3 | `registry.py`, `spec.py`, `robust.py`. | `test_j1_kswrap_machinery.py::test_M17_R1_registry_and_spec`, `::test_M17_R2_hashes_are_isolated`, `::test_M17_A1_angle_rule_linear_or_constant` |
| 17.4 | `core.py`, `builder.py`, `oracle.py`. | `::test_M17_B1_builder_and_core_macro`, `::test_M17_E5_oracle` |
| 17.5 | `evaluate.py` (scan, worker, verdict, metrics with `core_calls`). | `::test_M17_E1_reference_wrap_is_exact[UE-trial-direct]`, `::test_M17_E2_program_variants` (7), `::test_M17_E3_native_program_and_core_checks`, `::test_M17_E4_wrap_of_the_general_step_is_the_m16_circuit`; slow: `::test_M17_E1_reference_wrap_is_exact[class-full-composition]` |
| 17.6 | `loop.py`, `render.py`, CLI. Builder unit tests required (tmp roots, stand-in core, a small kind through a test hook): the seed round writes program, round file, archive entry and stop state; an identical second program is skipped as seen; `headline` picks the smallest robust key; `stop_state` reasons `no_gain` / `max_rounds` / `max_sessions` on synthetic round files; the robust record has the three angle-rule fields; the brief contains the register description, §3.4 and the three summary numbers. | `::test_M17_L1_stop_rule_and_summary_numbers`, `::test_M17_L2_seed_program`; unit tests green |

**Phase 1 — the loop.** (Tag `milestone-13` exists; the M13 archive is final.)

| step | content | done-check |
|---|---|---|
| 17.7 | `python -m su2plaq.j1.kswrap.loop pin` → `compress/specs/kslink_j1-core.json`. Commit. | `test_j1_kswrap_gate.py::test_M17_G1_core_pin` |
| 17.8 | Seed round: `wrap-general` archived; `wrapped_cx` = 812 + 1 944 = 2 756. | round file; archive with one valid entry, 2 756 CX, method `composition`, robust key $(2756,\ 476\,882,\ 0,\ \cdot,\ 46)$; nominal `total_error` about $4.6\times10^{-12}$ (prototype value; a value more than a factor 2 away needs an explanation before going on). Tester reads them; G2 needs 17.10 |
| 17.9 | Rounds 1..≤4, up to 3 proposer sessions per round, one family each. Suggested families for round 1: **F1-transcoder** — a cheaper *exact* basis change into the same frame (the corner CG circuit is 243 CX: adder, slot index, controlled rotations, frame code; relative-phase Toffolis inside compute/uncompute pairs, sharing between the four corners, scratch reuse); **F2-relaxed** — the freedom of §3.4 (leave the $M$ space in whatever $J$-dependent encoding is cheapest, keep functions of $(J_c,M_c)$ as garbage, drop phases that are functions of $J$, choose the 16 core wires incl. ancillas and polarities, a post that is not the mirror of pre); **F3-tcount** — $\sum T$, rotations and qubits at fixed CX (2 312 of the 2 730 fixed T gates and all 16 constant rotations sit in the wrap; 46 qubits). Briefs by `make_brief`; proposers write only under `compress/programs/kslink_j1/`; candidates are tried in mode `trial` (one verdict) before `full`; every evaluation through `tools/run-capped`, at most two at a time. Stop by `stop_state`. | `results/compress/kslink_j1/stop.json` has `stop: true` |
| 17.10 | `scripts/m17_results.py` on a clean commit → `results/j1/kslink/compressed.json`. | `::test_M17_G2_archive_summary_and_live_headline`, `::test_M17_G3_second_engine`, `::test_M17_G4_before_after` |
| 17.11 | `tools/run-capped python scripts/m17_direct_check.py --jobs 2` on the headline → `results/j1/kslink/compressed_direct_check.json`. | `::test_M17_G5_direct_whole_step_check` |
| gate | tester `full` (m1..m17, unit, lock); auditor on the M17 diff (in particular: the proof of §3.2 against `compose.py`, §3.4 against the headline program, no frozen file changed); benchmark (full evaluation of the headline, seed round wall time, one composition verdict); tag `milestone-17`; report (core / wrapped / headline CX, split of `total_error`, direct check, reductions against the M16 general circuit, split error). | |

## 6. Acceptance tests added (42; none changed) and tolerances
`tests/acceptance/m17/_progs.py` (the planner's own gate list of the basis change, typed from `prompts/503` Appendix A and independent of `kslink_circuits`; program texts: reference wrap, 7 variants, a native electric layer), `_util.py`, `test_j1_kswrap_compose.py` (C1, V1 ×2, V2, V3 ×11, V4, V5, V6, V7 = 19), `test_j1_kswrap_machinery.py` (R1, R2, B1, E1 ×2, E2 ×7, E3, E4, E5, A1, L1, L2 = 18), `test_j1_kswrap_gate.py` (G1–G5). Slow: V1[15], V6, E1[class-full-composition]. Run on the prototype (served as `su2plaq.j1.kswrap` by `scratch/planner/j1/shim17/sitecustomize.py`): all 37 non-gate tests pass (320 s wall at `-n 4`, the three slow ones included); the five gate checks pass on a prototype root built from the seed (research note §10); without the prototype all 42 fail as intended (37 with `PENDING`, 5 with "missing … file"); `pytest --collect-only -q tests/acceptance` is clean (647 tests) and `python tools/check_lock.py` reports `LOCK OK`.

| quantity | tolerance | justification |
|---|---|---|
| `total_error` of valid wraps (V1, V3 valid, V5, E1–E3, L2, G2) | $10^{-10}$ | the project's exact-angle rule (METHODS §6). Measured: class-0 reference $4.14\times10^{-12}$ (block $2.9\times10^{-13}$, core $2.4\times10^{-13}$, pruning $1.79+1.82\times10^{-12}$), seed step $4.24$–$4.72\times10^{-12}$ |
| certified Gauss bound $4\times$`total_error` (same tests) | $10^{-10}$ | §3.5: $\Vert G^a_c\Vert \le4$; equivalent to `total_error` $\le2.5\times10^{-11}$; measured margin factor 5.3 for the seed step, 6.0 for class 0, 3.0 for class 1111 wrapped around its 16 974-CX general circuit (V1[15], V2) |
| identities of a verdict (`_util.good`) | $10^{-18}$ (sums), $10^{-24}$ (the min) | the fields are sums / a min of the same float64 numbers; one rounding of numbers $\le10^{-10}$ is $\le10^{-26}$ |
| invalid variants (V1 at $-\beta$, V3, V5, E2) | `total_error` $>10^{-3}$ | operator errors of order one; measured $\ge9.3$ |
| honest bound against an independent reference (V2) | $\Vert M-e^{i\varphi}R\Vert _2+\text{leak}\le$ `total_error` $+10^{-12}$ | the bound is rigorous at the verdict's own phase; $10^{-12}$ for the `expm_multiply` reference (the slack of M16-S4). Measured (class 1111, 48 codes): error $1.15\times10^{-12}$, leak $1.55\times10^{-12}$, `total_error` $8.46\times10^{-12}$ |
| small defect (V4): phase $p(10^{-6})$ on one data qubit | $10^{-7}<$ `block_error` $<10^{-5}$ | exact operator distance between $5\times10^{-7}$ (best phase) and $10^{-6}$; the Schur bound can overestimate by at most $\sqrt{\Vert {\rm Tgt}\Vert _1\Vert {\rm Tgt}\Vert _\infty}=4.10$ for this target; measured $2.07\times10^{-6}$ (Frobenius $5.0\times10^{-5}$) |
| direct = composition (V6) | both valid; $\lvert e^{i\varphi_{\rm comp}}-e^{i\varphi_{\rm dir}}\rvert\le$ total$_{\rm comp}$ + total$_{\rm dir}$ | both verdicts bound the distance of the same operator $UP$ to a phase times Tgt, and $\Vert {\rm Tgt}\Vert _2=1$. Measured: totals $4.14\times10^{-12}$ and $6.09\times10^{-12}$, phase difference $1.3\times10^{-16}$ |
| `target_matrix` against `m16/_ref` (V7) | $10^{-12}$ entrywise | two float64 products of CG tables with entries $\le1$ and $\le81$ terms per column; measured agreement of the tables $2.7\times10^{-15}$ (research note 405 §3.1) |
| CG table of the oracle (E5) | $10^{-12}$ | closed-form coefficients evaluated twice in float64 |
| counts (E1, E4, G2, G4) | exact integers | CX(wrap) = CX(core) + 2·972; rotations + 16; step with the stand-in core = M16's 52 518 CX, 68 472 fixed T, 175 rotations |
| angle rule (A1) | linear residual $10^{-9}$ (existing), constant spread $10^{-12}$ | a constant is one float64 expression evaluated identically at every pair (spread 0); $10^{-12}$ tolerates a different association order (a few ulp) and is three orders below the linear tolerance |
| second engine on 12 seeded codes (G3) | error + leak + dropped $\le10^{-10}$ | exact-angle rule; measured on the prototype root (seed wrap of the pinned core): $1.5\times10^{-13}$ |
| direct check of the headline (G5) | `error_schur + leak` $\le10^{-10}$; `error` $\le2\times$`total_error`(headline) + `dropped_quadrature` $+10^{-12}$ | the first is the exact-angle rule with a rigorous norm bound. The second says the composition bound is honest: the true distance is $\le$ `total_error` at the verdict's phase; the direct run fits its own phase, off by at most $\Vert E\Vert _F/\Vert {\rm Tgt}\Vert _F\le\Vert E\Vert _2$ (factor 2), and has its own pruning error; $10^{-12}$ for the reference. Measured for the seed: $7.1\times10^{-13}+0$; $1.1\times10^{-13}\le2\times4.61\times10^{-12}+7.9\times10^{-12}+10^{-12}$ |
| quoted reductions (G4) | $10^{-12}$ | recomputed ratios of recorded numbers |
| stop constants (L1) | 4, 2, 10 | §2.7 |
| tie rule in `improves` (L1) | $\sum T$ within $20N_{\rm rot}$ at equal CX, $N_{\rm rot}$, $T_{\rm fixed}$ | the M13 rule (pygridsynth word lengths vary by about one T per rotation and pair) |

G1–G5 read artefacts and fail with "missing … file" until Phase 1 has run. Run m17 with `tools/pytest-safe -n 4` (non-gate tests peak at 0.5 GiB per worker plus 0.3 GiB build workers; G2 at 1.5 GiB).

## 7. Do-not-retry
1. Adding `kslink_j1` to `su2plaq.j1.wrap.registry` or `su2plaq.j1.compress.registry`, or editing any file hashed by M13 or by the LSH wrap loop (R2 fails; the 812-CX or the 978-CX archive goes stale).
2. `evaluate_j1` with `KSLinkJ1` (it enumerates the 650 labels of a 16/24-bit *label* register; the KS register has 38 416 codes and a target that is not a label matrix).
3. The layered bound $2\,{\rm err}(T)+{\rm err}(C)$ as the loop's verdict: it only applies when pre is exactly $T_{\rm ref}$ and post its gate-for-gate inverse (§2.3).
4. Judging a candidate by "is pre a correct basis change": too strict (§3.4) and not sufficient (post and the wire order matter).
5. The direct method for every candidate: 0.5 core-h per verdict, chunks of 32 codes (§2.1). It is the fallback for small circuits and the one-off gate check.
6. Bounding $\|E\|_2$ by the Frobenius norm alone: $1.5\times10^{-11}$ of rounding noise for the seed, 27 times the Schur bound; with the factor 4 of the Gauss criterion it would eat a quarter of the budget.
7. `svds` (ARPACK) as part of a certificate: it is an estimate from below. It is reported by the direct check only.
8. A native-step family (§2.1), and giving wrap circuits an outer register (24 + 32 qubits leave 6 ancillas; the core alone needs 18).
9. A gate-list seed that inlines the core (unreadable; `prompts/504` §7.5).

## 8. Risks and stop conditions
- **The loop finds little.** The M16 basis change was already written with relative-phase Toffolis. Then the headline is the seed or close to it, and the report says so (stop reason `no_gain`); the 94.75 % reduction against the general circuit stands either way.
- **A valid candidate is rejected by the Gauss criterion** (`total_error` between $2.5\times10^{-11}$ and $10^{-10}$, reason `gauss`). Expected to be rare (seed: $4.6\times10^{-12}$, of which $3.6\times10^{-12}$ is the pruning bound, which grows with the number of gates in pre and post — shorter candidates have less). If it happens to a candidate that would be the headline: stop and ask (§10 Q2); do not change `tol_gauss`.
- **Evaluator soundness.** The composition verdict is new. Guards: V2 (independent reference), V3 (eleven variants), V6 and G5 (direct method on all codes), G3 (second engine). If G5 fails for a headline that the composition verdict accepts, that is an evaluator bug: fixer, then planner; no result is reported.
- **Superposed garbage** (a candidate that spreads the $M$ space with Hadamards) raises `n_mid`; above $8\times38\,416$ the verdict is `unsimulable`. This is a resource limit, not a statement about the circuit; say so in the brief.
- **Memory.** One step verdict peaks at 1.5 GiB; a full evaluation runs its three verdicts in one process; never more than two evaluations at a time (11 G slice).
- **Stop and ask Digonto** if: an agent believes a locked M17 test or tolerance is wrong; the pin differs from the LSH pin; a valid candidate has fewer CX than the core (812) — report, do not suppress; the direct check contradicts the headline verdict and no bug is found; the loop would need more than the budget of §2.7.
- Escalation counters as in the global rules.

## 9. Expected cost
- Phase 0: the prototype of the locked surface is about 1 100 lines (`compose` 329, `evaluate` 280, `oracle` 127, `registry` 75, `core` 69, `loop` 66, `spec` 65, `builder` 56, `robust` 28) plus the round / headline / brief functions and `render.py` adapted from `j1/wrap/`. m17 non-gate tests: all 37 in 320 s wall at `-n 4` (about 20 CPU-minutes; a test with one composition verdict takes 25–55 s under that load; slow ones: E1 full 121 s, V6 129 s, V1[15] 53 s), below 0.5 GiB per worker.
- Phase 1: one composition verdict 13–40 s; a full evaluation of the seed 150 s wall at machine load 13 (three verdicts of 25–27 s each including the core verdict, builds, T count), 1.5 GiB; robust key (20 more builds and T counts): 82 s; at most 4 rounds × 3 proposer sessions; direct check of the headline: 0.5 core-h for a circuit of the seed's size (two jobs: 16 minutes wall), 1.1 GiB; G2 64 s (1.5 GiB), G3 10 s. No cluster allocation.

## 10. Decisions for Digonto (defaults in force until he says otherwise)
- **Q1 — How much loop.** (a) *default:* the M15 budget, 4 rounds / 2 without gain / 10 sessions, as instructed. (b) 6 / 2 / 15: here 70 % of the seed's CX is open (M15: 38 %), and M15 still gained CX in round 3; costs about 5 more proposer sessions; needs a planner erratum (L1 locks 4, 2, 10). (c) no proposer rounds: steps 17.7, 17.8, 17.10, 17.11 only; the KS-link row is "core + 1 944 CX" at zero LLM cost.
- **Q2 — The Gauss criterion.** (a) *default:* certified, `gauss_residual` $=4\times$`total_error` $\le10^{-10}$ (effectively `total_error` $\le2.5\times10^{-11}$; the seed has a factor 5 of margin). (b) report the certified bound but accept up to `total_error` $\le10^{-10}$ (`tol_gauss` $=4\times10^{-10}$): keeps the exact-angle rule identical to the other encodings, at the price that the statement "Gauss residual $\le10^{-10}$" is then not certified for a candidate in the gap.
- **Q3 — Angle rule.** *Default:* $\rho=0$ for "linear or constant" (decision Q3 of `prompts/503`, now locked in A1). Alternative: keep "linear only", so every KS-link circuit has $\rho=1$ — changes no ranking inside this loop, only how the row reads next to the other encodings.
- **Q4 — Direct check at the gate.** *Default:* required (G5), 0.5 core-h on this machine. Alternative: drop G5 and rely on V6 + G3 (planner erratum needed).
- **Q5 — Where the loop lives.** *Default:* own package `su2plaq.j1.kswrap` (§2.5). Alternative: extend `su2plaq.j1.wrap` and replay the LSH archive of M15 under a new hash.

## 11. Coordinator
Run `~/.claude/bin/acceptance-lock "prompts/505-jmax1-m17-kslink-compression.md"`, reset counters in STATUS, start step 17.0 (Phase 0).
