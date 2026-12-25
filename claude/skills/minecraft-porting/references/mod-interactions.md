# Interazioni tra mod

## Un difetto che nasce tra due mod

Fonte: navi VS2 nei portali di Immersive Portals (22/12/2026).

1. **Caso nudo**: un test che usa solo la mod B e fa la stessa operazione (cambio dimensione VS2 senza portale), lanciato con
   il jar vecchio e con quello nuovo. Così si è scoperto che VS2 perdeva modifiche anche senza portali.
2. **Chi possiede lo stato in quel tick?** Ordine delle iniezioni, liste modificate mentre si scorrono, mappe dei chunk
   sostituite sul client, passeggeri da rispedire al client dopo qualche tick.
3. **Correggi dove sta il difetto**; nel codice di ponte resta solo ciò che nasce dall'incontro. Toccare l'altra mod richiede
   il sì dell'utente.
4. La prova finale è il modpack completo: due difetti su questo lavoro sono usciti solo lì.

## Immersive Portals e le entità portate

- Cambia dimensione con `remove(CHANGED_DIMENSION)` e una copia con lo stesso UUID: un override di `remove` che libera
  registri o contatori deve escludere quel motivo. Togliersi dal branco o dal padrone invece va bene.
- Mob a più parti: le parti non devono passare da sole. Mob alti: serve spazio sotto l'uscita di un portale a pavimento.
- Alcuni mob vietano il cambio di dimensione di proposito (boss di Rats): non è un difetto.

## PowerKeys sui mob portati (senza modificare PowerKeys)

| Mob nell'originale | Schema | Esempi |
| --- | --- | --- |
| già cavalcabile, con fisica e tasti propri | tag `powerkeys:native_mounts` nel jar del port; la Sella Universale doma, sella e fa salire | draghi, 5 dinosauri |
| non cavalcabile | movimento di PowerKeys, attacchi originali con `MountCompat`: clic destro secondo la distanza, tasto speciale scorre le mosse | Illagers+, mod di illager, un dinosauro |

- PowerKeys ferma l'IA: le mosse girano nel `tick` del mob, non nei goal. `tickRidden` deve chiamare `super`.
- Prova **ogni mossa di ogni mob**: danno al bersaglio, nessun danno a chi cavalca, padrone e compagni, evocati alleati.
- Il server rifiuta i movimenti dentro i blocchi: un mob `noPhysics` va reso solido mentre è cavalcato. Una spinta data dal
  server va mandata al cavaliere con `ClientboundSetEntityMotionPacket` da `END_SERVER_TICK`: `hurtMarked = true` nel modpack non basta.
- Compat caricata solo se PowerKeys c'è; il suo jar solo `modCompileOnly`.

## Motori di rendering propri (GPU, skinning) con Iris

Fonte: un motore proprio (20/12/2026).

- Prima di tradurre, scrivi la tabella delle fasi: evento di NeoForge → `WorldRenderEvents` di Fabric.
- Tieni il percorso di riserva su CPU della mod e **scrivi nel log quale percorso è attivo**: in sviluppo e con Iris può essere
  diverso (`skinnedFeedback` falso in sviluppo, vero nel modpack).
- Il percorso con Iris si verifica solo nella copia del modpack con shader attivi, guardando le immagini.

### Distant Horizons e generatori modificati (25/12/2026)

- Con `SURFACE_THEN_CHUNKS` l'orizzonte veloce legge `RandomState.router().finalDensity()` senza passare dal generatore: un mixin sul generatore
  lì non si vede. In 3.5.0: `DhRoughSurfaceHeightFinder` (altezze) e `DhRoughSurfaceBlockFinder` (blocchi); in 3.4.1 classi diverse.
- Un mixin rotto su una classe di DH non manda in crash: la sua coda riprova all'infinito, l'orizzonte resta vuoto e il registro cresce (1 GB).
  Nel gametest cercare "tick loop, error". In un `@Inject` i parametri `@Local` vanno **dopo** `CallbackInfo`.
- Nei test: visuale di 5-8 chunk, altrimenti DH aspetta i chunk vicini. Dopo `renderDistance().set(n)` serve `broadcastOptions()`.
