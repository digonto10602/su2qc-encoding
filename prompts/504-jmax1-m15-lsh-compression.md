# 504 — M15: compression of the LSH step at $j_{\max}=1$ (`lsh_j1`): a small "wrap" loop around the pinned M13 core

- Date: 2026-12-02. Git commit at planning time: `d2d413f`. Author: planner.
- Trigger: roadmap of `prompts/500-jmax1-plan.md` (row M15: "LSH compression — wrapped M13 headline as round-0 seed, as M8 did with M4"); coordinator request of 2026-12-02. Not an escalation.
- Builds on: `prompts/501` (M13 loop, running: round 2 best 1 028 CX), `prompts/502` (M14: `j1/lsh.py`, `j1/lsh_circuits.py`, transcoder 252 CX). Research: `reports/research/405-jmax1-m15-m16-kslink-lsh-compression.md` §4. Template for the report numbers: Report 8 (`docs/report-8-lsh-compression.md`).
- Methods text: `docs/METHODS.md` §14.13 (new). Locked tests: `tests/acceptance/m15/` (23 tests, new).

Jargon, once. *Core* (our label) = one fixed spin-network step circuit, the result of the M13 loop. *Wrap* (our label) = a circuit post · core · pre on the 24 LSH data qubits; for the reference wrap, pre is the M14 transcoder and post its inverse. *Pin* (our label) = the file that names the core once and for all. *Outer-blind* (our label) = touching no outer qubit. *Stand-in core* = the general spin-network program of the M13 seed, used to test the machinery before the real core exists. *Robust key* = $(\mathrm{CX},\sum T,\rho,\sum\mathrm{depth}_{CT},\mathrm{qubits})$ over the 20 locked angle pairs (METHODS §12, §14.10).

## 0. Frozen files — what this plan may touch, before and after the M13 gate
The nine files hashed by M13 (`exact/spinnet.py`, `j1/exact.py`, `j1/spinnet.py`, `j1/evaluate.py`, `j1/compress/{registry,spec,builder,oracle,evaluate}.py`) are frozen until the M13 gate.
- **This plan never edits them — not before the gate and not after it.** It adds one new package, `src/su2plaq/j1/wrap/`, which imports them. `lsh_j1` is **not** added to the M13 registry; the M13 archive hash cannot change through M15 (locked: M15-R2).
- **Before the M13 gate (Phase 0, may start now):** steps 15.0–15.5, the machinery, tested with the stand-in core. No result of M13 is needed.
- **After the M13 gate (tag `milestone-13`; Phase 1):** step 15.6 pins the core from the final M13 archive; then seed round, proposer rounds, results. That is the only thing the gate changes for M15. (After the pin, an edit of any file in the wrap hash — which includes the nine files — would make the `lsh_j1` archive stale and require re-evaluating its entries; do not edit them during Phase 1.)

## 1. The honest answer first
The LSH general step is transcoder · spin-network step · inverse transcoder. Compressing the spin-network step is M13's job. Measured today with the prototype (`scratch/planner/j1/shim15/`): the best outer-blind M13 entry so far, `r02-F2-expreg-002` (1 028 CX), wrapped by the M14 transcoder is a valid LSH step with

| | CX | $T(10^{-6})$ | $\sum T$ (20 pairs) | qubits | `total_error` |
|---|---|---|---|---|---|
| M14 general LSH step | 51 078 | 76 796 | — | 53 | $2.1\times10^{-11}$ |
| wrapped M13 round-2 best | **1 532** = 1 028 + 2·252 | 21 936 | 437 594 | 37 | $6.4\times10^{-13}$ ($\le8.4\times10^{-13}$ at the alternates) |

So "LSH compression = M13 headline + wrap", and the only LSH-specific part is the wrap: 504 of 1 532 CX (33 %), 520 of 21 936 T (2.4 %). At $j_{\max}=\tfrac12$ the same loop gained 3 CX of 71 in five rounds (Report 8). M15 is therefore kept small: a new 30-line seed, at most 4 proposer rounds, the report states three numbers — core, wrapped, LSH headline — with `native_gain_cx` = wrapped − headline and `overhead_cx` = headline − core.

