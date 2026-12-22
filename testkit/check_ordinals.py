# Lists @At(INVOKE/FIELD) with an ordinal and counts the real matches in the target method (mixincheck ignores ordinals).
# Usage: python check_ordinals.py <src/main/java> --jar <Minecraft jar, Mojang names>
import os, re, subprocess, pathlib, sys, functools
src, jar = sys.argv[1], sys.argv[sys.argv.index('--jar') + 1]
JP = os.path.join(os.environ['JAVA_HOME'], 'bin', 'javap') if 'JAVA_HOME' in os.environ else 'javap'
@functools.lru_cache(None)
def code(cls):
    r = subprocess.run([JP, '-p', '-c', '-s', '-cp', jar, cls], capture_output=True, text=True).stdout
    out = {}; name = None
    for line in r.splitlines():
        m = re.match(r'  \S.*?([\w<>$]+)\(.*\).*;$', line)
        if m: name = m.group(1); out.setdefault(name, []); out[name].append([]); continue
        if line.startswith('  static {}'): name = '<clinit>'; out[name] = [[]]
        if name and re.match(r'\s+\d+: ', line): out[name][-1].append(line)
    return out
bad = 0
for f in pathlib.Path(src).rglob('*.java'):
    s = f.read_text(encoding='utf-8')
    if '@Mixin' not in s: continue
    m = re.search(r'@Mixin\((.*?)\)\s*(?://.*)?\n', s, re.S)
    names = re.findall(r'([\w.]+)\.class', m.group(1))
    imports = dict((i.split('.')[-1], i) for i in re.findall(r'^import ([\w.]+);', s, re.M))
    for t in re.finditer(r'target\s*=\s*"L?([^;"]+);([\w<>$]+)([^"]*)"\s*(?://[^\n]*)?,\s*(?:\w+\s*=\s*[\w.]+,\s*)?ordinal\s*=\s*(\d+)', s):
        meths = re.findall(r'method\s*=\s*\{?\s*"([^"]+)"', s[:t.start()])
        if meths:
            meth = re.sub(r'\(.*', '', meths[-1]).split(';')[-1]
            for n in names:
                full = imports.get(n.split('.')[0], n) + ''.join('$' + p for p in n.split('.')[1:])
                own = full.replace('.', '/')
                desc = t.group(3).lstrip(':')
                counts = [sum(1 for l in body if t.group(2).strip('<>') in l and l.rstrip().endswith((':' if True else '') + desc)
                              and (t.group(1) + '.' in l or t.group(1) == own)) for body in code(full).get(meth, [])]
                ok = any(c > int(t.group(4)) for c in counts)
                bad += not ok
                print('OK ' if ok else 'BAD', f.name, meth, t.group(1).split('/')[-1] + '.' + t.group(2), 'ordinal', t.group(4), 'found', counts)
print('bad:', bad)
