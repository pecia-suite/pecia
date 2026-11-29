# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.1 · Il guscio (in corso, passo 4 di 7 fatto)
- **Ultimo passo fatto** (30/11/2026): Python incluso. Pecia.app contiene un Python 3.13 autonomo con tutte le librerie degli strumenti già installate (`app/python/prepara.sh`, versioni e impronte fissate in `librerie.txt`) e gli script in `Contents/Resources`. Niente uv, niente download, niente preparazione al primo avvio: funziona anche offline. L'app non scrive mai dentro se stessa (firma «ad hoc» verificata prima e dopo l'uso). Scelta e motivi in `docs/07_DECISIONI.md`
- **Prove**: `prove/prova_tutto.sh` ora ha 4 parti, tutte passano: strumenti sugli esempi, 9 prove del ponte, interfaccia, e `prova_pacchetto.sh` che usa Pecia.app copiata a parte con una cartella personale vuota, come un Mac nuovo. Non provato: l'app su un altro utente o un altro Mac veri, e il trascinamento (vanno fatti a mano)
- **Problemi aperti**: (1) solo Apple Silicon: per i Mac Intel serve un secondo Python, prima della beta; (2) l'app pesa ~170 MB (si può togliere il sorgente .py della libreria standard, più avanti); (3) il dizionario personale `dizionari/parole.txt` sta dentro l'app: va spostato nella cartella dell'utente (Application Support) per non perderlo agli aggiornamenti, al passo 5 con le impostazioni; (4) da ricordare: principio 8 «Professionale e universale»; testi di Pulisci da rendere neutri rispetto ad Affinity (passo 7); nomi di stile neutri alla 0.4; altre lingue alla 0.5
- **Prossimo passo**: passo 5, primo avvio: scelta del profilo (autore, editore, grafico, tutto) e impostazioni (lingua dell'interfaccia; cartella dell'utente per il dizionario personale)
- **Modello per la prossima sessione**: Sonnet, effort medio (`/model sonnet`, `/effort medium`): è soprattutto interfaccia
- **Da provare**: (a) chi sviluppa, una volta: `app/python/prepara.sh`, poi ricrea l'app (vedi `app/LEGGIMI.md`). (b) Apri Pecia.app, trascina l'esempio, premi Pulisci: deve funzionare come prima, ma ora senza uv. (c) La prova vera: copia Pecia.app su un altro Mac Apple Silicon (o in un altro utente del tuo Mac), aprila con clic destro → Apri (la prima volta macOS avvisa perché non è firmata da Apple) e prova Pulisci su un .docx inventato

### Piano della tappa 0.1 (un passo per sessione)
1. ✅ Guscio: finestra Tauri + Svelte con i tre pannelli, palette, testi IT/EN
2. ✅ Ponte: il nucleo avvia gli script con `--spec`; il pannello destro disegna le opzioni (Pulisci per primo)
3. ✅ Libreria ed esecuzione: trascinare i file nella libreria; premere il pulsante dello strumento; avanzamento; il rapporto nell'anteprima; uscite in una cartella nuova accanto al file; errori in italiano semplice
4. ✅ Python incluso: uv dentro l'app, Python e librerie preparati al primo avvio; prova su un utente del Mac che non ha mai visto gli script
5. Primo avvio: scelta del profilo (autore, editore, grafico, tutto) e impostazioni (lingua dell'interfaccia)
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
