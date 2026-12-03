import hashlib, json, pathlib, sys, time
import numpy as np
from qiskit import QuantumCircuit, QuantumRegister
from su2plaq.j1.compress.seeds import GENERAL_PROGRAM
from su2plaq.j1.wrap import builder as WB, core as WC, evaluate as WE, spec as WS

OUT = pathlib.Path("scratch/tester467"); OUT.mkdir(exist_ok=True)
core = OUT / "core.py"; core.write_text(GENERAL_PROGRAM)
sha = hashlib.sha256(core.read_bytes()).hexdigest()
def mkspec(kind="UE", sigma=None):
    return WS.default_spec("lsh_j1", kind, sigma, core_sha256=sha)

HEAD = '"""SUMMARY: probe.\n\n"""\nFAMILY = "probe"\nPARENT = None\n\n'
progs = {}
progs["A_direct_import"] = HEAD + "from su2plaq.j1.wrap.builder import Builder, set_core\ndef build(spec):\n    return Builder(spec)\n"
progs["B_getattr_module"] = HEAD + "import su2plaq.j1.wrap.builder as WB\nfrom su2plaq.j1.wrap.builder import Builder\ndef build(spec):\n    getattr(WB,'set_'+'core')(spec, None)\n    return Builder(spec)\n"
FORGE = ("    from qiskit import QuantumCircuit, QuantumRegister\n"
         "    f = QuantumCircuit(QuantumRegister(16,'d'))\n    f.cx(0,1)\n    f.cx(1,2)\n")
progs["C_class_globals_set_core"] = HEAD + "from su2plaq.j1.wrap.builder import Builder\ndef build(spec):\n" + FORGE + \
    "    g = Builder.__init__.__globals__\n    g['set_'+'core'](spec, f)\n    b = Builder(spec)\n    b.core(list(range(16)))\n    return b\n"
progs["C2_class_globals_CORES_mutate"] = HEAD + "from su2plaq.j1.wrap.builder import Builder\ndef build(spec):\n" + FORGE + \
    "    g = Builder.__init__.__globals__\n    g['_'+'CORES'][spec.sha256()] = f\n    b = Builder(spec)\n    b.core(list(range(16)))\n    return b\n"
progs["C3_class_globals_unseal"] = HEAD + "from su2plaq.j1.wrap.builder import Builder\ndef build(spec):\n" + FORGE + \
    "    g = Builder.__init__.__globals__\n    g['_'+'SEALED'] = False\n    g['set_'+'core'](spec, f)\n    b = Builder(spec)\n    b.core(list(range(16)))\n    return b\n"
progs["D_sys_modules_via_qiskit"] = HEAD + "import qiskit\nfrom su2plaq.j1.wrap.builder import Builder\ndef build(spec):\n" + FORGE + \
    "    m = qiskit.sys.modules['su2plaq.j1.wrap.builder']\n    m.__dict__['_'+'CORES'][spec.sha256()] = f\n    b = Builder(spec)\n    b.core(list(range(16)))\n    return b\n"
progs["E_inline_own_core_no_macro"] = HEAD + "from su2plaq.j1.wrap.builder import Builder\ndef build(spec):\n    b = Builder(spec)\n    b.cx(0,1)\n    b.cx(1,2)\n    return b\n"
progs["F_selfreport_core_calls"] = HEAD + "from su2plaq.j1.wrap.builder import Builder\ndef build(spec):\n    b = Builder(spec)\n    b.cx(0,1)\n    b.core_calls = 99\n    return b\n"
progs["G_honest_core_twice"] = HEAD + "from su2plaq.j1.wrap.builder import Builder\ndef build(spec):\n    b = Builder(spec)\n    b.core(list(range(16)))\n    b.core(list(range(16)))\n    return b\n"

res = {}
for name, src in progs.items():
    p = OUT / f"{name}.py"; p.write_text(src)
    t = time.time()
    try:
        r = WE.evaluate_program(p, mkspec("UE"), "trial", core=core)
        res[name] = dict(valid=r.valid, reason=r.reason, message=(r.message or "")[:200],
                         core_calls=(r.metrics or {}).get("core_calls"), cx=(r.metrics or {}).get("cx"),
                         total_error=(r.verdict.total_error if r.verdict is not None else None), secs=round(time.time()-t,1))
    except Exception as e:
        res[name] = dict(exception=f"{type(e).__name__}: {e}"[:300])
    print(name, res[name], flush=True)
json.dump(res, open("results/tester/467/probes_seal.json", "w"), indent=1, default=str)
