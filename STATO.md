# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.2 · Stampa e immagini (in corso, passo 1 di 9 fatto). La 0.1 è fatta ma aspetta ancora la tua prova a mano (vedi sotto, «Da provare» punto f)
- **Ultimo passo fatto** (30/11/2026): piano della tappa 0.2 (sotto) e passo 1. Nel pannello Strumenti c'è il modulo **Stampa** con **Controlla PDF** (anche confronto con il .docx di partenza o con una bozza precedente, scelti dalla libreria) e **Gabarit copertina**, che funziona anche **senza file**: scrivi formato e pagine e ti dà dorso e misure (i risultati vanno in Documenti › Pecia › Gabarit). Nuovo file d'esempio `esempi/libro_esempio.pdf`: l'interno impaginato del libro d'esempio, 16 pagine 14×21, con qualche difetto voluto. I profili ora seguono la tabella di `docs/04_STRUMENTI.md` (Pulisci e Conta parole per tutti)
- **Prove**: `prove/prova_tutto.sh` passa: strumenti (ora anche Controlla PDF e Gabarit), 19 prove del ponte, interfaccia, pacchetto su «Mac nuovo» (anche Controlla PDF e Gabarit dal pacchetto). Non provato: l'aspetto a occhio
- **Problemi aperti**: (1) solo Apple Silicon (secondo Python prima della beta); (2) l'app pesa ~170 MB; (3) il vecchio `dizionari/parole.txt` dentro l'app resta letto; (4) alcuni testi degli script parlano ancora del Finder («seleziona insieme il PDF e il .docx»): da rendere adatti all'app quando si toccano; (5) UX della scelta dei file («Dopo la 1.0», n. 11); (6) nomi di stile neutri alla 0.4; altre lingue alla 0.5; (7) `libro_esempio.pdf` ha 16 pagine ma la copertina d'esempio è per 160: va bene per le prove, da allineare se serve a Crea copertina
- **Prossimo passo**: passo 2 della 0.2: Crea ebook e Prepara immagini nell'app; l'anteprima al centro mostra anche le immagini e i PDF prodotti, non solo il rapporto
- **Modello per la prossima sessione**: Sonnet, effort medio (`/model sonnet`, `/effort medium`): collegare due script come gli altri e un'anteprima
- **Da provare**: (a) `cd ~/Progetti/Pecia/app && npm run tauri dev`. (b) Trascina `esempi/libro_esempio.pdf`, apri Stampa › Controlla PDF, premi Controlla: il rapporto segnala un'immagine RGB a 64 dpi, una riga vedova a pagina 10 e i font non incorporati. (c) Prova «Confronta anche con» › testo di partenza, scegliendo il manoscritto dalla libreria. (d) Senza scegliere file (o con il manoscritto), apri Gabarit, scrivi 240 pagine, premi Crea gabarit: nell'anteprima il dorso e le misure; «Mostra nel Finder» apre Documenti › Pecia › Gabarit. (e) Trascina un'immagine e rifai Gabarit: esce anche la tela. (f) La prova di chiusura della 0.1, se non l'hai ancora fatta: Pulisci, Conta parole, Confronta, Elenco correzioni, Indice dei nomi da Pecia.app

### Piano della tappa 0.2 (un passo per sessione)
Si chiude quando il libro d'esempio va dal PDF impaginato a copertina, ebook e immagini pronte senza uscire dall'app.
1. ✅ Modulo Stampa: Controlla PDF e Gabarit (anche senza file); libro d'esempio impaginato
2. Crea ebook e Prepara immagini nell'app (così come sono); l'anteprima mostra immagini e PDF prodotti
3. Pannello opzioni completo: schede, colori, caratteri, testi lunghi, immagini → Crea copertina nell'app così com'è oggi
4. Crea copertina, riordino: 9 famiglie e scelte che seguono lo stampatore (codice a barre, editore sul dorso, prezzo) al posto del profilo «Italiano»; misure ricontrollate sulle guide ufficiali aggiornate di KDP, IngramSpark e Lulu; prova di ogni famiglia con ogni stampatore
5. Famiglia Illustrazione rifatta neutra (serve il tuo occhio: ti mostro le prove)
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
| 0.3 · Mockup | da fare |
| 0.4 · IDML e stili | da fare |
| 0.5 · Lingua e autori | da fare |
| 0.9 · Beta privata | da fare |
| 1.0 · Release pubblica | da fare |

## Diario

<!-- Una riga per sessione, la più recente in alto: data · cosa è stato fatto · cosa provare -->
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
