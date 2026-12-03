# Tester report 470: M16 step 16.10 direct check, audit 315 notes N2, N3, N4

- Date: 2026-12-03
- Git commit: ce24cb3 (working tree dirty: builder changes uncommitted, see below)
- Prompt in force: `prompts/503-jmax1-m16-kslink-general.md` (step 16.10, section 7 item 1)
- Mode: step
- Related: reports/tests/466, reports/tests/469, reports/audits/315
- Raw logs and numbers: `results/tester/470/` (`unit.log`, `acc_m16.log`, `lock.log`, `n3n4.log`, `negctl.log`, `fresh_chunk7.log`, `summary.json`, the two helper scripts)

## Commands
```
tools/pytest-safe -n 8 tests/unit                       # 1479 passed, 456 s
tools/pytest-safe -n 4 tests/acceptance/m16             # 55 passed, 194 s
pytest --collect-only -q tests/acceptance               # 605 collected
python tools/check_lock.py && ~/.claude/bin/acceptance-check
tools/run-capped python scripts/m16_direct_check.py --chunks 7 --jobs 1 --cache <scratch> --out <scratch>   # fresh chunk, cache bypassed
tools/run-capped python results/tester/470/n3n4.py      # N3/N4 + bit-identity of UE, UB, step verdicts
tools/run-capped python results/tester/470/negctl.py    # negative controls
```

## Results

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| unit suite | all pass (builder: 1479) | 1479 passed, 0 failed | none | PASS |
| acceptance m16 | 55/55 | 55 passed | none | PASS |
| collect-only acceptance | 605, clean | 605 | exact | PASS |
| check_lock / acceptance-check | pass | LOCK OK; PASS (acceptance-v26) | none | PASS |
| N3: production UE, UB, step targets accepted | verdict dicts identical to `results/j1/kslink/{UE,UB,step}.json` (all fields except `seconds`) | 0 differing fields for each; total_error $4.97\times10^{-16}$, $2.3243\times10^{-11}$, $3.0568\times10^{-11}$ | bit-equal | PASS |
| N3: target with a $J_c$-changing entry refused | ValueError | ValueError for entry $10^{-3}$, $10^{-12}$ and $10^{-300}$ | exact | PASS |
| N3: largest $J_c$-changing entry of the production step target | 0 | 0.0 | exact | PASS (see note 1) |
| N4: scratch register short | ValueError | ValueError for 0, 5 and 12 scratch qubits | exact | PASS |
| fresh chunk 7 vs cached chunk 7 | identical | key equal, `keys`, `cols` equal, amplitudes max diff 0.0, 31 782 amplitudes, dropped $4.452\times10^{-11}$ both; wall 219 s vs 207 s | bit-equal | PASS |
| negative control, one rz angle +$10^{-6}$ in a copy | key changes, error $\approx5\times10^{-7}$ | key `d86dbd...` -> `48663e...`; error $5.000007\times10^{-7}$, leak $1.66\times10^{-5}$ | order $10^{-7}$ | PASS |
| negative control, target with $\beta\to-\beta$ on the true chunk 7 | large error | $1.453$ (true target: $3.369\times10^{-12}$) | $>10^{-3}$ | PASS |
| `direct_check.json` internal consistency | chunk max $\le$ error $\le$ quadrature | $3.369\times10^{-12}\le3.4198\times10^{-12}\le1.4515\times10^{-11}$; leak 0; dropped quadrature $1.836\times10^{-10}$; error + leak $\le10^{-10}$; error $\le$ layered $3.057\times10^{-11}$ | plan: error + leak $\le10^{-10}$ | PASS |
| working tree after tests | no tracked spinnet/cert file rewritten | `git status` shows only the builder's 5 paths plus `results/tester/470/` | none | PASS |

## Review of `scripts/m16_direct_check.py`

1. Independence of the reference. The circuit under test is `kslink_circuits.build_step`, which contains `basis_change` built from gates. The reference $T_{\rm ref}^{\mathsf T}(V\otimes 1)T_{\rm ref}$ uses `kslink_evaluate.frame_table()`, which is a Clebsch-Gordan table from `su2.algebra`. It uses no circuit gates, so it is independent of the circuit. `frame_table` is also what the production evaluator uses, so it is not independent of the layered verdict, and the direct check is a cross-check of the layering rather than of the reference. The builder's unit test `test_reference_matches_independent_electric_reference` compares the columns to `tests/acceptance/m16/_ref.reference_columns` (independent) to $10^{-9}$, and the sign-flipped control exceeds $10^{-3}$. Good.
2. Frame-code decoding (`frame_matrix`). It uses `CORNER_WIRES`, `KAPPA_WIRE`, `CORNER_INNER` of the production code and builds a bijection (label, $\kappa$) on 38 416 frame codes (unit test asserts uniqueness). A wrong decoding would make the lift raise or the error be of order one. The $\beta\to-\beta$ control gives 1.45, so the check is sensitive. An error of $3.4\times10^{-12}$ at all 38 416 codes cannot occur with a wrong decoding. Sound.
3. Spectral norm. Per chunk the dense Gram matrix of a $38\,416\times2048$ block is used (exact), over all chunks ARPACK (`svds`, fixed `v0` seed 20261203) clamped into [max chunk, quadrature sum]. The bracket is rigorous for column blocks: $\max_i\|E_i\|\le\|E\|\le\sqrt{\sum_i\|E_i\|^2}$. The result $3.4198\times10^{-12}$ sits inside, close to the lower end. The common phase comes from the overlap with the reference, which is a valid upper bound on the minimum over phases. The phase found is $1-5\times10^{-15}i$, i.e. no phase freedom was used.
4. Cache key. SHA-256 of format tag, circuit digest (gate names, qubits, parameters by `repr` of float, global phase, qubit count), the 2048 input codes, the sparse-sim source text, cap, numpy and qiskit versions. `sparse_sim.py` imports only `heapq`, `dataclasses` and numpy, so no other source file can change the simulation without being in the key. The reference is not cached. The negative control shows the key changes under a $10^{-6}$ change of one angle and that the error would then be visible. Gap (minor): the key records the source of the simulator but not scipy and not the machine; neither enters the simulation. Adequate.
5. Dropped bound and leak. The dropped amplitudes are missing from $M$ and so are already inside the measured error. The error ($3.4\times10^{-12}$) being below the bound ($1.84\times10^{-10}$) is consistent with the bound being a worst case. Frobenius $4.07\times10^{-10}$ over 38 416 columns agrees with a per-column error of about $2\times10^{-12}$.

## Notes (not failures)
1. N3 is strict: any nonzero entry of $V$ between two different $J$ vectors is refused, including rounding noise. The production UE, UB and step targets have exactly 0 there, so this is not a problem today. A future target made by a matrix exponential on a non-block-diagonal basis could be refused by rounding noise; a tolerance would then be a decision for the planner.
2. For 13 scratch qubits on an empty circuit `split_layers` still raises ValueError, but for "does not start with T"; the size check itself is only exercised with 0, 5 and 12. The builder's unit test covers the same.
3. `direct_check.json` has `git_dirty: true` and `step_json_commit` 8a2065c. It is a trial file; the plan's clean-commit rule means the builder should re-assemble it on the clean commit (cache valid, about 30 s).
4. Only chunk 7 was recomputed (219 s, 0.29 GiB, as the plan says) and it is bit-identical to the cache. Chunks 0 to 6 and 8 to 18 are trusted from the cache; their keys and the 19 per-chunk errors (all $3.2$ to $3.4\times10^{-12}$) are consistent.

## Failures
None.

VERDICT: PASS
