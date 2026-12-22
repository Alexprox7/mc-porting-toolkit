import java.io.*; import java.nio.file.*; import java.util.*; import java.util.stream.*; import java.util.zip.*;
import org.objectweb.asm.*; import org.objectweb.asm.tree.*;

/**
 * Finds methods of a MOD interface that a mod class gets from a MINECRAFT superclass only because the two share a
 * (Mojang) name. It works in dev; in the production jar the vanilla method is renamed to method_1234 and the interface's
 * is not: AbstractMethodError, or the interface's default silently takes over. (una mod: Pet.isOwnedBy.)
 * Usage: java -cp asm.jar;asm-tree.jar CheckInterfaceClash.java <mojang-named MC jar> <mod classes dir or dev jar>...
 */
public class CheckInterfaceClash {
    static final Map<String, ClassNode> ALL = new HashMap<>();
    static final Set<String> MOD = new TreeSet<>();

    static void add(byte[] b, boolean mod) {
        ClassNode n = new ClassNode();
        new ClassReader(b).accept(n, ClassReader.SKIP_CODE | ClassReader.SKIP_DEBUG);
        ALL.put(n.name, n);
        if (mod) MOD.add(n.name);
    }

    static void read(String path, boolean mod) throws IOException {
        Path p = Path.of(path);
        if (Files.isDirectory(p)) {
            try (Stream<Path> s = Files.walk(p)) {
                for (Path f : (Iterable<Path>) s.filter(x -> x.toString().endsWith(".class"))::iterator) add(Files.readAllBytes(f), mod);
            }
        } else try (ZipFile z = new ZipFile(p.toFile())) {
            for (ZipEntry e : Collections.list(z.entries())) if (e.getName().endsWith(".class")) add(z.getInputStream(e).readAllBytes(), mod);
        }
    }

    static MethodNode find(ClassNode c, MethodNode m) {
        for (MethodNode x : c.methods) if (x.name.equals(m.name) && x.desc.equals(m.desc)) return x;
        return null;
    }

    /** All interfaces of a class, its superclasses' included. */
    static void interfaces(String name, Set<String> out) {
        for (ClassNode c = ALL.get(name); c != null; c = c.superName == null ? null : ALL.get(c.superName))
            for (String i : c.interfaces) if (out.add(i)) interfaces(i, out);
    }

    public static void main(String[] a) throws IOException {
        read(a[0], false);
        for (int i = 1; i < a.length; i++) read(a[i], true);
        Set<String> found = new TreeSet<>();
        for (String name : MOD) {
            ClassNode c = ALL.get(name);
            if ((c.access & Opcodes.ACC_INTERFACE) != 0) continue;
            Set<String> ifs = new HashSet<>();
            interfaces(name, ifs);
            for (String i : ifs) if (MOD.contains(i)) for (MethodNode m : ALL.get(i).methods) {
                if ((m.access & (Opcodes.ACC_STATIC | Opcodes.ACC_PRIVATE | Opcodes.ACC_SYNTHETIC)) != 0) continue;
                // declared by a Minecraft interface above ours: the remapper follows it
                Set<String> up = new HashSet<>();
                interfaces(i, up);
                if (up.stream().anyMatch(u -> !MOD.contains(u) && ALL.containsKey(u) && find(ALL.get(u), m) != null)) continue;
                for (ClassNode s = c; s != null; s = s.superName == null ? null : ALL.get(s.superName)) {
                    if (find(s, m) == null) continue;
                    // the first implementation is vanilla's, or a mod override of a vanilla method (renamed with it)
                    boolean vanilla = false;
                    for (ClassNode t = s; t != null && !vanilla; t = t.superName == null ? null : ALL.get(t.superName))
                        if (!MOD.contains(t.name) && t.name.startsWith("net/minecraft") && find(t, m) != null) vanilla = true;
                    if (vanilla) found.add(((m.access & Opcodes.ACC_ABSTRACT) != 0 ? "ABSTRACT " : "DEFAULT  ") + i + "." + m.name + m.desc + "   in " + name + " from " + s.name);
                    break;
                }
            }
        }
        found.forEach(System.out::println);
        System.out.println(found.size() + " clashes");
    }
}
