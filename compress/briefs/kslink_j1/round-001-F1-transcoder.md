# Brief: `kslink_j1` / `step` (j_max = 1 wrap), round 1, family `F1-transcoder`

**Task.** Rewrite the parent to improve the key; return the complete program.

- Task specification: `compress/specs/kslink_j1-step.md`
- Core: `compress/programs/spinnet_j1/F3-valueflags/007-c15-carries-forever-nodes-to-step-end.py` (entry `r07-F3-valueflags-007`, sha256 676d5da7f83e), called by `Builder.core(wires)`
- Check a draft: `tools/run-capped python -m su2plaq.j1.kswrap.loop candidate <program.py> --trial`, `--full` before you finish, `--kind class --sigma s` or `--kind UE` for a smaller target

## Parent
none: write a fresh program for this family (the entries below are alternatives, not parents).

## Registers
KS link register at j_max = 1: 24 data qubits `d[0..23]`, no outer register (a circuit with a register `o` is rejected), ancillas from `Builder.alloc`, clean at the start and at the end. Qubit 0 is the least significant bit of a code.
- Each of the four inner links l = 0..3 stores |j, m_L, m_R> as three thermometer fields: 2j (0..2), k_L = j + m_L and k_R = j - m_R, each 0 -> 00, 1 -> 01, 2 -> 11. Field f = 0, 1, 2 of link l has its low bit on `d[3l+f]` and its high bit on `d[12+3l+f]`. 14 link states (`oracle.link_states()`), so 38416 valid codes of 2^24; every other code is a don't-care input. Named sub-registers: `link0` = d[0, 1, 2, 12, 13, 14]; `link1` = d[3, 4, 5, 15, 16, 17]; `link2` = d[6, 7, 8, 18, 19, 20]; `link3` = d[9, 10, 11, 21, 22, 23]; `corner0` = d[10, 22, 1, 13]; `corner1` = d[2, 14, 4, 16]; `corner2` = d[5, 17, 8, 20]; `corner3` = d[7, 19, 11, 23]. A corner register lists the four m-field wires (P1, P2, N1, N2) of the two inner link ends that meet at the corner (`oracle.corner_geometry()`).
- Corner c couples the p end and the n end of its two links to spin J_c (Clebsch-Gordan transform, `oracle.corner_cg(c)`: rows (2j_p, k_p, 2j_n, k_n, 2J, J-M, amplitude)). The four corner spins J_0..J_3 are conserved by every class factor of the step.
- Core: `Builder.core(wires)` appends the pinned spin-network step circuit (the result of the M13 loop) with its data qubit s on `wires[s]` (16 distinct wires, each a data qubit or a currently allocated ancilla) and its own ancillas on fresh ancillas that are free afterwards; at most ONE call per program. It expects the spin-network code of the label a = (link spins, corner spins J_0..J_3): link low bits [j_l >= 1/2] at s = 0..3, corner low bits [floor J_c >= 1] at s = 4..7, link high bits [j_l = 1] at s = 8..11, corner high bits [floor J_c = 2] at s = 12..15 (`oracle.core_codes`).
- Reference basis change T (the M16 construction, `oracle.reference_basis_change()`, 536 gates, 972 CX): wires 0..23 data, 24..27 4 frame ancillas, then 13 scratch ancillas. After T the spin-network code of the label sits on the wires SN_WIRE = [0, 3, 6, 9, 10, 2, 5, 7, 12, 15, 18, 21, 22, 14, 17, 19], and kappa_c = J_c - M_c (binary, low bit first) on KAPPA_WIRE = [[1, 13, 24], [4, 16, 25], [8, 20, 26], [11, 23, 27]]; the frame ancillas are the top bit of kappa_c and stay occupied while the core runs, the scratch ancillas are clean again. The inverse of T is the reversed gate list with rz angles negated and s <-> sdg, t <-> tdg. The Clebsch-Gordan angle phi = 1.230959 rad (cos(phi/2) = sqrt(2/3)) is a constant.
- Corner wires (P1, P2), (N1, N2) per corner: [[[10, 22], [1, 13]], [[2, 14], [4, 16]], [[5, 17], [8, 20]], [[7, 19], [11, 23]]]; 2j wires (low bits then high bits): [0, 3, 6, 9, 12, 15, 18, 21].

