"""Self-contained tests for mcport (fixtures in temp dirs). Run: python -m unittest discover -s tests"""
import subprocess, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mcport

TINY_A = """tiny\t2\t0\tofficial\tintermediary\tnamed
c\ta\tnet/minecraft/class_1\tnet/minecraft/resources/ResourceLocation
c\tb\tnet/minecraft/class_2\tnet/minecraft/resources/ResourceKey
\tm\t()La;\tc\tmethod_10\tlocation
\tm\t()V\td\tmethod_11\tunchanged
\tf\tZ\te\tfield_20\tisClientSide
\tm\t()V\tf\tmethod_12\tlambda$foo$0
\tm\t(F)Z\tg\tmethod_13\thurt
\tm\t()La;\th\tmethod_14\tgetNormal
c\tc\tnet/minecraft/class_3\tnet/minecraft/Gone
"""
TINY_B = """tiny\t2\t0\tofficial\tintermediary\tnamed
c\tx\tnet/minecraft/class_1\tnet/minecraft/resources/Identifier
c\ty\tnet/minecraft/class_2\tnet/minecraft/resources/ResourceKey
\tm\t()Lx;\tz\tmethod_10\tidentifier
\tm\t()V\tw\tmethod_11\tunchanged
\tf\tZ\tv\tfield_20\tclientSide
\tm\t()V\tu\tmethod_12\tlambda$bar$0
\tm\t()Z\tt\tmethod_13\thurtClient
\tm\t()Lx;\ts\tmethod_99\tgetUnitVec3i
"""


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode('utf-8'))
    return p


class RenamesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        write(self.tmp.name, '1.0/loom.mappings.1_0.layered+hash.1-v2/mappings.tiny', TINY_A)
        write(self.tmp.name, '2.0/loom.mappings.2_0.layered+hash.1-v2/mappings.tiny', TINY_B)

    def tearDown(self):
        self.tmp.cleanup()

    def test_bridges_through_intermediary(self):
        t = mcport.renames('1.0', '2.0', self.tmp.name)
        self.assertEqual(t['classes'], {'net.minecraft.resources.ResourceLocation': 'net.minecraft.resources.Identifier'})
        self.assertEqual(len(t['methods']), 1)  # unchanged and lambda are skipped
        m = t['methods'][0]
        self.assertEqual((m['owner'], m['old'], m['new']), ('net.minecraft.resources.ResourceKey', 'location', 'identifier'))
        self.assertEqual(m['desc'], '()Lnet/minecraft/resources/ResourceLocation;')  # official names remapped
        self.assertEqual([(f['old'], f['new']) for f in t['fields']], [('isClientSide', 'clientSide')])
        self.assertEqual(t['removed_classes'], ['net.minecraft.Gone'])
        # same intermediary but new parameters: reported, never treated as a safe rename
        self.assertEqual([(e['old'], e['new']) for e in t['signature_changed']], [('hurt', 'hurtClient')])
        # removed + added with the same signature in a surviving class: a suggestion only
        self.assertEqual([(e['old'], e['new']) for e in t['suggested']], [('getNormal', 'getUnitVec3i')])

    def test_missing_version_fails_clearly(self):
        with self.assertRaises(SystemExit) as cm:
            mcport.renames('1.0', '26.1', self.tmp.name)
        self.assertIn('26.1', str(cm.exception))


