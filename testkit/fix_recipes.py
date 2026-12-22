"""1.21.4 port: since 1.21.2 recipe ingredients are holder sets ("id", "#tag" or a list of ids), not {"item"}/{"tag"}
objects, and results use "id" instead of "item". Converts the recipes in place (keeps file line endings). Re-runnable."""
import json, pathlib, sys
if len(sys.argv) < 2:
    sys.exit('usage: fix_recipes.py <recipe folder>... (e.g. src/main/resources/data/<modid>/recipe)')
def ing(v):
    if isinstance(v, dict) and set(v) == {"item"}: return v["item"]
    if isinstance(v, dict) and set(v) == {"tag"}: return "#" + v["tag"]
    if isinstance(v, list):
        out = [ing(x) for x in v]
        assert all(isinstance(x, str) and not x.startswith('#') for x in out), v  # a list may only hold item ids
        return out
    return v
n = 0
for p in [f for d in sys.argv[1:] for f in sorted(pathlib.Path(d).rglob('*.json'))]:
    raw = p.read_bytes().decode('utf-8'); r = json.loads(raw)
    if 'ingredients' in r: r['ingredients'] = [ing(x) for x in r['ingredients']]
    for k in ('ingredient', 'template', 'base', 'addition'):  # the last three: smithing
        if k in r: r[k] = ing(r[k])
    if 'key' in r: r['key'] = {k: ing(v) for k, v in r['key'].items()}
    if isinstance(r.get('result'), dict) and 'item' in r['result']:  # 1.21.2: result item -> id
        r['result'] = {('id' if k == 'item' else k): v for k, v in r['result'].items()}
    s = json.dumps(r, indent=2) + '\n'
    if '\r\n' in raw: s = s.replace('\n', '\r\n')
    if s != raw: p.write_bytes(s.encode('utf-8')); n += 1
    assert '"item"' not in s and '"tag"' not in s, p
print(n, 'recipes converted')
