# 404 — Research note: compression loop for the $j_{\max}=1$ spin-network step (M13) and the LSH encoding at $j_{\max}=1$ (M14)

- Date: 2026-12-02. Planner (Fable).
- Git commit: `26d3dc2` (branch `merge-desktop-tracks`; prototypes for the LSH model were first run at `837ceae`, the M12 code they import is unchanged since).
- Prompts in force: `prompts/500-jmax1-plan.md`; this note supports the new `prompts/501-jmax1-m13-spinnet-compression.md` and `prompts/502-jmax1-m14-lsh-general.md`.
- Related reports: `reports/research/403-jmax1-definitions-feasibility.md` (definitions, G0), `reports/research/400-lsh-model.md` and `401-lsh-m8-compression.md` (LSH at $j_{\max}=\tfrac12$), `reports/research/005` (consolidated registry), `reports/tests/455`, `456` (M12).
- All numbers below were produced by scripts under `scratch/planner/j1/` (git-ignored) in the `coding` environment through `tools/run-capped`, on omnicommander while another project's jobs kept the load at 16–22; timings are therefore upper estimates.

## 1. What was asked

Two plans with locked tests: (1) how to run the compression loop on the $j_{\max}=1$ spin-network step — wiring into the machinery, unit, seeds, briefs, stop and headline rules, budgets; (2) the LSH encoding at $j_{\max}=1$ — register, codec, transcoder, general circuit — verified with the M12 block evaluator. Words used: see the jargon paragraphs of the two plans.

## 2. Sources

No new literature method was needed; the plans combine methods already in `docs/METHODS.md`. Sources and the parts used:

| source | used for | part |
|---|---|---|
| Gu, Kemeny, Yelin, Lukin, arXiv:2610.22367 | the loop (proposers, evaluator, archive with cells, seeds) | Methods, Extended Data Fig. 1 (as METHODS §9) |
| Raychowdhury, Stryker, arXiv:1912.06133 ("Loop, String, and Hadron Dynamics in SU(2) Hamiltonian Lattice Gauge Theories", Phys. Rev. D 101, 114502) | loop numbers, fluxes, Abelian Gauss law, factorised ladder operators; truncation ⇔ occupation cutoff | Sec. III.B, Sec. V and the factorisation table (as METHODS-lsh L1–L4, METHODS §14.8(a)) |
| Davoudi, Raychowdhury, Shaw, arXiv:2009.11802 ("Search for Efficient Formulations for Hamiltonian Simulation of non-Abelian Lattice Gauge Theories") | the cutoff is on the flux, $N_{L/R}\le\Lambda=2J_{\max}$ | Sec. III, Sec. III.D before Eq. (74) (as METHODS §14.8(a)) |
| Jiang, Klco, Di Matteo, arXiv:2506.10945 | the ordered product over adjacent-level terms as the magnetic layer | Sec. II.1, Eq. (7) (as METHODS §14.3) |
| Maslov, arXiv:1508.03273 | relative-phase Toffoli in compute/uncompute pairs | as METHODS §14.5 |
| Welch et al., arXiv:1306.3991 | Walsh walk of G0 | as METHODS §14.5 |
| Ross, Selinger, arXiv:1403.2975; pygridsynth 1.2.0 | T count of a rotation | as METHODS §7 |
| Qiskit 2.5.2 `transpile` (optimization levels 0 and 3, `seed_transpiler`) | level-3 comparison row; per-gate lowering in the second engine | library documentation |

Titles and authors of the two LSH papers were re-checked on arXiv today; the section-level statements were read for research 403 and are quoted in METHODS §14.8(a). The transcoder of §5 and the second simulator of §4.5 are the planner's own constructions (no literature source); their correctness rests on exhaustive tests, not on a citation.

## 3. M13 — design choices compared

### 3.1 Wiring `spinnet_j1` into the machinery

