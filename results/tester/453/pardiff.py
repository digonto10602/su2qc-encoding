import re,sys,glob,os,collections
old,new=sys.argv[1],sys.argv[2]
def clean(t):
    t=re.sub(r'(?<!\\)%.*$','',t,flags=re.M)
    t=re.sub(r'\\label\{[^}]*\}|\\ref\{[^}]*\}|\\eqref\{[^}]*\}|\\cite\{[^}]*\}|\\cref\{[^}]*\}','',t)
    return t.replace('\\,','').replace('{,}','').replace('~',' ').replace('\;','')
tok=re.compile(r'(?<![A-Za-z\\_])\d+(?:\.\d+)?')
def pars(path):
    t=clean(open(path).read())
    ps=re.split(r'\n\s*\n',t)
    return [re.sub(r'\s+',' ',p).strip() for p in ps if p.strip()]
def words(s): return set(re.findall(r'[A-Za-z]{4,}',s))
olds=[]
for f in sorted(glob.glob(old+'/*.tex')):
    for p in pars(f): olds.append((os.path.basename(f),p,words(p),collections.Counter(tok.findall(p))))
for f in sorted(glob.glob(new+'/*.tex')):
    for p in pars(f):
        nt=collections.Counter(tok.findall(p))
        if not nt: continue
        w=words(p)
        best=max(olds,key=lambda o: len(w&o[2])/(1+len(w|o[2])))
        sc=len(w&best[2])/(1+len(w|best[2]))
        add=nt-best[3]; rem=best[3]-nt
        # ignore trivial one-digit ints
        sig=lambda c:{k:v for k,v in c.items() if len(k.replace('.',''))>=2 or '.' in k}
        a,r=sig(add),sig(rem)
        if a:
            print('##',os.path.basename(f),'sim=%.2f'%sc,'vs',best[0])
            print('   NEW:',p[:160].replace('\n',' '))
            print('   ADDED:',a,'| REMOVED:',r)
