# Proposta · Progetto non distruttivo, componenti, mockup e script

*Scritta il 2 dicembre 2026 su richiesta del curatore. Da approvare: niente di questo è ancora nel codice. Le decisioni tecniche sono riassunte in `07_DECISIONI.md`, i passi in `STATO.md`, le idee per dopo in `02_ROADMAP.md`.*

## Il problema, in una riga

Oggi la libreria è un cassetto: ci entra di tutto, ogni strumento lascia uscite accanto ai file, e dopo pochi passaggi non si capisce più che cosa viene da cosa, che cosa è aggiornato e che cosa no. Più strumenti aggiungiamo, peggio diventa. Serve una struttura prima di continuare a riempirla.

## L'idea: il libro, le sue fonti, le operazioni

Il modello è quello che ha reso Lightroom un programma da professionisti: **il file di partenza non si tocca mai; quello che fai è una ricetta, e i file finiti si rifanno dalla ricetta quando serve.** In Lightroom il negativo resta com'è, lo sviluppo è un elenco di regolazioni, le esportazioni si rigenerano. Per Pecia: il manoscritto resta com'è, Pulisci è un'operazione con le sue scelte, il DOCX pulito e l'IDML si rifanno da lì.

### 1. Un progetto è un libro

Un file `.pecia` = un titolo (un'edizione). Dentro ci sono tre cose:

- **La scheda del libro**: titolo, sottotitolo, autore, editore, collana e numero, ISBN (cartaceo ed ebook), lingua, formato, pagine, carta, legatura, prezzo. **Un posto solo.** Oggi Copertina, Ebook, Gabarit e Mockup chiedono ognuno titolo, autore, formato e pagine: con la scheda li leggono da lì (e si possono cambiare per una singola operazione, se serve). Le pagine si leggono da sole dal PDF dell'interno; il dorso si calcola da pagine e carta.
- **Le fonti**: i file che arrivano da fuori, ognuno con un **ruolo**.
- **Le operazioni**: quello che Pecia fa con le fonti, con le uscite sotto.

### 2. Le fonti hanno un ruolo (e un tipo di file)

| Ruolo | File accettati | Note |
| --- | --- | --- |
| Manoscritto | .docx, .odt, .md, .txt | Una versione attuale, le precedenti tenute (v1, v2…) |
| Interno impaginato | .pdf, .idml | Il PDF per i controlli e i mockup |
| Copertina | .pdf, .idml, .jpg/.png, o una copertina fatta con Pecia | Distesa (quarta, dorso, prima) o solo il fronte |
| Immagini | cartella o più file .jpg/.png/.tif/.psd | L'unico ruolo con più file insieme |
| Materiali | foto dell'autore, logo dell'editore, font scelti | Li usano Copertina e Mockup |
| Altri file | qualsiasi | Riferimenti: si vedono, nessuno strumento li usa da soli |

- **Un ruolo, un tipo**: è la tua idea, con una correzione: non un file per tipo, ma **una versione attuale per ruolo, con le versioni precedenti tenute**. Così Confronta documenti diventa naturale: «Manoscritto v2 contro v1», senza cercare i file. E Controlla PDF confronta da solo l'interno con il manoscritto attuale.
- **Trascinando un file** Pecia propone il ruolo (un .docx è un manoscritto; un PDF di una pagina larga è una copertina distesa, uno di molte pagine è un interno). Se non è sicuro chiede con un menu, mai con un errore.
- **Una nuova versione** (l'autore manda le correzioni): si trascina sul ruolo, diventa la v2, la v1 resta. Le operazioni che partivano dalla v1 diventano «da rifare».

### 3. Le operazioni, come gli effetti dei livelli di Photoshop

Sotto ogni fonte, nella libreria, ci sono le sue operazioni, una riga ciascuna, come gli effetti sotto un livello:

```
▾ Manoscritto · romanzo_v2.docx                       v2
    👁  Pulisci           Italiano · caporali · revisioni    ● aggiornato
    👁  IDML              Stili generici · 13 × 21           ● da rifare
    👁  Ebook             EPUB 3 · copertina dalla scheda    ● aggiornato
    ○  Indice dei nomi   —                                  spento
▾ Copertina · Pecia (brossura con alette)
    👁  Mockup 3D         Studio · 4 formati                 ◌ in coda
```

- **La riga** dice in breve le scelte; un clic apre le scelte a destra (il pannello di oggi).
- **L'occhio** accende o spegne l'operazione: spenta non si rifà con «Aggiorna tutto» e le sue uscite non entrano nella consegna, ma resta lì con le sue scelte. Non cancella niente.
- **Lo stato** (come in un programma di montaggio): aggiornato, **da rifare** (è cambiata la fonte, la scheda o un'operazione da cui dipende), in coda, errore. In alto un pulsante **«Aggiorna tutto»** rifà solo quello che è da rifare.
- **Le catene**: alcune operazioni partono dall'uscita di un'altra (IDML dal DOCX pulito; Mockup 3D dalla copertina). Pecia lo sa: se cambi Pulisci, l'IDML diventa «da rifare» da solo.
- **Le uscite** stanno sotto la loro operazione (si aprono con il triangolino), con anteprima al centro, «Mostra nel Finder» e «Usa come fonte» (per esempio il DOCX pulito come nuovo manoscritto).
- **Varianti**: un'operazione si può duplicare («Mockup 3D · Studio» e «Mockup 3D · Biblioteca»), come le copie virtuali di Lightroom.
- **A destra**, con una fonte selezionata: le sue operazioni e **«Aggiungi operazione»** con solo gli strumenti che hanno senso per quel ruolo. Il catalogo completo degli strumenti resta, ma non è più la porta principale.

### 4. Dove finiscono i file

- **Progetto salvato**: una cartella sola accanto al `.pecia`, «Libro – Uscite», con una sottocartella per operazione («Pulisci», «Mockup 3D · Studio»…). Le fonti restano dove sono, intatte. Oggi le uscite nascono accanto a ogni file di partenza, e con dieci strumenti la cartella del cliente si riempie: una cartella di uscite per progetto è quello che fanno InDesign (pacchetto) e Lightroom (esportazioni).
- **Progetto senza titolo**: come oggi, cartelle «… – Strumento» accanto al file.
- **Rifare un'operazione non sovrascrive mai**: le uscite di prima vanno in «Versioni precedenti» (come fa già Modifica copertina) e si possono riprendere dalla storia.
- **Togliere** un'uscita o un'operazione la mette nel **Cestino del progetto** (una cartella nascosta accanto al progetto), mai cancellata davvero. «Svuota il cestino del progetto» è un comando a parte, con domanda.

## Storia: ogni passaggio si annulla

### Annulla e Ripeti, dappertutto

Ogni azione è un passo: aggiungere o togliere una fonte, cambiare un ruolo, una scelta, la scheda, eseguire un'operazione, accenderla o spegnerla, spostare, rinominare. **⌘Z** annulla, **⇧⌘Z** ripete, sempre, anche dopo aver salvato. Annullare un'esecuzione non cancella file: rimette come attuali le uscite di prima e mette le nuove tra le versioni.

### Il pannello Storia

Come in Photoshop: un elenco dei passi con l'ora («14:32 · Pulisci › Virgolette: caporali»), il più recente in fondo.

- **Clic su un passo**: il progetto torna com'era in quel momento; i passi dopo diventano grigi e si possono ancora riprendere finché non fai un'azione nuova.
- **Istantanee**: «Prima di mandare all'editore», con un nome; si tornano a vedere quando vuoi.
- **La storia si salva nel `.pecia`** (gli ultimi 200 passi e tutte le istantanee): riaprendo il progetto domani, si può ancora tornare indietro. Photoshop la perde alla chiusura; qui no, perché i file di Pecia sono piccoli.

### Annullare un singolo passo a metà dell'opera

È la cosa che chiedi, e la storia lineare da sola non la fa (in Photoshop, tornare a un passo butta tutti quelli dopo). Proposta: **tasto destro su un passo › «Annulla solo questo»**.

- Pecia crea un passo nuovo che rimette **solo quel valore** com'era prima, lasciando tutto il resto. Esempio: alle 10 hai messo i caporali in Pulisci, poi hai lavorato un'ora su copertina e mockup; «Annulla solo questo» sui caporali rimette le virgolette di prima, e copertina e mockup restano.
- Le operazioni che dipendono da quel valore diventano «da rifare» (Pecia le elenca prima di procedere).
- Se un passo dopo ha toccato **la stessa cosa** (hai cambiato le virgolette ancora alle 11), Pecia lo dice e propone di tornare a quel punto invece.
- Funziona perché le operazioni sono ricette: annullare una scelta non vuol dire disfare un file, vuol dire rifarlo.

## Preimpostazioni, flussi, lotti, modelli

Quattro livelli, dal più piccolo al più grande:

1. **Preimpostazione** (preset): le scelte di uno strumento con un nome («Pulisci · Saggistica inglese»). Quelle di Pecia, neutre, più le tue. Si esportano e si danno a un collega.
2. **Flusso**: una sequenza di operazioni con le loro preimpostazioni («Manoscritto → Pulisci → IDML → Ebook → Controlla PDF»). Applicato a un manoscritto, crea tutte le operazioni in un colpo.
3. **Lotto**: lo stesso flusso o preimpostazione su molte fonti o molti progetti insieme (dieci manoscritti di una collana, i mockup di sei libri). Una finestra a parte, come «Elabora file multipli» di Photoshop: scegli i file, scegli cosa fare, guardi la coda; alla fine una tabella con l'esito di ognuno. Gira nella stessa **coda dei lavori** prevista per le rese 3D (passo 5 della 0.4).
4. **Modello di progetto**: ruoli, flussi e una scheda già riempita a metà (editore, collana, formato, carta, prezzo). «Nuovo da modello» per ogni libro di una collana.

## Componenti: Blender e LanguageTool

### Principi

- **Sono potenziamenti, non requisiti** (curatore, 02/12/2026): il pacchetto base deve fare da solo almeno il 90% del lavoro, senza scaricare niente. LanguageTool potenzia il controllo di grammatica e stile (le regole e i dizionari di Pecia funzionano già senza); Blender serve solo ai mockup 3D fotorealistici (Mockup 2D e l'anteprima 3D dal vivo non ne hanno bisogno). Le schede lo dicono chiaramente: «facoltativo, per…».
- **Cercare sul Mac è automatico; andare in rete è sempre un clic.** Trovare un programma già installato è locale e istantaneo, quindi si fa da solo (all'apertura di uno strumento che lo usa e nelle Impostazioni). Scaricare, o anche solo chiedere qual è l'ultima versione, usa la rete: solo quando premi un pulsante.
- **Mai bloccare il resto.** Senza Blender o LanguageTool tutto il resto funziona; lo strumento che li usa mostra una scheda che spiega e offre di installarli.
- **Mai toccare le installazioni dell'utente.** Un Blender già sul Mac si usa, non si sposta né si aggiorna. Quello scaricato da Pecia sta nella sua cartella (`Application Support/Pecia/Componenti`) e si toglie dalle Impostazioni (finisce nel Cestino).
- **Dove**: una sezione **«Componenti»** nelle Impostazioni, con una scheda per componente, e la stessa scheda, più piccola, dentro lo strumento che ne ha bisogno.

### La scheda di un componente

```
Blender                                         ● Trovato · 5.3.0
Il motore che disegna i mockup 3D fotorealistici. È gratuito e libero;
Pecia lo usa in silenzio, non devi aprirlo né imparare a usarlo.
Usato da: Copertina 3D, Set di mockup.
/Applications/Blender.app                    [Trova…] [Controlla di nuovo]
```

```
LanguageTool                                    ○ Non installato
Il correttore grammaticale e di stile libero, per le lingue oltre
all'italiano e all'inglese curati da Pecia. Gira sul tuo Mac: il testo non esce.
Serve anche Java (installato insieme, se manca).  ≈ 300 MB
[Scarica e installa]  [Trova…]   ☐ Preferisco scaricarlo dal browser
```

- **Scarica e installa**: in fondo, con barra, MB e tempo che manca, Pausa e Annulla. Puoi continuare a lavorare. Se la rete cade, riprende da dove era.
- **Preferisco scaricarlo dal browser** (spunta): il pulsante diventa «Apri la pagina ufficiale». Quando torni su Pecia, cerca di nuovo da solo; se trova il file appena scaricato nella cartella Download, propone «Ho trovato blender-5.3.0-macos-arm64.dmg nei Download: lo installo io?».
- **Trova…**: finestra del Mac per indicare il programma (Blender.app, oppure la cartella di LanguageTool). Pecia controlla che sia davvero quello e la versione; se no, dice perché in italiano.
- **Più copie trovate**: si usa la più recente compatibile; un menu permette di sceglierne un'altra.

### Blender, nel dettaglio

- **Dove cerca (Mac)**: l'indice di Spotlight per l'identificativo di Blender (trova anche copie con nomi strani o in altre cartelle), poi Applicazioni, Applicazioni dell'utente, Steam, Homebrew, il comando `blender`. Linux e Windows: percorsi standard, Steam, Flatpak, Snap (quando arriveranno quelle versioni).
- **Versione**: si legge chiedendo a Blender stesso; serve una versione minima (quella con cui girano le scene di Pecia). Più vecchia: «Questo Blender è troppo vecchio per Pecia», con Scarica.
- **Scarica**: l'**ultima versione stabile** dal sito ufficiale (download.blender.org), quella giusta per il sistema e il processore (Mac Apple o Intel, Linux, Windows), con il controllo dell'impronta (sha256) pubblicata da Blender. Sul Mac si apre il .dmg senza mostrarlo, si copia Blender.app nella cartella di Pecia, si chiude. Peso: circa 400 MB da scaricare, circa 1 GB installato (il Blender di questo Mac occupa 953 MB); Pecia controlla prima che ci sia spazio.
- **Prova al primo uso**: una resa minuscola (pochi secondi) prima del primo mockup. Se una versione nuova di Blender cambia qualcosa e la prova fallisce, Pecia lo dice e propone la versione **LTS** (quella a supporto lungo), che Blender tiene stabile per due anni.

### LanguageTool, nel dettaglio

- **Quale**: il server libero di LanguageTool (licenza LGPL), che gira sul Mac. **Mai** l'app commerciale di LanguageTool o il suo servizio in rete: mandano il testo fuori.
- **Dove cerca**: un LanguageTool già acceso sul Mac (molti lo tengono acceso per altri programmi), Homebrew, la cartella di Pecia, quella indicata con Trova….
- **Java**: LanguageTool ne ha bisogno (versione 17 o più). Pecia lo cerca anche dove il Mac da solo non guarda: su questo Mac per esempio c'è Java di Homebrew, ma il comando di sistema risponde «nessun Java». Se manca, si scarica insieme a LanguageTool una Java libera (Eclipse Temurin, dal sito Adoptium), solo per Pecia.
- **Scarica**: l'ultima versione stabile ufficiale (LanguageTool-stable.zip, circa 250 MB, più Java circa 50 MB se serve). I dati facoltativi per i controlli avanzati (n-grammi, molti GB) non ora.
- **Acceso solo quando serve**: Pecia avvia il server quando uno strumento lo usa e lo spegne dopo dieci minuti di inattività o all'uscita, così non pesa sulla memoria.

### Cosa cambia rispetto alle regole

La roadmap diceva «versioni fisse e provate» per Blender e LanguageTool. Tu chiedi l'ultima stabile: d'accordo, con tre protezioni al posto della versione fissa: **versione minima**, **prova automatica al primo uso**, **ripiego sulla LTS** se la nuova rompe qualcosa. La rete resta limitata ai siti ufficiali dichiarati (Blender, LanguageTool, Adoptium per Java).

## Blender in Rust: quanto costa davvero

- **Blender** sono alcuni milioni di righe di C e C++. Le parti che servono a Pecia sono il motore di resa **Cycles** (licenza Apache 2.0, esiste anche staccato da Blender) e poco altro. Le scene di Pecia oggi usano Cycles.
- **Staccare Cycles e chiamarlo da Rust** vuol dire: compilarlo con una decina di librerie grosse (immagini, colore, materiali, raytracing), per tre sistemi e più schede grafiche, scrivere il ponte verso Rust, rifare in Rust la costruzione della scena (oggi 1850 righe di Python dentro Blender) e poi **seguire ogni aggiornamento di Cycles per sempre**. Stima onesta: qualche settimana per un prototipo che rende una scena, **mesi** per una cosa solida su Mac, Windows e Linux. Peso finale: forse 100-200 MB invece di 1 GB. Prima della 1.0 non conviene.
- **La strada che consiglio**: due motori con ruoli diversi.
  1. **Anteprima dal vivo nell'app** con three.js (la libreria 3D più usata nei browser, licenza MIT, meno di 1 MB): il libro in 3D nel pannello centrale, lo giri con il mouse, cambi scena e luce e lo vedi subito, senza scaricare niente. È il livello «Lampo» ed è anche abbastanza bello per molte immagini social.
  2. **Blender** solo per le rese «buona» e «finale» fotorealistiche, in coda, quando lo chiedi.
  Così Pecia diventa utile in 3D da subito, anche su un portatile vecchio, e Blender diventa davvero il motore invisibile della visione. Se un giorno il peso di Blender sarà un problema per molti, Cycles staccato resta un'idea per dopo la 1.0.

## Mockup 2D: un generatore tutto fare

Oggi il Mockup 2D fa solo doppie pagine viste dall'alto. Proposta: **uno strumento, più soggetti, le stesse uscite del 3D**.

- **Soggetti** (spunte, se ne scelgono quanti si vuole):
  - Prima di copertina (piatta, con ombra morbida)
  - Copertina distesa (quarta, dorso, prima, con la piega del dorso)
  - Fronte e retro affiancati
  - Dorso (anche ingrandito, per controllare che si legga)
  - Copertina e doppia pagina insieme (la presentazione classica)
  - Doppie pagine (quello di oggi), anche in griglia come un provino
- **Da dove**: la copertina del progetto (fatta con Pecia: formato e dorso già noti; oppure un PDF o un'immagine distesa: Pecia trova il dorso dalle misure) e l'interno impaginato.
- **Uscite**: un **modulo dei formati condiviso** da Mockup 2D, Mockup 3D ed Esporta per social (quadrato, Instagram verticale e 3:4, storie, Pinterest, anteprima link, banner largo, galleria Fiverr, kit completo) e gli stessi fondi (tinta presa dalla copertina, colori della tavolozza, bianco, trasparente). Scegli una volta, vale ovunque.
- **Veloce**: pochi secondi, quindi con anteprima mentre cambi le scelte.

## Le idee di Gemini, filtrate

Tenute (editoriali, utili a chi fa libri):

- **Collana**: più libri della stessa serie in una scena (dorsi affiancati, fronti in fila, pila). Legge le copertine da altri progetti `.pecia`. È il mockup che gli editori chiedono di più.
- **Una scena, tutti i formati**: è il modulo dei formati qui sopra, con il «kit» che esce in una cartella pronta da consegnare.
- **Controlla copertina** (strumento nuovo, nei controlli di stampa): la prima vista come miniatura di uno store (circa 160 px: il titolo si legge?), il dorso alla misura vera, il contrasto del titolo, la copertina in scala di grigi, abbondanza e zone sicure, il riquadro del codice a barre. È il genere di errore che fa rifiutare un file o vendere meno, e nessuno strumento gratuito lo controlla.
- **Piccoli stampati** (ognuno: file pronto per la tipografia con abbondanza **e** mockup): segnalibro, fascetta (quella dei premi e delle ristampe), cartolina e volantino di presentazione, sovraccoperta (c'è già come legatura). Prendono testi e colori dalla scheda e dalla copertina.
- **Atmosfere del 3D**: minimale, materica (carta, lino, legno, luce morbida), scene di genere misurate. Nomi neutri e materiali CC0, mai ambientazioni kitsch.

Lasciate fuori: tazze, magliette, borse e gadget generici (non è lavoro editoriale), sfondi generati con l'IA (contro i principi di Pecia), finte recensioni o stelline.

Per dopo: **catalogo delle novità** di un editore (più libri in un pieghevole), **card con una citazione dal libro** per i social.

## Gli script: si possono riscrivere (regola cambiata)

La regola «non riscrivere gli script prima della 1.0» cade. Al suo posto: **si riscrivono e si dividono quando serve, con una prova che confronta i risultati prima e dopo** sui file d'esempio (stesso testo, stessi stili, immagini uguali entro una tolleranza). Gli script arrivano da Pulisci, cuciti sulle tue abitudini; Pecia deve servire a chiunque.

### Cosa cambia per tutti gli script

- **Una cosa per strumento**: chi cerca «controlla il PDF» non deve trovare dentro anche «confronta due versioni».
- **Testi brevi e neutri**: etichetta di poche parole, una riga di aiuto, valori predefiniti standard. Niente nomi presi da un cliente o da Genova (il colore «Blu di Genova» di Copertina, i nomi di stile del profilo «Italiano», presi dal modello di un editore): diventano generici, e quelli personali del curatore vanno nelle sue preimpostazioni, fuori dal repository.
- **Testi in due lingue** nella descrizione delle opzioni (serve anche per l'interfaccia inglese).
- **Protocollo nuovo** (è il pezzo che rende possibile la struttura sopra):
  - Pecia dice allo script **dove scrivere** (`--uscita cartella`), invece di lasciarlo scegliere;
  - lo script risponde con l'**elenco delle uscite** (quali file, di che tipo, quale è l'anteprima), non solo con l'ultima riga;
  - righe di **avanzamento** per la barra;
  - le **dipendenze** (quali dati della scheda e quali fonti usa), così Pecia sa quando un'operazione è «da rifare».

### Protocollo dell'avanzamento (in uso dal 02/12/2026)

- Lo script racconta a che punto è con righe su **stderr** che cominciano con `PECIA_AVANZAMENTO ` seguite da JSON: `{"fatto": 3, "totale": 12, "testo": "Pagina 3 di 12"}`. `totale` 0 (o assente) = non si sa quanto manca: la barra scorre senza percentuale.
- Si scrive con una funzione sola, `strumenti/condivisi/avanzamento.py`: `avanzamento.passo(fatto, totale, testo)`. Scrive e svuota subito; non solleva mai errori. Testi brevi, in italiano semplice, senza la percentuale (la mette l'interfaccia).
- Uno script che non scrive nulla funziona come prima. Le righe di avanzamento non finiscono mai nei messaggi d'errore.
- Il nucleo legge stderr **mentre lo script gira** e manda all'interfaccia l'evento `strumento` con `{strumento, file, fatto, totale, testo}`.
- **Motore sempre acceso** (`motore.py`): la copia sdoppiata scrive le righe direttamente sul canale delle risposte (variabile `PECIA_AVANZAMENTO_FD`), come righe JSON `{"avanzamento": {…}}` prima della risposta finale; il nucleo le distingue dalla risposta.
- Ogni valore si converte esplicitamente (un numero può arrivare come testo).
- Script che parlano oggi: Copertina 3D (fasi e campioni di Blender), Mockup 2D (una riga per doppia pagina), Prepara immagini (una per immagine), Pulisci ed Ebook (le fasi principali).

### Protocollo delle uscite (in uso dal 03/12/2026)

- Con un progetto salvato il nucleo mette nella variabile d'ambiente **`PECIA_USCITE`** la cartella delle uscite del progetto («Libro – Uscite», accanto al `.pecia`). Senza progetto salvato la variabile non c'è e tutto va come prima, accanto al file.
- Gli strumenti di cui il nucleo prepara la cartella (Confronta, Correzioni, Indice, Controlla PDF, Gabarit, Ebook, Copertina, Mockup, Copertina 3D, Palette) la ricevono già dentro «… – Uscite»: non devono fare niente.
- Gli script che scelgono da soli dove scrivere chiedono la cartella a `strumenti/condivisi/uscite.py`: `cartella_di(sorgente)` restituisce `PECIA_USCITE` se c'è, altrimenti la cartella del file. Il nome della cartella che creano lì dentro resta quello di sempre («romanzo – Pulisci»). Oggi: Pulisci, Conta parole, Prepara immagini, Miniatura in negozio, Esporta per social.
- L'anteprima dal vivo (cartella provvisoria) non riceve mai la variabile.

### Divisioni proposte (da verificare script per script)

| Oggi | Domani |
| --- | --- |
| Pulisci (pulizia, stili, virgolette, ortografia, IDML) | **Pulisci** (testo: spazi, virgolette, trattini, convenzione) · **Assegna stili** · **Ortografia e coerenza** (con LanguageTool) · **Esporta IDML** |
| Controlla PDF (controlli, confronto col manoscritto, confronto tra due PDF) | **Controlla PDF** · **Confronta PDF e manoscritto** · il confronto tra versioni va in **Confronta documenti** |
| Conta parole (scrive il preventivo accanto al file) | Conta parole con il preventivo nelle uscite gestite |
| Copertina (3600 righe) | Lo stesso strumento, ma diviso dentro: calcolo del dorso in comune con Gabarit e con la scheda, impaginazione, colori, codice a barre |
| Prepara immagini (stampa o web) | Resta uno, con due preimpostazioni «Per la stampa» e «Per il web» |
| Formati in Mockup, Esporta social e Copertina 3D | Un modulo dei formati condiviso |

## Ordine proposto

*Confermato dal curatore il 2 dicembre 2026: prima i Componenti, poi la struttura del progetto, poi il resto dei mockup. Il resto della proposta va riletto prima di cominciare la struttura.*

*Stato (03/12/2026): Componenti fatti; della struttura sono fatte la **scheda del libro** e le **fonti con un ruolo** (`.pecia` versione 2, pagine lette dall'interno; vedi `07_DECISIONI.md`). Le **versioni** di una fonte (v1, v2…) non ci sono ancora. Delle **operazioni** è fatto il primo pezzo (03/12/2026): righe sotto le fonti con stato aggiornata / da rifare / in corso / errore, un clic riapre strumento e risultato, uscite in «Libro – Uscite». Mancano occhio, «Aggiorna tutto», catene, varianti, uscite sotto la riga, «Versioni precedenti» e cestino del progetto.*

Le parti dipendono una dall'altra: se continuiamo il 3D sul modello di oggi, poi va rifatto. Proposta:

1. **Componenti** (una sessione, indipendente): la sezione nelle Impostazioni, Blender e LanguageTool trovati, scaricati, indicati a mano.
2. **Struttura del progetto** (cinque o sei sessioni): formato `.pecia` nuovo con passaggio automatico dai progetti di oggi; scheda del libro e fonti con ruolo; operazioni con stato e uscite gestite; Annulla, Ripeti e pannello Storia; protocollo nuovo degli script (prima sugli strumenti più usati).
3. **Mockup**: Mockup 2D tutto fare, anteprima 3D dal vivo, Blender per le rese, coda dei lavori, set completo.
4. **Preimpostazioni, flussi e lotti** (usano la coda dei lavori).
5. **Script**: divisioni e testi neutri, uno strumento per sessione, ognuno con la sua prova di confronto. *Diventata la tappa **0.45 · Strumenti divisi e in due lingue** della roadmap (03/12/2026), dopo i Mockup e prima di IDML e stili; i testi neutri sono già fatti nel giro UX.*

L'editor di stili (0.5) viene dopo la struttura: ci si appoggia (preimpostazioni, scheda del libro).
