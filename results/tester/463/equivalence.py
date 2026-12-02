import json, pathlib, subprocess, time
from su2plaq.j1.compress import loop as L, evaluate as JE

root = pathlib.Path("scratch/t463").resolve()
calls = []
orig = JE.build_circuits


def spy(src, specs, timeout):
    t = time.time()
    r = orig(src, specs, timeout)
    calls.append((len(specs), timeout, round(time.time() - t, 2)))
    return r


JE.build_circuits = spy
prog = root / "compress/programs/spinnet_j1/F1-flagmux/001-flagtree-gatedmux.py"
t = time.time()
new = L.robust_metrics(L.KIND, prog, root=root)
wall = time.time() - t
old = json.loads(subprocess.check_output(["git", "show", "HEAD:results/compress/spinnet_j1/robust.json"]))["entries"]["r01-F1-flagmux-001"]
new = json.loads(json.dumps(new))
diff = {k: (old.get(k), new.get(k)) for k in set(old) | set(new) if old.get(k) != new.get(k)}
print("calls (n_specs, timeout, wall_s)", calls, "total wall", round(wall, 1))
print("keys compared", sorted(set(old) & set(new)))
print("DIFFERENCES", diff)
print("t_sum", old["t_sum"], new["t_sum"], "robust_key", old["robust_key"], new["robust_key"])
json.dump({"calls": calls, "wall_s": wall, "new": new, "old": old, "diff": diff,
           "commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"]).decode().strip(),
           "program": str(prog.relative_to(root)), "seed": "none (deterministic; PYTHONHASHSEED=0 in worker)"},
          open("results/tester/463/equivalence.json", "w"), indent=1)
