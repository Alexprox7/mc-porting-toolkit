"""Shared by the testkit's Python checks: javap path and the Mojang-named Minecraft jar from the Loom cache.
Every check takes --mc <version> (default 1.21.4) or the env var MCPORT_MC_JAR with an explicit jar path."""
import glob, os, sys

JAVAP = os.path.join(os.environ['JAVA_HOME'], 'bin', 'javap') if 'JAVA_HOME' in os.environ else 'javap'


def mc_jar(version):
    if os.environ.get('MCPORT_MC_JAR'):
        return os.environ['MCPORT_MC_JAR']
    d = os.path.join(os.path.expanduser('~'), '.gradle', 'caches', 'fabric-loom', 'minecraftMaven', 'net', 'minecraft', 'minecraft-merged')
    found = [f for f in sorted(glob.glob(os.path.join(d, version + '-loom.mappings.*hash.2198-v2', '*.jar')))
             or sorted(glob.glob(os.path.join(d, version + '-loom.mappings.*', '*.jar'))) if 'sources' not in f]
    if not found:
        sys.exit(f'no Minecraft {version} jar in the Loom cache: build a {version} project once, or set MCPORT_MC_JAR')
    return found[0]


def take_mc(argv):
    """Removes `--mc VERSION` from argv; returns (jar, remaining args)."""
    args = list(argv)
    version = '1.21.4'
    if '--mc' in args:
        i = args.index('--mc'); version = args[i + 1]; del args[i:i + 2]
    return mc_jar(version), args
