import re,sys,glob,os,collections
old,new=sys.argv[1],sys.argv[2]
src=open('results/tester/453/sentdiff.py').read()
exec(src.split("oldsets=")[0].split("old,new=sys.argv[1],sys.argv[2]")[1])
# token-level presence
def alltoks(d):
    c=collections.Counter()
    for f in glob.glob(d+'/*.tex'):
        t=clean(open(f).read()); c.update(x for x in tok.findall(t))
    return c
o,n=alltoks(old),alltoks(new)
sigf=lambda k: len(k.replace('.',''))>=3 or '.' in k
print('TOKENS PRESENT IN OLD, ABSENT FROM NEW (significant):',sorted([k for k in o if sigf(k) and n[k]==0],key=lambda x:(len(x),x)))
print('TOKENS PRESENT IN NEW, ABSENT FROM OLD (significant):',sorted([k for k in n if sigf(k) and o[k]==0],key=lambda x:(len(x),x)))
# sentence-level alignment by number overlap
olds=[]
for f in glob.glob(old+'/*.tex'):
    for s in sents(f):
        k=sig(s)
        if len(k)>=3: olds.append((os.path.basename(f),s,collections.Counter(k)))
for f in sorted(glob.glob(new+'/*.tex')):
    for s in sents(f):
        k=sig(s)
        if len(k)<3: continue
        cn=collections.Counter(k)
        best=max(olds,key=lambda x: sum((cn&x[2]).values())/(sum((cn|x[2]).values())))
        j=sum((cn&best[2]).values())/sum((cn|best[2]).values())
        if j==1.0: continue
        if j>=0.5:
            add=list((cn-best[2]).elements()); rem=list((best[2]-cn).elements())
            print('##',os.path.basename(f),'J=%.2f'%j,'| +',add,'| -',rem)
            print('    ',s[:150])
