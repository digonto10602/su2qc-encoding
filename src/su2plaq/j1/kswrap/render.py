"""Proposer-facing texts of the KS-link wrap loop (prompts/505 sections 3.4, 4; docs/METHODS.md 14.14): register description, task specification,
brief note.  Unhashed (decides no verdict or metric).  Structural numbers (wires, code counts, gate counts) are computed from the encoding, the
oracle or the loop constants; the cost figures of the evaluation are the measurements of the planning note (reports/research/406) and are labelled
as such."""
from __future__ import annotations

CANDIDATE_CMD = "tools/run-capped python -m su2plaq.j1.kswrap.loop candidate"
HEADLINE_RULE_SECTION = (
    "## Headline rule\n\n"
    "The archive key counts T at the nominal angle pair. The number reported for this loop (the headline) is the valid entry with the smallest "
    "robust key (CX, T summed over 20 fixed random angle pairs, angle rule first, depth_CT summed over the same pairs, qubits). The angle rule "
    "is: every gate parameter is linear in (alpha, beta) OR the same constant at all pairs (the Clebsch-Gordan angle is a constant; its "
    "rotations cannot be written exactly in Clifford+T and are charged through the T count). A rewrite that only shifts rotation angles by "
    "constants to shorten the synthesis words at the nominal pair does not improve the headline. Every headline is reported together with the "
    "split error of the target and with three CX numbers: the core, the wrapped core (the seed) and the headline; `native_gain_cx` = wrapped - "
    "headline, `overhead_cx` = headline - core.\n")

WRAP_RULE = (
    "**What a wrap must satisfy (own derivation by Schur's lemma, prompts/505 section 3.4).** The core is $V\\otimes 1$ on the spin-network "
    "register and $V$ commutes with every function of the corner spins $J_c$. Write pre $=(1\\otimes G)\\,T_{\\rm ref}$ and post $=$ pre$^\\dagger$, "
    "where $T_{\\rm ref}$ is the exact Clebsch-Gordan frame and $G$ any isometry of the M space ($\\kappa_c=J_c-M_c$) into the non-core wires. "
    "Then the wrap equals the target for any such $G$, and $G$ may depend on the corner spins. "
    "ALLOWED: garbage that is a function of $(J_c, M_c)$ left on spare wires while the core runs (also in superposition); a phase that "
    "depends on $J_c$ only, or any $M$-dependent phase or recoding that post undoes; a post that is not the gate-for-gate inverse of pre; core "
    "wires on ancillas. NOT ALLOWED (error of order one): garbage, a phase or a recoding of the M space that depends on a LINK spin (the core "
    "changes link spins); an $M$-dependent phase that is not undone; exchanged core wires; a core ancilla that is not $|0\\rangle$ when the "
    "core starts. This is a guide: only the whole-step verdict decides.")


