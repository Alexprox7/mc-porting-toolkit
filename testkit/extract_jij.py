"""Extracts the jars nested in mod jars (Jar-in-Jar, META-INF/jars/, recursively) into a folder, for the dev runtime:
Loom does not load the nested libraries of a mod dependency (e.g. fiber and commonmark inside Modonomicon).
Usage: extract_jij.py <dest folder> <mod.jar>...   then in build.gradle: dependencies { localRuntime fileTree('<dest>') }
(From the Icy's Better Horses port.)"""
import io, sys, zipfile
from pathlib import Path


def nested(data, name, out):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            if n.startswith('META-INF/jars/') and n.endswith('.jar'):
                inner = z.read(n)
                (out / Path(n).name).write_bytes(inner)
                print(f'{name} -> {Path(n).name}')
                nested(inner, Path(n).name, out)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for j in sys.argv[2:]:
        nested(Path(j).read_bytes(), Path(j).name, out)
