# Porting senza sorgente

Fonte: tre porting privati (Forge 1.20.1, Fabric 1.21.1, NeoForge 1.21.1), dicembre 2026. Strumenti: `testkit\decompiled\`.

## Prima la licenza

Cerca un sorgente pubblico anche nei fork. Se non c'è, leggi il LICENSE dentro il jar. **All Rights Reserved**: solo uso privato,
mai jar o sorgente in luoghi pubblici; se vieta la decompilazione o la modifica serve il permesso scritto dell'autore, e
vale solo per ciò che dice. Contenuti cifrati si copiano così come sono e si leggono con il loro lettore: mai estrarli.

## Quale jar

La versione più vicina al target, stesso loader se c'è. `mcport.py detect` non serve: guarda i nomi nel jar.

| Jar | Nomi | Come arrivare ai nomi Mojang |
| --- | --- | --- |
| NeoForge 1.20.5+, qualunque 26.1+ | già Mojang | decompila e basta |
| Fabric fino a 1.21.11 | intermediary (`class_1234`, `method_5678`) | progetto Loom della **versione del jar** con `officialMojangMappings()` e `modCompileOnly files('<jar>')`: il jar rimappato sta in `.gradle/loom-cache/remapped_mods` |
| Forge 1.17–1.20.1 | SRG (`m_123_`, `f_123_`), classi già Mojang | decompila, `overrides.py <sorgenti>`, poi `srg2moj.py <mcp_config.zip> <client.txt Mojang> <sorgenti>` |

`srg2moj.py` riporta i nomi mancanti: devono essere zero o spiegati. Provato su un solo jar (64.225 nomi, 9.212 sostituzioni, 0 mancanti).
- `mcp_config` e `client.txt` della **stessa versione** del jar. Riscrive i file sul posto: usalo su una copia.
- Non copre i nomi `func_`/`field_` (1.16 e precedenti) e lascia i parametri `p_123_`.
- `overrides.py` va lanciato prima, perché riconosce i metodi dal nome SRG. Vede solo le firme su una riga e può segnare metodi
  che non ridefiniscono nulla: decide il compilatore.

## Decompilare

Vineflower 1.10.1 o successivo, con le librerie della mod nel classpath (`-e=`): senza, perde i generici. Artefatti da cercare:

| Artefatto | Rimedio |
| --- | --- |
| nei mixin `(Target)this` senza `(Object)` | `fix_mixin_casts.py <sorgenti>` |
| nomi intermediary o SRG rimasti nelle stringhe dei mixin | `check_traps.py`, poi javap |
| `@Override` mancanti: un metodo vanilla cambiato non viene più ridefinito, in silenzio | `overrides.py` (SRG) prima di rinominare |
| generici persi, variabili duplicate negli `switch`, record pattern rotti | a mano |
| metodo non decompilato | `javap -c` e riscrittura; annotalo nel piano |

Tieni il decompilato intatto in `reference/` e lavora su una copia: serve per capire se un errore viene dal port.

## Poi

1. `mcport apply` serve nel primo giro (una libreria: 524 → 242 errori), il resto è a mano.
2. Confronta l'elenco dei file **non** `.class` del jar originale con quello del port.
3. Difetti dell'originale: correggili solo se sicuri, uno per uno nel CHANGELOG. Cerca stato di gioco nei campi degli `Item`
   (condiviso da tutti i giocatori), dati scaricati dalla rete all'avvio, chiavi NBT diverse tra scrittura e lettura.
