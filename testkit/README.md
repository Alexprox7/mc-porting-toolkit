# testkit — strumenti di test per i porting (Fabric)

Copie generalizzate degli strumenti scritti per i porting di VS2/Eureka, Immersive Portals e Rustic Engineer.
Gli originali restano nei loro progetti. Script bash per Git Bash; tutto viene preso dalle cache Gradle/Loom
locali, niente download. JDK 21 in `JAVA_HOME`.

| Strumento | A cosa serve | Esempio |
| --- | --- | --- |
| `static_all.sh` | **tutti i controlli statici in un comando**, in parallelo e per ogni modulo, con il classpath chiesto a Gradle; esce con 1 se uno fallisce. Va lanciato dopo una build (`-g`: richiede di nuovo il classpath a Gradle; `-m <cartella mods>`: jar con cui confrontare i mixin su altre mod, di norma `run-prod/mods`) | `bash static_all.sh port -v 1.21.4` |
| `check_log.sh` | difetti che i test non vedono: mixin rotti in un thread a parte, errori ripetuti senza fine, log enorme. `run_modpack.sh` lo chiama da solo | `bash check_log.sh prod.log` |
| `logsum.py` | avvisi ed errori di un log raggruppati e contati; con un secondo log mostra solo le differenze | `python logsum.py nuovo.log vecchio.log -g mymod` |
| `jp.sh` | `javap` su Minecraft con nomi Mojang: firma vera di una classe | `bash jp.sh -v 1.21.4 -g hurt net.minecraft.world.entity.Entity` |
| `mixincheck.py` | controllo statico dei mixin contro il bytecode (metodi, punti `@At`, parametri, tipo di `CallbackInfoReturnable<T>`) | `python mixincheck.py src/main/java src/main/resources/mod.mixins.json --mc 1.21.4` |
| `check_shadows.py` | `@Shadow`, `@Accessor`, `@Invoker` dei mixin esistono nel bersaglio (nome e numero di parametri, **non** il tipo di ritorno) | `python check_shadows.py src/main/java --mc 1.21.4` |
| `check_locals.py` | catture `@Local` di MixinExtras contro la tabella delle variabili locali del metodo bersaglio (index, ordinal, ambiguità) | `python check_locals.py src/main/java --mc 1.21.4` |
| `check_aw.py` | righe dell'access widener con classe/membro inesistente nella versione target | `python check_aw.py src/main/resources/mymod.accesswidener --mc 1.21.4` |
| `check_ordinals.py` | gli `ordinal` dei mixin esistono davvero nel metodo bersaglio | `python check_ordinals.py src/main/java --jar <jar MC con nomi Mojang>` |
| `check_clash.sh` | metodi di interfacce della mod soddisfatti da una classe vanilla con lo stesso nome: `AbstractMethodError` solo nel jar finale (deve dare `0 clashes`) | `bash check_clash.sh <jar MC con nomi Mojang> build/classes/java/main` |
| `CheckLostOverrides.java` | metodi che dopo il cambio di versione non sovrascrivono più nulla, senza che il compilatore lo dica (sorgenti decompilati senza `@Override`) | `java CheckLostOverrides.java <classi> <file con il classpath di runtime>` |
| `check_traps.py` | trappole che compilano, vanno in sviluppo e si rompono solo nel modpack: `remove()` che ignora il motivo (Immersive Portals), `tickRidden` senza `super` (PowerKeys), `LivingEntityRenderState` per entità non viventi (Accessories), eventi 21/35/63, nomi intermediary nei mixin, `generic.*` e `builtin/entity` nei JSON. Euristico: ogni riga va letta | `python check_traps.py <progetto>` |
| `sub.py`, `rx.py` | modifiche in serie che preservano CRLF (`sub`: testo esatto con conteggio atteso, `imp` aggiunge un import; `rx`: regex su più file, controllo del totale prima di scrivere) | `from sub import sub, imp; sub(path, old, new)` |
| `errs.py` | errori javac per scrivere regole a mano: `lines` (errore + riga sorgente + simbolo), `noover` (override rotti raggruppati per firma), `fix` (regex applicata **solo** alle righe con errore che corrispondono a un filtro, import aggiunti, CRLF preservato, `--dry`) | `python errs.py fix build.log FastColor 'FastColor\.ARGB32\.' 'ARGB.' net.minecraft.util.ARGB --dry` |
| `oracle.py` | un file com'è nel ramo oracolo (git), con le rinomine 1.21.11/26.x riportate ai nomi 1.21.4 (`--raw`: senza) | `python oracle.py rats mc/26.1.2 common/src/main/java/.../X.java` |
| `stop_mine.ps1` | ferma i `java` la cui riga di comando contiene un testo (la cartella del porting), mai quelli dell'istanza Prism; serve perché `pkill -f` su Windows non fa nulla | `powershell -File stop_mine.ps1 -Pattern rats-1.21.4 -List` |
| `fix_recipes.py` | ricette JSON al formato 1.21.2+ (ingredienti come stringhe/`#tag`, risultato `id`); rieseguibile. Converte anche template/base/addition delle ricette da fabbro. Non copre ingredienti con componenti (`fabric:components`, es. pozioni): a mano | `python fix_recipes.py src/main/resources/data/<modid>/recipe` |
| `extract_jij.py` | estrae i jar annidati (Jar-in-Jar) delle dipendenze per il runtime di sviluppo, che Loom non carica | `python extract_jij.py dev-libs modonomicon.jar` + `localRuntime fileTree('dev-libs')` |
| `mixin-audit/` | mod TEST-ONLY: dopo l'avvio carica ogni classe bersaglio dei mixin scelti e riporta i fallimenti (anche conflitti con le altre mod) | `bash mixin-audit/build.sh`, poi `-Dmcport.audit.configs=mymod` |
| `functional-test/` | modello di test automatico (Fabric client gametest) + compilazione e rimappatura per la produzione | `bash functional-test/build.sh -p <progetto Loom> -cp <jar dev del porting> -r` |
| `prepare-prod.sh` | riempie una cartella `run-prod` con copie delle mod del modpack (tutte o a gruppi) + jar del porting + jar di test; un `-j` con lo stesso id di una mod del modpack la sostituisce (es. PowerKeys aggiornato); `-c` ricrea la cartella da zero (consigliato a ogni avvio) | `bash prepare-prod.sh -r ../mod/run-prod -j build/libs/mymod.jar -s sodium -t mixin-audit/mcport-mixin-audit-TEST-ONLY.jar` |
| `run_modpack.sh` | un comando per il test nella copia del modpack: aspetta il turno, `prepare-prod.sh -c`, lancio con timeout, righe di esito, libera il turno. Log con nome nuovo a ogni giro | `bash run_modpack.sh -p port -J "-Dmymod.test.only=raid" -- -j build/libs/mymod.jar -t build/libs/mymod-gametest.jar` |
| `decompiled/` | jar senza sorgente: `srg2moj.py` (nomi SRG di Forge → Mojang), `overrides.py` (`@Override` persi, prima di srg2moj), `fix_mixin_casts.py` (`(Object)` persi da Vineflower) | vedi `references/decompiled-jars.md` della skill |
| `make_test_instance.ps1` | crea una copia di test dell'istanza Prism con il porting (senza mondi) | `.\make_test_instance.ps1 -Suffix "mymod test" -Jars mymod.jar -Tests mymod-gametest.jar` |

