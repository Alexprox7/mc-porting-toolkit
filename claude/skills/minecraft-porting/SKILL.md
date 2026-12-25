---
name: minecraft-porting
description: Porting di mod Minecraft Java tra versioni (es. 1.21.1→1.21.4, 26.x→1.21.4) e tra loader (NeoForge/Forge→Fabric) per un modpack Fabric (target abituale 1.21.4). Usala prima di iniziare o riprendere qualunque porting, backport, aggiornamento di versione, analisi di portabilità, correzione di errori di compilazione dopo un cambio di versione, o test di una mod portata nel modpack. Contiene regole di sicurezza, flusso a fasi, ambiente del PC, tabelle di cambi API già scoperti e procedure di test.
---

# Porting di mod Minecraft

Rispondi e documenta in **italiano**. Il target abituale è **Minecraft 1.21.4, Fabric Loader 0.17.0, Fabric API
0.119.3**, nomi Mojang, modpack in un'istanza Prism Launcher.

## Regole che non si negoziano

1. **Mai modificare l'istanza Prism** dell'utente (mod, config, mondi) né i progetti precedenti in
   `<cartella-porting>`. Ogni porting ha la **sua cartella** lì dentro. I jar nell'istanza vera li installa l'utente,
   salvo sua richiesta esplicita: allora gioco chiuso, via la versione vecchia della stessa mod, hash uguale al jar provato.
2. **Test solo in copie** del modpack (vedi `references/environment-and-testing.md`). Jar di test (`-gametest`,
   `TEST-ONLY`, `fabric-client-gametest-api-v1`) mai nell'istanza vera.
3. **Fasi con approvazione**: prima un piano scritto (`PORTING_PLAN.md`), niente codice prima del sì dell'utente; dopo
   ogni fase, fermarsi e riferire. Se l'utente dice di **continuare fino alla fine** (per esempio perché spegne il
   PC o si allontana), procedi fase dopo fase senza fermarti, documentando ogni fase come se ti fossi
   fermato; le regole 1, 2, 4 e 5 restano valide, e le decisioni che toccano funzionalità o licenze restano all'utente. Lo stesso
   vale per "procedi, è tutto approvato": un'approvazione in blocco copre tutte le fasi del piano approvato.
4. **Mai dichiarare un test superato senza averlo eseguito.** Distinguere sempre "compila" da "verificato in gioco".
   Documentare i limiti in `KNOWN_ISSUES.md` invece di nasconderli.
5. **Non togliere funzionalità originali** solo per far compilare. Se una cosa non è portabile, dirlo e chiedere.
6. Licenze: leggi il file LICENSE vero e scrivi nel piano che cosa permette. Mod GPL derivate → mantenere LICENSE/NOTICE,
   nome "unofficial", nessun logo ufficiale. All Rights Reserved → uso privato: mai jar o sorgente in luoghi pubblici.
7. L'utente gioca dall'istanza mentre lavori: file recenti lì dentro possono essere suoi.

## Flusso

1. **Ricognizione**: trova le fonti (tutte le versioni e i loader pubblicati, fork aggiornati, rami di sviluppo).
   Scegli la sorgente con l'ordine qui sotto. Clona in `reference\` (sola lettura).
2. **Piano** (`PORTING_PLAN.md`): sorgente scelta e perché, differenze tecniche previste (parti dalle tabelle in
   `references/`), rischi con le mod del modpack (Sodium, Iris+Complementary, Distant Horizons, C2ME, VMP, Carry On),
   fasi, matrice di test, decisioni richieste. **Stop: approvazione.**
3. **Compilazione**: aggiorna build e dipendenze, poi ciclo errori (vedi "Ciclo degli errori").
4. **Appena compila, prima di avviare**: `testkit\static_all.sh <progetto>` lancia insieme tutti i controlli statici (circa
   30 secondi) ed esce con 1 se uno fallisce. Le righe di `check_traps` e degli override persi vanno lette
   una per una: sono trappole che in sviluppo non si vedono.
   **Mixin**: dopo che compila, controllo statico e audit a runtime (`references/mixins.md`). Il compilatore non li
   verifica, e **un mixin che compila non vuol dire che funzioni**: nel porting di Mowzie's Mobs Porting Lib
   compilava pulito ma aveva mixin rotti a runtime, due crash e hook spariti in silenzio.
