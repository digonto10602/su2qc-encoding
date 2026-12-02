# Task specification: `spinnet_j1` / `step` (truncation j_max = 1)

## Task

Implement one first-order Trotter step $U=U_B(\beta)\,U_E(\alpha)$ (electric layer first) of the SU(2) plaquette with eight outer links at $j_{\max}=1$, exactly (up to one global phase) on every one of the 650 valid data codes, at $(\alpha,\beta)=(0.37,0.61)$ and, with the same gate skeleton (gate names and qubits; angles may differ), at (0.91, 0.23), (1.7, 1). The magnetic layer is DEFINED as the ordered product over 16 classes,

$$U_B(\beta)=U_{15}(\beta)\cdots U_1(\beta)\,U_0(\beta),\qquad U_s=e^{-i\beta H_s},\qquad s=s_b+2s_r+4s_t+8s_l,$$

class 0 acting first. Class $(s_b,s_r,s_t,s_l)$ moves inner link $\ell$ between the spins $s_\ell/2$ and $(s_\ell+1)/2$. The classes do not commute: **the order of the 16 factors is part of the target and may not be changed**, and the product is not the exponential of the sum (the distance between the two, the split error, is 0.6748 at $\beta=0.61$; it is a property of the target, reported next to every gate count, and no circuit can change it). Inside one class $H_s$ is a set of disjoint pairs of codes with real couplings (a matching), so $U_s$ is a set of independent two-level rotations; codes in no pair of the class are left unchanged by $U_s$. $U_E=\exp(-i\alpha\sum_\ell j_\ell(j_\ell+1))$ over the four inner links. Invalid data codes are don't-care inputs. Angles must be computed from `spec.alpha` / `spec.beta` and the oracle, never typed in.

## Registers

Spin-network register at j_max = 1 (two qubits per label, thermometer code 0 -> 00, 1 -> 01, 2 -> 11; qubit 0 is the least significant bit of a code).
- data `d[0..15]` (qubits 0-15): `d[l]` = [j_l >= 1/2] and `d[8+l]` = [j_l = 1] for the inner links l = 0..3 = b, r, t, l; `d[4+c]` = [floor(J_c) >= 1] and `d[12+c]` = [floor(J_c) = 2] for the corners c = 0..3. Corner c joins the inner links (p, n) = (l, b), (b, r), (r, t), (t, l); J_c is the spin to which they couple; whether J_c is integer or half-integer is fixed by the parity of 2 j_p + 2 j_n, so floor(J_c) is enough. Named sub-registers: `link_lo` = d[0..3], `corner_lo` = d[4..7], `link_hi` = d[8..11], `corner_hi` = d[12..15].
- outer `o[0..15]` (qubits 16-31): `o[k]` = [j_ok >= 1/2], `o[8+k]` = [j_ok = 1] for the eight outer links. Read-only: a gate may use an outer qubit as a control, never change it. The target does not depend on the outer links.
- ancillas: qubits 32 and up, from `Builder.alloc`, clean at the start, to be returned to |0>.
A change of an inner link by 1/2 flips one bit: `d[l]` for 0 <-> 1/2 (with `d[8+l]` = 0), `d[8+l]` for 1/2 <-> 1 (with `d[l]` = 1).

## Classes

| s | (s_b, s_r, s_t, s_l) | pairs | distinct signed couplings | distinct moduli |
|---|---|---|---|---|
| 0 | (0, 0, 0, 0) | 8 | 3 | 3 |
| 1 | (1, 0, 0, 0) | 8 | 5 | 5 |
| 2 | (0, 1, 0, 0) | 8 | 5 | 5 |
| 3 | (1, 1, 0, 0) | 16 | 10 | 10 |
| 4 | (0, 0, 1, 0) | 8 | 5 | 5 |
| 5 | (1, 0, 1, 0) | 8 | 3 | 3 |
| 6 | (0, 1, 1, 0) | 16 | 10 | 10 |
| 7 | (1, 1, 1, 0) | 32 | 12 | 10 |
| 8 | (0, 0, 0, 1) | 8 | 5 | 5 |
| 9 | (1, 0, 0, 1) | 16 | 10 | 10 |
| 10 | (0, 1, 0, 1) | 8 | 3 | 3 |
| 11 | (1, 1, 0, 1) | 32 | 12 | 10 |
| 12 | (0, 0, 1, 1) | 16 | 10 | 10 |
| 13 | (1, 0, 1, 1) | 32 | 12 | 10 |
| 14 | (0, 1, 1, 1) | 32 | 12 | 10 |
| 15 | (1, 1, 1, 1) | 128 | 18 | 13 |

