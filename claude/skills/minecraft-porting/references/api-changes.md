# Cambi API di Minecraft tra versioni (nomi Mojang)

Per un **backport** leggi le tabelle al contrario (colonna "dopo" → "prima"). Ogni sezione dice da dove viene e
quanto è affidabile. Aggiungi in fondo le scoperte nuove, con la fonte.

Rinomine di massa (classi spostate, metodi rinominati) tra 1.21.x si ricavano in automatico dai mapping tiny in
cache: stesso nome intermediary = stesso elemento (`mcport.py renames`). Esempio 1.21.4→1.21.11:
679 classi e 550 metodi/campi rinominati.

## 1.21.1 → 1.21.4

Fonte: porting VS2 + Eureka (centinaia di errori reali), confermato da Rustic Engineer. Verificato in gioco.

| Area | Prima (1.21.1) | Dopo (1.21.4) |
| --- | --- | --- |
| Registri | `new Block(props)` / `new Item(props)` | `Properties` devono avere l'id **prima** della costruzione: `.setId(ResourceKey)`; altrimenti crash "Block id not set". Anche `EntityType.Builder.build(ResourceKey)` |
| Block entity | `BlockEntityType.Builder.of(...).build(null)` | costruttore `BlockEntityType(factory, Set<Block>)` (access widener) |
| Blocchi | `neighborChanged(state, level, pos, block, fromPos, moving)` | `neighborChanged(state, level, pos, block, Orientation?, boolean)` |
| Entità | `EntityType.create(level)`, `kill()`, `hurt(src, amt)` | `create(level, EntitySpawnReason)`, `kill(ServerLevel)`, `hurtServer(ServerLevel, src, amt)`. **Trappola:** nei mapping il vecchio `hurt` risulta rinominato in `hurtClient(src)`, che è un'altra cosa |
| Spawn | `MobSpawnType` | `EntitySpawnReason` |
| Teleport | flag `RelativeMovement` | `Relative` + `PositionMoveRotation` |
| Direzioni | `Direction.getNormal()`, `getNearest` | `getUnitVec3i()`, `getApproximateNearest` |
| Altezze | `minBuildHeight` / `maxBuildHeight`, `getMinSection` / `getMaxSection` | `minY` / `maxY`, `getMinSectionY` / `getMaxSectionY`. **Trappola:** `getMaxY`/`getMaxSectionY` sono *incluse*, i vecchi valori erano *esclusi*: vecchio = nuovo + 1 (VS2 l'ha corretto in 6 punti) |
| Rendering entità | `EntityRenderer.render(entity, …)` | **render state**: `extractRenderState`, `EntityRenderState` |
| Rendering mondo | meteo in `LevelRenderer` | `WeatherEffectRenderer`; `ShapeRenderer.renderShape(..., int color)`; `renderLevel(GraphicsResourceAllocator, DeltaTracker, boolean, Camera, GameRenderer, Matrix4f, Matrix4f)`; `collectVisibleEntities` |
| Server/rete | | `MinecraftServer.tickConnection()`, `ServerGamePacketListenerImpl.shouldCheckPlayerMovement`, `ClientPacketListener.setValuesFromPositionPacket` statico, `ServerExplosion`, `SerializableChunkData` |
| Mondo | | `Raid.findRandomSpawnPos(int)`, `Biome.warmEnoughToRain(pos, seaLevel)`, `NaturalSpawner.spawnForChunk(..., List<MobCategory>)`, `ClientLevel(..., int seaLevel)` |
| Dati | `SimpleJsonResourceReloadListener` con Gson | basato su codec; profiler rimossi da `reload()` |
| Item | solo `models/item/*.json` | **obbligatorio** anche `assets/<ns>/items/<id>.json` (definizione modello) |
| Item | `getCraftingRemainingItem()` | `getCraftingRemainder(): ItemStack` |
| Crafting | `StackedContents` | `StackedItemContents` |
| Carburante (Fabric) | `FuelRegistry` | `FuelValues` (`Level.fuelValues()`, `MinecraftServer.fuelValues()`) |
| Strumenti | `Tier`, `PickaxeItem(tier, props)` | `ToolMaterial` record (1.21.2+) |
| Armature | `ArmorMaterial` registrato, `Layer` | `ArmorMaterial` record + `EquipmentAsset` + `assets/*/equipment/*.json` |
| Planata | `startFallFlying()` | serve anche `canGlide()` (componente `GLIDER`), altrimenti si interrompe al tick dopo |
| Ricette (JSON) | `{"item": "x"}` / `{"tag": "y"}` | stringhe: `"x"` / `"#y"` |
| Tag | `#minecraft:tall_flowers` | **rimosso** (confluito in `flowers`): un tag che lo cita viene scartato per intero |
| Sodium 0.6.13 | | `FogParameters` in `RenderSectionManager.createTerrainRenderList` e `SodiumWorldRenderer.setupTerrain`; `isEntityVisible(EntityRenderer, Entity)` |

## 1.21.8 → 1.21.11

Fonte: copie di PowerKeys (`powerkeys\common-1.21.8` → `common-1.21.11`). Compilate nel progetto PowerKeys, non
verificate in gioco da questa skill.

| Prima | Dopo |
| --- | --- |
| `net.minecraft.resources.ResourceLocation` | `net.minecraft.resources.Identifier` (stessi metodi: `fromNamespaceAndPath`, `tryParse`) |
| `ResourceKey.location()` | `ResourceKey.identifier()` |
| campo `level.isClientSide` | metodo `level.isClientSide()` |
| `stack.hurtAndBreak(1, entity, LivingEntity.getSlotForHand(hand))` | `stack.hurtAndBreak(1, entity, hand)` |
| `startRiding(vehicle, force)` | `startRiding(vehicle, force, true)` |
| `player.hasPermissions(2)` | `player.permissions().hasPermission(Permissions.COMMANDS_GAMEMASTER)` (`net.minecraft.server.permissions`) |
| `entity.animal.WaterAnimal` | `entity.animal.fish.WaterAnimal` |
| `entity.projectile.Snowball` | `entity.projectile.throwableitemprojectile.Snowball` |
| `entity.projectile.AbstractArrow` | `entity.projectile.arrow.AbstractArrow` |
| `entity.projectile.AbstractHurtingProjectile` | `entity.projectile.hurtingprojectile.AbstractHurtingProjectile` |
| `projectile.windcharge.WindCharge` | `projectile.hurtingprojectile.windcharge.WindCharge` |
| categoria tasti `String "key.categories.x"` | `KeyMapping.Category.register(Identifier)` + chiave lang `key.category.<ns>.<path>` |
| campo `hasImpulse` | rimosso dall'uso in PowerKeys (verificare caso per caso) |

## 1.21.11 → 26.1.2

Fonte: PowerKeys. Primo Minecraft non offuscato; Java 25 (`"compatibilityLevel": "JAVA_25"` nei mixin), Loom senza
rimappatura, niente Yarn.

| Prima | Dopo |
| --- | --- |
| `entity.getTags()` | `entity.entityTags()` |
| `mob.getType().is(tag)` | `mob.is(tag)` |
| `entityType.is(tag)` | `entityType.builtInRegistryHolder().is(tag)` |
| `player.displayClientMessage(c, true)` | `player.sendOverlayMessage(c)` |
| campo `level.random` | `level.getRandom()` |
| `level.setDayTime(t)` su ogni livello | `server.overworld().dimensionType().defaultClock().ifPresent(c -> server.clockManager().moveToTimeMarker(c, ClockTimeMarkers.DAY))` (logica nuova, non rinomina) |
| `serverLevel.setWeatherParameters(...)` | `server.setWeatherParameters(...)` |
| `GuiGraphics` | `GuiGraphicsExtractor` |
| `Screen.render(g, …)` | `Screen.extractRenderState(g, …)` |
| `g.drawCenteredString(...)` | `g.centeredText(...)` |

## 26.1.2 → 26.2

Fonte: PowerKeys.

| Prima | Dopo |
| --- | --- |
| costanti `EntityType.IRON_GOLEM` ecc. | `net.minecraft.world.entity.EntityTypes.IRON_GOLEM` |
| `entity.knockback(strength, x, z)` | `knockback(strength, x, z, DamageSource, float)` |
| `Minecraft.getInstance().setScreen(s)` | `Minecraft.getInstance().gui.setScreen(s)` |

## Cambi grandi noti, senza tabella dettagliata

- **1.20.5**: data component al posto di gran parte dell'NBT degli item.
- **1.21.2–1.21.4**: render state delle entità, definizioni item, `setId` (sopra).
- **1.21.5**: backend di rendering riscritto (GpuDevice / RenderPipeline).
- **1.21.6**: rendering della GUI riscritto.
- **26.1**: niente offuscamento, Java 25, Yarn abbandonato.

Questi punti vengono da conoscenza generale: prima di usarli in un piano, verifica sulle guide di porting
([Fabric](https://docs.fabricmc.net/develop/porting/), NeoForge) o con `javap`.

## Trappole confermate dalle chat di porting (16/12/2026)

Casi che compilano (o quasi) ma cambiano comportamento, riferiti dalle sessioni VS2/Eureka e Rustic Engineer.

| Area | Trappola | Fonte |
| --- | --- | --- |
| Altezze | `getMaxY`/`getMaxSectionY` incluse, i vecchi `getMaxBuildHeight`/`getMaxSection` esclusi: vecchio = nuovo + 1 **nei calcoli della mod**; ma i metodi vanilla cambiati insieme vogliono il nuovo valore così com'è (1.21.4 `RandomPos.moveUpOutOfSolid` ora confronta con `<=`: passare `getMaxY()`) | VS2 (`MixinAirAndWaterRandomPos`), javap 1.21.4 |
| Danno | vecchio `hurt` ≠ `hurtClient`: lato server usare `hurtServer(ServerLevel, src, amt)` | VS2, RE |
| `Entity.kill` | ora `kill(ServerLevel)`, solo server | Eureka `ShipHelmBlockEntity.kt` |
| Residuo craft | `getCraftingRemainder()` restituisce `ItemStack` (EMPTY se nessuno): controllare `isEmpty()` e copiare | Eureka `EngineBlockEntity.kt` |
| Meteo | `Biome.warmEnoughToRain(pos, seaLevel)`: la soglia dipende dal livello del mare | VS2 `MixinBiome.java` |
| Mixin | logica spostata: `shouldCheckPlayerMovement`, `ClientPacketListener.setValuesFromPositionPacket`, `WeatherEffectRenderer`, `extractRenderState`; lambda `Raid.findRandomSpawnPos` | VS2 |
| Tasti | `KeyMapping.MAP` è `Map<Key,KeyMapping>`: un solo mapping per tasto; copiare W/A/S/D da NeoForge ruba i tasti di movimento. Usare `ServerPlayer.getLastClientInput()` | RE `MachineEntity.java` |
| Planata | da 1.21.2 serve `canGlide()` (componente GLIDER) e `updateFallFlying` la annulla ogni tick; su Fabric `EntityElytraEvents.CUSTOM`. Non dare GLIDER al pettorale | RE `GameLogic.java` |
| Modelli | `HumanoidModel` 1.21.4: `hat` è figlio di `head`, non fratello: i vecchi `LayerDefinition` crashano in `getChild` | RE `GogglesArmorRenderer.java` |
| Modelli item | il parent `builtin/entity` non esiste più: serve `items/<id>.json` con `type: minecraft:special` (o geckolib) | RE `prepare_resources.py` |
| Override | `Animal.mobInteract` ora `public`: un override `protected` non compila | RE |
| Veicoli | `Mob.getControllingPassenger` null per un player su un Mob: se un'altra mod lo forza (PowerKeys) il controllo passa al client e il veicolo si blocca | RE, tag `powerkeys:native_mounts` |
| Danni/attributi | NeoForge `POISON_DAMAGE` → vanilla `MAGIC` (immunità diverse); `SWIM_SPEED` senza equivalente | RE |
| `isSecondaryUseActive` | = `isShiftKeyDown()` salvo casi creativa/spettatore | RE |

## 1.21.1 → 1.21.4 — aggiunte dal porting di Mowzie's Mobs (Porting Lib, 16/12/2026)

Fonte: `javap` sul jar 1.21.4 durante il porting di Porting Lib 3.1.0. Compilato, non ancora verificato in gioco.

| Prima (1.21.1) | Dopo (1.21.4) |
| --- | --- |
| `Level(..., Supplier<ProfilerFiller>, boolean, boolean, long, int)` | senza `Supplier<ProfilerFiller>` (anche nei mixin che estendono `Level`) |
| `EntityRenderer<T>` | `EntityRenderer<T, S extends EntityRenderState>`; mappe di `EntityRenderDispatcher` con `<?, ?>` |
| `Registry.get(ResourceLocation)` → elemento | `get` → `Optional<Holder.Reference>`; per l'elemento usare `getValue(...)` |
| `Shearable.shear(SoundSource)` | `shear(ServerLevel, SoundSource, ItemStack)` |
| `Entity.spawnAtLocation(ItemStack, float)` | `spawnAtLocation(ServerLevel, ItemStack, float)` |
| `InteractionResult.sidedSuccess(isClient)` | `isClient ? SUCCESS : SUCCESS_SERVER` |
| `BlockableEventLoop.tell(r)` | `schedule(r)` |
| `SpawnEggItem(type, bg, fg, props)`, `getType(stack)`, colori via `ItemColors` | `SpawnEggItem(type, props)`, `getType(HolderLookup.Provider, stack)`; tinte in `items/<uovo>.json` |
| `EffectsInInventory<?>` | non generico |
| `AbstractContainerWidget` | estende `AbstractScrollArea`: implementare `contentHeight()` e `scrollRate()` |
| `FlowingFluid.canConvertToSource(Level)`, `getNewLiquid(Level, …)` | `(ServerLevel)` |
| armatura d'oro per i piglin: `ArmorItem.getMaterial() == GOLD` | tag `ItemTags.PIGLIN_SAFE_ARMOR` (`PiglinAi.isWearingSafeArmor`) |
| `Block.wasExploded(Level, …)` | `wasExploded(ServerLevel, …)` |
| `LevelRenderer.renderLineBox` | `ShapeRenderer.renderLineBox` |
| `Minecraft.getTimer()` | `getDeltaTracker()` |
| `ChorusFruitItem`, `Tiers` | rimossi (componente di consumo `TeleportRandomly`; record `ToolMaterial`) |

### 1.21.1 → 1.21.4 — codice di Mowzie's Mobs (fase 3, 16/12/2026; fonte: javap sul jar 1.21.4 con nomi Mojang)

| Vecchio (1.21.1) | Nuovo (1.21.4) | Note |
| --- | --- | --- |
| `Entity.hurt(src, amt)` → boolean, sovrascrivibile | `hurt` è `final void`; `hurtOrSimulate` restituisce boolean; override in `hurtServer(ServerLevel, src, amt)` | `Entity.hurtServer` è astratto: le entità non viventi devono implementarlo (`return false`) |
| `Entity.makeBoundingBox()` | `final`; sovrascrivere `makeBoundingBox(Vec3 pos)` | usare `pos` al posto di `getX()`/`position()` |
| `Mob.getDefaultLootTable()` | rimosso; `Mob.getLootTable()` è `final` | per tabelle dinamiche: mixin su `LivingEntity.getLootTable` (Mob ci ricade se non c'è tabella da NBT) |
| `BuiltInLootTables.EMPTY` | rimosso | `Optional.empty()` / null |
| `Entity.noCulling` | rimosso | `EntityRenderer#affectedByCulling(T)` |
| `Entity.getBoundingBoxForCulling()` | `EntityRenderer#getBoundingBoxForCulling(T)` | |
| `Level.getNearestEntity(Class, TargetingConditions, …)` | rimosso | `getEntitiesOfClass` + `TargetingConditions.test(ServerLevel, a, b)` |
| predicato di `NearestAttackableTargetGoal` / `TargetingConditions.selector` | `TargetingConditions.Selector (entity, ServerLevel)` | lambda a due parametri |
| `new ClientboundTeleportEntityPacket(entity)` | `ClientboundEntityPositionSyncPacket.of(entity)` | stessa interpolazione lato client |
| `Player.disableShield()` | `disableShield(ItemStack)` | passare `getUseItem()` |
| `spawnAtLocation(stack, y)` | `spawnAtLocation(ServerLevel, stack, y)` | |
| `Mob.customServerAiStep()` | `customServerAiStep(ServerLevel)` | |
| `MobEffect.applyEffectTick(entity, amp)` | `applyEffectTick(ServerLevel, entity, amp)` | |
| `MobSpawnType` | `EntitySpawnReason` | costanti con lo stesso nome |
| `Direction.getNormal()` | `getUnitVec3i()` | |
| `LootContext.getParamOrNull` | `getOptionalParameter` | |
| `Registry.get(ResourceLocation)` → valore | restituisce `Optional<Reference>`; valore con `getValue(rl)` | |
| `ItemCooldowns.cooldowns` chiave `Item` | chiave `ResourceLocation` (gruppo, di norma l'id dell'oggetto) | `addCooldown(ResourceLocation, int)` |
| `FlyingPathNavigation.setCanPassDoors` | `getNodeEvaluator().setCanPassDoors` | |
| `LivingEntity.handleRelativeFrictionAndCalculateMovement` | ora `private` | access widener |
| `Block.neighborChanged(…, BlockPos fromPos, boolean)` | `(…, @Nullable Orientation, boolean)` | |
| `Block.updateShape(state, dir, nState, LevelAccessor, pos, nPos)` | `(state, LevelReader, ScheduledTickAccess, pos, dir, nPos, nState, RandomSource)` | |
| `ItemInteractionResult` | `InteractionResult` | `PASS_TO_DEFAULT_BLOCK_INTERACTION` → `TRY_WITH_EMPTY_HAND` |
| `DirectionProperty` | `EnumProperty<Direction>` | |
| `StructurePoolElement.getShuffledJigsawBlocks` → `List<StructureBlockInfo>` | `List<StructureTemplate.JigsawBlockInfo>` | `.info()` per i dati grezzi; `JigsawBlock.canAttach` prende `JigsawBlockInfo`; `JointType.byName` → `JointType.CODEC.byName` |
| `FuelRegistry.INSTANCE.add` | `FuelRegistryEvents.BUILD.register((builder, ctx) -> builder.add(…))` | Fabric API |
| `EntityType.Builder.build()` / `FabricEntityTypeBuilder.build()` | `build(ResourceKey<EntityType<?>>)` | serve la chiave di registro |
| `ArmorMaterial` registrato (`Registries.ARMOR_MATERIAL`, `Layer`) | record non registrato `(durability, Map<ArmorType,Integer>, enchant, sound, toughness, knockback, TagKey<Item> repair, ResourceKey<EquipmentAsset>)` | `ArmorItem.Type` → `ArmorType`; nessun `getDefense` da modificare via mixin |
| `Tiers` | `ToolMaterial` | `DiggerItem/AxeItem.createAttributes` rimossi: costruire `ItemAttributeModifiers` con `Item.BASE_ATTACK_DAMAGE_ID`/`BASE_ATTACK_SPEED_ID` |
| `EntityModel<T extends Entity>` con `renderToBuffer` astratto | `EntityModel<S extends EntityRenderState>`, root `ModelPart`, `Model#renderToBuffer` **final** | modelli che disegnano parti proprie: mixin su `Model.renderToBuffer`; `attackTime/riding/young/copyPropertiesTo` rimossi |
| `RenderLayer.render(…, T entity, limbSwing, …)` | `render(…, S state, yRot, xRot)` | entità non più disponibile: salvarla nello stato |
| `LivingEntityRenderer.getFlipDegrees(T)` | `getFlipDegrees()` | |
| `Minecraft.getTimer()` | `getDeltaTracker()` | attenzione a metodi omonimi della mod |
| `FastColor.ARGB32.*` | `ARGB.*` | |
| GeckoLib 4.8.x (1.21.1) → 4.8.5 (1.21.4) | `getModelResource/getTextureResource(T, @Nullable GeoRenderer<T>)`; `util.Color` → `object.Color`; layer `render/preRender/renderForBone` con `int renderColor` finale; `getDefaultBakedModel(T, GeoRenderer)`; `GeoEntityRenderer.render(EntityRenderState, …)` con entità in `this.animatable`/`this.partialTick`; `GeoEntityRenderState` (duck) porta entità e partial tick su ogni stato; oggetti via special model renderer `geckolib:geckolib` | |

### 1.21.1 → 1.21.4 — oggetti, armature, modelli (Mowzie's Mobs, fase 3 conclusa 16/12/2026; fonte: javap sul jar 1.21.4)

| 1.21.1 | 1.21.4 | Note |
| --- | --- | --- |
| `Item.use` → `InteractionResultHolder<ItemStack>` | `InteractionResult` | `releaseUsing` ora restituisce `boolean` |
| `Item#isValidRepairItem`, `Item#isEnchantable` | `ItemStack.isValidRepairItem` (componente `REPAIRABLE`), componente `ENCHANTABLE` | riparazione dinamica: inject HEAD su `ItemStack.isValidRepairItem` |
| `ArmorMaterial` registrato (`Holder`) con `layers()` | record `ArmorMaterial(durability, defense, enchant, sound, toughness, kb, TagKey repair, ResourceKey<EquipmentAsset>)` | `createAttributes(ArmorType)` privato (AW); `ArmorItem.Type` → `ArmorType` |
| `Tier` | record `ToolMaterial` | `createToolAttributes(float,float)` privato (AW) |
| `Item.Properties` / `Block.Properties` senza id | `.setId(ResourceKey)` obbligatorio | `BlockItem`: `useBlockDescriptionPrefix()` |
| `FoodProperties.effect(...)` | `Consumable` (`Consumables.defaultFood().onConsume(new ApplyStatusEffectsConsumeEffect(...))`) | `Properties.food(food, consumable)` |
| `BlockEntityType.Builder` | `FabricBlockEntityTypeBuilder.create(...).build()` | |
| `GuiGraphics.blit(rl, x, y, u, v, w, h)` | `blit(RenderType::guiTextured, rl, x, y, u, v, w, h, texW, texH)` | `RenderSystem.setShader(CoreShaders.POSITION_TEX)` |
| `ParticleRenderType` interfaccia | record `(String, RenderType)` | il ParticleEngine disegna solo `RENDER_ORDER`: serve un mixin per i tipi propri |
| `TextureManager.bindForSetup` | rimosso | le texture le lega il RenderType |
| `ItemProperties.register`, `overrides` nei modelli, colori uova in codice | `assets/<ns>/items/<id>.json` (`condition using_item`, `range_dispatch cooldown`, `select display_context`, tinte `constant`) | ogni oggetto deve avere il suo file; `builtin/entity` non esiste più → `minecraft:special` |
| `ModelEvent.ModifyBakingResult` per modelli dipendenti dalla prospettiva | `select` su `minecraft:display_context` nel file `items/` | i modelli citati lì si caricano da soli |
| `HumanoidArmorLayer` `getArmorModel/renderTrim/renderGlint`, texture per materiale | `EquipmentLayerRenderer.renderLayers(LayerType, assetId, model, stack, ps, buf, light)` | trim: `EquipmentLayerRenderer$TrimSpriteKey` (AW) |
| `PlayerModel` con cappello/maniche/giacca fratelli delle parti | figli di testa/braccia/corpo/gambe; `ear` rimosso (layer `Deadmau5EarsLayer`) | campi `final`: sostituire parti nell'albero del root prima del costruttore |
| `PlayerRenderer.renderRightHand(ps, buf, light, player)` | `(ps, buf, light, ResourceLocation skin, boolean sleeve)` | `getArmPose` rimosso: pose in `PlayerRenderState` |
| `EntityRendererProvider.Context(dispatcher, itemRenderer, blockRenderer, itemInHand, rm, models, font)` | `(dispatcher, ItemModelResolver, MapRenderer, BlockRenderDispatcher, rm, models, EquipmentAssetManager, font)` | `equipmentAssets` del dispatcher privato (AW) |
| `ItemInHandRenderer(mc, dispatcher, itemRenderer)` | `(mc, dispatcher, itemRenderer, ItemModelResolver)` | |
| `ArrowRenderer<T>` + `getTextureLocation(T)` | `ArrowRenderer<T, ArrowRenderState>` + `createRenderState()` + `getTextureLocation(ArrowRenderState)` | |
| `getShadowRadius(T)` | `getShadowRadius(S state)` | |
| `Mob#getDefaultLootTable` (override) | `Mob#getLootTable` final → ricade su `Entity#getLootTable` via super | mixin su `Entity`, non su `LivingEntity` (che non lo dichiara) |
| Porting Lib `ArmorRendererRegistry` | Fabric API `ArmorRenderer.register(renderer, items)` con `render(ps, buf, stack, HumanoidRenderState, slot, light, contextModel)` | |
| GeckoLib 4.8.x `GeoItemRenderer.renderByItem` | `render(GeckolibSpecialRenderer.RenderData, ctx, ps, buf, light, overlay, glint)` | serve `{"type":"minecraft:special","model":{"type":"geckolib:geckolib"}}` nel file `items/` |
| GeckoLib `updateAnimatedTextureFrame`, `AnimatableTexture.setAndUpdate` | rimossi (texture animate automatiche) | `defaultRender` senza il parametro `yaw` |
| Ricette `{"item": "x"}` / `{"tag": "t"}` | `"x"` / `"#t"` (dalla 1.21.2) | vale per `ingredients`, `ingredient`, `key` |


### 1.21.1 → 1.21.4 — runtime (Mowzie's Mobs, fase 4, 16/12/2026; fonte: audit mixin + Fabric Client GameTest + javap)

| 1.21.1 | 1.21.4 | Note |
| --- | --- | --- |
| `Minecraft.timer` | `Minecraft.deltaTracker` (`DeltaTracker.Timer`) | un `@Shadow` mancante è fatale anche con `-Dmixin.ignoreRequired=true` |
| `GameRenderer.loadEffect(rl)`; `getFov` → `double` | `setPostEffect(rl)` (privato); `getFov` → `float` | `@ModifyReturnValue` con tipo sbagliato = errore di firma a runtime |
| `RenderTarget.resize(w, h, clearError)` | `resize(w, h)` | |
| `AbstractMinecart.getMaxSpeed()` | `getMaxSpeed(ServerLevel)` | |
| `Level/ServerLevel.updateNeighborsAtExceptFromFacing(pos, block, dir)` | `+ Orientation` | |
| `AbstractTexture` campi `blur`/`mipmap` | `defaultBlur` + `setFilter(TriState/boolean, boolean)` | |
| `ParticleRenderType` interfaccia | record con `RenderType`; `CUSTOM`/`NO_RENDER` hanno `RenderType` **null** | un mixin che aggiunge ogni tipo nuovo a `RENDER_ORDER` deve saltarli (crash in `renderParticleType`) |
| Modelli Blockbench senza `particle` | in 1.21.4 l'avviso "Missing texture references ... particle" | `BreakingItemParticle` usa la texture particle del modello dell'oggetto |
| NeoForge: `Holder.Reference` con `equals`/`hashCode` per chiave (patch) | Fabric/vanilla: identità | codice NeoForge che fa `hasEffect(DEFERRED_HOLDER)` fallisce sul client e con `/effect`: replicare la patch con un mixin |
| Porting Lib: mixin annidati (`Classe$Interno`) | vanno elencati uno per uno nella config | un trim che riscrive le config li perde senza errori |
| MixinExtras `@Slice(from = CONSTANT)` su `@ModifyVariable(at = LOAD)` | non rispettata in pratica | il gancio scatta anche prima: rendere il handler tollerante |

Controlli statici utili prima dell'audit (in `mowzies-mobs-1.21.4/tools/`): `check_shadows.py` (membri `@Shadow`/
`@Accessor`/`@Invoker` e numero di parametri contro `javap`), `check_locals.py` (`@Local` contro la
LocalVariableTable). Il `mixincheck.py` del toolkit non vede questi due casi.

Scoperti a runtime nel port di Mowzie's Mobs (17/12, copia del modpack):

| Cosa | Effetto | Soluzione |
| --- | --- | --- |
| GeckoLib 4.8 (1.21.4) `GeoEntityRenderer.doPostRenderCleanup` mette `animatable = null` dopo ogni disegno | un renderer che chiama `super.render` più volte nello stesso frame (es. pilastri ripetuti) va in NPE in `getRenderColor` | rimettere `this.animatable = entity` prima di ogni `super.render` |
| Porting Lib `removeAllEffects` scorre `activeEffects` mentre gli ascoltatori di `onEffectRemoved` tolgono effetti | `ConcurrentModificationException` ("errore imprevisto" su `/effect clear`, latte) | iterare su una copia |

### 1.21.1 → 1.21.4 — Icy's Better Horses (17/12/2026; fonte: compilazione, mixincheck + javap, gametest nel modpack)

| 1.21.1 | 1.21.4 | Note |
| --- | --- | --- |
| `GuiGraphics.setColor(r, g, b, a)` | rimosso | flush del batch (`gfx.flush()`), poi `RenderSystem.setShaderColor` |
| `GuiGraphics.blitSprite(rl, x, y, w, h)` | `blitSprite(RenderType::guiTextured, rl, x, y, w, h)` | |
| `RenderSystem.setShader(GameRenderer::getPositionColorShader)` | `setShader(CoreShaders.POSITION_COLOR)` | |
| render di entità dentro una GUI con `bufferSource()` | `gfx.drawSpecial(buffers -> ...)` | |
| `KeyboardInput.tick(boolean, float)` + campi `up/down/left/right` | `tick()`; input nel record `keyPresses` (`Input`) | per cambiare i tasti: riassegnare `keyPresses = new Input(...)` |
| `Mob.doHurtTarget(Entity)`, `Player.actuallyHurt(DamageSource, float)` | `+ ServerLevel` come primo parametro | i mixin compilano lo stesso: li trova solo mixincheck |
| `AnimalArmorItem.isEnchantable` / `getEnchantmentValue` | componente `ENCHANTABLE` | `DefaultItemComponentEvents.MODIFY` della Fabric API |
| attributo `generic.oxygen_bonus` (anche nei JSON degli incantesimi) | `oxygen_bonus` | |
| Modonomicon 1.21.1 `theme.json` nel libro | Modonomicon 1.21.4 (1.116.x) non lo conosce ("unknown content theme") | toglierlo; il jar dichiara versione "unspecified" (dipendenza `*`); in dev servono fiber e commonmark estratti dal jar (`localRuntime`) |
| Modonomicon: modello del libro via mixin su `BookModelManager` | risolto da `assets/<mod>/items/<libro>.json` | il mixin va tolto |

Conversione di entità vanilla in entità della mod (Icy: cavalli → razze): copiare l'NBT intero conserva UUID,
statistiche, padrone e inventario; escludere dal re-roll delle statistiche le entità marcate da altre mod (tag
`pk_special_mount` di PowerKeys), altrimenti vengono riportate nei limiti della razza.

### 1.21.1 → 1.21.4 — Rats (Unofficial Port) (17/12/2026; fonte: compilazione, javap sul jar 1.21.4, selftest e scene dell'autore in dev)

| 1.21.1 | 1.21.4 | Note |
| --- | --- | --- |
| shader core registrato con `CoreShaderRegistrationCallback` | `new ShaderProgram(rl, VertexFormat, ShaderDefines.EMPTY)`, compilato al primo uso | JSON: `"vertex": "<ns>:core/x"`, niente `blend`/`attributes`; GLSL `#moj_import <minecraft:...>` |
| `TextureStateShard(rl, blur, mipmap)` | `TextureStateShard(rl, TriState, boolean)` | |
| post effect in `shaders/post/<n>.json` | `assets/<ns>/post_effect/<n>.json` (formato `program`/`inputs`/`output`, uniform in lista) | `setPostEffect` privato (AW); `currentPostEffect()`, `clearPostEffect()` |
| `RenderSystem.runAsFancy` | rimosso | |
| `FogRenderer.setupColor` + campi statici del colore | `computeFogColor(...)` restituisce `Vector4f` | mixin: `@Inject` RETURN e `setReturnValue(new Vector4f(r, g, b, orig.w()))` |
| `ItemProperties` / `ItemColors` | `RangeSelectItemModelProperties.ID_MAPPER`, `ConditionalItemModelProperties.ID_MAPPER`, `ItemTintSources.ID_MAPPER`, `SpecialModelRenderers.ID_MAPPER` (AW) | i `get(...)` ricevono una `LivingEntity`; ogni proprietà è un record con `MapCodec` |
| `BlockEntityWithoutLevelRenderer` | `SpecialModelRenderer.Unbaked.bake(EntityModelSet)`; `NoDataSpecialModelRenderer.render(ctx, pose, buf, light, overlay, foil)` | anche i **modelli di blocco** con parent `builtin/entity` vanno tolti (blocco magenta): resta solo la `particle` |
| `SignModel`, `renderSign` pubblico | `renderSign` protetto, `model.renderToBuffer`, `getSignMaterial(type)` | |
| `InventoryMenu.BLOCK_ATLAS` | `TextureAtlas.LOCATION_BLOCKS` | |
| `NativeImage.getPixelRGBA` / `getPixelsRGBA` | `getPixel` (ARGB) / `getPixelsABGR` | |
| `ItemModelShaper.getParticleIcon` | `ItemStackRenderState` + `getItemModelResolver().updateForTopItem(...)` + `state.pickParticleIcon(random)` | |
| texture rifiniture armatura `trims/models/armor/<p>` | `trims/entity/humanoid(_leggings)/<p>` | |
| `GuiGraphics.blit(tex, x, y, u, v, w, h)` | `blit(RenderType::guiTextured, tex, x, y, u, v, w, h, 256, 256)` | |
| `EntityRenderDispatcher.render(e, x, y, z, yaw, partial, ...)` | senza `yaw` | |
| `getToasts()` | `getToastManager()` | |
| client: `level.getRecipeManager()` | il client non ha più le ricette | JEI in singleplayer: `getSingleplayerServer().getRecipeManager().getRecipes()`; su server dedicato restano vuote |
| `LivingEntity.onEffectRemoved(MobEffectInstance)` | `onEffectsRemoved(Collection<MobEffectInstance>)` | |
| `TemptGoal` | serve l'attributo `Attributes.TEMPT_RANGE` nel mob | senza: `Can't find attribute minecraft:tempt_range` all'avvio dell'IA |
| biome `"carvers": {"air": [...]}` | `"carvers": [...]` (un solo holder set) | errore di caricamento dei registri |
| tag oggetti `minecraft:flowers` | non c'è più: `#c:flowers` | |
| `BlockState.getCloneItemStack(level, pos)` | `(level, pos, boolean includeData)` | |
| `Registry.getTagNames()`/`getTags()` a coppie | `getTags()` → stream di `HolderSet.Named` | |
| `ServerPlayer.teleportTo(level, x, y, z, yaw, pitch)` | `(level, x, y, z, Set<Relative>, yaw, pitch, boolean)` | |
| `EntityType.getDefaultLootTable()` | `Optional<ResourceKey<LootTable>>` | |
| `GameRules()` | `GameRules(FeatureFlagSet)` | |
| `TamableAnimal.isOwnedBy(player)` | cerca il padrone tra i giocatori del livello | con i FakePlayer dei test è falso: confrontare `getOwnerUUID()` |
| server di test vuoto | dalla 1.21.2 si mette in pausa | `pause-when-empty-seconds=0` in `server.properties` |

Trappole dei controlli statici viste qui (corrette nel testkit il 17/12/2026): `check_shadows` segnalava per errore gli
`@Invoker("<init>")` degli enum (javap nasconde i parametri sintetici); `mixincheck` non controllava il tipo di
ritorno, e un `CallbackInfoReturnable<Double>` su `getFov` (ora `float`) compila ma va in `ClassCastException` a
runtime. Ora lo segnala (`RETURN TYPE`); rileggere comunque a mano i `CallbackInfoReturnable` (vedi `mixins.md`).
Salto di un mob comandato da codice: chiamare `getJumpControl().jump()`, non `setJumping(true)` dentro `travel`,
perché il `JumpControl` rimette `jumping` a falso al tick dopo (riferito dalla chat di Rats, non verificato qui). Carry On 2.3 legge `#carryon:entity_blacklist` come tag normale in
`data/carryon/tags/entity_type/`.

## Da Forge 1.18.2 a Fabric 1.21.4 (Illagers+, 19/12/2026; verificato compilando e in gioco)

| Prima | 1.21.4 | Note |
| --- | --- | --- |
| `Entity.isAlliedTo(Entity)` da sovrascrivere | è final: sovrascrivere `considersEntityAsAlly` | |
| `Raid.RaiderType.create` (Forge) | mixin in coda a `Raid.spawnGroup` + `joinRaid(wave, raider, pos, false)` | evita l'enum, che altre mod estendono |
| `StructureFeature` + `PieceGenerator` | `Structure.findGenerationPoint` -> `GenerationStub(pos, builder -> ...)` | pezzi oltre 8 chunk dall'inizio non vengono generati |
| `TemplateStructurePiece` che si allaga (MC-140270) | `StructurePlaceSettings.setLiquidSettings(LiquidSettings.IGNORE_WATERLOGGING)` | |
| `RandomizableContainerBlockEntity.setLootTable(level, rand, pos, id)` | `RandomizableContainer.setBlockEntityLootTable(level, random, pos, ResourceKey<LootTable>)` | |
| `ProjectileUtil.getMobArrow(mob, ammo, f)` | quarto parametro arma, che non può essere vuota | `Invalid weapon firing an arrow` a runtime |
| `/summon` con NBT | non chiama `finalizeSpawn` | nei test il mob resta senza equipaggiamento: evocarlo senza NBT |

## Mod di draghi con motore di rendering proprio, NeoForge 1.21.1 -> Fabric 1.21.4 (20/12/2026; verificato in gioco, modpack compreso)

| Tema | Nota |
| --- | --- |
| Tasti condivisi nel modpack | Icy's Better Horses (annulla `KeyMapping.click/set`), Keybind Fix (dentro Wall Jump) e VS2 fanno scattare **tutte** le azioni dello stesso tasto: un tasto del mod apre anche schermate altrui e `clickCount` può salire di 2. Soluzione: mixin `priority = 500` su `click`/`set` (a HEAD gira prima chi ha priorità bassa) e contatore proprio in `consumeClick` |
| Salto di una cavalcatura mossa dal client | la velocità impostata anche dal server torna al client e dimezza il salto: sul server azzerarla |
| GameTest: mondo predefinito | non ha strutture: `findNearestMapStructure` non trova nulla. Usare `worldBuilder().setUseConsistentSettings(false)` e un villaggio come controllo |
| GameTest: comparse naturali | i generatori di una mod possono ignorare gli spettatori: `gamemode creative` e `tick sprint` |
| GameTest: `tp @e ~ ~ ~` dal server | `~` è relativo alla console (0, -60, 0), non al mob |
| `Services.isProduction()` | oggetti che compaiono solo in sviluppo non sono bug: contare gli oggetti anche nella copia di produzione |
| Parità | confrontare l'elenco dei file non-class del jar originale con quello del port, non solo le classi |

## Mod di illager, Forge 1.20.1 -> Fabric 1.21.4 (22/12/2026; verificato compilando e in gioco)

| Prima | 1.21.4 | Note |
| --- | --- | --- |
| `TamableAnimal.createMobAttributes()` | `Animal.createAnimalAttributes()`; per un `Animal` con attributi da `Monster` aggiungere `TEMPT_RANGE` | crash al primo tick dell'IA |
| `broadcastEntityEvent(this, id)` con id 21, 35, 63 | ids riservati in `ClientPacketListener` (guardiano, totem, sniffer): usare numeri liberi, es. 90 | `ClassCastException` sul client e disconnessione |
| Particella registrata senza `particles/<id>.json` | crash alla comparsa (`this.sprites is null`) | controllare che ogni id abbia il json |
| `broadcastBreakEvent` | `onEquippedItemBroken(Item, EquipmentSlot)` | |
| `dropExperience()`, `dropEquipment()`, `dropAllDeathLoot(src)`, `customServerAiStep()`, `applyRaidBuffs(int, boolean)` | primo parametro `ServerLevel` (`dropExperience(ServerLevel, @Nullable Entity)`) | |
| `getDimensions(Pose)` da sovrascrivere | `getDefaultDimensions(Pose)`, protected | |
| `checkInsideBlocks` / `tryCheckInsideBlocks` | `applyEffectsFromBlocks()` | |
| `performCrossbowAttack` con balestra propria | trova solo quella vanilla: `performShooting(level, this, hand, stack, 1.6F, inaccuracy, target)` | |
| `forge:step_height` | `Attributes.STEP_HEIGHT` | |
| `ParticleTypes.ENTITY_EFFECT` con rgb nella velocità | `ColorParticleOption.create(ENTITY_EFFECT, r, g, b)` | |
| Modello con genitore `builtin/entity` | il genitore non esiste più: toglierlo, `minecraft:special` nella definizione dell'oggetto e una texture `particle` | |
| Mob cavalcato con `noPhysics` (volanti alla Vex) | deve essere false mentre è cavalcato | il server rifiuta ogni movimento che entra in un blocco: la cavalcatura resta ferma |
| Spinta data dal server a un mob cavalcato da un giocatore | `setDeltaMovement`, poi `ClientboundSetEntityMotionPacket` al cavaliere | `hurtMarked = true` basta in sviluppo ma nel modpack arriva velocità zero: vedi più sotto |

## Mod di dinosauri con libreria, 1.21.1 -> Fabric 1.21.4 (22/12/2026; verificato in gioco, modpack compreso)

| Prima | 1.21.4 | Note |
| --- | --- | --- |
| Interfaccia della mod con un metodo che ha lo **stesso nome** di uno vanilla (`Pet.isOwnedBy` soddisfatto da `TamableAnimal`) | dare al metodo un nome proprio che delega | in sviluppo funziona, nel jar finale `AbstractMethodError`: il remapper rinomina solo il metodo vanilla. Cercarli **sempre** con `testkit/check_clash.sh` |
| Stato di resa `LivingEntityRenderState` per un'entita non vivente | usare un `EntityRenderState` | Accessories fa il cast dell'entita a `LivingEntity`: crash solo nel modpack |
| Override di `tickRidden` senza `super` | chiamare `super.tickRidden` | in vanilla e vuoto, ma PowerKeys guida i mob da li |
| `minecraft:generic.armor` e simili nei JSON (ricette, progressi) | `minecraft:armor` | l'intero file viene scartato |
| Sottoclasse di `BlockItem` registrata a mano | `properties.useBlockDescriptionPrefix()` | senza, il nome e `item.*` invece di `block.*` |
| `GameRenderer.getFov` | restituisce `float` | cambia il tipo dei `@ModifyReturnValue` |
| `LevelRenderer.renderLevel` | `(GraphicsResourceAllocator, DeltaTracker, boolean, Camera, GameRenderer, Matrix4f, Matrix4f)` | frame graph: particelle e traslucidi sono dentro lambda |
| `Camera.setup` | quattro `setRotation(FF)` (ramo dei nuovi vagoncini) | la vista invertita e l'ordinal 2 |
| `AbstractArrow.tick` | un solo `Vec3.horizontalDistance` | togliere l'ordinal |
| Tinta della lightmap con `NativeImage.setPixelRGBA` | calcolata da uno shader | |
| Logica di `Boat` | `AbstractBoat` | |
| `EntityRenderer.renderLeash` | statico, con `LeashState`; `extractRenderState` riempie `leashState` | |
| Riquadro per il culling | `EntityRenderer.getBoundingBoxForCulling` | |
| `GuiGraphics.renderTooltipInternal` | un parametro `ResourceLocation` in piu (stile del tooltip) | |

`mixincheck` non controlla ordinal, tipo di ritorno di `@ModifyReturnValue` ne tutti i descrittori: usare anche
`check_ordinals.py` e avviare in sviluppo con l'audit. GameTest: pavimento in bedrock, le mosse dei mob scavano.

Immersive Portals cambia dimensione con `entity.remove(CHANGED_DIMENSION)` e una copia con lo stesso UUID (vanilla usa
`setRemoved`): un override di `remove` che libera registri o contatori deve escludere `CHANGED_DIMENSION` (una mod spariva).

## Mod di strutture, 1.21.1 -> Fabric 1.21.4 (23/12/2026; mod di soli dati, verificato in gioco, modpack compreso)

| Prima | 1.21.4 | Note |
| --- | --- | --- |
| `minecraft:generic.*` nei `.nbt` delle strutture | senza `generic.` | il DataFixer li corregge, ma **non** nei mob dei trial spawner salvati da 1.21.1 (DataVersion 3955): i mob perdono vita, danno e armatura con un solo avviso "Ignoring unknown attribute". Script: `<porting>/tools/convert_data.py` |
| `minecraft:custom_model_data: n` nei JSON del bottino | `{"floats": [n]}` | nei `.nbt` lo fa il DataFixer; le chiavi dei caveau devono restare identiche a quelle del bottino |
| `StructureTemplate.StructureBlockInfo` nel generatore jigsaw | `JigsawBlockInfo` | |
| icona dei progressi con `"item"` | `"id"` | dalla 1.20.5: progresso scartato, e con lui i figli |
| `set_count` prima di `set_components` | `set_count` per ultimo | oltre 1 pozione il componente viene rifiutato (vale anche in 1.21.1) |

Test nel modpack: Breeze Spawn cambia il 10% dei Blaze in Breeze, quindi un `/summon blaze` puo dare un altro mob.

### 1.21.1 → 1.21.4 — Mod di interfaccia (24/12/2026; fonte: javap, gametest in sviluppo e nel modpack)

- `KeyMapping`, `ControlsScreen.addOptions` e i metodi GUI senza texture (`fill`, `drawString`, `renderTooltip`) non cambiano: una mod di sole
  schermate compila quasi intatta.
- `Screen.render` chiama già `renderBackground` in 1.21.1 e 1.21.4: chi la chiama anche a mano prima di `super.render` sfoca e copre ciò che
  ha disegnato. Rimedio: disegnare titolo e pannelli in un override di `renderBackground`.
- Jar fatto con un Loom più nuovo: "Mod was built with a newer version of Loom" → togliere `Fabric-Loom-Version` dal manifest di una copia.
- Gametest: `clickScreenButton` non cerca dentro `OptionsList`; scorrere i figli dei `ContainerEventHandler`.

### 1.21.1 → 1.21.4 — Mod di animali (24/12/2026; 47 mob, da Fabric decompilato; fonte: javap, gametest in sviluppo)

- `TemptGoal` legge l'attributo `minecraft:tempt_range`: un `Animal` con `Mob.createMobAttributes()` manda in crash il server appena vive
  ("Can't find attribute minecraft:tempt_range") → `Animal.createAnimalAttributes()`. Compila e parte lo stesso.
- `MultifaceBlock` ha già `WATERLOGGED`: aggiungerlo in `createBlockStateDefinition` dà "duplicate property: waterlogged".
- La forma di un blocco viene chiesta **mentre si registra** (Fabric registry sync): in `getShape` il proprio oggetto può essere ancora null.
- `BlockEntityType` ha il costruttore privato: `FabricBlockEntityTypeBuilder`.
- Jar decompilato: copiare anche `META-INF/services` (qui i servizi della mod), o `ServiceLoader` non trova nulla.
- Le ricette non arrivano al client: oggetti che le leggono in `interactLivingEntity` rispondono con `SUCCESS_SERVER` dal server.
- Metodi che non sovrascrivono più nulla senza `@Override`: `testkit/CheckLostOverrides.java`.
- In singleplayer i pacchetti non vengono codificati: nel gametest codificare e decodificare ricette, dati dei mob, oggetti e registri.
- **PowerKeys nel modpack**: una spinta a un mob cavalcato va mandata subito al suo cavaliere, da `END_SERVER_TICK`, con
  `rider.connection.send(new ClientboundSetEntityMotionPacket(id, v))`. Con `hurtMarked` in sviluppo funziona, ma nel modpack il client
  riceve velocità zero: balzi e scatti restano fermi. Causa probabile, non dimostrata: VMP invia dopo che il server ha azzerato il mob.
- `EntityRenderer` di un'entità non vivente con uno stato che estende `LivingEntityRenderState`, anche tramite una classe della mod: crash con
  Accessories. `check_traps.py` ora segue le sottoclassi.
- Nei test un mob cavalcato non si sposta con il **solo** `teleportTo`: il client lo riporta indietro. Due modi verificati nel modpack:
  `teleportTo` + `ClientboundMoveVehiclePacket.fromEntity(mob)` al cavaliere (più semplice, `MobTest.carry`), oppure smontare, spostare e
  rimontare aspettando qualche tick a ogni passo.

### NeoForge 1.21.1 → Fabric 1.21.4 — Mod di incursioni (25/12/2026; fonte: javap, gametest in sviluppo)

| Prima | 1.21.4 | Note |
| --- | --- | --- |
| `ServerLevel.sendParticles(player, type, true, …)`, `Level.addParticle(type, true, …)` | due booleani: `overrideLimiter, alwaysShow` | il vecchio `true` è `true, false` |
| `ParticleRenderType.PARTICLE_SHEET_LIT` | `PARTICLE_SHEET_OPAQUE` | tolto |
| `RenderType.entityTranslucentCull` | `itemEntityTranslucentCull` | tolto |
| `PathNavigation.setCanPassDoors` | `getNodeEvaluator().setCanPassDoors` | |
| `PoseStack.mulPose(Matrix4f)` | `last().pose().mul(m)` | se la matrice ruota, anche `last().normal()` |
| NeoForge `Entity.canRiderInteract` | mixin su `ProjectileUtil.getEntityHitResult`, prima chiamata a `getRootVehicle` | |
| NeoForge `IClientItemExtensions.getArmPose` | mixin su `PlayerRenderer.getArmPose(Player, ItemStack, InteractionHand)` | |
| NeoForge `LivingChangeTargetEvent` annullato | override di `canBeSeenAsEnemy()` | |
| NeoForge `MobEffectEvent.Applicable` | override di `canBeAffected(MobEffectInstance)` | |

- **Provare un'incursione senza aspettarla**: `new Raid(level, tag)` con `Started`, `Active`, `GroupsSpawned = NumGroups - 1`, `NumGroups`,
  `Status: "ongoing"`, `CX/CY/CZ` e `raid.tick()` in un ciclo dà subito l'ultima ondata e quella bonus. L'omen si salva come
  **`BadOmenLevel`** (anche se il campo è `raidOmenLevel`). Serve un POI del villaggio occupato (letto + `PoiManager.take`) e un pavimento su
  cui i mob nascono: sul **bedrock** non nasce nulla e l'incursione si ferma.
- Più mod aggiungono mob in coda a `Raid.spawnGroup` con `joinRaid`: per decidere chi entra basta un solo `@Inject` in testa a `joinRaid`.

### 1.21.1 → 1.21.4 — Mod di generazione del mondo (25/12/2026; fonte: javap, caricamento dei dati, gametest in sviluppo)

- `ChunkGenerator.applyCarvers` ha perso un parametro; il resto delle API del generatore è uguale. L'argomento di `shift_a`/`shift_b` è un
  **rumore**, non una density function. Un file di density function non può essere solo una stringa. Il campo carvers dei biomi è una lista.
- **Aggiungere biomi a un generatore esistente cambia alberi e minerali ovunque**: il loro numero casuale dipende dal posto nell'elenco
  `featuresPerStep`, fatto da tutti i biomi. `generator.validate()` prima di aggiungerli fissa l'elenco vecchio.
- **Confrontare due mondi**: fermarsi a `ChunkStatus.CARVERS`. I chunk finiti cambiano anche tra due mondi uguali senza mod (ordine dei thread).
- Una cache per nodo dentro `NoiseChunk` si paga per ogni chunk in generazione: crearla al primo uso (qui 16 MB → 0,5–1,1 MB, prima finiva la memoria).
- Mappe e tempi senza avviare il gioco: un piccolo programma a parte (carica i registri veri in 2 s, disegna, misura, conta i biomi).
- Il gametest Fabric cancella le schermate del lancio prima: copiarle subito.
