# Brief: `spinnet_j1` / `step` (j_max = 1), round 1, family `F3-valueflags`

**Task.** Rewrite the parent to improve the key; return the complete program.

- Task specification: `compress/specs/spinnet_j1-step.md`
- Structure facts (numerical): `compress/specs/spinnet_j1-structure.json`
- Check a draft: `tools/run-capped python -m su2plaq.j1.compress.loop candidate <program.py> --trial` (about 5 s per 50000 CX), `--full` before you finish, `--kind class --sigma s` for one class factor; the oracle: `python -m su2plaq.j1.compress.oracle ...`

## Parent
none: write a fresh program for this family (the entries below are alternatives, not parents).

## Archive alternatives (paths and costs only; gate-list seeds are long files, do not read them in full)
- `compress/programs/spinnet_j1/seed/010-general_polish.py` (entry `r00-seed-010`, family `seed`): CX 42698, T_eps 65796, depth_CT 75459, qubits 61; the general circuit after the deterministic polish passes (gate list).
- `compress/programs/spinnet_j1/seed/000-general.py` (entry `r00-seed-000`, family `seed`): CX 50574, T_eps 76276, depth_CT 88559, qubits 61; general circuit G0 of the j_max = 1 spin-network step (METHODS 14.5): 8 electric phases, then the 16 class factors in the fixed order; per class a 3-CX frame, one condition flag, one 12-control ladder per pair into one flag per signed coupling value, a Walsh walk on the frame qubit, uncompute.

## Last 0 attempts of family `F3-valueflags`
- (none yet)

## DISCOVERY notes of all programs (last 0 of at most 30 lines)
- (none yet)

## Output
Write ONE program to `compress/programs/spinnet_j1/F3-valueflags/001-<slug>.py` (docstring starting with `SUMMARY:`, at most 3 `DISCOVERY:` lines, `FAMILY`, `PARENT`, `def build(spec) -> Builder`); scratch files only under `scratch/proposer/`. The file is immutable once evaluated; a change needs a new number.

## Headline rule

The archive key counts T at the nominal angle pair. The number reported for this loop (the headline) is the valid entry with the smallest robust key (CX, T summed over 20 fixed random angle pairs, angle-linear first, depth_CT summed over the same pairs, qubits). A rewrite that only shifts rotation angles by constants to shorten the synthesis words at the nominal pair does not improve the headline; an angle with a constant term is ranked behind an otherwise equal angle-linear program. Every headline is reported together with the split error of the target.

**j_max = 1 note (prompts/501).** The target is the whole step on the 16 + 16 qubit register; the 16 class factors must act in the fixed order s = 0..15 (they do not commute), but gates of neighbouring factors may be merged, shared or cancelled as long as the product is exact. `--kind class --sigma s` checks one factor in seconds. Facts you may rely on (numerical, from the oracle; see the structure file): inside a class the pairs are disjoint and every coupling is real; a code outside the class (some inner link with a spin the class does not move) and a code with no partner are left unchanged; the couplings of a class take few distinct values (at most 18 signed values); a coupling is a product of four corner factors, each a function of the two inner links at that corner and its corner spin; only 650 of the 65536 data codes are valid (thermometer rule on every two-bit field, triangle rule at every corner), so a control whose value is implied on the valid codes can be dropped; the reference circuit uses one full 12-control ladder per pair and shares nothing between pairs or classes. Outer qubits may be used as controls only. Memory: run every evaluation through `tools/run-capped`; never start more than two evaluations at a time.