| candidate | correctness / isolation | cost | verdict |
|---|---|---|---|
| A. static entry in `encodings/registry.py` (+ `NOMINAL_ANGLES`) | clean code path, but `registry.py` and `base.py` are in `provenance.EVALUATOR_FILES`: the shared hash changes | replay of all five $j_{\max}=\tfrac12$ archives; still needs a new verdict hook and a `class` kind in the shared spec | rejected |
| B. run-time registration from `su2plaq.j1` | shared hash unchanged | breaks locked m2c R1 (`set(NOMINAL_ANGLES) == set(registry.names())`) and R3 (nothing patched); the stock worker (fresh interpreter) does not see it | rejected |
| C. separate package `su2plaq.j1.compress` with its own registry, spec, builder subclass, oracle, evaluation module and worker; shared pieces imported | shared hash and tables untouched (tested in a fresh interpreter); own code hash over shared + own files | about 500 lines mirroring `compress/evaluate.py` and `compress/round.py`; prototype 1 312 lines with briefs and CLI | **chosen** |

Prototype of C: `scratch/planner/j1/shim2/proto/compress/` (a `sitecustomize` shim appends it to `su2plaq.j1.__path__`, so the locked tests run against it without any file in `src/`). Shared hash before and after: `99663fa6cd25…2b3e37`. Prototype $j_{\max}=1$ hash: `336ee061bae8…` (will differ in production: file contents).

### 3.2 Unit of compression

Whole step (chosen) versus 16 class sub-units versus a hybrid (class programs assembled by a fixed concatenator). The whole step allows sharing and cancellation across class boundaries and needs one line of proposer work; programs are generators, so a proposer still thinks "per class". Per-class archives multiply sessions by 16 and forbid cross-class savings; the hybrid adds an assembler that is itself part of the result. The class factor stays available as a diagnostic target (`--kind class --sigma s`): class 0 has 1 104 CX and evaluates in about 10 s including the worker start-up.

### 3.3 Seeds — measurements

Command: `PYTHONPATH=$PWD/scratch/planner/j1/shim2:$PWD/src tools/run-capped python scratch/planner/j1/m13/{proto_costs,proto_l3,proto_loop}.py`; outputs `proto_costs.json`, `proto_l3.json`, `proto_loop.log`, scratch root `scratch/planner/j1/m13/root1`.

| row | CX | $T_{\rm fixed}$ | $N_{\rm rot}$ | qubits | $T(10^{-6})$ nominal | $\bar T$ (20 pairs) | `total_error` | time of one verdict |
|---|---|---|---|---|---|---|---|---|
| `general` (G0, generative program, 3.3 kB) | 50 574 | 66 160 | 159 | 61 | 76 276 | 76 176.4 | $2.1\times10^{-11}$ | 5–14 s |
| `general+polish` (gate list, 0.34 MB) | 42 698 | 55 680 | 159 | 61 | 65 796 | 65 696.4 | $1.7\times10^{-11}$ | similar |
| `qiskit_l3` (window 32, seed 12345) | 45 310 | 57 702 | 1 289 | 61 | not measured | not measured | $3.57\times10^{-11}$ at (0.37, 0.61), $3.52\times10^{-11}$ at (0.91, 0.23) | **554 s**, **840 s**; peak 1.34 GB |
| planner prototype, prefix-tree ladders (not a loop entry) | 33 870 | 43 888 | 159 | 61 | 54 004 | 53 904.4 | $1.25\times10^{-11}$ | about 4 s |

Polish: 12 120 gates cancelled (28 237 → 16 117 macro gates), no rotation merged. Level 3: same skeleton at both pairs; it lowers CX by 10 % but multiplies the rotations by 8 and the simulation time by about 100, because the transpiler rewrites the compute/uncompute ladders into gate sequences whose intermediate states keep many more amplitudes alive. Consequence: level 3 cannot be judged inside the 300 s budget and is kept as an external comparison row (one verdict under 3600 s), not as an archive entry.

The prefix-tree program (`scratch/planner/j1/m13/programs/F1/001-trie-ladders.py`) keeps G0's frame, flags and Walsh walk and only walks the 12-control minterms of a class as one prefix tree. It shows that the loop has room (−33 % CX against G0, −21 % against the polished seed) and serves as a yardstick; it is not given to proposers.

Costs: `compress.metrics.metrics(measured=True)` on G0 6.5 s (estimate 0.7 s); worker start-up 8–9 s (class tables); full evaluation of the general program 64 s unloaded-ish, 93 s under load; mini-loop (two seeds, robust keys, one round with the prefix-tree program, headline, stop state): 550 s in total, of which the seed round 442 s; peak RSS 0.46 GB parent, 0.43 GB children.

