# 406 — Research note: design of the KS-link compression loop (M17) at $j_{\max}=1$

- Date: 2026-12-03. Git commit: `420dc42` (planning started at `bf2ebde`). Author: planner.
- Plan written from this note: `prompts/505-jmax1-m17-kslink-compression.md`. Plans in force before: `prompts/500` (roadmap, row M17), `prompts/503` (M16, the general KS-link step), `prompts/504` (M15, the LSH wrap loop), `prompts/501` (M13, the core).
- Related: `reports/research/405` (KS link basis and the LSH wrap loop), `reports/audits/315-m16-kslink-general.md` (notes N1–N3), `reports/audits/316` (M15), `docs/METHODS.md` §14.12–14.14.
- All numbers below were produced in the `coding` env through `tools/run-capped` / `tools/pytest-safe` with the planner prototypes under `scratch/planner/j1/m17/` and `scratch/planner/j1/shim17/` (gitignored), at the nominal angle pair $(\alpha,\beta)=(0.37,0.61)$ unless stated. No production file was edited.

## 1. What was asked
Decide, with measurements, how the one-step circuit of the Kogut–Susskind (KS) link basis at $j_{\max}=1$ is compressed: (a) a "wrap" loop around the already compressed spin-network circuit, as the LSH loop of M15, (b) a loop on native KS-link circuits, or (c) both; and fix the evaluator, the exactness rule, the ranking key, the stop rule and the reported numbers.

Jargon, once. *KS link basis* = the register that stores every link as $|j,m_L,m_R\rangle$ (24 data qubits for the four inner links, 38 416 $=14^4$ inner codes; METHODS §14.12). *CG transform* = the Clebsch–Gordan change of basis from a product of two angular-momentum states to the coupled states $|JM\rangle$. *Frame* (our label) = the basis $|{\bf j};J_c,M_c\rangle$ reached after a CG transform at each of the four corners; the label part $({\bf j},J_c)$ is the spin-network label (650 values), the $M$ part has 625 $=5^4$ patterns of $\kappa_c=J_c-M_c$. *Core* (our label) = the pinned 812-CX spin-network step circuit of M13. *Wrap* (our label) = a circuit post · core · pre. *Layered bound* (our label) = the M16 certificate $2\,{\rm err}(T)+{\rm err}(C)$. *Composition verdict* (our label) = the new certificate of §4. *Direct check* = simulation of the whole circuit on every code.

## 2. Sources
| source | what was used | read |
|---|---|---|
| D. Bacon, I. Chuang, A. Harrow, *The Quantum Schur Transform: I. Efficient Qudit Circuits*, arXiv:quant-ph/0601001; short version Phys. Rev. Lett. 97, 170502 (2006), arXiv:quant-ph/0407082 | The CG transform as a cascade of rotations controlled by the irrep labels (Sec. IV A, Sec. V B); its cost is polynomial in the dimension and $\log(1/\epsilon)$. Context for "is there a cheaper known construction of the corner CG transform": the paper gives the general scheme, not a gate-level circuit for $j\le1$. | opened in the planner run of note 405; sections as cited there |
| W. Kirby, F. Strauch, *A practical quantum algorithm for the Schur transform*, Quantum Inf. Comput. 18, 721 (2018), arXiv:1709.07119 | Abstract only: a Schur transform on $n$ qubits decomposed into $O(n^4\log(n/\epsilon))$ Clifford+T gates through CG transforms. Used only as evidence that the literature treats the CG transform as approximate in Clifford+T; nothing in the plan rests on details. | abstract |
| B. Giles, P. Selinger, *Exact synthesis of multiqubit Clifford+T circuits*, Phys. Rev. A 87, 032332 (2013), arXiv:1212.0506 | Main theorem: exactly Clifford+T iff all entries lie in $\mathbb Z[1/\sqrt2,i]$. The corner transform contains $\sqrt{2/3}$, so the 8 constant rotations of $T$ cannot be removed exactly; they are synthesised at $\varepsilon=10^{-6}$ like every other rotation, and the ranking key counts them. | abstract and theorem statement (note 405) |
| D. Maslov, *Advantages of using relative-phase Toffoli gates…*, Phys. Rev. A 93, 022311 (2016), arXiv:1508.03273 | Relative-phase Toffoli (`rccx`, 3 CX, 4 T) inside compute/uncompute pairs: already used 100+ times in $T$; candidate source of savings for the proposers. | in METHODS since M12 |
| X. Gu, B. Kemeny, S. Yelin, M. Lukin, arXiv:2610.22367 | The loop itself (programs, evaluator, archive, rounds), unchanged from METHODS §9, §12, §14.10. | earlier planner runs |
| T. Byrnes, Y. Yamamoto, Phys. Rev. A 73, 022328 (2006), arXiv:quant-ph/0510027 | The register $\lvert j,m_L,m_R\rangle$ (unchanged from note 405). | note 405 |
| Schur test (bound of a matrix 2-norm by its maximal absolute row and column sums) | Textbook inequality; proved in two lines in §4.2, so no reference is needed for its correctness. I did not verify a section number in a specific textbook and therefore cite none. | — |

