# Strumenti

*Ultimo aggiornamento: 29 novembre 2026*

Gli strumenti esistenti vengono da Pulisci 5.7 (azioni rapide del Finder, Python). La descrizione completa del loro comportamento attuale è nel LEGGIMI di Pulisci: questo file dice cosa entra nell'app, per chi e cosa cambia.

## Panoramica

| Modulo | Strumento | Tappa | Profilo | Origine |
| --- | --- | --- | --- | --- |
| Testo | Pulisci | 0.1 | Tutti | esistente |
| Testo | Conta parole | 0.1 (+ cartelle alla 0.6) | Tutti | esistente |
| Testo | Confronta documenti | 0.1 | Editore | esistente |
| Testo | Elenco correzioni | 0.1 | Editore, grafico | esistente |
| Testo | Indice dei nomi | 0.1 | Editore, grafico | esistente |
| Stampa | Controlla PDF | 0.2 | Editore, grafico | esistente |
| Stampa | Gabarit copertina | 0.2 | Tutti | esistente |
| Copertina | Crea copertina | 0.2 | Grafico, autore | esistente |
| Stampa | Crea ebook | 0.2 (+ EPUBCheck alla 0.6) | Tutti | esistente |
| Immagini | Prepara immagini | 0.2 | Tutti | esistente, potenziato |
| Immagini | Esporta per social e negozi | 0.2 | Tutti | nuovo, riusa i formati di Copertina 3D |
| Copertina | Miniatura in negozio | 0.2 | Tutti | nuovo |
| Copertina | Palette dalla copertina | 0.2 | Grafico | nuovo, riusa `sfondo_auto` |
| Mockup | Mockup 2D | 0.4 | Tutti | esistente, nell'app dal 02/12/2026 |
| Mockup | Copertina 3D | 0.4 | Tutti | esistente (0.6) |
| Testo | Pulisci → IDML | 0.5 | Editore, grafico | nuovo |
| Testo | Libreria di stili | 0.5 | Editore, grafico | nuovo |
| Testo | Controllo grammatica e stile (LanguageTool) | 0.6 | Tutti | nuovo |
| Autori | Scheda per l'editore | 0.6 | Autore (e grafico, al contrario) | nuovo |
| Autori | Calcolatore di stampa e royalty | 0.6 | Autore | nuovo |
| Autori | Requisiti KDP e IngramSpark | 0.6 | Autore | nuovo, estende Controlla PDF |
| Autori | Pagine iniziali e finali | 0.6 | Autore | nuovo |
| — | Segnala un problema | 0.9 | Tutti | da Diagnosi per Claude, anonimo |
| Stampa | Imposizione a segnature | dopo | Grafico | nuovo |
| Copertina | Codice a barre ISBN | dopo | Autore, editore | nuovo |
| Testo | Dizionari genovesi | dopo, pacchetto facoltativo | — | esistente (Frisoni 1910, Casaccia 1876) |

Fuori dall'app: i profili e la convenzione legati a un editore reale (già resi generici alla tappa 0: profili «Italiano» e «Italiano – Dizionario a voci», convenzione «Italiano – interventi leggeri»), Diagnosi per Claude nella forma attuale.

## Strumenti esistenti: cosa cambia nell'app