### 3.4 Headline, stop rule

Unchanged from `prompts/008` §6 and METHODS-lsh L14. The tie band $20N_{\rm rot}$ T is supported by the M12 data: standard error of $\bar T$ 15.1 for 159 rotations means a per-rotation, per-pair scatter of $15.1\sqrt{20}/159\approx0.42$ T.

### 3.5 A second engine for the gate test

Problem: every verdict comes from one engine (`sparse_sim`), and at 16 data qubits + about 30 ancillas no statevector simulator applies ($2^{45}$ amplitudes).

| candidate | applies? | independence | cost |
|---|---|---|---|
| Qiskit-Aer statevector on data + ancillas | no (45 qubits) | — | — |
| Aer on a class sub-circuit | only if the program supports `kind="class"` (recommended, not required), and class circuits still carry 29 ancillas | — | — |
| planner-written term simulator inside the locked tests | yes | no shared code; shares only Qiskit's standard-gate definitions through the per-gate level-0 lowering | 22 s and < 0.5 GB for 650 inputs of a 34 000-CX step | 

Chosen: the third (`tests/acceptance/m13/_engine.py`). Validation: against `qiskit.quantum_info.Statevector` on 20 random 8-qubit circuits of 120 gates over the whole Builder gate set, 6 inputs each: max column error $1.1\times10^{-14}$ (`scratch/planner/j1/m13/proto_engine.py`). On G0 (24 inputs): $3.2\times10^{-12}$ against the production target, dropped bound $8\times10^{-15}$, 2.8 s. A first version that lowered the whole circuit at once was killed at the memory cap (exit 137): Qiskit emits the lowered gates in DAG order, the Hadamard pairs of different Toffolis interleave and the number of terms doubles per open pair. Lowering gate by gate in program order fixes it (peak 6 664 terms for 650 inputs).

Independent target for the gate test: $K$ from loop-number arithmetic (§5), class projectors and electric energies from the M12 reference tables; no project import.

Gate checks run on the scratch archive (`scratch/planner/j1/m13/proto_m13_results.py`, log `proto_m13_results.log`): R1 PASS (12 s), G3 PASS without the "loop has stopped" requirement (11 s), G2 PASS (101 s; per angle pair: project simulator error $2.0$–$2.2\times10^{-12}$ + pruning bound $0.9$–$1.1\times10^{-11}$; second engine $2.2$–$2.3\times10^{-12}$ + bound $1.3$–$1.5\times10^{-13}$; 650 inputs), G1 PASS (235 s); peak RSS 0.50 GB.

## 4. M14 — LSH at $j_{\max}=1$

### 4.1 Model (script `scratch/planner/j1/lsh/proto_lsh_model.py`, `proto_lsh_counts.py`)

Output of `proto_lsh_counts.py`: 14 site codes; 650 inner codes; 82 under a uniform cap $\ell\le1$; 47 under flux cap 1; 65 250 physical codes, equal as a set to the label codes; 19 144 outer patterns; virtual-flux histogram $\{0:3,1:4,2:4,3:2,4:1\}$; site $(1,1,0)$ has loops $(2,0,0)$; the 47 half codes are $<4096$ (largest 3510). $\max|K_{\rm LSH}-K_{6j}|=1.8\times10^{-15}$ entry by entry, 752 non-zeros.

### 4.2 General circuit — candidates