## 2. Decisions taken in this plan (alternatives in §10)
1. **Unit of compression: the whole LSH step, with the core available as one macro.** A program writes pre and post and calls `b.core(wires)`; it may also not call it (a native circuit). Every candidate is judged as a whole step. Not "the core between transcoders" (that is M13) and not "the transcoder alone" (§3.3 shows a correct wrap need not be a correct transcoder).
2. **Own package `su2plaq.j1.wrap`, own registry** — not the M13 registry. Reasons: no hashed edit and no replay of the M13 archive; the seed is 30 lines instead of a generated copy of a 600-line core program; the machinery can be built before the M13 gate; M17 (KS link: basis change · core · inverse) is a second table entry of the same package.
3. **Evaluator:** `j1.evaluate.evaluate_j1` unmodified, with `LSHJ1()`, on the 650 inner codes, method `inner_span`. Wrap circuits carry **no outer register** (24 data qubits + up to 38 ancillas under the 62-qubit limit); a circuit with a register `o` is a contract error. Valid because the target is the same for every outer pattern and the circuit touches no outer qubit (METHODS §14.6, §14.11(f)).
4. **Core = the M13 archive entry with the smallest robust key among the outer-blind entries** (nominal verdict `outer_bits_read == 0`). The LSH outer register (24 qubits of loop numbers) is not the spin-network outer register, so a core that uses outer qubits as controls cannot be wrapped (M15-C1). All eight M13 entries so far are outer-blind. If the final M13 headline is not, the pin differs from it and the result record says so (`is_m13_headline: false`).
5. **Seeds (round 0):** one, `wrap-general` = M14 transcoder, core, inverse. (The M14 general circuit is the "before" row of the report, not an archive entry: it is the wrap of a different core.)
6. **Stop rule:** at most 4 rounds, stop after 2 rounds without a gain, at most 10 proposer sessions (M13: 8 / 3 / 20; here a third of the CX count is open). `improves` is the M13 rule unchanged.
7. **Headline:** smallest robust key, as M13. For a wrap program with a rotation-free wrap, $\sum T=\sum T_{\rm core}+20\,T_{\rm fixed}({\rm wrap})$ (measured: 437 594 = 427 194 + 20·520); it is nevertheless computed directly for every entry.

## 3. Method

### 3.1 Target and verdict
Target: $V=U_B(\beta)U_E(\alpha)$ on the 650 inner labels (`LSHJ1.inner_target`, the M12 matrices), same class order, split error 0.675 at $\beta=0.61$ quoted with every count. Verdict: `total_error` $\le10^{-10}$ after one global phase at the nominal pair $(0.37,0.61)$ and, with one gate skeleton, at $(0.91,0.23)$ and $(1.70,1.00)$; Gauss residual $\le10^{-10}$; ancillas clean. Costs: `compress.metrics.metrics` (CX, $T_\varepsilon$ by pygridsynth at $\varepsilon=10^{-6}$, depth, qubits) plus the key `core_calls`.

### 3.2 The core macro
`core.core_circuits(source, specs)` builds the pinned core program with the M13 build worker (`j1.compress.evaluate.build_circuits`, imported) at the spec's kind and angles, and `strip_outer` removes the idle 16-qubit outer register (ValueError if any gate touches it). `Builder.core(wires)` appends that circuit: core data qubit $s$ (M12 layout: link low bits 0–3, corner low bits 4–7, link high bits 8–11, corner high bits 12–15) on `wires[s]`, its ancillas on freshly allocated qubits, freed afterwards. The sha256 of the core program is a field of the spec, hence of the spec hash stamped on every archive entry: another core is another task.

### 3.3 What a wrap must satisfy (own derivation; locked in M15-E2)
Let pre map the LSH code of label $a$ to $e^{i\theta_a}|{\rm sn}(a)\rangle_{\rm wires}|g_a\rangle_{\rm rest}$ and post = pre$^{-1}$. Then post · core · pre $=V$ on the code space iff $g_a$ and $\theta_a$ are constant on the supports of $V$, and every class factor conserves the corner spins $J_c$ (METHODS §14.2). So:
$$g_a=g(J_0,\dots,J_3),\qquad\theta_a=\theta(J_0,\dots,J_3)\quad\text{is sufficient;}$$
garbage or a phase that depends on a link spin is not allowed (the core changes link spins). A wrap therefore has more freedom than "an exact transcoder" — e.g. it need not uncompute a bit that is a function of the corner spins — and the only complete test is the whole-step verdict. Measured with the stand-in core, class factor 0: a copy of the corner bit $[\lfloor J_0\rfloor\ge1]$ kept on a spare wire during the core is valid ($<10^{-10}$); the same with the link bit $[j_b\ge\tfrac12]$ is invalid (error $>10^{-3}$).

