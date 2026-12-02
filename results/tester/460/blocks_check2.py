import sys, json, collections, numpy as np
sys.path.insert(0, "src")
from su2plaq.j1.lsh import LSHJ1
from su2plaq.j1.spinnet import SpinNetJ1
res={}
for name,cls in (("lsh_j1",LSHJ1),("spinnet_j1",SpinNetJ1)):
    enc=cls(); full=enc.full_labels(); codes=np.asarray(enc.physical_codes(),dtype=np.int64)
    for shift in (enc.n_data,16):
        d=collections.defaultdict(set)
        for lab,c in zip(full,codes): d[int(c)>>shift].add(tuple(lab[0][4:]))
        amb=sum(1 for v in d.values() if len(v)>1)
        res[f"{name}_shift{shift}"]=dict(keys=len(d), keys_multi_jtuple=amb, max_jtuples_per_key=max(len(v) for v in d.values()))
    # outer codes per j-tuple
    d2=collections.defaultdict(set)
    for lab,c in zip(full,codes): d2[tuple(lab[0][4:])].add(int(c)>>enc.n_data)
    res[f"{name}_outercodes_per_jtuple_max"]=max(len(v) for v in d2.values())
    res[f"{name}_distinct_jtuples"]=len(d2)
    print(name, lab[0][:6], int(c))
for k,v in res.items(): print(k,v)
json.dump(res,open("results/tester/460/blocks_check2.json","w"),indent=1,default=str)
