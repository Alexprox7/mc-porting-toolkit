#!/usr/bin/env python3
"""mcport - mechanical help for porting Minecraft mods between versions/loaders (see README.md).

  detect  <project dir>                 loader(s), MC version, mapping style, Java level, mixins, line endings
  fetch   <version>...                  download Mojang mappings + Fabric intermediary into ./mappings
  renames <from> <to> [-o out.json]     Mojang-name renames between two MC versions, bridged by Fabric intermediary
                                        (1.14 .. 1.21.11; mappings from the Loom cache or ./mappings)
  apply   <dir> --table T --build CMD   apply SAFE renames where the compiler fails, rebuilding until stable
                                        (writes in place: backups in .mcport-backup, log in mcport-changes.log)
  report  <build log> [--table T]       classify the remaining compiler errors (Markdown)
Python standard library only. Only `apply` modifies files: run it on a copy or a git branch.
"""
import argparse, json, os, re, sys
from pathlib import Path

LOOM_CACHE = Path.home() / '.gradle' / 'caches' / 'fabric-loom'
# Downloaded mappings live here. Mojang's mappings may not be redistributed: keep this folder local.
MAPPINGS_DIR = Path(__file__).resolve().parent / 'mappings'
SKIP_DIRS = {'build', '.gradle', '.git', 'run', 'run-prod', 'out', 'bin', 'node_modules', '.idea', 'reference', 'upstream'}

# ---------------------------------------------------------------- detect

# Package prefixes that exist under only one naming scheme (in imports).
MOJMAP_HINTS = ('net.minecraft.core.', 'net.minecraft.world.level.', 'net.minecraft.resources.', 'net.minecraft.world.entity.')
YARN_HINTS = ('net.minecraft.util.math.', 'net.minecraft.util.Identifier', 'net.minecraft.entity.', 'net.minecraft.server.world.')
IMPORT_RE = re.compile(r'^\s*import\s+(?:static\s+)?([\w.]+)', re.M)


def walk(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith('.')]
        for f in filenames:
            yield Path(dirpath) / f


def read(p):
    try:
        return p.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return ''


def props(text):
    out = {}
    for line in text.splitlines():
        m = re.match(r'\s*([\w.\-]+)\s*[=:]\s*(.*?)\s*$', line)
        if m and not line.lstrip().startswith('#'):
            out[m.group(1)] = m.group(2)
    return out


def detect(root):
    root = Path(root)
    files = list(walk(root))
    by_name = {}
    for f in files:
        by_name.setdefault(f.name, []).append(f)

    loaders = set()
    if 'fabric.mod.json' in by_name: loaders.add('fabric')
    if 'quilt.mod.json' in by_name: loaders.add('quilt')
    if 'neoforge.mods.toml' in by_name: loaders.add('neoforge')
    for p in by_name.get('mods.toml', []):
        loaders.add('neoforge' if 'neoforge' in read(p).lower() else 'forge')
    build_text = ''.join(read(p) for n in ('build.gradle', 'build.gradle.kts', 'settings.gradle', 'settings.gradle.kts')
                         for p in by_name.get(n, []))
    for plugin, loader in (('net.neoforged', 'neoforge'), ('net.minecraftforge.gradle', 'forge'), ('fabric-loom', 'fabric')):
        if plugin in build_text: loaders.add(loader)

    gp = {}
    for p in by_name.get('gradle.properties', []):
        gp.update(props(read(p)))
    mc = next((gp[k] for k in ('minecraft_version', 'mc_version', 'minecraftVersion', 'minecraft') if k in gp), None)
    if mc is None:
        for p in by_name.get('fabric.mod.json', []):
            m = re.search(r'"minecraft"\s*:\s*"([^"]+)"', read(p))
            if m: mc = m.group(1); break

    java_files = [f for f in files if f.suffix in ('.java', '.kt')]
    moj = yarn = inter = crlf = 0
    for f in java_files:
        raw = f.read_bytes()
        if b'\r\n' in raw: crlf += 1
        for imp in IMPORT_RE.findall(raw.decode('utf-8', 'replace')):
            if imp.startswith('net.minecraft.class_'): inter += 1
            elif imp.startswith(MOJMAP_HINTS): moj += 1
            elif imp.startswith(YARN_HINTS): yarn += 1
    if moj == yarn == inter == 0:
        mappings = 'unknown'
    else:
        mappings = max((('mojang', moj), ('yarn', yarn), ('intermediary', inter)), key=lambda t: t[1])[0]

    java = None
    m = re.search(r'languageVersion\s*(?:=|\.set\()\s*JavaLanguageVersion\.of\((\d+)\)', build_text) \
        or re.search(r'JavaVersion\.VERSION_(\d+)', build_text) or re.search(r'release\s*=\s*(\d+)', build_text)
    if m: java = int(m.group(1))

    mixin_cfgs = sorted({str(p.relative_to(root)) for p in files if p.name.endswith('.mixins.json')
                         or re.fullmatch(r'mixins?\.[\w.\-]+\.json', p.name)})
    mixin_classes = sum(1 for f in java_files if '@Mixin(' in read(f))

    return {
        'project': str(root),
        'loaders': sorted(loaders),
        'minecraft': mc,
        'mappings': mappings,
        'mapping_evidence': {'mojang_imports': moj, 'yarn_imports': yarn, 'intermediary_imports': inter},
        'java': java,
        'source_files': len(java_files),
        'mixin_configs': mixin_cfgs,
        'mixin_classes': mixin_classes,
        'crlf_files': crlf,
    }