def register_text(spec) -> str:
    from su2plaq.j1.kswrap import loop, oracle, registry

    if spec.encoding != "kslink_j1":
        raise ValueError(f"no register text for {spec.encoding!r}")
    enc = registry.get(spec.encoding)
    info = registry.info(spec.encoding)
    rb = oracle.reference_basis_change()
    geo = oracle.corner_geometry()
    regs = "; ".join(f"`{k}` = d{list(v)}" for k, v in info.registers)
    return (
        f"KS link register at j_max = 1: {enc.n_data} data qubits `d[0..{enc.n_data - 1}]`, no outer register (a circuit with a register `o` is "
        "rejected), ancillas from `Builder.alloc`, clean at the start and at the end. Qubit 0 is the least significant bit of a code.\n"
        "- Each of the four inner links l = 0..3 stores |j, m_L, m_R> as three thermometer fields: 2j (0..2), k_L = j + m_L and k_R = j - m_R, "
        "each 0 -> 00, 1 -> 01, 2 -> 11. Field f = 0, 1, 2 of link l has its low bit on `d[3l+f]` and its high bit on `d[12+3l+f]`. "
        f"{len(oracle.link_states())} link states (`oracle.link_states()`), so {len(oracle.codes(spec))} valid codes of 2^{enc.n_data}; every other code "
        f"is a don't-care input. Named sub-registers: {regs}. A corner register lists the four m-field wires (P1, P2, N1, N2) of the two inner "
        "link ends that meet at the corner (`oracle.corner_geometry()`).\n"
        "- Corner c couples the p end and the n end of its two links to spin J_c (Clebsch-Gordan transform, `oracle.corner_cg(c)`: rows "
        "(2j_p, k_p, 2j_n, k_n, 2J, J-M, amplitude)). The four corner spins J_0..J_3 are conserved by every class factor of the step.\n"
        f"- Core: `Builder.core(wires)` appends the pinned spin-network step circuit (the result of the M13 loop) with its data qubit s on `wires[s]` "
        "(16 distinct wires, each a data qubit or a currently allocated ancilla) and its own ancillas on fresh ancillas that are free afterwards; "
        "at most ONE call per program. It expects the spin-network code of the label a = (link spins, corner spins J_0..J_3): link low bits "
        "[j_l >= 1/2] at s = 0..3, corner low bits [floor J_c >= 1] at s = 4..7, link high bits [j_l = 1] at s = 8..11, corner high bits "
        "[floor J_c = 2] at s = 12..15 (`oracle.core_codes`).\n"
        f"- Reference basis change T (the M16 construction, `oracle.reference_basis_change()`, {len(rb['ops'])} gates, {loop.BASIS_CHANGE_CX} CX): wires "
        f"0..{enc.n_data - 1} data, {enc.n_data}..{enc.n_data + rb['n_frame'] - 1} {rb['n_frame']} frame ancillas, then {rb['n_scratch']} scratch ancillas. "
        f"After T the spin-network code of the label sits on the wires SN_WIRE = {list(rb['sn_wire'])}, and kappa_c = J_c - M_c (binary, low bit first) on "
        f"KAPPA_WIRE = {[list(w) for w in rb['kappa_wire']]}; the frame ancillas are the top bit of kappa_c and stay occupied while the core runs, the "
        "scratch ancillas are clean again. The inverse of T is the reversed gate list with rz angles negated and s <-> sdg, t <-> tdg. The "
        f"Clebsch-Gordan angle phi = {rb['phi']:.6f} rad (cos(phi/2) = sqrt(2/3)) is a constant.\n"
        f"- Corner wires (P1, P2), (N1, N2) per corner: {[[list(p) for p in w] for w in geo['corner_wires']]}; 2j wires (low bits then high bits): "
        f"{list(geo['j_wires'])}.\n")


