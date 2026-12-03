import sys, json, importlib.util, pathlib, time
import numpy as np
ROOT=pathlib.Path('/home/digimonk/Projects/su2qc-encoding'); sys.path.insert(0,str(ROOT/'src'))
spec=importlib.util.spec_from_file_location('dc',ROOT/'scripts/m16_direct_check.py'); dc=importlib.util.module_from_spec(spec); spec.loader.exec_module(dc)
from su2plaq.j1 import kslink_circuits as kc
from su2plaq.j1.kslink import KSLinkJ1
from su2plaq.j1.spinnet import SpinNetJ1
SP=pathlib.Path(sys.argv[1]); i=7
enc=KSLinkJ1(); codes=enc.inner_codes(); rng=dc.ranges(len(codes),2048)
par=dc.step_params(); qc=kc.build_step(par['alpha'],par['beta'])
d0=dc.circuit_digest(qc); k0=dc.chunk_key(d0,codes[rng[i][0]:rng[i][1]])
# perturb the first rz angle by 1e-6 in a COPY
qc2=qc.copy()
for idx,inst in enumerate(qc2.data):
    if inst.operation.name=='rz':
        op=inst.operation.copy(); op.params=[float(op.params[0])+1e-6]; qc2.data[idx]=inst.replace(operation=op); break
d1=dc.circuit_digest(qc2); k1=dc.chunk_key(d1,codes[rng[i][0]:rng[i][1]])
print("digest equal:",d0==d1,"key equal:",k0==k1,k0,k1,flush=True)
p=dc.chunk_path(SP/'cache_neg',i,k1)
t0=time.time(); dc.simulate_chunk(qc2,codes,*rng[i],k1,p); print("sim",time.time()-t0,flush=True)
V=enc.inner_target("step",alpha=par['alpha'],beta=par['beta']); labels=SpinNetJ1().inner_labels()
r=dc.assemble([(*rng[i],p)],V,labels,codes)
print("perturbed 1e-6 rz: error",r['error'],"leak",r['leak'],flush=True)
# wrong target (beta flipped sign) on the true cached chunk (production cache)
import glob
good=glob.glob(str(ROOT/f'scratch/m16_direct/chunk_{i:02d}_{k0}.npz')); print("production cache hit for unperturbed key:",bool(good))
r2=dc.assemble([(*rng[i],good[0])],V,labels,codes); print("true chunk, true target: error",r2['error'])
Vw=enc.inner_target("step",alpha=par['alpha'],beta=-par['beta']); r3=dc.assemble([(*rng[i],good[0])],Vw,labels,codes); print("true chunk, beta->-beta target: error",r3['error'])