# ---------------------------------------------------------------- renames


def find_tiny(version, cache=LOOM_CACHE):
    """A mappings.tiny (official, intermediary, named) for `version` from the Loom cache or `mcport fetch`, or None."""
    d = Path(cache) / version
    for p in sorted(d.glob('loom.mappings.*/mappings.tiny')) + [MAPPINGS_DIR / version / 'mappings.tiny']:
        if not p.is_file():
            continue
        with open(p, encoding='utf-8') as fh:
            header = fh.readline().rstrip('\n').split('\t')
        if header[:2] == ['tiny', '2'] and 'intermediary' in header and 'named' in header:
            return p
    return None


def load_tiny(path):
    """-> (classes {intermediary: named}, members {(cls_int, kind, member_int): (named, named_desc)})."""
    classes, members, first_to_named = {}, {}, {}
    with open(path, encoding='utf-8') as fh:
        ns = fh.readline().rstrip('\n').split('\t')[3:]
        ii, ni = ns.index('intermediary'), ns.index('named')
        cur = None
        for line in fh:
            t = line.rstrip('\n').split('\t')
            if t[0] == 'c':
                names = t[1:]
                cur = names[ii]
                classes[cur] = names[ni] or cur
                first_to_named[names[0]] = classes[cur]
            elif len(t) > 2 and t[0] == '' and t[1] in ('m', 'f') and cur:
                desc, names = t[2], t[3:]  # desc is written in the first namespace (official)
                members[(cur, t[1], names[ii])] = (names[ni] or names[ii], desc)
    remap = lambda d: re.sub(r'L([^;]+);', lambda m: 'L' + first_to_named.get(m.group(1), m.group(1)) + ';', d)
    return classes, {k: (n, remap(d)) for k, (n, d) in members.items()}


def dotted(internal):
    return internal.replace('/', '.').replace('$', '.')


def is_noise(name):
    return name.startswith(('method_', 'field_', 'comp_', 'lambda$', 'access$')) or '$' in name or name in ('<init>', '<clinit>')


def renames(src, dst, cache=LOOM_CACHE):
    a, b = find_tiny(src, cache), find_tiny(dst, cache)
    missing = [v for v, p in ((src, a), (dst, b)) if p is None]
    if missing:
        raise SystemExit(f"mappings not found in {cache} for {', '.join(missing)}. Intermediary exists only for 1.14..1.21.11; "
                         f"for a cached version Loom must have prepared it (build any Loom project for that version once).")
    a_cls, a_mem = load_tiny(a)
    b_cls, b_mem = load_tiny(b)

    classes = {dotted(a_cls[k]): dotted(b_cls[k]) for k in a_cls if k in b_cls and a_cls[k] != b_cls[k]}
    removed_classes = sorted(dotted(a_cls[k]) for k in a_cls if k not in b_cls and not is_noise(a_cls[k].rsplit('/', 1)[-1]))
    internal = {a_cls[k]: b_cls[k] for k in a_cls if k in b_cls}
    as_new = lambda d: re.sub(r'L([^;]+);', lambda m: 'L' + internal.get(m.group(1), m.group(1)) + ';', d)

    # A rename is only "safe" when the signature is unchanged once class renames are applied:
    # 1.21.1 Entity.hurt(DamageSource,float) -> 1.21.4 hurtClient(DamageSource) shares an intermediary name but is not
    # the same API (the right port is hurtServer). Those go to `signature_changed`, never applied automatically.
    methods, fields, changed = [], [], []
    for (c, kind, mi), (name, desc) in a_mem.items():
        nb = b_mem.get((c, kind, mi))
        if nb is None or nb[0] == name or is_noise(name):
            continue
        entry = {'owner': dotted(a_cls.get(c, c)), 'new_owner': dotted(b_cls.get(c, c)), 'old': name, 'new': nb[0]}
        if as_new(desc) != nb[1]:
            changed.append({**entry, 'kind': 'method' if kind == 'm' else 'field', 'desc': desc, 'new_desc': nb[1]})
        elif kind == 'm':
            methods.append({**entry, 'desc': desc})
        else:
            fields.append(entry)

    # Heuristic suggestions: in a surviving class, exactly one removed and one added member with the same signature
    # (1.21.1 Direction.getNormal()Vec3i -> 1.21.4 getUnitVec3i()Vec3i, a new intermediary name). Never applied.
    gone, new = {}, {}
    for (c, kind, mi), (name, desc) in a_mem.items():
        if (c, kind, mi) not in b_mem and c in b_cls and not is_noise(name):
            gone.setdefault((c, kind, as_new(desc)), []).append(name)
    for (c, kind, mi), (name, desc) in b_mem.items():
        if (c, kind, mi) not in a_mem and c in a_cls and not is_noise(name):
            new.setdefault((c, kind, desc), []).append(name)
    suggested = [{'owner': dotted(a_cls[c]), 'kind': 'method' if kind == 'm' else 'field', 'old': g[0], 'new': n[0], 'desc': d}
                 for (c, kind, d), g in gone.items() if len(g) == 1 and len(n := new.get((c, kind, d), [])) == 1]

    caution = [{**e, 'note': CAUTION[(e['owner'].rsplit('.', 1)[-1], e['old'], e['new'])]}
               for e in methods + fields if (e['owner'].rsplit('.', 1)[-1], e['old'], e['new']) in CAUTION]
    methods = [e for e in methods if not any(c['old'] == e['old'] and c['owner'] == e['owner'] for c in caution)]
    fields = [e for e in fields if not any(c['old'] == e['old'] and c['owner'] == e['owner'] for c in caution)]

    key = lambda e: (e['owner'], e['old'])
    return {'from': src, 'to': dst, 'mappings': [str(a), str(b)],
            'classes': dict(sorted(classes.items())), 'methods': sorted(methods, key=key), 'fields': sorted(fields, key=key),
            'caution': sorted(caution, key=key), 'signature_changed': sorted(changed, key=key),
            'suggested': sorted(suggested, key=key), 'removed_classes': removed_classes}


