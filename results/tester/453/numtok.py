import re,sys,glob,os,collections,json
old=sys.argv[1]; new=sys.argv[2]
def strip(t):
    out=[]
    for l in t.split('\n'):
        l=re.sub(r'(?<!\\)%.*$','',l)
        out.append(l)
    t='\n'.join(out)
    t=re.sub(r'\\label\{[^}]*\}|\\ref\{[^}]*\}|\\cite\{[^}]*\}|\\cref\{[^}]*\}|\\eqref\{[^}]*\}','',t)
    t=t.replace('\\,','').replace('~',' ').replace('{,}','').replace('\;','').replace('\\ ','')
    return t
tok=re.compile(r'(?<![A-Za-z\\])\d+(?:\.\d+)?')
def toks(path):
    t=strip(open(path).read())
    return collections.Counter(tok.findall(t))
files=sorted(os.path.basename(f) for f in glob.glob(old+'/*.tex'))
tot_old=collections.Counter(); tot_new=collections.Counter()
for f in files:
    if not os.path.exists(os.path.join(new,f)): print('missing',f); continue
    a=toks(os.path.join(old,f)); b=toks(os.path.join(new,f))
    tot_old+=a
    print('==',f,'old tokens',sum(a.values()),'new',sum(b.values()))
    gone=a-b
    print('  removed from this file (count):',dict(gone))
for f in glob.glob(new+'/*.tex'):
    tot_new+=toks(f)
if os.path.exists(new+'/app-details.tex'): pass
print('== GLOBAL: tokens in old not in new (multiset):',dict(tot_old-tot_new))
print('== GLOBAL: tokens in new not in old (multiset):',dict(tot_new-tot_old))
