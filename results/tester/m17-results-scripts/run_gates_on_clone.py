"""Run the locked check_g2..check_g4 (and g5 if present) of tests/acceptance/m17/test_j1_kswrap_gate.py against a clone root. Does not modify the tests."""
import sys, pathlib, time, importlib
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding")
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding/src")
root = pathlib.Path(sys.argv[1])
M = importlib.import_module("tests.acceptance.m17.test_j1_kswrap_gate")
for name in sys.argv[2:]:
    t = time.time()
    try:
        r = getattr(M, "check_" + name)(root)
        print(name, "PASS", f"{time.time()-t:.0f}s", flush=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        print(name, "FAIL", type(e).__name__, str(e)[:300], flush=True)
