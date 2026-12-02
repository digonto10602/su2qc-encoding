import sys, json, subprocess, numpy as np
sys.path.insert(0, "src")
from su2plaq.j1.spinnet import SpinNetJ1
from su2plaq.j1.lsh import LSHJ1
from su2plaq.j1 import evaluate as E
from su2plaq.su2.wigner import triangle

def blocks_shift(enc, shift):
    labels = enc.inner_labels(); Jv=[k/2 for k in range(5)]
    Jarr = np.array([lab[1] for lab in labels]); full=enc.full_labels(); codes=enc.physical_codes()
    outer={}
    for lab, code in zip(full, codes): outer.setdefault(int(code)>>shift, lab[0][4:])
    pats=sorted(outer); masks=[]
    for o in pats:
        js=outer[o]; m=np.ones(len(labels),dtype=bool)
        for c in range(4):
            allowed=[J for J in Jv if triangle(js[2*c],js[2*c+1],J)]
            m &= np.isin(Jarr[:,c], allowed)
        masks.append(m)
    return pats, np.array(masks)
out={}
for name, cls in (("spinnet_j1",SpinNetJ1),("lsh_j1",LSHJ1)):
    enc=cls(); codes=np.asarray(enc.physical_codes(),dtype=np.int64)
    outer_true = {}   # true distinct outer patterns by full outer label
    full=enc.full_labels()
    n_outer_labels=len({tuple(l[0][4:]) for l in full})
    p_old,m_old=blocks_shift(enc,16)
    B=E._blocks(enc)
    out[name]=dict(n_data=enc.n_data, n_phys=len(codes), distinct_outer_labels=n_outer_labels,
        distinct_codes_hi_bits_new=int(len(set((codes>>enc.n_data).tolist()))),
        keys_old_shift16=len(p_old), keys_new=len(B["pats"]),
        pats_equal_old=bool(np.array_equal(B["pats"],np.array(p_old))),
        masks_equal_old=bool(m_old.shape==B["masks"].shape and np.array_equal(m_old,B["masks"])))
    print(name,out[name])
out["git_head"]=subprocess.check_output(["git","rev-parse","--short","HEAD"]).decode().strip()
json.dump(out,open("results/tester/460/blocks_check.json","w"),indent=1)
