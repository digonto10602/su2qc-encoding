# Tester report 463 — M13 loop.py: chunked robust builds, round resume, stop_state round filter

- Date: 2026-12-02. Commit: 261ce1b (+ uncommitted working tree: `src/su2plaq/j1/compress/loop.py`, `tests/unit/test_j1_compress_loop_unit.py`). Plan in force: prompts/501 (M13). Mode: step.
- Related: reports/tests/462 (last full), reports/benchmarks/308. Raw outputs: `results/tester/463/` (hashes.txt, unit.txt, acc_m13.txt, equivalence.{py,txt,json}, acceptance_check.txt).

## Commands
```
PYTHONPATH=src python -c "registry.code_hash('spinnet_j1'); compress.provenance.code_hash()"      # results/tester/463/hashes.txt
git diff --stat -- src
tools/pytest-safe -n 3 tests/unit/test_j1_compress_loop_unit.py tests/unit/test_j1_compress_unit.py
tools/pytest-safe -n 3 -m "not slow" tests/acceptance/m13
tools/run-capped python results/tester/463/equivalence.py       # scratch copy: scratch/t463/{compress,results/compress}
python tools/check_lock.py && ~/.claude/bin/acceptance-check ; pytest --collect-only -q tests/acceptance
```

## Results
| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| `code_hash('spinnet_j1')` | e5412ae9…94082 | e5412ae996aa8434551b71d4cfa2a906695be19a484969acad7855c95dd94082 | exact | PASS |
| shared `provenance.code_hash()` | 99663fa6…2b3e37 | 99663fa6cd2550d91f7a52c7aad6097840177cb3b13bff2b06f92a70e02b3e37 | exact | PASS |
| `j1/compress/loop.py` in `evaluator_files('spinnet_j1')` (30 files) | not listed | not listed | — | PASS |
| `git diff --stat -- src` | only loop.py | only loop.py (+36/-3) | — | PASS |
| unit: loop + compress unit | all pass | 76 passed (41.6 s) | — | PASS |
| acceptance m13 (not slow) | all pass | 23 passed (282.5 s), 0 failed, 0 pending | — | PASS |
| equivalence, F1-flagmux/001 robust_metrics, chunked vs committed record `r01-F1-flagmux-001` (HEAD, built by the old one-call path) | identical | all 17 shared keys identical (t_sum 598978, cx 1094, depth_sum 1494923, qubits 40, robust_key [1094,598978,0,1494923,40], t_eps and depth_ct lists of 20) | exact | PASS |
| build calls in that run | 7 calls x 3 specs, each timeout 120.0 s | [(3,120.0,3.53 s),(3,120.0,3.37),(3,120.0,3.39),(3,120.0,4.55),(3,120.0,4.17),(3,120.0,3.49),(3,120.0,3.33)] | — | PASS |
| `check_lock` / `acceptance-check` | PASS | LOCK OK; matches acceptance-v25 | — | PASS |
| `pytest --collect-only tests/acceptance` | clean | 527 collected | — | PASS |

Real `compress/` and `results/compress/` were not modified by my runs (`git status` identical to the start apart from `results/tester/463/`).

## Diff review
1. Per-program build rule unchanged: `build_chunked` passes `JE.BUILD_TIMEOUT_S` (120 s) unchanged to every `JE.build_circuits` call; no budget raise; `subprocess.TimeoutExpired` is converted to a `RuntimeError` naming spec range and program sha (raised `from exc`, not swallowed, no retry). Other build errors (ContractError, RuntimeError from the worker) propagate untouched. Unit tests assert the per-call timeout and the error text. Note (not a defect): the sandbox rule is now "each call of 3 specs <= 120 s"; this equals the number of specs of one full evaluation, which is what the plan describes.
2. Chunking cannot change metrics: same `[*specs, sp]` list, sliced in order, results concatenated in order, nominal still last; each worker call is stateless (fresh process, PYTHONHASHSEED=0). Empirically identical (table above), and the 21-circuit fake-build test checks 7 chunks of 3 and order.
3. Resume cannot drop/double-insert: the early return happens before any `arch.insert`, `fdir` write, attempts-log append or round-file rewrite, so nothing is touched except `stop_state`; it triggers only when `evaluate` and auto-discovered programs (`proposals is None`), no unseen programs (the `_seen` set includes the attempts log, so invalid programs count as seen), and the round file exists. `stop_state` skips rounds already in stop.json so it is idempotent. Verified on the real round-002.json: n_valid 3, 3 entries r02-F1/F2/F3, 3 candidates.
4. `stop_state`: ranking is sorted by robust key, so `next(x for x in ranking if round <= r)` = best entry among rounds <= r. In the normal (non-resume) case identical to before. `stop_record(top["id"])` unchanged.

## Observations (not failures)
- Pre-existing edge, not introduced here: if a run dies between `arch.save()` and writing the round file, resume finds no round file, no unseen programs, and writes an empty-candidates round file. The new resume path does not cover it (the real round 2 crash happened after the round file was written, so it is covered).
- Resume returns `info` from the old file; `external` rows/wall time are not recomputed (fine).
- Not run (outside the requested scope): `m12` and earlier acceptance regression; no code path of theirs imports `j1.compress.loop` (grep of tests/src), and `graphify affected build_chunked` lists only `robust_metrics` and `headline`.
- The robust.json of F3-valueflags/002 (6.4 s/spec) was NOT run here; chunking its worst case: 3 specs x 6.4 s + 4 s start ≈ 23 s per call vs. 120 s budget (estimate from the brief, not measured).

## Verdict: PASS (0 failed, 0 pending; no new failures)
