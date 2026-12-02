# 405 — Research note: KS link basis general circuit (M16) and LSH compression (M15) at $j_{\max}=1$

- Date: 2026-12-02. Git commit: `d2d413f`. Author: planner.
- Plans written from this note: `prompts/503-jmax1-m16-kslink-general.md`, `prompts/504-jmax1-m15-lsh-compression.md`. Plan in force before: `prompts/500` (roadmap §3.6, §8), `prompts/501` (M13), `prompts/502` (M14).
- Related: `reports/research/403`, `reports/research/404`, `reports/audits/312-m12-jmax1.md` (notes N1, N7), `docs/METHODS.md` §14.12–14.13.
- All numbers below were produced in the `coding` env through `tools/run-capped` / `tools/pytest-safe` with the planner prototypes under `scratch/planner/j1/kslink/`, `scratch/planner/j1/shim16/`, `scratch/planner/j1/shim15/` (gitignored). No production file was edited.

## 1. What was asked
(a) How to build and verify the one-step circuit of the Kogut–Susskind (KS) link basis at $j_{\max}=1$ — the encoding that stores every link as $|j,m_L,m_R\rangle$ — including the register choice and the Clebsch–Gordan (CG) change of basis; (b) how to run the compression of the LSH encoding at $j_{\max}=1$ when the spin-network core is already being compressed by M13.

Jargon, once: *CG transform* = the unitary that takes a product of two angular-momentum states $|j_1\mu_1\rangle|j_2\mu_2\rangle$ to the coupled states $|(j_1j_2)JM\rangle$; *frame* (our label) = the basis $|{\bf j};J_c,M_c\rangle$ of the four inner links reached after a CG transform at each corner; *wrap* (our label) = a circuit of the form post · core · pre, with the core a fixed spin-network circuit; *outer-blind* (our label) = a circuit that touches no outer qubit.

## 2. Sources (each opened and read at the place cited)
| source | what was used |
|---|---|
| T. Byrnes, Y. Yamamoto, *Simulating lattice gauge theories on a quantum computer*, Phys. Rev. A 73, 022328 (2006), arXiv:quant-ph/0510027 | SU(2) section: one link = three registers $|j,m_L,m_R\rangle_{\rm reg}$ with a cutoff $j\le j_{\max}$ and both $m$ registers in $\{-j_{\max},\dots,j_{\max}\}$ (paragraph after Table I); link operator through CG coefficients $\langle J,M|j,n;\tfrac12,m\rangle$ (Eq. (33)); $E^2|j,m_L,m_R\rangle=j(j+1)|j,m_L,m_R\rangle$ (Eq. (46)). This is the register this project calls the KS link basis. |
| D. Bacon, I. Chuang, A. Harrow, *The Quantum Schur Transform: I. Efficient Qudit Circuits*, arXiv:quant-ph/0601001 (short version: Phys. Rev. Lett. 97, 170502, arXiv:quant-ph/0407082) | Definition of the CG transform as the unitary between the two sides of the CG series (Sec. IV A, Eqs. (30)–(31), Fig. 2); its construction as rotations whose coefficients are controlled by the irrep labels (Sec. V B, Fig. 5); cost $\mathrm{poly}(d,\log n,\log1/\epsilon)$. Our corner circuit is this construction written out by hand for SU(2) with $j\le1$. |
| B. Giles, P. Selinger, *Exact synthesis of multiqubit Clifford+T circuits*, Phys. Rev. A 87, 032332 (2013), arXiv:1212.0506 | Abstract/main theorem: a unitary is exactly a Clifford+T circuit (with ancillas) iff its entries lie in $\mathbb Z[1/\sqrt2,i]$. Used for the statement that the CG rotation with $\cos=\sqrt{2/3}$ has no exact Clifford+T form. |
| SymPy documentation, `sympy.physics.wigner.clebsch_gordan`, https://docs.sympy.org/latest/modules/physics/wigner.html | $\langle j_1m_1j_2m_2|j_3m_3\rangle=(-1)^{j_1-j_2+m_3}\sqrt{2j_3+1}\,\big(\begin{smallmatrix}j_1&j_2&j_3\\m_1&m_2&-m_3\end{smallmatrix}\big)$, reference Edmonds, *Angular Momentum in Quantum Mechanics* (1957). The page does not use the words "Condon–Shortley"; the two defining properties of that convention were therefore checked numerically (§3.1). |
| N. Klco, J. Stryker, M. Savage, Phys. Rev. D 101, 074512 (2020), arXiv:1908.06935; E. Zohar, M. Burrello, Phys. Rev. D 91, 054506 (2015), arXiv:1409.3085 | Abstracts only (context: angular-momentum registers per link; representation basis and its truncation). Nothing in the plans rests on details of these two papers. |
| Already in `docs/METHODS.md` (opened in earlier planner runs): arXiv:2506.10945 (class-ordered magnetic layer), arXiv:1508.03273 (relative-phase Toffoli), arXiv:1403.2975 (gridsynth), arXiv:2610.22367 (Gu et al., the loop) | unchanged use |

