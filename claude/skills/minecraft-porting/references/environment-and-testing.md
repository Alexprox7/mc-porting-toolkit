# Ambiente e test

Descrive il PC Windows su cui la skill è nata: **adatta la tabella degli strumenti al tuo**.

## Strumenti

| Cosa | Dove / versione |
| --- | --- |
| JDK per build e test | `$HOME\Android\jdk-21` (Temurin 21.0.12, con `javac`, `javap`, `jar`) |
| Java sul PATH | **Java 8**: `JAVA_HOME` non è impostata. Impostala **sempre** prima di Gradle |
| JDK 25 (serve per target 26.1+) | non installato all'11/12; verifica prima |
| Gradle | wrapper del progetto se scaricabile (Immersive Portals: 9.9.2, serve a Loom 1.17); altrimenti `$HOME\Android\gradle\gradle-8.14.3\bin\gradle.bat` (Eureka). Nessun Gradle sul PATH |
| Python | `C:\Python312\python` 3.12.6 |
| Shell | Git Bash e PowerShell 5.1; sistema in italiano (`String.format` usa la virgola per i decimali) |

```bash
export JAVA_HOME="$HOME/Android/jdk-21"
G="$HOME/Android/gradle/gradle-8.14.3/bin/gradle.bat"   # solo se il wrapper non va
```

## Cache utili (`$HOME\.gradle\caches\`)

