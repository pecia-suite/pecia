# Registro delle decisioni

Una riga per decisione, la più recente in alto. Chi cambia idea aggiunge una riga nuova invece di cancellare la vecchia.

| Data | Decisione | Perché |
| --- | --- | --- |
| 2026-11-30 | Palette dalla copertina esporta i campioni in `.ase` (Adobe Swatch Exchange), uno RGB e uno CMYK, invece che dentro un IDML | Lo importano Affinity, InDesign e Illustrator senza aprire un documento; formato semplice e documentato |
| 2026-11-30 | Miniatura in negozio: misure indicative 150 px (ricerca), 90 (telefono), 60 (consigliati); il titolo «si legge» con maiuscole di almeno 6 px, «a fatica» da 4 a 6; le copertine accanto sono inventate (forme e parole senza senso) | Le misure cambiano da negozio a negozio: servono ordini di grandezza, non pixel esatti; niente copertine vere nel programma |
| 2026-11-30 | Crea copertina: ricolorazione automatica del disegno come spunta, spenta di partenza («Se non si legge sul fondo, rendilo nero o bianco da solo») | Scelta del curatore: dare la scelta, con il comportamento neutro come partenza |
| 2026-11-30 | Famiglia Illustrazione neutra: fondo automatico = la carta del disegno (o bianco per i PNG trasparenti, o un tono dall'immagine per foto e dipinti); titolo nel tocco di colore del disegno se ce n'è uno solo; niente più tavolozza «medi» scelta dal titolo, autore in corsivo, «tono su tono» e ricolorazione automatica | Principio 8: di partenza il disegno resta com'è e i colori vengono dall'immagine, non da un gusto personale; le altre scelte restano disponibili nel pannello |
| 2026-11-30 | Interfaccia in Svelte 5 + TypeScript, con SvelteKit in modalità statica (modello ufficiale di Tauri) | Leggera (si compila in poco codice), adatta ai pannelli, scritta bene dall'IA; il modello ufficiale evita configurazioni fatte a mano |
| 2026-11-30 | Identificativo dell'app: `io.github.pecia-project.pecia` | Non dipende dal dominio, ancora da scegliere; cambiarlo dopo sposterebbe le impostazioni degli utenti |
| 2026-11-30 | Lingua dell'interfaccia: segue quella del Mac (italiano se è italiano, altrimenti inglese); scelta manuale nelle impostazioni dell'app (tappa 0.1) | Chi ha il Mac in inglese ma lavora in italiano deve poter scegliere |
| 2026-11-30 | Finestra con la barra del titolo integrata (pulsanti del Mac sopra l'interfaccia, titolo nascosto) | Aspetto da app professionale, come Lightroom |
| 2026-11-29 | Principio 8, «Professionale e universale»: strumenti neutri e standard, il carattere sta nel logo e nell'interfaccia | Pecia deve servire a qualsiasi editore, genere e stile, non riprodurre il gusto di chi l'ha iniziata |
| 2026-11-29 | Crea copertina (tappa 0.2): 19 impaginazioni riordinate in 9 famiglie, approvate dal curatore; la famiglia Illustrazione va rifatta neutra; il profilo «Italiano» è sostituito da scelte che seguono lo stampatore (codice a barre, editore sul dorso, prezzo) | Niente doppioni né stili personali; KDP, IngramSpark e gli altri hanno regole diverse sul codice a barre |
| 2026-11-29 | Fiverr resta solo come nome di un formato d'immagine (gallerie Fiverr e Reedsy); «Set Fiverr» diventa «Set completo», «Esporta per social e Fiverr» diventa «Esporta per social e negozi» | Pecia è per tutti, non per una piattaforma |
| 2026-11-29 | Lingue: italiano e inglese (US e UK) curati a mano; alla 0.6 almeno francese, tedesco, spagnolo e portoghese con convenzioni tipografiche di base, Hunspell, FrequencyWords e LanguageTool | LanguageTool da solo non basta: controlla grammatica e ortografia, ma virgolette, lineette e spazi di ogni lingua li deve sistemare Pulisci |
| 2026-11-29 | `it_frequenze.json.gz` incluso: è la lista FrequencyWords (OpenSubtitles 2018, CC BY-SA 4.0), verificato voce per voce | Senza, Pulisci corregge meno refusi da solo (prova sul manoscritto d'esempio) |
| 2026-11-29 | Logo ¶ escluso dalla GPL: tutti i diritti riservati (titolare in CREDITI.md); si può usare senza modifiche per parlare di Pecia; i fork cambiano nome e logo | Fa parte dell'identità visiva personale del curatore |
| 2026-11-29 | Profili e convenzioni di un editore reale resi generici: profilo «Italiano» (stili) e «Italiano – Dizionario a voci»; convenzione «Italiano – interventi leggeri»; profilo di copertina «Italiano» | Nessun riferimento a clienti nel repository; stesso comportamento |
| 2026-11-29 | Font: nessuno incluso nell'app; interfaccia con il font di sistema, strumenti con i font installati dall'utente. Alla tappa 0.5, ricerca e installazione con un clic di font liberi (OFL, Apache, UFL) da Fontsource, con il repository GitHub di Google Fonts come riserva; niente API di Google Fonts | App leggera. Stessi font di Google Fonts, ma senza chiave API e senza passare dai server di Google; la licenza si vede prima di installare |
| 2026-11-29 | Gli script di Pulisci stanno tutti insieme in `/strumenti`, con `dizionari/` e `profili/` accanto; `/strumenti/condivisi` resta vuota per ora | Gli script si chiamano tra loro e cercano dizionari e profili nella propria cartella: spostarli vorrebbe dire riscriverli (vietato prima della 1.0) |
| 2026-11-29 | File d'esempio generati da uno script (`esempi/genera_esempi.py`), con difetti voluti per le prove | Si rifanno in qualsiasi momento e si sa esattamente cosa contengono |
| 2026-11-29 | `.gitignore` esclude ovunque DOCX, PDF, IDML, EPUB, progetti Affinity e InDesign, tranne in `/esempi` e `/risorse`, e le uscite degli strumenti | Rete di sicurezza contro i file dei clienti nel repository |
| 2026-11-29 | File del logo rinominati senza spazi: `risorse/logo/pecia-logo-antracite.png`, `-pergamena.png`, `-trasparente.png` | Nomi senza spazi, sicuri nel codice e sul web |
| 2026-11-29 | Logo di Pecia: pilcrow serif a doppia asta in blu `#405AFF`, in tre versioni (fondo antracite, fondo pergamena, trasparente) nella cartella `Logo Pecia/`; disposizione con la parola «Pecia» ancora da decidere | Segno editoriale, distinto dal marchio personale; il ¶ da solo regge come icona e foto profilo |
| 2026-11-29 | Palette di marchio e interfaccia: antracite `#1A1A1A`, pergamena `#EFE6D2`, accento unico blu `#405AFF` (contrasto 3,42 su antracite, 4,10 su pergamena, 5,09 su bianco) | Pochi colori, usati sempre allo stesso modo. Il blu va usato per segni grandi e riempimenti (testo bianco sopra), non per testi piccoli su fondo scuro; colori di stato (errori, avvisi) da definire |
| 2026-11-29 | Slogan: «A book maker's best friend.» (descrizione dell'organizzazione GitHub e chiusura del README) | Si ricorda subito e si rivolge a tutti: autori, editori, grafici |
| 2026-11-29 | Organizzazione GitHub: **pecia-project** (nome visualizzato «Pecia»); dominio da scegliere tra pecia.dev e getpecia.org, entrambi liberi al 29/11 | `pecia-app` risulta occupato dall'app spagnola Pecia.app; suffisso neutro e internazionale, che non si confonde con il nome |
| 2026-11-29 | Nome dell'app: **Pecia**, con il ¶ nel logo | Significato perfetto (produzione standardizzata dei libri nel Medioevo); nessun software né marchio in classe 9/42 trovato; pecia.app (app spagnola di lettura in beta) e account GitHub «pecia» (vuoto) già presi: si usano un altro dominio e un'organizzazione `pecia-app` |
| 2026-11-29 | Interfaccia: impostazioni comuni InDesign/Affinity con controlli veri, il resto in un elenco testuale; modello interno = IDML | Completezza senza un'interfaccia infinita |
| 2026-11-29 | Libreria di stili con importazione da IDML, creazione automatica e anteprima dal vivo (testo italiano vero, non lorem ipsum) | Non ricreare gli stili a ogni libro |
| 2026-11-29 | Griglia di base nell'IDML | Richiesta esplicita |
| 2026-11-29 | Scheda per l'editore nella 1.0 | Ponte tra autore e impaginatore; funziona anche al contrario |
| 2026-11-29 | Strumenti per autori nella 1.0: calcolatore di stampa e royalty, requisiti KDP e IngramSpark, pagine iniziali e finali, cartelle da 1800 battute | Molto richiesti, quasi introvabili gratis, codice in buona parte esistente |
| 2026-11-29 | LanguageTool integrato con un clic, in locale, come Blender | Preflight più forte di quello di Affinity, senza installazioni a mano |
| 2026-11-29 | Profili al primo avvio (autore, editore, grafico, tutto); scrivania personalizzabile dopo la 1.0 | Ogni utente vede solo ciò che gli serve |
| 2026-11-29 | Prepara immagini potenziato (anche da cartelle qualsiasi, stampa e web) | Utile ad autori ed editori |
| 2026-11-29 | Pulisci → IDML nella 1.0, come uscita di Pulisci | Massimo valore per chi impagina |
| 2026-11-29 | No mini-suite (niente fork di ArtCraft, niente ritocco immagini, niente rimozione sfondo) | Nessuno ha bisogno di un'altra suite fatta male; il progetto è complementare |
| 2026-11-29 | Blender scaricato dall'app con un clic, mai visibile | Compromesso accettato: usare Blender senza esporlo |
| 2026-11-29 | Tauri + script Python esistenti come motore per la 1.0; Rust per le parti di testo dopo | Arrivare presto a qualcosa di usabile |
| 2026-11-29 | Mac per la 1.0; Windows, Linux, browser dopo | Contenere le prove |
| 2026-11-29 | Open source su GitHub, licenza proposta GPL-3 | Aiutare quante più persone possibile |
| 2026-11-30 | Ponte: il nucleo Rust avvia solo script di un elenco chiuso (pulisci, conta_parole) e cerca `uv` in posti fissi (non nel PATH del Terminale) | L'interfaccia non può far avviare file a piacere; un'app aperta con doppio clic non vede il PATH |
| 2026-11-30 | Python incluso **già pronto** nel pacchetto (python-build-standalone 3.13 con le librerie installate), avviato direttamente; uv serve solo a chi costruisce l'app | Niente download né preparazione al primo avvio (tutto in locale, funziona anche offline e la prima volta); un solo modo di avviare gli script. Costo: ~135 MB in più nell'app |
| 2026-11-30 | Python avviato con `-B -E -s -X utf8` | L'app non scrive mai dentro se stessa (firma intatta), ignora le impostazioni Python dell'utente, testo sempre in UTF-8 |
| 2026-11-30 | Pacchetto firmato «ad hoc» (`signingIdentity: "-"`), macOS 11 o successivo, per ora solo Apple Silicon | Firma coerente con le risorse incluse; la firma Apple vera si decide alla 0.9; Intel (Python per x86_64) da aggiungere prima della beta |
| 2026-11-30 | Impostazioni in `~/Library/Application Support/Pecia/impostazioni.json` (lingua, profilo, cartella personale); le parole personali in `…/Pecia/dizionari/parole.txt`, passate agli script con la variabile `PECIA_PAROLE` | Gli aggiornamenti dell'app non toccano le scelte e le parole dell'utente; a `testo_check.py` si è aggiunta solo la lettura di una seconda cartella (nessuna riscrittura) |
| 2026-11-30 | Profili: filtrano gli strumenti secondo la tabella di `01_VISIONE.md`; «Mostra tutti gli strumenti» sempre a un clic | Chi non trova uno strumento non resta bloccato dalla scelta fatta al primo avvio |
| 2026-11-30 | Confronta, Elenco correzioni e Indice dei nomi si avviano con i file come argomenti (senza `--spec`): le loro opzioni sono descritte nel nucleo e girano su copie in una cartella nuova accanto al file | Script esistenti non riscritti prima della 1.0; la regola «uscite in cartelle nuove» vale per tutti |
| 2026-11-30 | Gli strumenti che funzionano senza file (Gabarit) mettono i risultati in `Documenti/Pecia/<Strumento>`, ogni volta in una cartella nuova («Gabarit», «Gabarit 2»…) | Senza un file di partenza non c'è un «accanto»; Documenti è visibile e non si sovrascrive nulla |
| 2026-11-30 | I profili seguono la tabella di `04_STRUMENTI.md` (più precisa di quella della Visione): Pulisci, Conta parole e Gabarit per tutti | Un autore deve poter pulire il proprio manoscritto senza cambiare profilo |
| 2026-11-30 | Nel nucleo una tabella per strumento: script, protocollo, cartella delle uscite, tipi di file, «senza file», rapporto da mostrare | Un posto solo dove aggiungere gli strumenti delle prossime tappe; messaggi chiari se il file è del tipo sbagliato |
| 2026-11-30 | `esempi/libro_esempio.pdf`: interno impaginato inventato (16 pagine, 14×21), generato da `genera_esempi.py libro` | Serve un «PDF finale» per Controlla PDF, Indice, Crea ebook e Mockup |

## 2026-11-30 · Anteprime e copertina dell'ebook nell'app
- Le anteprime (immagine, prima pagina di PDF, immagini di una cartella) le prepara un piccolo script nuovo, `strumenti/anteprima.py`, con le librerie già incluse (Pillow, pypdfium2): nessuna dipendenza nuova. Per i .docx non c'è anteprima: si vede il rapporto.
- Crea ebook: nell'app la copertina si sceglie dalla libreria o è assente; l'automatismo «con copertina nel nome» ha senso solo nel Finder. Il cambio sta nel nucleo, lo script non è toccato.
- Prepara immagini con un'immagine singola: lavora su una copia in una cartella provvisoria (poi tolta), così il risultato si chiama «<nome> – stampa» invece di prendere il nome della cartella dell'originale.

## 2026-11-30 · Crea copertina nell'app e anteprima dal vivo
- Anteprima dal vivo (richiesta del curatore): a ogni cambio, dopo 0,6 secondi di pausa, il nucleo rifà la copertina con lo script di sempre in una cartella provvisoria (`_uscita`, nessuna copia, nulla accanto ai file dell'utente) e mostra la prima pagina del PDF d'anteprima. Una sola esecuzione alla volta: i cambi arrivati nel frattempo fanno un solo giro in più. Lo script ci mette 0,2–2 secondi, quindi non serve un motore di disegno a parte.
- Le immagini si scelgono nel pannello (dalla libreria o dal Mac) e arrivano allo script come `extra1`…`extra4`, il protocollo che c'era già per «Aggiungi immagine…»; il nucleo toglie i posti vuoti e copia le immagini nella cartella della copertina, così l'IDML trova i suoi file accanto.
- Elenco dei caratteri: `strumenti/caratteri.py` riusa l'indice di Crea copertina, così la tendina offre proprio i nomi che lo script trova. La sua cache passa da `~/Library/Caches/Pulisci` a `~/Library/Caches/Pecia` (unica riga cambiata nello script).
- I testi lunghi viaggiano con gli a capo scritti come `\n` (il formato che lo script si aspetta); per gli altri strumenti gli a capo restano spazi.
- I testi del pannello che citano Finder o Affinity li rende neutri il nucleo, senza toccare lo script.

## 2026-11-30 · Modifica copertina e libreria ricordata
- Ogni copertina creata salva accanto all'IDML un file `<nome>_copertina.pecia` (JSON: tipo, file di partenza, scelte). I file nella stessa cartella sono scritti con il solo nome, così la cartella si può spostare. È il primo pezzo del futuro file di progetto (tappa 0.3 proposta).
- Rifare una copertina riscrive i file nella sua cartella (sono uscite di Pecia), ma prima ogni IDML presente si copia in «Versioni precedenti» con un numero: un ritocco fatto a mano non si perde mai. Le immagini già nella cartella non si copiano di nuovo, perché copiare un file su se stesso lo svuoterebbe.
- La libreria si salva in `~/Library/Application Support/Pecia/libreria.json` (solo i percorsi). All'avvio si tolgono i file che non esistono più e lo si dice.
- `*.pecia` è escluso da git ovunque tranne in `/esempi`: conterrà dati dei lavori.

## 2026-11-30 · Crea copertina riordinata
- Le 9 famiglie stanno nello script (`FAMIGLIE`): la scelta salvata resta la variante (`layout`), così le copertine salvate prima si riaprono uguali e le righe che dipendono dall'impaginazione non cambiano. Il pannello mostra «Famiglia» e «Variante» con un tipo di riga nuovo (popup con `famiglie`).
- Profilo dell'editore sostituito da tre scelte (`codice_barre`, `editore_dorso`, `prezzo_dove`) con valori di partenza per stampatore (`PREDEFINITI_STAMPA`). Le righe con `dipende_da` e `predefiniti` tornano al valore giusto quando cambia lo stampatore, ma non al primo caricamento (le scelte riaperte restano). Una copertina salvata con il vecchio profilo «Italiano» si rifà com'era.
- «Lo aggiunge lo stampatore»: sulla copertina non si stampa nulla in quell'area, c'è solo una guida non stampabile della misura dello stampatore.
- Lo script di Crea copertina è stato modificato (riordino previsto dalla roadmap, non una riscrittura); una copia di prima non serve: è nella cronologia di git.

## 2026-11-30 · Font variabili nell'anteprima della copertina
- ReportLab (il motore del PDF d'anteprima) legge di un font variabile solo il peso di base. Si ricava una copia «ferma» sul peso scelto con fontTools (`varLib.instancer`), con un nome PostScript suo (con lo stesso nome del Regular il PDF li scambierebbe), salvata in `~/Library/Caches/Pecia/caratteri` e riusata. L'IDML non cambia: nomina il font e lo stile, e il programma di impaginazione usa il font installato.
- fontTools (MIT) entra nel Python incluso senza le parti che non servono (conversioni, unioni, UFO, ecc.): +19 MB con i file precompilati, da ridurre alla tappa 0.3 insieme al resto.
- Controllo di non regressione del riordino: script prima/dopo con le stesse scelte, anteprime confrontate pixel per pixel e IDML confrontati file per file (script in sessione, non nel repository: era una verifica una tantum).

