# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.2 · Stampa e immagini (in corso, passi 1–5 di 9 fatti). Provati da te e a posto: Controlla PDF, Gabarit, Crea ebook, Prepara immagini, anteprime, Crea copertina con l'anteprima dal vivo, libreria ricordata. La prova di chiusura della 0.1 da Pecia.app resta da segnare come fatta, se l'hai fatta
- **Ultimo passo fatto** (30/11/2026): passo 5, **famiglia Illustrazione rifatta neutra** (libera su fondo pieno, un soggetto al centro, nel cerchio, classica). Di partenza ora: (1) un disegno su carta uniforme **tiene la sua carta** come fondo della copertina, quindi resta com'è (prima il fondo veniva da una tavolozza di colori «medi» scelta in base al titolo: per esempio carta da pacco); (2) un PNG trasparente va su carta bianca; foto e dipinti su un fondo scuro preso dall'immagine; (3) se il disegno ha **un solo colore** accanto al tratto nero, il titolo prende quel colore (prima non succedeva quasi mai: un errore scambiava il rosso per il bianco della carta, ora corretto); (4) autore in maiuscolo spaziato, non più in corsivo; niente più titolo «tono su tono»; il disco del tondo è un tono appena più scuro del fondo; (5) **niente ricolorazione automatica**: il disegno resta del suo colore, e se su un fondo scelto da te non si legge, il rapporto lo dice e suggerisce «Colore del disegno: Bianco/Nero». Lo scontorno si vede solo se scegli un altro fondo. Decisione scritta in `docs/07_DECISIONI.md`
- **Prove**: `prove/prova_tutto.sh` passa (ora con anche `prove/prova_illustrazione.sh`: 23 copertine con disegni inventati, controlla fondo, colore del titolo e avvisi). Pecia.app ricostruita. Ho guardato io tutte le 23 copertine prima/dopo. Non provato da te: tutto il passo 5
- **Problemi aperti**: (1) solo Apple Silicon (secondo Python prima della beta); (2) l'app pesa ~191 MB: obiettivo ≤ 100 MB, ideale < 50, alla tappa 0.3; (3) il vecchio `dizionari/parole.txt` dentro l'app resta letto; (4) alcuni testi degli script citano ancora Finder, Affinity o tec-it (Prepara immagini, rapporto della copertina): da rendere neutri quando si toccano; (5) UX della scelta dei file («Dopo la 1.0», n. 11); (6) nomi di stile neutri alla 0.5; altre lingue alla 0.6; (7) `libro_esempio.pdf` ha 16 pagine; (8) Prepara immagini lavora su un file per volta; (9) le copertine fatte prima di oggi non hanno il file .pecia; (10) KDP non pubblica rimbocco e cartoni della copertina rigida: valori da confrontare col template; (11) le copertine salvate prima del passo 5 con «Colore del disegno: Automatico» lo tengono quando le modifichi; (12) Letteraria (biblioteca) e Titolo verticale scelgono ancora il pastello dalla tavolozza in base al titolo: è il loro carattere, ma da rivedere se non ti convince
- **Decisioni del curatore (30/11/2026)**: tappa «Progetti e leggerezza» confermata come **0.3** (Mockup 0.4, IDML 0.5, Lingua 0.6); dentro anche l'importazione di cartelle intere. Peso: massimo 100 MB per l'app di base, ideale sotto i 50. Il `.pecia` diventa un vero file di progetto come in Photoshop o Premiere. Pecia leggera e scattante, anche su un portatile vecchio con Linux da chiavetta, ma con l'aspetto di un programma professionale (principi 5 e 9 di `docs/01_VISIONE.md`)
- **Domanda per te**: con un fondo scuro scelto a mano, un disegno nero ora sparisce finché non scegli «Colore del disegno: Bianco» (il rapporto lo dice). Preferisci che Pecia lo faccia diventare bianco da sola in quel caso? È una scelta di gusto, la lascio a te
- **Prossimo passo**: passo 6 della 0.2: strumenti nuovi **Palette dalla copertina** e **Miniatura in negozio**. Se dopo aver guardato il passo 5 qualcosa non ti convince, si sistema prima
- **Modello per la prossima sessione**: Opus, effort medio (`/model opus`, `/effort medium`): strumenti nuovi ma ben definiti
- **Da provare**: (a) Apri `prove/uscite/illustrazione/confronto_prima_dopo.pdf` (dopo aver lanciato `prove/prova_illustrazione.sh`, se la cartella non c'è): 23 pagine, a sinistra com'era, a destra com'è ora. Dimmi se qualcosa non ti convince. (b) In Pecia.app, Copertina › Crea copertina con un tuo disegno su carta bianca o avorio (non di un cliente): famiglia Illustrazione, variante «Libera su fondo pieno». Il fondo della copertina deve essere uguale alla carta del disegno. (c) Nella scheda Colori scegli un fondo blu: il disegno resta nero e nel rapporto compare l'avviso; nella scheda Immagini, «Colore del disegno: Bianco» lo rende leggibile. (d) Da prima: EB Garamond Regular/ExtraBold/Italic per il titolo, l'anteprima deve cambiare peso

### Piano della tappa 0.2 (un passo per sessione)
Si chiude quando il libro d'esempio va dal PDF impaginato a copertina, ebook e immagini pronte senza uscire dall'app.
1. ✅ Modulo Stampa: Controlla PDF e Gabarit (anche senza file); libro d'esempio impaginato
2. ✅ Crea ebook e Prepara immagini nell'app (così come sono); l'anteprima mostra immagini e PDF prodotti
3. ✅ Pannello opzioni completo: schede, colori, caratteri, testi lunghi, immagini → Crea copertina nell'app così com'è oggi, con l'anteprima dal vivo
4. ✅ Crea copertina, riordino: 9 famiglie e scelte che seguono lo stampatore (codice a barre, editore sul dorso, prezzo) al posto del profilo «Italiano»; misure ricontrollate sulle guide ufficiali aggiornate di KDP, IngramSpark e Lulu; prova di ogni famiglia con ogni stampatore
5. ✅ Famiglia Illustrazione rifatta neutra: colori dalla carta e dal disegno, niente ricolorazione automatica, prova con disegni inventati
6. Strumenti nuovi: Palette dalla copertina e Miniatura in negozio
7. Prepara immagini potenziato: grigi per gli interni, uscita per la stampa (TIFF/JPG, CMYK con profilo standard) e per il web (WebP), ordine del testo e didascalie
8. Strumento nuovo: Esporta per social e negozi, con ritaglio guidato e margini di sicurezza delle storie
9. Prova di chiusura della 0.2 sul libro d'esempio; Pecia.app ricostruita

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