### 3.4 Report numbers
`summary_numbers(core_cx, wrapped_cx, headline_cx)`: `wrapped_cx` = CX of the seed = `core_cx` + 2·252; `native_gain_cx` = wrapped − headline ($\ge0$); `overhead_cx` = headline − core (the price of the LSH register over the spin-network register).

## 4. Interface (stubs first; the locked tests call exactly these)
```python
# src/su2plaq/j1/wrap/__init__.py (docstring only)
# src/su2plaq/j1/wrap/registry.py
@dataclass(frozen=True)
class WrapInfo: name; factory; core_encoding="spinnet_j1"; kinds=("step","UB","UE","class"); loop_kind="step"
                evaluator_files=(); registers=(); max_qubits=62; nominal=(0.37, 0.61)
def names() -> tuple                   # ("lsh_j1",)
def info(name) -> WrapInfo             # ValueError for an unknown name
def get(name)                          # the encoding object, built once (LSHJ1)
def evaluator_files(name) -> list      # provenance.EVALUATOR_FILES (existing) + the nine M13 files + j1/lsh.py, lsh/operators.py
                                       # + j1/wrap/{registry,spec,core,builder,oracle,evaluate}.py; FileNotFoundError if one is missing
def code_hash(name) -> str
# registers of lsh_j1: ("site0".."site3"), site c = (3c, 3c+1, 3c+2, 12+3c, 12+3c+1, 12+3c+2)

# src/su2plaq/j1/wrap/spec.py
@dataclass
class WrapSpec: encoding; kind; alpha; beta; sigma=None; core_sha256=""; alt_angles=ALT_ANGLES; tol_err=1e-10; tol_gauss=1e-10
                eps=1e-6; eval_budget_s=300.0; support_cap=5_000_000; max_qubits=None; cell_k=8; trial_seed=0
    def to_dict(self); def sha256(self); def with_angles(self, a, b); def peak_qubit_cap(self)
    def core_spec(self)                # j1.compress.spec.J1Spec of the core encoding, same kind / angles / sigma
def default_spec(encoding="lsh_j1", kind="step", sigma=None, core_sha256="") -> WrapSpec

# src/su2plaq/j1/wrap/core.py
def sha256(source: bytes) -> str
def strip_outer(qc) -> QuantumCircuit                  # d[16] + a[n]; ValueError: gate on an outer qubit, or no d[16]
def core_circuits(source: bytes, specs: list) -> list  # via the M13 build worker, stripped
def pin(root=None) -> dict                             # step 15.6: writes compress/specs/lsh_j1-core.json (fields: G1); refuses to overwrite
def pinned(root=None) -> dict

# src/su2plaq/j1/wrap/builder.py
BASIS, MACROS, MACRO_COST, BuilderError                # re-exported from su2plaq.compress.builder
def set_core(spec, qc) -> None                         # called by the build worker
class Builder(su2plaq.compress.builder.Builder):       # Builder(spec): 24 fixed qubits, registers d, site0..site3; no "o"
    core_calls: int
    def core(self, wires) -> None                      # BuilderError: no core installed, not 16 distinct data qubits

# src/su2plaq/j1/wrap/oracle.py   (what programs may import, with .builder and numpy)
def labels(spec); def codes(spec); def core_codes(spec); def corner_spins(spec); def target(spec)
def reference_transcoder() -> dict                     # {"ops", "ancilla", "sn_wire", "spare"} of the M14 transcoder

# src/su2plaq/j1/wrap/evaluate.py
ALLOWED_PROJECT_IMPORTS = {"su2plaq.j1.wrap.oracle", "su2plaq.j1.wrap.builder"}
def scan_source(source: str) -> dict                   # program header; ContractError
def evaluate_circuit(qc, spec, mode="full", alt_circuits=None, ...) -> ProgramResult
def build_circuits(source: bytes, specs, core_source: bytes, timeout=120.0) -> (circuits, discoveries, core_calls)
def evaluate_program(path, spec, mode="full", *, core) -> ProgramResult   # ValueError: bad mode, sha256(core) != spec.core_sha256
# worker: python -m su2plaq.j1.wrap.evaluate --worker <program> <specs.json> <core.qpy> <out.qpy> <meta.json>

# src/su2plaq/j1/wrap/loop.py
STOP_MAX_ROUNDS, STOP_NO_GAIN_ROUNDS, STOP_MAX_SESSIONS = 4, 2, 10
SEED_FAMILY, SEED_LABELS = "seed", ("wrap-general",)
SEED_PROGRAM: str                                      # text of compress/programs/lsh_j1/seed/000-wrap-general.py
def improves(new, old) -> bool; def summary_numbers(core_cx, wrapped_cx, headline_cx) -> dict
def seed_round(root=None, dry_run=False); def run_round(round, ...); def robust_metrics(program_path, root=None)
def headline(root=None, refresh=False); def stop_state(root=None); def make_brief(round, family, root=None)
# CLI: tools/run-capped python -m su2plaq.j1.wrap.loop {pin | seed | candidate <program> --trial|--full | round N | headline | stop | brief N F}

# src/su2plaq/j1/wrap/render.py   (unhashed texts: register description, task specification, brief note)
# scripts/m15_results.py  -> results/j1/lsh/compressed.json
```
`loop.py` and `render.py` follow `j1/compress/loop.py` and `render.py` function by function (rounds, attempts log, archive via the shared `compress.archive.Archive`, entries stamped with `wrap.registry.code_hash`, Lean field `n_a`, robust cache `results/compress/lsh_j1/robust.json` in the M13 format, builds in chunks of 3 specs, stop state in `results/compress/lsh_j1/stop.json`), without the Qiskit level-3 row and without an ideation round. No exception is caught silently; the worker reports failures of proposer code as in M13.