Not found in the literature searched: a compressed gate-level circuit for the $j_{\max}=1$ corner CG transform in a thermometer code; the "composition verdict" of §4 and the freedom rule of §5 are this project's own constructions and are locked by exhaustive tests (`tests/acceptance/m17/`).

## 3. The starting point, measured
Script `scratch/planner/j1/m17/p1_wrap_core.py` (command `PYTHONPATH=src tools/run-capped python scratch/planner/j1/m17/p1_wrap_core.py`), the pinned core `r07-F3-valueflags-007` between the M16 basis change $T$ and its inverse (`kslink_circuits.wrap_core`):

| circuit | CX | rotations | $T_{\rm fixed}$ | $T(10^{-6})$ nominal | qubits | certified error |
|---|---|---|---|---|---|---|
| M16 general KS-link step (`results/j1/kslink/step.json`) | 52 518 | 175 | 68 472 | $\bar T=79\,448.4\pm15.1$ | 57 | $3.06\times10^{-11}$ (layered) |
| pinned core (spin-network register) | 812 | 321 | 418 | $\bar T=20\,572.1\pm17.2$ | 34 | $4.3\times10^{-13}$ |
| **seed: $T^\dagger$ · core · $T$** | **2 756** $=812+2\cdot972$ | 337 $=321+16$ | 2 730 $=418+2\cdot1156$ | 23 912; $\bar T=23\,844.1\pm17.2$ | 46 $=24+4+18$ | $1.02\times10^{-11}$ (layered), $4.61\times10^{-12}$ (composition), $8.6\times10^{-12}$ (direct, §3.1) |

So the seed alone is $1-2756/52\,518=94.75\,\%$ below the general circuit in CX, and 1 944 of its 2 756 CX (70.5 %) and 2 312 of its 2 730 fixed T gates are the basis change: in contrast to M15 (LSH: 504 of 1 316 CX), **the part that is specific to this encoding is the larger part**.

### 3.1 Three ways to certify a KS-link wrap
| | layered bound (M16) | composition verdict (new, §4) | direct check |
|---|---|---|---|
| what is simulated | $T$ alone on 38 416 codes vs the exact table $T_{\rm ref}$; core on 650 codes | pre on 38 416 codes; core on 650 codes (once per task); post on the basis states the ideal core can reach (38 416 for the seed) | the whole circuit on 38 416 codes |
| assumption on the candidate | pre is exactly $T_{\rm ref}$ (fixed frame, fixed wires) **and** post is its gate-for-gate inverse | exactly one contiguous core block touching all 16 core data wires; nothing else | none |
| seed: certified `total_error` | $1.02\times10^{-11}$ ($=2\times4.90\times10^{-12}+4.3\times10^{-13}$) | $4.61\times10^{-12}$ (block $5.75\times10^{-13}$, core $4.33\times10^{-13}$, pruning $1.79\times10^{-12}+1.82\times10^{-12}$, leaks 0) | $8.6\times10^{-12}$ (Schur bound $7.1\times10^{-13}$ + pruning $7.9\times10^{-12}$; measured 2-norm $1.1\times10^{-13}$, leak 0) |
| cost per verdict | 10–20 s + core 8–20 s | 13 s at machine load 4, 40 s at load 17; peak RSS 1.4–1.5 GiB; + core verdict 8–20 s once per task and angle pair | 1 847 core-seconds (0.51 core-h) in chunks of 32 codes; chunks of 256 exceed the $5\times10^6$-amplitude cap; peak RSS 1.07 GiB |
| accepts a relaxed wrap (§5)? | no | yes | yes |

Commands: `p2_compose_seed.py` (composition), `p5_direct_seed.py 0 19200` and `19200 38416` + `p6_assemble.py` (direct; `scratch/planner/j1/m17/p6.json`). The direct run agrees with the composition verdict within both bounds (measured operator distance $1.1\times10^{-13}$ against a certified $4.61\times10^{-12}$), with no code shared in the comparison except the simulator and the target table.

