import sys, json, importlib.util, pathlib, time
import numpy as np
ROOT=pathlib.Path('/home/digimonk/Projects/su2qc-encoding'); sys.path.insert(0,str(ROOT/'src'))
spec=importlib.util.spec_from_file_location('m16r',ROOT/'scripts/m16_results.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
from su2plaq.j1 import kslink_circuits as kc, kslink_evaluate as ke
from su2plaq.j1.kslink import KSLinkJ1
from su2plaq.j1.spinnet import SpinNetJ1
from qiskit import QuantumCircuit, QuantumRegister
enc=KSLinkJ1(); A,B=m.ALPHA,m.BETA
kinds={"UE":(lambda:kc.build_UE(A), lambda:enc.inner_target("UE",alpha=A)),
 "UB":(lambda:kc.build_UB(B), lambda:enc.inner_target("UB",beta=B)),
 "step":(lambda:kc.build_step(A,B), lambda:enc.inner_target("step",alpha=A,beta=B))}
out={}
def cmp(a,b,path=""):
    diffs=[]
    if isinstance(a,dict):
        for k in a:
            if k=="seconds": continue
            diffs+=cmp(a[k],b[k],path+"/"+k)
    else:
        if a!=b: diffs.append((path,a,b))
    return diffs
for k,(b,t) in kinds.items():
    t0=time.time(); v=m._verdict(ke.evaluate_kslink(b(),t())); 
    ref=json.load(open(ROOT/f'results/j1/kslink/{k}.json'))['verification']
    d=cmp(v,ref); out[k]={"n_diffs":len(d),"diffs":d[:5],"seconds":time.time()-t0,"ok":v["ok"],"total_error":v["total_error"]}
    print(k,out[k],flush=True)
# N3 refusals
labels=SpinNetJ1().inner_labels(); V=enc.inner_target("step",alpha=A,beta=B)
J=np.array([l[1] for l in labels])
i,j=next((i,j) for i in range(650) for j in range(650) if np.any(J[i]!=J[j]))
for amp in (1e-3, 1e-12, 1e-300):
    W=np.array(V); W[i,j]=amp
    try: ke.evaluate_kslink(kc.build_step(A,B),W); print("amp",amp,"ACCEPTED"); 
    except ValueError as e: print("amp",amp,"ValueError:",str(e)[:60])
# step target with step-like J-changing? the production V entries below tolerance
print("max |V| over J-changing entries (production step):", float(np.abs(V)[np.any(J[:,None,:]!=J[None,:,:],axis=2)].max()))
# N4
for n in (0,5,12,13):
    qr=[QuantumRegister(24,'d'),QuantumRegister(4,'f')]+([QuantumRegister(n,'a')] if n else [])
    q=QuantumCircuit(*qr)
    try: ke.split_layers(q); print("a =",n,"no ValueError")
    except ValueError as e: print("a =",n,"ValueError:",str(e)[:50])
    except Exception as e: print("a =",n,type(e).__name__,e)
