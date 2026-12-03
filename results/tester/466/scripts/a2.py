import numpy as np
from su2plaq.j1 import spinnet_circuits as sc, exact
from su2plaq.j1.spinnet import SpinNetJ1
from su2plaq.j1.evaluate import evaluate_j1
enc=SpinNetJ1(); s=(1,1,1,1); b=0.61
V=enc.inner_target("class",beta=b,sigma=s)
def show(tag,qc,V=V,**kw):
    v=evaluate_j1(qc,enc,V,**kw); print(f"{tag:28s} ok={v.ok} reason={v.reason} blk={v.block_error:.2e} leak={v.leak_amplitude:.2e} span={v.span_leak:.2e} gauss={v.gauss_residual:.2e} drop={v.dropped_total:.1e} dirty={v.dirty_ancilla:.2e}")
qc=sc.build_class(s,b); show("correct",qc)
# mutation A: drop one ladder from the uncompute (second flags block) -> dirty flag
orig=sc._ladder; cnt={"n":0}
groups=sc._tables()[s]; npairs=sum(len(g) for g in groups.values())
def lad_skip(qc_,ctrls,pol,anc,tgt,_k=[0]):
    cnt["n"]+=1
    if cnt["n"]==1+npairs+1+5: return   # 1 cond ladder, npairs compute, then 5th of uncompute
    return orig(qc_,ctrls,pol,anc,tgt)
sc._ladder=lad_skip; qm=sc.build_class(s,b); sc._ladder=orig; show("uncompute ladder dropped",qm)
# mutation B: drop the same pair from both compute and uncompute -> pair not rotated
cnt["n"]=0
def lad_skip2(qc_,ctrls,pol,anc,tgt):
    cnt["n"]+=1
    if cnt["n"] in (1+3, 1+npairs+3): return
    return orig(qc_,ctrls,pol,anc,tgt)
sc._ladder=lad_skip2; qm=sc.build_class(s,b); sc._ladder=orig; show("one pair dropped",qm)
# mutation C: target with one coupling sign flipped (non-gauge)
H=exact.class_hamiltonians(1.0)[exact.CLASS_ORDER.index(s)].copy()
i,j=[int(x[0]) for x in np.nonzero(np.triu(np.abs(H)>1e-13))]
H[i,j]*=-1;H[j,i]*=-1
from scipy.linalg import expm
show("target one-sign flipped",qc,V=expm(-1j*b*H))
# whole step with outer register physical vs target with outer electric phase not in circuit
qs=sc.build_UE(0.37,with_outer=True,include_outer_electric=True)
show("UE+outer row (physical, alpha)",qs,V=enc.inner_target("UE",alpha=0.37),method="physical",outer_electric_alpha=0.37)
show("UE+outer row vs no outer phase",qs,V=enc.inner_target("UE",alpha=0.37),method="physical")
qs2=sc.build_UE(0.37,with_outer=True,include_outer_electric=False)
show("UE no outer row vs outer phase",qs2,V=enc.inner_target("UE",alpha=0.37),method="physical",outer_electric_alpha=0.37)