**Conclusion.** The layered bound is too strict for a loop (it rejects every relaxed candidate of §5). The direct check costs 50 to 140 times a composition verdict (1 847 s against 13–40 s), so it cannot judge every candidate (a full evaluation is three verdicts; a round has dozens of candidates) — but at half a core-hour it is cheap enough to be run **once on the headline** at the gate, and, unlike in M16 (pruning bound $1.84\times10^{-10}$), its pruning bound stays below $10^{-10}$, so it is a second certificate there. The composition verdict is the loop's evaluator.

## 4. The composition verdict (own derivation)
### 4.1 Statement
Let the candidate be $U=W_{\rm post}\,C\,W_{\rm pre}$ on $d[24]$ + ancillas, where $C$ is one contiguous block that is gate for gate the core on 16 wires $w_0..w_{15}$ plus its own ancillas. Let $P$ project on (a valid KS code on $d$) ⊗ (all ancillas $|0\rangle$), ${\rm Tgt}=T_{\rm ref}^{\mathsf T}(V\otimes1_M)T_{\rm ref}$ the target ($V$ the $650\times650$ label target of M12), and $\Pi$ the projector on (a valid spin-network code on the 16 core wires) ⊗ (core ancillas $|0\rangle$) ⊗ (anything on the other wires, the "rest"). On $\Pi$ the ideal core acts as $V\otimes1_{\rm rest}$. Compute
1. $A$ = simulated $W_{\rm pre}$ on the 38 416 codes; $\text{leak}_{\rm pre}=\|(1-\Pi)A\|_F$;
2. ${\rm Mid}=(V\otimes1_{\rm rest})\,\Pi A$ (sparse matrix product, exact up to rounding);
3. $B$ = simulated $W_{\rm post}$ on the distinct basis states of Mid (run **forward**; post need not be an inverse of pre);
4. $M=B\,{\rm Mid}$; $E=PM-e^{i\varphi}{\rm Tgt}$ with $e^{i\varphi}$ from the overlap ${\rm tr}({\rm Tgt}^\dagger PM)$; $\text{leak}_{\rm post}=\|(1-P)M\|_F$;
5. $\varepsilon_c$ = `total_error` of the `evaluate_j1` verdict of the core on the 650 codes (METHODS §14.6).

