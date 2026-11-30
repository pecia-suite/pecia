# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.1 · Il guscio (in corso, passo 6 di 7 fatto)
- **Ultimo passo fatto** (30/11/2026): gli altri strumenti di testo sono nell'app. **Confronta documenti** (scegli un .docx nella libreria; il secondo si sceglie dal menu, che offre i file della libreria o «Un altro file dal Mac…»), **Elenco correzioni** (un PDF con commenti → lista da spuntare) e **Indice dei nomi** (PDF impaginato; secondo giro con l'elenco di voci ripulito). Ognuno lavora su copie e mette i risultati in una cartella nuova accanto al file («… – Confronto», «… – Correzioni», «… – Indice dei nomi»); il rapporto compare nell'anteprima. Gli script non sono stati toccati: questi tre prendono i file come argomenti, così le loro opzioni sono descritte nel nucleo
- **Prove**: `prove/prova_tutto.sh` passa (16 prove del ponte: 3 nuove per Confronta, Correzioni e Indice, con PDF di prova costruiti al volo). Non provato: l'aspetto del selettore «Scegli…» a occhio, e Correzioni su PDF annotati con Anteprima/Acrobat veri (solo evidenziazione di prova)
- **Problemi aperti**: (1) solo Apple Silicon: per i Mac Intel serve un secondo Python, prima della beta; (2) l'app pesa ~170 MB (si può togliere il sorgente .py della libreria standard, più avanti); (3) il vecchio `dizionari/parole.txt` dentro l'app resta letto (vuoto nel repository); (4) i profili filtrano solo gli strumenti di testo; (5) da ricordare: principio 8 «Professionale e universale»; testi di Pulisci da rendere neutri rispetto ad Affinity (passo 7); nomi di stile neutri alla 0.4; altre lingue alla 0.5; il rapporto di Indice e Correzioni cita ancora Affinity (passo 7); i testi delle opzioni dei nuovi strumenti sono solo in italiano (come quelli di Pulisci)
- **Prossimo passo**: passo 7, pacchetto Pecia.app e prova finale della tappa 0.1; testi di Pulisci (e dei nuovi strumenti) resi neutri rispetto ad Affinity: «InDesign, Affinity e altri programmi»
- **Modello per la prossima sessione**: Sonnet, effort medio (`/model sonnet`, `/effort medium`): testi e prove
- **Da provare**: (a) `cd ~/Progetti/Pecia/app && npm run tauri dev`. (b) ⚙ → profilo «Tutti gli strumenti». (c) Trascina due .docx (per esempio l'esempio e il suo «_pulito»), scegli il primo, apri Confronta documenti, scegli il secondo dal menu (compaiono i file della libreria), premi Confronta: nell'anteprima l'elenco delle differenze. (d) Trascina un PDF con commenti fatti con Anteprima, apri Elenco correzioni: deve comparire la lista; premi «Mostra nel Finder» e apri il file .html. (e) Trascina un PDF impaginato, apri Indice dei nomi, premi Crea l'indice: poi ripulisci il file «…_indice_voci.txt» e rilancia scegliendolo

### Piano della tappa 0.1 (un passo per sessione)
1. ✅ Guscio: finestra Tauri + Svelte con i tre pannelli, palette, testi IT/EN
2. ✅ Ponte: il nucleo avvia gli script con `--spec`; il pannello destro disegna le opzioni (Pulisci per primo)
3. ✅ Libreria ed esecuzione: trascinare i file nella libreria; premere il pulsante dello strumento; avanzamento; il rapporto nell'anteprima; uscite in una cartella nuova accanto al file; errori in italiano semplice
4. ✅ Python incluso: uv dentro l'app, Python e librerie preparati al primo avvio; prova su un utente del Mac che non ha mai visto gli script
5. ✅ Primo avvio: scelta del profilo (autore, editore, grafico, tutto) e impostazioni (lingua dell'interfaccia, cartella personale)
6. ✅ Gli altri strumenti di testo: Conta parole, Confronta documenti, Elenco correzioni, Indice dei nomi, con le prove in `/prove`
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
