package mcport.test;

import java.util.stream.Stream;
import net.minecraft.client.gui.components.events.ContainerEventHandler;
import net.minecraft.client.gui.components.events.GuiEventListener;
import java.util.Locale;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;

/**
 * TEST-ONLY template of a Fabric client gametest for a port (from the VS2/Eureka, Immersive Portals and Rustic
 * Engineer tests). In a Loom project: python init_gametest.py <project> puts it in src/gametest; replace the example.
 * Run the client with -Dfabric.client.gametest; a failed check throws, which fails the run.
 * Lessons already learned:
 *  - format numbers for commands with Locale.ROOT (the system locale is Italian: "0,5" breaks /tp);
 *  - in the modpack a new world loads chunks late (C2ME, Distant Horizons): wait before /fill or /setblock
 *    (waitChunks); never rely on waitForChunksRender there: with Sodium/Iris/Immersive Portals it never returns;
 *  - run one section only with -Dmcport.test.only=<section prefix> (sections are named in section(...)), one case of it with
 *    <section>:<case> (loops over mobs or items ask only(...)): it saves more time than anything else;
 *  - optional mods (soft dependencies): check modLoaded(id) and reach their classes by reflection, so the test
 *    jar still loads without them;
 *  - a mob with a death animation stays alive for a while after /kill: use discard() in tests;
 *  - TestInput.pressKey presses and releases in the same tick: use holdKeyFor to be seen by isDown();
 *  - the next run deletes the screenshots of this one: copy them at once;
 *  - with Distant Horizons use viewDistance(5) to (8): farther, it waits for the near chunks and the horizon never starts;
 *  - log every measurement, so a failed run still says how far it got.
 */
public class PortClientGameTest implements FabricClientGameTest {
    private static void log(String s) { System.out.println("[MCPORT-TEST] " + s); }

    private static void check(boolean ok, String what) {
        log((ok ? "PASS " : "FAIL ") + what);
        if (!ok) throw new AssertionError(what);
    }

    private static String cmd(String format, Object... args) { return String.format(Locale.ROOT, format, args); }

    /** True if this section should run (all, or those starting with -Dmcport.test.only). */
    private static boolean section(String name) {
        String only = System.getProperty("mcport.test.only", "").split(":")[0];
        boolean run = only.isEmpty() || name.startsWith(only);
        log((run ? "SECTION " : "SKIP ") + name);
        return run;
    }

    /** Inside a section, true if this case (a mob, an item) should run: -Dmcport.test.only=powerkeys:zombie runs that one alone. */
    private static boolean only(String name) {
        String[] only = System.getProperty("mcport.test.only", "").split(":", 2);
        return only.length < 2 || only[1].equals(name);
    }

    /** Every widget of a screen, lists included (clickScreenButton does not look inside OptionsList). */
    private static Stream<GuiEventListener> widgets(ContainerEventHandler parent) {
        return parent.children().stream().flatMap(c -> c instanceof ContainerEventHandler h ? Stream.concat(Stream.of(c), widgets(h)) : Stream.of(c));
    }

    private static boolean modLoaded(String id) { return FabricLoader.getInstance().isModLoaded(id); }

    /** The server learns the new distance only from broadcastOptions(). */
    private static void viewDistance(ClientGameTestContext ctx, int chunks) {
        ctx.runOnClient(mc -> { mc.options.renderDistance().set(chunks); mc.options.broadcastOptions(); });
        ctx.waitTicks(5);
    }

    /** Waits (at most maxTicks) until the server ticks entities at pos and at the bottom of its column; logs instead of failing.
     *  Stops at once if no player is near enough: those chunks would never tick (move the player first). */
    private static void waitChunks(ClientGameTestContext ctx, TestSingleplayerContext sp, BlockPos pos, int maxTicks) {
        for (int t = 0; t < maxTicks; t += 5) {
            if (sp.getServer().computeOnServer(s -> s.overworld().isPositionEntityTicking(pos)
                    && s.overworld().isPositionEntityTicking(pos.atY(s.overworld().getMinY())))) return;
            if (sp.getServer().computeOnServer(s -> {
                int far = Math.min(s.getPlayerList().getViewDistance(), s.getPlayerList().getSimulationDistance());
                return s.overworld().players().stream().noneMatch(p -> p.chunkPosition().getChessboardDistance(new ChunkPos(pos)) <= far);
            })) { log("WARN " + pos + " is out of the view distance of every player: not waiting"); return; }
            ctx.waitTicks(5);
        }
        log("WARN chunks at " + pos + " still not ticking after " + maxTicks + " ticks");
    }

    @Override
    public void runTest(ClientGameTestContext ctx) {
        try (TestSingleplayerContext sp = ctx.worldBuilder().create()) {
            ctx.waitTicks(40); // not waitForChunksRender: it never returns with Sodium/Iris in the modpack
            sp.getServer().runCommand("gamemode creative @a");
            sp.getServer().runCommand("time set day");
            sp.getServer().runCommand("weather clear");
            sp.getServer().runCommand("gamerule doDaylightCycle false");
            sp.getServer().runCommand("gamerule doMobSpawning false");

            BlockPos p = sp.getServer().computeOnServer(s -> s.getPlayerList().getPlayers().get(0).blockPosition());
            BlockPos target = p.offset(3, 0, 0);
            waitChunks(ctx, sp, target, 600);

            // EXAMPLE: replace with the port's own features (place its blocks, spawn its entities, press its keys)
            if (section("blocks")) {
                sp.getServer().runCommand(cmd("setblock %d %d %d minecraft:stone", target.getX(), target.getY(), target.getZ()));
                ctx.waitTicks(5);
                check(sp.getServer().computeOnServer(s -> s.overworld().getBlockState(target).is(Blocks.STONE)),
                    "setblock works at " + target);
                ctx.takeScreenshot("mcport_01_example");
            }
            if (section("compat:sodium") && modLoaded("sodium")) {
                log("sodium present: put soft-dependency checks here, by reflection");
            }
        }
        log("ALL PASSED");
    }
}
