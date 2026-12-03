# Brief: `lsh_j1` / `step` (j_max = 1 wrap), round 1, family `F1-transcoder`

**Task.** Rewrite the parent to improve the key; return the complete program.

- Task specification: `compress/specs/lsh_j1-step.md`
- Core: `compress/programs/spinnet_j1/F3-valueflags/007-c15-carries-forever-nodes-to-step-end.py` (entry `r07-F3-valueflags-007`, sha256 676d5da7f83e), called by `Builder.core(wires)`
- Check a draft: `tools/run-capped python -m su2plaq.j1.wrap.loop candidate <program.py> --trial`, `--full` before you finish, `--kind class --sigma s` or `--kind UE` for a smaller target

## Parent
none: write a fresh program for this family (the entries below are alternatives, not parents).

## Registers
LSH register at j_max = 1: 24 data qubits `d[0..23]`, no outer register (the target is the same for every outer pattern and a wrap touches no outer qubit; a circuit with a register `o` is rejected), ancillas from `Builder.alloc`, clean at the start and at the end. Qubit 0 is the least significant bit of a code.
- Loop numbers (flux cap N <= 2 per leg, thermometer code 0 -> 00, 1 -> 01, 2 -> 11). The 'in' site of corner c = 0..3 has loop numbers (X, Y, Z) = (l_pn, l_nv, l_vp): `d[3c+k]` = [l_k >= 1] and `d[12+3c+k]` = [l_k = 2] for k = 0, 1, 2 = X, Y, Z. N_p = Z + X and N_n = X + Y are the fluxes of the two inner links at the corner, N_v = Y + Z = 2 J_c. The Abelian Gauss law ties N_p(c) = N_n(c - 1) (the Z pair of a site repeats the X pair of the previous one). Named sub-registers: `site0` = d[0, 1, 2, 12, 13, 14]; `site1` = d[3, 4, 5, 15, 16, 17]; `site2` = d[6, 7, 8, 18, 19, 20]; `site3` = d[9, 10, 11, 21, 22, 23].
- Valid codes: 650 of 2^24; every other code is a don't-care input.
- Core: `Builder.core(wires)` appends the pinned spin-network step circuit (the result of the M13 loop) with its data qubit s on `wires[s]` (16 distinct data qubits) and its own ancillas on fresh ancillas that are free afterwards. It expects the spin-network code of the label: link low bits [j_l >= 1/2] at s = 0..3 (l = b, r, t, l), corner low bits [floor J_c >= 1] at s = 4..7, link high bits [j_l = 1] at s = 8..11, corner high bits [floor J_c = 2] at s = 12..15 (`oracle.core_codes`); the other eight data qubits may hold anything that is a function of the corner spins.
- Reference transcoder (the M14 construction, 104 gates, `oracle.reference_transcoder()`): maps the LSH code to the spin-network code on the wires SN_WIRE = [0, 3, 6, 9, 1, 4, 7, 10, 12, 15, 18, 21, 13, 16, 19, 22] and leaves the spare wires [2, 5, 8, 11, 14, 17, 20, 23] in |0>, with one ancilla; every gate (x, cx, ccx, rccx) is its own inverse, so the inverse is the reversed list.

## Archive alternatives (paths and costs only)
- `compress/programs/lsh_j1/seed/000-wrap-general.py` (entry `r00-seed-000`, family `seed`): CX 1316, T_eps 21160, depth_CT 51720, qubits 42; the pinned spin-network core between the M14 transcoder and its inverse (reference wrap): per site three in-place additions of thermometer-coded loop numbers, one comparison bit on one ancilla, then eight CX that clear the duplicated link bits.

## Last 0 attempts of family `F1-transcoder`
- (none yet)

## DISCOVERY notes of all programs (last 0 of at most 30 lines)
- (none yet)

## Output
Write ONE program to `compress/programs/lsh_j1/F1-transcoder/001-<slug>.py` (docstring starting with `SUMMARY:`, at most 3 `DISCOVERY:` lines, `FAMILY`, `PARENT`, `def build(spec) -> Builder`); scratch files only under `scratch/proposer/`. The file is immutable once evaluated; a change needs a new number.

## Headline rule

The archive key counts T at the nominal angle pair. The number reported for this loop (the headline) is the valid entry with the smallest robust key (CX, T summed over 20 fixed random angle pairs, angle-linear first, depth_CT summed over the same pairs, qubits). A rewrite that only shifts rotation angles by constants to shorten the synthesis words at the nominal pair does not improve the headline. Every headline is reported together with the split error of the target and with three CX numbers: the core, the wrapped core (the seed) and the headline; `native_gain_cx` = wrapped - headline, `overhead_cx` = headline - core.

**Wrap note (prompts/504).** The core is already the compressed spin-network step; what is open is the wrap around it (the two transcoders are about a third of the CX of the reference wrap) and any native piece that does not need the core's register layout. Numbers so far (CX): core 812, wrapped core = seed 1316, best archived 1316; native_gain_cx = 0, overhead_cx = 504. The rule that makes a wrap exact: if pre maps the code of a label to a phase times the spin-network code on the 16 core wires times garbage, and post is the inverse of pre, the whole is exact when the garbage and the phase depend on the corner spins J_0..J_3 only (every class factor conserves them) and on no link spin. Directions: (F1) a cheaper exact transcoder (in-place arithmetic on the thermometer bits, relative-phase Toffolis inside compute/uncompute pairs, sharing between the four sites); (F2) a relaxed wrap that keeps functions of the corner spins, with your own choice of the 16 core wires and polarities; (F3) ancilla / depth trade-offs and native pieces. Memory: run every evaluation through `tools/run-capped`; never start more than two evaluations at a time.
