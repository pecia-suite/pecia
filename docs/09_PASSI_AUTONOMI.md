# Sessione in autonomia · Rinnovo dell'interfaccia, passo 1: fondamenta

*Scritto il 02/12/2026 per una sessione di circa un'ora senza il curatore. Il piano completo è in `docs/11_PIANO_INTERFACCIA.md`; questa sessione ne fa il passo 1 (fondamenta), senza le scelte di gusto ancora aperte. Se questo file e `STATO.md` dicono cose diverse, vale `STATO.md`. (Il piano autonomo di prima, passi 6–8 della 0.3, è nella cronologia di git.)* **Fatto il 02/12/2026** (vedi `STATO.md`).

## 0. Subito, mentre il curatore è ancora davanti al Mac: tutti i permessi in anticipo

Prima di qualsiasi lavoro, fai **una volta ciascuna** tutte le operazioni che più avanti potrebbero chiedere un permesso, così il curatore risponde adesso e poi la sessione non si ferma. Digli in una riga che cosa sta per comparire e che può rispondere «Sì, non chiedere più» per i comandi del progetto.

1. **Mac sveglio** per tutta la sessione (`request_keep_awake`).
2. **Comandare Pecia**: `request_access` per `io.github.pecia-suite.pecia`. Se non arriva, fai tutto il resto e scrivi in `STATO.md` cosa non hai potuto provare nell'app.
3. **Rete per lo sviluppo**: in `app/`, `npm install --save-dev lucide-static` (le icone, licenza ISC; serve una volta sola per copiarle nel progetto).
4. **Le prove**: `prove/prova_tutto.sh` (passa già oggi: è il punto di partenza; lancialo in background, ci mette qualche minuto).
5. **Costruire l'app**: in `app/`, `npm run tauri build -- --debug --bundles app` (in background), poi `open -n app/src-tauri/target/debug/bundle/macos/Pecia.app` e chiudila con `osascript -e 'quit app "Pecia"'`.
6. **File di prova fuori dal repository**: crea e cestina una cartella vuota `~/Progetti/Pecia-prova` (`mkdir`, poi `/usr/bin/trash`); leggi `~/Library/Application Support/Pecia/` (lì ci sono le impostazioni da salvare prima della prova e rimettere alla fine).
7. **GitHub**: `git push --dry-run` per scoprire subito se servono credenziali.

Il **modo dei permessi** lo sceglie il curatore (non cambiarlo tu). Quando i sette punti sono passati, digli che può andare.

## Regole per questa sessione

- **Niente domande al curatore.** Le scelte tecniche con un'opzione standard le fai tu e le scrivi in `docs/07_DECISIONI.md`. Per le scelte di gusto prendi la più neutra e segnala «da confermare» in `STATO.md`.
- **Non cambiare i nomi segnati ★** nel glossario di `docs/11_PIANO_INTERFACCIA.md` (Crea pacchetto, Fissati, Verifica PDF, nomi degli strumenti…): restano quelli di oggi finché il curatore non risponde.
- **Non toccare** gli script in `strumenti/`, il formato del progetto e le scorciatoie (sono passi successivi).
- Dopo **ogni** sottopasso: `prove/prova_tutto.sh` passa, `STATO.md` aggiornato, commit e invio a `pecia-suite/pecia` dopo `git status` (nessun dato di clienti).
- Se un sottopasso si blocca: annulla le sue modifiche, scrivi in `STATO.md` cosa non va e passa al successivo.
- Tipografia curata: è un'app per chi fa tipografia. Stesso linguaggio dei Componenti e dell'avanzamento (accento, grigi, cifre tabellari).

## 1. Glossario (circa 10 minuti)

- Crea `docs/12_GLOSSARIO.md`: tabella italiano · inglese · termini da non usare · stato (`confermato` oppure `★ da confermare`). Parti dalla tabella del piano, poi passa `app/src/lib/testi.ts` e aggiungi i termini che mancano (libreria, anteprima, rapporto, cartella, componente, abbondanza, dorso, formato…).
- Applica in `testi.ts`, in italiano e inglese, **solo** i cambi non segnati ★: «Togli dalla libreria» → «Rimuovi dalla libreria», «Togli» dei componenti → «Disinstalla», «In lavorazione…» → «In corso», «Scegli un file nella libreria per attivare il pulsante» → «Seleziona un file». Le domande e gli avvisi che usano questi verbi si allineano.
- Aggiungi il file all'elenco in `docs/00_LEGGIMI.md`.

