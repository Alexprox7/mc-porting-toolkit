# Static check of Mixin injection points against target bytecode (javap).
# usage: python mixincheck.py <java_src_root> <mixins.json> [<mixins.json>...] -- <classpath jars...>
#    or: python mixincheck.py <java_src_root> <mixins.json>... --mc 1.21.4 [-- <extra jars...>]
#    --mods <folder>: the @Pseudo targets missing from the classpath are looked up in its jars (a copy of the modpack: run-prod/mods);
#        their intermediary names are translated with the Loom mappings of --mc
#        (--mc takes the Mojang-named Minecraft jar from the Loom cache; add mod jars for compat mixins)
# Exit code 1 when problems are found.
# Copied from the VS2/Eureka port (eureka-fabric-1.21.4/tools/mixin-check), paths made parameters.
# Reports: missing target classes, missing `method=` selectors, @At(INVOKE/FIELD/NEW) targets not found
# in the selected method bodies. Heuristic source parsing: review flagged items by hand.
import json, os, re, subprocess, sys, zipfile

import glob
JAVAP = os.path.join(os.environ['JAVA_HOME'], 'bin', 'javap') if 'JAVA_HOME' in os.environ else 'javap'
args = sys.argv[1:]
mc = None
if '--mc' in args:
    i = args.index('--mc'); mc = args[i + 1]; del args[i:i + 2]
mods = None
if '--mods' in args:
    i = args.index('--mods'); mods = args[i + 1]; del args[i:i + 2]
sep = args.index('--') if '--' in args else len(args)
src_root, jsons, jars = (args or [''])[0], args[1:sep], args[sep + 1:]
if not os.path.isdir(src_root) or not jsons or not all(os.path.isfile(j) for j in jsons):
    sys.exit('usage: mixincheck.py <java_src_root> <mixins.json>... --mc 1.21.4 [--mods <folder>] [-- <extra jars...>]')
if mods and not (mc and os.path.isdir(mods)):
    sys.exit('--mods needs an existing folder and --mc')
if mc:
    d = os.path.join(os.path.expanduser('~'), '.gradle', 'caches', 'fabric-loom', 'minecraftMaven', 'net', 'minecraft', 'minecraft-merged')
    found = sorted(glob.glob(os.path.join(d, mc + '-loom.mappings.*hash.2198-v2', '*.jar'))) or sorted(glob.glob(os.path.join(d, mc + '-loom.mappings.*', '*.jar')))
    found = [f for f in found if 'sources' not in f]
    if not found:
        sys.exit(f'no Minecraft {mc} jar in the Loom cache: build a {mc} project once')
    jars = [found[0]] + jars
if not jars:
    sys.exit('no classpath: give --mc VERSION and/or jars after --')
cp = os.pathsep.join(jars)

_index = None  # class file -> jar of the mods folder
def in_mods(cls):
    global _index
    if _index is None:
        _index = {}
        for j in glob.glob(os.path.join(glob.escape(mods), '*.jar')) if mods else []:
            with zipfile.ZipFile(j) as z:
                for e in z.namelist():
                    if e.endswith('.class'):
                        _index.setdefault(e, j)
    return _index.get(cls.replace('.', '/') + '.class')

_names = None  # intermediary -> Mojang
def named(text):
    global _names
    if _names is None:
        _names = {}
        d = os.path.join(os.path.expanduser('~'), '.gradle', 'caches', 'fabric-loom', mc)
        maps = sorted(glob.glob(os.path.join(d, 'loom.mappings.*hash.2198-v2', 'mappings.tiny'))) or sorted(glob.glob(os.path.join(d, 'loom.mappings.*', 'mappings.tiny')))
        if not maps:
            sys.exit(f'no {mc} mappings in the Loom cache: --mods needs them')
        with open(maps[0], encoding='utf-8') as f:
            head = f.readline().rstrip('\n').split('\t')[3:]
            a, b = head.index('intermediary'), head.index('named')
            for l in f:
                p = l.rstrip('\n').split('\t')
                k = 1 if p[0] == 'c' else 3 if p[0] == '' and p[1] in ('m', 'f') else 0
                if k and len(p) > k + max(a, b):
                    _names[p[k + a]] = p[k + b]
    text = re.sub(r'net[/.]minecraft[/.]class_[\w$]+', lambda m: (lambda n: n if '/' in m.group(0) else n.replace('/', '.'))(_names.get(m.group(0).replace('.', '/'), m.group(0))), text)
    return re.sub(r'\b(?:method|field|comp)_\d+\b', lambda m: _names.get(m.group(0), m.group(0)), text)