Sicurezza:
- `prepare-prod.sh` si rifiuta di scrivere dentro un'istanza Prism; `make_test_instance.ps1` si rifiuta di
  sovrascrivere una copia esistente o l'originale. L'istanza vera viene solo letta.
- I jar `*-TEST-ONLY*`, `*-gametest*` e `fabric-client-gametest-api-v1` vanno **solo** nelle copie di test.

Uso tipico dopo che il porting compila:
1. `static_all.sh` (il compilatore non controlla i mixin; comprende `check_traps.py` e `CheckLostOverrides.java`, da leggere riga per riga);
2. `prepare-prod.sh` con `-s base`, poi `sodium`, `iris`, `dh`, `full` (matrice di compatibilità), con la mod di
   audit: nel log cerca `[MCPORT-AUDIT] RESULT`;
3. test funzionale copiato da `functional-test/src` e adattato; avvio con `-Dfabric.client.gametest`,
   nel log `[MCPORT-TEST] PASS/FAIL`;
4. prova in gioco dell'utente in una copia fatta con `make_test_instance.ps1`.

`mixincheck`: le classi bersaglio mancanti dei mixin `@Pseudo` sono righe `INFO` (non errori, mod facoltativa
assente: aggiungere il suo jar dopo `--` per controllarle); un bersaglio non `@Pseudo` di una libreria (GeckoLib…)
non trovato vuol dire solo che il suo jar manca dopo `--`.

