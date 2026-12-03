# Task specification: `lsh_j1` / `step` (truncation j_max = 1, wrap of the pinned core)

## Task

Implement one first-order Trotter step $U=U_B(\beta)\,U_E(\alpha)$ of the SU(2) plaquette in the LSH loop-number register, exactly (up to one global phase) on every one of the 650 valid data codes, at $(\alpha,\beta)=(0.37,0.61)$ and, with the same gate skeleton (gate names and qubits; angles may differ), at (0.91, 0.23), (1.7, 1). The target is the one of the spin-network step (the 16 class factors in the fixed order $s=0..15$; the order is part of the target) in the same label order; the split error of the target is 0.6748 at $\beta=0.61$ and no circuit can change it. The reference solution is  pre . core . post  with the M14 transcoder as pre and its inverse as post; the core is one macro, `Builder.core(wires)`, and you may also not call it at all (a native circuit). Every candidate is judged as a WHOLE step.

## Registers

LSH register at j_max = 1: 24 data qubits `d[0..23]`, no outer register (the target is the same for every outer pattern and a wrap touches no outer qubit; a circuit with a register `o` is rejected), ancillas from `Builder.alloc`, clean at the start and at the end. Qubit 0 is the least significant bit of a code.
- Loop numbers (flux cap N <= 2 per leg, thermometer code 0 -> 00, 1 -> 01, 2 -> 11). The 'in' site of corner c = 0..3 has loop numbers (X, Y, Z) = (l_pn, l_nv, l_vp): `d[3c+k]` = [l_k >= 1] and `d[12+3c+k]` = [l_k = 2] for k = 0, 1, 2 = X, Y, Z. N_p = Z + X and N_n = X + Y are the fluxes of the two inner links at the corner, N_v = Y + Z = 2 J_c. The Abelian Gauss law ties N_p(c) = N_n(c - 1) (the Z pair of a site repeats the X pair of the previous one). Named sub-registers: `site0` = d[0, 1, 2, 12, 13, 14]; `site1` = d[3, 4, 5, 15, 16, 17]; `site2` = d[6, 7, 8, 18, 19, 20]; `site3` = d[9, 10, 11, 21, 22, 23].
- Valid codes: 650 of 2^24; every other code is a don't-care input.
- Core: `Builder.core(wires)` appends the pinned spin-network step circuit (the result of the M13 loop) with its data qubit s on `wires[s]` (16 distinct data qubits) and its own ancillas on fresh ancillas that are free afterwards. It expects the spin-network code of the label: link low bits [j_l >= 1/2] at s = 0..3 (l = b, r, t, l), corner low bits [floor J_c >= 1] at s = 4..7, link high bits [j_l = 1] at s = 8..11, corner high bits [floor J_c = 2] at s = 12..15 (`oracle.core_codes`); the other eight data qubits may hold anything that is a function of the corner spins.
- Reference transcoder (the M14 construction, 104 gates, `oracle.reference_transcoder()`): maps the LSH code to the spin-network code on the wires SN_WIRE = [0, 3, 6, 9, 1, 4, 7, 10, 12, 15, 18, 21, 13, 16, 19, 22] and leaves the spare wires [2, 5, 8, 11, 14, 17, 20, 23] in |0>, with one ancilla; every gate (x, cx, ccx, rccx) is its own inverse, so the inverse is the reversed list.

## What a wrap must satisfy

If pre maps the code of label $a$ to $e^{i\theta_a}|{\rm sn}(a)\rangle_{\rm wires}|g_a\rangle_{\rm rest}$ and post = pre$^{-1}$, then post . core . pre equals the target on the code space when $g_a$ and $\theta_a$ are functions of the corner spins $(J_0,\dots,J_3)$ only: every class factor conserves each $J_c$, so garbage or a phase that depends on a corner spin is restored unchanged. Garbage or a phase that depends on a LINK spin is not allowed (the core changes link spins). So a wrap need not be an exact transcoder (for instance it need not uncompute a bit that is a function of the corner spins), and a correct transcoder is not enough (post and the wire order matter). Only the whole-step verdict decides.

## Circuit model

Gates `cx cz h p rz s sdg t tdg x z` and macros `ccx ccz ch cp crx crz rccx swap` with costs (CX, T, rotations): ccx (6, 7, 0), rccx (3, 4, 0), ccz (6, 7, 0), swap (3, 0, 0), ch (1, 2, 0), crz (2, 0, 2), crx (2, 0, 2), cp (2, 0, 3), cz (1, 0, 0). `Builder.alloc/free` for clean ancillas; `Builder.mcx` for 3 or more controls; native multi-controlled gates, unitaries and measurements are rejected; at most 62 qubits in total (24 data qubits + at most 38 ancillas; the core needs some of them while it runs).

## Correctness

`total_error` = block error + certified pruning bound + leak amplitude + span leak at most 1e-10 after one global phase on all 650 valid data codes (method inner_span), the Gauss residual at most 1e-10, the skeleton identical at the three angle pairs, the nominal evaluation within 300 s. The evaluator `su2plaq.j1.evaluate.evaluate_j1` is ground truth.

## Cost

Archive key $(\mathrm{CX},\,T_\varepsilon,\,\mathrm{depth}_{\rm CT},\,\mathrm{qubits})$, lexicographic, at the nominal angles; $T_\varepsilon=T_{\rm fixed}+\sum_rT_r$, each rotation measured with pygridsynth at $\varepsilon=1e-06$. The core calls of a circuit are counted by the evaluator from the circuit; the core itself is installed by the evaluator and cannot be replaced by a program.

## Headline rule

The archive key counts T at the nominal angle pair. The number reported for this loop (the headline) is the valid entry with the smallest robust key (CX, T summed over 20 fixed random angle pairs, angle-linear first, depth_CT summed over the same pairs, qubits). A rewrite that only shifts rotation angles by constants to shorten the synthesis words at the nominal pair does not improve the headline. Every headline is reported together with the split error of the target and with three CX numbers: the core, the wrapped core (the seed) and the headline; `native_gain_cx` = wrapped - headline, `overhead_cx` = headline - core.

## Tools

`tools/run-capped python -m su2plaq.j1.wrap.loop candidate <program.py> --trial` (one verdict at the nominal angles) or `--full`; `--kind class --sigma s` or `--kind UE` check a program on a smaller target (a diagnostic; only the step is archived). Programs may import `su2plaq.j1.wrap.oracle` (labels, codes, core_codes, corner_spins, target, reference_transcoder), `su2plaq.j1.wrap.builder` and `numpy`, nothing else from the project.

Program contract: ONE file `compress/programs/lsh_j1/<family>/NNN-slug.py` whose docstring starts with `SUMMARY: ...` followed by at most 3 `DISCOVERY: ...` lines, with `FAMILY = "..."`, `PARENT = "..." | None` and `def build(spec) -> Builder` (`from su2plaq.j1.wrap.builder import Builder`). `build` must handle `spec.kind == "step"`.
