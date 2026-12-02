# Piano · Rinnovo dell'interfaccia

*Scritto il 2 dicembre 2026 su richiesta del curatore. Da approvare: niente di questo è ancora nel codice. Le richieste sono in `07_DECISIONI.md` («Avanzamento e interfaccia», «Testi più corti, icone, termini professionali, «?» d'aiuto»). Le scelte di gusto da confermare sono segnate **da confermare**.*

## Cosa vogliamo

Un'interfaccia da programma professionale di oggi: poche parole e giuste, icone dove il significato è ovvio, una spiegazione a portata di clic, la tastiera per chi lavora tutto il giorno. Il contenuto (il libro, la copertina, il rapporto) resta il protagonista; il guscio toglie frizione.

## 1. Regole dei testi

- **Nome di uno strumento**: un sostantivo, al massimo tre parole («Gabarit», «Indice dei nomi»). **Pulsanti**: un verbo all'infinito o all'imperativo breve, sempre lo stesso per la stessa azione («Crea», «Controlla», «Esporta»).
- **Sottotitolo** sotto il nome dello strumento: al massimo sei parole, oppure niente; il resto va nel «?».
- **Aiuto dei campi**: nel «?» (vedi sotto). Resta scritto in grigio solo quello che serve **sempre** per non sbagliare (un avviso: «Fuori gamma», «Serve il PDF interno»).
- **Messaggi d'errore**: una frase su cosa è successo e una su cosa fare. Niente scuse, niente «ops».
- **Niente frasi in prima persona di Pecia** («Ho trovato…», «riprendo da sola») dove basta lo stato: «Trovato nei Download», «Ripresa automatica».
- **Unità e numeri** sempre nello stesso modo: «140 × 210 mm», «0,1 mm», «16 €» secondo la lingua; spazio fine prima dell'unità dove la tipografia lo vuole.
- **Inglese** allineato all'italiano, non tradotto parola per parola: stessi termini del glossario.

## 2. Glossario (un termine per ogni cosa)

Vale per l'interfaccia, gli script e i documenti. Riferimento: i termini dei programmi professionali in italiano e in inglese (InDesign, Lightroom, Acrobat) e quelli degli stampatori. In un file solo, `docs/12_GLOSSARIO.md`, con le due lingue affiancate; le prove controllano che `testi.ts` non usi i termini scartati.

Prime proposte (**da confermare** quelle segnate ★, sono nomi):

| Oggi | Proposta (it) | Proposta (en) | Perché |
| --- | --- | --- | --- |
| Togli dalla libreria · Togli (componente) | **Rimuovi dalla libreria** · **Disinstalla** | Remove from Library · Uninstall | Termini standard |
| Raccogli i file… / «– raccolta» ★ | **Crea pacchetto…** / «– pacchetto» | Package… | È il «Pacchetto» di InDesign |
| Sempre disponibili ★ | **Fissati** | Pinned | Corto, legato all'icona della puntina |
| Controlla PDF ★ | **Verifica PDF** | Preflight | «Verifica preliminare» è il termine di Acrobat e InDesign |
| Pulisci · Conta parole · Confronta documenti ★ | **Pulizia testo** · **Conteggio** · **Confronto** | Text Cleanup · Word Count · Compare | Strumenti come sostantivi; i verbi restano sui pulsanti |
| Crea copertina · Modifica copertina ★ | **Copertina** (pulsante «Crea» / «Aggiorna») | Cover | Uno strumento solo, due pulsanti |
| Miniatura in negozio · Palette dalla copertina ★ | **Miniatura** · **Palette** | Thumbnail · Palette | Più corti |
| Esporta per social e negozi · Prepara immagini ★ | **Immagini per il web** · **Immagini per la stampa** | Web Images · Print Images | Coppia simmetrica |
| Rapporto | Rapporto | Report | Già giusto |
| Abbondanza · Dorso · Formato · Gabarit | invariati | Bleed · Spine · Trim size · Cover template | Già termini del mestiere |
| In lavorazione… | **In corso** | In progress | Più neutro |
| Scegli un file nella libreria per attivare il pulsante | **Seleziona un file** | Select a file | Più corto |

## 3. Il «?» d'aiuto

- **Aspetto**: un cerchio grigio chiaro con «?», 14 px, subito dopo l'etichetta del campo o il nome dello strumento; al passaggio del mouse diventa del colore del testo.
- **Clic**: appare una **piccola didascalia** accanto al «?» (larga al massimo 280 px, da una a quattro righe, testo normale, stesso fondo dei menu, freccia verso il «?»). Si chiude cliccando fuori, con Esc o cliccando di nuovo il «?». Una sola didascalia aperta alla volta.
- **Tastiera e accessibilità**: il «?» si raggiunge con Tab e si apre con Spazio; la didascalia è letta da VoiceOver.
- **Da dove arriva il testo**: per le opzioni degli strumenti è il campo `aiuto` di oggi, che l'interfaccia mette nel «?» invece che sotto il campo; uno script può chiedere che un aiuto resti visibile (`aiuto_visibile: true`) per gli avvisi. Così gli script non cambiano. Per gli strumenti, il testo del «?» è la descrizione che oggi sta sotto il nome.
- Un componente solo, `Aiuto.svelte`, usato ovunque.

## 4. Icone

- **Set**: **Lucide** (licenza ISC, compatibile con GPL-3; disegno a tratto uniforme, molto completo). Si copiano nel progetto **solo le icone usate**, come SVG dentro un componente `Icona.svelte`: nessuna dipendenza nuova da scaricare, peso trascurabile. Va in `CREDITI.md`. Alternativa: Phosphor (MIT).
- **Dimensioni**: 16 px nella libreria e nei pannelli, tratto 1,5; colore del testo secondario, del testo pieno al passaggio.
- **Ogni pulsante a icona ha il suo nome** nel suggerimento al passaggio del mouse, **con la scorciatoia** («Mostra nel Finder ⌘R»), e lo stesso nome per VoiceOver.
- **Dove**: aggiungi file (+), aggiungi cartella, nuova cartella, rimuovi (×), fissa (puntina), azioni (…), mostra nel Finder, indietro (‹), riprova, impostazioni, annulla un lavoro, ingrandisci l'anteprima. **Restano a parole**: i pulsanti che avviano un lavoro («Crea», «Esporta»), le scelte nei menu, tutto ciò che un'icona non direbbe senza dubbi.

## 5. Scorciatoie da tastiera

Quelle del Mac dove esistono, poi quelle dei programmi professionali; mai una che rubi quelle di sistema. Su Windows e Linux Ctrl al posto di ⌘.

| Comando | Scorciatoia | Riferimento |
| --- | --- | --- |
| Nuovo · Apri · Chiudi · Salva · Salva con nome | ⌘N · ⌘O · ⌘W · ⌘S · ⇧⌘S | Mac (ci sono già) |
| Impostazioni · Esci | ⌘, · ⌘Q | Mac (ci sono già) |
| Annulla · Ripeti | ⌘Z · ⇧⌘Z | Mac (con la Storia, passo 4 della struttura) |
| Aggiungi file · Aggiungi cartella | ⇧⌘O · ⌥⇧⌘O | ci sono già |
| Scheda del libro | ⌘I | «Informazioni» del Finder |
| Crea pacchetto | ⌥⇧⌘P | InDesign |
| Mostra nel Finder | ⌘R | Lightroom |
| Rimuovi dalla libreria | ⌘⌫ | Finder (Sposta nel Cestino) |
| Avvia lo strumento aperto | ⌘↩ | invio dei moduli nelle app Mac |
| Chiudi lo strumento, chiudi la didascalia | Esc | |
| File precedente / successivo nella libreria | ↑ / ↓ | |
| Anteprima grande | Spazio | Visualizzazione rapida del Mac |
| Zoom dell'anteprima | ⌘+ · ⌘− · ⌘0 | Mac |
| Apri uno strumento per nome | ⌘K | ricerca dei comandi dei programmi di oggi |

- **Si vedono** nei menu (accanto alla voce) e nel suggerimento dei pulsanti a icona.
- **Personalizzabili**: Impostazioni › **Scorciatoie**. Elenco per menu, con un campo di ricerca; clic sulla combinazione, premi quella nuova; avviso se è già usata («⌘R è già di Mostra nel Finder: sostituire?») o se è del sistema; «Ripristina predefinite». Si salvano nelle impostazioni (non nel progetto). Ogni strumento può avere la sua scorciatoia, vuota di partenza.
- Tecnica: i menu sono costruiti nel nucleo (Rust); le scorciatoie arrivano lì dalle impostazioni, così valgono anche nei menu del Mac. Quelle che non stanno nei menu (frecce, Spazio, Esc) le gestisce l'interfaccia.

## 6. Ordine (una sessione per passo)

1. ✅ (02/12/2026) **Fondamenta** (prima del passo 2 della struttura, perché la libreria nuova nasca già così): glossario approvato in `docs/12_GLOSSARIO.md`; componenti `Aiuto.svelte` e `Icona.svelte`; libreria e elenco degli strumenti con icone, «?» e nomi nuovi. Prova nell'app vera.
2. **Pannello degli strumenti**: aiuti dei campi nel «?», etichette corte; Componenti e Impostazioni con meno parole.
3. **Testi di tutta l'app**: passata completa su `testi.ts` in italiano e inglese con le regole sopra e il glossario; i testi delle opzioni negli script (etichette e aiuti), con la prova prima/dopo sui risultati (devono restare uguali).
4. **Scorciatoie**: quelle della tabella, nei menu e nei suggerimenti; Impostazioni › Scorciatoie.

Ogni passo: prova nell'app vera, `STATO.md` aggiornato, cosa provare per te.

## Da decidere da te

- I nomi segnati ★ nel glossario (puoi rispondere riga per riga: «sì», «no», o un nome tuo).
- Il set di icone (Lucide, o Phosphor se ti piace di più il suo disegno).
- Se va bene l'ordine: fondamenta dell'interfaccia, poi passo 2 della struttura, poi il resto alternando.
