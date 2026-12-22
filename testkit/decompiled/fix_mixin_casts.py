"""Vineflower drops the (Object) of `(Target)(Object)this` in mixin classes; put it back. Usage: fix_mixin_casts.py <source dir>..."""
import pathlib, re, sys
pat = re.compile(r'\((\w[\w.]*(?:<[^()]*?>)?(?:\[\])?)\)this\b')
n = 0
for root in sys.argv[1:]:
    for f in pathlib.Path(root).rglob('*.java'):
        s = f.read_text(encoding='utf-8')
        if '@Mixin' not in s:
            continue
        t = pat.sub(lambda m: m.group(0) if m.group(1) == 'Object' else f'({m.group(1)})(Object)this', s)
        if t != s:
            n += len(pat.findall(s))
            f.write_bytes(t.encode('utf-8'))
print('casts fixed:', n)