| candidate | exactness | cost | verdict |
|---|---|---|---|
| wrapped spin-network G0, $T^\dagger C_{\rm sn}T$ | exact by construction once $T$ is a bijection of the codes | +504 CX (1.0 %) over the spin-network step | **chosen** (the task's definition of "general" for LSH, as at $j_{\max}=\tfrac12$) |
| native class circuits in loop variables | possible | a plaquette move changes two or three loop numbers per site by $\pm1$; the single-bit-flip frame of G0 is lost, the ladders get wider | not built; a compression topic |
| table-lookup transcoder (one multi-controlled gate per code) | exact | 650 × wide ladders ≫ 252 CX | rejected |

### 4.3 Transcoder

Arithmetic form (plan 502 §3.4): two thermometer additions and one floor-of-half per site, then the Abelian Gauss law clears the leftover pair across sites. Measured (`proto_lsh_circuit.py`): all 650 codes mapped with one common phase; 252 CX, 260 fixed T, 0 rotations, 25 qubits (1 ancilla), depth 273.

### 4.4 Circuits and verdicts (`proto_lsh_circuit.py`, `proto_m14_results.py`; evaluator unmodified, method `inner_span`, 650 inputs)

| circuit | verdict | CX | $N_{\rm rot}$ | $T_{\rm fixed}$ | $T(10^{-6})$ | $\bar T$ | qubits | time |
|---|---|---|---|---|---|---|---|---|
| native `UE` | ok, $5.0\times10^{-16}$ | 8 | 28 | 0 | 1 832 | $1760.0\pm6.6$ | 24 | 8 s |
| class 0 | ok, $2.7\times10^{-13}$ | 1 608 | | | | | | |
| class 15 | ok, $4.6\times10^{-12}$ | 17 478 | | | | | | |
| `UB` | ok, $1.35\times10^{-11}$ | 51 078 | 151 | 66 680 | 76 276 | $76\,193.2\pm14.9$ | 53 | |
| `step` | ok, $2.06\times10^{-11}$ (block $3.3\times10^{-12}$, pruning bound $1.7\times10^{-11}$) | 51 078 | 159 | 66 680 | 76 796 | $76\,696.4\pm15.1$ | 53 | 14 s |

Peak RSS 0.45 GB. With the outer register the circuit has 77 qubits and is not simulated.

Evaluator and a 24-bit data register: `_blocks` keys its table by `code >> 16`, but the admissibility masks are computed from the outer spins of the labels, so `inner_span` verdicts are correct for `lsh_j1`; `physical` is not. Checked by rejections: exact exponential, reversed class order, $-\beta$, reversed step, $10^{-6}$ perturbation (error in $(10^{-7},2\times10^{-6})$), dirty ancilla, flipped spare wire, transcoder alone.

## 5. Locked tests — status under the prototype shim

Command: `PYTHONPATH=$PWD/scratch/planner/j1/shim2:$PWD/src tools/pytest-safe -n 6 tests/acceptance/m13 tests/acceptance/m14` (subsets as listed).

| suite | result |
|---|---|
| m14 model + codec (7 tests) | 7 passed, 32 s |
| m14 circuits + metrics (34 tests incl. slow) | 31 passed; 3 `R1` failed only because `results/j1/lsh/*.json` do not exist in the repository; the same `R1` function passes on a scratch root written by `proto_m14_results.py` |
| m13 registry (4) | 4 passed, 19 s |
| m13 evaluate (15 incl. slow `V2`) | 15 passed, 96 s |
| m13 archive (4) | 4 passed, 92 s |
| m13 gate helper `G0` | passed, 22 s (passes without any M13 code) |
| m13 gate checks G1, G2, G3 (no stop requirement), R1 (dirty tree allowed) | PASS on the scratch archive `root1`, see §3.5 |
| m13 archive after adding the lineage rule (`parent_unknown`) | 4 passed |
| m13 seeds (`S5`, `S6`, slow) | 2 passed, 396 s (`S5` 394 s, `S6` 45 s) |
| all non-slow tests of m13 + m14 (59), final run | 56 passed, 3 `M14_R1` failed (missing results files), 226 s at `-n 6`; peak RSS 0.60 GB for the largest worker, 3.0 GB summed over six workers (`scratch/planner/j1/final_fast.log`, `rss_fast2.json`) |

Without the shim (production code absent): 68 of the 71 new tests fail, 65 with `PENDING: cannot import …` and the three `M14_R1` with "missing results file"; 3 pass (`M14_H1`, `M14_K1`, `M13_G0`). `python -m pytest --collect-only -q tests/acceptance`: 527 tests (456 before), no error. `python tools/check_lock.py`: `LOCK OK` (the new files are not yet in the lock).

## 6. Open points handed to the plans

- Level 3 as an external row (plan 501 §4) — a deviation from "three seeds" in the task text, forced by the measured 554–840 s.
- The planner's prefix-tree program: yardstick only, or an extra seed (decision for the user).
- `j1.evaluate._blocks` generalisation to `enc.n_data`: only needed for a future outer-reading LSH circuit; changes the M13 code hash, so timing matters (plan 502 §8).
- No statevector cross-check exists at this size; the second engine of §3.5 replaces it.