- **Pulisci** — manoscritto (.docx, .doc, .odt, .rtf, PDF con testo) → DOCX pulito con gli stili, rapporto, immagini estratte. Convenzioni: italiano editoriale, italiano leggero, inglese US, inglese UK. Nell'app: le uscite possibili diventano DOCX, IDML o entrambi. Oggi finestra e rapporto parlano solo di Affinity («prepara il manoscritto per Affinity», «dopo il Place in Affinity»): nell'app i testi diventano neutri (InDesign, Affinity e altri programmi). I profili sono generici («Italiano», «Italiano – Dizionario a voci»).
- **Conta parole** — numeri per il preventivo: parole prima e dopo Pulisci, battute, pagine stimate in più formati, stato del manoscritto, conto con le tariffe. Da aggiungere: cartelle editoriali da 1800 battute in evidenza.
- **Confronta documenti**, **Elenco correzioni**, **Indice dei nomi** — invariati; l'elenco correzioni si apre nell'anteprima dell'app invece che nel browser.
- **Controlla PDF** — controlla già testo perso o spostato rispetto al DOCX, note, virgolette, righe lasche e strette, pagine bianche, multipli di 4/8/16, font non incorporati, immagini RGB o sotto 300 dpi, metadati, colophon con verifica della cifra dell'ISBN, confronto tra due versioni. È già il «preflight»: alla 0.6 si aggiungono LanguageTool e le regole di KDP e IngramSpark.
- **Gabarit copertina** — misure ufficiali KDP, IngramSpark, Lulu e tipografia, brossura, alette, rigida, sovraccoperta. Nell'app: il calcolo del dorso è visibile anche da solo, senza immagine.
- **Crea copertina** — copertina intera impostata da rifinire in Affinity. Alla 0.2 si riordinano le impaginazioni e i profili: vedi «Crea copertina: riordino» qui sotto.
- **Crea ebook** — PDF finale → EPUB 3. Alla 0.6: validazione EPUBCheck prima di consegnare.
- **Mockup 2D** — doppie pagine del PDF impaginato. Invariato.
- **Copertina 3D** — mockup realistici con Blender: 12 atmosfere, set completo con galleria, 4 livelli di qualità (lampo 20 s, bozza 1 min, buona 3 min, finale 10 min a scena), 8 formati (gallerie Fiverr e Reedsy, Instagram 4:5 e 3:4, quadrato, storie 9:16, Pinterest, anteprima link, 16:9), kit social, copertina rigida compatta stile self publishing. Nell'app: anteprima Lampo nel pannello e resa finale in coda.

## Crea copertina: riordino (approvato il 29/11/2026, si fa alla tappa 0.2)

Oggi ci sono 19 impaginazioni del fronte, nate libro per libro: alcune si somigliano, due ricalcano una copertina fatta per un cliente, la famiglia illustrata è tarata su uno stile personale e il profilo «Italiano» viene dalle abitudini di un editore. Obiettivo: impaginazioni professionali e neutre, adatte a qualsiasi editore (principio 8 di 01_VISIONE). Si riordinano in **9 famiglie**, che coprono stili diversi senza doppioni. Le impaginazioni simili diventano varianti della stessa famiglia: il codice che le disegna esiste già e si riusa.

| Famiglia | Per cosa | Varianti (dalle impaginazioni di oggi) |
| --- | --- | --- |
| Foto al vivo | Narrativa commerciale, thriller, rosa | al vivo; immagine stirata verso il titolo |
| Riquadro | Saggistica, arte, storia | riquadro; con filetto (cornice); foto nel filetto (classica con foto); dipinto con passe-partout e didascalia (galleria) |
| Fascia | Narrativa, memorie | immagine sopra e testi sotto |
| Illustrazione | Ragazzi, illustrati, poesia | libera su fondo pieno (vignetta); un soggetto al centro (oggetto); nel cerchio (tondo); classica, testi sopra e sotto. **Rifatta neutra** (passo 5 della 0.2): colori presi dall'immagine. Un disegno su carta uniforme tiene la sua carta come fondo (resta com'è); un PNG trasparente va su carta bianca; una foto o un dipinto su un fondo scuro e quieto preso dall'immagine. Se il disegno ha un solo colore accanto al tratto, il titolo prende quel colore, altrimenti è nel colore dei testi. Autore in maiuscolo spaziato come nelle altre famiglie; disco del tondo in un tono appena più scuro del fondo. Lo scontorno si vede solo se scegli un altro fondo; la ricolorazione dei disegni a una tinta è solo una scelta («Colore del disegno», o la spunta «rendilo nero o bianco da solo» se non si legge, spenta di partenza), e se il disegno non si legge il rapporto lo dice. Prova: `prove/prova_illustrazione.sh` |
| Tipografica | Saggistica, letteraria, riedizioni | classica; titolo gigante; titolo verticale |
| Collana | Collane e serie | fascia di colore (collana); schema fisso con numero d'uscita (griglia) |
| Letteraria | Narrativa letteraria | doppio filetto e toni pastello (biblioteca) |
| Modernista | Saggi, design, progetti grafici | carta bianca, testi a sinistra, quadrato di colore (bianca) |
| Archivio | Storia, biografie, fotografia | foto in bicromia con grana |

