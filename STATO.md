# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.1 · Il guscio (in corso, passo 1 di 7 fatto)
- **Ultimo passo fatto** (30/11/2026): installati Rust 1.100 e Node 26; creata l'app Tauri in `app/` con la finestra a tre pannelli (libreria, anteprima, strumenti), palette e logo di Pecia, testi in italiano e inglese, icone dal logo. Provata: si compila e si apre, in inglese e in italiano
- **Prossimo passo**: passo 2, il ponte. Il nucleo in Rust avvia `uv run strumenti/<script>.py --spec` e il pannello destro disegna le opzioni dal JSON (sezione, campo, popup, spunte, info, aiuto, `mostra_se`), con Pulisci come primo strumento
- **Modello per la prossima sessione**: Sonnet, effort medio (`/model sonnet`, `/effort medium`)
- **Da provare**: apri `app/src-tauri/target/debug/bundle/macos/Pecia.app` con doppio clic: deve aprirsi la finestra scura con i tre pannelli, in inglese perché il tuo Mac è in inglese. Il file non è nel repository: si ricrea con `npm run tauri build -- --debug --bundles app` dentro `app/` (vedi `app/LEGGIMI.md`)

### Piano della tappa 0.1 (un passo per sessione)
1. ✅ Guscio: finestra Tauri + Svelte con i tre pannelli, palette, testi IT/EN
2. Ponte: il nucleo avvia gli script con `--spec`; il pannello destro disegna le opzioni (Pulisci per primo)
3. Libreria ed esecuzione: trascinare i file nella libreria; premere il pulsante dello strumento; avanzamento; il rapporto nell'anteprima; uscite in una cartella nuova accanto al file; errori in italiano semplice
4. Python incluso: uv dentro l'app, Python e librerie preparati al primo avvio; prova su un utente del Mac che non ha mai visto gli script
5. Primo avvio: scelta del profilo (autore, editore, grafico, tutto) e impostazioni (lingua dell'interfaccia)
6. Gli altri strumenti di testo: Conta parole, Confronta documenti, Elenco correzioni, Indice dei nomi, con le prove in `/prove`
7. Pacchetto Pecia.app e prova finale; testi di Pulisci resi neutri rispetto ad Affinity
- **Problemi aperti**: nessuno. Da ricordare per le prossime tappe: principio 8 «Professionale e universale» (01_VISIONE); i testi di Pulisci parlano solo di Affinity (da rendere neutri alla 0.1); nomi di stile neutri alla 0.4; altre lingue alla 0.5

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
- 2026-11-30 · Tappa 0.1 passo 1: Rust e Node installati, app Tauri con i tre pannelli, IT/EN · aprire Pecia.app
- 2026-11-29 · Tappa 0 chiusa: repository pubblico su GitHub (pecia-project/pecia) · controllare la pagina del repository
- 2026-11-29 · Tappa 0 con Claude Code: repository locale, licenza, README, crediti, cartelle, logo (diritti riservati), esempi, script di Pulisci ripuliti in /strumenti e provati; decisioni su font e lingue · provare gli esempi, poi primo commit e pubblicazione
- 2026-11-29 · Scelti organizzazione GitHub (pecia-project), slogan, palette (accento #405AFF) e logo ¶ in tre versioni (cartella Logo Pecia)
- 2026-11-29 · Scelto il nome: Pecia
- 2026-11-29 · Documenti di progetto, roadmap e handoff pronti
