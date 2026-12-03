# Report 475 — audit 316 cleanup (METHODS §14.11(f), §14.12(d), §14.13(a),(c); new unit file)

- Date: 2026-12-03. Commit: `bf2ebde` plus uncommitted `docs/METHODS.md` and `tests/unit/test_j1_wrap_exactness_unit.py`.
- Prompt in force: `prompts/504-jmax1-m15-lsh-compression.md` (LSH track). Mode: step.
- Related: `reports/audits/316` (N1, N2, N3, N6), `reports/audits/314` (N1), `reports/audits/315` (N1), `reports/tests/474`.
- Raw numbers: `results/tester/475-audit-316-cleanup.json`; scripts `scratch/tester/{gf2_316,mutant_316,masks_314}.py` (deterministic, no seeds).

## Commands
```
tools/pytest-safe -n 4 tests/unit/test_j1_wrap_exactness_unit.py       # 8 passed, 18.5 s
tools/pytest-safe -n 6 -q tests/unit                                    # 1511 passed, 483 s
tools/pytest-safe -n 4 --collect-only -q tests/acceptance               # 605 collected, clean
python tools/check_lock.py; ~/.claude/bin/acceptance-check              # LOCK OK; PASS (matches acceptance-v26)
python scratch/tester/gf2_316.py; python scratch/tester/mutant_316.py; python scratch/tester/masks_314.py
git diff docs/METHODS.md
```

## Results
| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| new unit file | 8 pass | 8 passed | - | PASS |
| unit suite (regression) | all pass | 1511 passed (1503 + 8) | - | PASS |
| acceptance collect | clean | 605 collected; no file under tests/acceptance changed; lock OK; acceptance-check PASS | - | PASS |
| $\sum_cY_c=\sum_cJ_c$ on 650 codes, from register bits (independent of the test: $Y_c$ = low+high thermometer bit of leg 1, $J_c$ from labels) | exact | True; also $\sum Y=\sum Z$ and $Y_c+Z_c=2J_c$ per corner; 498 codes have a half-integer single $J_c$ | exact | PASS |
| $G=\sum_c[Y_c=1]\equiv\sum_cJ_c\pmod 2$ | exact | True on 650 codes | exact | PASS |
| span claim over GF(2) (650 codes; $W$ = span of 16 spin-network bits + indicators of the $J$ tuples, $\dim W=310$) | 6 | affine span of the 24 register bits (with the constant): $\dim(S\cap W)=6$ ($\dim S=21$, $\dim(S+W)=325$). Linear span without the constant: 5. Without G (spin-network bits + constant only): 5 | exact | PASS (wording note W1) |
| masks claim (audit 314 N1): 19 144 patterns, 647 795 mask pairs, 65 250 physical states, strictly larger for 18 831 patterns | as in METHODS | recomputed from `_blocks(LSHJ1())` and `physical_codes()`: 19 144; 647 795; 65 250; 18 831 (true set always a subset) | exact | PASS |
| $V_{ab}$ between different $J$ tuples (step target) | 0 | $\max=0.0$; all 650 diagonal entries non-zero | exact | PASS |
| numbers in §14.13(a): 812, 1 316, 978, 42 qubits, 321 rot, $T_{\rm fixed}=538$, key (978, 413 842, 0, 1 024 825, 42), $\bar T=20\,692.1\pm17.2$, $T(10^{-6})=20\,760$, error $4.75\times10^{-13}$ (block $2.8\times10^{-14}$, pruning $4.5\times10^{-13}$), 4 rounds, 10 sessions, `max_rounds`, commit 75f605b, seed 1 316 / 21 092.1 / 42 q, native gain 338, overhead 166 (16.97 %), 98.09 %, 73.02 %, 120/20 692 = 0.58 % | match `results/j1/lsh/compressed.json` | all match | $10^{-3}$ rel. | PASS |
| numbers in §14.12(d): step total $3.06\times10^{-11}$, $\varepsilon_c=2.08\times10^{-11}$, gauss bound $1.22\times10^{-10}$ (22.3 % above $10^{-10}$), core residual 0.0, `ok` | match `results/j1/kslink/step.json` | match | - | PASS |
| only §14.11–14.13 changed | 4 hunks | hunks in 14.11(f), 14.12(d), 14.13(a), 14.13(c) (+ new paragraph) | - | PASS |

## Negative tests: would they fail on a broken evaluator
Read: every negative test asserts `not r.valid`, `r.verdict is not None` (so it fails for a real error, not a build or contract failure), and `total_error > 1e-3`; positives assert `reason == "ok"` and `total_error <= 1e-10`. The variant text is inserted into the reference wrap with `assert text.count(old) == 1`, so it is really built. Measured errors with the production evaluator:

| variant | production error |
|---|---|
| reference | $2.7\times10^{-13}$ valid |
| link-wire S before, S$^\dagger$ after | 1.33 invalid |
| corner-wire S before, S$^\dagger$ after | $2.5\times10^{-13}$ valid |
| corner-wire S after only | 0.861 invalid |
| link bit CX-copied to spare across the core | 1.878 invalid |
| corner bit CX-copied across the core | valid (`ok`) |

Mutation test (in `scratch/`, no production file touched): a copy of `evaluate_j1` with the block error computed with one fitted phase per $J$-sector instead of one global phase. Result: the "corner S after only" case becomes valid ($2.7\times10^{-13}$), so `test_a_corner_dependent_phase_after_the_core_only_is_invalid` fails on that mutant (it catches it). The other variants give identical verdicts under the mutant, as they should. The garbage-restoration check is covered by the link-copy test (error 1.878).

## Notes (none blocking)
- W1 (wording, §14.13(c) new paragraph): "the span of the 24 register bits meets ... in 6 dimensions" is true for the affine span (constant included; the constant is a function of $J$). For the pure linear span of the 24 bits it is 5 (G plus the 4 link parities; the constant is the 6th in the affine count). Suggest "(with the constant function)".
- W2 (editorial, §14.11(f)): the rewritten paragraph still ends with the old sentence fragment "the circuit with the outer register (77 qubits) is not simulated — ... (M14-E2)." after "(changes the M13 code hash; timing as in prompts/502 §8).", which is a duplicate of the sentence that was in the paragraph before. Looks like a leftover from the edit (guess).
- W3 (precision, §14.13(c)): "iff $\theta$ and $g$ are constant (up to that global phase) on every group" — exactly, $e^{i(\theta_a-\theta_b)}$ must equal a common phase on each edge of the support graph; since all 650 diagonal entries of $V$ are non-zero that common phase is 1, so $\theta$ is constant per connected component and the global-phase qualifier is not needed. The measured statement (zero amplitude between different $J$ tuples) is correct.
- Not tested here: the claim that `physical` mode would be over-strict but never accept a wrong circuit is taken from audit 314 (the logic is sound: a submatrix norm is at most the larger-block norm), not run.

## Verdict
PASS. 8/8 new tests, 1511/1511 unit tests, acceptance collection clean (605), lock intact. No failures; 0 pending relevant to this step.
