# Roadmap fino alla prima release pubblica

*Ultimo aggiornamento: 3 dicembre 2026*

Nove tappe. Ognuna si chiude con un risultato che si può provare; si passa alla successiva solo quando la precedente funziona. Prima Mac, poi gli altri sistemi.

## Le tappe

| Tappa | Cosa introduce | Si chiude quando | Stima |
| --- | --- | --- | --- |
| **0 · Preparazione** | Nome, repository GitHub, licenza GPL-3, file CREDITI, script di Pulisci 5.7 ripuliti da dati e percorsi personali, copertine e manoscritti d'esempio inventati | Il repository è pubblico (anche quasi vuoto) e nessun file contiene lavori di clienti | 1 settimana |
| **0.1 · Il guscio** | App Tauri per Mac con libreria, anteprima e pannello strumenti; scelta del profilo al primo avvio; Python incluso (uv); dentro l'app: Pulisci, Conta parole, Confronta documenti, Elenco correzioni, Indice dei nomi | Pulisci e Conta parole funzionano da dentro l'app su un Mac che non ha mai visto gli script | 3–4 settimane |
| **0.2 · Stampa e immagini** | Controlla PDF, Gabarit copertina, Crea copertina (impaginazioni riordinate in 9 famiglie, scelte che seguono lo stampatore: vedi 04_STRUMENTI), Crea ebook; Prepara immagini potenziato; tre strumenti nuovi: Esporta per social e negozi, Miniatura in negozio, Palette dalla copertina; **selettore colore professionale** (slider RGB, HSB, CMYK, Lab, profilo colore, contagocce, avviso fuori gamma) con anteprima istantanea del colore *(chiesto dal curatore il 30/11/2026)* | Un libro va dal PDF impaginato a copertina, ebook e immagini pronte senza uscire dall'app | 2–3 settimane |
| **0.3 · Progetti e leggerezza** *(chiesta dal curatore il 30/11/2026)* | **Dimagrimento** per primo: obiettivo **massimo 100 MB** per l'app di base, **ideale sotto i 50 MB** (vedi «Peso dell'app» in 03_ARCHITETTURA), con una prova che segnala se il peso cresce. **Anteprima scattante**: il motore Python resta acceso tra un cambio e l'altro invece di ripartire ogni volta (oggi ogni cambio rifà la copertina da zero). Poi **File di progetto `.pecia`** come i documenti di Photoshop, Premiere o Affinity: menu File con Nuovo, Apri, Apri recenti, Salva (⌘S), Salva con nome (⇧⌘S), Chiudi; nome del progetto nella finestra con il segno delle modifiche non salvate; domanda prima di chiudere senza salvare. Il progetto contiene la libreria usata, le scelte e lo stato di ogni strumento, i controlli fatti e i risultati, e resta com'era all'ultimo salvataggio. **Salvataggio automatico** dopo il primo salvataggio, con l'intervallo nelle preferenze. Libreria più potente: file **sempre disponibili** (fissati per tutti i progetti) e file **del progetto**; **cartelle** e sottocartelle per ordinarli; **importare una cartella intera** (per esempio `esempi`); «Raccogli i file» che copia accanto al progetto tutti i file usati, come il pacchetto di InDesign. Base già pronta: la libreria si ricorda i file; ogni copertina salva le sue scelte in un `.pecia` (Modifica copertina) | L'app di base pesa meno di 100 MB; un libro si chiude, si riapre il giorno dopo con tutti i file e le scelte, e si consegna senza aver perso nulla | 2–3 settimane |
| **0.4 · Mockup** | Blender scaricato dall'app con un clic (fatto il 02/12/2026 come «Componenti», con LanguageTool e Java); avanzamento visibile per ogni esportazione, con barra d'accento e rotella, e avanzamento vero dei mockup (richiesta del curatore, 02/12/2026); Copertina 3D e Mockup 2D; anteprima Lampo nel pannello; coda dei lavori (la resa finale gira mentre si lavora) | Una persona poco tecnica arriva da sola dalla copertina al set completo di immagini | 2–3 settimane |
| **0.45 · Strumenti divisi e in due lingue** *(decisa dal curatore il 03/12/2026)* | Ogni strumento fa una cosa sola (divisioni in `10_PROPOSTA_STRUTTURA.md`, «Divisioni proposte»): **Pulisci** diviso in Pulisci il testo, Assegna stili, Ortografia e coerenza, Esporta IDML (solo il guscio: il contenuto dell'IDML resta alla 0.5); **Controlla PDF** separato da Confronta PDF e manoscritto, il confronto tra versioni in Confronta documenti; **Copertina** divisa dentro (calcolo del dorso in comune con Gabarit e con la scheda, impaginazione, colori, codice a barre); un solo elenco di formati per Mockup, Esporta per social e Copertina 3D. **Opzioni e messaggi d'errore degli strumenti in italiano e inglese** (prima erano in «Dopo la 1.0»). Testi brevi e valori predefiniti neutri (principio 8). Uno strumento per sessione, ognuno con la sua prova prima/dopo sui file di `/esempi`; le scelte salvate nei progetti di prima continuano a valere | Con l'app in inglese anche le opzioni degli strumenti sono in inglese; nessuno strumento fa due cose diverse; le prove prima/dopo danno risultati uguali | 2–3 settimane |
| **0.5 · IDML e stili** | Pulisci → IDML (formato, margini, griglia di base, stili, pagine mastro, sezioni, testo scorso, note vere, campioni colore, segnaposti dell'indice, stile del sommario); **editor di stili** (richiesta del curatore, 02/12/2026: vedi docs/07_DECISIONI.md) e Pulisci che produce stili generici invece di quelli finali di un modello; libreria di stili con importazione da IDML, creazione automatica e anteprima dal vivo; **font**: l'app usa i font già installati sul Mac, segnala quelli che mancano a uno stile o a un IDML e li cerca e installa con un clic da un catalogo di font liberi (vedi docs/06_RISORSE_E_LICENZE.md) | L'IDML di un libro vero si apre in InDesign e in Affinity; si sa per iscritto cosa arriva in Affinity e cosa no; un font mancante si installa senza uscire dall'app | 5–7 settimane |
| **0.6 · Lingua e autori** | LanguageTool integrato (un clic, in locale); **altre lingue** oltre a italiano e inglese US/UK (almeno francese, tedesco, spagnolo, portoghese): convenzioni tipografiche di base per ciascuna (virgolette, lineette, spazi), dizionari Hunspell di LibreOffice e liste di frequenza FrequencyWords, grammatica da LanguageTool; EPUBCheck in Crea ebook; strumenti per autori: Scheda per l'editore, Calcolatore di stampa e royalty, Requisiti KDP e IngramSpark, Pagine iniziali e finali; cartelle da 1800 battute in Conta parole | Un autore prepara il pacchetto per l'editore e il file per KDP senza aiuto; un manoscritto francese o tedesco esce pulito con le virgolette giuste | 4–5 settimane |
| **0.9 · Beta privata** | 3–5 colleghi la provano; prova di velocità e memoria su un computer modesto; peso dell'app ridotto; correzioni; prova automatica di ogni strumento su file d'esempio; decisione sulla firma Apple; README in italiano e inglese con video breve | Nessun tester ha bisogno di chiedere come si installa o come si usa uno strumento | 2–3 settimane |
| **1.0 · Release pubblica** | Pacchetto per Mac su GitHub, pagina del progetto, annuncio | — | — |

**Totale stimato: 23–32 settimane, cioè circa 5½–7½ mesi.**

**Perché la 0.45 prima di IDML e stili** (deciso il 03/12/2026): la 0.5 parte da Pulisci, che va diviso comunque prima di fargli produrre IDML e stili generici; conviene dividerlo una volta sola. E con l'interfaccia già in inglese, le opzioni in italiano lasciano l'app a metà: si traducono mentre si riscrivono le stesse righe.

**Perché i progetti subito dopo la 0.2** (ordine deciso il 30/11/2026): il file di progetto e la libreria a cartelle sono la struttura su cui poggia tutto il resto; farli prima dei mockup e dell'IDML vuol dire che ogni strumento nuovo nasce già dentro un progetto, senza doverlo adattare dopo. E il dimagrimento fatto presto evita di costruire sopra librerie che poi andrebbero tolte. La 0.2 si finisce prima perché è a metà e si chiude con una prova completa del libro d'esempio.

### Su cosa si basa la stima

- Tempo volontario, in sessioni con Claude Code entro i limiti d'uso (che rallentano: si lavora a sessioni distribuite, non a sprint).
- La tappa più incerta è la 0.5: la specifica completa dell'IDML non è più pubblicata da Adobe, si lavora dal cookbook dell'SDK di InDesign e da file d'esempio. Può allungarsi.
- Le stime non includono imprevisti di macOS (come il pulsante della finestra che a novembre 2026 ha iniziato a restituire testo invece di numeri).
- Con più tempo o limiti d'uso più ampi i tempi si accorciano; la sequenza resta la stessa.

## Dopo la 1.0 (solo se c'è pubblico)

1. Versione Windows, poi Linux.
2. Immagini piazzate dentro l'IDML.
3. Imposizione a segnature (per chi rilega a mano).
4. Codice a barre ISBN generato in locale.
5. Passaggio in Rust delle parti più usate (lettura dei .docx e dei PDF, immagini), per scendere sotto i 50 MB e andare più veloci: si comincia dove si risparmia di più (vedi «Peso dell'app» in 03_ARCHITETTURA).
6. Versione nel browser per chi ha un server (Docker), con interfaccia che si adatta al telefono per consultare rapporti e mockup.
7. Scrivania personalizzabile (strumenti spostabili, come Adobe).
8. Pacchetto facoltativo con i dizionari genovesi.
9. Ricerca di materiali Poly Haven dentro l'app.
10. Unità di misura doppie: i formati restano come nello standard (per esempio 6 × 9 in), con tra parentesi l'equivalente nel sistema preferito dall'utente (mm o pollici), e viceversa; impostazione nelle preferenze.
11. Migliorare l'esperienza d'uso della scelta dei file negli strumenti (secondo documento, elenco voci): oggi un menu con i file della libreria, da rendere più immediato (idea del curatore, 30/11/2026).
12. ~~Testi delle opzioni degli strumenti anche in inglese~~: spostato nella tappa 0.45 (03/12/2026).
13. Modifica copertina anche su un IDML ritoccato a mano in InDesign o Affinity: cambiate le pagine, allargare il dorso e spostare quarta, alette e oggetti senza perdere i ritocchi (oggi Modifica copertina rifà la copertina dalle scelte salvate e conserva l'IDML di prima in «Versioni precedenti»; idea del curatore, 30/11/2026).
14. Cycles staccato da Blender e chiamato da Rust al posto di Blender intero (100-200 MB invece di 1 GB): mesi di lavoro e manutenzione continua, solo se il peso di Blender diventa un problema per molti (vedi `10_PROPOSTA_STRUTTURA.md`).
15. Mockup di collana con le copertine di più progetti; catalogo delle novità di un editore; card con una citazione dal libro per i social.
16. Piccoli stampati del libro, ognuno con file per la tipografia e mockup: segnalibro, fascetta, cartolina e volantino di presentazione.
17. Dati n-grammi di LanguageTool (controlli più fini, molti GB) come download facoltativo.
18. «Versioni precedenti»: tenere solo le ultime N, o mostrarle nell'app. Dizionari compressi per alleggerire il pacchetto.
19. Anteprima dei .docx al centro (oggi: tipo, peso, data e «Mostra nel Finder»; giro UX, punto 11).

## Rischi principali

| Rischio | Cosa succede | Come evitarlo |
| --- | --- | --- |
| Perfezionismo | La 1.0 non esce mai | Si pubblica quando le tappe sono raggiunte; le idee nuove vanno in «Dopo la 1.0» |
| App non firmata da Apple | macOS dice «danneggiata» o «sviluppatore non identificato» e molti si fermano | Abbonamento Apple Developer (a pagamento, annuale) oppure pagina di istruzioni illustrata: si decide alla 0.9 |
| macOS cambia qualcosa | Uno strumento smette di funzionare in silenzio | Prova automatica di ogni strumento prima di ogni release |
| Blender o LanguageTool cambiano | I mockup o il controllo si rompono | Si scarica l'ultima versione stabile (scelta del curatore, 02/12/2026) con tre protezioni: versione minima, prova automatica al primo uso, ripiego sulla LTS di Blender se la nuova rompe qualcosa |
| Troppe richieste | La manutenzione diventa un lavoro | README chiaro sul progetto volontario; segnalazioni con un modulo guidato |
| Limiti d'uso dell'IA | Le sessioni si fermano a metà | Un passo per sessione, STATO.md sempre aggiornato |
| Dati dei clienti nel repository | Un manoscritto finisce pubblico | Cartelle di prova fuori dal repository (.gitignore), controllo prima di ogni pubblicazione |
