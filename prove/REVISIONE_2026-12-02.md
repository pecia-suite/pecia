# Revisione del 02/12/2026 · prova nell'app vera

*Prima sessione dall'app Claude (scheda Code), che può comandare Pecia.app con mouse e tastiera (con il tuo permesso). Scopo: provare nell'app vera i passi della 0.3 rimasti «non provati da me», segnare i problemi, correggere quelli piccoli. Niente operazioni distruttive: si lavora su copie in una cartella di prova fuori dal repository.*

## Passi

1. **Prove automatiche** (`prove/prova_tutto.sh`): punto di partenza, devono passare tutte.
2. **Cartella di prova**: copia di `esempi` in una cartella temporanea (mai i file veri, mai dati di clienti).
3. **Aprire Pecia.app** (`app/src-tauri/target/debug/bundle/macos/`) e comandarla con mouse e tastiera.
4. **Prova a mano della 0.3**, nell'ordine di `STATO.md`:
   - (passo 3) titolo «Senza titolo», Salva ⌘S, «Modificato», Nuovo, Apri recenti
   - (passo 6a) importare una cartella intera
   - (passo 6b) cartella nuova, rinomina, sposta in, togli cartella
   - (passo 6c) puntina e «Sempre disponibili»
   - (passo 4) Conta parole con una tariffa cambiata, salvare, riaprire: scelte e risultato ci sono
   - (passo 5) salvataggio automatico (intervallo 1 minuto)
   - (passo 7) Raccogli i file…, poi aprire la raccolta spostata
5. **Uno sguardo alla 0.2** se resta tempo: Controlla PDF, Gabarit, Crea copertina con il selettore.
6. **Problemi trovati**: elenco qui sotto, con gravità; correggo quelli piccoli e sicuri, rifaccio le prove automatiche.
7. **Chiusura**: aggiorno `STATO.md`, commit e invio a GitHub.

## Cosa non si può provare da qui

- Le finestre di sistema per scegliere i file (Apri, Salva) e il trascinamento dal Finder si possono fare solo se il Mac lo permette; se no, lo scrivo.
- La resa con Blender (0.4, non ancora fatta).

## Risultati

**Come è andata**: le prove automatiche passano (prima e dopo la correzione). Pecia.app è stata comandata davvero con clic e menu, in una copia degli esempi fuori dal repository (`~/Progetti/Pecia-prova`, cancellata alla fine); le impostazioni di Pecia sono state salvate prima e rimesse com'erano dopo.

**Limiti del comando a distanza** (il Mac lo permette solo «sullo sfondo», senza prendere lo schermo): niente finestre di sistema Apri/Salva, niente menu a tendina, niente doppio clic, niente scrittura nei campi. Per questo il progetto di prova è stato aperto da File › Apri recenti (preparato a mano) invece che dalla finestra Apri.

### Provato nell'app vera: funziona
- (3) Titolo «Senza titolo» all'avvio; Apri recenti › Prova apre il progetto e il titolo diventa «Prova»; «— Modificato» compare a ogni cambio e sparisce con File › Salva
- (3) ⌘Q con modifiche: compare la domanda di Pecia «Salvare le modifiche a «Prova»?»; Annulla non esce; Salva salva ed esce
- (4) Riaperta l'app: libreria, cartelle, file scelto, strumento aperto (Pulisci) e risultato di Conta parole con il rapporto, tutto com'era
- (4) Il file `.pecia` salvato ha percorsi relativi, cartelle, scelte e risultati
- (5) Salvataggio automatico: con l'intervallo di partenza (2 minuti) il file si è salvato da solo dopo 116 secondi; in alto «— Salvato automaticamente alle 18:07»
- (6b) Pulsante cartella: nasce «Nuova cartella» (poi «Nuova cartella 2») con il campo del nome; cliccando altrove il nome resta quello proposto
- (6c) Puntina: il file sale in «Sempre disponibili» ed esce dal progetto; «Riporta nel progetto» lo rimette; la puntina finisce nelle impostazioni e non nel progetto
- Conta parole sul manoscritto: rapporto completo al centro, «Mostra nel Finder»; anteprima del PDF del libro e della copertina; Crea copertina con l'anteprima dal vivo

