"""Proposer-facing texts of the j_max = 1 loop (prompts/501 §6): register description, task specification.  Unhashed (decides no verdict).
Every number is computed from the oracle / the builder tables; none is typed in."""
from __future__ import annotations

import numpy as np

from su2plaq.j1.compress import registry

CANDIDATE_CMD = "tools/run-capped python -m su2plaq.j1.compress.loop candidate"
ORACLE_CMD = "python -m su2plaq.j1.compress.oracle"


def register_text(spec) -> str:
    if spec.encoding != "spinnet_j1":
        raise ValueError(f"no register text for {spec.encoding!r}")
    return (
        "Spin-network register at j_max = 1 (two qubits per label, thermometer code 0 -> 00, 1 -> 01, 2 -> 11; qubit 0 is the least "
        "significant bit of a code).\n"
        "- data `d[0..15]` (qubits 0-15): `d[l]` = [j_l >= 1/2] and `d[8+l]` = [j_l = 1] for the inner links l = 0..3 = b, r, t, l; "
        "`d[4+c]` = [floor(J_c) >= 1] and `d[12+c]` = [floor(J_c) = 2] for the corners c = 0..3. Corner c joins the inner links "
        "(p, n) = (l, b), (b, r), (r, t), (t, l); J_c is the spin to which they couple; whether J_c is integer or half-integer is fixed "
        "by the parity of 2 j_p + 2 j_n, so floor(J_c) is enough. Named sub-registers: `link_lo` = d[0..3], `corner_lo` = d[4..7], "
        "`link_hi` = d[8..11], `corner_hi` = d[12..15].\n"
        "- outer `o[0..15]` (qubits 16-31): `o[k]` = [j_ok >= 1/2], `o[8+k]` = [j_ok = 1] for the eight outer links. Read-only: a gate may "
        "use an outer qubit as a control, never change it. The target does not depend on the outer links.\n"
        "- ancillas: qubits 32 and up, from `Builder.alloc`, clean at the start, to be returned to |0>.\n"
        "A change of an inner link by 1/2 flips one bit: `d[l]` for 0 <-> 1/2 (with `d[8+l]` = 0), `d[8+l]` for 1/2 <-> 1 (with `d[l]` = 1).\n")


def class_table(spec) -> str:
    from su2plaq.j1.compress import oracle

    rows = ["| s | (s_b, s_r, s_t, s_l) | pairs | distinct signed couplings | distinct moduli |", "|---|---|---|---|---|"]
    for s, sig in enumerate(oracle.class_order()):
        v = np.array([p[2] for p in oracle.class_pairs(spec, s)])
        rows.append(f"| {s} | {sig} | {len(v)} | {len(set(np.round(v, 10)))} | {len(set(np.round(np.abs(v), 10)))} |")
    return "\n".join(rows)


