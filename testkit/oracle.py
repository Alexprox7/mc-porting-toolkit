"""A file as it is on the oracle branch, with the renames made after 1.21.10 undone, to diff against the port
(from the Rats port: oracle mc/26.1.2, target 1.21.4).
  oracle.py <repo> <ref> <path-in-repo> [--raw] [--write]
--raw: no renames (oracle older than 1.21.11). --write: overwrite <repo>/<path> keeping its line endings
(only in a scratch copy or with git: it replaces the whole file).
The renames are only the names; the code may still use APIs newer than the target: compile and check."""
import re, subprocess, sys

# 1.21.11 / 26.x name -> 1.21.4 name (verified in the Rats port; add rows with their source when you find more)
BACK = [('import net.minecraft.resources.Identifier;', 'import net.minecraft.resources.ResourceLocation;'),
        ('import net.minecraft.util.Util;', 'import net.minecraft.Util;'),
        ('import net.minecraft.client.renderer.rendertype.RenderType;', 'import net.minecraft.client.renderer.RenderType;'),
        ('import net.minecraft.client.renderer.rendertype.RenderTypes;', ''),
        ('RenderTypes.', 'RenderType.')]


def backport(s):
    for a, b in BACK:
        s = s.replace(a, b)
    s = re.sub(r'\bIdentifier\b', 'ResourceLocation', s)
    return s.replace('.identifier()', '.location()')


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if len(a) != 3:
        sys.exit(__doc__)
    repo, ref, path = a
    r = subprocess.run(['git', '-C', repo, 'show', f'{ref}:{path}'], capture_output=True, encoding='utf-8')
    if r.returncode:
        sys.exit(r.stderr.strip())
    s = r.stdout if '--raw' in sys.argv else backport(r.stdout)
    if '--write' in sys.argv:
        p = f'{repo}/{path}'
        try:
            crlf = '\r\n' in open(p, encoding='utf-8', newline='').read()
        except FileNotFoundError:
            crlf = False
        s = s.replace('\r\n', '\n')
        open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', '\r\n') if crlf else s)
    else:
        sys.stdout.write(s)
