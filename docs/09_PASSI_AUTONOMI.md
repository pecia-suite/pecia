# Passi da fare in autonomia (tappa 0.3, passi 6–8)

*Scritto il 02/12/2026 perché la sessione possa andare avanti mentre il curatore è fuori. Ogni sottopasso è piccolo, si prova da solo e finisce con un commit. Se il file e `STATO.md` dicono cose diverse, vale `STATO.md`.*

## Regole per questa sessione
- Niente domande al curatore: le scelte tecniche con un'opzione standard le fai tu e le scrivi in `docs/07_DECISIONI.md`. Se una scelta è di gusto, prendi la più neutra e segnalala in `STATO.md` come «da confermare».
- Dopo **ogni** sottopasso: `prove/prova_tutto.sh` deve passare, aggiorna `STATO.md` (cosa è fatto, cosa provare a mano, prossimo), commit e invio a `pecia-suite/pecia` dopo `git status` (nessun dato di clienti: solo `/esempi`).
- Se un sottopasso si blocca (prova che non passa e non capisci perché in un tempo ragionevole): non forzare. Annulla le modifiche di quel sottopasso, scrivi in `STATO.md` cosa hai provato e cosa non va, e passa a un altro sottopasso indipendente.
- Non puoi comandare l'app con mouse e tastiera: dillo in `STATO.md` per ogni cosa che resta da provare a mano.
- Non toccare gli script Python in `strumenti/` (salvo bug) né le sezioni già provate dal curatore.
- Prima di cambiare il formato del progetto, ricorda: i progetti e le sessioni salvati prima devono aprirsi ancora (aggiungi una prova).
- Se finisci i sottopassi, fermati e scrivi in `STATO.md` il modello consigliato per la prossima sessione.

## Passo 6 · Libreria più potente

### 6a · Importare una cartella intera
- Nel nucleo: un comando che, data una cartella, restituisce i file dei tipi ammessi (gli stessi dell'elenco `estensioni` della pagina), anche nelle sottocartelle, in ordine alfabetico. Salta i file nascosti, `Versioni precedenti` e le cartelle di uscita degli strumenti (quelle col nome «… – Pulisci», «… – Social» ecc.), e si ferma a 500 file con un avviso («la cartella è molto grande: ho preso i primi 500»).
- Interfaccia: trascinare una cartella nella libreria la importa (oggi un'estensione non ammessa dà errore: una cartella non è un errore); voce di menu File › «Aggiungi cartella…» (⌥⇧⌘O) e pulsante accanto ad «Aggiungi file…».
- Prova nel nucleo: una cartella inventata con sottocartelle, file nascosti, una cartella di uscita e un tipo non ammesso; contare cosa entra. `esempi/` deve dare i file attesi.

### 6b · Cartelle nella libreria
- Nel progetto i file possono stare in cartelle (come i contenitori di Premiere), indipendenti dalle cartelle del disco. Decisione da scrivere: ogni voce della libreria ha un campo opzionale `cartella` (percorso con `/`, per esempio `Interni/Capitoli`), salvato in progetto e sessione accanto al percorso. L'importazione di una cartella crea in automatico le cartelle della libreria che rispecchiano quelle del disco.
- Interfaccia: elenco ad albero con cartelle che si aprono e si chiudono (si ricorda quali sono aperte solo durante la sessione), «Nuova cartella», rinomina, sposta un file in una cartella (menu a tendina «Sposta in…» su ogni file, niente trascinamento fra cartelle per ora), togli cartella (i file tornano alla radice, non si cancellano).
- Cambiare le cartelle segna il progetto «Modificato». Compatibilità: progetti e sessioni di prima (senza `cartella`) si aprono con tutto alla radice; aggiungi una prova.

### 6c · Sempre disponibili e del progetto
- Due sezioni nella libreria: **Sempre disponibili** (fissati per tutti i progetti, per esempio un profilo colore o il logo dell'editore) e **Del progetto**. Un pulsante a forma di puntina su ogni file li sposta dall'una all'altra.
- I fissati stanno nelle impostazioni (`fissati` in `impostazioni.json`, solo percorsi; i file spariti si tolgono con un avviso come per la libreria) e **non** nel file di progetto: non fanno parte del progetto e non lo segnano «Modificato».
- Prova nel nucleo: salva e rileggi i fissati, file spariti tolti, impostazioni di prima ancora leggibili.

## Passo 7 · «Raccogli i file»
- File › «Raccogli i file…»: scegli una cartella di destinazione; Pecia crea lì una cartella nuova «<nome progetto> – raccolta» (mai su una esistente), copia dentro tutti i file della libreria del progetto (non i fissati) mantenendo le cartelle della libreria come sottocartelle, e salva dentro un progetto `.pecia` con i percorsi relativi: la cartella si può dare a un collega e si apre così com'è. Non tocca gli originali.
- Se due file hanno lo stesso nome nella stessa cartella: aggiungi un numero. Riporta nel rapporto finale quanti file e quanti MB.
- Richiede un progetto salvato (altrimenti chiede di salvarlo prima, con la domanda di sempre).
- Prova nel nucleo: raccogli un progetto con file dentro e fuori dalla sua cartella, con un doppione di nome; riapri il progetto raccolto con la cartella spostata e controlla che tutto si ritrovi.

## Passo 8 · Prova di chiusura della 0.3
- Prova automatica nel nucleo: il libro d'esempio fa il giro completo — importa `esempi`, crea cartelle, fa un lavoro con uno strumento, salva il progetto, «chiude» (rilegge solo dal file), lo sposta di cartella, lo riapre, controlla che libreria, scelte e risultati siano com'erano, raccoglie i file e riapre la raccolta.
- Pecia.app ricostruita (`npm run tauri build -- --debug --bundles app` in `app/`; prima chiudi l'app aperta con `osascript -e 'quit app "Pecia"'`), prova del pacchetto e del peso (massimo 100 MB).
- `STATO.md`: tappa 0.3 «fatta in automatico, da provare a mano», con l'elenco di prove a mano per il curatore (apri, salva, chiudi, riapri il giorno dopo, raccogli, apri la raccolta su un'altra cartella); il piano della 0.4 (Mockup) resta come in `docs/02_ROADMAP.md`.

## Alla fine
- Aggiorna la tabella delle tappe e il diario di `STATO.md`, indica il modello e l'effort per la prossima sessione (la 0.4 con Blender è lavoro di Opus, effort medio o alto).
