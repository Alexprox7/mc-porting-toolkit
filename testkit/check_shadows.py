"""Static check that @Shadow / @Accessor / @Invoker members of mixins exist in their Minecraft target (javap -p).
Usage: check_shadows.py <java src root>... [--mc 1.21.4] ; prints one line per missing member. Names only (no descriptors)."""
import re, subprocess, sys, pathlib, functools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _mc import JAVAP, take_mc
JAR, ARGS = take_mc(sys.argv[1:])
@functools.lru_cache(None)
def members(cls):
    r = subprocess.run([JAVAP, '-p', '-cp', JAR, cls], capture_output=True, text=True)
    if r.returncode: return None
    names = set()
    for line in r.stdout.splitlines()[1:]:
        m = re.search(r'([\w$]+)(\(|;$| =)', line)
        if m: names.add(m.group(1))
        m = re.search(r'([\w$]+)\(([^)]*)\)', line)
        if m: names.add(m.group(1) + '/' + str(len([x for x in m.group(2).split(',') if x.strip()])))
        # a constructor line: @Invoker("<init>") targets it (enum constructors show no synthetic name/ordinal, so no arity check)
        if m and m.group(1) in (cls.rsplit('.', 1)[-1], cls.rsplit('$', 1)[-1]): names.add('<init>')
    sup = re.search(r'extends ([\w.$]+)', r.stdout.splitlines()[1] if len(r.stdout.splitlines()) > 1 else '')
    if sup and sup.group(1).startswith('net.minecraft'):
        names |= members(sup.group(1)) or set()
    return names
bad = 0
for root in ARGS:
    for p in pathlib.Path(root).rglob('*.java'):
        s = p.read_text(encoding='utf-8', errors='replace')
        if '@Mixin' not in s: continue
        imports = dict((i.split('.')[-1], i) for i in re.findall(r'import ([\w.]+);', s))
        pkg = re.search(r'package ([\w.]+);', s).group(1)
        # each @Mixin(...) applies to the class body that follows it (inner mixins included)
        parts = re.split(r'(@Mixin\s*\((?:[^()]|\([^()]*\))*\))', s)
        for i in range(1, len(parts), 2):
            head, body = parts[i], parts[i + 1]
            # cut the body at the next nested mixin (already in parts) - good enough
            targets = re.findall(r'([\w.]+)\.class', head) + re.findall(r'targets\s*=\s*"([^"]+)"', head)
            for t in targets:
                outer = t.split('.')[0]
                fq = imports.get(outer, t if t.startswith('net.') else None)
                if fq is None: continue
                fq = fq + ''.join('$' + x for x in t.split('.')[1:]) if outer in imports else t.replace('/', '.')
                if not fq.startswith('net.minecraft') and not fq.startswith('com.mojang'): continue
                ms = members(fq)
                if ms is None: print(f'{p.name}: target {fq} NOT FOUND'); bad += 1; continue
                for m in re.finditer(r'@Shadow(?:\([^)]*\))?\s+(?:@\w+(?:\([^)]*\))?\s+)*((?:[\w<>\[\],.? ]+\s+)+?)(\w+)\s*([;(=])', body):
                    name = m.group(2)
                    if name not in ms: print(f'{p.name}: @Shadow {name} missing in {fq}'); bad += 1; continue
                    if m.group(3) == '(':
                        params = body[m.end():body.index(')', m.end())]
                        n = len([x for x in re.sub(r'<[^>]*>', '', params).split(',') if x.strip()])
                        if f'{name}/{n}' not in ms: print(f'{p.name}: @Shadow {name} with {n} params missing in {fq}'); bad += 1
                for m in re.finditer(r'@(Accessor|Invoker)\(\s*(?:value\s*=\s*)?"([^"]+)"', body):
                    if m.group(2) not in ms: print(f'{p.name}: @{m.group(1)} {m.group(2)} missing in {fq}'); bad += 1
print('missing:', bad)
sys.exit(1 if bad else 0)