Program contract: one file `compress/programs/lsh_j1/<family>/NNN-slug.py`; docstring `SUMMARY:` (+ at most 3 `DISCOVERY:` lines); `FAMILY`, `PARENT`; `def build(spec) -> Builder` (`from su2plaq.j1.wrap.builder import Builder`); must handle `spec.kind == "step"`; allowed project imports: `su2plaq.j1.wrap.oracle`, `su2plaq.j1.wrap.builder`.

Artefacts: `compress/specs/lsh_j1-core.json` (keys `encoding, core_encoding, m13_tag="milestone-13", entry_id, robust_key, m13_headline_id, is_m13_headline, outer_bits_read=0, program_path, program_sha256, m13_evaluator_sha256`); `compress/programs/lsh_j1/`; `compress/briefs/lsh_j1/`; `compress/attempts/lsh_j1.jsonl`; `compress/archive/lsh_j1/`; `results/compress/lsh_j1/{round-NNN.json,robust.json,stop.json}`; `results/j1/lsh/compressed.json` with keys `encoding, kind, jmax, provenance, core (= the pin), headline {id, program_sha256, robust_key, t_mean, metrics{cx,qubits,n_rot,t_fixed,t_eps,depth_ct}}, summary, split_error_nominal, stop {reason, last_round, sessions}, general {cx, t_bar}`.

## 5. Steps (ids under `tests/acceptance/m15/`; `tools/pytest-safe -n 4` at most)

**Phase 0 — machinery, with the stand-in core. Allowed before the M13 gate.**

| step | content | done-check (must be green) |
|---|---|---|
| 15.0 | Stubs for every name of §4 (`NotImplementedError`). | collection clean; every m15 test fails with `PENDING` or "missing … file". |
| 15.1 | `registry.py`, `spec.py`. | `test_j1_wrap_machinery.py::test_M15_R1_registry_and_spec`, `::test_M15_R2_hashes_are_isolated` |
| 15.2 | `core.py` (`strip_outer`, `core_circuits`, `sha256`). | `::test_M15_C1_strip_outer`, `::test_M15_C2_core_circuits_through_the_m13_worker` |
| 15.3 | `builder.py`, `oracle.py`. | `::test_M15_B1_builder_and_core_macro`, `::test_M15_E5_oracle` |
| 15.4 | `evaluate.py` (scan, worker, verdict, metrics with `core_calls`). | `::test_M15_E1_reference_wrap_is_exact` (2), `::test_M15_E2_whole_step_verdict_decides` (7), `::test_M15_E3_native_program_and_core_checks`; slow: `::test_M15_E4_wrap_of_the_general_step_equals_m14` |
| 15.5 | `loop.py`, `render.py`, CLI. Builder unit tests required (tmp roots, stand-in core, kind via a test hook or the real `step` marked slow): seed round writes program, round file, archive entry and stop state; a second identical program is skipped as seen; `headline` picks the smallest robust key; `stop_state` reasons `no_gain` / `max_rounds` / `max_sessions` on synthetic round files; brief text contains the register description, the conserved-$J$ rule of §3.3 and the three summary numbers. | `::test_M15_L1_stop_rule_and_summary_numbers`, `::test_M15_L2_seed_program`; unit tests green |

