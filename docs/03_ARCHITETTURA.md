# Architettura

*Ultimo aggiornamento: 30 novembre 2026*

Un'app leggera in Rust fa da regia; il lavoro pesante lo fanno gli script Python che già funzionano e Blender, entrambi invisibili all'utente.

```
┌──────────────────────────── App (Tauri) ────────────────────────────┐
│  Libreria (sx)        Anteprima (centro)        Pannello strumenti (dx) │
│  ─────────────────────────────────────────────────────────────────── │
│  Nucleo in Rust: progetti, coda dei lavori, impostazioni, download   │
└──────────────┬───────────────────┬───────────────────┬───────────────┘
               │                   │                   │
     Strumenti di testo      Motore 3D            Risorse e componenti
     e PDF (Python, uv)      (Blender, in         (materiali CC0, Blender,
                             background)           LanguageTool + Java)
```

## Scelte

| Cosa | Scelta | Perché |
| --- | --- | --- |
| Interfaccia | Tauri 2 (Rust + interfaccia web nel motore web del sistema) | App di pochi MB, aspetto curato, ed è il tipo di interfaccia che l'IA scrive meglio. Alternative tutte Rust (Slint, egui) più leggere ma più faticose da rendere belle |
| Interfaccia web | Da decidere alla tappa 0.1 (proposta: Svelte o HTML/TS semplice, niente framework pesanti) | Leggerezza |
| Nucleo | Rust | Coda dei lavori, avvio dei motori, download con verifica, impostazioni |
| Strumenti di testo, PDF, immagini | Gli script Python di Pulisci 5.7, avviati con uv e un Python incluso nell'app | Funzionano già; riscriverli prima della 1.0 sarebbe mesi senza niente di nuovo per l'utente. Si portano in Rust dopo, uno alla volta |
| 3D | Blender (GPL) scaricato dall'app al primo uso, versione fissa, avviato in background (`-b`) | Rifare un motore di resa è impensabile; usato come programma separato non vincola la licenza dell'app |
| Grammatica | LanguageTool (LGPL-2.1) con il suo Java, scaricati con un clic, server locale avviato e fermato dall'app | Tutto in locale; stesso Java usato da EPUBCheck |
| Anteprima stili | Da valutare: Typst (motore tipografico open source in Rust) o il motore web | Sillabazione e giustificazione credibili |
| Sistemi | Mac per la 1.0; Windows e Linux dopo (Linux anche su computer vecchi, da chiavetta: vedi «Leggerezza e portabilità») | Ogni sistema moltiplica le prove |

## Leggerezza e portabilità (requisito, 30/11/2026)

Pecia deve restare scattante anche su un portatile vecchio con Linux avviato da una chiavetta. Linux arriva dopo la 1.0, ma le scelte di oggi non devono chiudere quella strada:
- nel nucleo e nell'interfaccia niente che esista solo su macOS (percorsi, servizi di sistema); dove serve, una funzione per sistema;
- il motore web del sistema (Tauri: WebKit su Mac, WebKitGTK su Linux) invece di un browser incluso;
- gli script Python si avviano solo quando servono e finiscono subito; niente processi che restano accesi in sottofondo;
- il Python incluso e le librerie vanno ridotti all'indispensabile (oggi ~170 MB): da misurare e tagliare prima della beta;
- Blender e LanguageTool restano facoltativi: senza, il resto dell'app funziona uguale.

## Peso dell'app (obiettivo del curatore, 30/11/2026)

**Massimo 100 MB** per l'app di base (senza Blender, LanguageTool e altri componenti scaricabili); **ideale sotto i 50 MB**. Riferimenti indicativi, a memoria del curatore e da verificare: i programmi della suite Affinity intorno ai 100 MB l'uno; RapidRAW (Rust, stile Lightroom) intorno ai 10–20 MB.

Dove va oggi (pacchetto di prova del 30/11/2026, 165 MB):

| Parte | MB | Cosa si può fare |
| --- | --- | --- |
| Programma Rust (build di prova) | 33 | La build finale con ottimizzazioni e simboli tolti scende a circa 8–12 |
| Interprete Python | 17 | Resta finché ci sono gli script |
| Libreria standard di Python | ~23 | Togliere i pezzi mai usati (prove, tkinter, idlelib, ensurepip…) |
| Librerie aggiunte | 94 | ~26 di doppioni compilati (`__pycache__` accanto ai sorgenti: ne basta uno); 4 librerie PDF con compiti simili (pdfminer, pdfplumber, pypdf, pypdfium2): ridurle a una o due; numpy (16) e cryptography (11) da verificare se servono davvero |
| Script di Pecia | 5 | — |

**Fatto il 30/11/2026 (tappa 0.3, passo 1)**: versione definitiva **94 MB** su disco, **43 MB** compressa (il download), con lo stesso Python e le stesse librerie di prima, nessuna riscrittura. `app/python/dimagrisci.sh` (lanciato da `prepara.sh`, si può rilanciare): parti mai usate tolte (tabelle dei caratteri CJK di pdfminer, objectify e HTML di lxml, AVIF di Pillow, documentazione e riga di comando interattiva di Python, sorgenti C e Cython), solo codice compilato `.pyc` al posto dei sorgenti delle librerie, libreria standard compressa in `lib/python313.zip`, simboli di debug tolti e firma rifatta; il programma Rust in versione definitiva pesa 4 MB. Il Python incluso passa da 152 a 82 MB; l'avvio degli strumenti resta di circa 0,1 s. La prova del pacchetto ora **fallisce** se la versione definitiva supera i 100 MB.