## 2. Icone (circa 20 minuti)

- `app/src/lib/Icona.svelte`: `<Icona nome="…" />`, SVG 16 px, tratto 1,5, `currentColor`, `aria-hidden`. Dentro **solo le icone usate**, copiate da `node_modules/lucide-static/icons/` (cambiare set dopo vorrà dire cambiare un file solo). Aggiungi Lucide (ISC) a `CREDITI.md`, in una sezione «Interfaccia».
- Pulsanti a icona, ognuno con `title` e `aria-label` (nome del comando; con la scorciatoia dove esiste già nei menu, per esempio «Aggiungi file… ⇧⌘O»):
  - libreria: nuova cartella, rimuovi (×), puntina (al posto dell'SVG fatto a mano), azioni (…);
  - «Aggiungi file…» e «Aggiungi cartella…» in fondo: **icona più testo** (sono le azioni principali per chi comincia; da confermare);
  - pannello: «‹ Strumenti» diventa icona ‹ più «Strumenti»; «Riprova» con icona;
  - risultato: «Mostra nel Finder» icona più testo;
  - barra in alto: impostazioni (ingranaggio).
- Tutto il resto resta com'è. Nessun pulsante che avvia un lavoro diventa solo icona.

## 3. Il «?» con la didascalia (circa 20 minuti)

- `app/src/lib/Aiuto.svelte` come nel piano (§3): cerchio grigio 14 px dopo l'etichetta; clic → piccola didascalia accanto (massimo 280 px, freccia verso il «?», fondo dei menu); si chiude con clic fuori, Esc o un altro clic sul «?»; una sola aperta alla volta; Tab e Spazio; `role="tooltip"` e `aria-describedby`.
- In `Opzioni.svelte`: l'`aiuto` delle righe va nel «?» accanto all'etichetta, **salvo** le righe con `aiuto_visibile: true` (nessuna per ora: il campo si legge ma gli script non lo mandano ancora) e salvo le righe `info`. Gli avvisi calcolati dall'interfaccia (carattere mancante, nome lungo del menu, colore scelto) restano visibili come oggi.
- Il testo d'introduzione dello strumento (`spec.testo`) va nel «?» accanto al titolo del pannello.
- Nell'elenco degli strumenti i sottotitoli restano (sono già brevi).
- Prova nel codice (svelte-check) e nell'app (sotto).

## 4. Prova nell'app vera e chiusura (circa 10 minuti)

- Ricostruisci Pecia.app. Salva `impostazioni.json`, `libreria.json` (e `recenti.json` se c'è) di `~/Library/Application Support/Pecia/`; metti una copia di `esempi/libro_esempio.pdf` e `copertina_esempio.pdf` con un `Prova.pecia` scritto a mano in `~/Progetti/Pecia-prova`, mettilo in `recenti.json` e aprilo da File › Apri recenti (vedi la memoria «Provare Pecia.app dal desktop»: dal fondo funzionano clic, menu e scrittura nei campi dopo un clic; non funzionano menu a tendina e finestre Apri/Salva).
- Da guardare: icone nella libreria e nel pannello, nomi al passaggio (`title`, se non si vede nello screenshot controlla con `app_ax_find`); Gabarit e Crea copertina con i «?»: clic → didascalia, Esc → si chiude, clic fuori → si chiude; testi nuovi («Rimuovi dalla libreria», «In corso»).
- Alla fine: impostazioni rimesse com'erano, cartella di prova nel Cestino (`/usr/bin/trash`), `app_release`.
- `STATO.md`: cosa è fatto, cosa provare per il curatore (passi concreti), cosa non provato, «da confermare» (icona più testo per Aggiungi, aspetto del «?» e della didascalia, scelta di Lucide), prossimo passo (struttura, passo 2: fonti con ruolo) e modello consigliato. Commit e invio.

## Non fare in questa sessione

- Rinominare gli strumenti o i comandi segnati ★.
- Scorciatoie nuove o Impostazioni › Scorciatoie (passo 4 del piano).
- La passata completa sui testi (passo 3 del piano) e i testi delle opzioni dentro gli script.
- Il passo 2 della struttura (fonti con ruolo).
