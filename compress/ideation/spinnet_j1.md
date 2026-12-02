# Ideation: `spinnet_j1` / `step` (j_max = 1)

Inputs read: `compress/briefs/spinnet_j1/ideation.md`, `compress/specs/spinnet_j1-step.md`,
`compress/specs/spinnet_j1-structure.json`, oracle output. Exploration scripts: `scratch/proposer/j1_*.py`
(oracle Python API, nominal angles; no evaluations were run).

## Structure found with the oracle (applies to every family)

1. **Fixed XOR mask per class.** For every class s and every pair, partner = code XOR $M_s$ with
   $M_s=\sum_\ell 2^{\ell+8s_\ell}$ (one bit per inner link: `d[l]` if $s_\ell=0$, `d[8+l]` if $s_\ell=1$).
   Checked on all 376 pairs. A class pairs x with x XOR $M_s$ **iff both codes are valid** (0 valid-valid
   unpaired codes, 0 zero couplings). So a 3-CX "pivot ladder" (CX from a pivot bit p in $M_s$ onto the
   other three mask bits) turns every pair into a pair that differs in p only, and
   $U_s = \mathrm{ladder}^{-1}\,[\text{uniformly controlled } R_X(2\beta g(r)) \text{ on } p]\,\mathrm{ladder}$,
   with all rotations of one class commuting (same target, X axis, controls diagonal).
