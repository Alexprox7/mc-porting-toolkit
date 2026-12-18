# NeoForge / Forge → Fabric

Fonte: porting di Rustic Engineer (NeoForge 1.21.1 → Fabric 1.21.4, `rustic-engineer-1.21.4\PORTING_PLAN.md`),
verificato con `javap` sul jar 1.21.4 e con 39 client gametest. Le colonne Fabric valgono per 1.21.4.

## Equivalenze

| Area | NeoForge | Fabric |
| --- | --- | --- |
| Registrazioni | `DeferredRegister` | `Registry.register` + `setId(...)` sulle Properties (1.21.2+) |
| Eventi blocchi/entità | `LeftClickBlock`, `RightClickBlock`, `EntityInteract`, `RightClickItem` | `AttackBlockCallback`, `UseBlockCallback`, `UseEntityCallback`, `UseItemCallback` |
| Tick | `PlayerTick`, `EntityTick` | `ServerTickEvents` / tick dell'entità |
| Danni e morte | `LivingIncomingDamage`, `LivingDeath` | `ServerLivingEntityEvents.ALLOW_DAMAGE`, `AFTER_DEATH` |
| Disconnessione | `PlayerLoggedOut` | `ServerPlayConnectionEvents.DISCONNECT` |
| HUD | `RenderGuiEvent.Pre` | `HudRenderCallback` |
| Rete | payload NeoForge `playBidirectional` | `PayloadTypeRegistry` + `ServerPlayNetworking` / `ClientPlayNetworking` (stessi `CustomPacketPayload` vanilla) |
| Menu con dati | `IMenuTypeExtension` + `FriendlyByteBuf` | `ExtendedScreenHandlerType` con `StreamCodec` |
| Inventari | capability `ItemHandler.ENTITY`, `ItemStackHandler`, `CombinedInvWrapper` | `SimpleContainer` + salvataggio NBT con **la stessa chiave** (mondi esistenti) |
| Dati persistenti | `getPersistentData()` | entità: campi propri in NBT con le stesse chiavi; giocatore: Data Attachment API (persistente) |
| Loot | `neoforge:add_table` (global loot modifier) | `LootTableEvents.MODIFY` |
| Lavori differiti | `queueServerWork` | coda su `ServerTickEvents.END_SERVER_TICK` |
| Hook senza evento Fabric (es. `onEntitySwing`) | metodo NeoForge | mixin sul metodo vanilla (`LivingEntity.swing`) |
| Fluidi | `canDrownInFluidType`, attributo `SWIM_SPEED` | `canBreatheUnderwater()`, `isPushedByFluid()`; `SWIM_SPEED` non esiste |
| Rendering armatura | `IClientItemExtensions`, `getArmorTexture` | `ArmorRenderer` di Fabric API; con GeckoLib `GeoRenderProvider` |
| GeckoLib | GeckoLib NeoForge | GeckoLib Fabric 4.8.5: stessa API (verificato con `javap`) |
| Config | ModConfigSpec | Forge Config API Port (già nel modpack) oppure Cloth Config / YACL |

## Trappole

- **Tasti**: NeoForge permette più `KeyMapping` sullo stesso tasto; in Fabric `KeyMapping.MAP` è
  `Map<Key, KeyMapping>`, **un solo mapping per tasto**. Registrare W/A/S/D/Space duplicati ruba il movimento.
  Soluzione usata: leggere `options.keyUp/keyDown/keyLeft/keyRight/keyJump` lato client e inviare i cambi di stato.
- **Ordine degli handler**: gli eventi NeoForge hanno priorità; i callback Fabric girano in ordine di registrazione
  e possono interrompere la catena (`ActionResult`). Controlla che il comportamento resti uguale.
- Il codice MCreator spesso usa `getPersistentData()` e procedure statiche: mantieni le chiavi NBT originali per
  non rompere i mondi.
- Decompilati con bug dell'originale: in Rustic Engineer ne sono stati trovati 13 (O1–O13), corretti solo dopo
  l'approvazione dell'utente. Segnalali in `KNOWN_ISSUES.md`, non correggerli in silenzio.
- **Campi resi pubblici da NeoForge**: il suo access transformer apre campi che in vanilla sono protetti, per
  esempio `Mob.goalSelector`/`targetSelector` (`protected final` anche in 1.21.4, javap). Il codice NeoForge che li
  usa da fuori la classe non compila in Fabric: aggiungi metodi nella sottoclasse o righe nell'access widener
  (Rats, 12/2026).

## Strumenti esistenti

- [Porting Lib](https://www.curseforge.com/projects/696251): funzioni Forge riscritte per Fabric, utile se il port
  ne usa molte.
- Forgified Fabric API / Sinytra Connector e Kilt fanno girare le mod di un loader sull'altro: alternativa al
  porting, non usata finora (non sono nel modpack).

## Aggiunte dalla chat di Rustic Engineer (16/12/2026)

- `EntityAttributeCreationEvent` → `FabricDefaultAttributeRegistry`.
- `RenderGuiEvent.Pre` → `HudRenderCallback`: disegna **dopo** l'HUD vanilla, non prima.
- `EntityRenderers.register` è privato → `EntityRendererRegistry.register`.
- Sostituzioni 1:1 (registri, callback di interazione, danno/morte/disconnessione, menu, payload, attachment,
  loot, renderer, GeckoLib): meccaniche, candidate per un comando futuro di `mcport`. Da riscrivere a mano:
  capability inventario, KeyMapping duplicati, `IClientItemExtensions`, `onEntitySwing`, `queueServerWork`,
  procedure MCreator eseguite su entrambi i lati.
