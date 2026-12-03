"""Tester 468: re-run check_g1 / check_g2 / check_g3 of the locked gate file on the real archive and record the numbers
(the tests only assert; this prints and saves them).  seed of the generality pairs 20261110 (locked)."""
import json, pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src"))
from tests.acceptance.m13 import test_j1_compress_gate as G
out = {"commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()}
t = time.time(); g1 = G.check_g1(ROOT); out["g1"] = {**g1, "robust_key": list(g1["robust_key"]), "wall_s": time.time() - t}
t = time.time(); g2 = G.check_g2(ROOT); out["g2"] = {"|".join(map(str, k)): v for k, v in g2.items()}; out["g2_wall_s"] = time.time() - t
st = G.check_g3(ROOT); out["g3"] = {k: st[k] for k in ("stop", "reason", "streak", "sessions", "split_error_nominal")}
(ROOT / "results/tester/468/gate_numbers.json").write_text(json.dumps(out, indent=1, default=str))
for k, v in out["g2"].items(): print(k, {a: (round(b, 15) if isinstance(b, float) else b) for a, b in v.items()})
print(out["g1"], out["g3"], out["g2_wall_s"])
