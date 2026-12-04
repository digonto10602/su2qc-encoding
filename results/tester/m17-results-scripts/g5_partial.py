"""check_g5 of the locked test, minus the three completeness assertions (complete, n_inputs == N_CODES, chunk coverage), run on the PARTIAL record of the clone."""
import sys, re, pathlib, inspect, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding"); sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding/src")
import tests.acceptance.m17.test_j1_kswrap_gate as M
src = inspect.getsource(M.check_g5)
for pat in [r'.*c\["complete"\] is True', r'.*assert res\["n_inputs"\] == N_CODES.*', r'.*sorted\(ch\["start"\].*']:
    src = re.sub(pat, "    pass", src)
src = src.replace('c["complete"] is True', "True").replace("check_g5", "check_g5p").replace("DIRECT)", 'DIRECT.replace(".json", "_partial.json"))')
src = src.replace('c = _load(root, DIRECT)', 'c = _load(root, DIRECT.replace(".json", "_partial.json"))')
ns = dict(vars(M)); exec(src, ns)
print(ns["check_g5p"](pathlib.Path(sys.argv[1])))
