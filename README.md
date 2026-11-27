# Devon (Razor) - Watch Face (Wear OS 5, Watch Face Format v2)
Watchface personale per Xiaomi Watch 2 Pro con nastri meccanici in stile Devon (uso personale).

Cosa mostra:
- **finestra ORE**: nastro orizzontale delle ore (24 h) che scatta all'ora piena; a sinistra l'ora precedente
- **finestra MINUTI**: due rulli verticali, decine e unità, che scattano ogni minuto
- **nastro grande a destra**: l'ora successiva, seguito del nastro delle ore
- **nastri diagonali in alto**: la decina successiva (sinistra) e le unità successive (destra) dei minuti
- **nastro diagonale vicino alla data**: decina precedente e unità precedente dei minuti, scorre verso il basso
- **nastro sottile 00–60**: i secondi, in scorrimento continuo sotto la cornice fissa
- data in italiano (lingua dell'orologio), batteria, passi
- modalità always-on: solo ore e minuti, luminosità ridotta

Gli scatti hanno un piccolo effetto a molla (mezzo secondo all'inizio del minuto).

## Come è fatta
I numeri dei nastri stanno sotto un "coperchio" (`cover.png`) con le finestre bucate, come in un
orologio meccanico: si vedono solo attraverso le finestre.

- `tools/clean.py`, `tools/round.py`: pulizia dell'immagine originale (numeri e scritta RAZOR tolti,
  vecchio telaio sostituito, lunetta circolare). Il risultato è in `tools/src/`.
- `tools/gen.py`: genera la grafica in `res/drawable` e `res/raw/watchface.xml`
- `tools/preview.py [HH:MM:SS]`: disegna l'anteprima (`preview.png`) leggendo il file XML

```
python3 tools/gen.py && python3 tools/preview.py
```
Font: Liberation Sans Narrow Bold (licenza SIL Open Font License).

## Build e installazione
Ogni push su `main` avvia GitHub Actions, che compila l'APK e lo pubblica sul ramo `apk` (`devon.apk`).
La chiave di firma è fissa (`app/debug.keystore`): gli aggiornamenti si installano con `adb install -r devon.apk`.
