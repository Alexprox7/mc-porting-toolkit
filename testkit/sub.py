"""Tiny CRLF-preserving replace helper (from the Mowzie's Mobs port). Put testkit on sys.path, then usage in scripts: from sub import sub, imp, delete
sub(path, old, new, count=1)  — old must exist (asserts); line endings of the file are preserved."""
import os, json
def _rd(p):
    b = open(p, 'rb').read().decode('utf-8'); crlf = '\r\n' in b
    return b.replace('\r\n', '\n'), crlf
def _wr(p, s, crlf):
    open(p, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8'))
def sub(p, old, new, count=1):
    s, crlf = _rd(p)
    n = s.count(old)
    assert n >= 1, f'not found in {p}: {old[:80]!r}'
    assert count == 0 or n == count, f'{n} matches (expected {count}) in {p}: {old[:80]!r}'
    _wr(p, s.replace(old, new), crlf)
def imp(p, cls):
    """Add `import cls;` after the package line unless already there (from the Rats port)."""
    s, crlf = _rd(p)
    if f'import {cls};' in s: return
    i = s.index(';', s.index('package ')) + 1
    _wr(p, s[:i] + f'\nimport {cls};' + s[i:], crlf)

def delete(*paths):
    for p in paths: os.remove(p)
def drop_mixin(json_path, name):
    d = json.load(open(json_path, encoding='utf-8'))
    for side in ('mixins', 'client', 'server'):
        if name in d.get(side, []): d[side].remove(name); break
    else: raise AssertionError(f'{name} not in {json_path}')
    json.dump(d, open(json_path, 'w', encoding='utf-8'), indent=2)

def drop_member(p, anchor, note, tag='1.21.4'):
    """Remove the class member that contains `anchor` (anchor may be any unique text inside its annotations or
    signature), including its annotations, leaving a one-line `// 1.21.4 port:` note.
    Braces are counted only outside parentheses and strings, so annotation arrays like args = {...} are safe."""
    import re
    s, crlf = _rd(p)
    assert s.count(anchor) == 1, f'anchor found {s.count(anchor)}x in {p}: {anchor!r}'
    i = s.index(anchor)
    lines_start = s.rfind('\n', 0, i) + 1
    # walk up to the first annotation line of this member (one-tab-or-4-space indented '@')
    start = lines_start
    while not re.match(r'(\t| {4})@', s[start:]):
        start = s.rfind('\n', 0, start - 1) + 1
    while True:
        prev = s.rfind('\n', 0, start - 1) + 1
        if prev < start and re.match(r'(\t| {4})@', s[prev:]): start = prev
        else: break
    indent = re.match(r'[ \t]*', s[start:]).group(0)
    j, paren, depth, in_str = start, 0, 0, None
    while True:
        c = s[j]
        if in_str:
            if c == '\\': j += 1
            elif c == in_str: in_str = None
        elif c in '"\'': in_str = c
        elif c == '(': paren += 1
        elif c == ')': paren -= 1
        elif paren == 0 and c == '{': depth += 1
        elif paren == 0 and c == '}':
            depth -= 1
            if depth == 0: break
        elif paren == 0 and depth == 0 and c == ';': break
        j += 1
    end = s.index('\n', j) + 1
    _wr(p, s[:start] + f'{indent}// {tag} port: {note}\n' + s[end:], crlf)
