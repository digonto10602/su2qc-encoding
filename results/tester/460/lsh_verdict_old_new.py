import sys, json, time, numpy as np, subprocess
sys.path.insert(0,"src")
from su2plaq.j1.lsh import LSHJ1
from su2plaq.j1 import lsh_circuits as C, spinnet_circuits as SC, evaluate as E
from su2plaq.su2.wigner import triangle
def old_blocks_factory():
    def blocks(enc):
        labels=enc.inner_labels(); Jv=[k/2 for k in range(5)]
        Jarr=np.array([lab[1] for lab in labels]); full=enc.full_labels(); codes=enc.physical_codes()
        outer={}
        for lab,code in zip(full,codes): outer.setdefault(int(code)>>16,lab[0][4:])
        pats=sorted(outer); masks=[]; eout=[]
        for o in pats:
            js=outer[o]; m=np.ones(len(labels),dtype=bool)
            for c in range(4):
                allowed=[J for J in Jv if triangle(js[2*c],js[2*c+1],J)]
                m&=np.isin(Jarr[:,c],allowed)
            masks.append(m); eout.append(sum(j*(j+1) for j in js))
        return {"pats":np.array(pats,dtype=np.int64),"masks":np.array(masks),"eout":np.array(eout)}
    return blocks
FIELDS=["ok","total_error","block_error","dropped_total","leak_amplitude","span_leak","gauss","outer_bits_read","method","n_inputs"]
def rec(v): 
    d={}
    for f in FIELDS:
        if hasattr(v,f):
            x=getattr(v,f); d[f]=x if isinstance(x,(bool,str,int)) else float(x) if x is not None else None
    return d
enc=LSHJ1()
cases={"UE_native":(C.build_UE(0.37),enc.inner_target("UE",alpha=0.37)),
       "UB_native":(C.build_UB(0.61),enc.inner_target("UB",beta=0.61)),
       "UE_wrapped_bad":(C.wrap_spinnet(SC.build_UE(0.37)),enc.inner_target("UE",alpha=1.0))}
new_b=E._blocks; out={}
for name,(qc,V) in cases.items():
    enc._j1_blocks=None
    delattr(enc,"_j1_blocks") if hasattr(enc,"_j1_blocks") else None
    t=time.time(); vn=E.evaluate_j1(qc,enc,V); tn=time.time()-t
    E._blocks=lambda e: old_blocks_factory()(e)
    t=time.time(); vo=E.evaluate_j1(qc,enc,V); to=time.time()-t
    E._blocks=new_b
    out[name]=dict(new=rec(vn),old=rec(vo),t_new=tn,t_old=to)
    print(name,"new",rec(vn),"\n   old",rec(vo),tn,to)
out["head"]=subprocess.check_output(["git","rev-parse","--short","HEAD"]).decode().strip()
json.dump(out,open("results/tester/460/lsh_verdict_old_new.json","w"),indent=1)
