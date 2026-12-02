# 501 — M13: compression loop for the spin-network Trotter step at $j_{\max}=1$

- Date: 2026-12-02. Planner (Fable). Git commit at writing: `26d3dc2` (branch `merge-desktop-tracks`).
- Plan in force for the $j_{\max}=1$ phase: `prompts/500-jmax1-plan.md` (M12), this plan (M13), `prompts/502-jmax1-m14-lsh-general.md` (M14, in parallel).
- Research note: `reports/research/404-jmax1-m13-m14-compression-lsh.md`. Earlier: `reports/research/403-jmax1-definitions-feasibility.md`.
- Methods: `docs/METHODS.md` §9 (loop), §12 (registry, robust key, headline), §14.3–14.7 (target, general circuit, evaluator, metrics), §14.10 (new, this plan); stop rule as `docs/METHODS-lsh.md` L14; templates `prompts/104`, `prompts/401`, `prompts/008` §6.
- Locked tests: `tests/acceptance/m13/` (30 tests, 7 of them slow; 4 of the slow ones are gate tests that are `PENDING` until the loop has run).

Jargon used below, once. *Compression loop* = the procedure of Gu, Kemeny, Yelin, Lukin (arXiv:2610.22367, Methods and Extended Data Fig. 1; METHODS §9): language-model agents (*proposers*) write programs that build a circuit, an evaluator accepts or rejects each one, accepted ones enter an *archive* organised in *cells* (MAP-Elites: one best entry per cell of a coarse cost grid), and later proposers start from archive entries. *Program* = one Python file with `build(spec) -> Builder`. *Seed* = a program put into the archive in round 0 without a proposer. *Archive key* = the cost used inside the archive, $(\mathrm{CX},T_\varepsilon,\mathrm{depth_{CT}},\mathrm{qubits})$ at the nominal angles. *Robust key* = $(\mathrm{CX},\sum_{20}T_\varepsilon,\rho,\sum_{20}\mathrm{depth_{CT}},\mathrm{qubits})$ over 20 fixed random angle pairs, $\rho=0$ if every rotation angle is a linear function of $(\alpha,\beta)$ without constant term (`prompts/008` §6). *Headline* = the valid archive entry with the smallest robust key: the number that is reported. $\bar T$ = $\sum_{20}T_\varepsilon/20$. *Split error* (our label, METHODS §14) = $\|U_B(\beta)-e^{-i\beta H_B}\|_2$, a property of the target (0.675 at $\beta=0.61$), not of any circuit. *Code hash* = sha256 over the source files that can change a verdict or a metric; archive entries carry it and are stale when it changes. *G0* = the M12 general circuit.

## 1. Trigger and state

User decisions of 2026-12-02 (see `prompts/502` §1); in particular Q1 (target = ordered 16-class product, split error beside every count) and Q6 (M13 in parallel with M14). M12 steps 12.0–12.10 are committed: the general step has 50 574 CX, 159 rotations, $T_{\rm fixed}=66\,160$, $T(10^{-6})=76\,276$, 29 ancillas, 61 qubits with the outer register (`results/j1/spinnet/step.json`, commit `484d3c8`).

Goal of M13: run the compression loop on this step and report the headline with its $\bar T$, its three exactness verdicts and the split error, next to the seed rows. No particular CX number is required; the locked tests define what a valid result is.

## 2. How `spinnet_j1` is wired into the compression machinery

### 2.1 Decision: a separate $j_{\max}=1$ package, nothing registered in shared tables

New package `src/su2plaq/j1/compress/` with its own registry, task specification, builder subclass, oracle, evaluation module **and build worker**, and a loop module. It imports the shared machinery and edits none of it.

Why not register `spinnet_j1` in `su2plaq.encodings.registry` (the route of `prompts/008`):

