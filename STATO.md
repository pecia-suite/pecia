# Pecia · Stato del lavoro

*Da aggiornare alla fine di ogni sessione. La parte in alto è sempre quella attuale.*

## Adesso

- **Tappa**: 0.2 · Stampa e immagini (in corso, passi 1–3 di 9 fatti). Provati da te e a posto: Controlla PDF, Gabarit, Crea ebook, Prepara immagini, anteprime, Crea copertina con l'anteprima dal vivo («molto carino, funziona bene»). La prova di chiusura della 0.1 da Pecia.app resta da segnare come fatta, se l'hai fatta
- **Ultimo passo fatto** (30/11/2026), dopo le tue osservazioni sul passo 3: (1) **Modifica copertina** (modulo Copertina): ogni copertina creata salva le sue scelte in un file `….pecia` accanto all'IDML; scegli nella libreria l'IDML, il PDF d'anteprima o il .pecia, apri Modifica copertina, cambi per esempio le pagine e premi «Rifai la copertina»: si rifà nella stessa cartella con il dorso nuovo, e l'IDML di prima resta in «Versioni precedenti» (se l'avevi ritoccato a mano non lo perdi). (2) **Pagine da zero**: senza file, al centro compare «Quante pagine ha il libro?» con il campo per scriverle. (3) **La libreria si ricorda i file** tra un avvio e l'altro; quelli spariti si tolgono con un avviso. La libreria accetta anche IDML, .pecia e .txt. (4) Libreria e progetti (file fissati, file di progetto, cartelle, file `.pecia` di progetto) proposti come tappa **0.3** nella roadmap; la modifica di un IDML ritoccato a mano è in «Dopo la 1.0», n. 13
- **Prove**: `prove/prova_tutto.sh` passa: strumenti, 28 prove del ponte (anche: riaprire una copertina, cambiare le pagine da 200 a 320 e rifarla nella stessa cartella con la versione precedente conservata; libreria ricordata), interfaccia, pacchetto su «Mac nuovo». Pecia.app ricostruita. Non provato: l'aspetto a occhio di Modifica copertina e del campo pagine
- **Problemi aperti**: (1) solo Apple Silicon (secondo Python prima della beta); (2) l'app pesa ~165 MB (build di prova): obiettivo ≤ 100 MB, ideale < 50, alla tappa 0.3; (3) il vecchio `dizionari/parole.txt` dentro l'app resta letto; (4) alcuni testi degli script citano ancora Finder o Affinity (Prepara immagini, rapporto della copertina): da rendere neutri quando si toccano; (5) UX della scelta dei file («Dopo la 1.0», n. 11); (6) nomi di stile neutri alla 0.5; altre lingue alla 0.6; (7) `libro_esempio.pdf` ha 16 pagine; (8) Prepara immagini lavora su un file per volta; (9) senza file la copertina si chiama «copertina_copertina.idml» (nome deciso dallo script; da sistemare al passo 4); (10) il profilo «Italiano» della copertina resta fino al passo 4; (11) le copertine fatte prima di oggi non hanno il file .pecia: per riaprirle vanno rifatte una volta con Crea copertina
- **Decisioni del curatore (30/11/2026)**: tappa «Progetti e leggerezza» confermata e messa subito dopo la 0.2 come **0.3** (le tappe successive slittano: Mockup 0.4, IDML 0.5, Lingua 0.6); dentro anche l'importazione di cartelle intere. Peso: massimo 100 MB per l'app di base, ideale sotto i 50. Il `.pecia` diventa un vero file di progetto come in Photoshop o Premiere (File › Salva, Salva con nome; libreria, stato degli strumenti e risultati dentro; salvataggio automatico con intervallo nelle preferenze). Pecia deve essere leggera e scattante, anche su un portatile vecchio con Linux da chiavetta, ma sembrare un programma professionale (principi 5 e 9 di `docs/01_VISIONE.md`, «Leggerezza e portabilità» in `docs/03_ARCHITETTURA.md`)
- **Prossimo passo**: passo 4 della 0.2: Crea copertina, riordino: 9 famiglie e scelte che seguono lo stampatore (codice a barre, editore sul dorso, prezzo) al posto del profilo «Italiano»; misure ricontrollate sulle guide ufficiali di KDP, IngramSpark e Lulu; prova di ogni famiglia con ogni stampatore
- **Modello per la prossima sessione**: Opus, effort alto (`/model opus`, `/effort high`): si tocca la logica della copertina e servono ricerche sulle guide degli stampatori
- **Da provare**: (a) Apri Pecia.app (o `cd ~/Progetti/Pecia/app && npm run tauri dev`). (b) Senza file, apri Crea copertina: al centro deve chiederti le pagine; scrivi 240 e compare la copertina. (c) Premi Crea copertina, poi «Mostra nel Finder»: accanto all'IDML c'è un file `.pecia`. Trascina l'IDML nella libreria e sceglilo. (d) Apri Copertina › Modifica copertina: il pannello si riempie con le scelte di prima. Nella scheda Stampa cambia le pagine in 400: il dorso nell'anteprima si allarga. Premi «Rifai la copertina»: nella cartella c'è «Versioni precedenti» con l'IDML di prima. (e) Chiudi e riapri Pecia: la libreria ha ancora i tuoi file

### Piano della tappa 0.2 (un passo per sessione)
Si chiude quando il libro d'esempio va dal PDF impaginato a copertina, ebook e immagini pronte senza uscire dall'app.
1. ✅ Modulo Stampa: Controlla PDF e Gabarit (anche senza file); libro d'esempio impaginato
2. ✅ Crea ebook e Prepara immagini nell'app (così come sono); l'anteprima mostra immagini e PDF prodotti
3. ✅ Pannello opzioni completo: schede, colori, caratteri, testi lunghi, immagini → Crea copertina nell'app così com'è oggi, con l'anteprima dal vivo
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
| 0.3 · Progetti e leggerezza | da fare |
| 0.4 · Mockup | da fare |
| 0.5 · IDML e stili | da fare |
| 0.6 · Lingua e autori | da fare |
| 0.9 · Beta privata | da fare |
| 1.0 · Release pubblica | da fare |

## Diario

<!-- Una riga per sessione, la più recente in alto: data · cosa è stato fatto · cosa provare -->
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