Not found in the literature searched: a published circuit for the $j_{\max}=1$ corner CG transform in a thermometer code, and the "garbage on conserved quantities" rule of §4.3; both are this project's own constructions and are verified exhaustively by the locked tests.

## 3. M16 — KS link basis

### 3.1 Phase convention that removes the sign matrix (script `scratch/planner/j1/kslink/proto_cg.py`)
Each link end gets a standard basis for its own Gauss generator: an end where the link ends (`R`, generator $+J_a$): $|j,\mu\rangle=|j,m_R=\mu\rangle$; an end where the link starts (`L`, generator $-J_a^{\mathsf T}$): $|j,\mu\rangle=(-1)^{j+\mu}|j,m_L=-\mu\rangle$. Corner $c$ couples its two inner ends in loop order $(p(c),n(c))$ with the SymPy coefficients. Measured: the orthogonal $38\,416\times38\,416$ matrix $T_{\rm ref}$ so defined satisfies $T_{\rm ref}WT_{\rm ref}^{\mathsf T}=\mathcal P\otimes1_M$ **entry by entry** with $K=-(\mathcal P+\mathcal P^{\mathsf T})$ the production label operator: max difference $2.7\times10^{-15}$, no sign matrix, spread over $M$ $5.6\times10^{-16}$; $T_{\rm ref}$ has 344 047 non-zeros (at most 81 per column), orthogonality $2\times10^{-15}$. A GF(2) solve confirmed that no corner-local sign is needed. The convention is Condon–Shortley: $\langle j_1j_1,j_2\,J{-}j_1|JJ\rangle>0$ for all 14 triples, and the raising operator has positive matrix elements $\sqrt{J(J+1)-M(M+1)}$ in the frame (locked as M16-X4). This closes audit note N7 (M12 fixed $K$ only up to a diagonal sign matrix).

### 3.2 Register: three two-qubit fields per link (decision) vs a compact 4-qubit link code
| | fields $(2j,k_L,k_R)$, thermometer | compact code (14 states in 4 qubits) |
|---|---|---|
| data + outer qubits | 24 + 32 | 16 + 32 (inner links only compact) |
| CG transform acts on | the two $m$ fields of a corner directly | needs unpack → transform → repack per link: 8 more qubits during the gate |
| peak qubits of the step | 24 + 4 + 29 = 57 | 16 + 8 + 4 + 29 = 57 |
| extra gates | none | two reversible codecs per link and per step |
| prototype | built, verified | not built (no number claimed) |
The compact code saves 8 idle qubits and no qubit during the gate, and costs gates; it is the register of Byrnes–Yamamoto that is built (three registers per link). Recommended: fields. The compact code can be reported later as a derived option (plan 503 §9, Q2).

