"""javac error helpers for hand-written rules (from the Rats port, port/tools errl/noover/errfix).
  errs.py lines  <log> [path-regex]          unique errors: file:line message | source line [missing symbol]
  errs.py noover <log> [path-regex]          "method does not override": overridden signatures grouped by name, most first
  errs.py fix    <log> <must> <pat> <rep> [import.Class ...] [--dry]
        re.sub(pat, rep) ONLY on the lines javac reported, and only where the line matches <must>; CRLF kept;
        adds the imports to every changed file. Rebuild afterwards: line numbers come from that log.
mcport report groups and counts; these are for writing and applying a rule decided by hand."""
import re, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HEAD = re.compile(r'\s*(\S.*?\.java):(\d+): error: (.*)')


def errors(log, flt='.'):
    L = open(log, encoding='utf-8', errors='replace').read().splitlines()
    seen = set()
    for i, l in enumerate(L):
        m = HEAD.match(l)
        if not m or not re.search(flt, m[1].replace('\\', '/')) or (m[1], m[2], m[3]) in seen:
            continue
        seen.add((m[1], m[2], m[3]))
        sym = next((L[j].split('symbol:')[1].strip() for j in range(i + 1, min(i + 6, len(L))) if 'symbol:' in L[j]), '')
        yield m[1], int(m[2]), m[3], (L[i + 1].strip() if i + 1 < len(L) else ''), sym


def lines(log, flt='.'):
    n = 0
    for f, ln, msg, src, sym in errors(log, flt):
        n += 1
        print(f'{f.replace(chr(92), "/").split("/java/")[-1]}:{ln}: {msg[:90]} | {src[:150]}' + (f' [{sym}]' if sym else ''))
    print(n, 'errors')


def noover(log, flt='.'):
    groups = collections.defaultdict(list)
    for f, ln, msg, _, _ in errors(log, flt):
        if not msg.startswith('method does not override') or not os.path.exists(f):
            continue
        src = open(f, encoding='utf-8', errors='replace').read().splitlines()
        for j in range(ln - 1, min(ln + 4, len(src))):  # javac points at @Override: the signature is just below
            if src[j].strip().startswith('@'):
                continue
            d = re.search(r'\b(\w+)\s*\(([^)]*)\)?', src[j])
            if d:
                params = re.sub(r'\s+\w+\s*(,|$)', r'\1', d[2])  # keep the types, drop parameter names
                groups[f'{d[1]}({params[:70]})'].append(f'{os.path.basename(f)[:-5]}:{ln}')
                break
    for k, v in sorted(groups.items(), key=lambda x: -len(x[1])):
        print(len(v), k, ' '.join(v[:6]) + (' ...' if len(v) > 6 else ''))


def fix(log, must, pat, rep, imports, dry=False):
    from sub import imp
    where = collections.defaultdict(set)
    for f, ln, *_ in errors(log):
        where[f].add(ln)
    total = 0
    for f, ns in where.items():
        if not os.path.exists(f):
            print('skipped, file gone:', f)
            continue
        s = open(f, encoding='utf-8', newline='').read()
        nl = '\r\n' if '\r\n' in s else '\n'
        L = s.split(nl)
        n = 0
        for ln in ns:
            if ln - 1 < len(L) and re.search(must, L[ln - 1]):
                new = re.sub(pat, rep, L[ln - 1])
                if new != L[ln - 1]:
                    print(f'{os.path.basename(f)}:{ln}: {L[ln - 1].strip()[:100]}\n    -> {new.strip()[:100]}')
                    L[ln - 1] = new
                    n += 1
        if n and not dry:
            open(f, 'w', encoding='utf-8', newline='').write(nl.join(L))
            for i in imports:
                imp(f, i)
        total += n
    print('lines changed:' if not dry else 'lines that would change:', total)


if __name__ == '__main__':
    a = sys.argv[1:]
    dry = '--dry' in a
    a = [x for x in a if x != '--dry']
    if len(a) < 2 or a[0] not in ('lines', 'noover', 'fix') or (a[0] == 'fix' and len(a) < 5):
        sys.exit(__doc__)
    if a[0] == 'lines':
        lines(a[1], *a[2:3])
    elif a[0] == 'noover':
        noover(a[1], *a[2:3])
    else:
        fix(a[1], a[2], a[3], a[4], a[5:], dry)