# Same intermediary name AND same signature, but the meaning changed: never applied, always reported.
# Add every new case found in a real port here, with its source.
CAUTION = {
    ('LevelHeightAccessor', 'getMaxBuildHeight', 'getMaxY'):
        '1.21.2: il vecchio valore era escluso (prima Y fuori dal mondo), getMaxY è incluso (ultima Y dentro): '
        'vecchio == getMaxY() + 1 nei calcoli della mod; ma se il valore va a un metodo vanilla cambiato insieme '
        '(es. RandomPos.moveUpOutOfSolid, ora con <=) si passa getMaxY() senza +1. Fonte: porting VS2 1.21.1→1.21.4.',
    ('LevelHeightAccessor', 'getMaxSection', 'getMaxSectionY'):
        '1.21.2: come getMaxY, ora incluso: vecchio == getMaxSectionY() + 1. Fonte: porting VS2 (ShipPlantMower.kt).',
}

# ---------------------------------------------------------------- fetch (Mojang mappings + Fabric intermediary)

PRIMITIVES = {'void': 'V', 'boolean': 'Z', 'byte': 'B', 'char': 'C', 'short': 'S', 'int': 'I', 'long': 'J',
              'float': 'F', 'double': 'D'}
PG_METHOD = re.compile(r'^\s+(?:\d+:\d+(?::\d+:\d+)?:)?(\S+) ([^ (]+)\(([^)]*)\) -> (\S+)$')
PG_FIELD = re.compile(r'^\s+(\S+) (\S+) -> (\S+)$')


def parse_proguard(paths):
    """Mojang mappings -> (classes {obf: named_internal}, methods {(obf_cls, obf, named_sig)}, fields)."""
    classes, methods, fields = {}, [], []
    for path in paths:
        cur = None
        for line in open(path, encoding='utf-8'):
            if line.startswith('#') or not line.strip() or line.lstrip().startswith('#'):
                continue
            if not line.startswith(' '):
                named, obf = line.rstrip(':\n').split(' -> ')
                cur = obf = obf.replace('.', '/')  # unobfuscated classes keep their package
                classes[obf] = named.replace('.', '/')
            elif (m := PG_METHOD.match(line)):
                if m.group(2).startswith('lambda$'):
                    continue  # Loom leaves synthetic lambdas unnamed; do the same
                methods.append((cur, m.group(4), m.group(2), m.group(1), m.group(3)))
            elif (m := PG_FIELD.match(line)):
                if '$' in m.group(2):
                    continue  # synthetic (this$0, $VALUES): Loom leaves them unnamed
                fields.append((cur, m.group(3), m.group(2)))
    return classes, methods, fields


def compose(intermediary_tiny, proguard_paths):
    """Build tiny v2 text with namespaces official, intermediary, named (what Loom produces for Mojang mappings)."""
    pg_cls, pg_methods, pg_fields = parse_proguard(proguard_paths)
    named2obf = {v: k for k, v in pg_cls.items()}

    def desc_of(t):
        dims = t.count('[]'); t = t.replace('[]', '')
        base = PRIMITIVES.get(t) or 'L' + named2obf.get(t.replace('.', '/'), t.replace('.', '/')) + ';'
        return '[' * dims + base

    m_named = {}
    for cls, obf, name, ret, params in pg_methods:
        d = '(' + ''.join(desc_of(p) for p in params.split(',') if p) + ')' + desc_of(ret)
        m_named[(cls, obf, d)] = name
    f_named = {(cls, obf): name for cls, obf, name in pg_fields}

    out = ['tiny\t2\t0\tofficial\tintermediary\tnamed']
    with open(intermediary_tiny, encoding='utf-8') as fh:
        header = fh.readline().rstrip('\n').split('\t')
        if header[3:5] != ['official', 'intermediary']:
            raise SystemExit(f'unexpected intermediary header: {header}')
        cur = None
        for line in fh:
            t = line.rstrip('\n').split('\t')
            if t[0] == 'c':
                cur = t[1]
                out.append(f'c\t{t[1]}\t{t[2]}\t{pg_cls.get(t[1], t[2])}')
            elif len(t) > 4 and t[0] == '' and t[1] in ('m', 'f'):
                kind, desc, obf, inter = t[1], t[2], t[3], t[4]
                named = m_named.get((cur, obf, desc)) if kind == 'm' else f_named.get((cur, obf))
                out.append(f'\t{kind}\t{desc}\t{obf}\t{inter}\t{named or inter}')
    return '\n'.join(out) + '\n'


