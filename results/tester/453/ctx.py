import re,sys,glob,os,collections
sys.path.insert(0,'results/tester/453')
old,new=sys.argv[1],sys.argv[2]
want=set(sys.argv[3:])
def strip(t):
    t=re.sub(r'(?<!\\)%.*$','',t,flags=re.M)
    t=re.sub(r'\\label\{[^}]*\}|\\ref\{[^}]*\}|\\cite\{[^}]*\}','',t)
    return t.replace('\\,','').replace('{,}','')
tok=re.compile(r'(?<![A-Za-z\\])\d+(?:\.\d+)?')
for d in (new,):
  for f in sorted(glob.glob(d+'/*.tex')):
    t=strip(open(f).read())
    for m in tok.finditer(t):
        if m.group(0) in want:
            s=t[max(0,m.start()-70):m.end()+50].replace('\n',' ')
            print(os.path.basename(f),m.group(0),'|',s)
