# Sessione in autonomia · La notte del 3 dicembre 2026

*Scritto il 03/12/2026 per una sessione lunga, tutta la notte, senza il curatore. Si fanno quanti più passi possibile, in ordine, finché la sessione lo permette. Se questo file e `STATO.md` dicono cose diverse, vale `STATO.md`. Il piano autonomo di prima (rinnovo dell'interfaccia, passo 1) è fatto ed è nella cronologia di git.*

**Lo spirito.** Domattina il curatore deve trovare Pecia **riconoscibile**, ma con tante cose fatte, provate e da rifinire solo con il suo parere: un'evoluzione, non una rivoluzione. Meglio dieci passi piccoli finiti e provati che uno grande a metà.

## 0. Subito, mentre il curatore è ancora davanti al Mac: tutti i permessi in anticipo

Prima di qualsiasi lavoro, fai **una volta ciascuna** le operazioni che più avanti potrebbero chiedere un permesso, così il curatore risponde adesso e la notte non si ferma. Digli in una riga cosa sta per comparire e che per i comandi del progetto può rispondere «Sì, non chiedere più».

1. **Mac sveglio** per tutta la sessione: `request_keep_awake` (tool `mcp__ccd_host__request_keep_awake`, da caricare con ToolSearch).
2. **Comandare Pecia**: `request_access` per `io.github.pecia-suite.pecia` (vedi la memoria «Provare Pecia.app dal desktop»).
3. **Le prove**: `prove/prova_tutto.sh`, in background (è il punto di partenza: deve passare).
4. **Costruire l'app**: in `app/`, `npm run tauri build -- --debug --bundles app`, poi `open -n app/src-tauri/target/debug/bundle/macos/Pecia.app` e chiudila con `pkill -f "bundle/macos/Pecia.app"`.
5. **File di prova fuori dal repository**: crea e cestina `~/Progetti/Pecia-prova` (`mkdir`, poi `/usr/bin/trash`); copia `~/Library/Application Support/Pecia/{impostazioni,libreria}.json` nella cartella provvisoria della sessione (si rimettono a fine notte).
6. **Strumenti di misura**: `du -sh` sul pacchetto, `npx vite build` in `app/` (peso dell'interfaccia).
7. **GitHub**: `git push --dry-run`.
8. **Un aiutante** (Agent con modello economico) che risponde «ok»: così il permesso di avviarne è chiesto adesso.

Il **modo dei permessi** lo sceglie il curatore: non cambiarlo. Quando tutto è passato, digli che può andare a dormire.

## Regole per tutta la notte

- **Niente domande.** Le scelte tecniche le fai tu e le scrivi in `docs/07_DECISIONI.md`. Per le scelte di gusto prendi la più neutra e standard e scrivila tra i «da confermare» di `STATO.md`.
- **Non cambiare i nomi segnati ★** nel glossario (`docs/12_GLOSSARIO.md`): restano quelli di oggi finché il curatore non risponde.
- **Non toccare**: dati di clienti (mai), il formato `.pecia` oltre a campi in più compatibili (nessuna versione 3), le impostazioni vere del curatore (solo copia e ripristino), le operazioni che cambiano il repository su GitHub (impostazioni, release, cancellazioni, cronologia).
- **Gli script in `strumenti/`** si possono toccare solo nei passi che lo dicono, e sempre con la prova prima/dopo sui file di `esempi/` (stessi risultati).
- **Dopo ogni passo** (anche a metà di un passo grande, appena c'è un pezzo che funziona): `prove/prova_tutto.sh` passa; prova nell'app vera dove il passo cambia l'interfaccia (ricostruisci, guarda, clicca); `STATO.md` aggiornato; commit e invio a `pecia-suite/pecia` dopo `git status`.
- **Se un passo si blocca** (più di un'ora senza venirne a capo, o le prove non tornano): annulla le sue modifiche con git, scrivi in `STATO.md` cosa non va e passa al successivo.
- **Contesto lungo**: appena un passo è chiuso e inviato, sei libero di continuare; `STATO.md` deve sempre permettere di ripartire da zero se la sessione si ferma.
- **Aiutanti economici** per i lavori meccanici grandi (tradurre i testi in inglese, cercare nei file, aggiornare elenchi): Agent con modello `haiku` o `sonnet`. Il giudizio (gusto, gerarchia, cosa togliere) resta a te.
- **Qualità**: tipografia curata, stile Lightroom (libreria a sinistra, anteprima al centro, strumenti a destra), messaggi d'errore in italiano semplice con cosa fare, valori predefiniti neutri. Regole dei testi in `docs/11_PIANO_INTERFACCIA.md` §1.

## I passi, in ordine

Prima quelli che si gestiscono bene da soli, poi quelli più delicati. Stime indicative.

### 1. Pannello degli strumenti (piano interfaccia, passo 2) · ~1 ora
- Etichette corte, aiuti dei campi nel «?» (già quasi tutto), sezioni con titolo, una colonna, righe che compaiono solo quando servono.
- Impostazioni e Componenti con meno parole (niente prima persona di Pecia dove basta lo stato: «Trovato nei Download», «Ripresa automatica»).
- Prova nell'app: Pulisci, Gabarit, Crea copertina, Impostazioni › Componenti.

### 2. Testi di tutta l'app (piano interfaccia, passo 3, parte dell'interfaccia) · ~1 ora
- Passata completa su `app/src/lib/testi.ts`, italiano e inglese, con le regole del §1 e il glossario: un termine per ogni cosa, stessa azione = stesso verbo, unità scritte sempre nello stesso modo («140 × 210 mm», spazio fine dove serve), errori «cosa è successo + cosa fare».
- Le parole fisse in italiano dentro i componenti (per esempio «Aiuto: …» in `Opzioni.svelte`) passano in `testi.ts` e diventano bilingui.
- Aggiorna il glossario con i termini nuovi (stato «confermato» solo se non sono nomi; i nomi nuovi ★).
- `prove/prova_glossario.py` deve passare.

### 3. Coerenza visiva, gerarchia, UX · ~1–2 ore
- Un giro su tutta l'interfaccia con gli occhi di un grafico editoriale: gerarchia dei titoli (libreria, anteprima, pannello), spaziature su una scala sola, allineamenti, grigi e accento usati sempre con lo stesso significato, stati vuoti, errori e «in corso» uguali ovunque, focus da tastiera visibile, cifre tabellari dove ci sono numeri.
- Variabili CSS: ogni colore e misura ripetuti diventano una variabile in `app.css` (togli i colori scritti a mano, come quelli dei pallini delle operazioni, se c'è già un'equivalente).
- Le righe delle operazioni sotto i file: triangolino per chiuderle se un file ne ha più di tre (scelta neutra, da confermare).
- Niente cambi di disposizione generale. Ogni scelta di gusto nuova va tra i «da confermare» con un'immagine o una descrizione chiara.
- Prima e dopo: fai screenshot delle schermate principali prima di cominciare e alla fine, salvali in `prove/uscite/notte/` (cartella già ignorata? controlla `.gitignore`; se no, salvali nella cartella provvisoria e descrivili in `STATO.md`).

### 4. Scorciatoie (piano interfaccia, passo 4) · ~1–2 ore
- Quelle della tabella del §5 del piano, nei menu del Mac (costruiti nel nucleo) e nei suggerimenti dei pulsanti a icona. Escludi Annulla/Ripeti (arrivano con la Storia) e le voci di strumenti ★ ancora senza nome definitivo.
- Le frecce ↑/↓ nella libreria, Esc per chiudere lo strumento, ⌘↩ per avviarlo, ⌘R Mostra nel Finder, ⌘I Scheda del libro.
- Impostazioni › **Scorciatoie** personalizzabili: solo se le scorciatoie di base sono finite, provate e inviate; altrimenti scrivi in `STATO.md` dove sei arrivato.

### 5. Struttura del progetto, passo 3, secondo pezzo · ~1–2 ore
- **Rifare non sovrascrive**: prima di rifare un'operazione, le sue uscite di prima vanno in «Versioni precedenti» dentro la sua cartella (come fa già Modifica copertina con `conserva_versioni`, allargato a tutti i file d'uscita).
- **Occhio** per spegnere un'operazione (campo in più nei risultati, compatibile con la versione 2).
- **«Aggiorna tutto»**: in cima alla libreria, rifà solo le operazioni accese e «da rifare», una alla volta, con l'avanzamento di sempre.
- Prova automatica nel nucleo per «Versioni precedenti»; prova nell'app per occhio e Aggiorna tutto.

### 6. Velocità · ~1 ora
- Misura prima di cambiare: tempo di avvio dell'app, apertura di un progetto, cambio di file nella libreria, comparsa delle anteprime. Scrivi i numeri in `STATO.md`.
- Poi togli i lavori inutili: anteprime rifatte quando non serve (cache per percorso e data del file), letture ripetute del disco, effetti di Svelte che girano troppo spesso, comandi del nucleo che bloccano.
- Rimisura e scrivi il prima e dopo.

### 7. Pulizia del codice · ~1–2 ore
- `app/src/routes/+page.svelte` (circa 2000 righe): dividi in componenti con un compito ciascuno (barra in alto, anteprima, pannello degli strumenti, impostazioni, domande), senza cambiare il comportamento.
- `app/src-tauri/src/lib.rs` (circa 3500 righe): dividi in moduli (strumenti ed esecuzione, progetto e sessione, libreria e ruoli, menu, impostazioni), prove comprese.
- Codice morto (per esempio l'avviso «function `esegui` is never used» fuori dalle prove), duplicazioni, commenti superati. Nessun cambio di comportamento: le prove devono passare identiche.
- Un pezzo per volta, prove e invio dopo ogni pezzo.

### 8. Dimagrimento, seconda sessione · ~1 ora
- Misura: pacchetto debug e definitivo (`prove/prova_pacchetto.sh` scrive il peso della versione definitiva, oggi 94 MB), interfaccia compilata, Python incluso (`app/python/`).
- Cerca ancora parti mai usate in `app/python/dimagrisci.sh` (moduli delle librerie che nessuno script importa: verificalo cercando gli import e facendo girare tutte le prove), dipendenze npm inutili, asset non usati in `app/static/`.
- Obiettivo: scendere sensibilmente sotto i 94 MB senza togliere nulla che serva; ideale 50 MB (vedi `docs/03_ARCHITETTURA.md`). Scrivi prima e dopo in `STATO.md` e in `03_ARCHITETTURA.md`.

### 9. Se resta tempo
- Testi delle opzioni negli script (etichette e aiuti più corti, glossario), uno script per volta, con la prova prima/dopo sui risultati.
- Le **versioni** delle fonti (v1, v2: trascinare la nuova versione sul ruolo), solo se i passi 1–8 sono chiusi.
- Nessuna funzione nuova fuori dalla roadmap: le idee vanno in «Dopo la 1.0» di `docs/02_ROADMAP.md`.

## Alla fine della notte (anche se la sessione sta per finire: fallo per tempo)

- Impostazioni del curatore rimesse com'erano, `~/Progetti/Pecia-prova` nel Cestino, `app_release`.
- Pecia.app ricostruita con tutto il lavoro della notte, così domattina il curatore la apre e prova.
- In cima a `STATO.md` un **rapporto della notte** breve, scritto per chi non legge codice:
  1. cosa è fatto, passo per passo, in termini di risultato;
  2. **cosa provare domattina**, in un elenco unico di passi concreti («apri l'app, …: deve comparire …»), dal più importante;
  3. **da confermare (gusto)**, in un elenco unico, ognuno rispondibile con «sì», «no» o un'alternativa;
  4. cosa non è stato provato e perché; cosa si è bloccato;
  5. i numeri: peso, tempi, righe di codice prima e dopo;
  6. prossimo passo e modello consigliato.
- Ultimo commit e invio.
