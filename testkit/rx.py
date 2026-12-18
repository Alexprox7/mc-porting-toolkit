"""CRLF-preserving regex edits over Java files (from the Mowzie's Mobs port). rx(files, pattern, repl, flags) -> count."""
import re, pathlib
def files(root, sub=''):
    """Java files under root/sub (or the single file root/sub if it ends in .java)."""
    root = pathlib.Path(root)
    return sorted((root / sub).rglob('*.java')) if not sub.endswith('.java') else [root / sub]
def rx(paths, pattern, repl, flags=0, expect=None):
    total = 0; out = []
    for p in paths:
        b = p.read_bytes().decode('utf-8'); crlf = '\r\n' in b; s = b.replace('\r\n', '\n')
        s2, n = re.subn(pattern, repl, s, flags=flags)
        if n: out.append((p, (s2.replace('\n', '\r\n') if crlf else s2).encode('utf-8'))); total += n
    if expect is not None: assert total == expect, (pattern, total)  # checked before anything is written
    for p, data in out: p.write_bytes(data)
    return total
def add_import(p, imp):
    b = p.read_bytes().decode('utf-8'); crlf = '\r\n' in b; s = b.replace('\r\n', '\n')
    if f'import {imp};' in s: return
    s = re.sub(r'^(package [^;]+;\n)', r'\1\nimport ' + imp + ';', s, count=1, flags=re.M)
    p.write_bytes((s.replace('\n', '\r\n') if crlf else s).encode('utf-8'))
