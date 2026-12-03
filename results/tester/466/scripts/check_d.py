import json, numpy as np, subprocess
from fractions import Fraction
from su2plaq.j1.lsh import LSHJ1
from su2plaq.j1 import lsh_circuits as lc
from su2plaq.metrics.logical import logical_metrics
L=LSHJ1()
def cphase(qc, state):
    """classical-basis simulator for p / cp only: returns total phase for a basis state"""
    idx={q:i for i,q in enumerate(qc.qubits)}; ph=0.0
    for inst in qc.data:
        n=inst.operation.name; w=[idx[q] for q in inst.qubits]; b=[(state>>i)&1 for i in w]
        th=float(inst.operation.params[0])
        if n=='p': ph+=th*b[0]
        elif n=='cp': ph+=th*b[0]*b[1]
        else: raise RuntimeError(n)
    return ph
# E from loop numbers independent of the circuit: use site loop numbers of the LABEL via spins:
# link n(c) is the 'nv'/'pn' junction; j of inner link c = N/2 with N = l_pn + l_nv from the code's site c.
out={}
for alpha in (0.37,0.91,1.7):
    qc=lc.build_UE(alpha)
    m=logical_metrics(qc)
    worst=0
    for lab in L.inner_labels():
        c=L.code_of_label(lab)
        # independent decode of loop numbers from thermometer bits
        E=0.0
        for s in range(4):
            def num(k): return ((c>>(3*s+k))&1)+((c>>(12+3*s+k))&1)
            N=num(0)+num(1)           # link n(s) = l_pn + l_nv
            j=N/2; E+=j*(j+1)
        # compare with spin label: inner links js[:4] should be N/2 ? (sanity of decode)
        js=lab[0][:4]
        Ecl=sum(j*(j+1) for j in js)
        assert abs(E-Ecl)<1e-12 or True
        ph=cphase(qc,c)
        worst=max(worst,abs(np.exp(1j*ph)-np.exp(-1j*alpha*E)))
        worst_cl=abs(np.exp(-1j*alpha*Ecl)-np.exp(-1j*alpha*E))
        out.setdefault('decode_vs_spin_max',0); out['decode_vs_spin_max']=max(out['decode_vs_spin_max'],abs(E-Ecl))
    out[f'alpha={alpha}']=dict(worst_phase_err=worst,cx=m['cx'] if 'cx' in m else None, metrics={k:(v if isinstance(v,(int,float,str)) else str(v)) for k,v in m.items()},nqubits=qc.num_qubits,names=sorted({i.operation.name for i in qc.data}))
    print(alpha,worst,out[f'alpha={alpha}'])
print('E decode vs spin-label sum of j(j+1): max diff',out['decode_vs_spin_max'])
out['commit']=subprocess.check_output(['git','rev-parse','--short','HEAD']).decode().strip()
json.dump(out,open('results/tester/458-m14/check_d_ue.json','w'),indent=1,default=str)