2. **Pair coordinates.** With the pivot ladder, the coupling on the pair set is a function of only
   $k_s=\log_2(\#\text{pairs})$ bits (3, 4, 5, 7 for 8-, 16-, 32-, 128-pair classes): the three
   relative-orientation parities $e$ of the moving links and the corner bits that are free in the class.
   Example class 15 (pivot `d[8]`): K = {4,5,6,7,9,10,11} (corner_lo + 3 parities), all 128 patterns used.
3. **Class predicate = AND of 8 to 12 raw literals (+ triangle zeros).** Everything outside the pair set
   that is valid must see angle 0. The bits constant on the pair set give a conjunction of 8 to 12 raw
   data literals (link level: `d[8+l]`=0 for $s_\ell=0$, `d[l]`=1 for $s_\ell=1$; corner: corner_lo=0 /
   corner_hi=0). For classes 0 and 15 that conjunction is exact; for the other 14 classes 20 to 96
   valid one-sided codes satisfy all literals (triangle rule fails on one side at a mixed corner) and must
   be zeroed through extra control bits or extra flag logic.
4. **Log-additive couplings.** Class 15: $g$ has 128 non-zero Walsh coefficients, but $\log|g|$ has
   only 13 (supports of size at most 3: one corner each), the sign has 4, and
   $|g| = 2^{a}\,3^{b/2}$ with integers $a\in[-1,3]$, $b\in[-5,0]$ (13 moduli).
5. $U_E$ is diagonal and linear in the bits on valid codes:
   $j(j+1) = \tfrac34\,d[\ell] + \tfrac54\,d[8+\ell]$ → 8 single-qubit phase rotations, 0 CX.

Lower bound for any "one parameter per pair" datapath: 376 independent angles in total
(sum of pairs over the 16 classes).

---

## F1-flagmux — flag-gated pivot multiplexor (most promising)

**Datapath.** Per class s, in the fixed order 0..15: (i) pivot ladder on $M_s$ (3 CX, partly cancelled
against the neighbouring class's ladder when the pivot is chosen on a link whose level bit does not
change between s and s+1); (ii) class flag f in one ancilla = AND of the class literals (rccx tree,
relative phases cancel in the mirrored uncompute since f is only ever used as a control);
(iii) Gray-code uniformly controlled $R_X$ on the pivot over the pair coordinates K (angles = Walsh
transform of $2\beta g$ read from `oracle.class_pairs`, angle-linear in β); triangle zeros handled
either by adding 1–2 extra K bits and solving the don't-care Walsh fill by LP (minimum L1), or by
AND-ing a per-corner triangle predicate into f; (iv) conditioning on f: for k ≤ 4 use
$M(\theta/2)\,CZ(f,p)\,M(-\theta/2)\,CZ(f,p)$ (cost $2^{k+1}+2$), for k ≥ 5 compute
$a_j = f\wedge K_j$ with k rccx and run the mux on the $a_j$ (cost $2^k+6k$; f = 0 then sees angle
$\theta(K{=}0)$, cancelled by one crx on $\bar f$ or zero by choosing K = 0 to be a non-pair pattern).
Then uncompute f, undo ladder. $U_E$: 8 phase gates.
**Refinement (same datapath): flag tree.** Literals group by which class bits they depend on
(link l: $s_l$; link t + corner (t,l): $s_t,s_l$; link r + corner (r,t): $s_r,s_t$; link b + corners
(b,r),(l,b): $s_b$ and neighbours). In the binary class order keep partial ANDs $A_1(s_l)$,
$A_2(s_l,s_t)$, $A_3(s_l,s_t,s_r)$ alive across consecutive classes: 72 rccx pairs instead of 112.

**Why it beats one ladder per pair.** The reference spends a 12-control mcx (≈66 CX) twice per pair
(≈130 CX × 376 pairs ≈ 50k CX). Here each pair costs about one CX in the mux; the class predicate is
paid once per class instead of once per pair.

**Expected cost (from the oracle numbers, not evaluated).** Mux: 376 CX (pure pair coordinates plus
triangle flags) to 1 048 CX (LP fill with extra K bits; per class 8/18/18/48/18/68/48/128/18/48/68/128/
48/128/128/128). Conditioning ≈ 300 CX, flags ≈ 430 CX (tree) to 670 CX (flat), ladders ≤ 96 CX.
Total ≈ 1.2k–2.1k CX, i.e. 20–35× below the 42 698 CX headline. Rotations ≈ 400–1 100 at ≈ 50–70 T
each at ε = 1e-6 → T ≈ 25k–70k (plus ≈ 4 T per rccx).

**Main correctness risk.** Missing a valid one-sided code in the flag (leak into an invalid code →
Gauss residual) — mitigate by checking the predicate against `oracle.codes` per class with
`--kind class --sigma s`; sign convention of the pair after the ladder (which member has p = 0) when
reading $g$; the $\theta(K{=}0)$ term of the $a_j$ trick; rccx phase cancellation requires that
nothing between compute and uncompute acts non-diagonally on the rccx controls (the pivot must not be
a control of the flag tree — it is not: the pivot is a moving link bit, flag literals are not).

---

## F2-expreg — computed coupling-index register + small multiplexor (T-first)

**Datapath.** Same pivot ladder and class flag as F1, but instead of a $2^{k}$-entry mux on the pair
coordinates, compute into a few ancillas an index of the coupling value and multiplex on that.
Specialised form: because $|g| = 2^{a}3^{b/2}$ is a product of corner factors, $a$ and $b$ are sums of
per-corner integer contributions (each a function of the corner's orientation parity and its J bit);
accumulate them with controlled increments into a 3-bit $a$ register and a 3-bit $b$ register, get the
sign from its 4-term Walsh form (two parities and one AND → one CCZ-type phase kicked onto the pivot
via CZ conjugation), then a mux over (a, b) with don't-care fill (13 used patterns out of 64), then
uncompute the registers. Generic form (for classes where the lattice is less regular): ESOP/QROM-style
lookup of a ⌈log2(#signed values)⌉ ≤ 5-bit index.

**Why it should help.** Rotation count per class falls from up to 128 (class 15) to ≈ 13–32, so
T drops by roughly 4–8× in the 32- and 128-pair classes (≈ 6k T saved in class 15 alone). CX is
roughly neutral: the increments (≈ 8–16 controlled adds, ≈ 100–250 CX with uncompute) cost about as
much as the 128-term mux they replace, and lose for the 8- and 16-pair classes, so apply it only to
classes 7, 11, 13, 14, 15 on top of F1.

**Main correctness risk.** Exact reconstruction of every coupling from (a, b, sign) at all three angle
pairs (the mux angles must be $2\beta\cdot 2^{a}3^{b/2}$ exactly, no rounding of the lattice); dirty
ancillas if the increment uncompute is not the exact mirror; with CX ranked first it may never improve
the archive key, only the T tiebreak.

---

## F3-valueflags — one flag per distinct coupling value, one crx each

**Datapath.** Pivot ladder per class; for each distinct signed coupling value v of the class (3 to 18),
compute $h_v$ = [class pair with coupling v] as a minimal ESOP over the pair coordinates (with the
don't-care codes and the class flag as a shared factor), apply crx($2\beta v$) from $h_v$ to the pivot,
uncompute $h_v$. Grouping by value exploits "at most 18 signed values per class"; cubes shared between
values (e.g. the same corner pattern with different orientation parities) are computed once.

**Why it could help.** Fewest arbitrary rotations of all families: 2 per distinct value, Σ = 2 × 135 =
270 rotations for the whole step (vs ≈ 400–1 100 in F1), so the lowest T. CX: 2 per value for the crx
plus the ESOP cost; for the 8-pair classes (3–5 values) this can match F1 (≈ 40–60 CX per class), for
class 15 (18 values over 7 coordinates) the ESOPs likely cost several hundred CX, more than F1's 128.

**Main correctness risk.** An ESOP that is correct on the pair set but fires on a valid one-sided
code; the 18 value predicates must be pairwise disjoint on valid codes; CX likely above F1 for the large
classes, so expect it to win only as a hybrid (F1 for classes 7, 11, 13, 14, 15; F3 for the rest) or on
the T tiebreak.

---

## Considered and dropped (one line each)

- Mux over all bits without a flag (don't-care Walsh fill only): minimal supports are 11–15 bits →
  $2^{11}$–$2^{15}$ CX per class, far worse than a flag.
- Controlled-SWAP of the pivot into an ancilla so only flagged states are rotated: the mux then
  rotates the |0> ancilla on unflagged states; any eigenstate trick leaves a K-dependent phase.
- Re-encoding the corner spins relative to the links (to make triangle rules literals): relative
  coordinates change under the moves, so partners stop being a fixed XOR mask and the ladder becomes
  conditional.
- Merging rotations of neighbouring classes: all 16 class factors overlap on the all-1/2 link codes and
  do not commute; only ladders and flag sub-products can be shared.