def spec_text(spec) -> str:
    from su2plaq.compress.builder import BASIS, MACRO_COST, MACROS
    from su2plaq.j1.compress import loop, oracle

    enc = registry.get(spec.encoding)
    n = len(enc.inner_codes())
    alts = ", ".join(f"({a:g}, {b:g})" for a, b in spec.alt_angles)
    costs = ", ".join(f"{m} ({c[0]}, {c[1]}, {c[2]})" for m, c in MACRO_COST.items() if m in MACROS or m == "cz")
    tool = f"--encoding {spec.encoding} --kind {spec.kind}"
    se = loop.split_error(spec.beta)
    return (
        f"# Task specification: `{spec.encoding}` / `{spec.kind}` (truncation j_max = 1)\n\n"
        "## Task\n\n"
        "Implement one first-order Trotter step $U=U_B(\\beta)\\,U_E(\\alpha)$ (electric layer first) of the SU(2) plaquette with eight outer "
        f"links at $j_{{\\max}}=1$, exactly (up to one global phase) on every one of the {n} valid data codes, at "
        f"$(\\alpha,\\beta)=({spec.alpha:g},{spec.beta:g})$ and, with the same gate skeleton (gate names and qubits; angles may differ), at "
        f"{alts}. The magnetic layer is DEFINED as the ordered product over 16 classes,\n\n"
        "$$U_B(\\beta)=U_{15}(\\beta)\\cdots U_1(\\beta)\\,U_0(\\beta),\\qquad U_s=e^{-i\\beta H_s},\\qquad s=s_b+2s_r+4s_t+8s_l,$$\n\n"
        "class 0 acting first. Class $(s_b,s_r,s_t,s_l)$ moves inner link $\\ell$ between the spins $s_\\ell/2$ and $(s_\\ell+1)/2$. The classes "
        "do not commute: **the order of the 16 factors is part of the target and may not be changed**, and the product is not the "
        f"exponential of the sum (the distance between the two, the split error, is {se:.4f} at $\\beta={spec.beta:g}$; it is a property of "
        "the target, reported next to every gate count, and no circuit can change it). Inside one class $H_s$ is a set of disjoint pairs of "
        "codes with real couplings (a matching), so $U_s$ is a set of independent two-level rotations; codes in no pair of the class are "
        "left unchanged by $U_s$. $U_E=\\exp(-i\\alpha\\sum_\\ell j_\\ell(j_\\ell+1))$ over the four inner links. Invalid data codes are "
        "don't-care inputs. Angles must be computed from `spec.alpha` / `spec.beta` and the oracle, never typed in.\n\n"
        f"## Registers\n\n{register_text(spec)}\n"
        f"## Classes\n\n{class_table(spec)}\n\n"
        f"## Circuit model\n\nGates `{' '.join(sorted(BASIS))}` and macros `{' '.join(sorted(MACROS))}` with costs (CX, T, rotations): {costs}. "
        "`Builder.alloc/free` for clean ancillas; `Builder.mcx` for 3 or more controls; native multi-controlled gates, unitaries and "
        f"measurements are rejected; at most {spec.peak_qubit_cap()} qubits in total (32 register qubits + at most "
        f"{spec.peak_qubit_cap() - enc.n_data - enc.n_outer} ancillas: the exact simulator stores basis states in 64-bit keys).\n\n"
        f"## Correctness\n\n`total_error` = block error + certified pruning bound + leak amplitude + span leak must be at most "
        f"{spec.tol_err:g} after one global phase, on all {n} valid data codes (this covers all 65250 physical states, because the target "
        f"acts identically for every outer pattern and conserves the corner spins); the Gauss residual (amplitude outside the valid "
        f"codes) at most {spec.tol_gauss:g}; the skeleton identical at the three angle pairs; the nominal evaluation within "
        f"{spec.eval_budget_s:g} s. The evaluator `su2plaq.j1.evaluate.evaluate_j1` is ground truth.\n\n"
        "## Cost\n\n"
        f"Archive key $(\\mathrm{{CX}},\\,T_\\varepsilon,\\,\\mathrm{{depth}}_{{\\rm CT}},\\,\\mathrm{{qubits}})$, lexicographic, at the nominal "
        f"angles; $T_\\varepsilon=T_{{\\rm fixed}}+\\sum_rT_r$, each rotation measured with pygridsynth at $\\varepsilon={spec.eps:g}$. "
        f"MAP-Elites cells $(\\lfloor{spec.cell_k}\\log_2(\\mathrm{{CX}}+1)\\rfloor,\\lfloor{spec.cell_k}\\log_2(T_\\varepsilon+1)\\rfloor)$.\n\n"
        f"{loop.HEADLINE_RULE_SECTION}\n"
        "## Tools\n\n"
        f"`{CANDIDATE_CMD} <program.py> --trial` (one verdict at the nominal angles, T estimate; about 5 s per 50000 CX) or `--full`; "
        "`--kind class --sigma s` checks a program on ONE class factor (a diagnostic: it tells you which factor is wrong; only the step is "
        "archived).\n"
        f"`{ORACLE_CMD} {tool} [--pairs s] [--codec] [--column j] [--element i j]` prints the pairs and couplings of a class, the "
        "register description, target entries. Programs may import `su2plaq.j1.compress.oracle`, `su2plaq.j1.compress.builder` and "
        "`numpy`, nothing else from the project.\n\n"
        "Program contract: ONE file `compress/programs/<encoding>/<family>/NNN-slug.py` whose docstring starts with `SUMMARY: ...` "
        "followed by at most 3 `DISCOVERY: ...` lines, with `FAMILY = \"...\"`, `PARENT = \"...\" | None` and `def build(spec) -> Builder` "
        "(`from su2plaq.j1.compress.builder import Builder`). `build` must handle `spec.kind == \"step\"`; handling `\"class\"` "
        "(`spec.sigma` = s) as well is recommended.\n")
