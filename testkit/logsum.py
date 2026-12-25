"""Groups the WARN/ERROR lines of a Minecraft log by text and counts them: data errors never stop the build or the game.
Usage: python logsum.py <log> [<log before, to show only what is new>] [-g word]
Numbers, ids and coordinates are folded, so the same warning on 200 files is one line. Read all of it once per port."""
import re, sys
from collections import Counter

HEAD = re.compile(r'^(?:\[[^\]]*\]\s*)*\[(?:[^\]/]*/)?(WARN|ERROR|FATAL)\][^:]*:\s*(.*)')


def fold(s):
    s = re.sub(r'\x1b\[[\d;]*m|§.', '', s)
    s = re.sub(r'\b[0-9a-f]{8}-[0-9a-f-]{27}\b', '<uuid>', s)
    s = re.sub(r'\b([a-z0-9_.-]+):[a-z0-9_./-]+', r'\1:*', s)
    return re.sub(r'-?\d+(?:\.\d+)?', '#', s)[:220]


def groups(path):
    n, first = Counter(), {}
    for line in open(path, encoding='utf-8', errors='replace'):
        m = HEAD.match(line)
        if m:
            k = (m.group(1), fold(m.group(2))); n[k] += 1; first.setdefault(k, m.group(2).strip()[:300])
    return n, first


def main(a):
    word = a[a.index('-g') + 1] if '-g' in a else ''
    files = [x for i, x in enumerate(a) if x != '-g' and (i == 0 or a[i - 1] != '-g')]
    if not files: sys.exit(__doc__)
    n, first = groups(files[0])
    old = groups(files[1])[0] if len(files) > 1 else {}
    rows = [(k, c) for k, c in n.most_common() if k not in old and word.lower() in first[k].lower()]
    for k, c in rows: print(f'{c:6} {k[0]:5} {first[k]}')
    print(f'{len(rows)} kinds, {sum(c for _, c in rows)} lines')


if __name__ == '__main__':
    assert fold('Ignoring unknown attribute a:b at 12, -3.5') == fold('Ignoring unknown attribute a:c at 1, 7')
    main(sys.argv[1:])
