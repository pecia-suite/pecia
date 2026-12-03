# Crediti e licenze

*Ultimo aggiornamento: 30 novembre 2026*

Pecia è distribuita con licenza **GPL-3.0** (vedi `LICENSE`). Qui sono elencati tutti i componenti di terze parti: nome, licenza, link e cosa fanno nell'app. Ogni dipendenza nuova va aggiunta qui, e solo se ha una licenza compatibile con la GPL-3.

«Da verificare» vuol dire che la licenza va controllata sul sito ufficiale prima della 1.0.

## Python incluso nell'app (preparato da `app/python/prepara.sh`, versioni fissate in `app/python/librerie.txt`)

| Componente | Licenza | Link | Cosa fa |
| --- | --- | --- | --- |
| Python 3.13 | PSF-2.0 (compatibile GPL) | https://www.python.org | Fa girare gli script degli strumenti |
| python-build-standalone | MPL-2.0 | https://github.com/astral-sh/python-build-standalone | La versione autonoma di Python inclusa nell'app (costruita con libedit, senza readline né GDBM, che sono GPL) |

## Librerie Python (usate dagli script in `/strumenti`, incluse nell'app)

| Componente | Licenza | Link | Cosa fa |
| --- | --- | --- | --- |
| lxml | BSD-3-Clause | https://lxml.de | Lettura e scrittura di DOCX, IDML ed EPUB (XML) |
| pdfplumber | MIT | https://github.com/jsvine/pdfplumber | Lettura del testo e delle posizioni nei PDF |
| pypdf | BSD-3-Clause | https://github.com/py-pdf/pypdf | Lettura dei PDF, metadati, pagine |
| pypdfium2 (con PDFium) | Apache-2.0 o BSD-3-Clause; PDFium BSD-3-Clause | https://github.com/pypdfium2-team/pypdfium2 | Immagini delle pagine PDF (mockup, anteprime, copertine 3D) |
| Pillow | MIT-CMU (HPND) | https://python-pillow.org | Immagini: conversioni, ridimensionamenti, grigi |
| ReportLab | BSD-3-Clause | https://www.reportlab.com | Creazione di PDF (gabarit, copertine) |
| fontTools | MIT | https://github.com/fonttools/fonttools | Peso preciso dei font variabili nell'anteprima della copertina (solo le parti che servono) |
| LittleCMS (dentro Pillow, `ImageCms`) | MIT | https://www.littlecms.com | Conversioni di colore con i profili ICC (Prepara immagini) |
| Profili colore basICColor: ISO Coated v2 300%, PSO Uncoated ISO12647, ISO Coated v2 Grey 1c (`strumenti/colore/`) | Zlib (basICColor GmbH / Color Solutions, rilasciati tramite OpenICC; pacchetto Debian `icc-profiles-free` 2.4, sezione main) | https://wiki.freedesktop.org/www/OpenIcc/ProfilePackages/ | CMYK per carta patinata e uso mano, grigi per la stampa. File non modificati |
| NumPy | BSD-3-Clause | https://numpy.org | Calcoli sulle immagini (colori della copertina) |
| cryptography | Apache-2.0 o BSD-3-Clause | https://github.com/pyca/cryptography | Richiesta da pdfminer.six (PDF cifrati) |
| cffi, pycparser | MIT; BSD-3-Clause | https://cffi.readthedocs.io | Richieste da cryptography |
| charset-normalizer | MIT | https://github.com/jawah/charset_normalizer | Richiesta da pdfminer.six (codifiche del testo) |
| pdfminer.six | MIT | https://github.com/pdfminer/pdfminer.six | Richiesta da pdfplumber (lettura dei PDF) |
| python-docx | MIT | https://github.com/python-openxml/python-docx | Solo per generare i file d'esempio in `/esempi` |

## App (in `/app`)

| Componente | Licenza | Link | Cosa fa |
| --- | --- | --- | --- |
| Tauri 2 (e `tauri-plugin-opener`, `tauri-plugin-dialog`) | MIT o Apache-2.0 | https://tauri.app | La finestra dell'app e il nucleo in Rust |
| serde, serde_json | MIT o Apache-2.0 | https://serde.rs | Lettura e scrittura dei dati JSON nel nucleo |
| sha2 (RustCrypto) | MIT o Apache-2.0 | https://github.com/RustCrypto/hashes | Controlla l'impronta (sha256) dei componenti scaricati |
| trash | MIT | https://github.com/Byron/trash-rs | «Disinstalla» nelle Impostazioni › Componenti: sposta nel Cestino le copie scaricate da Pecia |
| libc | MIT o Apache-2.0 | https://github.com/rust-lang/libc | «Ferma» un solo lavoro: interrompe lo script e i programmi che ha avviato (macOS e Linux) |
| Svelte 5 e SvelteKit | MIT | https://svelte.dev | L'interfaccia |
| Vite | MIT | https://vite.dev | Prepara l'interfaccia per l'app (solo sviluppo) |
| TypeScript | Apache-2.0 | https://www.typescriptlang.org | Controllo del codice dell'interfaccia (solo sviluppo) |

## Interfaccia

