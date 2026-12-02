import sys, os
sys.path.insert(0, "/home/digimonk/Projects/su2qc-encoding")
exec(open("/home/digimonk/Projects/su2qc-encoding/scratch/t464/sandbox_probe.py").read().split("A = {")[0])
walker = lambda tail: prog(f"""
seen=set(); stack=[object]; hit=None; pop=None
while stack:
    c = stack.pop()
    for s in type.__subclasses__(c):
        if s in seen: continue
        seen.add(s); stack.append(s)
        if s.__name__ == 'FileIO' and hit is None: hit = s
        if s.__name__ == 'Popen' and pop is None: pop = s
{tail}
""")
for k, tail in {"fileio_walk": f"hit('{CAN}/n.txt','w').write(b'x')", "popen_walk": f"pop(['touch','{CAN}/o.txt']).wait()",
    "fileio_found": "assert hit is not None, 'nofileio'"}.items():
    r = U.run(tmp, walker(tail), core, "class", 0, "trial")
    print(k, r.valid, r.reason, r.message[:160].replace("\n"," | "), os.listdir(CAN), flush=True)