### Problemi trovati
1. **Corretto** · Aprire uno strumento senza cambiare nulla segnava il progetto «Modificato» (era il controllo (c) del passo 4). Causa: le scelte di partenza si leggevano mentre il pannello mostrava ancora «Carico…», quindi prima che mettesse i valori predefiniti; poi quei valori sembravano cambiati. Ora il pannello è già sullo schermo quando si leggono. Riprovato nell'app ricostruita con Indice dei nomi e Crea copertina: niente «Modificato». I progetti salvati prima possono contenere scelte «ricordate» che sono solo i valori di partenza: non fa danni.
2. **Corretto (chiesto dal curatore)** · Il rapporto al centro andava a capo spezzando le righe allineate (il «2» di «Dediche o Ringraziamenti» a inizio riga). Ora una riga che va a capo continua rientrata sotto il proprio testo, così le colonne restano leggibili; niente scorrimento in orizzontale, perché alcuni rapporti hanno frasi lunghe fino a 300 caratteri. Provato nell'app con Conta parole.
3. **Corretto (chiesto dal curatore)** · Nei menu a tendina le voci lunghe erano tagliate (34 voci in 9 strumenti, per esempio «Correzioni sicure subito, il resto come revi…»). Invece di riscrivere i testi negli script, quando la voce scelta non ci sta il suo testo intero compare in grigio sotto il menu, come un aiuto; si misura davvero, quindi vale anche per l'inglese e per gli strumenti futuri. Provato nell'app su Pulisci: compare solo sotto «Modifiche».
4. **Nota** · Conta parole scrive `…_preventivo.txt` accanto al manoscritto (non in una cartella nuova) e lo riscrive a ogni conto. È un comportamento dello script di Pulisci: non toccato (regola «non riscrivere gli script prima della 1.0»); da decidere se va bene così.
5. **Nota** · Con le cartelle nella libreria, i nomi dei file restano tagliati anche quando c'è posto («manoscritto_esempio…»): lo spazio dei pulsanti «⋯ puntina ×» è sempre riservato.

### Seconda parte: provata col controllo dello schermo (con il permesso del curatore)
Tutto quello che prima restava «da provare a te» ora è provato nell'app vera, sempre su una copia fuori dal repository:
- (6a) «Aggiungi cartella alla libreria…» con la finestra del Mac: nasce la cartella «esempi» con i file nuovi; restano fuori le cartelle d'uscita degli strumenti e lo script `.py`. Trascinata dal Finder una cartella con una sottocartella: «Secondo libro › Interni» come sul disco, il file nascosto resta fuori, sul disco non si muove niente
- (6b) Doppio clic: la cartella si rinomina («Stampa») e i file restano dentro; «⋯» › Sposta in › Stampa; «⋯» della cartella › «Togli cartella»: i file tornano nella libreria
- (4) Tariffa 12 € ogni 1000 parole in Conta parole: nel rapporto «695 parole × 12,00 € ogni 1000 = 8,34 €» (conto giusto); la tariffa resta nel progetto salvato
- (3) Salva con nome (⇧⌘S): propone la cartella del progetto; «Libro» diventa il primo degli Apri recenti. Su «Senza titolo» ⌘S chiede dove salvare, proponendo la cartella del primo file
- (7) Raccogli i file…: «Ho copiato 6 file (183 KB) nella cartella «Libro – raccolta»…»; sul disco file e sottocartelle come nella libreria, due file con lo stesso nome tenuti separati, copie identiche agli originali. Spostata la raccolta e aperta con File › Apri (⌘O): libreria, cartelle, file scelto e tariffa ci sono; il risultato no (come previsto)
- (5) Su «Senza titolo», dopo più di un minuto, niente salvataggi né finestre. «Ogni 1 minuto»: salvato da solo dopo 61 s. «Mai»: niente in 80 s
- (3) Lingua English: menu (File, Edit, Window…) e Impostazioni in inglese; tornata in italiano

**Corretto**: la voce «Ogni 1 minuti» (e «Every 1 minutes») ora è «Ogni minuto» / «Every minute».

**Note nuove (piccole, non toccate)**
- Nei menu «⋯» della libreria la prima riga è vuota con il segno ✓: è il segnaposto nascosto che il Mac mostra comunque. Si toglie solo passando ai menu nativi di Tauri (lavoro piccolo ma non urgente)
- Dentro una cartella i file non sono in ordine alfabetico (restano nell'ordine in cui sono entrati)
- I file già nella libreria non entrano nella cartella nuova quando si importa la loro cartella del disco (restano dove sono: scelta prudente, da confermare)
- Il rapporto `…_preventivo.txt` di Conta parole entra nella libreria se si importa la sua cartella (è un'uscita di uno strumento, ma un file normale)
- I file `.pecia` hanno l'icona generica del Mac (un'icona propria è lavoro da pacchetto per la beta)
- Le opzioni degli strumenti restano in italiano anche con l'interfaccia in inglese (previsto alla 0.6)

**Esito**: la 0.3 è provata tutta nell'app vera. Dal curatore resta solo il giudizio di gusto (nomi «Sempre disponibili», «– raccolta», aspetto dell'albero).
