# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.1 · Il guscio (tutti i 7 passi fatti; manca solo la tua prova a mano per chiuderla)
- **Ultimo passo fatto** (30/11/2026): passo 7. I testi dei rapporti e delle finestre di Pulisci, Elenco correzioni e Indice dei nomi non parlano più solo di Affinity: dicono «InDesign, Affinity e altri programmi» / «programma di impaginazione». Tolta la riga sullo script «Unifica stili dopo il Place» (non è in Pecia): ora c'è una spiegazione generale su come sostituire le copie numerate degli stili. Pecia.app ricostruita
- **Prove**: `prove/prova_tutto.sh` passa (strumenti, 16 prove del ponte, interfaccia, pacchetto su «Mac nuovo»). Non provato: l'app su un altro Mac o utente veri; il trascinamento e l'aspetto delle schermate a occhio
- **Problemi aperti**: (1) solo Apple Silicon: per i Mac Intel serve un secondo Python, prima della beta; (2) l'app pesa ~170 MB; (3) il vecchio `dizionari/parole.txt` dentro l'app resta letto (vuoto nel repository); (4) i profili filtrano solo gli strumenti di testo; (5) UX della scelta dei file da migliorare (in roadmap «Dopo la 1.0», n. 11); (6) nomi di stile neutri alla 0.4; altre lingue alla 0.5
- **Prossimo passo**: chiudere la 0.1 con la tua prova a mano (sotto). Poi tappa 0.2 · Stampa e immagini: primo passo da pianificare (Controlla PDF, Prepara immagini, Gabarit) leggendo `docs/04_STRUMENTI.md`
- **Modello per la prossima sessione**: Opus, effort alto (`/model opus`, `/effort high`) per pianificare la 0.2 (ragionamento su regole di stampa); poi Sonnet per l'interfaccia
- **Da provare** (prova di chiusura della 0.1): (a) apri `app/src-tauri/target/debug/bundle/macos/Pecia.app` (clic destro → Apri). (b) Primo avvio: scegli un profilo. (c) Trascina l'esempio, premi Pulisci: nel rapporto non devono esserci riferimenti solo ad Affinity. (d) Conta parole, Confronta (con il secondo dalla libreria), Elenco correzioni e Indice dei nomi come in «Da provare» del passo 6. (e) Se tutto va, dimmelo e segno la 0.1 come fatta

### Piano della tappa 0.1 (un passo per sessione)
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
| 0.2 · Stampa e immagini | da fare |
| 0.3 · Mockup | da fare |
| 0.4 · IDML e stili | da fare |
| 0.5 · Lingua e autori | da fare |
| 0.9 · Beta privata | da fare |
| 1.0 · Release pubblica | da fare |

## Diario

<!-- Una riga per sessione, la più recente in alto: data · cosa è stato fatto · cosa provare -->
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
