# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.1 · Il guscio (in corso, passo 3 di 7 fatto)
- **Ultimo passo fatto** (30/11/2026): libreria ed esecuzione. Si trascinano file nella libreria (o «Aggiungi file…»); si sceglie lo strumento, si premono le opzioni e il pulsante: lavora in un'altra parte del programma (rotella), poi il rapporto compare nell'anteprima con «Mostra nel Finder». Le uscite vanno in una cartella nuova accanto al file. Errori in italiano. Provati da terminale con `prove/prova_testo.sh` (Pulisci e Conta parole sull'esempio: ok); l'app si compila e si avvia, **ma non ho potuto trascinare né cliccare nella finestra**
- **Prove automatiche** (30/11/2026): `prove/prova_tutto.sh` lancia in un colpo solo gli strumenti sugli esempi, 8 prove del ponte in Rust e il controllo dell'interfaccia: tutte passano. Da lanciare a ogni sessione prima del commit. Non coprono trascinamento e aspetto grafico
- **Limite noto**: nessuna barra di avanzamento vera (gli script non scrivono ancora le righe `{"fase":…}`): per ora c'è una rotella. Da fare quando serve, insieme a `--spec` per Confronta, Correzioni e Indice
- **Prossimo passo**: passo 4, Python incluso: uv dentro l'app, Python e librerie preparati al primo avvio; prova su un utente del Mac che non ha mai visto gli script. Attenzione: scelta tecnica importante (dove vivono script e uv nel pacchetto), la annoto in DECISIONI
- **Modello per la prossima sessione**: Opus, effort alto (`/model opus`, `/effort high`): il passo 4 tocca pacchetto, percorsi e download, errori facili
- **Da provare**: ricrea l'app e aprila. 1) Trascina `esempi/manoscritto_esempio.docx` nella libreria sinistra: deve comparire nell'elenco e nell'anteprima. 2) A destra «Pulisci», poi il pulsante blu in fondo: rotella, poi «Fatto» con il rapporto. 3) «Mostra nel Finder» apre la cartella «manoscritto_esempio – Pulisci». 4) Prova «Conta parole» e un file non ammesso (es. .zip): messaggio in italiano. 5) Un file non valido deve dare un messaggio chiaro, mai codice

### Piano della tappa 0.1 (un passo per sessione)
1. ✅ Guscio: finestra Tauri + Svelte con i tre pannelli, palette, testi IT/EN
2. ✅ Ponte: il nucleo avvia gli script con `--spec`; il pannello destro disegna le opzioni (Pulisci per primo)
3. ✅ Libreria ed esecuzione: trascinare i file nella libreria; premere il pulsante dello strumento; avanzamento; il rapporto nell'anteprima; uscite in una cartella nuova accanto al file; errori in italiano semplice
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
- 2026-11-30 · Prove automatiche (`prove/prova_tutto.sh`): strumenti, ponte, interfaccia · lanciarlo e leggere «Tutte le prove sono passate»
- 2026-11-30 · Tappa 0.1 passo 3: libreria con trascinamento, esecuzione, rapporto nell'anteprima · trascinare l'esempio e premere Pulisci
- 2026-11-30 · Tappa 0.1 passo 2: il ponte (`--spec` → pannello opzioni) · aprire Pecia, cliccare Pulisci
- 2026-11-30 · Tappa 0.1 passo 1: Rust e Node installati, app Tauri con i tre pannelli, IT/EN · aprire Pecia.app
- 2026-11-29 · Tappa 0 chiusa: repository pubblico su GitHub (pecia-project/pecia) · controllare la pagina del repository
- 2026-11-29 · Tappa 0 con Claude Code: repository locale, licenza, README, crediti, cartelle, logo (diritti riservati), esempi, script di Pulisci ripuliti in /strumenti e provati; decisioni su font e lingue · provare gli esempi, poi primo commit e pubblicazione
- 2026-11-29 · Scelti organizzazione GitHub (pecia-project), slogan, palette (accento #405AFF) e logo ¶ in tre versioni (cartella Logo Pecia)
- 2026-11-29 · Scelto il nome: Pecia
- 2026-11-29 · Documenti di progetto, roadmap e handoff pronti
