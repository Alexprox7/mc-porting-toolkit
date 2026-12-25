package mcport.test;

import io.netty.buffer.ByteBuf;
import io.netty.buffer.Unpooled;
import java.lang.reflect.Method;
import java.util.*;
import java.util.function.Function;
import java.util.function.Supplier;
import net.fabricmc.fabric.api.client.gametest.v1.context.*;
import net.fabricmc.fabric.api.event.player.UseEntityCallback;
import net.minecraft.client.CameraType;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.game.ClientboundMoveVehiclePacket;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.monster.Husk;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.phys.Vec3;

/** TEST-ONLY helpers for ports with mobs: an arena, PowerKeys moves as a table, saves and packets through bytes.
 *  <pre>
 *  MobTest mobs = new MobTest(ctx, sp.getServer(), "mymod");
 *  mobs.prepare();
 *  mobs.saveAndLoad("ogre");
 *  mobs.ride("ogre", false, new MobTest.Move("attack", "punch", 2.2, 0, 0, 30, true), new MobTest.Move("special", "stomp", 6, 0, 0, 40, true));
 *  mobs.finish(); // last: throws if anything failed
 *  </pre>
 *  Failures are collected, not thrown at once: a mob that throws would hide all those after it. */
public class MobTest {
    /** button: "attack" or "special" (methods of dev.powerkeys.Mounts); ahead/side/height: place of the enemy and of the mount. */
    public record Move(String button, String name, double ahead, double side, double height, int ticks, boolean hurts) {}

    public interface Job<T> { T run(MinecraftServer s) throws Exception; }
    public interface Task { void run(MinecraftServer s) throws Exception; }

    private final ClientGameTestContext ctx;
    private final TestServerContext server;
    private final String mod;
    private final List<String> failed = new ArrayList<>();
    /** Floor of the arena: high up, so that nothing else is around. */
    public final int y = 150;

    public MobTest(ClientGameTestContext ctx, TestServerContext server, String mod) {
        this.ctx = ctx; this.server = server; this.mod = mod;
    }

    public void check(boolean ok, String what) { log((ok ? "PASS " : "FAIL ") + what); if (!ok) failed.add(what); }
    /** Call it last: without it a failed check would leave the run green. */
    public void finish() { if (!failed.isEmpty()) throw new AssertionError(failed.size() + " failed: " + failed); }
    public static void log(String s) { System.out.println("[MCPORT-TEST] " + s); }
    public void cmd(String format, Object... args) { server.runCommand(String.format(Locale.ROOT, format, args)); }
    public <T> T on(Job<T> job) { return server.computeOnServer(s -> { try { return job.run(s); } catch (Exception e) { throw new RuntimeException(e); } }); }
    public void run(Task task) { on(s -> { task.run(s); return 0; }); }
    public static ServerPlayer player(MinecraftServer s) { return s.getPlayerList().getPlayers().get(0); }
    public static String id(Entity e) { return BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString(); }

    public static List<Entity> all(MinecraftServer s) {
        List<Entity> list = new ArrayList<>();
        s.overworld().getAllEntities().forEach(list::add);
        return list;
    }

    public Mob mob(MinecraftServer s, String name) {
        return (Mob) all(s).stream().filter(e -> id(e).equals(mod + ":" + name)).findFirst().orElse(null);
    }

    private static Optional<Husk> husk(MinecraftServer s) { return all(s).stream().filter(e -> e instanceof Husk).map(e -> (Husk) e).findFirst(); }

    /** Damage taken so far by the enemy (500 health, placed by ride or by hand). */
    public float huskDamage() { return on(s -> husk(s).map(h -> 500 - h.getHealth()).orElse(-1F)); }

    /** Fixed rules, noon, and an empty bedrock arena (moves may dig; but nothing spawns naturally on bedrock: use stone for raids). */
    public void prepare() {
        for (String rule : new String[]{"doDaylightCycle", "doMobSpawning", "doWeatherCycle", "doPatrolSpawning", "doTraderSpawning"}) cmd("gamerule %s false", rule);
        cmd("gamerule commandModificationBlockLimit 1000000"); // a /fill over 32768 blocks does nothing otherwise
        cmd("time set noon");
        cmd("weather clear");
        cmd("difficulty normal");
        cmd("gamemode creative @a");
        cmd("tp @p 0.5 %d -9.5 0 10", y + 1);
        BlockPos c = new BlockPos(0, y, 0);
        for (int t = 0; t < 1200 && !on(s -> s.overworld().isPositionEntityTicking(c.offset(40, 0, 40)) && s.overworld().isPositionEntityTicking(c.offset(-40, 0, -40))); t += 5) ctx.waitTicks(5);
        clear();
    }

