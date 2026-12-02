# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.2 · Stampa e immagini **fatta in automatico (10 passi su 10), da chiudere con la tua prova a mano**. Prossima: 0.3 · Progetti e leggerezza. Provati da te e a posto: Controlla PDF, Gabarit, Crea ebook, Prepara immagini (prima versione), anteprime, Crea copertina con l'anteprima dal vivo, libreria ricordata, famiglia Illustrazione neutra; Palette e Miniatura (ti fidi del risultato). La prova di chiusura della 0.1 da Pecia.app resta da segnare come fatta, se l'hai fatta
- **Ultimo passo fatto** (02/12/2026): tappa 0.3, **passo 6c**: file «sempre disponibili». La puntina su un file della libreria lo rende disponibile in tutti i progetti (per esempio il logo dell'editore o un profilo colore): sale nella sezione «Sempre disponibili» in cima alla libreria, esce dal progetto e non lo segna «Modificato». La puntina piena lo riporta nel progetto. Sono ricordati nelle impostazioni del Mac, non nel file di progetto; se un file sparisce, all'avvio si toglie con un avviso. Gli strumenti li propongono nelle scelte di file e immagini. **Non provato da me nell'app vera**; provati nel nucleo salvataggio, rilettura, file spariti, impostazioni di prima
- **Da provare (passo 6c)**: (a) passa col mouse su un file: accanto alla «×» c'è una puntina; premila: il file sale in «Sempre disponibili». (b) File › Nuovo progetto: il file fissato è ancora lì, il progetto nuovo è vuoto. (c) Esci e riapri Pecia: c'è ancora. (d) In Crea copertina, nella scelta di un'immagine, compare anche il file fissato. (e) Puntina piena: il file torna nel progetto. Dimmi se il nome «Sempre disponibili» e la puntina ti convincono (**da confermare**: scelta neutra mia)
- **Passo 6b** (stesso giorno): cartelle del progetto nella libreria. Sono cartelle del progetto (come i contenitori di Premiere): non spostano nulla sul disco. Si creano col pulsante a forma di cartella accanto a «LIBRERIA», si aprono e chiudono col triangolo, si rinominano con doppio clic; il «⋯» di una cartella fa «Nuova cartella qui dentro», «Rinomina…», «Togli cartella» (i file tornano fuori, non si cancellano); il «⋯» di un file fa «Sposta in…». Importare una cartella crea le cartelle uguali a quelle del disco. Tutto si salva nel progetto e nella sessione; i progetti di prima si aprono con i file fuori dalle cartelle
- **Da provare (passo 6b)** (con Pecia.app ricostruita al passo 8, o `npm run tauri dev` in `app/`): (a) trascina la cartella `esempi` nella libreria: compare la cartella «esempi» con dentro i file (e le sue sottocartelle, se ci sono). (b) Pulsante cartella accanto a «LIBRERIA»: nasce «Nuova cartella» col nome da scrivere; scrivi «Stampa» e Invio. In alto compare «— Modificato». (c) Sul PDF del libro, «⋯» › «Stampa»: il file va lì. (d) Chiudi e apri il triangolo di «esempi». (e) Doppio clic su «Stampa», rinominala «Tipografia»: il file resta dentro. (f) «⋯» sulla cartella › «Togli cartella»: il file torna fuori. (g) ⌘S, ⌘Q, riapri: le cartelle sono come le hai lasciate. Dimmi se l'aspetto dell'albero ti convince (rientri, triangoli, «⋯» che compare passando col mouse)
- **Da provare (passo 6a)**: trascina la cartella `esempi` nella libreria (o «Aggiungi cartella…» sotto la libreria, o File › Aggiungi cartella alla libreria… ⌥⇧⌘O): entrano tutti i file che Pecia sa leggere, anche nelle sottocartelle; restano fuori i file nascosti, «Versioni precedenti» e le cartelle di uscita degli strumenti; oltre 500 file prende i primi 500 e lo dice. **Non provato da me nell'app vera**
- **Da provare (passo 5)**: (a) ⌘, e metti «Ogni 1 minuti». (b) Apri o salva un progetto, togli un file dalla libreria: «— Modificato». Dopo circa un minuto, senza toccare nulla, deve diventare «— Salvato automaticamente alle …». (c) Imposta «Mai», modifica: deve restare «Modificato». (d) Su «Senza titolo» con file in libreria non deve salvare da solo né aprire finestre. **Non provato da me nell'app vera**; provata nel nucleo la lettura delle impostazioni nuove e vecchie
- **Da provare (passo 4)**: (a) apri un progetto (o salvane uno in `esempi`), scegli il manoscritto, apri Conta parole, cambia una tariffa e premi il pulsante: in alto «— Modificato». (b) ⌘S, esci con ⌘Q, riapri Pecia: Conta parole è aperto con la tua tariffa e, sul manoscritto, c'è il risultato con il rapporto. (c) Apri Pulisci senza cambiare nulla e torna indietro: **non** deve comparire «Modificato» (se compare, dimmelo). (d) In Crea copertina sul libro cambia il titolo; scegli un altro file e torna al libro: il titolo cambiato c'è ancora. (e) File › Nuovo progetto e poi Apri recenti: torna tutto. **Non provato da me nell'app vera** (il Mac non mi lascia comandare le app); provati nel nucleo il salvataggio e la riapertura di scelte e risultati, la cartella spostata, i risultati spariti e i progetti del passo 3
- **Da provare (passo 3)**: apri Pecia.app. (a) In alto al centro c'è «Senza titolo» (con «— Modificato» se la libreria ha già dei file). (b) File › Salva (⌘S): scegli dove, per esempio la cartella `esempi`, nome «Prova»: in alto compare «Prova» senza «Modificato». (c) Togli un file dalla libreria: ricompare «— Modificato». (d) ⌘Q: deve chiedere se salvare; prova Annulla (non esce), poi ⌘Q e Salva. (e) Riapri Pecia: torna «Prova» com'era. (f) File › Nuovo progetto: libreria vuota, «Senza titolo». (g) File › Apri recenti › Prova: torna la libreria. (h) Cambia la lingua nelle Impostazioni (⌘,): il menu passa all'inglese. (i) In un campo di testo di Crea copertina, ⌘C e ⌘V funzionano ancora. (l) Il pallino rosso della finestra con modifiche non salvate chiede anche lui. **Non provato da me**: il menu e la domanda nell'app vera (il Mac non mi permette di comandare le app); provati nel nucleo il salvataggio, la riapertura, la cartella spostata, i file spariti, i recenti e i file sbagliati
- **Prima, sempre oggi**: passo 2 della 0.3 (motore Python sempre acceso, anteprima da ~0,5 a ~0,23 s per cambio); passo 2 in parte (anteprima da ~0,9 a ~0,5 s); passo 1 della 0.3, dimagrimento 194 → 94 MB (43 MB compressa)
- **Nome GitHub** (30/11/2026, chiesto da te): nel progetto ogni riferimento è già passato a **pecia-suite** (istruzioni, configurazione, identificativo dell'app `io.github.pecia-suite.pecia`, decisione nuova; il diario resta com'era). **Fatto**: organizzazione rinominata da te, collegamento del repository aggiornato a `pecia-suite/pecia` e controllato
- Prova di chiusura della 0.2 (passo 10): automatica, il libro d'esempio fa tutto il giro nel nucleo dell'app. Passa
- Passo 9, fatto prima nella stessa giornata: **Esporta per social e negozi** (modulo Immagini): 8 formati a spunte, immagine intera su un fondo (colore preso dall'immagine, sfocata, bianco o nero) o che riempie il formato, zona sicura delle storie, provino con le fasce coperte in rosso
- Passo 8, fatto prima nella stessa giornata: **selettore colore professionale** in Crea copertina (RGB, HSB, CMYK, Lab, HEX, contagocce, profilo di stampa, avviso fuori gamma e inchiostro) con l'anteprima che cambia all'istante mentre trascini; il CMYK scelto finisce nell'IDML
- **Prove**: `prove/prova_tutto.sh` passa, con due controlli nuovi: il motore acceso risponde, passa gli errori e una copertina per la tipografia non lascia tracce in quella dopo (nucleo); il motore risponde da dentro Pecia.app (pacchetto). Pecia.app ricostruita. **Non provato a mano**: la sensazione di velocità nell'app vera (non ho usato l'app con mouse e tastiera). Non provati da te: passi 7, 8 e 9 della 0.2
- **Problemi aperti**: (1) solo Apple Silicon (secondo Python prima della beta); (2) peso: 94 MB nella versione definitiva (massimo 100 rispettato), ideale sotto i 50: strada in `docs/03_ARCHITETTURA.md`; (3) il vecchio `dizionari/parole.txt` dentro l'app resta letto; (4) alcuni testi degli script citano ancora Finder, Affinity o tec-it (Prepara immagini, rapporto della copertina): da rendere neutri quando si toccano; (5) UX della scelta dei file («Dopo la 1.0», n. 11); (6) nomi di stile neutri alla 0.5; altre lingue alla 0.6; (7) `libro_esempio.pdf` ha 16 pagine; (8) Prepara immagini lavora su un file per volta; (9) le copertine fatte prima di oggi non hanno il file .pecia; (10) KDP non pubblica rimbocco e cartoni della copertina rigida: valori da confrontare col template; (13) nella scelta del colore del titolo c'è ancora la voce «Blu di Genova»: nome legato a un gusto locale, da rendere neutro o togliere (principio 8); (11) le copertine salvate prima del passo 5 con «Colore del disegno: Automatico» lo tengono quando le modifichi; (14) anteprima dal vivo con un disegno scontornato: ~0,35 s a cambio per rifare lo scontorno a piena risoluzione; si può ricordare tra un cambio e l'altro (lavoro dentro copertina.py, da fare se lo senti lento); (15) Windows: il motore acceso usa `fork`, che lì non c'è; per ora Windows avvierebbe lo script a ogni cambio come prima; (12) Letteraria (biblioteca) e Titolo verticale scelgono ancora il pastello dalla tavolozza in base al titolo: è il loro carattere, ma da rivedere se non ti convince
- **Decisioni del curatore (30/11/2026)**: tappa «Progetti e leggerezza» confermata come **0.3** (Mockup 0.4, IDML 0.5, Lingua 0.6); dentro anche l'importazione di cartelle intere. Peso: massimo 100 MB per l'app di base, ideale sotto i 50. Il `.pecia` diventa un vero file di progetto come in Photoshop o Premiere. Pecia leggera e scattante, anche su un portatile vecchio con Linux da chiavetta, ma con l'aspetto di un programma professionale (principi 5 e 9 di `docs/01_VISIONE.md`). Ricolorazione automatica del disegno: come spunta, spenta di partenza
- **Direzione del curatore (30/11/2026)**: a un certo punto **riscrivere tutto in modo nativo** (più integrato, leggero e scattante, «il software dei sogni»), anche se richiede più tempo. Proposta da discutere: farlo dopo la 1.0 (così la 1.0 esce con strumenti che funzionano e provati), una tappa per volta, uno strumento alla volta, con le prove di oggi come metro (stessi risultati); da scrivere in `docs/02_ROADMAP.md` e `docs/07_DECISIONI.md` quando lo confermi. La regola di CLAUDE.md «non riscrivere gli script prima della 1.0» resta finché non decidi diversamente
- **Richiesta del curatore (02/12/2026)**: Pulisci con stili generici + editor di stili in tempo reale (stile copertine, compatibile IDML, schede come InDesign/Affinity, base compresa, anteprima con paragrafi vicini; spunto da designcraft): scritta in `docs/02_ROADMAP.md` (0.5) e `docs/07_DECISIONI.md`. Non si comincia prima di chiudere 0.3 e 0.4
- **Prossimo passo**: passo 7 della 0.3 («Raccogli i file…»), poi 8: vedi `docs/09_PASSI_AUTONOMI.md`
- **Modello per la prossima sessione**: Opus, effort medio (`/model opus`, `/effort medium`): libreria a cartelle: lavoro di struttura e interfaccia, meglio Opus effort medio (`/model opus`, `/effort medium`)
- **Richiesta del curatore (30/11/2026)**: selettore colore come in Affinity o Photoshop (slider, RGB o CMYK, profilo colore) e anteprima che non fa aspettare. Deciso: selettore al passo 8 (dopo la gestione dei profili del passo 7); anteprima più veloce in generale alla 0.3 (motore Python tenuto acceso)
- **Da provare: la prova a mano di chiusura della 0.2** (quando hai tempo; se qualcosa non va dimmelo e si sistema prima della 0.3). Apri Pecia.app e trascina nella libreria `esempi/libro_esempio.pdf`, `esempi/manoscritto_esempio.docx` e un'immagine tua (non di un cliente) per la copertina. Poi, in ordine: (1) Stampa › **Controlla PDF** sul libro. (2) Stampa › **Gabarit**. (3) Copertina › **Crea copertina** con il libro scelto e l'immagine come copertina; nella scheda Colori apri il **selettore** («+» arcobaleno): trascina nel quadrato e guarda se l'anteprima segue subito; prova CMYK, l'HEX #405AFF (deve dire «Fuori gamma»), il contagocce, il profilo «uso mano»; premi Crea copertina. (4) Stampa › **Crea ebook** sul libro, con la copertina appena fatta (l'anteprima PDF). (5) Immagini › **Prepara immagini** sul manoscritto, Colore CMYK patinata: in Affinity le immagini dicono ISO Coated v2; c'è `didascalie.txt`; poi rifallo «Per: il web». (6) Dalla copertina (l'anteprima PDF): Copertina › **Palette** e **Miniatura**, Immagini › **Esporta per social** (guarda il provino; prova «sfocata» e «Riempie il formato»). Se tutto torna, la 0.2 è chiusa: dimmelo e la segno

### Piano della tappa 0.3 · Progetti e leggerezza (un passo per sessione)
Si chiude quando l'app di base pesa meno di 100 MB e un libro si chiude, si riapre il giorno dopo con tutti i file e le scelte, e si consegna senza aver perso nulla.
1. ✅ Dimagrimento: 194 → 94 MB (43 MB compressa) senza riscrivere nulla; la prova del pacchetto fallisce oltre i 100 MB
2. ✅ Anteprima scattante: il motore Python resta acceso tra un cambio e l'altro (anteprima della copertina e selettore)
3. ✅ File di progetto `.pecia`: menu File (Nuovo, Apri, Apri recenti, Salva ⌘S, Salva con nome ⇧⌘S, Chiudi), nome del progetto nella finestra con il segno delle modifiche, domanda prima di chiudere senza salvare
4. ✅ Dentro il progetto: libreria, scelte e stato di ogni strumento, controlli fatti e risultati; riaperto resta com'era
5. ✅ Salvataggio automatico dopo il primo salvataggio, con l'intervallo nelle preferenze
6. ✅ Libreria più potente: importare una cartella intera (6a), cartelle e sottocartelle del progetto (6b), file sempre disponibili e file del progetto (6c)
7. «Raccogli i file»: copia accanto al progetto tutti i file usati (come il pacchetto di InDesign)
8. Prova di chiusura della 0.3; Pecia.app ricostruita

### Piano della tappa 0.2 (un passo per sessione)
Si chiude quando il libro d'esempio va dal PDF impaginato a copertina, ebook e immagini pronte senza uscire dall'app.
1. ✅ Modulo Stampa: Controlla PDF e Gabarit (anche senza file); libro d'esempio impaginato
2. ✅ Crea ebook e Prepara immagini nell'app (così come sono); l'anteprima mostra immagini e PDF prodotti
3. ✅ Pannello opzioni completo: schede, colori, caratteri, testi lunghi, immagini → Crea copertina nell'app così com'è oggi, con l'anteprima dal vivo
4. ✅ Crea copertina, riordino: 9 famiglie e scelte che seguono lo stampatore (codice a barre, editore sul dorso, prezzo) al posto del profilo «Italiano»; misure ricontrollate sulle guide ufficiali aggiornate di KDP, IngramSpark e Lulu; prova di ogni famiglia con ogni stampatore
5. ✅ Famiglia Illustrazione rifatta neutra: colori dalla carta e dal disegno, niente ricolorazione automatica, prova con disegni inventati
6. ✅ Strumenti nuovi: Palette dalla copertina (campioni .ase) e Miniatura in negozio (vetrina e controllo del titolo)
7. ✅ Prepara immagini potenziato: grigi con profilo per gli interni, stampa in TIFF/JPG (RGB o CMYK con profili liberi standard), web (WebP/JPG sRGB), ordine del testo e didascalie
8. ✅ Selettore colore professionale (chiesto dal curatore il 30/11/2026): slider RGB, HSB, CMYK e Lab, HEX, contagocce dall'immagine, profilo colore scelto (usa la gestione del colore del passo 7), avviso se il colore esce dalla gamma di stampa; l'anteprima cambia il colore all'istante mentre si trascina e rifà la copertina intera quando si lascia lo slider
9. ✅ Strumento nuovo: Esporta per social e negozi, con ritaglio guidato (intera su fondo o riempi con la parte da tenere), zona sicura delle storie e provino
10. ✅ Prova di chiusura della 0.2 sul libro d'esempio (automatica, nel nucleo dell'app); Pecia.app ricostruita. Manca la tua prova a mano

