import numpy as np, itertools
from scipy.linalg import expm
from su2plaq.su2.algebra import LinkSpace
from su2plaq.exact import spinnet as sn
from su2plaq.j1 import exact
from su2plaq.j1.spinnet import SpinNetJ1
from su2plaq.j1 import evaluate as ev
print("link dim", LinkSpace(1.0).dim)
# transfer matrix explicit
from su2plaq.su2.wigner import triangle
sp=[0,.5,1]; Jv=[k/2 for k in range(5)]
M=np.array([[sum(sum(1 for J in Jv if triangle(a,b,J) and triangle(x,y,J)) for x in sp for y in sp) for b in sp] for a in sp])
print(M, np.trace(np.linalg.matrix_power(M,4)), exact.transfer_count(1.0))
c=exact.counts(1.0); print(c)
labs=sn.inner_labels(1.0); K=sn.K_inner(1.0)
print("labels", len(labs), labs[0], "K dtype", K.dtype, "diag max", np.abs(np.diag(K)).max())
# mask consistency vs full labels
enc=SpinNetJ1(); B=ev._blocks(enc)
full=enc.full_labels(); codes=enc.physical_codes()
idx={l:i for i,l in enumerate(labs)}
pat_index={int(p):i for i,p in enumerate(B["pats"])}
S=set()
for l,cd in zip(full,codes):
    S.add((pat_index[int(cd)>>16], idx[(l[0][:4], l[1])]))
S2=set((int(o),int(i)) for o,i in zip(*np.nonzero(B["masks"])))
print("mask==full labels:", S==S2, len(S), len(S2), "patterns", len(B["pats"]))
# outer energy check
E={}
for l,cd in zip(full,codes):
    E[int(cd)>>16]=sum(j*(j+1) for j in l[0][4:])
print("eout ok", all(abs(E[int(p)]-e)<1e-12 for p,e in zip(B["pats"],B["eout"])))
# class split: matching & sum, and each pair conserves J and corner code
Hs=exact.class_hamiltonians(1.0)
print("sum err", np.abs(sum(Hs)-K).max(), "max nnz/col", max(int((np.abs(H)>1e-13).sum(0).max()) for H in Hs))
# split error, slope
for b in (0.61,0.23,1.0,0.05,0.025):
    print(b, np.linalg.norm(exact.inner_target("UB",beta=b)-expm(-1j*b*K),2))
# commutator bound: sum_{a<b} ||[Ha,Hb]|| beta^2/2
cb=sum(np.linalg.norm(Hs[b]@Hs[a]-Hs[a]@Hs[b],2) for a in range(16) for b in range(a+1,16))
print("commutator bound coefficient", cb/2)
# electric diag
UE=exact.inner_target("UE",alpha=0.37)
print("UE ok", np.allclose(np.diag(UE), np.exp(-0.37j*np.array([sum(j*(j+1) for j in l[0]) for l in labs]))), set(len(l[0]) for l in labs))
# codes unique & low bits reproduce jmax=1/2
cs=enc.inner_codes(); print("codes unique", len(set(cs.tolist()))==650, "codes<256", int((cs<256).sum()))