| Componente | Licenza | Link | Cosa fa |
| --- | --- | --- | --- |
| Lucide (icone, `lucide-static` 1.86) | ISC | https://lucide.dev | Le icone dei pulsanti. Nel progetto sono copiate solo quelle usate, in `app/src/lib/Icona.svelte`; il pacchetto `lucide-static` serve solo nello sviluppo per copiarle |

## Componenti facoltativi (non inclusi nell'app: si scaricano solo se l'utente lo chiede, dai siti ufficiali)

| Componente | Licenza | Da dove | Cosa fa |
| --- | --- | --- | --- |
| Blender | GPL-3.0 o successiva | https://download.blender.org/release/ (ultima versione stabile, con impronta sha256) | Rese dei mockup 3D fotorealistici (Copertina 3D). Programma separato, avviato da Pecia; quello già in Applicazioni si usa così com'è |
| LanguageTool (server e riga di comando) | LGPL-2.1 o successiva | https://repo1.maven.org/maven2/org/languagetool/languagetool-standalone/ (pubblicazione ufficiale del progetto, con impronta sha256; pagina: https://languagetool.org/download/) | Grammatica e stile, in locale (dalla 0.6) |
| Java: Eclipse Temurin (solo JRE), se sul Mac non c'è un Java 17 o più | GPL-2.0 con Classpath Exception | https://api.adoptium.net (ultima LTS, con impronta sha256) | Serve a far girare LanguageTool; resta nella cartella di Pecia |

## Strumenti

| Componente | Licenza | Link | Cosa fa |
| --- | --- | --- | --- |
| uv | MIT o Apache-2.0 | https://github.com/astral-sh/uv | Solo per chi costruisce l'app: scarica Python e installa le librerie. Non è incluso nell'app |

## Dizionari (in `/strumenti/dizionari`, dettagli in `FONTI.md`)

| Componente | Licenza | Fonte | Cosa fa |
| --- | --- | --- | --- |
| Dizionario italiano Hunspell (`it_IT`), © Turconi, Prina, Pescetti, LibreItalia | GPL-3.0 (dichiarata nel file .aff) | https://github.com/LibreOffice/dictionaries | Ortografia italiana |
| Lista di frequenza dell'italiano (`it_frequenze.json.gz`), da FrequencyWords di Hermit Dave (OpenSubtitles 2018) | CC BY-SA 4.0 | https://github.com/hermitdave/FrequencyWords | Sceglie la correzione più probabile di un refuso; anonimizzazione di Diagnosi |
| Modello a trigrammi dell'italiano (`it_trigrammi.json.gz`) | GPL-3.0, perché ricavato dal dizionario `it_IT` con `costruisci_lm.py` | generato in casa | Sceglie la correzione più probabile di un refuso |
| Dizionario inglese US Hunspell (`en_US`, SCOWL) | licenza SCOWL, permissiva: **da verificare** | https://github.com/LibreOffice/dictionaries | Ortografia inglese americana |
| Dizionario inglese UK Hunspell (`en_GB`), © Marco A. G. Pinto e altri | LGPL (dichiarata nel file .aff): **versione da verificare** | https://github.com/LibreOffice/dictionaries | Ortografia inglese britannica |
| Dizionario spagnolo Hunspell (`es_ES`, RLA-ES) | GPL / LGPL / MPL (tripla licenza): **da verificare** | https://github.com/LibreOffice/dictionaries | Riconoscere le citazioni in spagnolo |
| `irregolari_it.txt` | GPL-3.0 (parte di Pecia) | scritto a mano per Pulisci | Forme italiane valide che il dizionario non conosce |

## Componenti scaricati dall'app (dalle tappe successive)

Non sono inclusi nel repository: l'app li scarica dal sito ufficiale quando servono.

| Componente | Licenza | Link | Cosa fa | Tappa |
| --- | --- | --- | --- | --- |
| Blender | GPL-2.0 o successiva | https://www.blender.org | Motore 3D invisibile per Copertina 3D | 0.4 |
| Materiali, luci e oggetti di Poly Haven | CC0 | https://polyhaven.com | Superfici, pareti, luci e oggetti delle scene 3D | 0.4 |
| LanguageTool | LGPL-2.1 | https://languagetool.org | Controllo di grammatica e stile, in locale | 0.6 |
| Java (OpenJDK, distribuzione da scegliere) | da verificare | — | Serve a LanguageTool e a EPUBCheck | 0.6 |
| EPUBCheck | BSD-3-Clause: **da verificare** | https://github.com/w3c/epubcheck | Validazione degli EPUB | 0.6 |

## Materiale di Pecia

| Cosa | Licenza | Note |
| --- | --- | --- |
| Logo ¶ (`risorse/logo`) | © Gabriele Porcu, tutti i diritti riservati: **non** è sotto GPL-3.0 | Identità visiva personale; condizioni d'uso in `risorse/logo/LEGGIMI.md` |
| Manoscritto e copertina d'esempio (`esempi/`) | GPL-3.0 | Testi, nomi e immagini inventati. La copertina usa i font standard del PDF (Times e Helvetica), che non sono incorporati nel file |
