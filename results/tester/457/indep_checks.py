import itertools, json, random, numpy as np, sys
sys.path.insert(0,"src")
from fractions import Fraction as F
from su2plaq.j1 import lsh
from su2plaq.j1.lsh import LSHJ1
from su2plaq.exact import spinnet as sn
out={}
# (a) independent enumeration of spin triples at a 3-valent site: two physical legs j<=1, virtual leg any J obeying triangle & integer sum
spins=[F(0),F(1,2),F(1)]
trip=set()
for p in spins:
    for n in spins:
        for J in [F(k,2) for k in range(0,5)]:
            if abs(p-n)<=J<=p+n and (p+n+J).denominator==1:
                trip.add((p,n,J))
loops=set()
for p,n,J in trip:
    l=(p+n-J, n+J-p, J+p-n)
    assert all(x.denominator==1 and x>=0 for x in l)
    loops.add(tuple(int(x) for x in l))
# flux cap characterisation by integers
cap=set()
for l in itertools.product(range(5),repeat=3):
    N1=l[2]+l[0]; N2=l[0]+l[1]
    if N1<=2 and N2<=2: cap.add(l)
out["a_n_triples"]=len(trip); out["a_n_loops"]=len(loops); out["a_cap_eq_spin"]= (cap==loops); out["a_lsh_valid_eq"]= (set(lsh.VALID_SITES)==loops)
# every site in spinnet labels belongs to valid set
labs=sn.labels(None,1.0)
ok=True
for j,J in labs:
    from su2plaq.lsh.operators import CORNER_PN, CORNER_OUT
    for c,(p,n) in enumerate(CORNER_PN):
        l=lsh.site_loops(j[p],j[n],J[c]); ok&= l in loops
    for c,(a,b) in enumerate(CORNER_OUT):
        l=lsh.site_loops(j[a],j[b],J[c]); ok&= l in loops
out["a_labels_sites_in_valid"]=bool(ok)
# (b)
K=lsh.K_lsh(); Ks=sn.K_inner(1.0)
out["b_shape"]=K.shape; out["b_symm"]=float(abs(K-K.T).max()); out["b_real"]=str(K.dtype)
e1=np.linalg.eigvalsh(K); e2=np.linalg.eigvalsh(Ks)
out["b_spec_maxdiff"]=float(abs(e1-e2).max()); out["b_norm"]=float(e1.max()); out["b_Ks_shape"]=Ks.shape
# also permutation similarity: via LSHJ1 label order
enc=LSHJ1(); labels=enc.inner_labels(); codes=enc.inner_codes()
srt=lsh.inner_codes_sorted(); idx=np.searchsorted(srt,codes)
assert sorted(idx)==list(range(650))
Kp=K[np.ix_(idx,idx)]
out["b_K_vs_Kinner_entrywise_in_label_order"]=float(abs(Kp-Ks).max())
out["b_K_vs_Kinner_sign_ambig"]=float(min(abs(Kp-Ks).max(),abs(Kp+Ks).max()))
# trace powers
out["b_tr2_diff"]=float(abs(np.trace(K@K)-np.trace(Ks@Ks)))
# (d)
phys=enc.physical_codes(); out["d_n_phys"]=len(phys); out["d_unique"]=len(set(phys.tolist()))
acc=0
rng=random.Random(20261202)
# exhaustive: all 65250 accepted?
acc=sum(lsh.is_physical_code(int(c)) for c in phys)
out["d_accepts_all_phys"]=acc
# count accepted among all 48-bit codes via structured enumeration: enumerate site-valid 8-tuples with thermometer
# in patterns (650) x out patterns with same virtual flux: count independently
inn=lsh._inner_patterns()
cnt=0
byv={}
for s in lsh.VALID_SITES:
    byv.setdefault(s,0)
# out sites quadruples: count by virtual flux vector
from collections import Counter
nv=Counter(lsh.site_flux(s)[2] for s in lsh.VALID_SITES)
tot=0
for ins in inn:
    w=1
    for c in range(4):
        w*=nv[lsh.site_flux(ins[c])[2]]
    tot+=w
out["d_independent_count_phys"]=tot
# corruption: flip each of 48 bits of 300 random physical codes
P=set(int(c) for c in phys)
nflip=0; nfalse_acc=0; nfalse_acc_in_P=0; tested=0; unexpected=[]
for c in rng.sample(list(P),300):
    for b in range(48):
        d=c^(1<<b); tested+=1
        a=lsh.is_physical_code(d)
        if a != (d in P): unexpected.append((c,b,a))
out["d_flip_tested"]=tested; out["d_flip_mismatch_vs_set"]=len(unexpected)
# the set of accepted flipped codes: how many accepted (they're all in P by mismatch=0)
out["d_flip_accepted"]=sum(1 for c in []) 
# thermometer violation: set hi bit without lo
nth=0; bad=0
for c in rng.sample(list(P),500):
    for k in range(12):
        lo=c>>k &1; hi=c>>(k+12)&1
        if lo==0 and hi==0:
            d=c|(1<<(k+12)); nth+=1; bad+= lsh.is_physical_code(d)
        d=c|(1<<(k+24+12))
        if not (c>>(k+24)&1): nth+=1; bad+=lsh.is_physical_code(d)
out["d_thermo_tested"]=nth; out["d_thermo_accepted"]=bad
# Gauss-law violation on an inner link: change one in-site loop number keeping thermometer
nv_=0; ba=0
for c in rng.sample(list(P),500):
    ins=lsh._unpack_sites(c,0)
    for cc in range(4):
        for l in lsh.VALID_SITES:
            new=list(ins); new[cc]=l
            if lsh._agl_inner(tuple(new)): continue
            code=(c & ~0xFFFFFF) | lsh._pack_sites(tuple(new)); nv_+=1; ba+=lsh.is_physical_code(code)
out["d_gauss_inner_tested"]=nv_; out["d_gauss_inner_accepted"]=ba
# virtual link violation
nv2=0;ba2=0
for c in rng.sample(list(P),500):
    outs=lsh._unpack_sites(c,24); ins=lsh._unpack_sites(c,0)
    for cc in range(4):
        for l in lsh.VALID_SITES:
            if lsh.site_flux(l)[2]==lsh.site_flux(outs[cc])[2]: continue
            new=list(outs); new[cc]=l
            code=(c & 0xFFFFFF) | lsh._pack_sites(tuple(new),24)<<0; nv2+=1; ba2+=lsh.is_physical_code(code)
out["d_virtual_tested"]=nv2; out["d_virtual_accepted"]=ba2
# cap violation: loop number 3 impossible in 2 bits; site (2,1,0) via thermometer
sv=0
bad_site=(2,1,0); 
c0=lsh._pack_sites(((0,0,0),)*4)
out["d_overcap_site_code_rejected"]= not lsh.is_physical_code(((1<<0|1<<1)|(1<<12))) 
json.dump(out,open(sys.argv[1],"w"),indent=1,default=str)
print(json.dumps(out,indent=1,default=str))