1. `encodings/registry.py` and `encodings/base.py` are in the hashed list `provenance.EVALUATOR_FILES` (21 files). Adding an entry changes the shared code hash and makes **every** $j_{\max}=\tfrac12$ archive stale: all five would have to be replayed. (The coordinator's stated preference; confirmed in the code.)
2. Registering at run time instead (process-local) breaks locked tests: `tests/acceptance/m2c/test_consolidation_registry.py` R1 requires `set(NOMINAL_ANGLES) == set(registry.names())` in the test process and R3 that nothing is patched.
3. The shared build worker `python -m su2plaq.compress.evaluate --worker` is a fresh interpreter that sees only the static table, so a run-time registration would not reach it.
4. The shared `TaskSpec` has no kind `class` and no `sigma`; the shared evaluator calls the dense verdict path, the $j_{\max}=1$ verdict is the block evaluator `j1.evaluate.evaluate_j1` (a $65\,250^2$ matrix is 68 GB).

Cost of the decision: about 500 lines that mirror `compress/evaluate.py` and `compress/round.py` logic (planner prototype: `scratch/planner/j1/shim2/proto/compress/`, 1 312 lines including briefs and CLI). What is **reused by import** (so that definitions cannot drift): `compress.archive` (`Archive`, `Entry`, `entry_from_result`, key, cells), `compress.metrics.metrics`, `compress.builder` (`Builder` base class, `BASIS`, `MACROS`, `parse_program_header`), `compress.evaluate` (`ProgramResult`, `ContractError`, `skeleton`, `_gate_violations`, `_classify`, `_time_limit`, `EvalTimeout`, `_install_audit_guard`, `_cache_blob`, `_read_cache`, `result_to_dict`, `ALLOWED_IMPORTS`, `FORBIDDEN_NAMES`), `compress.provenance` (`code_hash(files=)`, `cache_path`, `ROOT`), `compress.robust` (`ANGLE_SET`, `angle_set_sha256`, `generic_angle_linear`, `angle_offsets`, `robust_constants_sha256`, `_program_file`, `_has_program`, `_angle_set_record`, `_atomic_write_text`), `compress.passes` (`_cancel_and_merge`, `_rebuild`), `compress.baselines` (`_fit_angles`, `_expr`).

Locked consequence (test M13-H1): after importing and using the whole $j_{\max}=1$ machinery in a fresh interpreter, the shared registry names, `NOMINAL_ANGLES`, the spec cache, the evaluator file list, 18 shared function objects and the shared hash are unchanged, and the shared hash equals the value at plan time, `99663fa6…2b3e37`.

### 2.2 The $j_{\max}=1$ code hash

`j1.compress.registry.code_hash("spinnet_j1")` = sha256 over (file name, NUL, bytes, NUL) of

- the existing shared evaluator files, in `EVALUATOR_FILES` order, then
- `exact/spinnet.py`, `j1/exact.py`, `j1/spinnet.py`, `j1/evaluate.py` (target, codec, verdict), then
- `j1/compress/registry.py`, `spec.py`, `builder.py`, `oracle.py`, `evaluate.py`.

Every archive entry carries `evaluator_sha256 = encoding_sha256 =` this hash; every round file carries it and the shared hash. Unhashed (decide no verdict and no archived metric): `j1/compress/loop.py`, `render.py`, `seeds.py`, `j1/spinnet_circuits.py` (the seed is a program file of its own, hashed as a program), `j1/metrics.py`.

Consequence for the parallel M14 work: none of these nine files may be edited while the loop runs (`prompts/502` §3.6 forbids it).

### 2.3 Specification, builder, oracle

- `J1Spec(encoding, kind, alpha, beta, sigma=None, alt_angles, tol_err=1e-10, tol_gauss=1e-10, eps=1e-6, eval_budget_s=300, support_cap=5_000_000, max_qubits=None, cell_k=8, trial_seed=0)`; kinds `step`, `UB`, `UE`, `class` (`sigma` = class index $s=s_b+2s_r+4s_t+8s_l$, only with `class`). Nominal $(\alpha,\beta)=(0.37,0.61)$, alternates $(0.91,0.23)$, $(1.70,1.00)$ (`encodings.base.ALT_ANGLES`). Qubit cap 62 = the sparse simulator's key width (32 register qubits + at most 30 ancillas).
- `Builder(spec)`: subclass of the shared builder with registers `d` (16), `o` (16), named sub-registers `link_lo` = d[0..3], `corner_lo` = d[4..7], `link_hi` = d[8..11], `corner_hi` = d[12..15], ancillas from `alloc`.
- Oracle (importable by programs): `class_order()`, `labels(spec)`, `codes(spec)`, `target(spec)` (read-only $650\times650$), `class_hamiltonian(s)`, `class_pairs(spec, s)` → `[(code_i, code_j, coupling)]`, `electric_energies(spec)`, `column`, `element`, `codec`; CLI `python -m su2plaq.j1.compress.oracle`.

### 2.4 Evaluation of a candidate

Same rules as METHODS §9 with the block evaluator as verdict:

1. static scan (`scan_source`): header contract; imports only numpy, qiskit, the standard maths modules, `su2plaq.j1.compress.oracle`, `su2plaq.j1.compress.builder`; no `open`/`exec`/`eval`/`compile`/`__import__`;
2. build in the worker `python -m su2plaq.j1.compress.evaluate --worker <program> <specs.json> <out.qpy> <meta.json>` (fresh interpreter, audit guard against file and process access, 120 s);
3. gate check (`BASIS` and `MACROS` only), qubit cap;
4. verdict `evaluate_j1(qc, enc, oracle.target(spec), tol_err, tol_gauss, cap)` at the nominal pair under `eval_budget_s` = 300 s; full mode: identical skeleton at the two alternate pairs and a verdict at each (120 s each);
5. metrics by `compress.metrics.metrics(qc, spec, measured=...)`: estimate in trial mode, pygridsynth in full mode.

Reasons reported: `ok`, `contract`, `build_error`, `build_timeout`, `max_qubits`, `eval_budget`, `disallowed_gate`, `skeleton`, `alt_angles:<why>`, `unverified`, `parent_unknown` (set by the round, see §7), or the evaluator's reason (`error`, `leak`, `dirty_ancilla`, `gauss`, `span_leak`, `pruning_bound`, `writes_outer`, `unsimulable`, …).

A circuit may use outer qubits as controls (the evaluator then runs one block group per pattern of the read bits; cost grows with $2^{\#\text{read bits}}$). The synthesised circuit is not simulated (METHODS §14.7): its error is bounded by $N_{\rm rot}\varepsilon$ and the round file says so.

## 3. Unit of compression: the whole step

**Decision: one archive, one unit = the whole step $U_B(\beta)U_E(\alpha)$ (`kind="step"`).** The class factor (`kind="class"`, `sigma=s`) is a diagnostic target only: `candidate --kind class --sigma s` tells a proposer in seconds which factor is wrong; class results are never archived.

Reasons, compared with the alternative "16 class factors as 16 sub-units, each with its own archive":

| | whole step (chosen) | 16 class sub-units |
|---|---|---|
| target fidelity | the locked object of M12 itself; order of factors is inside the target | each factor exact ⇒ product exact; order fixed by concatenation |
| cross-class savings | allowed: gates of neighbouring factors may cancel, flags and ladders may be shared between classes, uncompute of class $s$ can merge with compute of class $s+1$ | forbidden by construction |
| proposer effort | one line of work; programs are generators (one function handles all classes), as G0 is | 16 archives × families × rounds: about 16× the sessions, mostly repeating one idea |
| evaluation cost | 5–14 s per verdict, about 65–95 s per full evaluation (measured) | seconds per class, but 16 headline bookkeeping lines and 16 robust keys |
| reporting | one headline, one $\bar T$, one split error | the step count would be a sum of 16 headlines that no single program realises unless re-assembled |

The order $s=0,1,\dots,15$ is part of the target (the classes do not commute); the evaluator rejects any other order with an error of order one (M12-B2, M13-V3).

## 4. Seeds and comparison rows

| label | what | archived | measured (prototype, commit `26d3dc2`) |
|---|---|---|---|
| `general` | G0 as a generative program `compress/programs/spinnet_j1/seed/000-general.py` (3.3 kB; text held in `j1.compress.seeds.GENERAL_PROGRAM`, written once) | yes, `r00-seed-000` | 50 574 CX, $T_{\rm fixed}$ 66 160, 159 rotations, 61 qubits, $\bar T=76\,176.4$; counts identical to production `build_step` |
| `general+polish` | G0 after the two exact structural rewrites of `compress.passes` (cancel adjacent inverse pairs, merge adjacent rotations), stored as a gate-list program `seed/010-general_polish.py` (0.34 MB) | yes, `r00-seed-010` | 42 698 CX, $T_{\rm fixed}$ 55 680, 159 rotations, $\bar T=65\,696.4$; 12 120 gates cancelled |
| `qiskit_l3` | Qiskit `transpile(optimization_level=3, seed_transpiler=12345)` on windows of 32 instructions, Builder basis (as `compress.baselines.qiskit_l3`) | **no — external comparison row** | 45 310 CX, $T_{\rm fixed}$ 57 702, 1 289 rotations; valid ($3.6\times10^{-11}$) but one verdict takes 554 s and 840 s at two angle pairs, peak 1.34 GB |

Why level 3 is not an archive entry: every candidate must be judged inside `eval_budget_s` = 300 s; level 3 replaces the compute/uncompute ladders by gates that keep about 20 times more amplitudes alive in the sparse simulator, so its verdict takes 2–3 times the budget, its full evaluation (three pairs) about half an hour, and its robust key (1 289 rotations × 20 pairs) is dominated by rotation synthesis. As a parent it would make every child evaluation that slow. It is therefore evaluated **once**, at the nominal pair, under `L3_EVAL_BUDGET_S` = 3600 s, recorded in `round-000.json` under `external` with `archived: false`, and shown in the before/after table. (Decision D3 in the planner's return message; the alternative is to raise the budget for all.)

Fixed constants: `L3_SEED, L3_WINDOW = 12345, 32`; polish = `compress.passes._cancel_and_merge` (deterministic, no randomness); `trial_seed = 0`.

## 5. Archive key, robust key, headline, $\bar T$

Unchanged definitions (METHODS §9, §12.4), now for `spinnet_j1`:

$$\text{archive key}=(\mathrm{CX},\ T_\varepsilon(\alpha_0,\beta_0),\ \mathrm{depth_{CT}},\ \mathrm{qubits}),\qquad T_\varepsilon=T_{\rm fixed}+\sum_{r}T_r(\varepsilon),\quad\varepsilon=10^{-6},$$
$$\text{robust key}=\Big(\mathrm{CX},\ \sum_{i=1}^{20}T_\varepsilon(\alpha_i,\beta_i),\ \rho,\ \sum_{i=1}^{20}\mathrm{depth_{CT}}(\alpha_i,\beta_i),\ \mathrm{qubits}\Big),\qquad \bar T=\frac1{20}\sum_{i=1}^{20}T_\varepsilon(\alpha_i,\beta_i),$$

$(\alpha_i,\beta_i)$ = `compress.robust.ANGLE_SET` (`default_rng(20261107)`, $\alpha\in(0.05,2.0)$, $\beta\in(0.05,1.2)$), the same 20 pairs as for every other encoding; $\rho=0$ iff the skeleton is the same at all pairs and every rotation angle is $c_\alpha\alpha+c_\beta\beta$ (no constant term). Cells $(\lfloor8\log_2(\mathrm{CX}+1)\rfloor,\lfloor8\log_2(T_\varepsilon+1)\rfloor)$.

**Headline rule.** Headline = valid archive entry with the smallest robust key (ties: archive key, id). It is reported with: its id and program hash, CX, $T_{\rm fixed}$, $N_{\rm rot}$, qubits, $\bar T$ ± standard error over the 20 pairs, the three verdicts (nominal + two alternates), the bound $N_{\rm rot}\varepsilon$ for the synthesised circuit, and **the split error of the target at the nominal $\beta$** (0.6748). The split error is written into every round file, the stop state, the headline record and the results file (user decision Q1): a smaller CX count does not change it, and no report may present the step as an approximation of $e^{-i\beta H_B}$ better than that.

Lean: not available at $j_{\max}=1$ (METHODS §14.9); entries carry `lean = {"status": "n_a", ...}`.

## 6. Proposers: briefs, families, rules

Proposers are `proposer` agents (Opus). They write only under `compress/programs/spinnet_j1/<family>/` and `scratch/proposer/`; they never touch source, tests, prompts, reports. One session = one brief = at most one program file.

**Ideation session (one, before round 1).** Brief from `python -m su2plaq.j1.compress.loop ideation` → `compress/briefs/spinnet_j1/ideation.md`: read the task specification `compress/specs/spinnet_j1-step.md` and the structure facts `compress/specs/spinnet_j1-structure.json`, nothing about earlier solutions; write `compress/ideation/spinnet_j1.md` with at most 5 families (one datapath idea each, most promising first).

**Round brief** (`loop brief --round r --family F` → `compress/briefs/spinnet_j1/round-rrr-F.md`), template:

```
# Brief: spinnet_j1 / step (j_max = 1), round r, family F
Task: rewrite the parent to improve the key; return the complete program.
- Task specification: compress/specs/spinnet_j1-step.md
- Structure facts (numerical): compress/specs/spinnet_j1-structure.json
- Check a draft: tools/run-capped python -m su2plaq.j1.compress.loop candidate <program.py> --trial
  (about 5 s per 50000 CX plus 9 s start-up), --full before you finish, --kind class --sigma s for one class factor;
  oracle: python -m su2plaq.j1.compress.oracle ...
## Parent            program path, entry id, sha256, feedback file, cost, summary   (or: none, fresh family)
## Archive alternatives   up to 3 entries of other families: paths and costs only
## Last 5 attempts of family F      id, valid / invalid (reason), key, summary
## DISCOVERY notes of all programs  (last 30 lines)
## Output            ONE program compress/programs/spinnet_j1/F/NNN-<slug>.py (SUMMARY, <= 3 DISCOVERY lines, FAMILY, PARENT,
                     def build(spec) -> Builder); immutable once evaluated
## Headline rule     (text of section 5)
j_max = 1 note: the target is the whole step on the 16 + 16 qubit register; the 16 class factors act in the fixed order
s = 0..15; gates of neighbouring factors may be merged, shared or cancelled as long as the product is exact. Facts you may
rely on (numerical): pairs inside a class are disjoint, couplings real; codes outside the class or without partner are
unchanged; at most 18 signed coupling values per class; a coupling is a product of four corner factors; only 650 of 65536
data codes are valid (thermometer rule per two-bit field, triangle rule per corner), so a control implied on the valid
codes can be dropped; the reference uses one full 12-control ladder per pair and shares nothing between pairs or classes.
Outer qubits may be used as controls only. Memory: every evaluation through tools/run-capped; at most two at a time.
```

The task specification (rendered by `J1Spec.render()`, locked content test M13-S0) states: the step and its angle pairs; the 16-class definition with the fixed order and the split error; registers; the class table (pairs, distinct signed couplings, distinct moduli per class); gate set and costs; the correctness rule; the cost key; the headline rule; the tools; the program contract.

**Families.** The ideation proposer chooses them. For the coordinator's orientation only (not to be pasted into briefs), the levers the planner sees in G0, with the measured headroom of the first:

1. *Prefix sharing.* G0 computes one 12-control ladder per pair (752 ladders). Walking the minterms of a class as a prefix tree removes most ladder gates: a planner prototype (`scratch/planner/j1/m13/programs/F1/001-trie-ladders.py`, not a loop entry, not shown to proposers) is valid at three pairs with **33 870 CX** (−33 % against G0), $T_{\rm fixed}$ 43 888, same 159 rotations, $\bar T=53\,904.4$.
2. *Don't-care minimisation* over the 64 886 invalid data codes (controls implied by the thermometer and triangle rules).
3. *Product structure of the couplings* (four corner factors): flags per corner type instead of per pair.
4. *Cross-class sharing and cancellation* (uncompute of class $s$ against compute of class $s+1$; shared frames for classes with the same toggle bits).
5. *Rotation count* (159 rotations are 13 % of $T$; fewer distinct coupling values per walk).

**Rules for every session** (in the brief): `PARENT` is the entry id given in the brief (or `None` for a fresh family); evaluations only through `tools/run-capped`; at most two at a time; scratch only under `scratch/proposer/`; a program file is immutable once evaluated (a change needs a new number); angles computed from `spec.alpha`, `spec.beta` and the oracle, never typed in.

## 7. Rounds and stop rule

Round $r\ge1$: for each family of the ideation file (at most 5) one proposer session with its brief; then `tools/run-capped python -m su2plaq.j1.compress.loop round --round r` evaluates every new program (full mode, cache on; a program whose `PARENT` is neither `None` nor the id of an archive entry of an earlier round is rejected as `parent_unknown` without evaluation — lineage must be checkable at the gate, and program files are immutable, so a wrong parent cannot be repaired afterwards), inserts valid ones, writes `results/compress/spinnet_j1/round-rrr.json`, feedback files, the attempts log, the discoveries file, and recomputes the stop state. The coordinator commits after each round.

Stop rule (METHODS-lsh L14 with the constants of `prompts/401`):

- at most `STOP_MAX_ROUNDS` = 8 rounds;
- stop after `STOP_NO_GAIN_ROUNDS` = 3 consecutive rounds without gain;
- at most `STOP_MAX_SESSIONS` = 20 proposer sessions (distinct (round, family) pairs with round ≥ 1, plus the ideation session).

*Gain* of a round = its headline record improves on the last improving one: lexicographic comparison of $(\mathrm{CX},\sum T,\rho,\mathrm{qubits})$, except that at equal CX, $N_{\rm rot}$ and $T_{\rm fixed}$ a difference $|\Delta\sum T|\le20\,N_{\rm rot}\cdot1$ is a tie decided by $(\rho,\mathrm{qubits})$. Justification of the band: with identical Clifford+T skeleton the only difference is the word length the synthesiser returns per rotation, which scatters by about one T gate per rotation and angle pair (M12: standard error of $\bar T$ is 15 for 159 rotations, i.e. a scatter of $15\sqrt{20}/159\approx0.4$ T per rotation and pair); 1 T per rotation and pair is the same band as at M8.

## 8. Steps

Run tests with `tools/pytest-safe -n 8 -m "not slow" tests/acceptance/m13 -k <id>`; never bare `pytest -n auto`. After each step `graphify update .`. Files of this milestone: `src/su2plaq/j1/compress/{__init__,registry,spec,builder,oracle,evaluate,render,seeds,loop}.py`, `scripts/m13_results.py`, and data under `compress/` and `results/`.

| step | work | done-check (acceptance ids that must turn green) |
|---|---|---|
| 13.0 | stubs of §9 (raise `NotImplementedError`) | `pytest --collect-only -q tests/acceptance` clean (527 tests); m13 fails only as `PENDING`; `test_j1_compress_gate.py::test_M13_G0_gate_helpers_on_the_general_circuit` passes already |
| 13.1 | `registry`, `spec` (without `render`) | `test_j1_compress_registry.py::test_M13_E1_registry_and_code_hash` |
| 13.2 | `builder`, `oracle`, `render` (spec text needs `loop.split_error`, `loop.HEADLINE_RULE_SECTION`: create these two first) | `::test_M13_O1_oracle_against_independent_tables`, `::test_M13_S0_task_specification` |
| 13.3 | `evaluate` (scan, worker, `evaluate_circuit`, `evaluate_program`, cache) | `test_j1_compress_evaluate.py::test_M13_P1_program_contract_and_sandbox`, `::test_M13_V3_evaluate_circuit_rejections[*]` (9), `::test_M13_V4_full_mode_alternate_pairs` |
| 13.4 | `seeds.GENERAL_PROGRAM`, `loop.general_program_path`, `loop.spec` | `::test_M13_V1_general_program_on_class_factors[0]`, `[6]`, `[15]`, `test_j1_compress_registry.py::test_M13_H1_shared_tables_and_hash_untouched`; slow: `::test_M13_V2_general_program_is_the_general_step` |
| 13.5 | `loop`: `run_round`, `entry_for`, `robust_metrics`, `headline` | `test_j1_compress_archive.py::test_M13_A1_K2_round_archive_and_headline`, `::test_M13_K1_robust_metrics` |
| 13.6 | `loop`: stop rule, briefs, structure file, CLI | `::test_M13_K3_stop_rule`, `::test_M13_B1_briefs_structure_and_seed_program` |
| 13.7 | `loop`: `polished`, `program_source`, `seed_candidates`, `seed_round`, `external_l3` | slow: `test_j1_compress_seeds.py::test_M13_S5_seed_round`, `::test_M13_S6_external_level3_row` |
| — | tester `step` on 13.1–13.7, commit. **From here on the nine hashed files are frozen.** | all non-slow m13 ids except the four gate ids |
| 13.8 | REAL round 0: `tools/run-capped python -m su2plaq.j1.compress.loop seed` (two seeds + the level-3 row; 20–40 min), `... structure`; commit `compress/`, `results/compress/spinnet_j1/` | `round-000.json` lists `general`, `general+polish` valid and one `external` row with `verified` true or false |
| 13.9 | the loop: ideation session; rounds until `stop.json` says `stop: true`; commit per round; STATUS updated per round | `python -m su2plaq.j1.compress.loop stop-state` |
| 13.10 | gate tests on the real archive | slow: `test_j1_compress_gate.py::test_M13_G1_archive_best_and_headline`, `::test_M13_G2_independent_target_and_second_engine`, `::test_M13_G3_stop_rule_budgets_lineage` |
| 13.11 | `scripts/m13_results.py` → `results/j1/spinnet/m13-compressed.json` on a clean commit; report | slow: `::test_M13_R1_results_file` |
| gate | tester `full`, auditor (diff of M13; in particular the worker sandbox and that the headline program contains no typed-in numbers), benchmark (evaluator time per circuit, round wall time), tag `milestone-13` | everything |

Unit tests (builder, `tests/unit/`): `scan_source` cases, `improves` table, `program_source` round trip on a class circuit, worker error paths.

## 9. Interface (signatures the locked tests call)

`su2plaq.j1.compress.registry`
```python
@dataclass(frozen=True) class J1Info: name; factory; kinds; loop_kind; evaluator_files; registers; max_qubits=62; nominal=(0.37, 0.61); structure_json
def names() -> tuple;  def info(name) -> J1Info          # ValueError for an unknown name
def get(name)                                            # the encoding object (cached): type is j1.spinnet.SpinNetJ1 for "spinnet_j1"
def evaluator_files(name) -> list[pathlib.Path]          # shared existing files, then the nine own files (the files Python imports)
def code_hash(name) -> str
```
`su2plaq.j1.compress.spec`: `KINDS`, `J1Spec` (fields of §2.3; `to_dict()`, `sha256()`, `with_angles(a, b)`, `peak_qubit_cap()`, `render()`), `default_spec(encoding="spinnet_j1", kind="step", sigma=None)`.

`su2plaq.j1.compress.builder`: `class Builder(compress.builder.Builder)` with `Builder(spec)`, `reg(name)`, the gate methods, `alloc/free`, `mcx`, `discover`, `circuit()` (registers `d`, `o`, then `anc`).

`su2plaq.j1.compress.oracle`: §2.3.

`su2plaq.j1.compress.evaluate`
```python
BUILD_TIMEOUT_S = 120.0;  ALLOWED_PROJECT_IMPORTS = {"su2plaq.j1.compress.oracle", "su2plaq.j1.compress.builder"}
ContractError, ProgramResult, skeleton                   # the shared objects
def scan_source(source: str) -> dict                     # {summary, discoveries, family, parent}; ContractError
def build_circuits(source: bytes, specs: list, timeout=BUILD_TIMEOUT_S) -> (circuits, discoveries)
def one_verdict(qc, spec, budget) -> Verdict
def evaluate_circuit(qc, spec, mode="full", alt_circuits=None, *, program_sha256="", summary="", discoveries=(), t0=None) -> ProgramResult
def evaluate_program(path, spec, mode="full", *, cache=False, root=None) -> ProgramResult      # ValueError for an unknown mode
```
`su2plaq.j1.compress.loop`
```python
ENC, KIND = "spinnet_j1", "step";  SEED_LABELS = ("general", "general+polish");  EXTERNAL_LABELS = ("qiskit_l3",)
L3_SEED, L3_WINDOW = 12345, 32;  L3_EVAL_BUDGET_S = 3600.0
STOP_MAX_ROUNDS, STOP_NO_GAIN_ROUNDS, STOP_MAX_SESSIONS = 8, 3, 20;  T_NOISE_PER_ROTATION, N_ANGLE_PAIRS = 1, 20
HEADLINE_RULE_SECTION: str;  BRIEF_NOTE: str
def spec(kind=KIND, sigma=None, encoding=ENC) -> J1Spec
def split_error(beta) -> float
def general_program_path(root=None) -> Path             # <root>/compress/programs/spinnet_j1/seed/000-general.py, written once
def external_l3(sp, verify=True) -> dict                 # {"source": "qiskit_l3", "window", "seed", "archived": False, "metrics", "verified", ...}
def run_round(round, evaluate=True, dry_run=False, root=None, proposals=None, kind=KIND, external=False) -> dict
def seed_round(root=None, dry_run=False, external=True) -> dict
def robust_metrics(kind, program_path, root=None, encoding=ENC) -> dict      # ValueError for kind "class"
def headline(kind=KIND, root=None, refresh=False, encoding=ENC) -> dict
def stop_key(rec) -> tuple;  def improves(new, old) -> bool;  def stop_state(root=None) -> dict
def write_structure(root=None) -> Path;  def make_ideation_brief(root=None) -> Path;  def make_brief(round, family, root=None) -> Path
def main(argv=None) -> int      # seed | round | candidate | brief | ideation | headline | stop-state | structure
```
Return shapes (as the prototype; the tests read these keys): `run_round` → `{"round", "n_valid", "n_invalid", "best_key", "entries"}`; round file → those plus `encoding, kind, jmax, provenance, evaluator_sha256, encoding_sha256, shared_evaluator_sha256, spec_sha256, invalid, candidates[{label, id, family, program_sha256, program_path, valid, reason, key, metrics, parent, verdict, alt_ok, skeleton_equal, wall_s}], external, split_error{beta, value}, synthesis_verification{ok: null, reason, bound}`; `robust_metrics` → `{program_sha256, angle_set_sha256, skeleton_equal, t_eps[20], depth_ct[20], t_sum, depth_sum, t_mean, cx, qubits, n_rot, t_fixed, angle_linear, robust_key | None, ...}`; `headline` → `{id, robust_key, t_mean, archive_best, archive_best_robust_key, ranking[{id, robust_key, t_mean, archive_key, family, round, cx, qubits, n_rot, t_fixed, t_nominal, angle_linear, ...}], unrankable, split_error_nominal, angle_set_sha256}`, cached in `results/compress/spinnet_j1/robust.json` (`robust-<kind>.json` for other kinds); `stop_state` → `{rounds[{round, headline_id, robust_key, record{id, cx, t_sum, rho, qubits, n_rot, t_fixed}, improved}], streak, sessions, stop, reason, split_error_nominal}` in `results/compress/spinnet_j1/stop.json`. Archive ids `r<rr>-<family>-<NNN>`.

`results/j1/spinnet/m13-compressed.json` (step 13.11): `encoding, kind, jmax, provenance (git_dirty false), evaluator_sha256, shared_evaluator_sha256, angle_set_sha256, params{alpha, beta, eps}, headline{id, family, round, program_path, program_sha256, robust_key, t_bar, t_bar_sem, cx, t_fixed, n_rot, qubits, t_nominal, angle_linear, verification[3 × {alpha, beta, ok, total_error, gauss_residual, n_inputs}], synthesis{simulated: false, bound}}, archive_best{id, key}, table[rows general, general+polish, qiskit_l3, global_best, headline: {label, id, archived, verified, cx, t_fixed, n_rot, qubits, t_nominal, t_bar}], stop{stop, reason, streak, sessions, rounds}, reduction{cx_vs_general, t_bar_vs_general}, extra{split_error_nominal}`.

## 10. Acceptance tests and tolerances

Files: `tests/acceptance/m13/test_j1_compress_{registry,evaluate,archive,seeds,gate}.py`, helper programs `_progs.py`, second engine `_engine.py`. The gate file also imports the locked references `tests/acceptance/m12/_ref.py` and `tests/acceptance/m14/_ref.py` (numpy only).

| id | what | tolerance | justification |
|---|---|---|---|
| H1 | shared tables, functions and hash untouched after using the $j_{\max}=1$ machinery | exact | design requirement of §2.1 |
| E1 | registry content; code hash recomputed | exact | — |
| S0 | spec fields, hash, JSON round trip, rendered text | exact; split error shown to 4 decimals and in $[0.67,0.68]$ | M12 window of the split error |
| O1 | oracle: codes, pair counts (376), disjoint pairs, $\sum_sH_s=K$; targets rebuilt from the pairs | $10^{-12}$ entries, $10^{-10}$ unitaries | float64 sums / two independent matrix exponentials (`prompts/500` §6 T3) |
| P1, V1, V2, V3, V4 | program contract, sandbox, valid and invalid candidates | `total_error` $\le10^{-10}$; wrong targets `block_error` $>10^{-3}$; the $10^{-6}$ perturbation gives an error in $(10^{-7},2\times10^{-6})$ | METHODS §6; $2\sin(\theta/4)=5\times10^{-7}$ for one phase $\theta=10^{-6}$ on one bit after the best global phase |
| V1, V2 | counts of the seed program = counts of production `build_class` / `build_step` | exact integers | the seed is the general circuit |
| A1_K2, K1 | entry stamps, round file, cache, lineage rule (`parent_unknown`); robust key; T recount at pairs 0, 7, 19; $\rho$ | exact integers; means $10^{-9}$ | deterministic synthesis |
| K3 | stop-rule comparisons and constants | exact | §7 |
| B1 | briefs, structure facts, seed file | text needles; pair counts exact | — |
| S5, S6 (slow) | seed round in a temporary root; level-3 row reproduced by an independent re-transpilation | exact counts; errors $\le10^{-10}$ | — |
| G0 | the helpers of G2 on a production class circuit, including the outer-reading path; second engine vs exact statevectors | $10^{-10}$ accept, $>10^{-3}$ reject; statevector agreement $10^{-12}$ | measured $1.1\times10^{-14}$ on random 8-qubit circuits of 120 gates |
| G1 (slow) | real archive: hashes current; best and headline re-evaluate with their keys; robust key recomputed; headline not worse than any seed | `total_error`, Gauss $\le10^{-10}$; keys exact | METHODS §6 |
| G2 (slow) | headline and best at the nominal pair and two unseen pairs (seed 20261110): independent target (LSH arithmetic + M12 reference tables), project simulator with this file's comparison, and the second engine on the same inputs | error + leak (Frobenius) + certified pruning bound $\le10^{-10}$ for each engine | the evaluator's own rule; prototype on a compressed program: $1.25\times10^{-11}$ (project simulator: block $2.0\times10^{-12}$, pruning bound $1.05\times10^{-11}$) and $2.4\times10^{-12}$ (second engine: block $2.2\times10^{-12}$, bound $1.4\times10^{-13}$) |
| G3 (slow) | loop ended by its rule; stop state consistent; sessions, lineage, program paths, wall time per valid candidate $\le900$ s | exact | 300 s + 2 × 120 s verdicts + 120 s build + metrics |
| R1 (slow) | results file | exact against archive, headline, round 0; means $10^{-9}$; reductions $10^{-12}$ | — |

No test requires a particular CX number. "Headline ≤ seed" holds by construction (the seeds are archive entries) and is asserted against the round-0 file.

On the second engine (new in this plan, a planner tool inside the locked tests): `tests/acceptance/m13/_engine.py` is an independent term simulator (numpy; each gate lowered on its own by Qiskit to ten elementary gates; no code shared with `su2plaq.evaluate.sparse_sim`). It exists because no statevector engine can check a circuit with 16 data qubits and about 30 ancillas. It runs all 650 inputs of a 34 000-CX step in about 20 s with under 0.5 GB.

Outer-reading circuits in G2: allowed if every gate on an outer qubit is a control or diagonal; inputs = one physical code per distinct (data code, read bits); more than 5 200 inputs (three read qubits at most, in practice) fail with a message. This is decided now so that no erratum of the `prompts/402` kind is needed.

Run times measured under the prototype shim on the loaded machine: registry file 19 s; evaluate file 96 s (`V2` 93 s, `P1` 33 s); archive file 92 s (`A1_K2` 89 s: four worker evaluations and six robust-key builds at about 9 s start-up each); G0 22 s; gate checks on the scratch archive: G2 101 s, G3 11 s, R1 12 s, G1 235 s; `S5` 394 s, `S6` 45 s; all non-slow tests of m13 and m14 together (59) in 226 s at `-n 6`. Peak RSS: 0.60 GB for the largest pytest worker, 3.0 GB summed over six workers; 0.50 GB for the gate checks; level-3 verdict 1.34 GB.

## 11. Do-not-retry

- Registering `spinnet_j1` in `encodings/registry.py` / `NOMINAL_ANGLES` (static: changes the shared hash, replay of all archives; at run time: breaks m2c R1/R3 and never reaches the stock worker).
- Using the shared `evaluate_program` / worker / `TaskSpec` for $j_{\max}=1$ (no `class` kind, dense verdict path).
- Qiskit level 3 as an archived seed or parent (554–840 s per verdict).
- 16 archives, one per class.
- Simulating the synthesised step (METHODS §14.7), any $65\,250^2$ matrix (68 GB), Aer statevectors at 45+ qubits.
- A term simulator fed with a whole-circuit level-0 transpilation: Qiskit emits the lowered gates in DAG order, the Hadamard pairs of different Toffolis interleave and the term count explodes (prototype killed at the memory cap, exit 137). Lower gate by gate in program order (as `_engine.py` and the project simulator do).
- A relative `PYTHONPATH` for anything that starts the worker (it runs in a temporary directory).
- Hand-typed coupling values or angles in programs (the auditor rejects them; the skeleton/angle-linear checks catch most).

## 12. Risks and stop conditions

- **Proposer programs are heavier to evaluate than G0.** A program that keeps many amplitudes alive can exceed 300 s (`eval_budget`), as level 3 does. That is a valid rejection, not a bug; the brief states the budget.
- **Memory.** Measured 0.46 GB per evaluation process. Rule in every brief: `tools/run-capped`, at most two evaluations at a time. Another project's jobs load this machine; timings above were taken at load 16–20.
- **Hash freeze.** After step 13.7 the nine files of §2.2 are frozen until the gate. If one must change (bug in the evaluator path), the coordinator stops the loop, the fix goes through builder + tester, and all entries are re-evaluated (`run_round` on the existing program files in a fresh archive) before continuing. If that happens twice, ask Digonto.
- **Second engine disagrees with the evaluator** on a program the evaluator accepted (G2 fails with the direct check passing or vice versa): stop and ask Digonto — one of the two engines is wrong, which is a result-level contradiction.
- **Yardstick.** The planner's one-idea prototype reaches 33 870 CX. If the loop stops with a headline above that, the coordinator reports it to Digonto before the milestone gate (the loop under-performed a known construction; options: add the prototype as a late seed and continue within the session budget, or accept).
- Standard stop rules of the physics loop (two failed plans, a tolerance believed wrong, contradiction with established physics, pushing, cluster time).

## 13. Expected cost

| item | time (loaded machine) | memory |
|---|---|---|
| worker start-up (class tables) | 8–9 s | 0.4 GB |
| trial evaluation of a G0-size program | 15–25 s | 0.4 + 0.4 GB |
| full evaluation (three pairs, measured T) | 65–95 s | same |
| robust key of one entry (21 builds, 20 measured metrics) | about 130 s | same |
| round 0 without / with the level-3 verdict | about 7 min / 20–25 min | 1.34 GB for level 3 |
| one round with 5 programs (evaluation + robust keys) | 15–25 min | < 1 GB |
| whole loop, 8 rounds at most | 2–4 h of evaluation plus proposer time | < 1 GB per process |
| m13 non-slow tests at `-n 8` | about 2–3 min | 0.6 GB per worker |
| m13 slow tests (S5, S6, V2, gate) | about 20 min | < 1.5 GB |

No Slurm, no GPU.

Coordinator: run `~/.claude/bin/acceptance-lock "prompts/501-jmax1-m13-spinnet-compression.md"`, reset counters in STATUS, start step 1 of the plan.