Then, with $d_{\rm pre},d_{\rm post}$ the simulator's pruning bounds,
$$\|UP-e^{i\varphi'}\,{\rm Tgt}\|_2\ \le\ \underbrace{\min\!\big(\|E\|_F,\ \sqrt{\|E\|_1\|E\|_\infty}\big)}_{\rm block}+\text{leak}_{\rm pre}+\text{leak}_{\rm post}+\varepsilon_c+d_{\rm pre}+d_{\rm post}\ =:\ \texttt{total\_error},$$
with $e^{i\varphi'}=e^{i\varphi}e^{i\varphi_c}$ ($\varphi_c$ the core's fitted phase). Proof sketch: $UP=W_{\rm post}CW_{\rm pre}P$; replace the true $W_{\rm pre}P$ by $A$ (error $\le d_{\rm pre}$), $A$ by $\Pi A$ (error $\le\text{leak}_{\rm pre}$, and $\|W_{\rm post}C\|=1$), $C\Pi$ by $e^{i\varphi_c}(V\otimes1)\Pi$ (error $\le\varepsilon_c$ since $\|\Pi A\|\le1$ and the core never touches the rest wires, so its error operator is $E_c\otimes1_{\rm rest}$ with the same norm), $W_{\rm post}$ on the range of Mid by $B$ (error $\le d_{\rm post}$), split $M=PM+(1-P)M$, and bound each 2-norm by the Frobenius norm or the Schur test. Every step uses only the triangle inequality and unitarity.

### 4.2 The Schur test
For any matrix $A$: $\|A\|_2^2=\rho(A^\dagger A)\le\|A^\dagger A\|_1\le\|A^\dagger\|_1\|A\|_1=\|A\|_\infty\|A\|_1$ (the spectral radius is below every induced norm; the induced 1-norm is submultiplicative; $\|A^\dagger\|_1=\|A\|_\infty$). Here $\|\cdot\|_1$ is the largest absolute column sum and $\|\cdot\|_\infty$ the largest absolute row sum, both exact and $O({\rm nnz})$ for a sparse matrix. Measured on the seed ($E$ of 38 416², about $8.4\times10^5$ non-zeros): Frobenius $1.53\times10^{-11}$, Schur $5.75\times10^{-13}$, largest singular value (ARPACK `svds`, an estimate, not a bound) $8.6\times10^{-14}$. The Schur test is what makes the certificate tight; the Frobenius norm alone would spend 15 % of the budget on rounding noise spread over $10^6$ entries.

### 4.3 What it does and does not assume
No assumption on what pre and post are. Required: exactly one core block (zero → the direct method on the whole circuit; two or more → refused), the block must touch all 16 core data wires (otherwise the wire map is undefined → direct method; this is the case for the electric layer alone), the target must conserve the corner spins (else $V\otimes1_M$ is undefined: audit 315 N3; ValueError). Resource guard: at most $8\times38\,416$ basis states between core and post; chunks of 4 096 inputs, halved on a cap overflow down to 64.

## 5. What a KS-link wrap must satisfy (own derivation, by Schur's lemma) and the measurements
Write the pre-circuit as an isometry from the code space to (frame on the 16 core wires) ⊗ (rest). $U=$ Tgt holds for pre $=(1\otimes G)\,T_{\rm ref}$ and post $=$ pre$^\dagger$, with $G$ **any** isometry of the $M$ space into the rest wires that may depend on the corner spins $J_c$ — because the core acts as $V\otimes1$ and $V$ commutes with everything that depends on $J_c$ only. It fails when $G$, a phase, or garbage depends on a link spin $j_\ell$ (the core changes link spins), or when an $M$-dependent phase is not undone by post. This is a larger freedom than in M15 (there: garbage and phase functions of $J$; here in addition an arbitrary recoding of the whole 625-dimensional $M$ space per $J$ sector).

Measured (script `p4_variants.py`, pinned core, nominal pair, composition verdict; valid means `total_error` $\le10^{-10}$):

| variant (one change to the reference wrap) | `total_error` | verdict |
|---|---|---|
| reference | $4.6\times10^{-12}$ | valid |
| copy of a corner bit kept on a spare wire during the core | $4.6\times10^{-12}$ | valid |
| phase $S$ on a corner wire, undone after the core | $4.6\times10^{-12}$ | valid |
| $\kappa$ register recoded by a gate controlled on a corner bit | $4.6\times10^{-12}$ | valid |
| copy of a **link** bit kept during the core | 41 | invalid |
| phase $S$ on a link wire, undone after the core | 9.3 | invalid |
| $\kappa$ register recoded by a gate controlled on a link bit | 28.6 | invalid |
| $Z$ on a $\kappa$ wire, not undone | 12 | invalid |
| two core wires exchanged | 114 | invalid |
| no inverse basis change | 188 | invalid |

(The invalid numbers are Frobenius-type bounds of an $O(1)$ operator error over 38 416 columns, hence larger than 2.) A dirty core ancilla empties the set of valid mid states; the evaluator must report it through $\text{leak}_{\rm pre}$ rather than crash (the first prototype crashed; locked as M17-V3[DIRTY_CORE_ANCILLA]).

## 6. Wrap loop, native loop, or both
- **Native loop (b), rejected.** A native candidate is a KS-link circuit that does not contain the core. It can only be judged by the direct method: 0.51 core-h per verdict for a circuit of the seed's size (three verdicts per full evaluation), against a per-verdict budget of 300 s. More fundamentally, the magnetic part of the step is the same $650\times650$ operator in every encoding; a native circuit would have to re-derive the 812-CX result of the eight M13 rounds inside a register where every state branches into up to 81 frame states. The M15 loop found no native piece either (its family F3 produced ancilla/depth trades).
- **Wrap loop (a), chosen**, with the composition verdict, which makes the *relaxed* wraps of §5 legal candidates — the freedom the proposers need, since 70 % of the seed is the wrap.
- **Both (c)** is kept only in the weak sense that the evaluator falls back to the direct method when a program does not call the core; this covers small native circuits (the electric layer: 8 phase gates, 0 CX, exact on all codes in seconds) and costs nothing to keep. A native *step* candidate would hit the 300 s budget and be reported as `eval_budget`.

## 7. Gauss-law criterion (audit 315 N1)
M16 reported `gauss_residual` as a duplicate of the basis-change error. Here the criterion is certified: a KS code state is not gauge invariant by itself, so the meaningful statement is "the circuit maps the Gauss-law-satisfying subspace into itself", and $\|G^a_c\,U\psi\|\le\|G^a_c\|\,\|(U-{\rm Tgt})\psi\|$ for $\psi$ with $G^a_c\psi=0$ because Tgt commutes with $G^a_c$ (it is $T^{\mathsf T}(V\otimes1_M)T$ and $G^a_c$ acts on the $M$ space within a fixed $J_c$). With four ends of spin $\le1$ at a corner, $\|G^a_c\|\le4$. Hence `gauss_residual` := $4\times$`total_error` $\le10^{-10}$, i.e. effectively `total_error` $\le2.5\times10^{-11}$; the seed has a factor 5 of margin ($4\times4.61\times10^{-12}=1.8\times10^{-11}$).

## 8. Ranking key and the constant angle
Robust key $(\mathrm{CX},\sum T,\rho,\sum\mathrm{depth}_{CT},\mathrm{qubits})$ over the 20 locked angle pairs, as M13/M15. $\rho=0$ in those loops means "every gate angle is linear in $(\alpha,\beta)$". The CG rotation is a constant ($\cos(\phi/2)=\sqrt{2/3}$), so the existing test fails every KS-link circuit. New rule (decision Q3 of `prompts/503`): $\rho=0$ iff every gate parameter is linear **or** constant (residual $\le10^{-9}$, spread $\le10^{-12}$); a parameter with a linear part and an offset still gives $\rho=1$. The constants cost T gates at every angle pair, so $\sum T$ already charges for them.

## 9. Full-evaluation cost, measured with the prototype evaluator
`scratch/planner/j1/shim17/smoke.py` (seed program, real pinned core, mode `full`): valid, wall 149.7 s at machine load 13; three verdicts $4.61/4.24/4.72\times10^{-12}$ (certified Gauss bound $1.7$–$1.9\times10^{-11}$), 25–27 s each including the core verdict (about 13 s); metrics CX 2 756, $T_{\rm fixed}$ 2 730, 337 rotations, $T(10^{-6})=23\,912$, depth 4 023, 46 qubits, one core call.

## 10. Prototype root: the gate checks run on the seed
`scratch/planner/j1/shim17/fake_root.py scratch/planner/j1/m17/fake` (a copy of the M13 archive, the pin made by the prototype, the seed round, the robust record, the result record and the direct-check record assembled from the part files of §3.1), then the five check functions of `tests/acceptance/m17/test_j1_kswrap_gate.py`: all pass. Numbers: pin `r07-F3-valueflags-007`; seed full evaluation 96 s; robust key $(2756,\ 476\,882,\ 0,\ 1\,126\,702,\ 46)$ in 82 s, $\bar T=23\,844.1\pm17.2$, angle rule "linear or constant" true with 16 constants (the linear-only rule of the other loops fails at gate parameter 0); reductions against the general circuit 94.75 % (CX) and 69.99 % ($\bar T$); G2 (live re-evaluation) 64 s; G3 (second engine, 12 seeded codes against the `expm_multiply` reference) $1.5\times10^{-13}$ in 10 s; G5 passes with the numbers of §3.1; peak RSS of the whole script 1.48 GiB. The 3 272 T above the core are 2 312 fixed gates and 960 for the 16 constant rotations (60 each).

Further numbers for the tolerance table of the plan (`p7_measure.py`, `p8_measure.py`): reference wrap of class 0000: `total_error` $4.14\times10^{-12}$ (block $2.9\times10^{-13}$); a phase $p(10^{-6})$ after it: block $2.07\times10^{-6}$ (Schur), Frobenius $5.0\times10^{-5}$, $\sqrt{\|{\rm Tgt}\|_1\|{\rm Tgt}\|_\infty}=4.10$; a Hadamard on a $\kappa$ wire before the core, undone after: valid, 46 648 basis states between core and post (750 rest patterns); dirty core ancilla: $\text{leak}_{\rm pre}=196$ ($=\sqrt{38\,416}$, every input); class 1111 on 48 seeded codes against the independent reference: error $1.15\times10^{-12}$, leak $1.55\times10^{-12}$, certified $8.46\times10^{-12}$; composition against direct on class 0000: totals $4.14\times10^{-12}$ / $6.09\times10^{-12}$, phases equal to $1.3\times10^{-16}$, 35 s / 88 s.

## 11. Open points
- Whether the loop finds much is unknown: the M16 basis change (243 CX per corner) was written by hand with relative-phase Toffolis already; the relaxed frame of §5 is the new lever.
- The stop budget (4 rounds / 2 without gain / 10 sessions) follows M15 as instructed; an extension is listed as a decision for Digonto in the plan.
