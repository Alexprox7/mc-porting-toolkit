"""Static check of MixinExtras @Local captures against the LocalVariableTable of the target methods
(dev jar with Mojang names + LVT). Checks index=N (slot holds that type), ordinal=k (k+1 locals of that type) and
implicit captures (at least one local of that type; >1 is reported as AMBIGUOUS since Mixin needs exactly one in scope).
Usage: check_locals.py <java src root>... [--mc 1.21.4]"""
import re, subprocess, sys, pathlib, functools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _mc import JAVAP, take_mc
JAR, ARGS = take_mc(sys.argv[1:])
PRIM = {'Z': 'boolean', 'I': 'int', 'J': 'long', 'F': 'float', 'D': 'double', 'B': 'byte', 'S': 'short', 'C': 'char'}
@functools.lru_cache(None)
def methods(cls):
    r = subprocess.run([JAVAP, '-p', '-c', '-l', '-cp', JAR, cls], capture_output=True, text=True)
    if r.returncode: return None
    out, cur = {}, None
    for line in r.stdout.splitlines():
        m = re.match(r'  \S.*?([\w$<>]+)\((.*)\)( throws .*)?;$', line)
        if m:
            name = m.group(1).split('.')[-1]
            if name == cls.split('.')[-1].split('$')[-1]: name = '<init>'
            cur = []; out.setdefault(name, []).append(cur); continue
        m = re.match(r'\s+\d+\s+\d+\s+(\d+)\s+(\S+)\s+(\S+)$', line)
        if m and cur is not None:
            sig = m.group(3)
            t = PRIM.get(sig, sig[1:-1].split('/')[-1].split('$')[-1] if sig.startswith('L') else sig)
            cur.append((int(m.group(1)), m.group(2), t))
    return out
def simple(t):
    t = re.sub(r'<.*>', '', t).strip(); return t.split('.')[-1]
bad = 0
for root in ARGS:
    for p in pathlib.Path(root).rglob('*.java'):
        s = p.read_text(encoding='utf-8', errors='replace')
        if '@Local' not in s or '@Mixin' not in s: continue
        imports = dict((i.split('.')[-1], i) for i in re.findall(r'import ([\w.]+);', s))
        for mix in re.finditer(r'@Mixin\s*\(\s*(?:value\s*=\s*)?\{?\s*([\w.]+)\.class', s):
            t = mix.group(1); outer = t.split('.')[0]
            if outer not in imports: continue
            fq = imports[outer] + ''.join('$' + x for x in t.split('.')[1:])
            if not fq.startswith('net.minecraft'): continue
            ms = methods(fq)
            if ms is None: continue
            # handlers: annotation with method = "..." then the handler parameter list
            for h in re.finditer(r'method\s*=\s*\{?\s*"([^"]+)"(?:[^;{]*?)\)\s*(?:\n|\s)*(?:@\w+(?:\([^)]*\))?\s*)*(?:public|private|protected)?\s*(?:static\s+)?[\w<>\[\]., ?]+\s+[\w$]+\s*\(([^{]*)\)\s*\{', s[mix.end():], re.S):
                mname = re.sub(r'\(.*', '', h.group(1)).split(';')[-1] or h.group(1)
                mname = mname.split('(')[0]
                if mname not in ms: continue
                lvt = [e for m in ms[mname] for e in m]
                for loc in re.finditer(r'@Local(?:\(([^)]*)\))?\s+(?:final\s+)?([\w.<>?, \[\]]+?)\s+\w+\s*[,)]', h.group(2) + ')'):
                    args, typ = loc.group(1) or '', simple(loc.group(2))
                    if 'argsOnly' in args: continue
                    same = [e for e in lvt if e[2] == typ]
                    idx = re.search(r'index\s*=\s*(\d+)', args); ordn = re.search(r'ordinal\s*=\s*(\d+)', args)
                    if idx:
                        ok = any(e[0] == int(idx.group(1)) for e in same)
                        msg = f'index {idx.group(1)} {typ}: slots of that type {sorted(set(e[0] for e in same))}'
                    elif ordn:
                        ok = len(set((e[0], e[1]) for e in same)) > int(ordn.group(1)); msg = f'ordinal {ordn.group(1)} {typ}: {len(same)} locals'
                    else:
                        ok = len(same) >= 1; msg = f'implicit {typ}: {len(same)} locals ' + ('AMBIGUOUS' if len(set(e[1] for e in same)) > 1 else '')
                        if ok and 'AMBIGUOUS' in msg: print(f'WARN {p.name} {fq.split(".")[-1]}.{mname}: {msg}')
                    if not ok: bad += 1; print(f'BAD  {p.name} {fq.split(".")[-1]}.{mname}: {msg}')
print('bad:', bad)
sys.exit(1 if bad else 0)
