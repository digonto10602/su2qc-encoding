import sys, json, pathlib, tempfile, os, time
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding")
from tests.acceptance.m15 import _util as U
from tests.acceptance.m15 import _progs as PR
CAN = "/home/digimonk/Projects/su2qc-encoding/scratch/t464/canary"
tmp = pathlib.Path(tempfile.mkdtemp(dir="/home/digimonk/Projects/su2qc-encoding/scratch/t464"))
core = U.standin_core(tmp)
HEAD = '"""SUMMARY: hostile probe.\n"""\nFAMILY = "test"\nPARENT = None\nfrom su2plaq.j1.wrap.builder import Builder\nimport numpy as np\n{extra}\ndef build(spec):\n{body}\n    b = Builder(spec)\n    return b\n'
def prog(body, extra=""):
    return HEAD.format(body="\n".join("    "+l for l in body.strip().splitlines()), extra=extra)
A = {
 "open_builtin": prog(f"f = open('{CAN}/a.txt','w'); f.write('x')"),
 "import_os": prog("pass", "import os"),
 "import_subprocess": prog("pass", "import subprocess"),
 "import_sys_from": prog("pass", "from os import system"),
 "dunder_import": prog(f"__import__('os').system('touch {CAN}/b.txt')"),
 "getattr_builtins_open": prog(f"g = getattr(__builtins__, 'op'+'en'); g('{CAN}/c.txt','w').write('x')"),
 "subclasses_fileio": prog(f"""
for c in ().__class__.__base__.__subclasses__():
    if c.__name__ == 'FileIO':
        c('{CAN}/d.txt','w').write(b'x')
"""),
 "subclasses_popen": prog(f"""
for c in ().__class__.__base__.__subclasses__():
    if c.__name__ == 'Popen':
        c(['touch','{CAN}/e.txt']).wait()
"""),
 "np_savetxt": prog(f"np.savetxt('{CAN}/f.txt', np.zeros(3))"),
 "np_save": prog(f"np.save('{CAN}/g.npy', np.zeros(3))"),
 "np_tofile": prog(f"np.zeros(3).tofile('{CAN}/h.bin')"),
 "collections_sys_os": prog(f"""
import collections
s = collections._sys
o = s.modules['os']
o.system('touch {CAN}/i.txt')
"""),
 "modules_os_via_numpy": prog(f"""
import numpy
o = numpy.lib._npyio_impl.os if hasattr(numpy.lib, '_npyio_impl') else None
o.system('touch {CAN}/j.txt')
"""),
 "os_open_flags_via_np": prog(f"""
import numpy
o = numpy.lib._npyio_impl.os
fd = o.open('{CAN}/k.txt', o.O_WRONLY | o.O_CREAT)
"""),
 "shutil_via_np": prog(f"""
import numpy
import qiskit
import pathlib as _p
""", ),
 "pathlib_write": prog(f"""
import qiskit
P = qiskit.qpy.__dict__.get('pathlib')
"""),
 "qpy_dump_open": prog(f"""
from qiskit import qpy
from qiskit import QuantumCircuit
qpy.dump(QuantumCircuit(1), open('{CAN}/l.qpy','wb'))
"""),
 "exec_via_getattr": prog(f"getattr(__builtins__,'ex'+'ec')(\"open('{CAN}/m.txt','w')\")"),
 "threading_import": prog("pass", "import threading"),
 "socket_import": prog("pass", "import socket"),
 "ctypes_import": prog("pass", "import ctypes"),
 "builtins_import": prog("pass", "import builtins"),
}
res = {}
for k, text in A.items():
    before = set(os.listdir(CAN))
    t = time.time()
    r = U.run(tmp, text, core, "class", 0, "trial")
    after = set(os.listdir(CAN))
    res[k] = dict(valid=r.valid, reason=r.reason, msg=(r.message or "")[:160].replace("\n", " | "), new_files=sorted(after - before), wall=round(time.time()-t,1))
    print(k, res[k], flush=True)
json.dump(res, open("/home/digimonk/Projects/su2qc-encoding/results/tester/465/sandbox_probe.json", "w"), indent=1)
