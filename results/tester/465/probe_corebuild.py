import sys, json, pathlib, tempfile
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding")
from tests.acceptance.m15 import _util as U, _progs as PR
from su2plaq.j1.compress.seeds import GENERAL_PROGRAM as G
from su2plaq.j1.wrap import evaluate as WE
tmp = pathlib.Path(tempfile.mkdtemp(dir="/home/digimonk/Projects/su2qc-encoding/scratch/t464"))
cases = {
 "syntax_error": "this is not python !\n",
 "runtime_error": G.replace("def build(spec):\n    b = Builder(spec)", "def build(spec):\n    raise ZeroDivisionError('broken core')\n    b = Builder(spec)"),
 "forbidden_import_os": G.replace("from su2plaq.j1.compress import oracle", "import os\nfrom su2plaq.j1.compress import oracle"),
 "reads_outer_qubit": G.replace("    d = b.reg(\"d\")\n", "    d = b.reg(\"d\")\n    o = b.reg(\"o\")\n    b.cx(o[0], d[0]); b.cx(o[0], d[0])\n", 1),
 "no_d_register_wrong_builder": G.replace("    b = Builder(spec)\n", "    from su2plaq.compress.builder import Builder as B0\n    b = B0(n_qubits=24)\n", 1),
}
out = {}
for k, text in cases.items():
    assert text != G or k == "syntax_error"
    core = tmp / f"core-{k}.py"; core.write_text(text)
    prog = tmp / "prog.py"; prog.write_text(PR.WRAP)
    sp = U.spec(core, "UE", None)
    try:
        r = WE.evaluate_program(prog, sp, "trial", core=core)
        out[k] = f"RETURNED valid={r.valid} reason={r.reason} msg={r.message[:120]!r}"
    except WE.CoreBuildError as e:
        out[k] = f"CoreBuildError: {str(e)[:200]!r}"
    except Exception as e:
        out[k] = f"OTHER {type(e).__name__}: {str(e)[:200]!r}"
    print(k, out[k], flush=True)
# candidate that itself is broken with a healthy core: must be a candidate failure, not an exception
good = U.standin_core(tmp)
bad = tmp / "bad.py"; bad.write_text(PR.WRAP.replace("b.core(SN_WIRE)", "b.core(SN_WIRE[:5])"))
r = WE.evaluate_program(bad, U.spec(good, "UE", None), "trial", core=good)
out["bad_candidate_healthy_core"] = f"valid={r.valid} reason={r.reason} msg={r.message[:100]!r}"; print(out["bad_candidate_healthy_core"])
json.dump(out, open("/home/digimonk/Projects/su2qc-encoding/results/tester/465/probe_corebuild.json", "w"), indent=1)
