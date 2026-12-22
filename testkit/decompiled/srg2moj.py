"""SRG (m_123_/f_123_) -> Mojang nel sorgente decompilato: srg2moj.py <mcp_config.zip> <client.txt mojang> <cartella sorgenti>"""
import sys,re,zipfile,pathlib
z=zipfile.ZipFile(sys.argv[1]); tsrg=z.read('config/joined.tsrg').decode().splitlines()
moj={}; cls=None; o2m={}
lines=open(sys.argv[2],encoding='utf8').read().splitlines()
for l in lines:
    if l and l[0] not in ' #':
        a,b=l.rstrip(':').split(' -> '); o2m[b]=a
m2o={v:k for k,v in o2m.items()}
P={'void':'V','int':'I','boolean':'Z','byte':'B','char':'C','short':'S','long':'J','float':'F','double':'D'}
def d(t):
    n=t.count('[]'); t=t.replace('[]','')
    return '['*n+(P[t] if t in P else 'L'+m2o.get(t,t).replace('.','/')+';')
for l in lines:
    if not l or l[0]=='#': continue
    if l[0]!=' ': cls=l.rstrip(':').split(' -> ')[1]; continue
    a,b=l.strip().split(' -> '); a=re.sub(r'^\d+:\d+:','',a); r,n=a.split(' ',1)
    if '(' in n:
        n,args=n[:-1].split('('); moj[(cls,b,'('+''.join(d(x) for x in args.split(',') if x)+')'+d(r))]=n
    else: moj[(cls,b)]=n
s2m={}; cls=None
for l in tsrg[1:]:
    if l.startswith('\t\t'): continue
    p=l.strip().split(' ')
    if l[0]!='\t': cls=p[0].replace('/','.'); continue
    if len(p)==3 and not p[1].startswith('('): k=(cls,p[0]); s=p[1]
    elif len(p)==3: k=(cls,p[0]); s=p[1]
    if len(p)>=4: k=(cls,p[0],p[1]); s=p[2]
    if k in moj and re.match(r'[mf]_\d+_',s): s2m[s]=moj[k]
print(len(s2m),'nomi')
miss=set(); c=0
def r(m):
    global c
    if m[0] in s2m: c+=1; return s2m[m[0]]
    miss.add(m[0]); return m[0]
for f in pathlib.Path(sys.argv[3]).rglob('*.java'):
    t=f.read_text(encoding='utf8'); f.write_text(re.sub(r'\b[mf]_\d+_\b',r,t),encoding='utf8',newline='\n')
print(c,'sostituzioni, mancanti',miss)
