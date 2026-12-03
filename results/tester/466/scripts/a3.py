import numpy as np
from su2plaq.exact import spinnet as sn
from su2plaq.j1.spinnet import _code
L1=sn.inner_labels(1.0); K1=sn.K_inner(1.0); Lh=sn.inner_labels(0.5); Kh=sn.K_inner(0.5)
idx={l:i for i,l in enumerate(L1)}
sel=[idx[l] for l in Lh]
print("jmax=1/2 block equal:", np.abs(K1[np.ix_(sel,sel)]-Kh).max(), len(sel))
# low-8-bit codes vs jmax=1/2 spin-network codes
from su2plaq.encodings.registry import get
try:
    enc=get("spinnet"); ch=[enc.code_of_label(l) if hasattr(enc,'code_of_label') else None for l in Lh]
    print("half codes equal low bits:", ch[:5], [_code(l) for l in Lh][:5], all(a==_code(l) for a,l in zip(ch,Lh)))
except Exception as e: print("registry lookup failed:", type(e).__name__, e)
# split error of UB at jmax=1/2 is zero
from su2plaq.j1 import exact
from scipy.linalg import expm
print("UB jmax1/2 split", np.linalg.norm(exact.inner_target("UB",beta=0.61,jmax=0.5)-expm(-0.61j*Kh),2))