def spec_text(spec) -> str:
    from su2plaq.compress.builder import BASIS, MACRO_COST, MACROS
    from su2plaq.j1.compress.loop import split_error
    from su2plaq.j1.kswrap import registry

    enc = registry.get(spec.encoding)
    n = len(enc.inner_codes())
    alts = ", ".join(f"({a:g}, {b:g})" for a, b in spec.alt_angles)
    costs = ", ".join(f"{m} ({c[0]}, {c[1]}, {c[2]})" for m, c in MACRO_COST.items() if m in MACROS or m == "cz")
    return (
        f"# Task specification: `{spec.encoding}` / `{spec.kind}` (truncation j_max = 1, wrap of the pinned core)\n\n"
        "## Task\n\n"
        "Implement one first-order Trotter step $U=U_B(\\beta)\\,U_E(\\alpha)$ of the SU(2) plaquette in the KS link register (every link stored "
        f"as $|j,m_L,m_R\\rangle$), exactly (up to one global phase) on every one of the {n} valid inner codes, at "
        f"$(\\alpha,\\beta)=({spec.alpha:g},{spec.beta:g})$ and, with the same gate skeleton (gate names and qubits; angles may differ), at {alts}. "
        "The target is $T_{\\rm ref}^{T}(V\\otimes 1_M)T_{\\rm ref}$, with $V$ the 650 x 650 spin-network step (the 16 class factors in the fixed "
        f"order $s=0..15$) and $T_{{\\rm ref}}$ the exact Clebsch-Gordan frame; the split error of the target is {split_error(spec.beta):.4f} at "
        f"$\\beta={spec.beta:g}$ and no circuit can change it. The reference solution is  pre . core . post  with the M16 basis change as pre and its "
        "inverse as post; the core is one macro, `Builder.core(wires)` (at most one call), and you may also not call it at all (a native circuit, "
        "judged by simulating the whole circuit, which is only feasible for small circuits). Every candidate is judged as a WHOLE step.\n\n"
        f"## Registers\n\n{register_text(spec)}\n"
        f"## What a wrap must satisfy\n\n{WRAP_RULE}\n\n"
        f"## Circuit model\n\nGates `{' '.join(sorted(BASIS))}` and macros `{' '.join(sorted(MACROS))}` with costs (CX, T, rotations): {costs}. "
        "`Builder.alloc/free` for clean ancillas; `Builder.mcx` for 3 or more controls; native multi-controlled gates, unitaries and measurements "
        f"are rejected; at most {spec.peak_qubit_cap()} qubits in total ({enc.n_data} data qubits + at most {spec.peak_qubit_cap() - enc.n_data} "
        "ancillas; the core needs some of them while it runs).\n\n"
        f"## Correctness\n\n`total_error` = block + leak(pre) + leak(post) + core error + certified pruning bounds, at most {spec.tol_err:g} after one "
        f"global phase on all {n} valid codes (composition verdict); the certified Gauss bound 4 x `total_error` at most {spec.tol_gauss:g}; "
        f"the skeleton identical at the three angle pairs; the nominal evaluation within {spec.eval_budget_s:g} s. The block error is the smaller of the "
        "Frobenius norm and the Schur bound sqrt(||E||_1 ||E||_inf) of the error matrix, both upper bounds of its operator norm.\n\n"
        "## Cost\n\n"
        f"Archive key $(\\mathrm{{CX}},\\,T_\\varepsilon,\\,\\mathrm{{depth}}_{{\\rm CT}},\\,\\mathrm{{qubits}})$, lexicographic, at the nominal angles; "
        f"$T_\\varepsilon=T_{{\\rm fixed}}+\\sum_rT_r$, each rotation measured with pygridsynth at $\\varepsilon={spec.eps:g}$. `core_calls` is the "
        "number of `Builder.core` calls of the build; the core itself is installed by the evaluator and cannot be replaced by a program.\n\n"
        f"{HEADLINE_RULE_SECTION}\n"
        "## Tools\n\n"
        f"`{CANDIDATE_CMD} <program.py> --trial` (one verdict at the nominal angles) or `--full`; `--kind class --sigma s` or `--kind UE` check "
        "a program on a smaller target (a diagnostic; only the step is archived). Programs may import `su2plaq.j1.kswrap.oracle` (labels, codes, "
        "core_codes, corner_spins, target, link_states, corner_geometry, corner_cg, reference_basis_change), `su2plaq.j1.kswrap.builder` and `numpy`, "
        "nothing else from the project.\n\n"
        f"Program contract: ONE file `compress/programs/{spec.encoding}/<family>/NNN-slug.py` whose docstring starts with `SUMMARY: ...` followed by at "
        "most 3 `DISCOVERY: ...` lines, with `FAMILY = \"...\"`, `PARENT = \"...\" | None` and `def build(spec) -> Builder` "
        "(`from su2plaq.j1.kswrap.builder import Builder`). `build` must handle `spec.kind == \"step\"`.\n")


def brief_note(summary: dict | None = None) -> str:
    """The note at the end of every brief: what is open, the wrap rule (section 3.4), the three numbers (when known), the evaluation cost."""
    nums = ("Numbers so far (CX): core {core_cx}, wrapped core = seed {wrapped_cx}, best archived {headline_cx}; native_gain_cx = "
            "{native_gain_cx}, overhead_cx = {overhead_cx}. ".format(**summary)) if summary else "No wrapped entry is archived yet. "
    return (
        "**Wrap note (prompts/505).** The core is already the compressed spin-network step; what is open is the wrap around it (the two basis "
        "changes are most of the CX of the reference wrap and contain the only rotations with constant angles). " + nums + "\n\n" + WRAP_RULE + "\n\n"
        "Directions: (F1) a cheaper exact basis change into the same frame (adder, slot index, controlled rotations, frame code; relative-phase "
        "Toffolis inside compute/uncompute pairs, sharing between the four corners, scratch reuse); (F2) the relaxed wrap of the rule above (leave "
        "the M space in whatever corner-spin-dependent encoding is cheapest, keep functions of (J_c, M_c) as garbage, drop phases that are functions "
        "of J, choose the 16 core wires incl. ancillas and polarities, a post that is not the mirror of pre); (F3) T count, rotations and qubits "
        "at fixed CX.\n\n"
        "**Evaluation cost.** A verdict simulates pre and post on all 38 416 codes and judges the core once (measured at planning time: about 13-40 s "
        "and 1.5 GiB for the reference wrap); a `--full` evaluation is three verdicts plus builds and the T count (about 2.5 min). Superposed garbage "
        "(for instance Hadamards on the M space) multiplies the basis states between core and post; above 8 x 38 416 the verdict is `unsimulable` "
        "(a resource limit, not a statement about the circuit). Run every evaluation through `tools/run-capped`; never start more than two evaluations "
        "at a time.")