### Piano della tappa 0.1 (fatta)
1. ✅ Guscio: finestra Tauri + Svelte con i tre pannelli, palette, testi IT/EN
2. ✅ Ponte: il nucleo avvia gli script con `--spec`; il pannello destro disegna le opzioni (Pulisci per primo)
3. ✅ Libreria ed esecuzione: trascinare i file nella libreria; premere il pulsante dello strumento; avanzamento; il rapporto nell'anteprima; uscite in una cartella nuova accanto al file; errori in italiano semplice
4. ✅ Python incluso: uv dentro l'app, Python e librerie preparati al primo avvio; prova su un utente del Mac che non ha mai visto gli script
5. ✅ Primo avvio: scelta del profilo (autore, editore, grafico, tutto) e impostazioni (lingua dell'interfaccia, cartella personale)
6. ✅ Gli altri strumenti di testo: Conta parole, Confronta documenti, Elenco correzioni, Indice dei nomi, con le prove in `/prove`
7. ✅ Pacchetto Pecia.app e prova finale; testi di Pulisci resi neutri rispetto ad Affinity

### Cosa è rimasto fuori da /strumenti
Sorgente: la cartella di lavoro di Pulisci 5.7, fuori dal repository e non modificata. Restano fuori: appunti e stato di lavoro di Pulisci (citano lavori veri), file di costruzione di una copertina di un cliente, un profilo di editore reale, il genovese (pacchetto facoltativo dopo la 1.0), gli script Affinity, le azioni rapide del Finder con l'installatore.

## Tappe

| Tappa | Stato |
| --- | --- |
| 0 · Preparazione | fatta (29/11/2026) |
| 0.1 · Il guscio | fatta, da provare a mano |
| 0.2 · Stampa e immagini | fatta in automatico (30/11/2026), da provare a mano |
| 0.3 · Progetti e leggerezza | in corso (passo 7 di 8) |
| 0.4 · Mockup | da fare |
| 0.5 · IDML e stili | da fare |
| 0.6 · Lingua e autori | da fare |
| 0.9 · Beta privata | da fare |
| 1.0 · Release pubblica | da fare |

## Diario

<!-- Una riga per sessione, la più recente in alto: data · cosa è stato fatto · cosa provare -->
- 2026-12-02 · Tappa 0.3 passo 6c: file sempre disponibili (puntina), ricordati nelle impostazioni e non nel progetto · seguire «Da provare (passo 6c)»
- 2026-12-02 · Tappa 0.3 passo 6b: cartelle del progetto nella libreria (nuova, rinomina, togli, sposta in), importazione che le crea come sul disco; progetti di prima ancora leggibili · seguire «Da provare (passo 6b)»
- 2026-12-02 · Tappa 0.3 passo 6a: importare una cartella intera · seguire «Da provare (passo 6a)»
- 2026-12-02 · Tappa 0.3 passo 5: salvataggio automatico dei progetti già salvati, intervallo nelle Impostazioni (2 min di partenza) · seguire «Da provare (passo 5)»
- 2026-11-30 · Tappa 0.3 passo 4: nel progetto (e nella sessione) anche strumento aperto, scelte di ogni strumento e risultati con il rapporto; percorsi relativi ovunque · seguire «Da provare (passo 4)»
- 2026-11-30 · Tappa 0.3 passo 3: file di progetto `.pecia`, menu del Mac (File con Nuovo, Apri, Recenti, Salva, Salva con nome, Chiudi), nome e «Modificato» nella barra, domanda prima di chiudere; sessione che sopravvive a una chiusura brusca · seguire «Da provare (passo 3)»
- 2026-11-30 · Tappa 0.3 passo 2 finito: motore Python sempre acceso per l'anteprima dal vivo (da ~0,5 a ~0,23 s per cambio), anteprima provvisoria senza compressione, attesa 200 ms · in Crea copertina cambiare scelte con una foto e con un disegno
- 2026-11-30 · GitHub passato a pecia-suite (controllato); tappa 0.3 passo 2 in parte: anteprima dal vivo ~2 volte più veloce · in Crea copertina cambiare scelte e sentire la differenza
- 2026-11-30 · Tappa 0.3 passo 1: dimagrimento 194 → 94 MB (43 compressa), peso come regola della prova; riferimenti a GitHub passati a pecia-suite · rinominare l'organizzazione su GitHub
- 2026-11-30 · Tappa 0.2 passo 10: prova di chiusura automatica (giro completo del libro d'esempio nel nucleo); piano della 0.3 · prova a mano di chiusura della 0.2 (vedi «Da provare»)
- 2026-11-30 · Tappa 0.2 passo 9: Esporta per social e negozi (8 formati, intera su fondo o riempi, zona sicura delle storie, provino) · seguire «Da provare» (b)
- 2026-11-30 · Tappa 0.2 passo 8: selettore colore professionale (RGB, HSB, CMYK, Lab, profilo di stampa, fuori gamma, inchiostro, contagocce) con anteprima istantanea; CMYK scelto dritto nell'IDML · seguire «Da provare» (a)–(e)
- 2026-11-30 · Piano del selettore colore (passo 8) e dell'anteprima scattante (0.3); tappa 0.2 passo 7: Prepara immagini con gestione del colore (profili liberi basICColor), uscita web e didascalie · seguire «Da provare» (a)–(c)
- 2026-11-30 · Spunta per la ricolorazione automatica del disegno; tappa 0.2 passo 6: Palette dalla copertina e Miniatura in negozio · seguire «Da provare» (a)–(c)
- 2026-11-30 · Tappa 0.2 passo 5: famiglia Illustrazione neutra (fondo dalla carta del disegno, titolo nel tocco di colore, niente ricolorazione automatica), prova con disegni inventati e confronto prima/dopo · guardare `confronto_prima_dopo.pdf`
- 2026-11-30 · Controllo: copertine identiche a prima con le stesse scelte (38 su 38); corretto il peso dei font variabili nell'anteprima (fontTools) · provare Regular/ExtraBold nell'anteprima
- 2026-11-30 · Tappa 0.2 passo 4: Crea copertina in 9 famiglie, scelte che seguono lo stampatore al posto del profilo Italiano, misure ricontrollate sulle guide, prova delle 76 copertine con provino · seguire «Da provare»
- 2026-11-30 · Roadmap riordinata: «Progetti e leggerezza» diventa la 0.3 (Mockup 0.4, IDML 0.5, Lingua 0.6); obiettivo di peso 100 MB (ideale 50) con il conto di dove va oggi · niente da provare
- 2026-11-30 · Direzione del curatore scritta nei documenti: .pecia come file di progetto (0.3 confermata), leggerezza anche su Linux vecchio da chiavetta, aspetto da programma professionale · niente da provare
- 2026-11-30 · Dopo il passo 3: Modifica copertina (scelte salvate in .pecia, versioni precedenti conservate), campo pagine al centro, libreria ricordata; proposta tappa 0.3 Libreria e progetti · seguire «Da provare» (b)–(e)
- 2026-11-30 · Tappa 0.2 passo 3: Crea copertina nell'app con pannello a schede (tinte, caratteri con campione, testi lunghi, immagini dalla libreria) e anteprima dal vivo · seguire «Da provare» (b)–(g)
- 2026-11-30 · Tappa 0.2 passo 2: Crea ebook e Prepara immagini nell'app, anteprima di immagini e PDF al centro · seguire «Da provare» (f)–(h)
- 2026-11-30 · Piano della 0.2; passo 1: modulo Stampa (Controlla PDF, Gabarit anche senza file), libro d'esempio impaginato · seguire «Da provare»
- 2026-11-30 · Tappa 0.1 passo 7: testi neutri rispetto ad Affinity, app ricostruita, tutte le prove passano · prova a mano di chiusura
- 2026-11-30 · Tappa 0.1 passo 6: Confronta documenti, Elenco correzioni, Indice dei nomi dentro l'app, con prove · seguire «Da provare»
- 2026-11-30 · Tappa 0.1 passo 5: benvenuto con scelta del profilo, impostazioni (lingua, profilo, cartella personale), parole personali fuori dall'app · aprire l'app e seguire «Da provare»
- 2026-11-30 · Tappa 0.1 passo 4: Python 3.13 con le librerie dentro Pecia.app, niente uv per l'utente; prova del pacchetto su «Mac nuovo» · Pecia.app su un altro Mac o utente
- 2026-11-30 · Prove automatiche (`prove/prova_tutto.sh`): strumenti, ponte, interfaccia · lanciarlo e leggere «Tutte le prove sono passate»
- 2026-11-30 · Tappa 0.1 passo 3: libreria con trascinamento, esecuzione, rapporto nell'anteprima · trascinare l'esempio e premere Pulisci
- 2026-11-30 · Tappa 0.1 passo 2: il ponte (`--spec` → pannello opzioni) · aprire Pecia, cliccare Pulisci
- 2026-11-30 · Tappa 0.1 passo 1: Rust e Node installati, app Tauri con i tre pannelli, IT/EN · aprire Pecia.app
- 2026-11-29 · Tappa 0 chiusa: repository pubblico su GitHub (pecia-project/pecia) · controllare la pagina del repository
- 2026-11-29 · Tappa 0 con Claude Code: repository locale, licenza, README, crediti, cartelle, logo (diritti riservati), esempi, script di Pulisci ripuliti in /strumenti e provati; decisioni su font e lingue · provare gli esempi, poi primo commit e pubblicazione
- 2026-11-29 · Scelti organizzazione GitHub (pecia-project), slogan, palette (accento #405AFF) e logo ¶ in tre versioni (cartella Logo Pecia)
- 2026-11-29 · Scelto il nome: Pecia
- 2026-11-29 · Documenti di progetto, roadmap e handoff pronti