5. **Test**: sviluppo (`runClient`), poi **subito un lancio breve nella copia del modpack completo** (una sezione), prima di
   rifinire i test in sviluppo; `testkit\logsum.py <log>` conta avvisi ed errori. Se la mod porta dati (strutture, bottini,
   ricette), confronta quanti il gioco ne ha caricati con quanti file ci sono: quelli scartati non fermano nulla. Poi
   i test automatici (Fabric Client GameTest) e la prova in gioco dell'utente. I crash più gravi degli ultimi porting
   uscivano solo lì. I test costano più del codice (una mod: 50 minuti contro 2 ore): prima di scriverne uno leggi "Se un
   test fallisce" in `references/environment-and-testing.md`. **Prima guarda se il progetto ha già una sua suite** (Rats: selftest lato server e "scene"
   client con screenshot): estenderla costa meno che creare un gametest con `init_gametest.py`.
6. **Documenti** nella cartella del progetto: `PORTING_PLAN.md`, `BUILD_AND_TEST.md`, `KNOWN_ISSUES.md`,
   `CHANGELOG.md`. Aggiungi in fondo a `references/api-changes.md` (di questa skill) i cambi API nuovi scoperti,
   con la fonte.

## Scelta della sorgente (a parità di funzionalità)

1. **Versione più vicina** al target: la distanza di API conta più di tutto (rendering riscritto da 1.21.5, GUI da
   1.21.6, `ResourceLocation`→`Identifier` in 1.21.11, Java 25 dalla 26.1).
2. **Stesso loader** del target.
3. **Sorgente disponibile con nomi Mojang** (tutte le NeoForge; Fabric con `officialMojangMappings`). Sorgente in
   Yarn → prima `migrateMappings` di Loom (le rinomine della Fabric API vanno fatte a mano).
4. Solo a parità del resto, **26.1+**: è il primo Minecraft non offuscato, i suoi jar si decompilano con nomi e
   parametri veri. Utile soprattutto quando non c'è il sorgente.

Senza sorgente: segui `references/decompiled-jars.md` (rimappatura, Vineflower, artefatti tipici, licenza).

## Ciclo degli errori di compilazione

1. Build con log su file; `grep -E "error:|e: |What went wrong" build.log`.
2. Per ogni API cambiata: cerca prima in `references/api-changes.md` e `references/neoforge-to-fabric.md`.
3. Firma reale: `javap -p -cp <jar MC con nomi Mojang> net.minecraft.Classe` (jar in cache: vedi environment).
4. **Oracolo**: un ramo dello stesso progetto (o di una mod simile) già portato a una versione successiva o vicina
   mostra come è stata risolta la stessa API. `testkit\oracle.py <repo> <ramo> <file>` mostra il file del ramo con
   le rinomine 1.21.11/26.x già riportate ai nomi 1.21.4.
5. Marca ogni modifica con un commento breve (`1.21.4 port:`) per tracciabilità.
6. File CRLF: modifica preservando `\r\n` (niente `sed -i`; usa Edit, oppure `testkit\sub.py` / `testkit\rx.py`
   per sostituzioni in serie).
7. Errori raggruppati e contati per file e per tipo: `mcport report`. Per scrivere regole a mano:
   `testkit\errs.py lines` (ogni errore con la sua riga), `errs.py noover` (override rotti raggruppati per firma:
   in 1.21.2 molti metodi hanno preso un `ServerLevel`), `errs.py fix` (sostituzione regex **solo** sulle righe con
   errore, con `--dry` per provarla).

## Strumenti

