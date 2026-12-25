// Methods that no longer override: same name as a superclass/interface method, but no super method with the same parameters.
// They compile (when @Override is missing) and are silently never called. Usage:
//   java CheckLostOverrides.java <classes dir> <file with the runtime classpath>   (heuristic: overloads are reported too)
import java.io.*; import java.lang.reflect.*; import java.net.*; import java.nio.file.*; import java.util.*;
public class CheckLostOverrides {
    static void supers(Class<?> c, Set<Class<?>> out) {
        if (c == null) return;
        for (Class<?> i : c.getInterfaces()) if (out.add(i)) supers(i, out);
        if (c.getSuperclass() != null && out.add(c.getSuperclass())) supers(c.getSuperclass(), out);
    }
    public static void main(String[] a) throws Exception {
        List<URL> urls = new ArrayList<>(); Path root = Path.of(a[0]); urls.add(root.toUri().toURL());
        for (String s : Files.readString(Path.of(a[1])).trim().split(File.pathSeparator)) urls.add(new File(s).toURI().toURL());
        ClassLoader cl = new URLClassLoader(urls.toArray(URL[]::new), ClassLoader.getPlatformClassLoader()); int n = 0;
        for (Path p : (Iterable<Path>) Files.walk(root).filter(x -> x.toString().endsWith(".class"))::iterator) {
            String name = root.relativize(p).toString().replace(File.separatorChar, '.').replaceAll("\\.class$", "");
            if (name.contains(".mixin.")) continue;
            try {
                Class<?> c = Class.forName(name, false, cl); Set<Class<?>> sup = new LinkedHashSet<>(); supers(c, sup); sup.remove(Object.class);
                for (Method m : c.getDeclaredMethods()) {
                    if (m.isSynthetic() || Modifier.isStatic(m.getModifiers()) || Modifier.isPrivate(m.getModifiers())) continue;
                    Class<?> hit = null; boolean ok = false;
                    // a bridge in c means m implements a generic super method
                    for (Method b : c.getDeclaredMethods()) if (b.isBridge() && b.getName().equals(m.getName()) && b.getParameterCount() == m.getParameterCount()) ok = true;
                    for (Class<?> s : sup) for (Method o : s.getDeclaredMethods()) if (o.getName().equals(m.getName()) && !Modifier.isStatic(o.getModifiers()) && !Modifier.isPrivate(o.getModifiers())) {
                        if (Arrays.equals(o.getParameterTypes(), m.getParameterTypes())) ok = true; else if (hit == null) hit = s;
                    }
                    if (!ok && hit != null) { n++; System.out.println(name + ": " + m.getName() + Arrays.toString(m.getParameterTypes()) + "  ~ " + hit.getName()); }
                }
            } catch (Throwable t) { System.out.println("skip " + name + " " + t); }
        }
        System.out.println(n + " to read");
    }
}
