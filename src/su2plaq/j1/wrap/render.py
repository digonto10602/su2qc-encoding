"""Proposer-facing texts of the wrap loop (prompts/504 §4, §5; METHODS §14.11, §14.13): register description, task specification, brief note.
Unhashed (decides no verdict or metric).  Every number is computed from the encoding, the oracle or the builder tables; none is typed in."""
from __future__ import annotations

CANDIDATE_CMD = "tools/run-capped python -m su2plaq.j1.wrap.loop candidate"
HEADLINE_RULE_SECTION = (
    "## Headline rule\n\n"
    "The archive key counts T at the nominal angle pair. The number reported for this loop (the headline) is the valid entry with the smallest "
    "robust key (CX, T summed over 20 fixed random angle pairs, angle-linear first, depth_CT summed over the same pairs, qubits). A rewrite "
    "that only shifts rotation angles by constants to shorten the synthesis words at the nominal pair does not improve the headline. Every "
    "headline is reported together with the split error of the target and with three CX numbers: the core, the wrapped core (the seed) and the "
    "headline; `native_gain_cx` = wrapped - headline, `overhead_cx` = headline - core.\n")


def register_text(spec) -> str:
    from su2plaq.j1.wrap import oracle, registry

    if spec.encoding != "lsh_j1":
        raise ValueError(f"no register text for {spec.encoding!r}")
    rt = oracle.reference_transcoder()
    enc = registry.get(spec.encoding)
    sites = "; ".join(f"`site{c}` = d{list(dict(registry.info(spec.encoding).registers)[f'site{c}'])}" for c in range(4))
    return (
        f"LSH register at j_max = 1: {enc.n_data} data qubits `d[0..{enc.n_data - 1}]`, no outer register (the target is the same for every "
        "outer pattern and a wrap touches no outer qubit; a circuit with a register `o` is rejected), ancillas from `Builder.alloc`, clean at "
        "the start and at the end. Qubit 0 is the least significant bit of a code.\n"
        "- Loop numbers (flux cap N <= 2 per leg, thermometer code 0 -> 00, 1 -> 01, 2 -> 11). The 'in' site of corner c = 0..3 has loop "
        "numbers (X, Y, Z) = (l_pn, l_nv, l_vp): `d[3c+k]` = [l_k >= 1] and `d[12+3c+k]` = [l_k = 2] for k = 0, 1, 2 = X, Y, Z. "
        "N_p = Z + X and N_n = X + Y are the fluxes of the two inner links at the corner, N_v = Y + Z = 2 J_c. The Abelian Gauss law ties "
        "N_p(c) = N_n(c - 1) (the Z pair of a site repeats the X pair of the previous one). "
        f"Named sub-registers: {sites}.\n"
        f"- Valid codes: {len(oracle.codes(spec))} of 2^{enc.n_data}; every other code is a don't-care input.\n"
        "- Core: `Builder.core(wires)` appends the pinned spin-network step circuit (the result of the M13 loop) with its data qubit s on "
        "`wires[s]` (16 distinct data qubits) and its own ancillas on fresh ancillas that are free afterwards. It expects the spin-network "
        "code of the label: link low bits [j_l >= 1/2] at s = 0..3 (l = b, r, t, l), corner low bits [floor J_c >= 1] at s = 4..7, link high "
        "bits [j_l = 1] at s = 8..11, corner high bits [floor J_c = 2] at s = 12..15 (`oracle.core_codes`); the other eight data qubits may hold "
        "anything that is a function of the corner spins.\n"
        f"- Reference transcoder (the M14 construction, {len(rt['ops'])} gates, `oracle.reference_transcoder()`): maps the LSH code to the "
        f"spin-network code on the wires SN_WIRE = {list(rt['sn_wire'])} and leaves the spare wires {list(rt['spare'])} in |0>, with one ancilla; "
        "every gate (x, cx, ccx, rccx) is its own inverse, so the inverse is the reversed list.\n")


