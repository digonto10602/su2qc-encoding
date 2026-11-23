import re,sys,glob,os,collections
old,new=sys.argv[1],sys.argv[2]
def clean(t):
    t=re.sub(r'(?<!\\)%.*$','',t,flags=re.M)
    t=re.sub(r'\\label\{[^}]*\}|\\ref\{[^}]*\}|\\eqref\{[^}]*\}|\\cite\{[^}]*\}|\\cref\{[^}]*\}','',t)
    t=t.replace('\\,','').replace('{,}','').replace('~',' ').replace('\;','')
    return t
tok=re.compile(r'(?<![A-Za-z\\_])\d+(?:\.\d+)?')
def sents(path):
    t=clean(open(path).read())
    t=re.sub(r'\s+',' ',t)
    # split on sentence end and on table row separators
    parts=re.split(r'(?<=[a-z\)\$\}])\.\s+(?=[A-Z\\])|\\\\|\\hline|\\begin\{|\\end\{|\\item|\\paragraph|\\section|\\subsection|\\caption',t)
    return [p.strip() for p in parts if p.strip()]
def sig(s):
    ts=[x for x in tok.findall(s) if len(x.replace('.',''))>=2 or '.' in x]
    return tuple(sorted(ts))
oldsets=collections.Counter()
for f in glob.glob(old+'/*.tex'):
    for s in sents(f):
        k=sig(s)
        if k: oldsets[k]+=1
oldtok=collections.Counter()
for f in glob.glob(old+'/*.tex'):
    for s in sents(f):
        for x in sig(s): oldtok[x]+=1
out=[]
for f in sorted(glob.glob(new+'/*.tex')):
    for s in sents(f):
        k=sig(s)
        if not k: continue
        if k in oldsets: continue
        # subset check: all tokens appear somewhere in old (as multiset w/ count>0)
        missing=[x for x in k if oldtok[x]==0]
        out.append((os.path.basename(f),missing,s))
for f,m,s in out:
    print('##',f,'| NEWTOKENS:',m)
    print('   ',s[:400])
