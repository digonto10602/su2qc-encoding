import sys, time, pathlib
from su2plaq.j1.compress import evaluate as JE, loop as L
from su2plaq.compress import robust as RB
p = pathlib.Path(sys.argv[1]); n = int(sys.argv[2])
src = p.read_bytes(); sp = L.spec()
specs = [sp.with_angles(a, b) for a, b in RB.ANGLE_SET][:n]
t = time.time()
try:
    c, _ = JE.build_circuits(src, specs, 600.0)
    print(p.parent.name, "specs", n, "build wall", round(time.time() - t, 1), "s", "size", [len(x.data) for x in c][:3], flush=True)
except Exception as e:
    print(p.parent.name, "specs", n, "FAILED", type(e).__name__, round(time.time() - t, 1), flush=True)
