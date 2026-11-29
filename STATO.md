# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.1 · Il guscio (in corso, passo 5 di 7 fatto)
- **Ultimo passo fatto** (30/11/2026): primo avvio e impostazioni. Al primo avvio compare «Benvenuto in Pecia» con la scelta del profilo (autore, editore, grafico, tutto) e della lingua; il pannello Strumenti mostra solo quelli del profilo (con «Mostra tutti gli strumenti»). L'ingranaggio ⚙ in alto a destra apre le impostazioni: lingua (come il Mac / italiano / inglese), profilo, cartella personale. Le impostazioni stanno in `~/Library/Application Support/Pecia/impostazioni.json`; le tue parole in `…/Pecia/dizionari/parole.txt` (Pulisci le legge da lì: piccola aggiunta a `testo_check.py`, variabile `PECIA_PAROLE`, nessuna riscrittura)
- **Prove**: `prove/prova_tutto.sh` passa (13 prove del ponte, 4 nuove: impostazioni, file rovinato, cartella personale, parole personali). Non provato: l'aspetto della schermata di benvenuto e delle impostazioni a occhio (non ho aperto la finestra), e il cambio lingua dal vivo
- **Problemi aperti**: (1) solo Apple Silicon: per i Mac Intel serve un secondo Python, prima della beta; (2) l'app pesa ~170 MB (si può togliere il sorgente .py della libreria standard, più avanti); (3) il vecchio `dizionari/parole.txt` dentro l'app resta letto (vuoto nel repository); (4) i profili filtrano solo gli strumenti di testo: gli altri moduli arrivano con le loro tappe; (5) da ricordare: principio 8 «Professionale e universale»; testi di Pulisci da rendere neutri rispetto ad Affinity (passo 7); nomi di stile neutri alla 0.4; altre lingue alla 0.5
- **Prossimo passo**: passo 6, gli altri strumenti di testo: Conta parole (già dentro), Confronta documenti, Elenco correzioni, Indice dei nomi, con le prove in `/prove`
- **Modello per la prossima sessione**: Sonnet, effort medio (`/model sonnet`, `/effort medium`): sono script già esistenti da collegare al ponte
- **Da provare**: (a) `cd app && npm run tauri dev` (o ricrea l'app, vedi `app/LEGGIMI.md`). (b) Primo avvio: deve comparire «Benvenuto in Pecia»; scegli «Editore»: nel pannello destro vedi Pulisci, Confronta, Elenco correzioni, Indice. (c) Chiudi e riapri: niente più benvenuto. (d) ⚙: cambia lingua in English, i testi cambiano subito; cambia profilo e controlla il filtro. (e) ⚙ → «Mostra nel Finder» apre la cartella con `dizionari/parole.txt`. (f) Per rifare il primo avvio: cancella `~/Library/Application Support/Pecia/impostazioni.json`

### Piano della tappa 0.1 (un passo per sessione)
1. ✅ Guscio: finestra Tauri + Svelte con i tre pannelli, palette, testi IT/EN
2. ✅ Ponte: il nucleo avvia gli script con `--spec`; il pannello destro disegna le opzioni (Pulisci per primo)
3. ✅ Libreria ed esecuzione: trascinare i file nella libreria; premere il pulsante dello strumento; avanzamento; il rapporto nell'anteprima; uscite in una cartella nuova accanto al file; errori in italiano semplice
4. ✅ Python incluso: uv dentro l'app, Python e librerie preparati al primo avvio; prova su un utente del Mac che non ha mai visto gli script
5. ✅ Primo avvio: scelta del profilo (autore, editore, grafico, tutto) e impostazioni (lingua dell'interfaccia, cartella personale)
6. Gli altri strumenti di testo: Conta parole, Confronta documenti, Elenco correzioni, Indice dei nomi, con le prove in `/prove`
7. Pacchetto Pecia.app e prova finale; testi di Pulisci resi neutri rispetto ad Affinity

### Cosa è rimasto fuori da /strumenti
Sorgente: la cartella di lavoro di Pulisci 5.7, fuori dal repository e non modificata. Restano fuori: appunti e stato di lavoro di Pulisci (citano lavori veri), file di costruzione di una copertina di un cliente, un profilo di editore reale, il genovese (pacchetto facoltativo dopo la 1.0), gli script Affinity, le azioni rapide del Finder con l'installatore.

## Tappe

| Tappa | Stato |
| --- | --- |
| 0 · Preparazione | fatta (29/11/2026) |
| 0.1 · Il guscio | in corso |
| 0.2 · Stampa e immagini | da fare |
| 0.3 · Mockup | da fare |
| 0.4 · IDML e stili | da fare |
| 0.5 · Lingua e autori | da fare |
| 0.9 · Beta privata | da fare |
| 1.0 · Release pubblica | da fare |

## Diario

<!-- Una riga per sessione, la più recente in alto: data · cosa è stato fatto · cosa provare -->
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