_cache = {}
def javap(cls):
    if cls in _cache:
        return _cache[cls]
    r = subprocess.run([JAVAP, '-c', '-p', '-s', '-cp', cp, cls], capture_output=True, text=True, errors='replace')
    out = r.stdout if r.returncode == 0 else None
    if out is None and in_mods(cls):
        r = subprocess.run([JAVAP, '-c', '-p', '-s', '-cp', in_mods(cls), cls], capture_output=True, text=True, errors='replace')
        out = named(r.stdout) if r.returncode == 0 else None
        infos.append((os.path.basename(in_mods(cls)), f'checked {cls}'))
    methods = None
    if out:
        methods = []  # (name, desc, body_refs set)
        cur = None
        simple = cls.split('.')[-1]
        for line in out.splitlines():
            m = re.match(r'^  (?:[\w$<>.,\[\]? ]+ )?([\w$<>.]+)\((.*)\)(?: throws [\w.$, ]+)?;$', line)
            if m and not line.startswith('    '):
                name = m.group(1).split('.')[-1]
                if name == simple:  # constructor (javap prints the class name)
                    name = '<init>'
                cur = [name, None, set()]
                methods.append(cur)
                continue
            if line.startswith('  static {};'):
                cur = ['<clinit>', '()V', set()]
                methods.append(cur)
                continue
            d = re.match(r'^    descriptor: (\S+)', line)
            if d and cur is not None and cur[1] is None:
                cur[1] = d.group(1)
                continue
            ref = re.search(r'// (Method|InterfaceMethod|Field|class) (\S+)', line)
            if ref and cur is not None:
                kind, r_ = ref.groups()
                if kind in ('Method', 'InterfaceMethod', 'Field') and '.' not in r_.split(':')[0]:
                    r_ = cls.replace('.', '/') + '.' + r_
                cur[2].add((kind, r_.strip('"')))
    _cache[cls] = methods
    return methods

def balanced(s, i):
    depth = 0
    for j in range(i, len(s)):
        if s[j] == '(':
            depth += 1
        elif s[j] == ')':
            depth -= 1
            if depth == 0:
                return s[i + 1:j]
    return s[i + 1:]

def strings_of(expr):
    expr = re.sub(r'"\s*\+\s*"', '', expr)
    return re.findall(r'"((?:[^"\\]|\\.)*)"', expr)

def resolve(simple, imports, pkg):
    parts = simple.split('.')
    head = parts[0]
    base = imports.get(head)
    if base is None:
        if head in ('Object',):
            return 'java.lang.Object'
        base = pkg + '.' + head
    return base + ''.join('$' + p for p in parts[1:])

def drop_line_comment(line):
    # `// ...` after code, unless the `//` sits inside a string literal (e.g. "http://")
    q = False
    for i, ch in enumerate(line):
        if ch == '"' and (i == 0 or line[i - 1] != '\\'):
            q = not q
        elif not q and line.startswith('//', i):
            return line[:i]
    return line