**Secondo giro (03/12/2026)**: **83 MB** su disco, **38 MB** compressa. Tolti: la metà Intel delle librerie «universali» (6 MB; il pacchetto è solo Apple Silicon: una versione per Intel o universale dovrà saltare quel taglio, che comunque si fa solo se l'interprete è di un tipo solo), i disegni vettoriali e i caratteri Type 1 di ReportLab, f2py, polinomi e Fourier di numpy; il programma Rust compilato per occupare meno (`opt-level = "s"`). Il Python incluso passa da 82 a 71 MB, il programma da 4,2 a 3,8.

Per scendere ancora (non fatto): dizionari compressi (circa 3 MB, tocca gli script), cryptography senza la parte non usata (9 MB, difficile), fare a meno di numpy (11 MB, riscrittura di tre strumenti).

Dove andava prima del secondo giro (94 MB): interprete Python 15, fontTools 14 (serve solo al peso preciso dei font variabili nell'anteprima), numpy 11 (analisi delle immagini: colori, scontorno), lxml 10, cryptography 9 (solo per i PDF cifrati, la vuole pdfminer), Pillow 8, script di Pecia e profili colore 8, PDFium 6, ReportLab 6, libreria standard compressa 4, programma Rust 4.

Strada da qui verso i 50: (a) cryptography facoltativa (−9: i PDF cifrati si aprono con pypdf o si chiede di toglierne la password); (b) fontTools scaricato solo quando serve un font variabile (−14); (c) numpy sostituita da Pillow dove basta (−11, è riscrittura di parti di script: dopo la 1.0). Con (a) e (b) si arriva intorno ai 70; sotto i 50 serve (c) e portare in Rust le parti più pesanti.

Strada originale: (1) pulizia senza riscrivere nulla, stima 60–70 MB; (2) togliere le librerie doppie, adattando gli script dove serve (è manutenzione, non riscrittura); (3) per scendere sotto i 50, portare in Rust le parti più pesanti, cominciando da quelle che fanno risparmiare di più (lettura di .docx e PDF, immagini). Una prova automatica misura il pacchetto e avvisa se supera l'obiettivo.

## File di progetto `.pecia` (tappa 0.3)

Un solo formato con un campo `tipo`: oggi `copertina` (le scelte salvate accanto a una copertina, per Modifica copertina), alla 0.3 `progetto` (libreria, cartelle, stato di ogni strumento, risultati). Il formato è JSON leggibile, con i percorsi relativi al progetto dove possibile; se servirà metterci dentro anteprime o file, diventerà un archivio zip con lo stesso JSON dentro. Le copertine salvate oggi diventeranno pezzi del progetto senza conversioni.

## Il ponte app ↔ strumenti (riuso di quello che esiste)

Gli script di Pulisci 5.7 hanno già un protocollo che l'app può riusare quasi com'è:

1. **`--spec <file>`** → lo script stampa in JSON la descrizione delle opzioni: schede, sezioni, righe di tipo `campo`, `popup`, `spunte`, `info`, `sezione`, con `aiuto`, `predefinito`, `mostra_se` (`valori` o `non`). Oggi la disegna `finestra.js` (JXA); domani la disegna il pannello destro dell'app. **Stesso formato, nessuna riscrittura degli script.**
2. **Esecuzione** → lo script riceve il file e le scelte (`--chiave valore`), scrive i risultati in una cartella di uscita e un rapporto `.txt`.
3. **Da aggiungere**: righe di avanzamento su stdout in JSON (`{"fase": "...", "percento": 40}`) per la barra nell'app, e un codice d'uscita chiaro con un messaggio leggibile.

Attenzione nota (Pulisci 5.6): il ponte JXA di macOS restituisce numeri come testo («1000»). Nell'app non c'è più JXA, ma ogni valore che arriva da fuori va convertito esplicitamente.

## Struttura del repository (proposta)

```
/app            Tauri: src-tauri (Rust) + ui (interfaccia)
/strumenti      gli script Python (dalla cartella Pulisci), uno per strumento
/strumenti/condivisi   codice comune (lettura docx/pdf, rapporti, stili)
/risorse        materiali CC0 inclusi, profili, dizionari distribuibili
/esempi         manoscritti e copertine inventati per prove e demo
/prove          prova automatica di ogni strumento sugli esempi
/docs           questi documenti
CLAUDE.md  STATO.md  CREDITI.md  LICENSE  README.md
```

## Dove stanno i dati dell'utente

- Componenti scaricati (Blender, LanguageTool, Java, materiali): nella cartella dell'app in Application Support, con dimensione visibile e pulsante per toglierli.
- Profili, libreria di stili, dizionari personali (`parole.txt`): cartella dell'utente, mai sovrascritta dagli aggiornamenti.
- Uscite: accanto al file di partenza, in una cartella con nome chiaro (come oggi).

## Regole tecniche

- Nessuna chiamata di rete tranne i download dichiarati (Blender da blender.org, LanguageTool, materiali Poly Haven con User-Agent dell'app e credito visibile, font liberi da Fontsource o dal repository di Google Fonts su GitHub, solo quando l'utente li cerca).
- Nessun font incluso: l'interfaccia usa il font di sistema; gli strumenti leggono i font installati sul Mac.
- Download sempre con verifica dell'integrità e ripresa dopo interruzione.
- Nessun dato dei manoscritti nei log; la funzione «Segnala un problema» riusa l'anonimizzazione di Diagnosi per Claude (nomi propri → «N7», parole non comuni → ▢).