    public void clear() {
        run(s -> { player(s).stopRiding(); all(s).forEach(e -> { if (!(e instanceof Player)) e.discard(); }); });
        cmd("fill -40 %d -40 40 %d 40 bedrock", y - 1, y - 1);
        for (int h = 0; h < 12; h += 4) cmd("fill -40 %d -40 40 %d 40 air", y + h, y + h + 3);
    }

    /** Singleplayer hands objects over: here a value goes through bytes, as with a real server. */
    public <T> void throughBytes(String what, StreamCodec<? super RegistryFriendlyByteBuf, T> codec, Function<MinecraftServer, T> value) {
        run(s -> {
            RegistryFriendlyByteBuf first = new RegistryFriendlyByteBuf(Unpooled.buffer(), s.registryAccess()), again = new RegistryFriendlyByteBuf(Unpooled.buffer(), s.registryAccess());
            codec.encode(first, value.apply(s));
            byte[] sent = bytes(first);
            codec.encode(again, codec.decode(first));
            check(first.readableBytes() == 0 && Arrays.equals(sent, bytes(again)), "through the network: " + what + " (" + sent.length + " bytes)");
        });
    }

    private static byte[] bytes(ByteBuf b) { byte[] out = new byte[b.readableBytes()]; b.getBytes(b.readerIndex(), out); return out; }

    public void saveAndLoad(String id) {
        run(s -> {
            Entity e = EntityType.byString(mod + ":" + id).orElseThrow().create(s.overworld(), EntitySpawnReason.COMMAND);
            CompoundTag tag = new CompoundTag();
            e.save(tag);
            check(EntityType.create(tag, s.overworld(), EntitySpawnReason.LOAD).isPresent(), id + ": saved and loaded again");
        });
    }

    // ---- PowerKeys (by reflection: only call these when it is loaded)

    private static Object powerkeys(String cls, String method, Class<?>[] types, Object... args) throws Exception {
        Method m = Class.forName("dev.powerkeys." + cls).getDeclaredMethod(method, types);
        m.setAccessible(true);
        return m.invoke(null, args);
    }

