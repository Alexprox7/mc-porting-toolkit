package mcport.audit;

import java.lang.reflect.Proxy;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import org.spongepowered.asm.mixin.MixinEnvironment;

/**
 * TEST-ONLY helper for mod ports (never shipped to players). From the VS2/Eureka 1.21.4 port, made generic.
 * System properties:
 *   mcport.audit.configs  comma-separated mixin config name prefixes to audit class by class (e.g. "mymod");
 *                         "*" (default) runs Mixin's own full audit, which stops at the first failure
 *   mcport.audit.handler  text that marks the port's merged handler methods in third-party targets
 *                         (default: the first prefix)
 *   mcport.audit.halt     true = quit the game right after the audit (for scripted runs)
 * Output lines start with [MCPORT-AUDIT]; the summary line is "[MCPORT-AUDIT] RESULT OK|FAILED|ERROR".
 * Once the server/client has started it runs MixinEnvironment.audit(), which loads every
 * class targeted by a mixin so that broken injection points fail now instead of later.
 * Fabric API is reached by reflection so this jar has no Minecraft names compiled in and
 * works in dev (Mojang names) and production (intermediary) alike.
 */
public class AuditMod implements ModInitializer {
    private static boolean done;

    @Override
    public void onInitialize() {
        hook("net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents", "SERVER_STARTED",
            "net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents$ServerStarted");
        if (FabricLoader.getInstance().getEnvironmentType().name().equals("CLIENT")) {
            hook("net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents", "CLIENT_STARTED",
                "net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents$ClientStarted");
        }
    }

    /**
     * Loads, one by one, every not-yet-loaded class targeted by the selected mixin configs. Loading a class
     * applies the mixins of ALL mods to it, so conflicts with other mods surface here. Errors are collected
     * instead of stopping at the first one.
     */
    private static void perClassAudit(String[] prefixes) {
        int loaded = 0, failed = 0;
        try {
            Object transformer = MixinEnvironment.getCurrentEnvironment().getActiveTransformer();
            Object processor = fieldOfType(transformer, "MixinProcessor");
            java.util.List<?> configs = (java.util.List<?>) fieldNamed(processor, "configs");
            java.util.Set<String> targets = new java.util.TreeSet<>();
            for (Object cfg : configs) {
                org.spongepowered.asm.mixin.extensibility.IMixinConfig ic =
                    (org.spongepowered.asm.mixin.extensibility.IMixinConfig) cfg; // MixinConfig itself is package-private
                String name = ic.getName();
                boolean ours = false;
                for (String p : prefixes) ours |= name.startsWith(p.trim());
                if (!ours) continue;
                java.util.Set<String> t = ic.getTargets();
                System.out.println("[MCPORT-AUDIT] config " + name + ": " + t.size() + " unloaded targets");
                targets.addAll(t);
            }
            ClassLoader cl = Thread.currentThread().getContextClassLoader();
            for (String t : targets) {
                try {
                    Class<?> c = Class.forName(t.replace('/', '.'), false, cl);
                    loaded++;
                    String dotted = t.replace('/', '.');
                    if (!dotted.startsWith("net.minecraft.") && !dotted.startsWith("com.mojang.")) {
                        // third-party target (compat mixin): show whether our handlers were merged in
                        String mark = System.getProperty("mcport.audit.handler", prefixes[0].trim());
                        int n = 0;
                        for (java.lang.reflect.Method m : c.getDeclaredMethods()) if (m.getName().contains(mark)) n++;
                        System.out.println("[MCPORT-AUDIT] compat target " + t + ": " + n + " '" + mark + "' handler(s) merged");
                    }
                } catch (Throwable e) {
                    failed++;
                    Throwable root = e;
                    while (root.getCause() != null) root = root.getCause();
                    System.out.println("[MCPORT-AUDIT] CLASS FAILED " + t + ": " + e + " | root: " + root);
                }
            }
            System.out.println("[MCPORT-AUDIT] RESULT " + (failed == 0 ? "OK" : "FAILED") + " loaded=" + loaded + " failed=" + failed);
        } catch (Throwable t) {
            System.out.println("[MCPORT-AUDIT] RESULT ERROR (audit could not run): " + t);
            t.printStackTrace(System.out);
        }
    }

    private static Object fieldOfType(Object o, String simpleTypeName) throws Exception {
        for (Class<?> c = o.getClass(); c != null; c = c.getSuperclass()) {
            for (java.lang.reflect.Field f : c.getDeclaredFields()) {
                if (f.getType().getSimpleName().equals(simpleTypeName)) { f.setAccessible(true); return f.get(o); }
            }
        }
        throw new NoSuchFieldException(simpleTypeName + " in " + o.getClass());
    }

    private static Object fieldNamed(Object o, String name) throws Exception {
        for (Class<?> c = o.getClass(); c != null; c = c.getSuperclass()) {
            try { java.lang.reflect.Field f = c.getDeclaredField(name); f.setAccessible(true); return f.get(o); }
            catch (NoSuchFieldException ignored) { }
        }
        throw new NoSuchFieldException(name + " in " + o.getClass());
    }

    private static void hook(String holder, String field, String iface) {
        try {
            Object event = Class.forName(holder).getField(field).get(null);
            Class<?> type = Class.forName(iface);
            Object listener = Proxy.newProxyInstance(AuditMod.class.getClassLoader(), new Class<?>[] {type},
                (proxy, method, args) -> {
                    if (method.getDeclaringClass() == Object.class) {
                        return method.getName().equals("equals") ? proxy == args[0]
                            : method.getName().equals("hashCode") ? System.identityHashCode(proxy) : "AuditListener";
                    }
                    runAudit(field);
                    return null;
                });
            Class.forName("net.fabricmc.fabric.api.event.Event").getMethod("register", Object.class).invoke(event, listener);
        } catch (Throwable t) {
            System.out.println("[MCPORT-AUDIT] could not hook " + field + ": " + t);
        }
    }

    private static synchronized void runAudit(String when) {
        if (done) return;
        done = true;
        System.out.println("[MCPORT-AUDIT] START after " + when);
        String prefixes = System.getProperty("mcport.audit.configs", "*");
        if (prefixes.equals("*")) {
            try {
                MixinEnvironment.getCurrentEnvironment().audit();
                System.out.println("[MCPORT-AUDIT] RESULT OK (full Mixin audit, no exception)");
            } catch (Throwable t) {
                System.out.println("[MCPORT-AUDIT] RESULT FAILED: " + t);
                t.printStackTrace(System.out);
            }
        } else {
            perClassAudit(prefixes.split(","));
        }
        if (Boolean.getBoolean("mcport.audit.halt")) {
            System.out.flush();
            Runtime.getRuntime().halt(0);
        }
    }
}
