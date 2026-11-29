# Architettura

*Ultimo aggiornamento: 29 novembre 2026*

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
| Sistemi | Mac per la 1.0; Windows e Linux dopo | Ogni sistema moltiplica le prove |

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
