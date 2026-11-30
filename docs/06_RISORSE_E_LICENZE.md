# Risorse e licenze

*Ultimo aggiornamento: 29 novembre 2026 · non è un parere legale: verificare prima della 1.0*

| Cosa | Licenza | Cosa fare |
| --- | --- | --- |
| Codice dell'app | GPL-3 (scelta proposta) | Coerente con Blender; chi la modifica condivide le modifiche. Alternativa: MIT |
| Blender | GPL | Scaricato dall'app da blender.org; usato come programma separato |
| LanguageTool | LGPL-2.1 | Scaricato dall'app, server locale; citarlo nei CREDITI |
| Java per LanguageTool ed EPUBCheck | Da scegliere una distribuzione OpenJDK con licenza redistribuibile | Verificare la licenza della distribuzione scelta |
| EPUBCheck | Licenza BSD (da verificare) | Citarlo nei CREDITI |
| Materiali, luci, rocce e legni di Poly Haven | CC0 | Si possono includere e redistribuire; elenco nei CREDITI |
| Ricerca materiali via API Poly Haven (dopo la 1.0) | Termini dell'API | Gratuita anche per uso commerciale; scritta «Powered by Poly Haven» accanto alla ricerca; User-Agent con il nome dell'app; avvisarli prima di pubblicare; leggere i termini completi (github.com/Poly-Haven/Public-API, ToS.md) |
| Librerie Python (pypdf, pdfplumber, pypdfium2, reportlab, lxml, numpy, Pillow) | Permissive (BSD, MIT, Apache e simili) | Compatibili con la GPL-3; elenco nei CREDITI |
| Profili colore ICC per la stampa | basICColor (ISO Coated v2 300%, PSO Uncoated, ISO Coated v2 Grey): Zlib, verificata il 30/11/2026 sul pacchetto Debian `icc-profiles-free` (main). I profili ECI originali (FOGRA39, PSO Coated v3) **no**: licenza non libera, includerli nell'app richiede un permesso scritto di ECI. Quelli Adobe (SWOP, Coated FOGRA39) no | Inclusi in `strumenti/colore/` (circa 3 MB), non modificati |
| Dizionari Hunspell italiano, inglese, spagnolo | Varie (GPL, LGPL, MPL) | Verificare ciascuno e citarlo |
| Lista di frequenza dell'italiano (`it_frequenze`) | CC BY-SA 4.0 (FrequencyWords, OpenSubtitles 2018): provenienza verificata il 29/11/2026 | Inclusa, con credito in CREDITI.md e `strumenti/dizionari/FONTI.md`. Le stesse liste esistono per decine di lingue |
| Trigrammi dell'italiano (`it_trigrammi`) | GPL-3.0, ricavati dal dizionario `it_IT` | Inclusi |
| Logo ¶ | Tutti i diritti riservati (titolare in CREDITI.md) | Escluso dalla GPL; condizioni d'uso in `risorse/logo/LEGGIMI.md`. Pratica comune nei progetti open source (Firefox, Rust): codice libero, nome e logo protetti |
| Dizionari genovesi (Frisoni 1910, Casaccia 1876) | Opere in pubblico dominio; verificare la trascrizione digitale usata | Pacchetto facoltativo dopo la 1.0 |
| Copertine e interni dei clienti | Non distribuibili | Mai nel repository né negli esempi: demo con copertine e testi inventati |
| Font | Nessun font incluso nell'app | L'interfaccia usa il font di sistema del Mac; gli strumenti usano i font già installati dall'utente. Gli esempi usano i font standard del PDF (Times, Helvetica), non incorporati |
| Ricerca e installazione di font (tappa 0.5) | Solo font con licenza OFL, Apache 2.0 o UFL: liberi anche per uso commerciale | Vedi «Font: da dove scaricarli» qui sotto |
| Nomi e marchi (Adobe, InDesign, Affinity, Amazon KDP…) | Marchi altrui | Solo per indicare compatibilità, mai nel nome o nel logo dell'app |

## Font: da dove scaricarli (proposta, da verificare alla tappa 0.5)

Richiesta: Pecia resta leggera e non include font. Gli strumenti usano quelli già installati sul Mac. Quando ne manca uno, l'app lo cerca e lo installa da una fonte di font gratuiti e liberi, anche per uso commerciale.

| Fonte | Come si usa | Dati inviati | Giudizio |
| --- | --- | --- | --- |
| **Fontsource** (fontsource.org, progetto open source) | Catalogo con API pubblica, senza chiave; i file arrivano da jsDelivr. Contiene i font di Google Fonts e altri font open source, con la licenza indicata per ogni famiglia | Indirizzo IP e font richiesto, a Fontsource e jsDelivr | **Proposta**: niente account o chiave, licenza leggibile per filtrare solo OFL, Apache e UFL |
| **Repository GitHub `google/fonts`** | Gli stessi file di Google Fonts, scaricati direttamente da GitHub; ogni famiglia ha il suo file di licenza | Indirizzo IP e font richiesto, a GitHub | Riserva, se Fontsource smette di funzionare |
| API di Google Fonts (Developer API) | Serve una chiave API legata a un account Google del progetto | Indirizzo IP, font richiesto e chiave dell'app, a Google | **Scartata**: non serve, perché gli stessi font si trovano sopra senza passare dai server di Google |
| Fontshare (Indian Type Foundry), Velvetyne, Collletttivo | Ottimi font, ma licenze diverse tra loro (Fontshare usa una licenza propria, non OFL) e nessuna API comune | — | Da valutare dopo la 1.0, solo con licenza verificata famiglia per famiglia |

Regole: nessuna richiesta finché l'utente non apre la ricerca; prima di installare l'app mostra la licenza; i font vanno in `~/Library/Fonts` (nessuna password richiesta); nessun dato del manoscritto viene inviato, solo il nome del font cercato. È un download dichiarato come Blender e LanguageTool (CLAUDE.md, ARCHITETTURA).

## Codice a barre

Oggi il codice a barre si fa con servizi online (per esempio tec-it) o con quello gratuito di IngramSpark; KDP lo aggiunge da solo se lo spazio è vuoto. Nell'app, se arriverà, si genera in locale (EAN-13 è uno standard libero).

## File CREDITI.md

Da tenere aggiornato a ogni componente nuovo: nome, versione, licenza, link, cosa fa nell'app.