def http_get(url):
    import urllib.request
    req = urllib.request.Request(url, headers={'User-Agent': 'mcport'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def fetch(version, dest=MAPPINGS_DIR):
    """Download Mojang mappings (piston-meta) and Fabric intermediary (maven.fabricmc.net), compose mappings.tiny."""
    import io, zipfile
    d = Path(dest) / version
    d.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(http_get('https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'))
    entry = next((v for v in manifest['versions'] if v['id'] == version), None)
    if entry is None:
        raise SystemExit(f'unknown Minecraft version {version}')
    downloads = json.loads(http_get(entry['url'])).get('downloads', {})
    txts = []
    for side in ('client', 'server'):
        if f'{side}_mappings' in downloads:
            p = d / f'{side}.txt'
            p.write_bytes(http_get(downloads[f'{side}_mappings']['url']))
            txts.append(p)
    if not txts:
        raise SystemExit(f'{version} has no Mojang mappings (before 1.14.4, or unobfuscated 26.1+)')
    jar = http_get(f'https://maven.fabricmc.net/net/fabricmc/intermediary/{version}/intermediary-{version}-v2.jar')
    inter = d / 'intermediary-v2.tiny'
    inter.write_bytes(zipfile.ZipFile(io.BytesIO(jar)).read('mappings/mappings.tiny'))
    (d / 'mappings.tiny').write_text(compose(inter, txts), encoding='utf-8')
    return d / 'mappings.tiny'

# ---------------------------------------------------------------- compiler errors

JAVAC_HEAD = re.compile(r'^(?P<file>(?:[A-Za-z]:)?[^:\n]+\.java):(?P<line>\d+): error: (?P<msg>.*)$')
KOTLIN_HEAD = re.compile(r'^e: (?:file:///)?(?P<file>(?:[A-Za-z]:)?[^:\n]+\.kts?)(?::(?P<line>\d+):(?P<col>\d+)|: \((?P<line2>\d+), (?P<col2>\d+)\)):? (?P<msg>.*)$')
SYMBOL = re.compile(r'^\s*symbol:\s+(?P<kind>class|method|variable|interface|enum|record|package) (?P<name>[\w$]+)')
LOCATION = re.compile(r'^\s*location:\s+(?:(?:class|interface|enum|record|package) (?P<cls>[\w.$]+)|variable \w+ of type (?P<type>[\w.$]+))')
# the old name now only exists with another signature (1.21.4 Direction.getNearest(Vec3); old one is getApproximateNearest)
OVERLOAD = re.compile(r'^(?:no suitable method found for (?P<n1>\w+)\(|method (?P<n2>\w+) in (?:class|interface|record|enum) (?P<cls>[\w.$]+)(?:<[^>]*>)? cannot be applied)')
CANDIDATE = re.compile(r'^\s*method (?P<cls>[\w$]+)\.(?:<[^>]*>)?\w+\(.*is not applicable')
KOTLIN_UNRESOLVED = re.compile(r"Unresolved reference:? '?(?P<name>[\w$]+)'?")


def parse_errors(text):
    """javac (as printed by Gradle) and Kotlin compiler errors -> list of dicts."""
    errors, lines = [], text.splitlines()
    for i, raw in enumerate(lines):
        if (m := JAVAC_HEAD.match(raw.strip())):
            e = {'file': m['file'], 'line': int(m['line']), 'msg': m['msg'], 'col': None}
            for j in range(i + 1, min(i + 8, len(lines))):
                nxt = lines[j]
                if JAVAC_HEAD.match(nxt.strip()) or nxt.startswith(('e: ', '> Task')):
                    break
                if e['col'] is None and nxt.strip() == '^':
                    e['col'] = nxt.index('^')
                if (s := SYMBOL.match(nxt)):
                    e['symbol_kind'], e['symbol'] = s['kind'], s['name']
                if (c := CANDIDATE.match(nxt)) and 'location' not in e:
                    e['location'] = c['cls']
                if (l := LOCATION.match(nxt)):
                    e['location'] = (l['cls'] or l['type']).rsplit('.', 1)[-1]
            if 'symbol' not in e and (o := OVERLOAD.match(e['msg'])):
                e['symbol_kind'], e['symbol'] = 'method', o['n1'] or o['n2']
                if o['cls']:
                    e['location'] = o['cls'].rsplit('.', 1)[-1]
            errors.append(e)
        elif (m := KOTLIN_HEAD.match(raw.strip())):
            e = {'file': m['file'], 'line': int(m['line'] or m['line2']), 'col': int(m['col'] or m['col2']) - 1, 'msg': m['msg']}
            if (u := KOTLIN_UNRESOLVED.search(m['msg'])):
                e['msg'], e['symbol_kind'], e['symbol'] = 'cannot find symbol', 'unknown', u['name']
            errors.append(e)
    # Gradle repeats the compiler output under "What went wrong": keep each error once
    seen, unique = set(), []
    for e in errors:
        k = (e['file'], e['line'], e['msg'], e.get('symbol'))  # not col: the repeated copy is indented
        if k not in seen:
            seen.add(k)
            unique.append(e)
    return unique

# ---------------------------------------------------------------- apply

SOURCE_SUFFIXES = ('.java', '.kt')


class Editor:
    """Edits source files in place, keeping line endings, backing each file up once and logging every change."""

    def __init__(self, root, dry_run=False):
        self.root, self.dry_run, self.changes, self._backed = Path(root).resolve(), dry_run, [], set()

    def rel(self, p):
        try:
            return str(Path(p).resolve().relative_to(self.root))
        except ValueError:
            return str(p)

    def lines(self, p):
        return Path(p).read_bytes().decode('utf-8').splitlines(keepends=True)

    def write(self, p, lines, notes):
        if not notes:
            return
        self.changes += [(self.rel(p),) + n for n in notes]
        if self.dry_run:
            return
        p = Path(p).resolve()
        if p not in self._backed:
            bak = self.root / '.mcport-backup' / self.rel(p)
            if not bak.exists():
                bak.parent.mkdir(parents=True, exist_ok=True)
                bak.write_bytes(p.read_bytes())
            self._backed.add(p)
        p.write_bytes(''.join(lines).encode('utf-8'))


def split_eol(line):
    body = line.rstrip('\r\n')
    return body, line[len(body):]


def apply_classes(editor, table):
    """Rewrite fully qualified names of renamed/moved classes everywhere, then simple names in files that imported them."""
    olds = sorted(table['classes'], key=len, reverse=True)
    if not olds:
        return
    fqn = re.compile(r'(?<![\w.])(' + '|'.join(re.escape(o) for o in olds) + r')(?![\w])')
    for p in walk(editor.root):
        if p.suffix not in SOURCE_SUFFIXES or '.mcport-backup' in p.parts:
            continue
        lines, notes, simple = editor.lines(p), [], {}
        for i, line in enumerate(lines):
            body, eol = split_eol(line)
            new = fqn.sub(lambda m: table['classes'][m.group(1)], body)
            if new != body:
                for m in fqn.finditer(body):
                    old, nw = m.group(1), table['classes'][m.group(1)]
                    if body.lstrip().startswith('import') and old.rsplit('.', 1)[-1] != nw.rsplit('.', 1)[-1]:
                        simple[old.rsplit('.', 1)[-1]] = nw.rsplit('.', 1)[-1]
                    notes.append((i + 1, 'class', old, nw))
                lines[i] = new + eol
        if simple:
            word = re.compile(r'\b(' + '|'.join(map(re.escape, simple)) + r')\b')
            for i, line in enumerate(lines):
                body, eol = split_eol(line)
                if body.lstrip().startswith(('import', 'package')):
                    continue
                new = word.sub(lambda m: simple[m.group(1)], body)
                if new != body:
                    notes += [(i + 1, 'class-simple', m.group(1), simple[m.group(1)]) for m in word.finditer(body)]
                    lines[i] = new + eol
        editor.write(p, lines, notes)


def pick_member(table, err):
    """The single safe rename for a 'cannot find symbol' error, or None if unknown/ambiguous."""
    kind = err.get('symbol_kind')
    pools = {'method': table['methods'], 'variable': table['fields']}.get(kind, table['methods'] + table['fields'])
    cands = [e for e in pools if e['old'] == err['symbol']]
    if not cands:
        return kotlin_property(table, err['symbol']) if kind == 'unknown' else None
    loc = err.get('location')
    owned = [e for e in cands if loc and loc in (e['owner'].rsplit('.', 1)[-1], e['new_owner'].rsplit('.', 1)[-1])]
    if not owned and OVERLOAD.match(err['msg']):
        return None  # the old name still exists: only trust a rename on the class javac names
    news = {e['new'] for e in (owned or cands)}
    return (owned or cands)[0] if len(news) == 1 else None


def getter_property(name):
    """Kotlin property name of a Java getter (getMinY -> minY, isEmpty -> isEmpty), or None."""
    for prefix in ('get', 'is'):
        if len(name) > len(prefix) and name.startswith(prefix) and name[len(prefix)].isupper():
            rest = name[len(prefix):]
            return name if prefix == 'is' else rest[0].lower() + rest[1:]
    return None


def kotlin_property(table, sym):
    """Kotlin reads Java getters as properties (level.minBuildHeight): map them through the getter rename."""
    news = {getter_property(e['new']) for e in table['methods']
            if e['desc'].startswith('()') and getter_property(e['old']) == sym}
    if len(news) == 1 and None not in news:
        return {'old': sym, 'new': news.pop(), 'owner': '', 'new_owner': ''}  # no 'desc': replaced like a field
    return None


def apply_members(editor, table, errors):
    """Fix 'cannot find symbol' errors whose symbol has exactly one safe rename, only on the reported line."""
    by_file = {}
    for e in errors:
        if (e['msg'].startswith('cannot find symbol') or OVERLOAD.match(e['msg'])) and e.get('symbol') \
                and e.get('symbol_kind') not in ('class', 'package'):
            if (r := pick_member(table, e)):
                by_file.setdefault(e['file'], []).append((e, r))
    for f, items in by_file.items():
        p = Path(f) if Path(f).is_absolute() else editor.root / f
        if not p.is_file():
            continue
        lines, notes = editor.lines(p), []
        for e, r in items:
            i = e['line'] - 1
            if i >= len(lines):
                continue
            body, eol = split_eol(lines[i])
            is_method = 'desc' in r
            pat = re.compile(r'\b' + re.escape(r['old']) + (r'(?=\s*\()' if is_method else r'\b(?!\s*\()'))
            hits = list(pat.finditer(body))
            if not hits:
                continue
            col = e['col'] if e['col'] is not None else hits[0].start()
            h = min(hits, key=lambda m: abs(m.start() - col) if m.start() >= col - 1 else 1000 + col - m.start())
            body = body[:h.start()] + r['new'] + body[h.end():]
            lines[i] = body + eol
            notes.append((e['line'], 'method' if is_method else 'field', r['old'], r['new']))
        editor.write(p, lines, notes)


def run_build(root, cmd, name):
    import subprocess
    env = dict(os.environ)
    r = subprocess.run(cmd, shell=True, cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    out = r.stdout + r.stderr
    (Path(root) / name).write_text(out, encoding='utf-8')
    return r.returncode, out


def what_went_wrong(out, lines=8):
    """Gradle's own explanation when the build stops before the compiler (dependencies, plugin, Java, wrong task)."""
    rows = out.splitlines()
    for i, row in enumerate(rows):
        if 'What went wrong' in row:
            return ' | '.join(x.strip() for x in rows[i + 1:i + 1 + lines] if x.strip())
    return ' | '.join(x.strip() for x in rows[-lines:] if x.strip())


# Guided replacements: not renames but exact rewrites of a known pattern, applied ONLY on lines where the compiler
# reports an error about `symbol`, for ports that cross `since`. Each must be equivalent code; add new ones with source.
_RECV = r'((?:(?:this|super|[A-Za-z_]\w*(?:\(\))?)\.)*)'  # a.b().c. receiver chain without call arguments
RULES = [
    # 1.21.2 GUI: same arguments behind a new first one. Only the overloads whose old argument list maps 1:1 (keyed on
    # javac's own argument types in the message: blitSprite with blitOffset or blit with width/height first do not).
    {'since': '1.21.2', 'symbol': 'blit', 'ext': '.java',
     'msg': r'no suitable method found for blit\([^,()]*,int,int,float,float,int,int,int,int\)$',
     'pattern': r'\bblit\((?!net\.minecraft\.client\.renderer\.RenderType::)',
     'replace': 'blit(net.minecraft.client.renderer.RenderType::guiTextured, ',
     'source': '1.21.2: GuiGraphics.blit(Function<ResourceLocation,RenderType>, …) (javap 1.21.4; porting Icy\'s Better Horses, 74 righe)'},
    {'since': '1.21.2', 'symbol': 'blitSprite', 'ext': '.java',
     'msg': r'no suitable method found for blitSprite\([^,()]*,int,int,int,int\)$',
     'pattern': r'\bblitSprite\((?!net\.minecraft\.client\.renderer\.RenderType::)',
     'replace': 'blitSprite(net.minecraft.client.renderer.RenderType::guiTextured, ',
     'source': '1.21.2: GuiGraphics.blitSprite(Function<ResourceLocation,RenderType>, …) (javap 1.21.4; porting Icy\'s Better Horses)'},
    {'since': '1.21.11', 'symbol': 'isClientSide', 'ext': '.java',
     'pattern': r'\.isClientSide\b(?!\s*\()', 'replace': '.isClientSide()',
     'source': '1.21.11: campo Level.isClientSide privato, il metodo isClientSide() esiste da prima (javap 1.21.4/1.21.11; PowerKeys)'},
    # Not here on purpose: getMaxBuildHeight -> getMaxY() + 1. Right for the mod's own arithmetic, wrong when the value
    # goes into a vanilla method whose comparison became inclusive in the same release (1.21.4
    # RandomPos.moveUpOutOfSolid: vanilla passes getMaxY()). Tested on VS2 17/12: 3 of 4 right, 1 wrong -> CAUTION only.
]


def rules_for(table):
    lo, hi = version_key(table['from']), version_key(table['to'])
    return [r for r in RULES if lo < version_key(r['since']) <= hi]


def rule_for_error(rules, err):
    sym = err.get('symbol')
    for r in rules:
        if Path(err['file']).suffix != r['ext']:
            continue
        if r.get('msg'):
            if re.search(r['msg'], err['msg'].strip()):
                return r
        elif sym == r['symbol'] or re.search(r'\b%s\b' % re.escape(r['symbol']), err['msg']):
            return r
    return None


def apply_rules(editor, table, errors):
    rules = rules_for(table)
    by_file = {}
    for e in errors:
        if (r := rule_for_error(rules, e)):
            by_file.setdefault(e['file'], {}).setdefault(e['line'], r)
    for f, items in by_file.items():
        p = Path(f) if Path(f).is_absolute() else editor.root / f
        if not p.is_file():
            continue
        lines, notes = editor.lines(p), []
        for line, r in items.items():
            if line - 1 >= len(lines):
                continue
            body, eol = split_eol(lines[line - 1])
            new = re.sub(r['pattern'], r['replace'], body)
            if new != body:
                lines[line - 1] = new + eol
                notes.append((line, 'rule', r['symbol'], r['replace']))
        editor.write(p, lines, notes)


def apply(root, table, build=None, log=None, max_iter=10, dry_run=False):
    """Class pass once, then member passes driven by compiler errors (one pass from `log`, or rebuild until stable)."""
    import time
    ed = Editor(root, dry_run)
    apply_classes(ed, table)
    history, logs = [], []
    if log:
        errs = parse_errors(Path(log).read_text(encoding='utf-8', errors='replace'))
        history.append(len(errs))
        apply_members(ed, table, errs)
        apply_rules(ed, table, errs)
    elif build:
        stamp = time.strftime('%Y%m%d-%H%M%S')  # one name per run: a later run never overwrites these logs
        for n in range(1, max_iter + 1):
            name = f'mcport-build-{stamp}-{n}.log'
            logs.append(name)
            code, out = run_build(root, build, name)
            errs = parse_errors(out)
            history.append(len(errs))
            if code != 0 and not errs:
                history.append(f'build failed before the compiler ({name}): {what_went_wrong(out)}')
                break
            before = len(ed.changes)
            apply_members(ed, table, errs)
            apply_rules(ed, table, errs)
            if code == 0 or len(ed.changes) == before:
                break
    if ed.changes and not dry_run:
        with open(Path(root) / 'mcport-changes.log', 'a', encoding='utf-8') as fh:
            fh.write(f"# mcport apply {table['from']} -> {table['to']}\n")
            fh.writelines('\t'.join(map(str, c)) + '\n' for c in ed.changes)
    return {'changes': ed.changes, 'errors_per_build': history, 'logs': logs}

# ---------------------------------------------------------------- report

LOADER_PACKAGES = ('net.neoforged', 'net.minecraftforge', 'net.fabricmc', 'org.quiltmc')
SIGNATURE_MSGS = ('cannot be applied to given types', 'no suitable method', 'no suitable constructor', 'incompatible types',
                  'does not override', 'is not abstract and does not override', 'has private access', 'has protected access',
                  # Kotlin
                  'overrides nothing', 'type argument', 'Argument type mismatch', 'No value passed for parameter',
                  'Cannot access', 'Too many arguments', 'Overload resolution ambiguity', 'Type mismatch',
                  'is not abstract and does not implement', 'Return type mismatch', 'None of the following candidates')


def classify(err, table):
    msg, sym = err['msg'], err.get('symbol')
    if msg.startswith('package ') and msg.endswith('does not exist'):
        pkg = msg[len('package '):-len(' does not exist')]
        return ('API del loader' if pkg.startswith(LOADER_PACKAGES) else 'Pacchetto spostato o rimosso'), pkg
    if table and (r := rule_for_error(rules_for(table), err)):
        return 'Regola guidata non applicata (riga da controllare)', f"{r['symbol']}: {r['source']}"
    if msg.startswith('cannot find symbol') and sym:
        if table:
            for e in table.get('caution', []):
                if sym in (e['old'], getter_property(e['old'])):
                    return 'ATTENZIONE: stesso nome interno, significato cambiato', f"{sym} -> {e['new']}: {e['note']}"
            if err.get('symbol_kind') in ('class', 'variable'):
                moved = [n for o, n in table['classes'].items() if o.rsplit('.', 1)[-1] == sym]
                if moved:
                    return 'Classe rinominata o spostata (la corregge apply)', f'{sym} -> {moved[0]}'
            if err.get('symbol_kind') == 'class':
                if any(c.rsplit('.', 1)[-1] == sym for c in table['removed_classes']):
                    return 'Classe rimossa', sym
            for e in table['signature_changed']:
                if e['old'] == sym:
                    return 'Firma cambiata (nota)', f"{e['owner'].rsplit('.', 1)[-1]}.{sym} -> {e['new']}  {e['desc']} -> {e['new_desc']}"
            for e in table['suggested']:
                if e['old'] == sym:
                    return 'Suggerimento (da verificare)', f"{e['owner'].rsplit('.', 1)[-1]}.{sym} -> {e['new']}"
            if pick_member(table, err):
                return 'Rinomina sicura non applicata', sym
        where = f" in {err['location']}" if err.get('location') else ''
        kind = err.get('symbol_kind', '?')
        return 'Simbolo sconosciuto', (sym if kind == 'unknown' else f'{kind} {sym}') + where
    if table and OVERLOAD.match(msg) and sym and pick_member(table, err):
        return 'Rinomina sicura non applicata', sym
    if any(s in msg for s in SIGNATURE_MSGS):
        return 'Firma o tipo cambiati', re.sub(r'\s+', ' ', msg)[:140]
    return 'Altro', re.sub(r'\s+', ' ', msg)[:140]


# Breaks the compiler cannot see: shown in the report when the port crosses the version. Add new ones with their source.
RUNTIME_NOTES = [
    ('1.21.2', 'Block/Item.Properties: `.setId(ResourceKey)` prima di costruire il blocco/oggetto, altrimenti crash '
               '"Block id not set" all\'avvio (fonte: porting VS2/Eureka).'),
    ('1.21.2', 'Tag dati: `#minecraft:tall_flowers` rimosso (confluito in `flowers`); un tag che lo cita viene scartato '
               'intero, solo un avviso nel log (fonte: Eureka assemble_terrain.json).'),
    ('1.21.2', 'Fabric `FuelRegistry` → `FuelValues` del server (`Level.fuelValues()`); sul client da `Minecraft.level` '
               '(fonte: Eureka FuelRegistryImpl).'),
    ('1.21.2', 'Mixin con @Inject su metodi Sodium/vanilla con parametri nuovi (es. Sodium 0.6.13 `FogParameters`) '
               'compilano ma falliscono al caricamento: eseguire mixincheck (fonte: VS2 mod_compat/sodium).'),
    ('1.21.2', 'Ricette JSON: ingredienti `{"item": x}`/`{"tag": y}` → stringhe `"x"`/`"#y"`, risultato `item` → `id` (fonte: Rustic Engineer).'),
    ('1.21.2', 'Planata/elytra custom: serve `canGlide()` (componente GLIDER), `updateFallFlying` la annulla ogni tick '
               '(fonte: Rustic Engineer GameLogic.java).'),
    ('1.21.4', 'Modelli item: il parent `builtin/entity` non esiste più, serve `items/<id>.json` (`minecraft:special` '
               'o geckolib) (fonte: Rustic Engineer).'),
    ('1.21.4', '`HumanoidModel`: `hat` è figlio di `head`; un `LayerDefinition` costruito alla vecchia crasha in '
               '`getChild` (fonte: Rustic Engineer GogglesArmorRenderer.java).'),
]


def version_key(v):
    return tuple(int(x) for x in re.findall(r'\d+', v))


def report(log_text, table=None, root=None):
    errs = parse_errors(log_text)
    groups, per_file = {}, {}
    for e in errs:
        cat, key = classify(e, table)
        f = e['file']
        if root:
            try:
                f = str(Path(f).resolve().relative_to(Path(root).resolve()))
            except ValueError:
                pass
        groups.setdefault(cat, {}).setdefault(key, []).append(f"{f}:{e['line']}")
        per_file[f] = per_file.get(f, 0) + 1
    out = [f'# Rapporto mcport: {len(errs)} errori di compilazione', '']
    if table:
        out.append(f"Tabella: {table['from']} -> {table['to']}")
        out.append('')
    for cat, items in sorted(groups.items(), key=lambda kv: -sum(map(len, kv[1].values()))):
        out.append(f'## {cat} ({sum(map(len, items.values()))})')
        for key, where in sorted(items.items(), key=lambda kv: -len(kv[1])):
            shown = ', '.join(where[:4]) + (f' (+{len(where) - 4})' if len(where) > 4 else '')
            out.append(f'- `{key}` ×{len(where)}: {shown}')
        out.append('')
    if table:
        notes = [n for v, n in RUNTIME_NOTES if version_key(table['from']) < version_key(v) <= version_key(table['to'])]
        if notes:
            out.append(f"## Da controllare in gioco (il compilatore non li vede: {table['from']} → {table['to']})")
            out += [f'- {n}' for n in notes]
            out.append('')
    if len(per_file) > 1:
        out.append(f'## File con più errori ({len(per_file)} file in tutto)')
        out += [f'- {n} `{f}`' for f, n in sorted(per_file.items(), key=lambda kv: -kv[1])[:15]]
        out.append('')
    out.append('Dopo che compila: i mixin non sono verificati dal compilatore, eseguire mixincheck e l\'audit (skill: references/mixins.md).')
    return '\n'.join(out) + '\n'

# ---------------------------------------------------------------- cli


def main(argv=None):
    ap = argparse.ArgumentParser(prog='mcport', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    d = sub.add_parser('detect'); d.add_argument('project'); d.add_argument('--json', action='store_true')
    r = sub.add_parser('renames'); r.add_argument('src'); r.add_argument('dst'); r.add_argument('-o', '--out')
    r.add_argument('--cache', default=str(LOOM_CACHE))
    f = sub.add_parser('fetch', help='download Mojang mappings + intermediary for a version (1.14.4..1.21.11)')
    f.add_argument('versions', nargs='+')
    a = sub.add_parser('apply', help='apply safe renames in place (backups in .mcport-backup, log in mcport-changes.log)')
    a.add_argument('project'); a.add_argument('--table', required=True)
    g = a.add_mutually_exclusive_group()
    g.add_argument('--build', help='compile command run in the project, repeated until no more fixes (e.g. "gradlew.bat compileJava --offline")')
    g.add_argument('--log', help='use an existing build log instead of compiling (one member pass)')
    a.add_argument('--max-iter', type=int, default=10); a.add_argument('--dry-run', action='store_true')
    p = sub.add_parser('report', help='classify the remaining compiler errors of a build log (Markdown)')
    p.add_argument('log'); p.add_argument('--table'); p.add_argument('--project'); p.add_argument('-o', '--out')
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')  # Windows console defaults to cp1252

    if args.cmd == 'apply':
        res = apply(args.project, json.loads(Path(args.table).read_text(encoding='utf-8')), args.build, args.log,
                    args.max_iter, args.dry_run)
        kinds = {}
        for c in res['changes']:
            kinds[c[2]] = kinds.get(c[2], 0) + 1
        print(f"{len(res['changes'])} changes {kinds}; errors per build: {res['errors_per_build']}"
              + (' (dry run, nothing written)' if args.dry_run else ''))
        if res['logs']:
            print(f"last build log: {res['logs'][-1]} (use it with `mcport report`)")
        return
    if args.cmd == 'report':
        table = json.loads(Path(args.table).read_text(encoding='utf-8')) if args.table else None
        text = report(Path(args.log).read_text(encoding='utf-8', errors='replace'), table, args.project)
        if args.out:
            Path(args.out).write_text(text, encoding='utf-8')
        else:
            sys.stdout.write(text)
        return

    if args.cmd == 'fetch':
        for v in args.versions:
            print(f'{v}: {fetch(v)}')
        return

    if args.cmd == 'detect':
        info = detect(args.project)
        if args.json:
            print(json.dumps(info, indent=2))
        else:
            for k, v in info.items():
                print(f"{k:16} {v}")
    else:
        t = renames(args.src, args.dst, args.cache)
        print(f"{args.src} -> {args.dst}: {len(t['classes'])} classes, {len(t['methods'])} methods, "
              f"{len(t['fields'])} fields renamed (safe); {len(t['caution'])} known traps; "
              f"{len(t['signature_changed'])} renamed with a new signature, "
              f"{len(t['suggested'])} suggested, {len(t['removed_classes'])} classes removed", file=sys.stderr)
        text = json.dumps(t, indent=1)
        if args.out:
            Path(args.out).write_text(text, encoding='utf-8')
        else:
            print(text)


if __name__ == '__main__':
    main()