problems = []
infos = []  # not errors: @Pseudo mixins whose target mod is absent
checked = 0
for jf in jsons:
    cfg = json.load(open(jf, encoding='utf-8'))
    pkg = cfg['package']
    names = cfg.get('mixins', []) + cfg.get('client', []) + cfg.get('server', [])
    for n in names:
        path = os.path.join(src_root, *(pkg + '.' + n).split('.')) + '.java'
        if not os.path.exists(path):
            problems.append((n, 'SOURCE NOT FOUND (other source set?)'))
            continue
        s = open(path, encoding='utf-8').read()
        s = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), s, flags=re.S)
        s = '\n'.join(drop_line_comment(x) for x in s.split('\n'))
        imports = {}
        for imp in re.findall(r'^import ([\w.]+);', s, re.M):
            imports[imp.split('.')[-1]] = imp
        mpkg = re.search(r'^package ([\w.]+);', s, re.M).group(1)
        mm = re.search(r'@Mixin\s*\(', s)
        body = balanced(s, mm.end() - 1)
        targets = [resolve(c, imports, mpkg) for c in re.findall(r'([\w.]+)\.class', body)]
        targets += [t.replace('/', '.') for t in strings_of(body.split('targets', 1)[1])] if 'targets' in body else []
        tdata = {}
        pseudo = re.search(r'@Pseudo\b', s) is not None
        for t in targets:
            md = javap(t)
            if md is None:
                (infos if pseudo else problems).append((n, f'TARGET CLASS NOT FOUND {t}' + (' (@Pseudo: ok if that mod is absent; add its jar after -- to check)' if pseudo else '')))
            else:
                tdata[t] = md
        # MixinExtras parameters go after CallbackInfo: before it, it compiles and the mixin fails when the class is loaded
        for am in re.finditer(r'@Inject\s*\(', s):
            end = am.end() + len(balanced(s, am.end() - 1)) + 1
            hm = re.match(r'(?:\s*@\w+(?:\([^)]*\))?)*\s*[\w<>\[\]?, .]+\s+[\w$]+\s*\(', s[end:])
            before = re.split(r'\bCallbackInfo', balanced(s, end + hm.end() - 1))[0] if hm else ''
            if re.search(r'@(Local|Share|Cancellable)\b', before):
                problems.append((n, f"L{s[:am.start()].count(chr(10)) + 1} @Local/@Share BEFORE CallbackInfo: they must come after it"))
        if not tdata:
            continue
        for am in re.finditer(r'@(Inject|WrapOperation|Redirect|ModifyArg|ModifyArgs|ModifyVariable|ModifyExpressionValue|ModifyReturnValue|WrapWithCondition|ModifyConstant|WrapMethod)\s*\(', s):
            ann = balanced(s, am.end() - 1)
            end = am.end() - 1 + len(ann) + 1  # handler search starts after the annotation as written
            ann = re.sub(r'"\s*\+\s*"', '', ann)  # "a" + "b" -> "ab"
            line = s[:am.start()].count('\n') + 1
            mexpr = re.search(r'method\s*=\s*(\{[^}]*\}|"[^"]*")', ann)
            if not mexpr:
                continue
            selectors = strings_of(mexpr.group(1))
            ats = []
            for at in re.finditer(r'@At\s*\(', ann):
                ab = balanced(ann, at.end() - 1)
                v = re.search(r'value\s*=\s*"(\w+)"', ab) or re.match(r'\s*"(\w+)"', ab)
                tg = re.search(r'target\s*=\s*"([^"]+)"', ab)
                ats.append((v.group(1) if v else '?', tg.group(1) if tg else None))
            for sel in selectors:
                checked += 1
                ss = sel
                owner = None
                om = re.match(r'^L([\w/$]+);(.*)$', ss)
                if om:
                    owner, ss = om.group(1).replace('/', '.'), om.group(2)
                sm = re.match(r'^([\w$<>*]+)(\(.*)?$', ss)
                if not sm:
                    problems.append((n, f'L{line} unparsed selector {sel}'))
                    continue
                mname, mdesc = sm.group(1), sm.group(2)
                cands = []
                for t, md in tdata.items():
                    if owner and owner != t:
                        continue
                    for (nm, desc, refs) in md:
                        if (nm == mname or (mname.endswith('*') and nm.startswith(mname[:-1]))) and (not mdesc or desc == mdesc):
                            cands.append((t, nm, desc, refs))
                if not cands:
                    problems.append((n, f'L{line} METHOD NOT FOUND {sel} in {list(tdata)}'))
                    continue
                if am.group(1) == 'Inject':
                    hm = re.search(r'\)\s*(?:public|private|protected)?\s*(?:static\s+)?(?:final\s+)?[\w<>\[\]?, .]+\s+[\w$]+\s*\(', s[end:])
                    if hm:
                        st = end + hm.end() - 1
                        params = balanced(s, st)
                        types = []
                        depth = 0; cur = ''
                        for ch in params:
                            if ch == '<': depth += 1
                            elif ch == '>': depth -= 1
                            if ch == ',' and depth == 0:
                                types.append(cur); cur = ''
                            else:
                                cur += ch
                        if cur.strip(): types.append(cur)
                        simp = []
                        for t in types:
                            t = re.sub(r'@\w+(\([^)]*\))?', '', t).replace('final ', '').strip()
                            t = re.sub(r'<.*>', '', t).rsplit(' ', 1)[0].strip()
                            simp.append(t.split('.')[-1].replace('...', '[]'))
                        if 'CallbackInfo' in simp or 'CallbackInfoReturnable' in simp:
                            k = simp.index('CallbackInfo') if 'CallbackInfo' in simp else simp.index('CallbackInfoReturnable')
                            hp = simp[:k]
                            prim = {'Z':'boolean','B':'byte','C':'char','S':'short','I':'int','J':'long','F':'float','D':'double'}
                            def dtypes(desc):
                                out = []; i = 1; arr = ''
                                while desc[i] != ')':
                                    c = desc[i]
                                    if c == '[': arr += '[]'; i += 1; continue
                                    if c == 'L':
                                        j = desc.index(';', i); out.append(desc[i+1:j].split('/')[-1].split('$')[-1] + arr); i = j + 1
                                    else:
                                        out.append(prim[c] + arr); i += 1
                                    arr = ''
                                return out
                            # CallbackInfoReturnable<T> must box the target's return type: <Double> on a float method compiles
                            # and dies with ClassCastException at runtime (Rats: GameRenderer.getFov became float in 1.21.2)
                            cir = next((re.search(r'CallbackInfoReturnable\s*<\s*([\w.$\[\]]+)', t) for t in types if 'CallbackInfoReturnable' in t), None)
                            box = {'Z':'Boolean','B':'Byte','C':'Character','S':'Short','I':'Integer','J':'Long','F':'Float','D':'Double'}
                            def ret(desc):
                                r_ = desc[desc.index(')') + 1:]
                                return box.get(r_) or (r_[1:-1].split('/')[-1].split('$')[-1] if r_.startswith('L') else None)
                            if cir and cir.group(1).split('.')[-1] not in ('Object',) and not re.fullmatch(r'[A-Z]', cir.group(1)):
                                rets = [ret(d) for (_, _, d, _) in cands if d]
                                if rets and None not in rets and cir.group(1).split('.')[-1] not in rets:
                                    problems.append((n, f'L{line} RETURN TYPE CallbackInfoReturnable<{cir.group(1)}> != target returns {sorted(set(rets))}'))
                            if hp and not any( (len(dtypes(d)) >= len(hp) and all(a == b or b == 'Object' or re.fullmatch(r'[A-Z]', b) for a, b in zip(dtypes(d), hp))) for (_, _, d, _) in cands if d):
                                problems.append((n, f'L{line} HANDLER PARAMS {hp} != target {[dtypes(d) for (_, _, d, _) in cands if d][:2]}'))
                for kind, tg in ats:
                    if kind not in ('INVOKE', 'FIELD', 'NEW', 'INVOKE_ASSIGN', 'INVOKE_STRING') or not tg:
                        continue
                    if kind == 'NEW':
                        want = tg.strip('L;').replace('.', '/') if '(' not in tg else tg
                        ok = any(any((k in ('class', 'Method') and (r_ == want or r_.startswith(want + '."<init>"') or r_ == want.split('(')[0])) for (k, r_) in refs) for (_, _, _, refs) in cands)
                        if not ok:
                            ok = any(any(want.split('(')[0].strip('L;') in r_ for (k, r_) in refs) for (_, _, _, refs) in cands)
                    else:
                        tm = re.match(r'^L([\w/$]+);([\w$<>]+)(?::)?(.*)$', tg)
                        if not tm:
                            problems.append((n, f'L{line} unparsed target {tg}'))
                            continue
                        o, nm2, d2 = tm.groups()
                        want = f'{o}.{nm2}:{d2}' if d2 else f'{o}.{nm2}:'
                        ok = any(any(r_ == want or (not d2 and r_.startswith(want)) or r_ == want.replace(':(', ':(', 1) for (_, r_) in refs) for (_, _, _, refs) in cands)
                    if not ok:
                        problems.append((n, f'L{line} {kind} TARGET NOT IN {mname}: {tg}'))
                    elif kind == 'INVOKE' and am.group(1) == 'WrapOperation' and '(' in tg:
                        hm = re.search(r'\)\s*(?:public|private|protected)?\s*(?:static\s+)?(?:final\s+)?[\w<>\[\]?, .]+\s+[\w$]+\s*\(', s[end:])
                        if hm:
                            params = balanced(s, end + hm.end() - 1)
                            types = [re.sub(r'<.*>', '', re.sub(r'@\w+(\([^)]*\))?', '', t).replace('final ', '')).strip().rsplit(' ', 1)[0].split('.')[-1] for t in re.split(r',(?![^<]*>)', params) if t.strip()]
                            if 'Operation' in types:
                                hp = types[:types.index('Operation')]
                                prim = {'Z':'boolean','B':'byte','C':'char','S':'short','I':'int','J':'long','F':'float','D':'double'}
                                d = tg[tg.index('('):]
                                out = []; i = 1; arr = ''
                                while d[i] != ')':
                                    c = d[i]
                                    if c == '[': arr += '[]'; i += 1; continue
                                    if c == 'L':
                                        j = d.index(';', i); out.append(d[i+1:j].split('/')[-1].split('$')[-1] + arr); i = j + 1
                                    else:
                                        out.append(prim[c] + arr); i += 1
                                    arr = ''
                                tail = hp[len(hp) - len(out):] if out else []
                                if len(hp) < len(out) or not all(a == b or b == 'Object' or re.fullmatch(r'[A-Z]', b) for a, b in zip(out, tail)):
                                    problems.append((n, f'L{line} WRAP PARAMS {hp} vs target args {out}'))

for n, p in infos:
    print(f'INFO {n}: {p}')
for n, p in problems:
    print(f'{n}: {p}')
print(f'checked selectors: {checked}')
sys.exit(1 if problems else 0)