class DetectTest(unittest.TestCase):
    def test_fabric_yarn_crlf(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, 'gradle.properties', 'minecraft_version=1.20.1\nyarn_mappings=1.20.1+build.10\n')
            write(d, 'build.gradle', "plugins { id 'fabric-loom' }\njava { sourceCompatibility = JavaVersion.VERSION_17 }\n")
            write(d, 'src/main/resources/fabric.mod.json', '{"depends": {"minecraft": "~1.20.1"}}')
            write(d, 'src/main/resources/ex.mixins.json', '{}')
            write(d, 'src/main/java/a/A.java', 'import net.minecraft.util.math.BlockPos;\r\nimport net.minecraft.entity.Entity;\r\n'
                                               '@Mixin(Entity.class) class A {}\r\n')
            write(d, 'build/ignored/B.java', 'import net.minecraft.core.BlockPos;\n')  # build dirs are skipped
            info = mcport.detect(d)
        self.assertEqual(info['loaders'], ['fabric'])
        self.assertEqual(info['minecraft'], '1.20.1')
        self.assertEqual(info['mappings'], 'yarn')
        self.assertEqual(info['java'], 17)
        self.assertEqual(info['mixin_classes'], 1)
        self.assertEqual(info['crlf_files'], 1)
        self.assertEqual(len(info['mixin_configs']), 1)

    def test_neoforge_mojang(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, 'gradle.properties', 'minecraft_version=1.21.1\n')
            write(d, 'build.gradle', "plugins { id 'net.neoforged.moddev' }\n")
            write(d, 'src/main/resources/META-INF/neoforge.mods.toml', 'modLoader="javafml"\n')
            write(d, 'src/main/java/a/A.java', 'import net.minecraft.core.BlockPos;\n')
            info = mcport.detect(d)
        self.assertEqual(info['loaders'], ['neoforge'])
        self.assertEqual(info['mappings'], 'mojang')

    def test_forge_mods_toml(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, 'src/main/resources/META-INF/mods.toml', 'modLoader="javafml"\n[[dependencies.x]]\nmodId="forge"\n')
            self.assertEqual(mcport.detect(d)['loaders'], ['forge'])


TABLE = {
    'from': '1.0', 'to': '2.0',
    'classes': {'net.minecraft.resources.ResourceLocation': 'net.minecraft.resources.Identifier',
                'net.minecraft.world.entity.animal.WaterAnimal': 'net.minecraft.world.entity.animal.fish.WaterAnimal'},
    'methods': [{'owner': 'net.minecraft.resources.ResourceKey', 'new_owner': 'net.minecraft.resources.ResourceKey',
                 'old': 'location', 'new': 'identifier', 'desc': '()V'},
                {'owner': 'a.A', 'new_owner': 'a.A', 'old': 'run', 'new': 'go', 'desc': '()V'},
                {'owner': 'b.B', 'new_owner': 'b.B', 'old': 'run', 'new': 'execute', 'desc': '()V'}],
    'fields': [],
    'signature_changed': [{'owner': 'net.minecraft.world.entity.Entity', 'new_owner': 'net.minecraft.world.entity.Entity',
                           'kind': 'method', 'old': 'hurt', 'new': 'hurtClient', 'desc': '(F)Z', 'new_desc': '()Z'}],
    'suggested': [], 'removed_classes': ['net.minecraft.Gone'],
}

SRC = ('package p;\r\n'
       'import net.minecraft.resources.ResourceLocation;\r\n'
       'import net.minecraft.world.entity.animal.WaterAnimal;\r\n'
       'class A {\r\n'
       '    ResourceLocation id = ResourceLocation.tryParse("x"); Object o = key.location();\r\n'
       '    void f(Entity e) { e.hurt(1f); thing.run(); boolean w = e instanceof WaterAnimal; }\r\n'
       '}\r\n')

LOG = """> Task :compileJava
{f}:5: error: cannot find symbol
    ResourceLocation id = ResourceLocation.tryParse("x"); Object o = key.location();
                                                                        ^
  symbol:   method location()
  location: variable key of type ResourceKey<Level>
{f}:6: error: cannot find symbol
    void f(Entity e) {{ e.hurt(1f); thing.run(); boolean w = e instanceof WaterAnimal; }}
                         ^
  symbol:   method hurt(float)
  location: variable e of type Entity
{f}:6: error: cannot find symbol
    void f(Entity e) {{ e.hurt(1f); thing.run(); boolean w = e instanceof WaterAnimal; }}
                                        ^
  symbol:   method run()
  location: variable thing of type Thing
{f}:9: error: package net.neoforged.bus.api does not exist
{f}:10: error: cannot find symbol
  symbol:   class Gone
  location: class A
e: file:///{f2}:3:7 Unresolved reference 'location'.
3 errors
"""


