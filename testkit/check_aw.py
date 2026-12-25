"""Lists access-widener lines whose class/member does not exist in the Minecraft jar (javap -p -s). Usage: check_aw.py <aw> [--mc 1.21.4]..."""
import re, subprocess, sys, functools, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _mc import JAVAP, take_mc
JAR, ARGS = take_mc(sys.argv[1:])
@functools.lru_cache(None)
def members(cls):
    r = subprocess.run([JAVAP, '-p', '-s', '-cp', JAR, cls.replace('/', '.')], capture_output=True, text=True)
    if r.returncode: return None
    out, lines = set(), r.stdout.splitlines()
    for a, b in zip(lines, lines[1:]):
        m = re.search(r'([\w$<>]+)(\(|;$)', a.split('=')[0]) if 'descriptor:' in b else None
        if m:
            name = m.group(1)
            if '(' in a and name.split('$')[-1] == cls.split('/')[-1].split('$')[-1]: name = '<init>'
            out.add((name, b.split('descriptor:')[1].strip()))
    return out
bad = 0
if not ARGS or not all(pathlib.Path(f).is_file() for f in ARGS): sys.exit('give the .accesswidener file(s), not a folder: ' + __doc__)
for f in ARGS:
    for i, line in enumerate(pathlib.Path(f).read_text().splitlines(), 1):
        t = line.split('#')[0].split()
        if len(t) < 3 or t[0].startswith('accessWidener'): continue
        ms = members(t[2])
        ok = ms is not None and (t[1] == 'class' or (t[3], t[4]) in ms)
        if not ok: bad += 1; print(f'{f}:{i}: {line.strip()}')
print('bad lines:', bad)
sys.exit(1 if bad else 0)
