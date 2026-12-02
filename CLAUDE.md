# Istruzioni per Claude Code

Questo file va nella radice del repository. Claude Code lo legge a ogni sessione.

## Il progetto

**Pecia**: app open source per Mac (Windows e Linux dopo) che porta in un'unica interfaccia gli strumenti editoriali di «Pulisci»: pulizia del manoscritto, controlli di stampa, copertine, mockup 3D con Blender, ebook, immagini, esportazione IDML. Pensata per autori, editori e grafici poco tecnici. Leggere `docs/01_VISIONE.md` prima di proporre funzioni nuove.

Documenti in `docs/`: VISIONE, ROADMAP, ARCHITETTURA, STRUMENTI, IDML_E_STILI, RISORSE_E_LICENZE, DECISIONI. Lo stato del lavoro è in `STATO.md`.

## Chi lavora con te

Il curatore del progetto, grafico editoriale. Basi di programmazione rudimentali: non dare per scontato che legga il codice. Spiega cosa hai fatto e cosa deve provare lui in termini di risultato («apri l'app, trascina un .docx, premi Pulisci: deve comparire…»), non di implementazione.

## Come lavorare

- **Lingua**: rispondi in italiano. Interfaccia dell'app in italiano e inglese.
- **Un passo per sessione**: finisci un pezzo piccolo che si può provare, poi aggiorna `STATO.md` (cosa è fatto, cosa provare, cosa viene dopo). I limiti del piano possono fermare la sessione: lo stato deve permettere di riprendere da zero.
- **Niente perfezionismo**: segui la roadmap. Le idee nuove vanno in «Dopo la 1.0» di `docs/02_ROADMAP.md`, non nel codice.
- **Chiedi solo quando la scelta è davvero sua** (gusto, priorità, nomi). Le scelte tecniche con un'opzione standard le fai tu e le scrivi in `docs/07_DECISIONI.md`.
- **Gli script Python si possono riscrivere e dividere** (decisione del curatore, 02/12/2026): vanno resi neutri, brevi e «uno strumento, una cosa» ben prima della 1.0. Ogni riscrittura ha una prova che confronta i risultati prima e dopo sui file di `/esempi`. L'app li avvia con il loro protocollo (`--spec` → JSON delle opzioni; poi esecuzione con le scelte); le novità del protocollo sono in `docs/10_PROPOSTA_STRUTTURA.md`.
- **GitHub**: a fine sessione fai il commit e invialo a `pecia-suite/pecia` senza chiedere, dopo aver controllato `git status` e che non ci siano dati di clienti o personali. Chiedi prima solo per le operazioni che cambiano il repository su GitHub (impostazioni, release, cancellazioni, riscrittura della cronologia).
- **Prova prima di dire «fatto»**: ogni strumento ha una prova in `/prove` sui file di `/esempi`. Se non hai potuto provare qualcosa (per esempio la resa con Blender), dillo chiaramente.

## Modelli e consumi

Il curatore non sa quando cambiare modello o effort: lo gestisci tu, secondo la tabella di `docs/08_HANDOFF_CLAUDE_CODE.md`.
- All'inizio della sessione, se il lavoro previsto non richiede il modello in uso, suggerisci in una riga il cambio (`/model …`, `/effort …`) prima di cominciare.
- Alla fine della sessione scrivi in `STATO.md` il modello e l'effort consigliati per la prossima.
- Dentro una sessione, i lavori meccanici e ben delimitati (tradurre, aggiornare CREDITI, rinominare, cercare nei file) puoi affidarli a un aiutante con un modello più economico. Fallo solo se il lavoro è abbastanza grande da valerne la pena.

## Regole che non si toccano

- **Mai dati di clienti nel repository**: niente manoscritti, copertine o PDF reali. Solo materiale inventato in `/esempi`. Controlla `git status` prima di ogni commit.
- **Tutto in locale**: nessuna chiamata di rete tranne i download dichiarati (Blender, LanguageTool e Java, materiali Poly Haven, font liberi cercati dall'utente).
- **Lavora su copie**: non sovrascrivere i file dell'utente; le uscite vanno in cartelle nuove accanto al file di partenza.
- **Niente operazioni distruttive** sul Mac dell'utente senza chiedere.
- **Ogni valore che arriva dal sistema va convertito esplicitamente** (lezione di Pulisci 5.6: macOS ha iniziato a restituire numeri come testo).
- **Licenze**: ogni dipendenza nuova va in `CREDITI.md` con la sua licenza; solo licenze compatibili con GPL-3.

## Qualità dell'interfaccia

- Lo stile di riferimento è Lightroom: libreria a sinistra, anteprima al centro, pannello strumenti a destra.
- Ogni pannello: sezioni con titolo, una colonna, aiuto in grigio sotto i campi che ne hanno bisogno, righe che compaiono solo quando servono (`mostra_se`).
- Messaggi d'errore in italiano semplice con cosa fare, mai un traceback.
- Tipografia curata: è un'app per chi fa tipografia.
- Professionale e universale: valori predefiniti neutri e standard, mai tarati sul gusto di una persona o sulle abitudini di un cliente. Il carattere sta nel logo e nell'interfaccia (principio 8 di `docs/01_VISIONE.md`).
