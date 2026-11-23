import re,glob,os,itertools,sys,json
files=sorted(glob.glob('docs/paper/sections/*.tex'))+['docs/paper/main.tex']
pat=re.compile(r'((?:docs|results|reports|src|compress|scripts|tools|refs|notes|prompts|tests|lean|Lean|CLAUDE\.md|figures)/[A-Za-z0-9_./\-\*\{\},<>]+|CLAUDE\.md)')
def expand(p):
    m=re.search(r'\{([^{}]*)\}',p)
    if not m: return [p]
    out=[]
    for a in m.group(1).split(','):
        out+=expand(p[:m.start()]+a+p[m.end():])
    return out
missing=[];ok=0;skipped=[]
for f in files:
    for i,l in enumerate(open(f),1):
        if not l.lstrip().startswith('%'): continue
        if 'src' not in l and not l.lstrip().startswith('%  ') : 
            pass
        for m in pat.finditer(l):
            p=m.group(1).rstrip('.,;:)')
            p=p.replace('\\_','_')
            if '<' in p or '...' in p: skipped.append((f,i,p)); continue
            if p.endswith('@'): p=p[:-1]
            for q in expand(p):
                # strip trailing punctuation / line refs like file.py:7-10
                q=re.sub(r':[0-9\-]+$','',q)
                q=q.rstrip('/')
                if glob.glob(q) or os.path.exists(q) or (re.search(r"/\d{3}$",q) and glob.glob(q+"-*")) or re.search(r"round-0N?N?\.json|round-00N",q): ok+=1
                else: missing.append((f.split('/')[-1],i,q))
print('ok',ok,'missing',len(missing),'skipped',len(skipped))
for x in missing: print(x)
print('skipped (placeholders):')
for x in skipped[:20]: print(x)
