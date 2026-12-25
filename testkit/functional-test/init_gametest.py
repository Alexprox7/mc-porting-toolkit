"""Adds the TEST-ONLY client gametest skeleton to a Loom (Fabric) port, as done by hand in the Icy's Better Horses port:
  - src/gametest/java/<package>/PortClientGameTest.java  (the template next to this script: sections, waitChunks, ...)
  - src/gametest/resources/fabric.mod.json               (mod id <modid>_test, entrypoint fabric-client-gametest)
  - build.gradle: fabricApi.configureTests, remapGametestJar (jar for the modpack copy), runProductionModpackClient
Never overwrites: existing files are left alone, build.gradle blocks already present are skipped.
  - with --mobs also MobTest.java: arena, PowerKeys moves as a table, saves and packets through bytes (Minecraft 1.21.4)
Usage: init_gametest.py <project> [--modid ID] [--package PKG] [--mobs]
Then: gradlew runClientGameTest (dev) / gradlew remapGametestJar -> prepare-prod.sh -t build/libs/*-gametest.jar"""
import argparse, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRADLE = {
    'configureTests': '''
// TEST-ONLY: automatic client tests (source set "gametest", never in the mod jar): ./gradlew runClientGameTest
fabricApi {
    configureTests {
        createSourceSet = true
        modId = "{testid}"
        enableGameTests = false
        enableClientGameTests = true
        eula = false
    }
}
// as in the modpack copy (run_modpack.sh): without it the run can stall
tasks.matching { it.name == 'runClientGameTest' }.configureEach { jvmArgs("-Dfabric.client.gametest.disableNetworkSynchronizer=true") }''',
    'remapGametestJar': '''
// TEST-ONLY: game tests remapped to intermediary for the modpack copy (prepare-prod.sh -t build/libs/*-gametest.jar)
def gametestDevJar = tasks.register('gametestDevJar', Jar) {
    from sourceSets.gametest.output
    archiveClassifier = 'gametest-dev'
}
tasks.register('remapGametestJar', net.fabricmc.loom.task.RemapJarTask) {
    dependsOn gametestDevJar
    inputFile = gametestDevJar.flatMap { it.archiveFile }
    archiveClassifier = 'gametest'
    addNestedDependencies = false
    classpath.from(sourceSets.main.output)
}''',
    'runProductionModpackClient': '''
// Production client with the modpack copy in run-prod/ (filled by mc-porting-toolkit/testkit/prepare-prod.sh)
tasks.register("runProductionModpackClient", net.fabricmc.loom.task.prod.ClientProductionRunTask) {
    runDir = file("run-prod")
    outputs.upToDateWhen { false } // always launch
}''',
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('project'); ap.add_argument('--modid'); ap.add_argument('--package'); ap.add_argument('--mobs', action='store_true')
    a = ap.parse_args(argv)
    root = Path(a.project)
    gradle = root / 'build.gradle'
    if not gradle.is_file():
        sys.exit(f'{gradle} not found (Groovy build.gradle of a Loom project expected)')
    fmj = root / 'src/main/resources/fabric.mod.json'
    meta = json.loads(fmj.read_text(encoding='utf-8')) if fmj.is_file() else {}
    modid = a.modid or meta.get('id') or sys.exit('no --modid and no src/main/resources/fabric.mod.json')
    pkg = a.package
    if not pkg:
        main_ep = (meta.get('entrypoints', {}).get('main') or meta.get('entrypoints', {}).get('client') or [None])[0]
        main_ep = main_ep.get('value') if isinstance(main_ep, dict) else main_ep
        pkg = (main_ep.rsplit('.', 1)[0] if main_ep and '.' in main_ep else 'mcport') + '.test'
    testid = re.sub(r'[^a-z0-9_]', '_', modid.lower()) + '_test'
    prefix = modid.split('_')[0].split('-')[0] if modid else 'mcport'

    java = root / 'src/gametest/java' / Path(*pkg.split('.')) / 'PortClientGameTest.java'
    res = root / 'src/gametest/resources/fabric.mod.json'
    done = []
    if java.exists():
        done.append(f'kept {java}')
    else:
        src = (HERE / 'src/mcport/test/PortClientGameTest.java').read_text(encoding='utf-8')
        src = src.replace('package mcport.test;', f'package {pkg};', 1).replace('mcport.test.only', f'{prefix}.test.only')
        java.parent.mkdir(parents=True, exist_ok=True); java.write_text(src, encoding='utf-8')
        done.append(f'wrote {java}')
    mobs = java.with_name('MobTest.java')
    if a.mobs and not mobs.exists():
        mobs.write_text((HERE / 'src/mcport/test/MobTest.java').read_text(encoding='utf-8').replace('package mcport.test;', f'package {pkg};', 1), encoding='utf-8')
        done.append(f'wrote {mobs}')
    if res.exists():
        done.append(f'kept {res}')
    else:
        res.parent.mkdir(parents=True, exist_ok=True)
        res.write_text(json.dumps({
            'schemaVersion': 1, 'id': testid, 'version': '1.0.0',
            'name': f'{meta.get("name", modid)} - client gametest (TEST-ONLY)', 'environment': '*',
            'entrypoints': {'fabric-client-gametest': [f'{pkg}.PortClientGameTest']},
            'depends': {modid: '*', 'fabric-api': '*'}}, indent=2) + '\n', encoding='utf-8')
        done.append(f'wrote {res}')

    raw = gradle.read_bytes().decode('utf-8')
    eol = '\r\n' if '\r\n' in raw else '\n'
    add = [k for k in GRADLE if k not in raw]
    if add:
        text = raw.rstrip('\r\n') + eol + eol.join(GRADLE[k].replace('{testid}', testid).replace('\n', eol) for k in add) + eol
        gradle.write_bytes(text.encode('utf-8'))
    done.append(f'build.gradle: added {add}' if add else 'build.gradle: already set up')
    print('\n'.join(done))
    print(f'next: replace the example in PortClientGameTest with the port\'s checks; filter sections with -D{prefix}.test.only=<prefix>')


if __name__ == '__main__':
    main()
