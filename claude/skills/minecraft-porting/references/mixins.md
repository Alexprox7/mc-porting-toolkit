# Mixin nel porting

Il compilatore e il processore di annotazioni Mixin **non** verificano i target `@At(INVOKE/FIELD/NEW)` né le firme
degli handler `@Inject` / `@WrapOperation`. Una mod che compila può crashare all'avvio o non fare nulla in silenzio.
Dopo che compila, fai sempre i due controlli qui sotto.

## 1. Controllo statico

**In breve**: `bash testkit/static_all.sh <progetto Gradle>` li lancia tutti, per ogni modulo, con il classpath vero. Sotto, i singoli
controlli, utili per approfondire una segnalazione. I mixin su altre mod sono confrontati con i jar di `run-prod/mods`: una riga
`INFO … TARGET CLASS NOT FOUND` vuol dire che quel mixin **non** è stato controllato.

Script: `$HOME/mc-porting-toolkit/testkit/mixincheck.py` (copia generalizzata di quello di Eureka/IP; non serve copiarlo nel progetto).

```bash
python mixincheck.py <radice sorgenti java> <mod.mixins.json> [altri .mixins.json] --mc 1.21.4 [-- <jar di altre mod>]
```

Confronta classi target, selettori `method=` e target `INVOKE/FIELD/NEW` con il bytecode (`javap`). È euristico:
rivedi a mano ogni segnalazione. Esce con 1 se trova problemi. Per i mixin di compatibilità aggiungi dopo `--` i jar
delle mod bersaglio (Sodium, Iris…).

Controlla anche gli altri: `check_shadows.py`, `check_locals.py` e `check_aw.py <file .accesswidener>`.
**Lancia `check_aw` prima della prima build**: le righe obsolete fanno fallire `validateAccessWidener` una alla
volta (Rats: 5 righe trovate solo così).

**`CallbackInfoReturnable<T>`**: `T` deve essere il tipo di ritorno del target (in forma boxed). Se è sbagliato
compila, e poi va in `ClassCastException` a runtime (Rats: `CallbackInfoReturnable<Double>` su `GameRenderer.getFov`,
diventato `float` in 1.21.2). Da dicembre 2026 `mixincheck` lo segnala (`RETURN TYPE`), ma solo per `@Inject` con
target leggibile: dopo un salto di versione rileggi comunque con javap ogni `CallbackInfoReturnable` e
`@ModifyReturnValue`.

Dopo una decompilazione resta spesso qualche nome intermediary (`field_1234`) **dentro le stringhe** dei mixin: compila lo
stesso (una mod: 65). `check_traps.py` li elenca; `method_1234` va bene solo se è una lambda vanilla.
`check_ordinals.py` controlla gli `ordinal`, che `mixincheck` ignora. Ordine tra mod sullo stesso punto:
`@Inject(order = ...)` (predefinito 1000: 500 gira prima, 2000 dopo).

Per leggere una firma: `bash $HOME/mc-porting-toolkit/testkit/jp.sh -v 1.21.4 -g <regex> <classe>`.

## 2. Audit a runtime (nel modpack)

Mod di test `$HOME/mc-porting-toolkit/testkit/mixin-audit/` (`bash build.sh` → `mcport-mixin-audit-TEST-ONLY.jar`; nessun nome Minecraft
compilato dentro: funziona in sviluppo e in produzione, su qualunque versione con Fabric Loader ≥ 0.16).

- Avvio con `JAVA_TOOL_OPTIONS="-Dmcport.audit.configs=<prefisso1>,<prefisso2> -Dmcport.audit.halt=true"`
  (`*` = audit completo di Mixin, si ferma al primo errore).
- Carica ogni classe bersaglio dei mixin scelti, stampa `[MCPORT-AUDIT] RESULT OK/FAILED` e chiude il gioco.
- È il modo in cui si trovano i **conflitti con le altre mod del modpack**.
- I progetti vecchi (Eureka, IP) usano la versione originale con prefisso `vsport`.

## Conflitti noti nel modpack

| Mod | Problema | Soluzione usata |
| --- | --- | --- |
| Icy's Better Horses, Keybind Fix (dentro Wall Jump), VS2 | fanno scattare **tutte** le azioni dello stesso tasto; `clickCount` può salire di 2 | mixin `priority = 500` su `KeyMapping.click`/`set`, contatore proprio in `consumeClick` (una mod) |
| Accessories | fa il cast dell'entità a `LivingEntity` se lo stato di resa è `LivingEntityRenderState` | `EntityRenderState` per le entità non viventi (lo trova `check_traps.py`) |
| VMP | `@Overwrite` di `ChunkMap.tick()` | mixin vanilla con `require = 0` + mixin `@Pseudo` su `com.ishland.vmp.common.playerwatching.NearbyEntityTracking` |
| Sodium 0.6.13 | sostituisce il rendering dei chunk | mixin dedicati nel pacchetto `mod_compat/sodium` (VS2) |
| Iris + Complementary, Distant Horizons | pipeline di rendering propria | testare con shader attivi e disattivi, e con DH (vedi Immersive Portals) |

## Regole

- Un mixin che diventa inutile o non trova il target: rendilo facoltativo solo se il comportamento resta garantito
  in altro modo. Documentalo.
- Mod opzionali: mixin `@Pseudo` e plugin mixin che controlla `FabricLoader.isModLoaded`.
- Dopo ogni modifica ai mixin: controllo statico, poi audit nel modpack completo.
