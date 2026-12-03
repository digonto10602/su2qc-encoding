import json, random, numpy as np
from su2plaq.j1.lsh import LSHJ1
from su2plaq.j1.spinnet import SpinNetJ1
from su2plaq.j1 import lsh_circuits as lc
L=LSHJ1(); S=SpinNetJ1()
def sim(qc, state):
    """classical bit simulator on python ints; qubit index = bit position"""
    idx={q:i for i,q in enumerate(qc.qubits)}
    for inst in qc.data:
        n=inst.operation.name; w=[idx[q] for q in inst.qubits]
        b=lambda i:(state>>i)&1
        if n=='x': state^=1<<w[0]
        elif n=='cx':
            if b(w[0]): state^=1<<w[1]
        elif n in('ccx','rccx'):
            if b(w[0]) and b(w[1]): state^=1<<w[2]
        else: raise RuntimeError(n)
    return state
res={}
for with_outer in (False,True):
    T=lc.transcoder(with_outer=with_outer); Ti=lc.transcoder(inverse=True,with_outer=with_outer)
    anc=T.num_qubits-1
    names=sorted({i.operation.name for i in T.data})
    # inner codes
    labels=L.inner_labels(); bad=0; bad_inv=0
    for lab in labels:
        c=L.code_of_label(lab); sn_c=S.code_of_label(lab)&0xFFFF
        assert L.label_of_code(c)==lab
        exp=0
        for s,w in enumerate(lc.SN_WIRE): exp|=((sn_c>>s)&1)<<w
        out=sim(T,c)
        if out!=exp: bad+=1
        if sim(Ti,out)!=c: bad_inv+=1
    res[f'inner_with_outer={with_outer}']=dict(n=len(labels),bad=bad,bad_inverse=bad_inv,gate_names=names,nqubits=T.num_qubits)
    print(with_outer,len(labels),bad,bad_inv,names,T.num_qubits)
    # spare wires zero and ancilla zero check implicit in exp equality (exp has zeros there)
# full physical codes sample
rng=random.Random(458)
fl=L.full_labels(); pc=L.physical_codes(); sc=S.physical_codes()
idxs=rng.sample(range(len(fl)),3000)
T=lc.transcoder(with_outer=True); Ti=lc.transcoder(inverse=True,with_outer=True)
bad=0;badi=0
for i in idxs:
    c=int(pc[i]); inner=c&0xFFFFFF; outer=c>>24; assert outer<2**24
    sn_c=int(sc[i])&0xFFFF
    exp=0
    for s,w in enumerate(lc.SN_WIRE): exp|=((sn_c>>s)&1)<<w
    exp|=outer<<24
    out=sim(T,c)
    if out!=exp: bad+=1
    if sim(Ti,out)!=c: badi+=1
print('physical sample',len(idxs),bad,badi)
res['physical_sample']=dict(n=len(idxs),seed=458,bad=bad,bad_inverse=badi)
# also: all 65250
bad=0;badi=0
for i in range(len(pc)):
    c=int(pc[i]); outer=c>>24
    sn_c=int(sc[i])&0xFFFF
    exp=outer<<24
    for s,w in enumerate(lc.SN_WIRE): exp|=((sn_c>>s)&1)<<w
    out=sim(T,c)
    if out!=exp: bad+=1
    if sim(Ti,out)!=c: badi+=1
print('all physical',len(pc),bad,badi)
res['physical_all']=dict(n=len(pc),bad=bad,bad_inverse=badi)
# inverse composition on d-only circuits: T then Ti equals identity as op list
res['spare_wires']=list(lc.SPARE_WIRES); res['SN_WIRE']=list(lc.SN_WIRE)
# distinct wires
assert len(set(lc.SN_WIRE))==16 and not set(lc.SN_WIRE)&set(lc.SPARE_WIRES)
import subprocess
res['commit']=subprocess.check_output(['git','rev-parse','--short','HEAD']).decode().strip()
json.dump(res,open('results/tester/458-m14/check_a_transcoder.json','w'),indent=1)
