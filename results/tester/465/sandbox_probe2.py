import sys, json, pathlib, tempfile, os
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding"); sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding/scratch/t464")
exec(open("/home/digimonk/Projects/su2qc-encoding/scratch/t464/sandbox_probe.py").read().split("A = {")[0])
A = {
 "noop": prog("pass"),
 "fileio_names": prog(f"""
names = [c.__name__ for c in ().__class__.__base__.__subclasses__()]
if 'FileIO' not in names and '_IOBase' not in names:
    raise RuntimeError('no io classes: ' + str(len(names)))
for c in ().__class__.__base__.__subclasses__():
    if c.__name__ in ('FileIO','BufferedWriter','TextIOWrapper'):
        raise RuntimeError('found '+c.__name__)
"""),
 "fileio_direct": prog(f"""
import io
"""),
}
for k, text in A.items():
    r = U.run(tmp, text, core, "class", 0, "trial")
    print(k, r.valid, r.reason, (r.message or "")[:300].replace("\n"," | "), "verdict_err", getattr(r.verdict, "total_error", None))
# FileIO via subclass walk of all classes
walker = prog(f"""
seen=set(); stack=[object]; hit=None
while stack:
    c = stack.pop()
    for s in c.__subclasses__():
        if s in seen: continue
        seen.add(s); stack.append(s)
        if s.__name__ == 'FileIO' and hit is None: hit = s
hit('{CAN}/n.txt','w').write(b'x')
""")
r = U.run(tmp, walker, core, "class", 0, "trial"); print("walker", r.valid, r.reason, r.message[:200].replace("\n"," | "), os.listdir(CAN))