The code of $M$ must depend on $(J,M)$ only — the plaquette changes $j_p,j_n$ at fixed $(J,M)$ — which rules out "leave $m$ in place". Chosen: $\kappa_c=J_c-M_c\in\{0..4\}$ in binary on 3 wires; $\lfloor J_c\rfloor$ in the thermometer code (so the $j$ fields and the corner pair are exactly the M12 spin-network register). A corner then needs $2+3=5$ qubits and has 4: one extra "frame qubit" per corner.

### 3.3 Corner circuit (prototype `scratch/planner/j1/shim16/proto/kslink_circuits.py::corner_ops`)
Four stages: adder ($n=k_p+k_n$), slot index, rotations, frame code. All blocks at fixed $(j_p,j_n,n)$ are $1\times1$, $2\times2$ or one $3\times3$; the only non-Clifford angles are the Hadamard ($\tfrac12\otimes\tfrac12$, $1\otimes1$) and one angle $\varphi$ with $\cos(\varphi/2)=\sqrt{2/3}$ ($\tfrac12\otimes1$, $1\otimes1$). Measured: per corner 243 CX, 2 rotations by $\pm\varphi/2$, 289 fixed T, 13 scratch qubits, exhaustive check on its 36 input codes. Whole $T$: 972 CX, 8 rotations, 1 156 fixed T, $T(10^{-6})=1\,636$, 41 qubits. $\sqrt{2/3}\notin\mathbb Z[1/\sqrt2,i]$ (its square $2/3$ is rational but not dyadic, and the rationals in that ring are the dyadic ones), so by Giles–Selinger this rotation is not exactly Clifford+T: these 16 rotations per step are synthesised at every $\varepsilon$ and are constants (not linear in $\alpha,\beta$).

### 3.4 Verification — measured feasibility
| check | inputs | time, memory | result |
|---|---|---|---|
| $T$ against $T_{\rm ref}$ (`check_T.py`) | all 38 416 | 7.3 s, 0.27 GB | Frobenius $7.7\times10^{-12}$ over all columns, max per column $<10^{-12}$, leak 0 |
| evaluator bound on $\|(T-T_{\rm ref})P\|_2$ (sector-wise Frobenius + dropped) | all 38 416 | 10 s | $4.9\times10^{-12}$ |
| layered verdict of the step ($2\,\mathrm{err}(T)+\mathrm{err}(C)$) | 38 416 (via 650) | 16–26 s | $3.06\times10^{-11}$ (basis $4.9\times10^{-12}$, core $2.08\times10^{-11}$) |
| direct simulation of the whole step vs `expm_multiply` in the electric basis (`check_e2e.py`) | 48 seeded | 9 s + 12.5 s, 0.51 GB | $1.5\times10^{-11}$; wrong sign of $\beta$: 1.0–3.0 |
| direct simulation of the whole step, large chunks (`check_full_cost.py`) | 512 / 2 048 | 38 s / 240–350 s, 0.29 GB | simulator dropped-weight bound $2.0\times10^{-11}$ / $4.5\times10^{-11}$ per chunk |
Consequence for plan 500 do-not-retry item 7 ("whole-circuit run on 38 416 inputs is not feasible"): it was an estimate and is **corrected by measurement** — the run is feasible in time (about 19 chunks × 300 s ≈ 1.6 core-hours, 0.3 GB), but it is not a certificate at $10^{-10}$: the pruning bounds of the chunks add in quadrature to about $\sqrt{19}\times4.5\times10^{-11}\approx2\times10^{-10}$. The layered verdict stays the certificate; the full direct run is offered as an optional cross-check (plan 503 step 16.10).

Step counts of the prototype: 52 518 CX (= 50 574 + 2·972), 175 rotations (159 + 16), 68 472 fixed T, $T(10^{-6})=79\,548$, $\bar T=79\,448\pm15$, depth 91 109, 57 qubits (89 with the outer register).

## 4. M15 — LSH compression