class ApplyReportTest(unittest.TestCase):
    def test_parse_errors(self):
        errs = mcport.parse_errors(LOG.format(f='C:/p/A.java', f2='C:/p/K.kt'))
        self.assertEqual(len(errs), 6)
        self.assertEqual((errs[0]['symbol_kind'], errs[0]['symbol'], errs[0]['location'], errs[0]['col']),
                         ('method', 'location', 'ResourceKey', 72))  # generics stripped from the location type
        self.assertEqual((errs[5]['file'], errs[5]['line'], errs[5]['symbol']), ('C:/p/K.kt', 3, 'location'))

    def test_apply_safe_only_keeps_crlf_and_backs_up(self):
        with tempfile.TemporaryDirectory() as d:
            src = write(d, 'src/p/A.java', SRC)
            log = write(d, 'build.log', LOG.format(f=str(src), f2=str(Path(d) / 'K.kt')))
            res = mcport.apply(d, TABLE, log=str(log))
            out = src.read_bytes().decode('utf-8')
            self.assertTrue((Path(d) / '.mcport-backup' / 'src' / 'p' / 'A.java').read_bytes() == SRC.encode())
            self.assertTrue((Path(d) / 'mcport-changes.log').is_file())
        self.assertNotIn('\n', out.replace('\r\n', ''))  # every line ending is still CRLF
        self.assertIn('import net.minecraft.resources.Identifier;', out)
        self.assertIn('import net.minecraft.world.entity.animal.fish.WaterAnimal;', out)
        self.assertIn('Identifier id = Identifier.tryParse("x"); Object o = key.identifier();', out)
        self.assertIn('e instanceof WaterAnimal', out)   # simple name unchanged: only the package moved
        self.assertIn('e.hurt(1f)', out)                 # signature change: never applied
        self.assertIn('thing.run()', out)                # ambiguous (run -> go | execute): left alone
        self.assertEqual(sorted(c[2] for c in res['changes']).count('method'), 1)

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            src = write(d, 'A.java', SRC)
            res = mcport.apply(d, TABLE, dry_run=True)
            self.assertEqual(src.read_bytes(), SRC.encode())
            self.assertFalse((Path(d) / '.mcport-backup').exists())
        self.assertGreater(len(res['changes']), 0)

    def test_kotlin_property_through_getter(self):
        table = dict(TABLE, methods=[{'owner': 'L', 'new_owner': 'L', 'old': 'getMinBuildHeight', 'new': 'getMinY', 'desc': '()I'}])
        with tempfile.TemporaryDirectory() as d:
            kt = write(d, 'K.kt', 'val y = level.minBuildHeight + level.getMinBuildHeight()\n')
            log = write(d, 'b.log', f"e: file:///{kt.as_posix()}:1:15 Unresolved reference 'minBuildHeight'.\n")
            mcport.apply(d, table, log=str(log))
            self.assertEqual(kt.read_text(), 'val y = level.minY + level.getMinBuildHeight()\n')

    def test_overload_left_behind_by_rename(self):
        table = dict(TABLE, methods=[{'owner': 'net.minecraft.core.Direction', 'new_owner': 'net.minecraft.core.Direction',
                                      'old': 'getNearest', 'new': 'getApproximateNearest', 'desc': '(DDD)V'}])
        log = ("{f}:3: error: no suitable method found for getNearest(double,double,double)\n"
               "        Direction d = Direction.getNearest(x, y, z);\n"
               "                               ^\n"
               "    method Direction.getNearest(Vec3) is not applicable\n"
               "{f}:4: error: no suitable method found for getNearest(int)\n"
               "        Thing t = Other.getNearest(1);\n"
               "                       ^\n"
               "    method Other.getNearest(String) is not applicable\n")
        with tempfile.TemporaryDirectory() as d:
            src = write(d, 'A.java', 'class A {\n void f() {\n        Direction d = Direction.getNearest(x, y, z);\n'
                                     '        Thing t = Other.getNearest(1);\n }\n}\n')
            mcport.apply(d, table, log=str(write(d, 'b.log', log.format(f=src))))
            out = src.read_text()
        self.assertIn('Direction.getApproximateNearest(x, y, z)', out)
        self.assertIn('Other.getNearest(1)', out)  # another class: not touched

    def test_known_trap_is_reported_not_applied(self):
        trap = {'owner': 'net.minecraft.world.level.LevelHeightAccessor', 'new_owner': 'x', 'old': 'getMaxBuildHeight',
                'new': 'getMaxY', 'desc': '()I', 'note': 'off by one'}
        table = dict(TABLE, caution=[trap], **{'from': '1.21.4', 'to': '1.21.11'})  # no guided rule in this range
        with tempfile.TemporaryDirectory() as d:
            kt = write(d, 'K.kt', 'val y = level.maxBuildHeight\n')
            log = write(d, 'b.log', f"e: file:///{kt.as_posix()}:1:15 Unresolved reference 'maxBuildHeight'.\n")
            mcport.apply(d, table, log=str(log))
            self.assertEqual(kt.read_text(), 'val y = level.maxBuildHeight\n')
            self.assertIn('ATTENZIONE', mcport.report(log.read_text(), table))

    def test_guided_rules_only_on_error_lines(self):
        table = dict(TABLE, **{'from': '1.21.1', 'to': '1.21.11'})
        src = ('class A {\n'
               '  int a = level.getMaxBuildHeight();\n'
               '  int b = this.level().getMaxBuildHeight() - 1;\n'
               '  int c = get(x).getMaxBuildHeight();\n'       # receiver with arguments: left alone
               '  boolean d = level.isClientSide && e.isClientSide();\n'
               '  int untouched = level.getMaxBuildHeight();\n'  # no error reported on this line
               '}\n')
        log = ''.join(f'{{f}}:{n}: error: cannot find symbol\n  symbol:   method getMaxBuildHeight()\n' for n in (2, 3, 4)) + \
              '{f}:5: error: isClientSide has private access in Level\n'
        with tempfile.TemporaryDirectory() as d:
            f = write(d, 'A.java', src)
            mcport.apply(d, table, log=str(write(d, 'b.log', log.format(f=f))))
            out = f.read_text().splitlines()
        self.assertEqual(out[1], '  int a = level.getMaxBuildHeight();')  # trap: reported, never rewritten
        self.assertEqual(out[2], '  int b = this.level().getMaxBuildHeight() - 1;')
        self.assertEqual(out[3], '  int c = get(x).getMaxBuildHeight();')
        self.assertEqual(out[4], '  boolean d = level.isClientSide() && e.isClientSide();')
        self.assertEqual(out[5], '  int untouched = level.getMaxBuildHeight();')
        # outside the version range nothing is rewritten
        with tempfile.TemporaryDirectory() as d:
            f = write(d, 'A.java', src)
            mcport.apply(d, dict(TABLE, **{'from': '1.21.4', 'to': '1.21.8'}), log=str(write(d, 'b.log', log.format(f=f))))
            self.assertEqual(f.read_text(), src)

    def test_gui_rules_keyed_on_argument_types(self):
        table = dict(TABLE, **{'from': '1.21.1', 'to': '1.21.4'})
        src = ('class A {\n'
               '  void r() { gfx.blit(TEX, x, y, 0f, 0f, 16, 16, 64, 64); }\n'
               '  void s() { gfx.blitSprite(ICON, x, y, 9, 9); }\n'
               '  void t() { gfx.blitSprite(ICON, x, y, 5, 9, 9); }\n'   # old blitOffset overload: not 1:1
               '}\n')
        log = ('{f}:2: error: no suitable method found for blit(ResourceLocation,int,int,float,float,int,int,int,int)\n'
               '{f}:3: error: no suitable method found for blitSprite(ResourceLocation,int,int,int,int)\n'
               '{f}:4: error: no suitable method found for blitSprite(ResourceLocation,int,int,int,int,int)\n')
        with tempfile.TemporaryDirectory() as d:
            f = write(d, 'A.java', src)
            mcport.apply(d, table, log=str(write(d, 'b.log', log.format(f=f))))
            out = f.read_text().splitlines()
        rt = 'net.minecraft.client.renderer.RenderType::guiTextured, '
        self.assertEqual(out[1], '  void r() { gfx.blit(' + rt + 'TEX, x, y, 0f, 0f, 16, 16, 64, 64); }')
        self.assertEqual(out[2], '  void s() { gfx.blitSprite(' + rt + 'ICON, x, y, 9, 9); }')
        self.assertEqual(out[3], '  void t() { gfx.blitSprite(ICON, x, y, 5, 9, 9); }')

    def test_report_per_file(self):
        text = mcport.report(LOG.format(f='C:/p/A.java', f2='C:/p/K.kt'), TABLE)
        self.assertIn('## File con più errori (2 file in tutto)', text)
        self.assertIn('- 5 `C:/p/A.java`', text)

    def test_what_went_wrong(self):
        out = 'x\n* What went wrong:\nCould not resolve all dependencies\n> porting_lib:base\n\n* Try:\n'
        self.assertIn('Could not resolve all dependencies', mcport.what_went_wrong(out))

    def test_report_categories(self):
        text = mcport.report(LOG.format(f='C:/p/A.java', f2='C:/p/K.kt'), TABLE)
        self.assertIn('## Firma cambiata (nota) (1)', text)
        self.assertIn('Entity.hurt -> hurtClient', text)
        self.assertIn('## API del loader (1)', text)
        self.assertIn('## Classe rimossa (1)', text)
        self.assertIn('## Rinomina sicura non applicata (2)', text)  # location in A.java and in K.kt
        self.assertIn('## Simbolo sconosciuto (1)', text)            # run: ambiguous
        self.assertIn('setId', mcport.report('', dict(TABLE, **{'from': '1.21.1', 'to': '1.21.4'})))
        self.assertNotIn('setId', mcport.report('', dict(TABLE, **{'from': '1.21.4', 'to': '1.21.11'})))


