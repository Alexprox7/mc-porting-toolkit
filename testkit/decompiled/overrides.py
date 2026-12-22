"""Mette @Override ai metodi con nome SRG (m_123_ = ridefinizioni di metodi vanilla) nel decompilato, prima di srg2moj: overrides.py <cartella>"""
import sys,re,pathlib
n=0
D=re.compile(r'^\s*(?:(?:public|protected|default|final|synchronized|abstract)\s+)+(?:<[^>]+>\s+)?[\w.<>\[\], ?]+\s+m_\d+_\(')
for f in pathlib.Path(sys.argv[1]).rglob('*.java'):
    o=[]
    for y in f.read_text(encoding='utf8').replace('\r\n','\n').split('\n'):
        if D.match(y) and ' static ' not in y and not any('@Override' in q or '@Shadow' in q for q in o[-2:]):
            o.append(re.match(r'\s*',y)[0]+'@Override'); n+=1
        o.append(y)
    f.write_text('\n'.join(o),encoding='utf8',newline='\n')
print(n,'@Override aggiunti')
