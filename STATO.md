# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.1 · Il guscio (in corso, passo 2 di 7 fatto)
- **Ultimo passo fatto** (30/11/2026): il ponte. Il nucleo in Rust ha il comando `leggi_opzioni`, che avvia `uv run strumenti/<script>.py --spec`; il pannello destro, cliccando Pulisci o Conta parole, disegna le opzioni (sezioni, popup, campi, spunte, info, aiuto, `mostra_se`). Compilata e avviata l'app (si apre senza errori); **non ho potuto cliccare nella finestra**: la lettura di `--spec` l'ho provata da terminale, il disegno delle opzioni va visto da te
- **Prossimo passo**: passo 3, libreria ed esecuzione: trascinare i file nella libreria, premere il pulsante dello strumento (oggi disattivato), avanzamento, rapporto nell'anteprima, uscite in una cartella nuova accanto al file, errori in italiano semplice. Gli script Confronta, Correzioni e Indice non hanno ancora `--spec`: va aggiunto (è un'aggiunta, non una riscrittura)
- **Modello per la prossima sessione**: Sonnet, effort medio (`/model sonnet`, `/effort medium`)
- **Da provare**: ricrea l'app (`npm run tauri build -- --debug --bundles app` in `app/`) e aprila: nel pannello destro clicca «Clean up» / «Pulisci»: devono comparire le opzioni (Template, Lingua e convenzione, Virgolette…) con un menu a tendina ciascuna; «‹ Strumenti» torna all'elenco. Il pulsante in fondo è grigio (arriva al passo 3). Serve `uv` installato (c'è sul tuo Mac); incluso nell'app al passo 4

### Piano della tappa 0.1 (un passo per sessione)
1. ✅ Guscio: finestra Tauri + Svelte con i tre pannelli, palette, testi IT/EN
2. ✅ Ponte: il nucleo avvia gli script con `--spec`; il pannello destro disegna le opzioni (Pulisci per primo)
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
- 2026-11-30 · Tappa 0.1 passo 2: il ponte (`--spec` → pannello opzioni) · aprire Pecia, cliccare Pulisci
- 2026-11-30 · Tappa 0.1 passo 1: Rust e Node installati, app Tauri con i tre pannelli, IT/EN · aprire Pecia.app
- 2026-11-29 · Tappa 0 chiusa: repository pubblico su GitHub (pecia-project/pecia) · controllare la pagina del repository
- 2026-11-29 · Tappa 0 con Claude Code: repository locale, licenza, README, crediti, cartelle, logo (diritti riservati), esempi, script di Pulisci ripuliti in /strumenti e provati; decisioni su font e lingue · provare gli esempi, poi primo commit e pubblicazione
- 2026-11-29 · Scelti organizzazione GitHub (pecia-project), slogan, palette (accento #405AFF) e logo ¶ in tre versioni (cartella Logo Pecia)
- 2026-11-29 · Scelto il nome: Pecia
- 2026-11-29 · Documenti di progetto, roadmap e handoff pronti