class TrapsTest(unittest.TestCase):
    def test_check_traps(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'testkit'))
        import check_traps
        with tempfile.TemporaryDirectory() as t:
            write(t, 'src/Bad.java', """class Bad extends Animal {
    // comment
    public void remove(RemovalReason r) { COUNT--; super.remove(r); }
    protected void tickRidden(Player p, Vec3 v) { spin(); }
    void hit() { level().broadcastEntityEvent(this, (byte) 63); }
}""")
            write(t, 'src/Good.java', """class Good extends Animal {
    public void remove(RemovalReason r) { if (r != RemovalReason.CHANGED_DIMENSION) COUNT--; super.remove(r); }
    public void remove(int slot) { list.remove(slot); }
    protected void tickRidden(Player p, Vec3 v) { super.tickRidden(p, v); }
    void hit() { level().broadcastEntityEvent(this, (byte) 90); } // LivingEntityRenderState
}""")
            write(t, 'src/R.java', 'import x.LivingEntityRenderState;\nclass R extends EntityRenderer<Spit, LivingEntityRenderState> {}')
            write(t, 'src/M.java', '@Mixin(X.class)\nclass M { void a() { field_12345 = 1; } }')
            write(t, 'src/r.json', '{"attribute": "minecraft:generic.armor"}')
            write(t, 'build/Bad.java', 'class Bad { public void remove(RemovalReason r) { x(); } }')
            found = list(check_traps.scan(t))
        self.assertEqual([l.split(': ')[0] for l in found],
                         ['src/Bad.java:3', 'src/Bad.java:4', 'src/Bad.java:5', 'src/M.java:2', 'src/R.java:2', 'src/r.json:1'])



class MixinCheckTest(unittest.TestCase):
    def test_local_before_callback_info(self):
        script = Path(__file__).resolve().parents[1] / 'testkit' / 'mixincheck.py'
        with tempfile.TemporaryDirectory() as t:
            write(t, 'src/p/M.java', '''package p;
@Pseudo
@Mixin(targets = "absent.Mod")
class M {
    @Inject(method = "a", at = @At("HEAD"))
    private void bad(@Local(ordinal = 0) int n, CallbackInfo ci) {}
    @Inject(method = "a", at = @At("HEAD"))
    private void good(CallbackInfoReturnable<Integer> ci, @Local int n) {}
}''')
            write(t, 'm.json', '{"package": "p", "mixins": ["M"]}')
            r = subprocess.run([sys.executable, str(script), t + '/src', t + '/m.json', '--', 'none.jar'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertEqual([l for l in r.stdout.splitlines() if 'BEFORE' in l], ['M: L5 @Local/@Share BEFORE CallbackInfo: they must come after it'])


if __name__ == '__main__':
    unittest.main()