I controlli Python accettano `--mc <versione>` (default 1.21.4) o `MCPORT_MC_JAR=<jar>`; escono con 1 se trovano
problemi. `check_shadows`, `check_locals`, `check_aw`, `sub`, `rx`, `fix_recipes` vengono dal porting di Mowzie's Mobs
(verificati il 17/12: stesso risultato degli originali su Mowzie, e trovano errori inseriti apposta).

Dal porting di Rats (17/12/2026): `errs.py` e `oracle.py` sono generalizzati dagli script del progetto (`port/tools`),
provati sui suoi log e sul ramo `mc/26.1.2`; `mixincheck` ha trovato il `CallbackInfoReturnable<Double>` di `getFov`
sulla versione prima della correzione, senza falsi allarmi sugli altri 14 file di mixin dei porting; `check_shadows`
non segnala più `@Invoker("<init>")` (2 falsi allarmi in meno su Rats). `stop_mine.ps1` è provato solo con `-List`.

Progetto Loom: `python functional-test\init_gametest.py <progetto>` crea `src/gametest` (modello + fabric.mod.json
`<modid>_test`) e aggiunge a `build.gradle` `configureTests`, `remapGametestJar` e `runProductionModpackClient`; non
sovrascrive nulla. Poi `gradlew runClientGameTest` (sviluppo) e `gradlew remapGametestJar` → `prepare-prod.sh -t
build/libs/*-gametest.jar` (modpack).

Port con mob: `init_gametest.py <progetto> --mobs` aggiunge `MobTest.java` (arena, mosse di PowerKeys come tabella, cavalcata, salvataggio,
pacchetti attraverso i byte, traccia quando una mossa fallisce). Chiudi sempre con `finish()`: è lui a far fallire la prova. Provato in gioco
il 25/12/2026 su due mob, compresa una mossa volutamente fuori portata. `functional-test/build.sh` compila tutti i file di `src`.

Modello di test funzionale: sezioni filtrabili con `-Dmcport.test.only=<prefisso>`, un solo caso con `<sezione>:<caso>`, `waitChunks` tollerante (non
usare `waitForChunksRender` nel modpack: con Sodium/Iris non torna mai), `modLoaded` per le dipendenze facoltative.

Proprietà della mod di audit: `mcport.audit.configs` (prefissi dei config mixin; `*` = audit completo di Mixin,
che si ferma al primo errore), `mcport.audit.handler` (nome che marca gli handler del porting nelle classi di
altre mod), `mcport.audit.halt=true` (chiude il gioco dopo l'audit). Più mod insieme: prefissi separati da virgola, es.
`-Dmcport.audit.configs=porting_lib,mowziesmobs`.

Verificato il 16/12/2026: `jp.sh`, `mixincheck.py` (output identico all'originale su Immersive Portals, 237
selettori), compilazione della mod di audit, compilazione e rimappatura del test funzionale (classi
`class_XXXX` nel jar di produzione), `prepare-prod.sh` (gruppi base/iris, rifiuto nell'istanza),
`make_test_instance.ps1` (in una cartella di prova). **Non** eseguiti in gioco in questa forma: la mod di audit e il
test funzionale (cambiati solo nomi e proprietà rispetto agli originali già provati).