**Un comando per il test nel modpack**: `testkit\run_modpack.sh` (turno, copia pulita, lancio, righe di esito). Avvisa se le mod del
modpack sono cambiate dal lancio prima e fallisce se nel log c'è un mixin rotto o un errore senza fine, anche con i test verdi.
**Mixin su un'altra mod**: il primo lancio nel modpack deve solo caricare il mondo e leggere quegli errori, prima di ogni altra prova.

Kit di test e helper: `$HOME/mc-porting-toolkit/testkit/` (vedi il suo
`README.md`): mixincheck, controlli di `@Shadow`/`@Local`/access widener, audit dei mixin a runtime, modello di
test funzionale, copie del modpack, conversione delle ricette 1.21.2 e dei modelli degli oggetti 1.21.4.

## Delega, modelli ed effort

**Di norma fai da te.** Nei cinque lavori del 18–22/12/2026 i subagenti non sono stati quasi mai usati, per scelta delle chat: i controlli statici durano secondi, un log si filtra con `grep`, e quasi ogni correzione dipende dal contesto che
un agente non vede. Un agente conviene quando il lavoro è lungo, meccanico e descrivibile in poche righe:

| Agente | Modello, effort | Quando conviene |
| --- | --- | --- |
| `mc-source-scout` | Sonnet, medium | mod poco nota: cercare fork, rami, licenze mentre tu leggi i jar |
| `mc-signature-lookup` | Haiku, low | decine di simboli da cercare insieme |
| `mc-build-triage` | Haiku, low | log con centinaia di errori |
| `mc-mechanical-fixer` | Sonnet, medium | una regola già decisa su decine di file |
| `mc-mixin-checker` | Sonnet, high | molte segnalazioni da verificare una per una con javap |
| `mc-test-runner` | Sonnet, medium | matrice di più lanci |

- Dai all'agente cartella, versione, comando e regola esatta. Il suo rapporto non è una prova: rileggi diff ed estratti
  del log. Le decisioni (sorgente, logica, causa di un crash, bug del test o della mod) restano a te.
- Fermo da più di ~15 minuti senza rapporto: controllalo e fermalo con TaskStop (Icy: 3 ore perse).

**Modelli** (documentazione Anthropic e Claude Code, 22/12/2026). Gli alias `opus`, `sonnet`, `haiku` indicano sempre il
più recente: oggi Opus 5.6, Sonnet 5.6, Haiku 5.5. Per i 5.6 serve Claude Code **2.1.354 o successivo** (`claude update`);
con una versione precedente l'alias può dare ancora il 5.5. Non scrivere id di modello negli agenti.
- Effort predefinito `medium` per tutti e tre: va bene per scrivere il porting. `high` per la causa di un crash, i
  mixin da ridisegnare, il rendering. Lo stesso livello non equivale a quello dei 5.5.
- Opus 5.6 lancia volentieri comandi lunghi: prova **una sezione** del test, non tutta la suite, finché correggi; la
  suite completa una volta alla fine. Può leggere più del necessario: su sorgenti decompilati usa ricerche strette.
- Opus 5.6 può fermarsi per cautela o prendere per regola l'avviso di un'altra chat: è un'informazione da verificare.
  Restano regole solo quelle qui sopra e quelle dell'utente.
- Sonnet 5.6 a volte cambia cose non richieste o tace dettagli nel rapporto: gli agenti `mc-*` glielo vietano.

## Script `mcport.py`

In `$HOME/mc-porting-toolkit/` (stato e limiti: `README.md`). `detect`,
`renames` e `report` leggono soltanto; `apply` **modifica** i sorgenti (con backup).

```bash
python mcport.py detect <cartella progetto>              # loader, versione MC, Yarn/Mojang, Java, mixin, CRLF
python mcport.py fetch 1.21.1                             # scarica mapping Mojang + intermediary (1.14.4–1.21.11)
python mcport.py renames 1.21.1 1.21.4 -o renames.json    # tabella delle rinomine tra due versioni
python mcport.py apply <cartella> --table renames.json --build ".\gradlew.bat compileJava --console=plain"
python mcport.py report <cartella>\mcport-build-N.log --table renames.json --project <cartella>
```