**Phase 1 — only after tag `milestone-13`.**

| step | content | done-check |
|---|---|---|
| 15.6 | `python -m su2plaq.j1.wrap.loop pin`: writes `compress/specs/lsh_j1-core.json` from the M13 archive and `results/compress/spinnet_j1/robust.json` (rule §2.4). Commit. | `test_j1_wrap_gate.py::test_M15_G1_core_pin` |
| 15.7 | Seed round: `wrap-general` archived; `wrapped_cx` = core CX + 504. | round file, archive with one valid entry (tester reads them; G2 needs 15.9) |
| 15.8 | Rounds 1..≤4. Per round up to 3 proposer sessions, one family each; suggested families for round 1: **F1** cheaper exact transcoder (in-place arithmetic on thermometer bits, relative-phase Toffolis inside compute/uncompute pairs, sharing between the four sites); **F2** relaxed wrap (§3.3: keep functions of the corner spins, choose the 16 core wires and polarities, phases that depend on $J$ only); **F3** ancilla/depth trade and native pieces (anything exact, e.g. parts that do not need the core's register layout). Briefs by `make_brief`; proposers write only under `compress/programs/lsh_j1/`; every evaluation through `tools/run-capped`, at most two at a time. Stop by `stop_state`. | `results/compress/lsh_j1/stop.json` has `stop: true` |
| 15.9 | `scripts/m15_results.py` on a clean commit → `results/j1/lsh/compressed.json`. | `::test_M15_G2_archive_summary_and_live_headline`, `::test_M15_G3_second_engine`, `::test_M15_G4_before_after` |
| gate | tester `full`; auditor on the M15 diff (checks in particular §3.3 against the headline program and that no frozen file changed); benchmark (full evaluation of the headline, seed round wall time); tag `milestone-15`; Report (three numbers, split error, what the wrap costs in CX and T). | |

## 6. Acceptance tests added (23; none changed) and tolerances
`tests/acceptance/m15/_progs.py` (program texts: reference wrap written independently of the production seed, 7 variants, a native electric layer), `_util.py`, `test_j1_wrap_machinery.py` (R1, R2, C1, C2, B1, E1 ×2, E2 ×7, E3, E4 slow, E5, L1, L2 = 19), `test_j1_wrap_gate.py` (G1–G4).

| quantity | tolerance | justification |
|---|---|---|
| `total_error` of valid wraps (E1–E4, L2, G2), Gauss residual | $10^{-10}$ | the project's exact-angle rule (METHODS §6); measured $3.6\times10^{-14}$ (UE), $2.7\times10^{-13}$ (class 0), $2.1\times10^{-11}$ (general step), $6.4\times10^{-13}$ (round-2 core) |
| invalid variants (E2) | `total_error` $>10^{-3}$ | an error of order one (wrong operator or leak), far from rounding |
| counts (E1, E4, G2) | exact integers | CX(wrap) = CX(core) + 2·252; step with the stand-in core = M14's 51 078 CX |
| second engine on 12 seeded codes (G3) | error + leak + dropped $\le10^{-10}$ | same rule; measured $7.6\times10^{-14}$ on the prototype root |
| stop constants (L1) | 4, 2, 10 | §2.6 |
| tie rule in `improves` (L1) | $\sum T$ within $20N_{\rm rot}$ at equal CX, $N_{\rm rot}$, $T_{\rm fixed}$ | the M13 rule (pygridsynth word lengths vary by about one T per rotation and pair) |
G1–G4 read artefacts and fail with "missing … file" until Phase 1 has run; G1 also requires the git tag `milestone-13`.

## 7. Do-not-retry
1. Adding `lsh_j1` to `su2plaq.j1.compress.registry` or editing any of the nine hashed files (R2 fails; the M13 archive goes stale).
2. Judging a candidate by "is the pre-circuit a correct transcoder": too strict (§3.3) and not sufficient (the post-circuit and the wire order matter). Only the whole-step verdict counts.
3. Wrapping a core that reads spin-network outer qubits (`strip_outer` refuses it).
4. Giving wrap circuits an outer register "for completeness": 24 + 24 qubits leave 14 ancillas, fewer than the cores need (the round-2 core uses 13 + 1).
5. A gate-list seed that inlines the core: unreadable for proposers and, for cores whose angles are not linear, impossible to generate (`program_source` raises).
6. Using the method `physical` of `evaluate_j1` with `lsh_j1` (it assumes the 16-bit register; METHODS §14.11(f)).

## 8. Risks and stop conditions
- **The loop finds nothing.** Then the headline is the seed, `native_gain_cx = 0`, and the report says so; this is a valid result (stop reason `no_gain` after 2 rounds).
- **The core changes late.** The pin is made once from the gated M13 archive; if M13 is reopened afterwards, M15 Phase 1 is repeated with a new pin (new spec hash; old entries are a different task and are archived under `compress/archive/lsh_j1-core-<sha8>/`, never deleted — ask the coordinator before moving anything).
- **Non-linear core angles.** If the pinned core has an angle with a constant term, $\rho=1$ for every wrap of it; ranking is unaffected (same $\rho$ for all entries).
- **Memory.** Build workers are subprocesses (0.3 GB each); a full evaluation peaks at 0.42 GB.
- **Stop and ask Digonto** if: an agent believes a locked M15 test or tolerance is wrong; the pinned entry is not the M13 headline (decision 4 applied — inform him); no outer-blind entry exists in the final M13 archive; a valid candidate has CX below the core's (it would mean a better spin-network circuit hides in an LSH program — report, do not suppress).
- Escalation counters as in the global rules.

## 9. Expected cost
- Phase 0: 528 lines of prototype for the locked surface (`registry` 64, `spec` 61, `core` 35, `builder` 40, `oracle` 43, `evaluate` 213, `loop` 71) plus the round / headline / brief functions and `render.py`, adapted from the 707 lines of `j1/compress/loop.py` and `render.py`. m15 machinery tests: 43 s at `-n 4` (E4 slow: 23 s), below 1 GB.
- Phase 1: a full evaluation takes 25–30 s (measured); the seed round is one full evaluation plus one robust key (20 more builds and T counts; not timed separately); at most 4 rounds × 3 proposer sessions; results script and gate tests: minutes.

## 10. Decisions for Digonto (defaults in force until he says otherwise)
- **Q1 — Where the loop lives.** (a) *recommended, planned here:* own package `su2plaq.j1.wrap` — no hashed edit, no replay, reusable for M17. (b) join the M13 registry after its gate — fewer new lines, but edits `registry.py`/`builder.py` (and probably `evaluate.py`), changes the M13 hash and needs a replay of the whole M13 archive and robust cache; would need a new planner run (M15-R2 asserts (a)).
- **Q2 — How much loop.** (a) *recommended:* the small loop (4 rounds / 2 without gain / 10 sessions). (b) no proposer rounds at all: steps 15.6, 15.7, 15.9 only; the LSH row is "M13 headline + 504 CX" at zero LLM cost. (c) the M13 budgets (8 / 3 / 20).
- **Q3 — If the M13 headline reads outer qubits.** *Default:* pin the best outer-blind entry and say so. Alternative: an outer transcoder plus an evaluator extension for 24-bit outer registers — not planned.

## 11. Coordinator
Run `~/.claude/bin/acceptance-lock "prompts/504-jmax1-m15-lsh-compression.md"`, reset counters in STATUS, start step 15.0 (Phase 0). Do not start step 15.6 before tag `milestone-13`.

Planner shim (planner only, never the tester): `PYTHONPATH=$PWD/scratch/planner/j1/shim15:$PWD/src tools/pytest-safe -n 4 tests/acceptance/m15` (absolute paths: the build workers run in a temporary directory).
