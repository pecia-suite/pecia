# Giro di rifinitura UX/UI in autonomia

*Scritto il 3 dicembre 2026 su richiesta del curatore: dove c'è una risposta professionale chiara, decide Claude; il curatore raffina dopo. Se questo file e `STATO.md` dicono cose diverse, vale `STATO.md`.*

## Il messaggio da incollare in una sessione nuova

Modello **Opus 5.5, effort alto** (serve giudizio, non solo esecuzione).

```
Leggi CLAUDE.md, STATO.md e docs/13_GIRO_UX.md, poi fai il giro di rifinitura descritto lì, in autonomia, dall'inizio alla fine. Sono davanti al Mac solo adesso: chiedi subito tutti i permessi (passo 0). Poi decidi tu con criteri professionali di UX/UI, senza farmi domande, correggi dal più grave, prova nell'app vera e alla fine lasciami il rapporto.
```

## Cosa decide Claude e cosa no

- **Decide e corregge**: ciò che ha uno standard riconosciuto (difetti, incoerenze, tastiera, leggibilità, stati vuoti ed errori, convenzioni del Mac). Ogni scelta non ovvia va in `07_DECISIONI.md` con il riferimento.
- **Lascia al curatore**: i nomi ★ di `12_GLOSSARIO.md`, il logo, il carattere visivo, le priorità della roadmap. Per questi scrive una raccomandazione, non cambia.
- **Niente funzioni nuove**: vanno in «Dopo la 1.0». Rendere raggiungibile o comprensibile una funzione che c'è già non è una funzione nuova.
- **Niente ridisegno**: restano le tre colonne e le regole di `11_PIANO_INTERFACCIA.md`.

## Riferimenti, in ordine di precedenza

1. Principi di `01_VISIONE.md` e regole di `CLAUDE.md`.
2. Apple Human Interface Guidelines per macOS (menu, tastiera, finestre di dialogo, pulsanti, popover). Si possono consultare in rete, senza mandare nulla del progetto.
3. WCAG 2.2 AA: contrasto del testo almeno 4,5:1 (3:1 per testo grande e contorni dei comandi), fuoco visibile, colore mai unico segnale, bersagli di almeno 24 × 24 px.
4. Convenzioni di Lightroom, InDesign e Finder per libreria, pannelli e operazioni.
5. Euristiche di Nielsen: stato sempre visibile, parole di chi usa, si può tornare indietro, coerenza, prevenire l'errore, errori che dicono cosa fare.

## 0. Permessi, mentre il curatore è presente

Una volta ciascuno: Mac sveglio (`request_keep_awake`); comandare Pecia (`request_access`, memoria «Provare Pecia.app dal desktop»); **controllo a schermo intero** (`request_full_control`), spiegando in una riga che serve per trascinamento, finestre «Apri/Salva», menu a tendina, doppio clic e tasti ⌘, e che il Mac va lasciato libero; le prove; la costruzione dell'app; `git push --dry-run`. Copiare `impostazioni.json` e `libreria.json` per rimetterli alla fine. File di prova: copia di `esempi/` in `~/Progetti/Pecia-prova`. Se lo schermo intero è negato, si va avanti e quelle prove restano nell'elenco per il curatore.

## 1. Inventario, prima di toccare

Immagini di ogni schermata e stato (vuoto, pieno, in corso, fatto, errore, da rifare, spento), in italiano e inglese, alla grandezza minima e normale della finestra. Salvarle in `~/Progetti/Pecia-giro/prima/`, fuori dal repository (`prove/uscite/` viene svuotata dalle prove).

Poi percorrere tre compiti dall'inizio alla fine, come chi non conosce l'app:
- **autore**: trascina il manoscritto → Pulisci → Conta parole → corregge il file → Aggiorna tutto;
- **editore**: Scheda del libro → Controlla PDF → salva, chiude, riapre;
- **grafico**: Gabarit → Crea copertina → Mockup 2D → Mostra nel Finder.

Ogni problema va in tabella (sotto, «Esito») con gravità: **1** blocca o fa perdere lavoro; **2** confonde o fa sbagliare; **3** estetica.

## 2. Controlli obbligatori

**Tastiera**
- Dentro un campo di testo, ⌘⌫, Spazio, frecce, Invio ed Esc fanno quello che fanno in ogni campo di testo del Mac: non devono rimuovere file, aprire anteprime o chiudere strumenti.
- ⌘C ⌘V ⌘X ⌘A ⌘Z funzionano nei campi.
- Tutto si raggiunge con Tab, in ordine, col fuoco visibile; i dialoghi hanno Invio ed Esc.
- Ogni scorciatoia della tabella premuta davvero.

