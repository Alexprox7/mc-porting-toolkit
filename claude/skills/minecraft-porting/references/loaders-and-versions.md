# Loader e versioni del modding

Ricerca del 16/12/2026. Le righe con fonte sono verificate su pagine ufficiali o recenti; le righe segnate
*(conoscenza generale)* vanno ricontrollate prima di basarci un piano.

## Le versioni che contano

| Versione | Perché conta | Loader dominante | Note per il porting |
| --- | --- | --- | --- |
| 1.7.10 | modpack storici enormi (es. GT New Horizons) *(conoscenza generale)* | Forge | Java 8, nomi MCP/SRG, coremod ASM: portare da qui è **riscrivere** |
| 1.12.2 | l'ultima prima del "Flattening"; moltissime mod tecniche e magiche *(conoscenza generale)* | Forge | 1.13 elimina ID numerici e metadata dei blocchi: anche qui quasi riscrittura |
| 1.14.4 | prima versione con **nomi Mojang ufficiali** pubblicati; Fabric e intermediary nascono in questo periodo *(conoscenza generale)* | Forge, Fabric | da qui in poi il ponte intermediary di `mcport renames` funziona |
| 1.16.5 | grande base di mod e modpack *(conoscenza generale)* | Forge, Fabric | |
| 1.17–1.18.2 | Java 16/17; altezza del mondo cambiata in 1.18 *(conoscenza generale)*. Dalla 1.17 i nomi Mojang sono **l'unico set supportato** da Forge/NeoForge in sviluppo ([NeoForge 2025](https://neoforged.net/news/2025-retrospection/)) | Forge | |
| 1.19.2 | molto usata per modpack *(conoscenza generale)* | Forge, Fabric | 1.19.3–1.19.4: registri, tab creativi, tipi di danno riscritti |
| **1.20.1** | **la versione Forge con più mod** (~15.700) e i modpack più grandi; la più usata in media sui server ([space-node](https://space-node.net/blog/best-minecraft-mods-2026), [GBTI](https://gbti.network/articles/what-is-the-most-used-version-of-minecraft-java/)) | Forge (e NeoForge 1.20.1, compatibile) | ultima versione in cui Forge e NeoForge sono quasi la stessa cosa |
| 1.20.2 | **nasce NeoForge** come mod separata; NeoForge passa ai nomi Mojang in tutto il codice ([NeoForge 1.20.2](https://github.com/neoforged/NeoForge/discussions/199)) | NeoForge | da qui una mod NeoForge non gira su Forge e viceversa |
| 1.20.5 / 1.20.6 | data component al posto dell'NBT degli item; Java 21 ([primer NeoForge](https://docs.neoforged.net/primer/docs/1.20.5)). Forge 1.20.6: nomi Mojang anche **in produzione** ([changelog Forge 50.0.0](https://maven.minecraftforge.net/net/minecraftforge/forge/1.20.6-50.0.6/forge-1.20.6-50.0.6-changelog.txt)) | NeoForge | grande salto di API |
| **1.21.1** | **la versione NeoForge con più mod** (~21.800), la scelta di default dei modpack 2026; più download NeoForge ([space-node](https://space-node.net/blog/best-minecraft-mods-2026), [GBTI](https://gbti.network/articles/what-is-the-most-used-version-of-minecraft-java/)) | NeoForge | sorgente tipica dei porting verso il modpack (Rustic Engineer, VS2) |
| 1.21.2–1.21.4 | render state, `setId`, definizioni item (vedi `api-changes.md`) | Fabric, NeoForge | **il target del modpack** |
| 1.21.5 / 1.21.6 | rendering e GUI riscritti *(conoscenza generale)* | | il salto più costoso per mod grafiche |
| 1.21.11 | **ultima versione offuscata**; `ResourceLocation` → `Identifier` ([NeoForge 2025](https://neoforged.net/news/2025-retrospection/), [Fabric](https://fabricmc.net/2025/12/05/12111.html)) | | ~8.300 mod NeoForge |
| 26.1 | **senza offuscamento**, nomi e parametri veri; Java 25; Fabric abbandona Yarn; Loom non rimappa; nessuna mod 1.21.11 gira senza ricompilare ([Fabric 26.1](https://fabricmc.net/2026/03/14/261.html), [NeoForge 26.1](https://neoforged.net/news/26.1release/)) | Fabric, NeoForge, Forge | |
| 26.3 | uscita il 15/09/2026; Loom 1.17, Gradle 9.6.0, Fabric Loader 0.19.5; Fabric API toglie `FuelRegistry`, `CompostingChanceRegistry` e i registri strippable/tillable/flattenable (→ `BlockTransformerHelper`) ([Fabric 26.3](https://fabricmc.net/2026/09/15/263.html)) | Fabric (più download) | |

## Come funzionano i loader

### Fabric

- **Non modifica il gioco con patch**: le mod cambiano Minecraft solo con **Mixin** (fork Fabric di Sponge Mixin),
  l'unico tipo di trasformazione supportato ufficialmente ([Fabric Loader](https://docs.fabricmc.net/develop/loader/)).
- **Fabric API** è una mod separata che aggiunge eventi (callback) e registri sopra il gioco.
- **Nomi**: fino alla 1.21.11 in produzione il gioco viene rimappato a **intermediary**, nomi stabili tra versioni
  (`class_1297` è sempre `Entity`). Dalla 26.1 non servono più mapping ([Fabric mappings](https://docs.fabricmc.net/develop/porting/mappings/)).
- **Access widener**: file che rende pubblici campi e metodi (equivalente degli access transformer di Forge).
- Metadati: `fabric.mod.json`. Build: **Loom** (Fabric Loom o Architectury Loom).
- Aggiorna rapidamente a ogni versione: le mod Fabric esistono per quasi tutte le versioni dalla 1.14.

### Quilt

- Fork di Fabric: **carica la maggior parte delle mod Fabric**, non il contrario; non carica mod Forge/NeoForge
  ([switchblade](https://www.switchbladegaming.com/minecraft/quilt-vs-fabric/)).
- Una fonte dice che dalla 26.1 le librerie (QSL, Quilted Fabric API) sono ritirate e resta solo il loader; altre
  fonti non concordano. Per il porting: trattare una mod Quilt come una mod Fabric con metadati `quilt.mod.json`.

### Forge (MinecraftForge)

- **Patcha il codice di Minecraft** (patch binarie applicate al gioco) e aggiunge un **event bus** con priorità e
  le **capability** per dati e inventari su entità, blocchi, item *(conoscenza generale)*.
- **Access transformer** per aprire campi e metodi; creano un jar di Minecraft specifico del progetto.
- **Nomi**: in sviluppo nomi Mojang dalla 1.17; in produzione nomi SRG fino alla 1.20.4, nomi Mojang dalla 1.20.6.
- Metadati: `META-INF/mods.toml`. Ancora vivo e aggiornato fino alla 26.x, ma con meno mod di NeoForge sulle versioni
  recenti.

### NeoForge

- **Fork di Forge** nato nel luglio 2023 per una divisione del team (non per motivi tecnici)
  ([NeoForge 2023](https://neoforged.net/news/2023-retrospection/)).
- Su **1.20.1** è quasi identico a Forge (stessi pacchetti `net.minecraftforge`). Dalla **1.20.2** è un loader
  separato: pacchetti `net.neoforged`, nomi Mojang ovunque, API modernizzate (rete, capability riscritte,
  data attachment) *(dettagli API: conoscenza generale)*.
- Metadati: `META-INF/neoforge.mods.toml` (dalla 1.20.5; prima `mods.toml`) *(conoscenza generale)*. Build:
  ModDevGradle o NeoGradle.
- Pubblica una **guida di porting (primer) per ogni versione** in [docs.neoforged.net/primer](https://docs.neoforged.net/primer/docs/1.20.5):
  è la fonte migliore per i cambi di Minecraft tra versioni, anche per chi porta su Fabric (i nomi sono gli stessi).

## Cosa significa per un porting verso 1.21.4 Fabric

1. Le API di Minecraft hanno **gli stessi nomi Mojang** in Forge, NeoForge e Fabric (con mapping ufficiali): la parte
   "versione" del porting è indipendente dal loader. `mcport renames` vale per tutti.
2. La parte "loader" è diversa: patch + eventi + capability (Forge/NeoForge) contro mixin + callback Fabric API
   (vedi `neoforge-to-fabric.md`).
3. Sorgenti 1.20.1 Forge e 1.21.1 NeoForge sono le più comuni: sono quelle da cui aspettarsi più backport.
4. Per lo storico dei cambi versione per versione, i primer NeoForge sono il riferimento: leggi quello di ogni
   versione attraversata.
5. Alternative al porting (mod di compatibilità, non nel modpack): Sinytra Connector (Fabric su NeoForge), Kilt (Forge
   su Fabric, molto sperimentale).
