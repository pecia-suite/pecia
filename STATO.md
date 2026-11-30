# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.2 · Stampa e immagini (in corso, passi 1–9 di 10 fatti). Provati da te e a posto: Controlla PDF, Gabarit, Crea ebook, Prepara immagini (prima versione), anteprime, Crea copertina con l'anteprima dal vivo, libreria ricordata, famiglia Illustrazione neutra; Palette e Miniatura (ti fidi del risultato). La prova di chiusura della 0.1 da Pecia.app resta da segnare come fatta, se l'hai fatta
- **Ultimo passo fatto** (30/11/2026): passo 9, **Esporta per social e negozi** (modulo Immagini). Da un'immagine o un PDF (con una copertina di Pecia prende il fronte esatto) fa i JPG pronti per gli 8 formati a spunte: feed Instagram 4:5, griglia 3:4, quadrato, storie 9:16, Pinterest, anteprima dei link, orizzontale 16:9, gallerie Fiverr e Reedsy. Di partenza l'immagine resta **intera su un fondo** (colore preso dall'immagine, sfocata, bianco o nero) con un'ombra morbida; nelle storie sta dentro la zona sicura. Oppure «riempie il formato» scegliendo la parte da tenere, e il rapporto dice quanto si taglia. Il **provino** mostra tutti i formati insieme con le fasce coperte dall'app in rosso
- Passo 8, fatto prima nella stessa giornata: **selettore colore professionale** in Crea copertina (RGB, HSB, CMYK, Lab, HEX, contagocce, profilo di stampa, avviso fuori gamma e inchiostro) con l'anteprima che cambia all'istante mentre trascini; il CMYK scelto finisce nell'IDML
- **Prove**: `prove/prova_tutto.sh` passa (Esporta provato su due copertine, nel nucleo e nel pacchetto; misure dei JPG controllate). Pecia.app ricostruita. Ho guardato io i provini. Non provati da te: passi 7, 8 e 9. Il selettore colore (passo 8) non l'ho potuto usare a mano nell'app
- **Problemi aperti**: (1) solo Apple Silicon (secondo Python prima della beta); (2) l'app pesa ~191 MB: obiettivo ≤ 100 MB, ideale < 50, alla tappa 0.3; (3) il vecchio `dizionari/parole.txt` dentro l'app resta letto; (4) alcuni testi degli script citano ancora Finder, Affinity o tec-it (Prepara immagini, rapporto della copertina): da rendere neutri quando si toccano; (5) UX della scelta dei file («Dopo la 1.0», n. 11); (6) nomi di stile neutri alla 0.5; altre lingue alla 0.6; (7) `libro_esempio.pdf` ha 16 pagine; (8) Prepara immagini lavora su un file per volta; (9) le copertine fatte prima di oggi non hanno il file .pecia; (10) KDP non pubblica rimbocco e cartoni della copertina rigida: valori da confrontare col template; (13) nella scelta del colore del titolo c'è ancora la voce «Blu di Genova»: nome legato a un gusto locale, da rendere neutro o togliere (principio 8); (11) le copertine salvate prima del passo 5 con «Colore del disegno: Automatico» lo tengono quando le modifichi; (12) Letteraria (biblioteca) e Titolo verticale scelgono ancora il pastello dalla tavolozza in base al titolo: è il loro carattere, ma da rivedere se non ti convince
- **Decisioni del curatore (30/11/2026)**: tappa «Progetti e leggerezza» confermata come **0.3** (Mockup 0.4, IDML 0.5, Lingua 0.6); dentro anche l'importazione di cartelle intere. Peso: massimo 100 MB per l'app di base, ideale sotto i 50. Il `.pecia` diventa un vero file di progetto come in Photoshop o Premiere. Pecia leggera e scattante, anche su un portatile vecchio con Linux da chiavetta, ma con l'aspetto di un programma professionale (principi 5 e 9 di `docs/01_VISIONE.md`). Ricolorazione automatica del disegno: come spunta, spenta di partenza
- **Prossimo passo**: passo 10 della 0.2, **prova di chiusura**: il libro d'esempio dal PDF impaginato a copertina, ebook, immagini, palette, miniatura e social senza uscire dall'app; una prova automatica che fa tutto il giro; Pecia.app ricostruita; poi la 0.2 è chiusa (dopo le tue prove a mano)
- **Modello per la prossima sessione**: Sonnet o Opus, effort medio (`/effort medium`): lavoro di verifica e di collegamento
- **Richiesta del curatore (30/11/2026)**: selettore colore come in Affinity o Photoshop (slider, RGB o CMYK, profilo colore) e anteprima che non fa aspettare. Deciso: selettore al passo 8 (dopo la gestione dei profili del passo 7); anteprima più veloce in generale alla 0.3 (motore Python tenuto acceso)
- **Modello per la prossima sessione**: Opus, effort medio (`/model opus`, `/effort medium`)
- **Da provare** (quando hai tempo, in quest'ordine): (a) **Selettore colore**: Crea copertina › scheda Colori › il cerchietto arcobaleno «+» accanto alle tinte del Fondo. Trascina nel quadrato: l'anteprima deve cambiare subito; quando lasci, si rifà. Prova CMYK, l'HEX #405AFF (deve dire «Fuori gamma»), il contagocce sull'anteprima, il profilo «uso mano». Dimmi se è fluido e se è al livello di Affinity. (b) **Esporta per social**: trascina un'anteprima PDF di copertina (o un'immagine), Immagini › Esporta per social e negozi, premi Esporta: al centro il provino; nella cartella «… – Social» i JPG. Prova «Fondo: sfocata» e «Riempie il formato». (c) **Prepara immagini** (passo 7): `esempi/manoscritto_esempio.docx`, Colore CMYK patinata: le immagini in Affinity devono dire ISO Coated v2; `didascalie.txt` con «Il faro di Punta Sbarra…»; poi «Per: il web». (d) Palette e Miniatura dal modulo Copertina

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
10. Prova di chiusura della 0.2 sul libro d'esempio; Pecia.app ricostruita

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
| 0.2 · Stampa e immagini | in corso |
| 0.3 · Progetti e leggerezza | da fare |
| 0.4 · Mockup | da fare |
| 0.5 · IDML e stili | da fare |
| 0.6 · Lingua e autori | da fare |
| 0.9 · Beta privata | da fare |
| 1.0 · Release pubblica | da fare |

## Diario

<!-- Una riga per sessione, la più recente in alto: data · cosa è stato fatto · cosa provare -->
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