**Sicurezza del lavoro**
- Nessuna azione distruttiva senza conferma o senza modo di tornare indietro.
- «Ferma», chiusura durante un lavoro, file spostato o cancellato, PDF rotto: messaggio chiaro, niente di perso.

**Comprensione**
- Al primo avvio e senza file si capisce cosa fare.
- Ogni pulsante spento fa capire perché.
- Un termine per ogni cosa, lo stesso verbo per la stessa azione; nessun testo tagliato, in italiano e in inglese.

**Aspetto**
- Un solo pulsante principale per pannello; scala unica di spazi e corpi; allineamenti; contrasto misurato dei grigi.

**Comandi del Mac**
- Clic destro sulle righe della libreria e delle operazioni; trascinamento; doppio clic.

## 3. I 16 punti del rapporto della notte: decisi

Da verificare nell'app durante il giro.

| # | Decisione | Cosa fare |
| --- | --- | --- |
| 1 | Sì | Controllare che ogni scheda dica comunque a cosa serve il componente |
| 2 | Sì | La spiegazione nel «?»; il percorso della cartella resta visibile |
| 3 | Sì | — |
| 4 | Sì | Ogni sottotitolo dice il risultato, non il meccanismo |
| 5 | Sì | «Seleziona» per elementi già a schermo, «Scegli» per valori e finestre del Mac; ovunque così |
| 6 | Sì | Nessun «Operazione non riuscita» da solo: sempre causa e cosa fare |
| 7 | Sì | — |
| 8 | Sì | I comandi grigi devono sembrare cliccabili: contrasto e stato al passaggio |
| 9 | Sì | Segno ✓ e parola, il colore non è l'unico segnale |
| 10 | **Cambiare** | Triangolino sempre, da un'operazione in su, aperto in partenza, stato ricordato (come Finder e Photoshop: un comando che compare solo oltre una soglia non si impara) |
| 11 | **Migliorare** | Al centro anche nome, tipo e peso del file, e «Mostra nel Finder». L'anteprima dei .docx è una funzione nuova: «Dopo la 1.0» |
| 12 | Sì, con aggiunte | Pulsanti visibili anche sulla riga selezionata e con il fuoco da tastiera; stesse azioni col clic destro |
| 13 | Sì | «Vista» e «Strumenti» sono corretti; verificare i conflitti con la scrittura (controlli sopra) |
| 14 | Sì, tenere tutto | Mai cancellare da soli il lavoro di chi usa l'app; un limite resta in «Dopo la 1.0» |
| 15 | **Cambiare una parola** | «Spenta» → «Disattivata» (inglese: «Disabled»); occhio e «Aggiorna tutto» restano |
| 16 | Sì | Controllare che accorciando non si sia persa un'informazione |

## 4. Già noti, da sistemare nel giro

- La voce «Blu di Genova» nel colore del titolo: nome neutro (principio 8).
- Testi degli script che citano Finder, Affinity o tec-it: neutri.
- Gli script toccati hanno la prova prima/dopo (`prove/prova_prima_dopo.py`): risultati uguali, cambiano solo i testi. Le scelte salvate nei progetti con il nome vecchio devono continuare a valere.

Restano fuori: opzioni degli strumenti in inglese (già in «Dopo la 1.0»).

## 5. Come lavorare

- Prima tutte le gravità 1, poi 2, poi 3. Un problema per volta: correzione, prova nell'app vera, commit.
- Dopo ogni gruppo: `prove/prova_tutto.sh`, `STATO.md`, invio.
- Se una correzione non torna in un'ora: annullarla, annotarla, passare oltre.
- Dove si può, una prova automatica che impedisca al difetto di tornare.

## 6. Alla fine

Impostazioni rimesse com'erano, cartella di prova nel Cestino, schermo intero rilasciato, Pecia.app (debug e definitiva) ricostruita, immagini «dopo» in `~/Progetti/Pecia-giro/dopo/`, «Esito» qui sotto compilato, `STATO.md` aggiornato, commit e invio. Il rapporto per il curatore, breve e senza gergo:
1. cosa è cambiato, in termini di risultato;
2. cosa riprovare, al massimo dieci passi, dal più importante;
3. cosa resta da decidere a lui, con la raccomandazione;
4. cosa non è stato provato e perché.

## Esito

*Da compilare durante il giro.*

| # | Problema | Gravità | Stato |
| --- | --- | --- | --- |
