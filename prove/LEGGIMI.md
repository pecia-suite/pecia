# prove

Prove automatiche di Pecia sui file inventati di `/esempi`. Le uscite vanno in `prove/uscite/` (esclusa da git).

- `prova_tutto.sh` — lancia tutte le prove, una dopo l'altra, e si ferma alla prima che fallisce:
  1. `prova_testo.sh`: Pulisci e Conta parole sul manoscritto d'esempio (da terminale, senza l'app)
  1b. `prova_copertine.sh`: Crea copertina, ogni famiglia con ogni stampatore, con un provino PDF; e `prova_illustrazione.sh`: la famiglia Illustrazione con disegni inventati (tratto su carta, tocco di colore, illustrazione a colori, PNG trasparente, dipinto), controlla fondo, colore del titolo e avvisi, con un provino PDF
  2. `cargo test` nel nucleo (`app/src-tauri`): il ponte che legge le opzioni (`--spec`) e avvia gli strumenti, con i messaggi d'errore in italiano e il rispetto del file originale
  3. controllo del codice dell'interfaccia (`npm run check`); e `prova_colore.sh`: le tabelle dei profili di stampa e i conti del selettore colore (`app/src/lib/colore.ts`, con Node) confrontati con LittleCMS, più il ritocco istantaneo dell'anteprima
  4. `prova_pacchetto.sh`: Pecia.app copiata a parte e usata con una cartella personale vuota, senza uv né repository (come un Mac nuovo); controlla anche che l'app non si modifichi usandola. Si salta se l'app non è stata costruita

- `prova_prima_dopo.py` — quando si riscrive uno script: confronta i file prodotti dalla versione di un commit e da quella di oggi sullo stesso esempio, e controlla che lo script racconti l'avanzamento. Esempio: `app/python/incluso/bin/python3.13 prove/prova_prima_dopo.py HEAD mockup.py libro_esempio.pdf "doppie=4"`

Da lanciare dopo ogni modifica: `prove/prova_tutto.sh`. Serve prima `app/python/prepara.sh` (una volta).

**Non coperto**: il trascinamento dei file e l'aspetto grafico (vanno guardati a mano), la resa con Blender (arriva con la tappa 0.4).