    /** Right click with the Universal Saddle, through the whole chain of callbacks. */
    public void saddleUp(String id) {
        run(s -> {
            ServerPlayer p = player(s);
            p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack((Item) ((Supplier<?>) Class.forName("dev.powerkeys.PowerKeys").getField("MOB_SADDLE").get(null)).get()));
            UseEntityCallback.EVENT.invoker().interact(p, p.level(), InteractionHand.MAIN_HAND, mob(s, id), null);
        });
        ctx.waitTicks(5);
    }

    private void look() {
        ctx.runOnClient(mc -> mc.level.getEntitiesOfClass(Husk.class, mc.player.getBoundingBox().inflate(40)).stream().findFirst()
                .ifPresent(h -> mc.player.lookAt(EntityAnchorArgument.Anchor.EYES, h.getEyePosition())));
        ctx.waitTicks(2);
        run(s -> husk(s).ifPresent(h -> player(s).lookAt(EntityAnchorArgument.Anchor.EYES, h.getEyePosition())));
    }

    /** Moves a ridden mob. The rider's client owns its place: without the packet it brings the mob back. */
    public static void carry(MinecraftServer s, double x, double y, double z) {
        Entity v = player(s).getVehicle();
        v.teleportTo(x, y, z);
        v.setDeltaMovement(Vec3.ZERO);
        player(s).connection.send(ClientboundMoveVehiclePacket.fromEntity(v));
    }

    private void order(String who, Move m) {
        run(s -> {
            if (player(s).getVehicle() == null) return;
            carry(s, 0.5, y + m.height, -3.5);
            husk(s).ifPresent(h -> { h.setHealth(500); h.invulnerableTime = 0; h.setDeltaMovement(Vec3.ZERO); h.teleportTo(0.5 + m.side, y, -3.5 + m.ahead); });
        });
        ctx.waitTicks(8);
        look();
        Vec3 before = on(s -> player(s).position());
        run(s -> powerkeys("Mounts", m.button, new Class<?>[]{ServerPlayer.class}, player(s)));
        StringBuilder trace = new StringBuilder();
        for (int i = 0; i < m.ticks; i++) {
            ctx.waitTicks(1);
            if (i % 5 == 0) trace.append(this.<String>on(s -> { Vec3 p = player(s).position(); return String.format(Locale.ROOT, " %d:(%.1f %.1f %.1f)%.0f", s.getTickCount() % 1000, p.x, p.y, p.z, husk(s).map(h -> 500 - h.getHealth()).orElse(-1F)); }));
            if (i == 14) ctx.takeScreenshot(mod + "_pk_" + who + "_" + m.name);
        }
        float d = huskDamage();
        Vec3 moved = on(s -> player(s).position()).subtract(before);
        // in the modpack a move can start and leave the mount still: read how far it went
        log(String.format(Locale.ROOT, "%s %s: damage %.1f, moved %.1f", who, m.name, d, moved.length()));
        if (m.hurts) { check(d > 0, who + ": " + m.name + " hurts the enemy (" + d + ")"); if (d <= 0) log("trace tick:(rider)damage" + trace); }
    }

    /** Mounts it, tries every move against an enemy ahead, then checks rider and companion unhurt and that it can be steered. */
    public void ride(String id, boolean flies, Move... moves) {
        clear();
        cmd("gamemode creative @a");
        cmd("tp @p 0.5 %d -9.5 0 0", y);
        cmd("summon %s:%s 0.5 %d -3.5 {NoAI:1b,PersistenceRequired:1b}", mod, id, y); // NBT skips finalizeSpawn: no gear
        ctx.waitTicks(30);
        run(s -> mob(s, id).setNoAi(false));
        saddleUp(id);
        boolean up = on(s -> player(s).getVehicle() != null && player(s).getVehicle() == mob(s, id));
        check(up, id + ": mounted");
        if (!up) return;
        run(s -> { player(s).setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY); player(s).setHealth(player(s).getMaxHealth()); });
        cmd("gamemode survival @a");
        cmd("summon cow 4.5 %d -3.5 {NoAI:1b,attributes:[{id:\"minecraft:max_health\",base:100d}],Health:100f}", y);
        run(s -> all(s).stream().filter(e -> e.getType() == EntityType.COW).forEach(c -> c.addTag("pk_owner:" + player(s).getUUID())));
        cmd("summon husk 0.5 %d 5.5 {NoAI:1b,PersistenceRequired:1b,attributes:[{id:\"minecraft:max_health\",base:500d}],Health:500f}", y);
        ctx.waitTicks(20);
        ctx.runOnClient(mc -> mc.options.setCameraType(CameraType.THIRD_PERSON_BACK));
        for (Move m : moves) order(id, m);
        run(s -> {
            check(player(s).getHealth() >= player(s).getMaxHealth(), id + ": rider unhurt (" + player(s).getHealth() + ")");
            check(all(s).stream().anyMatch(e -> e.getType() == EntityType.COW && ((LivingEntity) e).getHealth() >= 100), id + ": companion unhurt");
            check(player(s).getVehicle() == mob(s, id), id + ": still mounted");
            husk(s).ifPresent(Entity::discard);
            if (player(s).getVehicle() != null) carry(s, 0.5, y + (flies ? 4 : 0), -10.5);
        });
        ctx.waitTicks(10);
        ctx.runOnClient(mc -> { mc.player.setYRot(0); mc.player.setXRot(flies ? -20 : 0); });
        ctx.waitTicks(20);
        Vec3 before = on(s -> player(s).position());
        ctx.getInput().holdKey(o -> o.keyUp);
        ctx.waitTicks(40);
        ctx.getInput().releaseKey(o -> o.keyUp);
        Vec3 d = on(s -> player(s).position()).subtract(before);
        check(d.z > 1 && (!flies || d.y > 1), String.format(Locale.ROOT, "%s: steered by %.1f %.1f %.1f", id, d.x, d.y, d.z));
        ctx.runOnClient(mc -> mc.options.setCameraType(CameraType.FIRST_PERSON));
        run(s -> player(s).stopRiding());
        cmd("gamemode creative @a");
    }
}