**Profili dell'editore → scelte che seguono lo stampatore.** Il profilo «Italiano» sparisce. Al suo posto ci sono tre scelte semplici, con valori di partenza che dipendono dallo stampatore scelto (KDP, IngramSpark, Lulu, tipografia):
- *codice a barre*: con KDP lo spazio resta vuoto e lo aggiunge Amazon; con IngramSpark serve il codice; con la tipografia si sceglie;
- *editore sul dorso*: logo oppure nome scritto;
- *prezzo*: nessuno, nel riquadro del codice, oppure su una linguetta.

Le misure (abbondanza, margini di sicurezza, spazio del codice, dorso) vengono già da Gabarit, che segue le guide ufficiali. Alla 0.2 si ricontrollano sulle guide aggiornate e la prova automatica verifica ogni famiglia con ogni stampatore.

**Fatto il 30/11/2026 (passo 4 della 0.2).** Nel pannello: «Famiglia» e poi «Variante». Valori di partenza delle tre scelte, ricavati dalle guide ufficiali ricontrollate quel giorno:

| Stampatore | Codice a barre | Prezzo | Editore sul dorso | Perché |
| --- | --- | --- | --- | --- |
| KDP | lo aggiunge lo stampatore (spazio libero 50,8 × 30,5 mm in basso a destra del retro) | nessuno | logo | KDP aggiunge il codice se l'area è libera; il prezzo cambia da negozio a negozio |
| IngramSpark | lo aggiunge lo stampatore (area 1,75 × 1") | nessuno | logo | Il codice è gratis nel template di IngramSpark |
| Lulu | riquadro con l'ISBN, il codice lo metti tu | nessuno | logo | Per i PDF fatti fuori dal suo editor Lulu vuole il codice già sulla copertina |
| Tipografia | riquadro con l'ISBN | accanto al codice | logo | La tipografia non aggiunge nulla; in libreria il prezzo è stampato |

Misure confermate: KDP abbondanza 3,2 mm, margine 3,2 mm, 1,6 mm dai bordi del dorso, testo sul dorso da 79 pagine; IngramSpark margine 6,35 mm, testo sul dorso da 48 pagine, dorso solo dal template; Lulu dorso = pagine / 444 + 0,06", tabella della copertina rigida, margine 12,7 mm, 3,175 mm dai bordi del dorso, testo sul dorso oltre le 80 pagine. KDP non pubblica tutte le misure della copertina rigida (rimbocco e cartoni): Gabarit lo dice e chiede il template. Prova: `prove/prova_copertine.sh` (76 copertine e un provino PDF).

## Prepara immagini, potenziato

Ingressi: manoscritto (DOCX, PDF), la cartella immagini di Pulisci, oppure una cartella qualsiasi (l'autore con foto sparse).

- Risoluzione rispetto alla misura di stampa; le immagini troppo piccole vengono segnalate. L'ingrandimento resta un'opzione esplicita, con la risoluzione vera scritta nel rapporto (come oggi).
- Scala di grigi ben contrastata per gli interni in bianco e nero (caso più comune su KDP).
- Uscita per la stampa: TIFF o JPG di alta qualità, conversione CMYK con un profilo standard.
- Uscita per il web: ridimensionata e compressa, anche WebP.
- Nomi e numeri nell'ordine del testo, con l'elenco delle didascalie.

**Fatto (passo 7 della 0.2)**: «Per» la stampa o il web. Stampa: grigi (profilo ISO Coated v2 Grey), RGB come sono (con il loro profilo), CMYK patinata (ISO Coated v2 300%) o uso mano (PSO Uncoated), sempre dal profilo dell'immagine (sRGB se non ne ha); TIFF senza perdita o JPG qualità massima, profilo dentro il file; copertura d'inchiostro massima nel rapporto. Web: sRGB, lato lungo 1200/1600/2400 px, WebP o JPG. Dal manoscritto: elenco nell'ordine del testo con le didascalie (il testo dopo l'immagine nello stesso paragrafo, o il paragrafo dopo se corto, centrato o in corsivo e non un titolo) e `didascalie.txt`. Prova in `prove/prova_testo.sh`.

## Strumenti nuovi

### Esporta per social e negozi
Qualsiasi immagine nei formati delle piattaforme: social, gallerie come Fiverr e Reedsy, negozi online (gli stessi 8 di Copertina 3D), con ritaglio guidato e margini di sicurezza per le storie (circa un sesto sopra e sotto coperto dall'app).
**Fatto (passo 9 della 0.2)**, `strumenti/esporta_social.py`: gli 8 formati a spunte (feed 4:5, griglia 3:4, quadrato, storie 9:16, Pinterest 2:3, anteprima dei link 1,91:1, orizzontale 16:9, gallerie Fiverr e Reedsy 1,66:1). «Intera, su un fondo» (colore preso dall'immagine e smorzato, l'immagine sfocata, bianco o nero; ombra morbida; nelle storie dentro la zona sicura, fasce di 270 e 380 px) oppure «riempie il formato» con la parte da tenere. Con una copertina di Pecia prende il fronte esatto. JPG sRGB con profilo, peso sotto i 5 MB per le gallerie; provino con tutti i formati e le fasce coperte in rosso; rapporto con quanto si taglia. Cartella «<nome> – Social» accanto al file.

### Miniatura in negozio
Mostra la copertina a 150 px e alle misure dei negozi, accanto a copertine finte dello stesso genere: il titolo si legge? Dice se il contrasto o il corpo del titolo sono a rischio.
**Fatto (passo 6 della 0.2)**, `strumenti/miniatura.py`: vetrina alla misura vera in pixel (ricerca su fondo bianco e in tema scuro a 150 px, telefono a 90, consigliati a 60, lettore in grigi a 150) tra copertine inventate (colori, forme e parole senza senso) di un genere a scelta. Controlli: contrasto generale a 150 px, bordi quasi bianchi (filetto consigliato da KDP per l'ebook) o quasi neri. Con una copertina fatta con Pecia (anteprima PDF, IDML o misure) ritaglia il fronte esatto e controlla il titolo: altezza delle maiuscole in pixel a 150 e 90 px (≥ 6 si legge, 4–6 a fatica, < 4 no) e contrasto col fondo (salvo quando il titolo sta sopra la foto). Uscite nella cartella «<nome> – Miniatura» accanto al file.

### Palette dalla copertina
Colori principali con codici hex (e valori CMYK indicativi), riusando il calcolo in CIELAB già scritto per lo sfondo automatico. Esportabile come campioni nell'IDML.
**Fatto (passo 6 della 0.2)**, `strumenti/palette.py`: i pixel si contano per fasce di colore in CIELAB, si scelgono dal più presente unendo i simili (ΔE < 14), gli accenti saturi entrano anche se piccoli e i colori di passaggio (bordi sfumati tra due colori) si scartano. Tavola PNG, rapporto con HEX, RGB, CMYK indicativo (copertura 240% stampa su richiesta o 300% tipografia), quota e testo che si legge sopra; campioni `.ase` in RGB e in CMYK, da importare in Affinity e InDesign (al posto dei campioni dentro l'IDML: vale per qualsiasi programma).

### Scheda per l'editore
- Compilato in automatico dal manoscritto: titolo, autore, lingua, parole, battute, cartelle; struttura (parti, capitoli, livelli dei titoli); note e tipo; immagini e loro stato per la stampa; tabelle, citazioni, poesie, dialoghi, altre lingue; convenzioni usate (virgolette, trattini, corsivi).
- Domande semplici con menu: formato, legatura, colore o bianco e nero, stampatore, scadenze, ISBN, quarta, biografia, ringraziamenti, dedica, riferimenti di stile (foto o link), cose da non toccare.
- Uscite: PDF ordinato; pacchetto con manoscritto pulito, immagini preparate e scheda; lista di ciò che manca.
- Al contrario: l'impaginatore manda la scheda vuota al cliente.

### Calcolatore di stampa e royalty
KDP, IngramSpark e Lulu a confronto: costo di stampa, prezzo minimo, guadagno per copia, per formato, pagine, colore e legatura. Tariffe in un file di testo aggiornabile, con la data dell'ultimo controllo ben visibile (cambiano spesso).

### Requisiti KDP e IngramSpark
Sul PDF interno: margini interni secondo il numero di pagine, abbondanza, font incorporati, risoluzione, dimensione della pagina. Sono le cause più comuni di rifiuto. Le regole stanno in un file aggiornabile con la fonte.

### Pagine iniziali e finali
Modelli da riempire: frontespizio, pagina del copyright con ISBN e diritti, dedica, ringraziamenti, «finito di stampare». Escono nello stesso stile del libro (o come pagine nell'IDML).

### Segnala un problema
Riusa l'anonimizzazione di Diagnosi per Claude: crea un file senza il testo del libro da allegare a una segnalazione su GitHub.
