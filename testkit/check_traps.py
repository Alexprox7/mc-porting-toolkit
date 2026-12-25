"""Traps that compile, work in dev and break only in the modpack (or silently). Each rule comes from a real port.
Usage: python check_traps.py <project dir>...   (build/, run*/ and backups are skipped). Exit 1 if something is found.
Heuristic: every line has to be read, some are fine (e.g. method_1234 is the real name of a vanilla lambda)."""
import pathlib, re, sys

LIVING = {'LivingEntityRenderState'}   # plus the project's own subclasses, filled by scan()
SKIP = re.compile(r'(^|/)(build|bin|reference|\.[^/]+|run[^/]*)/')
METHOD = r'(?:public|protected)\s+(?:final\s+)?void\s+%s\s*\([^)]*\)\s*\{'

def body(s, start):
    """Text of the block that opens at or after start (braces in strings are not handled)."""
    i = s.index('{', start); depth = 0
    for j in range(i, len(s)):
        depth += (s[j] == '{') - (s[j] == '}')
        if depth == 0: return s[i:j + 1]
    return s[i:]

def java(s):
    s = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m[0]), s, flags=re.S)
    s = re.sub(r'(?m)(?<![:"])//[^\n"]*$', lambda m: ' ' * len(m[0]), s)   # same length: line numbers stay right
    for m in re.finditer(METHOD % 'remove', s):
        b = body(s, m.start())
        if 'RemovalReason' in m[0] and not re.search(r'CHANGED_DIMENSION|shouldDestroy|\bKILLED\b|\bDISCARDED\b', b) \
                and re.sub(r'super\.remove\(\w+\);|[\s{}]', '', b):
            yield m.start(), 'remove() ignores the reason: Immersive Portals changes dimension with remove(CHANGED_DIMENSION)'
    for m in re.finditer(METHOD % 'tickRidden', s):   # (Player, Vec3) of LivingEntity, not helpers with other parameters
        if re.search(r'\(\s*(final )?Player \w+,\s*(final )?Vec3 \w+\s*\)', m[0]) and 'super.tickRidden' not in body(s, m.start()):
            yield m.start(), 'tickRidden() without super: PowerKeys drives the mob from there'
    if re.search(r'extends\s+(EntityRenderer|ThrownItemRenderer|ArrowRenderer)\b', s):
        for m in re.finditer(r'\bextends\s+\w+Renderer\s*<[^{]*\b(%s)\b|\bLivingEntityRenderState\b' % '|'.join(LIVING), re.sub(r'(?m)^import .*$', lambda i: ' ' * len(i[0]), s)):
            yield m.start(), 'LivingEntityRenderState in a non-living renderer: Accessories casts the entity to LivingEntity'
            break
    for m in re.finditer(r'broadcastEntityEvent\([^;]*?\(byte\)\s*(21|35|63)\s*\)', s):
        yield m.start(), f'entity event {m[1]} is reserved by vanilla: ClassCastException on the client'
    if '@Mixin' in s:
        for m in re.finditer(r'\b(?:field|method|class)_\d{3,}\b', s):
            yield m.start(), f'intermediary name {m[0]} in a mixin: fine only if it is a vanilla lambda'

def data(s):
    for m in re.finditer(r'"(?:minecraft:)?generic\.\w+"', s):
        yield m.start(), f'{m[0]}: attributes lost the "generic." prefix in 1.21.2, the whole file is dropped'
    for m in re.finditer(r'"parent"\s*:\s*"(?:minecraft:)?builtin/entity"', s):
        yield m.start(), 'parent builtin/entity is gone in 1.21.4: use minecraft:special in items/<id>.json'

def scan(root):
    root = pathlib.Path(root)
    up = {m[1]: m[2] for f in root.rglob('*State.java') if not SKIP.search(f.relative_to(root).as_posix())
          for m in re.finditer(r'\bclass (\w+)(?:<[^{]*?>)?\s+extends\s+(\w+)', f.read_text(encoding='utf-8', errors='replace'))}
    while new := {k for k, v in up.items() if v in LIVING} - LIVING: LIVING.update(new)
    for f in sorted(root.rglob('*')):
        rel = f.relative_to(root).as_posix()
        if f.suffix not in ('.java', '.json') or SKIP.search(rel): continue
        s = f.read_text(encoding='utf-8', errors='replace')
        for pos, msg in (java if f.suffix == '.java' else data)(s):
            yield f'{rel}:{s.count(chr(10), 0, pos) + 1}: {msg}'

if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    found = [l for r in sys.argv[1:] for l in scan(r)]
    print('\n'.join(found)); print(len(found), 'to read')
    sys.exit(bool(found))
