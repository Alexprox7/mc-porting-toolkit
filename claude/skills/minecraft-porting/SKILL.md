---
name: minecraft-porting
description: Porting di mod Minecraft Java tra versioni (es. 1.21.1→1.21.4, 26.x→1.21.4) e tra loader (NeoForge/Forge→Fabric) per un modpack Fabric (target abituale 1.21.4). Usala prima di iniziare o riprendere qualunque porting, backport, aggiornamento di versione, analisi di portabilità, correzione di errori di compilazione dopo un cambio di versione, o test di una mod portata nel modpack. Contiene regole di sicurezza, flusso a fasi, ambiente del PC, tabelle di cambi API già scoperti e procedure di test.
---

# Porting di mod Minecraft

Rispondi e documenta in **italiano**. Il target abituale è **Minecraft 1.21.4, Fabric Loader 0.17.0, Fabric API
0.119.3**, nomi Mojang, modpack in un'istanza Prism Launcher.

## Regole che non si negoziano

1. **Mai modificare l'istanza Prism** dell'utente (mod, config, mondi) né i progetti precedenti in
   `<cartella-porting>`. Ogni porting ha la **sua cartella** lì dentro. I jar nell'istanza vera li installa l'utente.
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
6. Licenze: mod GPL derivate → mantenere LICENSE/NOTICE, nome "unofficial", nessun logo ufficiale.
7. L'utente gioca dall'istanza mentre lavori: file recenti lì dentro possono essere suoi.

## Flusso

1. **Ricognizione**: trova le fonti (tutte le versioni e i loader pubblicati, fork aggiornati, rami di sviluppo).
   Scegli la sorgente con l'ordine qui sotto. Clona in `reference\` (sola lettura).
2. **Piano** (`PORTING_PLAN.md`): sorgente scelta e perché, differenze tecniche previste (parti dalle tabelle in
   `references/`), rischi con le mod del modpack (Sodium, Iris+Complementary, Distant Horizons, C2ME, VMP, Carry On),
   fasi, matrice di test, decisioni richieste. **Stop: approvazione.**
3. **Compilazione**: aggiorna build e dipendenze, poi ciclo errori (vedi "Ciclo degli errori").
4. **Mixin**: dopo che compila, controllo statico e audit a runtime (`references/mixins.md`). Il compilatore non li
   verifica, e **un mixin che compila non vuol dire che funzioni**: nel porting di Mowzie's Mobs Porting Lib
   compilava pulito ma aveva mixin rotti a runtime, due crash e hook spariti in silenzio.
5. **Test**: sviluppo (`runClient`), poi copia del modpack con test automatici (Fabric Client GameTest), poi prova
   in gioco dell'utente. **Prima guarda se il progetto ha già una sua suite** (Rats: selftest lato server e "scene"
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

Senza sorgente: decompila il jar, se la licenza lo permette. Jar NeoForge 1.20.5+ e 26.1+ hanno
già nomi Mojang; jar Fabric 1.21.x hanno nomi intermediary (`class_1234`) da rimappare.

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

Kit di test e helper: `$HOME/mc-porting-toolkit/testkit/` (vedi il suo
`README.md`): mixincheck, controlli di `@Shadow`/`@Local`/access widener, audit dei mixin a runtime, modello di
test funzionale, copie del modpack, conversione delle ricette 1.21.2 e dei modelli degli oggetti 1.21.4.

## Delega ai subagenti

Tu (la conversazione principale) tieni le decisioni: scelta della sorgente, piano, cambi di logica e di
semantica, mixin da ridisegnare, cause dei crash, distinguere un bug del test da un bug della mod, tutto ciò che
l'utente deve approvare. Il lavoro meccanico e i log lunghi vanno ai subagenti (definiti in `~/.claude/agents/`),
che costano meno e non riempiono la conversazione:

| Agente | Modello | Quando |
| --- | --- | --- |
| `mc-source-scout` | Sonnet | ricognizione: versioni pubblicate, fork, rami, licenza, dipendenze |
| `mc-signature-lookup` | Haiku | firme reali con javap, sostituti di API sparite, tabella `renames` |
| `mc-build-triage` | Haiku | compilare e riassumere un log di errori lungo |
| `mc-mechanical-fixer` | Sonnet | applicare una regola già decisa in molti file (sostituzioni, `mcport apply`, JSON) e ricompilare |
| `mc-mixin-checker` | Sonnet | controllo statico dei mixin con verifica di ogni segnalazione |
| `mc-test-runner` | Sonnet | lanciare audit, gametest e copie del modpack e riassumere i log |

Regole di delega:
- Dai all'agente tutto il contesto che serve (cartella, versione, comando di build, regola esatta): non vede questa
  conversazione.
- Lancia in parallelo gli agenti indipendenti (per esempio `mc-signature-lookup` su gruppi diversi di simboli).
- Il rapporto di un agente non è una prova: controlla il diff di `mc-mechanical-fixer` e rileggi gli estratti dei
  log prima di riferire all'utente.
- Non delegare la decisione su come risolvere un cambio di API: la regola la scrivi tu, l'agente la applica.
- Un agente che lavora da più di ~15 minuti senza rapporto è probabilmente bloccato (Icy's Better Horses:
  `mc-mixin-checker` fermo 3 ore): controllalo, fermalo con TaskStop e lancia tu il comando in primo piano. I
  controlli statici del testkit durano secondi: per un solo progetto lanciarli direttamente costa meno di un agente.

## Script `mcport.py`

In `$HOME/mc-porting-toolkit/` (stato e limiti: `README.md`). Solo `apply` modifica
i progetti.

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

Porting da usare come esempio, su `github.com/Alexprox7`: `valkyrien-skies-eureka-fabric-1.21.4` (il più completo),
`immersive-portals-fabric-1.21.4-modpack-port`, `rats-fabric-1.21.4`, `icys-better-horses-fabric-1.21.4-unofficial`,
`powerkeys` (stessa mod in 1.21.4/1.21.8/1.21.11/26.1.2/26.2).
