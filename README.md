# mc-porting-toolkit

> **English:** tools for porting Minecraft Java mods between versions and loaders with Claude Code: a skill, six
> subagents, a script that finds and applies safe renames (`mcport.py`), and a kit of mixin checks and in-game tests.
> Born from real ports to 1.21.4 Fabric. Documentation is in Italian.

Strumenti per portare mod di Minecraft Java da una versione o da un loader all'altro, pensati per lavorare con Claude
Code. Nascono da porting veri verso **1.21.4 Fabric**: Valkyrien Skies 2 + Eureka, Immersive Portals, Rats, Icy's Better
Horses, Mowzie's Mobs, Illagers+ e altri otto porting privati.

## Cosa c'è

| Parte | Cosa fa |
|---|---|
| [`claude/skills/minecraft-porting/`](claude/skills/minecraft-porting/SKILL.md) | la skill: flusso a fasi, regole di sicurezza, tabelle dei cambi di API già scoperti, mixin, da NeoForge a Fabric |
| `claude/agents/` | sei subagenti per il lavoro meccanico: ricerca delle fonti, firme, log di build, correzioni in serie, mixin, test. Usano gli alias `sonnet` e `haiku`, con l'effort già impostato |
| `mcport.py` | trova le rinomine tra due versioni, applica quelle sicure e riassume gli errori rimasti |
| [`testkit/`](testkit/README.md) | controlli statici dei mixin e test automatici in gioco, anche in una copia del modpack |
| `tests/` | test di `mcport.py` e di `check_traps.py` |

`mcport.py` e gli script Python si possono usare anche senza Claude.

## Installazione

Servono Python 3, un JDK 21 in `JAVA_HOME` e, per gli script `.sh` su Windows, Git Bash. Nessuna libreria Python.

La skill cerca gli strumenti in `$HOME/mc-porting-toolkit`, quindi clona il repository lì:

```bash
git clone https://github.com/Alexprox7/mc-porting-toolkit "$HOME/mc-porting-toolkit"
mkdir -p ~/.claude/skills ~/.claude/agents
cp -r "$HOME/mc-porting-toolkit/claude/skills/minecraft-porting" ~/.claude/skills/
cp "$HOME/mc-porting-toolkit/claude/agents/"*.md ~/.claude/agents/
```

Poi adatta al tuo PC `references/environment-and-testing.md` nella skill: descrive il computer su cui è nata.
`<cartella-porting>` nei testi è la cartella dove tieni i tuoi porting.

In Claude Code chiedi, per esempio: *"porta questa mod da NeoForge 1.21.1 a Fabric 1.21.4"*. Claude prepara prima un
piano scritto e aspetta la tua approvazione.

## Guida rapida a `mcport.py`

```bash
python mcport.py detect <progetto>                      # loader, versione, nomi Yarn o Mojang, Java, mixin
python mcport.py fetch 1.21.1 1.21.4                    # scarica i mapping dalle fonti ufficiali
python mcport.py renames 1.21.1 1.21.4 -o renames.json  # tabella delle rinomine
python mcport.py apply <progetto> --table renames.json --build ".\gradlew.bat compileJava --console=plain"
python mcport.py report <log di build> --table renames.json --project <progetto>
```

- **`apply` modifica i file**: usalo su una copia o su un ramo git. Fa un backup in `.mcport-backup/` e scrive ogni
  modifica in `mcport-changes.log`. Con `--dry-run` prova senza scrivere.
- Applica solo rinomine con stesso elemento e stessa firma, e solo dove il compilatore segnala un errore.
- `report` raccoglie il resto: firme cambiate, classi rimosse, trappole note, cose da controllare in gioco.

## Dopo la compilazione

Un mixin che compila può comunque non funzionare. Nell'ordine:

1. `static_all.sh <progetto>`: tutti i controlli senza avviare il gioco, in pochi secondi;
2. `mixin-audit/`: mod di test che carica tutte le classi bersaglio e segnala i mixin rotti;
3. `functional-test/`: modello di test in gioco con screenshot;
4. `prepare-prod.sh` e `make_test_instance.ps1`: copie di prova del modpack. L'istanza vera viene solo letta;
5. `run_modpack.sh`: un comando solo per copia, avvio e risultato del test nel modpack.

Se la mod non ha il sorgente (e la licenza ti permette di lavorarci), parti da `testkit/decompiled/` e da
[`decompiled-jars.md`](claude/skills/minecraft-porting/references/decompiled-jars.md).

## Cosa aspettarsi

| Porting | Errori prima → dopo `apply` |
|---|---|
| PowerKeys 1.21.8 → 1.21.11 | 39 → 8 |
| Valkyrien Skies 2 1.21.1 → 1.21.4 (Java / Kotlin) | 43 → 32 / 67 → 60 |
| Mowzie's Mobs 1.21.1 → 1.21.4 | 1152 → 1138 |
| Rats 1.21.1 → 1.21.4 | 2472 → 2442 |

Toglie la parte noiosa, non il porting: se sono cambiati la struttura o il rendering, il lavoro resta manuale.

## Novità del 25/12/2026

- `check_log.sh`: trova i mixin rotti che i test verdi non vedono; `run_modpack.sh` lo usa da solo e avvisa se le mod sono cambiate.
- `mixincheck.py --mods`: controlla i mixin sulle altre mod contro i jar veri del modpack.
- `static_all.sh`: tutti i controlli statici in un comando, in circa 30 secondi. `logsum.py`: avvisi ed errori di un log contati.
- `MobTest` (`init_gametest.py --mobs`): prova in gioco le mosse dei mob da una tabella.
- Lezioni di altri quattro porting; note contraddittorie sui mob cavalcati corrette.

## Novità del 22/12/2026

- Lezioni di altri cinque lavori: jar senza sorgente, difetti che nascono tra due mod, mod con motore di rendering proprio.
- `check_traps.py` e `check_clash.sh`: trovano subito errori che prima uscivano solo nel modpack completo.
- Indicazioni per **Opus 5.6 e Sonnet 5.6**. Gli alias li usano da Claude Code 2.1.354 in poi (`claude update`).

## Limiti

- `renames` funziona dalla 1.14 alla 1.21.11, non con la 26.x.
- `apply` non tocca i mixin, gli override nelle sottoclassi e i cambi di logica.
- Il kit di test è per Fabric e usa le cache locali di Gradle e Loom; gli script sono provati su Windows; su Linux solo gli aiuti comuni.

## Mapping di Mojang

I mapping **non sono inclusi**, perché non si possono ridistribuire. `fetch` li scarica dai server ufficiali di Mojang e
Fabric nella cartella `mappings/`, esclusa da git: non caricarla da nessuna parte.

## Licenza

MIT (vedi `LICENSE`). Progetto non affiliato a Mojang, Microsoft, Anthropic o agli autori delle mod citate.