Uso nel ciclo degli errori, **sempre su una copia o un ramo git** del progetto già aggiornato alla versione target:
1. `apply` corregge da solo classi spostate, rinomine sicure (stesso elemento, stessa firma) e poche **regole
   guidate** verificate (`RULES` in `mcport.py`, es. `level.isClientSide` → `isClientSide()` dalla 1.21.11), solo
   sulle righe con errore, ricompilando finché migliora. Backup in `.mcport-backup\`, elenco modifiche in
   `mcport-changes.log` (rileggilo). Ogni esecuzione scrive log nuovi `mcport-build-<data>-<n>.log`; se la build
   si ferma prima del compilatore, `apply` stampa il blocco "What went wrong" (comando o dipendenze sbagliati).
2. `report` divide gli errori rimasti: firma cambiata (con vecchia e nuova firma), suggerimenti euristici **da
   verificare**, API del loader, classi rimosse, simboli sconosciuti. Da qui riparte il ciclo manuale.
3. Non tocca mixin, override in sottoclassi e cambi di logica.

Risultati: PowerKeys 1.21.8→1.21.11 da 39 a 8 errori; VS2 1.21.1→1.21.4 da 43 a 32 (Java) e da 67 a 60 (Kotlin),
senza modifiche sbagliate. Attenzione:
- una rinomina con firma cambiata non è la stessa API (1.21.4 `Entity.hurt` → `hurtClient`, ma il porting giusto
  era `hurtServer`): `apply` non la tocca;
- nemmeno stessa firma basta: `getMaxBuildHeight` → `getMaxY` è passata da escluso a incluso (vecchio = nuovo + 1).
  Questi casi stanno nella tabella `CAUTION` di `mcport.py`: **quando ne scopri uno nuovo, aggiungilo lì** con la fonte;
- con Kotlin, gli errori Java compaiono solo dopo che Kotlin compila: ripeti `apply` a ogni giro;
- una regola guidata entra in `RULES` solo se è codice equivalente in **ogni** contesto: `getMaxBuildHeight()` →
  `getMaxY() + 1` non lo è (sbagliata se il valore va a un metodo vanilla cambiato insieme, come
  `RandomPos.moveUpOutOfSolid`), quindi resta un avviso;
- su un porting dominato da API di librerie e da cambi di struttura (Mowzie's Mobs: Porting Lib, GeckoLib, render
  state) `apply` incide poco (1152 → 1138 errori): lì serve il rapporto (con il conteggio per file) e la delega
  delle correzioni in serie a `mc-mechanical-fixer`.
Funziona solo tra 1.14 e 1.21.11; per la 26.x non c'è il ponte intermediary.

## Riferimenti (leggi solo quelli che servono)

| File | Quando |
| --- | --- |
| `references/environment-and-testing.md` | sempre prima di compilare o testare: JDK, Gradle, cache, copie del modpack, GameTest, problemi noti |
| `references/loaders-and-versions.md` | ricognizione e piano: versioni chiave del modding, come funzionano Fabric, Quilt, Forge, NeoForge |
| `references/api-changes.md` | errori di compilazione dopo un cambio di versione (1.21.1→1.21.4, 1.21.8→26.2) |
| `references/neoforge-to-fabric.md` | porting da NeoForge/Forge a Fabric |
| `references/mixins.md` | mod con mixin: controllo statico, audit, conflitti noti nel modpack |
| `references/decompiled-jars.md` | non c'è il sorgente: rimappare e decompilare un jar Forge, NeoForge o Fabric |
| `references/mod-interactions.md` | difetti tra due mod, PowerKeys sui mob portati, portali, motori di rendering con Iris |

Porting da usare come esempio, su `github.com/Alexprox7`: `valkyrien-skies-eureka-fabric-1.21.4` (il più completo),
`immersive-portals-fabric-1.21.4-modpack-port`,
`rats-fabric-1.21.4`, `illagers-plus-fabric-1.21.4-unofficial` (da Forge 1.18.2 con sorgente),
`powerkeys` (stessa mod in 1.21.4/1.21.8/1.21.11/26.1.2/26.2).