## Circuit model

Gates `cx cz h p rz s sdg t tdg x z` and macros `ccx ccz ch cp crx crz rccx swap` with costs (CX, T, rotations): ccx (6, 7, 0), rccx (3, 4, 0), ccz (6, 7, 0), swap (3, 0, 0), ch (1, 2, 0), crz (2, 0, 2), crx (2, 0, 2), cp (2, 0, 3), cz (1, 0, 0). `Builder.alloc/free` for clean ancillas; `Builder.mcx` for 3 or more controls; native multi-controlled gates, unitaries and measurements are rejected; at most 62 qubits in total (32 register qubits + at most 30 ancillas: the exact simulator stores basis states in 64-bit keys).

## Correctness

`total_error` = block error + certified pruning bound + leak amplitude + span leak must be at most 1e-10 after one global phase, on all 650 valid data codes (this covers all 65250 physical states, because the target acts identically for every outer pattern and conserves the corner spins); the Gauss residual (amplitude outside the valid codes) at most 1e-10; the skeleton identical at the three angle pairs; the nominal evaluation within 300 s. The evaluator `su2plaq.j1.evaluate.evaluate_j1` is ground truth.

## Cost

Archive key $(\mathrm{CX},\,T_\varepsilon,\,\mathrm{depth}_{\rm CT},\,\mathrm{qubits})$, lexicographic, at the nominal angles; $T_\varepsilon=T_{\rm fixed}+\sum_rT_r$, each rotation measured with pygridsynth at $\varepsilon=1e-06$. MAP-Elites cells $(\lfloor8\log_2(\mathrm{CX}+1)\rfloor,\lfloor8\log_2(T_\varepsilon+1)\rfloor)$.

## Headline rule

The archive key counts T at the nominal angle pair. The number reported for this loop (the headline) is the valid entry with the smallest robust key (CX, T summed over 20 fixed random angle pairs, angle-linear first, depth_CT summed over the same pairs, qubits). A rewrite that only shifts rotation angles by constants to shorten the synthesis words at the nominal pair does not improve the headline; an angle with a constant term is ranked behind an otherwise equal angle-linear program. Every headline is reported together with the split error of the target.

## Tools

`tools/run-capped python -m su2plaq.j1.compress.loop candidate <program.py> --trial` (one verdict at the nominal angles, T estimate; about 5 s per 50000 CX) or `--full`; `--kind class --sigma s` checks a program on ONE class factor (a diagnostic: it tells you which factor is wrong; only the step is archived).
`python -m su2plaq.j1.compress.oracle --encoding spinnet_j1 --kind step [--pairs s] [--codec] [--column j] [--element i j]` prints the pairs and couplings of a class, the register description, target entries. Programs may import `su2plaq.j1.compress.oracle`, `su2plaq.j1.compress.builder` and `numpy`, nothing else from the project.

Program contract: ONE file `compress/programs/<encoding>/<family>/NNN-slug.py` whose docstring starts with `SUMMARY: ...` followed by at most 3 `DISCOVERY: ...` lines, with `FAMILY = "..."`, `PARENT = "..." | None` and `def build(spec) -> Builder` (`from su2plaq.j1.compress.builder import Builder`). `build` must handle `spec.kind == "step"`; handling `"class"` (`spec.sigma` = s) as well is recommended.
