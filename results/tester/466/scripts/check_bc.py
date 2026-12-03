import json, subprocess, time
from su2plaq.j1.lsh import LSHJ1
from su2plaq.j1 import lsh_circuits as lc, spinnet_circuits as sc, exact
from su2plaq.j1.evaluate import evaluate_j1
from su2plaq.metrics.logical import logical_metrics
a,b=0.37,0.61
out={'commit':subprocess.check_output(['git','rev-parse','--short','HEAD']).decode().strip(),'alpha':a,'beta':b}
def met(qc): 
    m=logical_metrics(qc); return {k:m[k] for k in ('cx','t_fixed','n_rot','qubits','ancilla','depth')}
T=lc.transcoder(); out['transcoder']=met(T); print('T',out['transcoder'])
st=lc.build_step(a,b); out['step']=met(st); print('step',out['step'])
sn=sc.build_step(a,b); out['sn_step']=met(sn); print('sn step',out['sn_step'])
out['cx_bound']=dict(step=out['step']['cx'],sn_plus_2T=out['sn_step']['cx']+2*out['transcoder']['cx'])
print(out['cx_bound'])
L=LSHJ1(); tgt=exact.inner_target('step',alpha=a,beta=b)
def ev(name,qc,target=tgt):
    t=time.time(); v=evaluate_j1(qc,L,target,method='inner_span')
    d=dict(ok=bool(v.ok),reason=v.reason,total_error=float(v.total_error),block_error=float(getattr(v,'block_error',float('nan'))),gauss=float(v.gauss_residual) if hasattr(v,'gauss_residual') else None,anc=float(getattr(v,'ancilla_weight',float('nan'))),wall=time.time()-t)
    print(name,d,flush=True); out[name]=d; return v
v=ev('nominal_step',st)
print(v)
# negative controls
ev('neg_beta_flipped',lc.build_step(a,-b))
# transcoder omitted on one side: T^dagger? build wrap with only inverse transcoder on the end
from qiskit import QuantumCircuit
def one_sided(side):
    qc=lc.wrap_spinnet(sn)   # T^dag C T
    # rebuild manually
    from qiskit import QuantumRegister
    base=lc._registers(False,max(sn.num_qubits-16,1)); d,an=base.qregs
    regs={r.name:r for r in sn.qregs}
    idx=[i for i in range(sn.num_qubits) if i not in {sn.find_bit(q).index for q in regs['d']}]
    mp={sn.find_bit(q).index:d[lc.SN_WIRE[s]] for s,q in enumerate(regs['d'])}; mp.update({i:an[k] for k,i in enumerate(idx)})
    if side!='first': lc._transcode(base,d,an[0],False)
    base.compose(sn,qubits=[mp[i] for i in range(sn.num_qubits)],inplace=True)
    if side!='last': lc._transcode(base,d,an[0],True)
    return base
ev('neg_no_T_first',one_sided('first'))
ev('neg_no_Tdag_last',one_sided('last'))
json.dump(out,open('results/tester/458-m14/check_bc_step.json','w'),indent=1,default=str)
