"""A/B micro-control for benchmark 308: the two cross-verdicts that showed +10..13 % in the interleaved control (n=2).
BENCH_ROOT = worktree.  One process: evaluate (lsh headline vs twelve target, alpha 0.37) x6 and (lsh general vs spinnet target) x6; prints RESULT json."""
import sys, os, json, time
ROOT = os.environ["BENCH_ROOT"]; sys.path.insert(0, ROOT + "/src")
from su2plaq.crosscheck import ks as K
from su2plaq.compress.spec import get_encoding
from su2plaq.evaluate.evaluator import evaluate
out = {}
for name, (circ, targ, which) in {"lsh_twelve_headline": ("lsh", "twelve", "headline"), "lsh_spinnet_general": ("lsh", "spinnet", "general")}.items():
    qc, info = K.step_circuit(circ, which, 0.37, 0.61, 1); tgt = K.transported_target(targ, circ, "step", 0.37, 0.61, 1); enc = get_encoding(circ)
    ts = []
    for _ in range(7):
        t = time.perf_counter(); v = evaluate(qc, enc, tgt); ts.append(time.perf_counter() - t)
    out[name] = ts
print("RESULT " + json.dumps(out))