### 4.1 What is LSH-specific
The LSH general step is transcoder · spin-network step · inverse transcoder (M14). With the M13 archive as of today (round 2) the best outer-blind entry `r02-F2-expreg-002` has 1 028 CX; wrapped by the M14 transcoder (252 CX each way) the LSH step is **1 532 CX**, $T(10^{-6})=21\,936$, 37 qubits, `total_error` $6.4\times10^{-13}$ (alternate pairs $\le8.4\times10^{-13}$), robust key $(1532,\ 437\,594,\ 0,\ 1\,060\,412,\ 37)$ — measured with the prototype (`scratch/planner/j1/shim15/fake_root.py`). The transcoders are 33 % of the CX count and 2.4 % of the T count. At $j_{\max}=\tfrac12$ the same question gave 71 → 68 CX in five rounds (Report 8). Honest expectation: LSH compression = M13 headline + cheaper wrap.

### 4.2 Where the loop lives — two candidates
| | join the M13 registry (`j1/compress`) | own package `su2plaq/j1/wrap` (recommended) |
|---|---|---|
| edits to files hashed by M13 | `registry.py`, `builder.py` (no outer register), probably `evaluate.py` (import list) | none, ever |
| consequence | M13 hash changes → replay of the whole M13 archive and robust cache after its gate | M13 archive untouched |
| seed "wrapped M13 headline" | a generated program that must contain the 600-line core program text | 30 lines: transcoder, `b.core(wires)`, inverse |
| can start before the M13 gate | no | machinery yes (stand-in core); loop after the gate |
| reuse for M17 (KS link = basis change · core · inverse) | another hashed edit + replay | second table entry |
| new code | about 200 lines + replay tooling | about 800 lines, mostly adapted copies |

### 4.3 What a wrap program may do (own derivation, locked as M15-E2)
Every class factor conserves the corner spins $J_c$. Hence a pre-circuit need not be an exact transcoder: it may leave any function of $(J_0..J_3)$ on spare wires (or as a phase) while the core runs; a function of a link spin may not stay. Measured with the stand-in core: copy of a corner bit kept during the core — valid ($<10^{-10}$); copy of a link bit — invalid (error $>10^{-3}$). Therefore candidates are judged as whole steps (M12 evaluator, 650 codes, method `inner_span`), never as "a correct transcoder".

### 4.4 Costs measured
Full evaluation (3 angle pairs + T counts) of the wrapped round-2 core: 25–30 s, 0.42 GB. Second engine (`tests/acceptance/m13/_engine.py`) on 12 seeded codes: total $7.6\times10^{-14}$.

## 5. Locked tests — status (commit `d2d413f`)
- `pytest --collect-only -q tests/acceptance`: 605 tests, clean. New: 55 in `m16/`, 23 in `m15/` (7 of the 78 marked slow).
- Without production code: 4 pass (M16-X1..X4, reference locks on existing code), 67 fail with `PENDING`, 7 fail with "missing <results or pin file>" (M16-R1 ×3, M15-G1..G4).
- With the prototypes: m16 — 52 pass, R1 ×3 red for the missing files (their logic passes on prototype files in a scratch root); single process incl. slow: 658 s, peak RSS 865 MB. m15 machinery — 19/19 pass (43 s at `-n 4`); gate checks G1–G4 pass on a prototype root (the git-tag assertion of G1 excluded: tag `milestone-13` does not exist yet).

## 6. Open points handed to the plans
1. Register choice (fields vs compact) — Q2 of plan 503.
2. The 16 fixed-angle rotations are constants: the M13 robust-key flag "angle-linear" would be false for any KS-link circuit by its present definition; M17 must define the flag as "linear or constant" for this encoding (plan 503 §9, Q3).
3. Where the LSH loop lives — Q1 of plan 504.
4. If the final M13 headline reads outer qubits it cannot be wrapped; the plan pins the best outer-blind entry and says so in the result (plan 504 §3.2).