def spec_text(spec) -> str:
    from su2plaq.compress.builder import BASIS, MACRO_COST, MACROS
    from su2plaq.j1.compress.loop import split_error
    from su2plaq.j1.wrap import registry

    enc = registry.get(spec.encoding)
    n = len(enc.inner_codes())
    alts = ", ".join(f"({a:g}, {b:g})" for a, b in spec.alt_angles)
    costs = ", ".join(f"{m} ({c[0]}, {c[1]}, {c[2]})" for m, c in MACRO_COST.items() if m in MACROS or m == "cz")
    return (
        f"# Task specification: `{spec.encoding}` / `{spec.kind}` (truncation j_max = 1, wrap of the pinned core)\n\n"
        "## Task\n\n"
        "Implement one first-order Trotter step $U=U_B(\\beta)\\,U_E(\\alpha)$ of the SU(2) plaquette in the LSH loop-number register, "
        f"exactly (up to one global phase) on every one of the {n} valid data codes, at "
        f"$(\\alpha,\\beta)=({spec.alpha:g},{spec.beta:g})$ and, with the same gate skeleton (gate names and qubits; angles may differ), at {alts}. "
        "The target is the one of the spin-network step (the 16 class factors in the fixed order $s=0..15$; the order is part of the target) in "
        f"the same label order; the split error of the target is {split_error(spec.beta):.4f} at $\\beta={spec.beta:g}$ and no circuit can change it. "
        "The reference solution is  pre . core . post  with the M14 transcoder as pre and its inverse as post; the core is one macro, "
        "`Builder.core(wires)`, and you may also not call it at all (a native circuit). Every candidate is judged as a WHOLE step.\n\n"
        f"## Registers\n\n{register_text(spec)}\n"
        "## What a wrap must satisfy\n\n"
        "If pre maps the code of label $a$ to $e^{i\\theta_a}|{\\rm sn}(a)\\rangle_{\\rm wires}|g_a\\rangle_{\\rm rest}$ and post = pre$^{-1}$, then "
        "post . core . pre equals the target on the code space when $g_a$ and $\\theta_a$ are functions of the corner spins "
        "$(J_0,\\dots,J_3)$ only: every class factor conserves each $J_c$, so garbage or a phase that depends on a corner spin is restored "
        "unchanged. Garbage or a phase that depends on a LINK spin is not allowed (the core changes link spins). So a wrap need not be an exact "
        "transcoder (for instance it need not uncompute a bit that is a function of the corner spins), and a correct transcoder is not enough "
        "(post and the wire order matter). Only the whole-step verdict decides.\n\n"
        f"## Circuit model\n\nGates `{' '.join(sorted(BASIS))}` and macros `{' '.join(sorted(MACROS))}` with costs (CX, T, rotations): {costs}. "
        "`Builder.alloc/free` for clean ancillas; `Builder.mcx` for 3 or more controls; native multi-controlled gates, unitaries and measurements "
        f"are rejected; at most {spec.peak_qubit_cap()} qubits in total ({enc.n_data} data qubits + at most {spec.peak_qubit_cap() - enc.n_data} "
        "ancillas; the core needs some of them while it runs).\n\n"
        f"## Correctness\n\n`total_error` = block error + certified pruning bound + leak amplitude + span leak at most {spec.tol_err:g} after one global "
        f"phase on all {n} valid data codes (method inner_span), the Gauss residual at most {spec.tol_gauss:g}, the skeleton identical at the three "
        f"angle pairs, the nominal evaluation within {spec.eval_budget_s:g} s. The evaluator `su2plaq.j1.evaluate.evaluate_j1` is ground truth.\n\n"
        "## Cost\n\n"
        f"Archive key $(\\mathrm{{CX}},\\,T_\\varepsilon,\\,\\mathrm{{depth}}_{{\\rm CT}},\\,\\mathrm{{qubits}})$, lexicographic, at the nominal angles; "
        f"$T_\\varepsilon=T_{{\\rm fixed}}+\\sum_rT_r$, each rotation measured with pygridsynth at $\\varepsilon={spec.eps:g}$. The core calls of a "
        "circuit are counted by the evaluator from the circuit; the core itself is installed by the evaluator and cannot be replaced by a program.\n\n"
        f"{HEADLINE_RULE_SECTION}\n"
        "## Tools\n\n"
        f"`{CANDIDATE_CMD} <program.py> --trial` (one verdict at the nominal angles) or `--full`; `--kind class --sigma s` or `--kind UE` check "
        "a program on a smaller target (a diagnostic; only the step is archived). Programs may import `su2plaq.j1.wrap.oracle` (labels, codes, "
        "core_codes, corner_spins, target, reference_transcoder), `su2plaq.j1.wrap.builder` and `numpy`, nothing else from the project.\n\n"
        "Program contract: ONE file `compress/programs/lsh_j1/<family>/NNN-slug.py` whose docstring starts with `SUMMARY: ...` followed by at most "
        "3 `DISCOVERY: ...` lines, with `FAMILY = \"...\"`, `PARENT = \"...\" | None` and `def build(spec) -> Builder` "
        "(`from su2plaq.j1.wrap.builder import Builder`). `build` must handle `spec.kind == \"step\"`.\n")


def brief_note(summary: dict | None = None) -> str:
    """The note at the end of every brief: what is open, the conserved-spin rule, the three numbers (when known)."""
    nums = ("Numbers so far (CX): core {core_cx}, wrapped core = seed {wrapped_cx}, best archived {headline_cx}; native_gain_cx = "
            "{native_gain_cx}, overhead_cx = {overhead_cx}. ".format(**summary)) if summary else "No wrapped entry is archived yet. "
    return (
        "**Wrap note (prompts/504).** The core is already the compressed spin-network step; what is open is the wrap around it (the two "
        "transcoders are about a third of the CX of the reference wrap) and any native piece that does not need the core's register layout. "
        + nums +
        "The rule that makes a wrap exact: if pre maps the code of a label to a phase times the spin-network code on the 16 core wires times "
        "garbage, and post is the inverse of pre, the whole is exact when the garbage and the phase depend on the corner spins J_0..J_3 only (every "
        "class factor conserves them) and on no link spin. Directions: (F1) a cheaper exact transcoder (in-place arithmetic on the thermometer "
        "bits, relative-phase Toffolis inside compute/uncompute pairs, sharing between the four sites); (F2) a relaxed wrap that keeps functions "
        "of the corner spins, with your own choice of the 16 core wires and polarities; (F3) ancilla / depth trade-offs and native pieces. Memory: "
        "run every evaluation through `tools/run-capped`; never start more than two evaluations at a time.")
