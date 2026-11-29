# prove

Prove automatiche di Pecia sui file inventati di `/esempi`. Le uscite vanno in `prove/uscite/` (esclusa da git).

- `prova_tutto.sh` — lancia tutte le prove, una dopo l'altra, e si ferma alla prima che fallisce:
  1. `prova_testo.sh`: Pulisci e Conta parole sul manoscritto d'esempio (da terminale, senza l'app)
  2. `cargo test` nel nucleo (`app/src-tauri`): il ponte che legge le opzioni (`--spec`) e avvia gli strumenti, con i messaggi d'errore in italiano e il rispetto del file originale
  3. controllo del codice dell'interfaccia (`npm run check`)
  4. `prova_pacchetto.sh`: Pecia.app copiata a parte e usata con una cartella personale vuota, senza uv né repository (come un Mac nuovo); controlla anche che l'app non si modifichi usandola. Si salta se l'app non è stata costruita

Da lanciare dopo ogni modifica: `prove/prova_tutto.sh`. Serve prima `app/python/prepara.sh` (una volta).

**Non coperto**: il trascinamento dei file e l'aspetto grafico (vanno guardati a mano), la resa con Blender (arriva con la tappa 0.3).
