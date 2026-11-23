import re,sys,glob,os,collections,difflib
old,new=sys.argv[1],sys.argv[2]
exec(open('results/tester/453/sentdiff.py').read().split("oldsets=")[0].split("old,new=sys.argv[1],sys.argv[2]")[1])
olds=[]
for f in glob.glob(old+'/*.tex'):
    for s in sents(f): olds.append((os.path.basename(f),s))
oldkeys=set(sig(s) for _,s in olds)
def words(s): return set(re.findall(r'[A-Za-z]{4,}',s))
for f in sorted(glob.glob(new+'/*.tex')):
    for s in sents(f):
        k=sig(s)
        if not k or k in oldkeys: continue
        w=words(s)
        best=max(olds,key=lambda o: len(w&words(o[1]))/(1+len(w|words(o[1]))))
        sc=len(w&words(best[1]))/(1+len(w|words(best[1])))
        ko=sig(best[1])
        added=list((collections.Counter(k)-collections.Counter(ko)).elements())
        removed=list((collections.Counter(ko)-collections.Counter(k)).elements())
        print('##',os.path.basename(f),'sim=%.2f'%sc,'old-file',best[0])
        print('   NEW:',s[:230]); print('   +',added,' -',removed)