## Archive alternatives (paths and costs only)
- `compress/programs/kslink_j1/seed/000-wrap-general.py` (entry `r00-seed-000`, family `seed`): CX 2756, T_eps 23912, depth_CT 56366, qubits 46; the pinned spin-network core between the M16 basis change (Clebsch-Gordan transform at the four corners: adder, slot index, controlled rotations, frame code; 243 CX per corner) and its gate-for-gate inverse (reference wrap).

## Last 0 attempts of family `F1-transcoder`
- (none yet)

## DISCOVERY notes of all programs (last 0 of at most 30 lines)
- (none yet)

## Output
Write ONE program to `compress/programs/kslink_j1/F1-transcoder/001-<slug>.py` (docstring starting with `SUMMARY:`, at most 3 `DISCOVERY:` lines, `FAMILY`, `PARENT`, `def build(spec) -> Builder`); scratch files only under `scratch/proposer/`. The file is immutable once evaluated; a change needs a new number.

## Headline rule

The archive key counts T at the nominal angle pair. The number reported for this loop (the headline) is the valid entry with the smallest robust key (CX, T summed over 20 fixed random angle pairs, angle rule first, depth_CT summed over the same pairs, qubits). The angle rule is: every gate parameter is linear in (alpha, beta) OR the same constant at all pairs (the Clebsch-Gordan angle is a constant; its rotations cannot be written exactly in Clifford+T and are charged through the T count). A rewrite that only shifts rotation angles by constants to shorten the synthesis words at the nominal pair does not improve the headline. Every headline is reported together with the split error of the target and with three CX numbers: the core, the wrapped core (the seed) and the headline; `native_gain_cx` = wrapped - headline, `overhead_cx` = headline - core.

**Wrap note (prompts/505).** The core is already the compressed spin-network step; what is open is the wrap around it (the two basis changes are most of the CX of the reference wrap and contain the only rotations with constant angles). Numbers so far (CX): core 812, wrapped core = seed 2756, best archived 2756; native_gain_cx = 0, overhead_cx = 1944. 

**What a wrap must satisfy (own derivation by Schur's lemma, prompts/505 section 3.4).** The core is $V\otimes 1$ on the spin-network register and $V$ commutes with every function of the corner spins $J_c$. Write pre $=(1\otimes G)\,T_{\rm ref}$ and post $=$ pre$^\dagger$, where $T_{\rm ref}$ is the exact Clebsch-Gordan frame and $G$ any isometry of the M space ($\kappa_c=J_c-M_c$) into the non-core wires. Then the wrap equals the target for any such $G$, and $G$ may depend on the corner spins. ALLOWED: garbage that is a function of $(J_c, M_c)$ left on spare wires while the core runs (also in superposition); a phase that depends on $J_c$ only, or any $M$-dependent phase or recoding that post undoes; a post that is not the gate-for-gate inverse of pre; core wires on ancillas. NOT ALLOWED (error of order one): garbage, a phase or a recoding of the M space that depends on a LINK spin (the core changes link spins); an $M$-dependent phase that is not undone; exchanged core wires; a core ancilla that is not $|0\rangle$ when the core starts. This is a guide: only the whole-step verdict decides.

Directions: (F1) a cheaper exact basis change into the same frame (adder, slot index, controlled rotations, frame code; relative-phase Toffolis inside compute/uncompute pairs, sharing between the four corners, scratch reuse); (F2) the relaxed wrap of the rule above (leave the M space in whatever corner-spin-dependent encoding is cheapest, keep functions of (J_c, M_c) as garbage, drop phases that are functions of J, choose the 16 core wires incl. ancillas and polarities, a post that is not the mirror of pre); (F3) T count, rotations and qubits at fixed CX.

**Evaluation cost.** A verdict simulates pre and post on all 38 416 codes and judges the core once (measured at planning time: about 13-40 s and 1.5 GiB for the reference wrap); a `--full` evaluation is three verdicts plus builds and the T count (about 2.5 min). Superposed garbage (for instance Hadamards on the M space) multiplies the basis states between core and post; above 8 x 38 416 the verdict is `unsimulable` (a resource limit, not a statement about the circuit). Run every evaluation through `tools/run-capped`; never start more than two evaluations at a time.