- `fabric-loom\<versione>\`: Minecraft preparato per 1.21.4, 1.21.8, 1.21.11, 26.1.2, 26.2.
- Mappature tiny (official → intermediary → named): `fabric-loom\1.21.4\loom.mappings.1_21_4.layered+hash.2198-v2\mappings.tiny`
  (analoghe per 1.21.8 e 1.21.11). **Nessun intermediary per 26.x.**
- **Jar Minecraft 1.21.4 con nomi Mojang**, per `javap`:
  `fabric-loom\minecraftMaven\net\minecraft\minecraft-merged\1.21.4-loom.mappings.1_21_4.layered+hash.2198-v2\minecraft-merged-1.21.4-loom.mappings.1_21_4.layered+hash.2198-v2.jar`
- Librerie: `modules-2\files-2.1\` (Fabric API 0.119.3+1.21.4, fabric-client-gametest-api-v1 4.1.1, tiny-remapper
  0.11.1, sponge-mixin, MixinExtras, Sodium 0.6.13 via `maven.modrinth`).

## Compilare

- Architectury (`common` + `fabric`): `"$G" --no-daemon :fabric:build -x test --console=plain > ../build.log 2>&1`;
  veloce: `:fabric:compileJava`. Fabric puro: `build`.
- Jar da installare: `build/libs/<nome>-<versione>.jar`. **Non** installabili: `-dev-shadow.jar`, `-sources.jar`.
- Mappature: `loom.officialMojangMappings()` (+ Parchment facoltativo).
- Il primo build di una nuova versione MC scarica e rimappa Minecraft: lento.

## Avviare

- Sviluppo: `runClient`, cartella `run/`; mod di sviluppo con `modLocalRuntime(...)`.
- **Client di produzione con il modpack** (task riusabile):
  ```groovy
  tasks.register("runProductionModpackClient", net.fabricmc.loom.task.prod.ClientProductionRunTask) {
      runDir = file("run-prod")
      outputs.upToDateWhen { false }
  }
  ```
  Avvio con il loader del modpack: `-Pfabric_loader_version=0.17.0`. Le ~260 mod vanno **copiate** in
  `run-prod/mods/` (passarle come argomenti supera il limite della riga di comando di Windows).

## Copie di test del modpack

Due modi già usati, entrambi leggono soltanto l'istanza:

| Modo | Script (da copiare e adattare) | Note |
| --- | --- | --- |
| Run dir di produzione | `SRC="<istanza>/minecraft" bash $HOME/mc-porting-toolkit/testkit/prepare-prod.sh -c -r <run-prod> -j <jar porting> [-s base|sodium|iris|dh|full] [-t jar test]` | copia mods, config, shaderpacks, resourcepacks in `run-prod/`; aggiunge jar del port e jar di test; `-c` ricrea la cartella (solo nomi che iniziano con `run`) |
| Istanza Prism separata | `$HOME/mc-porting-toolkit/testkit/make_test_instance.ps1 -Source "<istanza>" -Suffix "<sigla> test" -Jars <jar> [-Tests <jar test>]` | crea `<istanza> - <sigla> test` (senza mondi, DH, Xaero, backup), `ManagedPack=false` |

- Prism riscrive `instance.cfg` mentre gira: non aggiungere argomenti JVM da fuori. Il jar `-gametest` di Rustic
  Engineer si autoattiva con un mixin plugin a priorità 1.
- Le cartelle create dall'app Claude desktop in `%APPDATA%` possono restare visibili solo all'app: la copia
  dell'istanza Prism falla creare all'utente da un terminale normale (o con `run_in_terminal`).

**Un comando solo**: `testkit\run_modpack.sh -p <progetto Loom> -J "-D<prop>=<sezione>" -- -j <jar> -t <jar gametest>` aspetta
il turno, ricrea `run-prod`, lancia con timeout, stampa le righe di esito. I tempi variano molto (3 minuti per una mod di
sola interfaccia, 6 per una sezione di mob, 19 per la suite di una mod di strutture) e possono superare i 10 minuti del tool Bash: lancialo **in background** e aspetta la riga `== done`.

**Turno tra chat**: la cartella `.turno-minecraft` accanto ai porting (creata con `mkdir`, atomico) dice che un Minecraft di
prova sta girando. `run_modpack.sh` ci scrive chi la tiene e la libera anche in caso di errore. Un turno rimasto da una chat
morta si toglie a mano, dopo aver controllato che non giri nulla. Mentre aspetti non leggere il log vecchio: sembra un
fallimento nuovo. Se modifichi il progetto di un'altra chat, avvisala prima e dille quando è libero, con l'elenco dei file.

**Mentre correggi rilancia un caso solo** (`-D<prop>=powerkeys:zombie`): 3-5 minuti invece di 10-20. È ciò che fa risparmiare
di più: ogni ciclo del test sui mob deve chiedere `only(...)`. Per attendere una build cerca `^BUILD` nel log, mai pause fisse.
Una suite è completa solo se c'è la sua riga finale: cerca anche `has crashed`.

**Alla fine prova insieme tutte le mod portate** nello stesso modpack: due difetti veri sono usciti solo così
(`prova-insieme` nella cartella dei porting).

## Se un test fallisce, controlla prima il test

Negli ultimi porting quasi tutti i giri persi erano errori del test. Prima di dare la colpa alla mod:

- **Leggi IA e `tick()` del mob** prima di scrivere l'attesa: acquatico a terra, tipo Warden che attacca solo se
  provocato, proiettili imprecisi, ricariche lunghe, stanchezza dopo una mossa.
- **La scena esiste?** `/fill` oltre 32768 blocchi non fa nulla; i chunk vanno caricati prima. Pavimento di bedrock (le
  mosse scavano), recinto chiuso, luce, niente lava raggiungibile. Verifica i blocchi della scena prima di provare.
- **Il mob è nato come nel gioco?** `/summon` con NBT salta `finalizeSpawn`; un mob creato da codice va
  inizializzato a mano (senza, un golem ha chiuso il server); `~` nei comandi del server vale (0, -60, 0).
- **Il mondo predefinito dei GameTest non ha strutture**: `setUseConsistentSettings(false)`, e un villaggio come controllo.
- **Comparse naturali**: `gamemode creative`, non spettatore; `tick sprint`.
- **Dopo un `/tp` del mob cavalcato** il client resta qualche tick senza veicolo: aspetta, o il test va in NPE.
- **Tasti**: il decollo e il salto a carica si tengono premuti e poi si rilasciano.
- **Registra sempre** posizione, danno e motivo di rimozione del mob; ripeti un caso instabile 8 volte, non una.
- **Contenuti presenti solo in sviluppo** (`isProduction()`): conta gli oggetti nella copia di produzione.
- Le immagini vanno guardate: "disegnato" non è "disegnato bene". Una deduzione dal codice non è una prova (la
  semitrasparenza di una mod sembrava già coperta da PowerKeys: era falso). Prova presto rendering e PowerKeys.
- La copia ridotta (`-s base`, `sodium`, `iris`) è un filtro: la prova finale è il modpack completo.

## Test automatici

| Test | Come |
| --- | --- |
| Compilazione | sopra |
| Mixin, statico | `mixincheck.py` (vedi `mixins.md`) |
| Mixin, runtime | mod di audit `TEST-ONLY` (vedi `mixins.md`) |
| Funzionale | progetto Loom: `testkit\functional-test\init_gametest.py <progetto>` (scheletro in `src/gametest` + build.gradle); altrimenti modello e build a parte (`build.sh -p <progetto Loom> -cp <jar dev> -r`); **Fabric Client GameTest**: classe `FabricClientGameTest`, entrypoint `fabric-client-gametest`, `JAVA_TOOL_OPTIONS="-Dfabric.client.gametest"`; nel modpack anche `-Dfabric.client.gametest.disableNetworkSynchronizer=true`. Aggiungere il jar `fabric-client-gametest-api-v1` 4.1.1 (non è nella Fabric API dei giocatori). Esempi: `eureka-fabric-1.21.4\tools\functional-test\`, `rustic-engineer-1.21.4\mod\src\gametest\` |
| Unit test Gradle | mai usati (`-x test`) |

Test compilato con nomi Mojang da eseguire in produzione: rimappare a intermediary con tiny-remapper **mettendo nel
classpath anche i jar delle mod da cui eredita** (`remap-to-intermediary.sh`), altrimenti `NoSuchMethodError`.

## Problemi d'ambiente noti

| Problema | Soluzione |
| --- | --- |
| Gradle su Java 8 | `JAVA_HOME` = JDK 21 |
| "c2me-opts-natives-math requires Java 22" | compare solo se l'avvio fallisce per **un altro** motivo: cerca l'errore vero |
| `runClient` con mod del modpack: "No refMap loaded" (es. potionstacking) | usare il client di produzione |
| Task di produzione "UP-TO-DATE" | `outputs.upToDateWhen { false }` |
| Client GameTest nel modpack: "Network synchronizer in invalid state" | `-Dfabric.client.gametest.disableNetworkSynchronizer=true` |
| `javac` da Git Bash con classpath `/c/...` | percorsi `C:/...` separati da `;`; spazi → array bash |
| Mixin AP in crash compilando mod di test | `javac -proc:none` |
| Mod di audit: `IllegalAccessException` | `Event.register` via interfaccia pubblica; `IMixinConfig` |
| Gradle daemon rimasti attivi | `Get-Process java`, controlla la riga di comando, ferma solo i tuoi |
| DNS temporaneo su `maven.architectury.dev` | ripetere |
| `computer-use` non controlla la finestra di Minecraft | usare Client GameTest con screenshot |
| Server dedicato di test | richiede `eula=true`: **non** accettare l'EULA per l'utente; usare il server integrato |
| Mondi di test nuovi caricano tardi (C2ME, Distant Horizons) | attendere nei test |
| PowerKeys prende il controllo di qualunque Mob cavalcato non nel tag `powerkeys:native_mounts` | aggiungere le proprie cavalcature al tag (data tag) |
| Test lato server in 1.21.2+ vanno in timeout senza errori | il server vuoto va in pausa: `pause-when-empty-seconds=0` in `server.properties` della run dir, **prima** di ogni test lato server |
| `pkill -f` negli script di test dei progetti non fa nulla su Windows | Gradle in background, attendere la riga di esito nel log, poi `powershell -File testkit\stop_mine.ps1 -Pattern <cartella del porting>` (`-List` per vedere soltanto) |
| Secondo avvio della stessa run dir del modpack completo fermo prima della schermata del titolo (>10 min, causa non trovata) | ricreare la cartella a ogni giro: `prepare-prod.sh -c ...` |
| Due run Gradle nella stessa run dir | si pestano i piedi (es. `NoSuchFileException` cancellando il mondo mentre l'altra salva): una alla volta |

### Test che falliscono solo nel modpack (porting di Rats)

Un controllo che passa in sviluppo e fallisce solo in produzione va **prima guardato su screenshot e log**: di
solito è il test, non la mod. Casi visti:

- reflection con nomi Mojang (`getDeclaredMethod("selectTab")`): in produzione i nomi sono intermediary →
  `NoSuchMethodException`. Nei test da eseguire in produzione niente reflection per nome: accessor, AW o API
  pubbliche.
- confronto di pixel dell'HUD (hotbar): l'HUD del modpack è diverso; le icone si vedono nello screenshot, ma ci sono
  0 pixel diversi.
- GUI aperta nello stesso tick dello spawn dell'entità: con VMP/C2ME il pacchetto della GUI arriva prima
  dell'entità. Attendere che l'entità esista sul client.

Per guardare uno screenshot: riducilo con PIL e aprilo con Read.

### Rumore del modpack (non sono errori della mod)

- `Chunk loading failure` su un mondo nuovo (visto con Icy, Mowzie e Rats).
- `Changing view distance (play stage)` circa 20 volte al secondo (c2me-client-uncapvd).
- `c2me-opts-natives-math requires Java 22` (vedi sopra).

### Altri problemi riferiti dalla chat di Rustic Engineer

| Problema | Soluzione |
| --- | --- |
| `RemapJarTask` del source set di test: metodi ereditati (`setYRot`…) restano con nomi named → `NoSuchMethodError` in produzione | `classpath.from(main.output, client.output)` |
| Locale italiano: `String.format("%.1f")` dà `0,5` e rompe i comandi `/tp` | `String.format(Locale.ROOT, …)` |
| Mondo nuovo nel modpack: i chunk arrivano tardi (C2ME/DH), `/fill` risponde "That position is not loaded" | aspettare `isPositionEntityTicking` |
| `TestInput.pressKey` preme e rilascia nello stesso tick (`isDown` mai visto) | `holdKeyFor` |
| `fabric-client-gametest-api-v1` non è nel jar della Fabric API; si attiva solo con `-Dfabric.client.gametest`; Prism riscrive `instance.cfg` se è aperto | aggiungerlo a parte nelle copie, chiudere Prism |

## Compatibilità con il modpack già scoperte

- **VMP** fa `@Overwrite` di `ChunkMap.tick()`: i mixin su quel metodo falliscono → mixin facoltativo
  (`require = 0`) + compat `@Pseudo` su `com.ishland.vmp.common.playerwatching.NearbyEntityTracking`.
- **PowerKeys**: tratta come cavalcatura universale (prende i tasti) ogni entità cavalcabile fuori dal tag
  `powerkeys:native_mounts`; una mod di cavalcature (es. razze di Icy's, sottoclassi di `Horse`) deve aggiungere le
  sue entità al tag dal proprio jar (`data/powerkeys/tags/entity_type/native_mounts.json`), senza toccare PowerKeys.
- **Carry On** raccoglie i block entity: escludere i propri blocchi con il tag `c:relocation_not_supported`.
- **Sodium**: se serve, dichiararlo `recommends` (non `depends`) per non bloccare i server dedicati.
- **JOML**: non includerlo nel jar (conflitto con Iris).
- **Iris + Complementary** e **Distant Horizons 3.4.1**: rischio alto per mod che rendono mondo o dimensioni
  (vedi `immersive-portals-1.21.4\PORTING_PLAN.md` §4).

Note dai test nella copia del modpack (Mowzie, 17/12):
- `waitForChunksRender` non viene mai soddisfatto con Sodium/Iris/Immersive Portals: usare un timeout e proseguire.
- Una dipendenza `modCompileOnly` da Maven (es. GeckoLib) in un progetto senza cache delle sue dipendenze transitive
  fallisce offline: `{ transitive = false }`.
- Un `/kill` su mob con animazione di morte (Mowzie) lascia il corpo vivo per qualche secondo: nei test usare
  `discard()` prima di cercare un mob dello stesso tipo.
- Con C2ME il chunk di spawn arriva tardi: prima di costruire o cercare blocchi aspettare che il chunk sia caricato
  (anche in basso, y = -64), non solo `waitForChunksRender` (helper `waitChunks` nel modello di `testkit`).
- La task Gradle del gametest finisce con `BUILD FAILED` sia per un test fallito sia per un crash: per distinguerli
  guardare `crash-reports/` e le righe `PASS/FAIL` del log.

Note dal porting di Icy's Better Horses (17/12):
- In sviluppo Loom non carica i jar annidati (Jar-in-Jar) di una dipendenza da Maven/Modrinth (Modonomicon: fiber,
  commonmark): `python testkit\extract_jij.py dev-libs <mod.jar>` e `localRuntime fileTree('dev-libs')`.
- Una dipendenza il cui jar dichiara versione `unspecified` fa fallire `">=x"` in `fabric.mod.json`: usare `"*"`.
- **Misure A/B** (stessa scena con un'opzione accesa e spenta, es. nuoto del cavallo): prima misurare e scrivere nel
  log, solo dopo trasformare in assert; attributi fissati (le razze hanno statistiche casuali), stessa posizione di
  partenza (non generare il cavallo già in acqua). L'ipotesi "Icy rallenta in acqua" era falsa: la misura ha dato
  1,5-1,8 volte più veloce.
- Test funzionale in un progetto Loom: `python <toolkit>\testkit\functional-test\init_gametest.py <progetto>` crea
  lo scheletro (`src/gametest`, `configureTests`, `remapGametestJar`, `runProductionModpackClient`); esempio completo
  in `icys-better-horses-1.21.4\port\`.

## Lezioni dai porting del 23-25/12/2026

- **Una sezione alla volta**: 30-50 secondi in sviluppo. Mai lanciare la suite intera se una sezione è già rossa.
- **Isola ogni caso**: un'eccezione al primo mob nasconde tutti quelli dopo. `MobTest` (`init_gametest.py --mobs`) raccoglie gli
  errori e li lancia tutti con `finish()`.
- **Prima di cambiare la mod, traccia** tick per tick posizioni e bersagli: spesso è il test a mirare male.
- **Misura lo spostamento** delle mosse cavalcate nel modpack, non solo che partano: uno scatto può partire e restare fermo.
- **Guarda gli screenshot** anche con tutto verde: un'interfaccia sfocata ha superato ogni controllo.
- Falsi errori: `/summon` con NBT stringa vuota fallisce (usa `{}`); i non morti bruciano di giorno; Breeze Spawn cambia circa un Blaze su
  dieci; "Minecraft has crashed" alla fine può essere solo l'`AssertionError` del test; `clickScreenButton` non vede i widget dentro le
  liste (`widgets(...)` nel modello sì).
- In singleplayer i pacchetti non passano dai byte: prova codifica e decodifica (`MobTest.throughBytes`).
- Cerca dentro i jar delle mod con uno script mirato, mai `find /`: percorre tutto il disco.

## Lezioni da un porting di generazione del mondo (25/12/2026)

- **"ALL PASSED" non basta**: un mixin rotto su Distant Horizons falliva in un thread suo e il test risultava verde. Ora `check_log.sh` lo
  controlla a fine lancio (`run_modpack.sh` lo chiama da solo; funziona anche su un log vecchio).
- **Mixin su altre mod prima di avviare**: `static_all.sh` li confronta con i jar di `run-prod/mods` (o di `-m <cartella>`). Dopo un
  aggiornamento di una mod nel modpack rilancialo: dice subito se il punto d'aggancio non c'è più.
- Nei test cambia la visuale con `viewDistance(...)` del modello: senza `broadcastOptions()` il server resta alla distanza vecchia.
- **Mod che toccano la generazione**: stesso seed, fermarsi a `ChunkStatus.CARVERS`, e come controllo confrontare anche due mondi **senza**
  la mod: se il controllo dà differenze, il confronto non dimostra nulla.
- Se un lancio nel modpack dura 10 minuti, prima crea una sezione dedicata che fallisca subito, poi ripeti.

## Claude Code nel cloud (facoltativo)

Preparato e **mai provato in una sessione cloud** (25/12/2026). Funzionano su Linux gli aiuti comuni (`lib.sh`) e `check_log.sh`; `static_all.sh` è
adattato ma non provato. Restano sul PC il gametest, il modpack, gli shader.
- La skill deve stare nel repository del porting: copia `.claude/skills/minecraft-porting` e il testkit. Repository privato se la mod è privata.
- Domini da aggiungere all'ambiente (accesso Limited): `maven.fabricmc.net`, `meta.fabricmc.net`, `piston-meta.mojang.com`,
  `piston-data.mojang.com`, `libraries.minecraft.net`, `resources.download.minecraft.net`, `*.modrinth.com`.
- Carica spesso il lavoro su GitHub: i file non caricati si perdono quando la macchina viene eliminata.
