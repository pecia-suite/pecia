# Fonti dei dizionari

| File | Fonte | Licenza | Modifiche |
| --- | --- | --- | --- |
| `it_IT.aff`, `it_IT.dic` | Dizionario italiano per Hunspell (Turconi, Prina, Pescetti, LibreItalia), dal repository dei dizionari di LibreOffice | GPL-3.0 | nessuna |
| `en_US.aff`, `en_US.dic` | Dizionario inglese americano per Hunspell (SCOWL), dal repository dei dizionari di LibreOffice | licenza SCOWL (permissiva): da verificare | nessuna |
| `en_GB.aff`, `en_GB.dic` | Dizionario inglese britannico per Hunspell (Marco A. G. Pinto e altri), dal repository dei dizionari di LibreOffice | LGPL (dichiarata nel file): versione da verificare | nessuna |
| `es_ES.aff`, `es_ES.dic` | Dizionario spagnolo per Hunspell (progetto RLA-ES), dal repository dei dizionari di LibreOffice | GPL / LGPL / MPL: da verificare | nessuna |
| `it_trigrammi.json.gz` | Ricavato da `it_IT` con `strumenti/_sviluppo/costruisci_lm.py` | GPL-3.0 (come il dizionario da cui deriva) | generato |
| `it_frequenze.json.gz` | **FrequencyWords** di Hermit Dave (https://github.com/hermitdave/FrequencyWords), lista `content/2018/it/it_50k.txt`, ricavata dai sottotitoli di OpenSubtitles 2018 | **CC BY-SA 4.0** (compatibile in un solo verso con la GPL-3) | convertita in JSON; tolte le parole di una o due lettere. Conteggi identici all'originale (verificato il 29/11/2026 su tutte le 48.687 voci) |
| `irregolari_it.txt` | Scritto a mano per Pulisci | GPL-3.0 (parte di Pecia) | — |
| `parole.txt` | Lista personale dell'utente: nel repository resta vuota | — | — |
