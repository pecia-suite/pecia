# Pecia · Visione e principi

*Ultimo aggiornamento: 29 novembre 2026*

## In una frase

Un compagno gratuito e open source per chi lavora con i libri — autori, editori, grafici e impaginatori — che porta in un'unica app leggera gli strumenti che oggi mancano o costano: pulizia del manoscritto, controlli prima della stampa, copertine, mockup realistici, ebook, immagini pronte e un documento IDML già impostato da rifinire.

## Il nome

Nelle università del Duecento la *pecia* era il sistema con cui si producevano i libri: un testo modello controllato (l'*exemplar*) veniva diviso in fascicoli, le *peciae*, che i copisti noleggiavano a turno e copiavano in parallelo. Era un modo per standardizzare, velocizzare e ridurre gli errori nella produzione dei libri: è quello che fa quest'app.

Pronuncia: in italiano «pècia»; in inglese va bene «PE-sha». Il segno di paragrafo ¶ accompagna il nome nel logo.

## Perché esiste

- Chi impagina passa ore su lavori ripetitivi: ripulire manoscritti, cercare mockup gratuiti che non sono mai come servono, rifare a mano gabarit e controlli.
- Gli strumenti professionali che fanno queste cose sono a pagamento, sparsi o richiedono competenze tecniche (Blender, terminale, script).
- Gli script personali «Pulisci» (13 strumenti, versione 5.7, novembre 2026) hanno dimostrato che si può automatizzare molto con risultati di qualità. Il progetto li rende usabili da chiunque.

L'obiettivo principale è aiutare quante più persone possibile, non il prestigio. La misura del successo: un collega che apre l'app e resta a bocca aperta, senza aver chiesto aiuto a nessuno.

## Per chi

| Profilo | Cosa cerca | Strumenti in primo piano |
| --- | --- | --- |
| Autore (anche indipendente, KDP) | Preparare il libro senza impazzire, sapere cosa dare all'editore, non farsi rifiutare il file | Scheda per l'editore, Conta parole, Prepara immagini, Calcolatore di stampa e royalty, Requisiti KDP e IngramSpark, Pagine iniziali e finali, Copertina 3D |
| Editore | Manoscritti puliti, controlli, confronti tra versioni | Pulisci, Confronta documenti, Elenco correzioni, Controlla PDF, Indice dei nomi |
| Grafico / impaginatore | Partire da un documento già impostato, presentare bene il lavoro | Pulisci → IDML, Libreria di stili, Gabarit, Crea copertina, Mockup 2D e 3D, Esporta per social |
| Tutto | Tutti gli strumenti | — |

Al primo avvio l'app chiede il profilo e mostra solo gli strumenti utili; si cambia in qualsiasi momento.

## Principi

1. **Deve riuscirci da solo chi usa Photoshop benissimo ma si blocca davanti a un terminale.** Niente browser da aprire, niente cartelle da creare a mano, nessun messaggio tecnico. Ogni errore spiegato in italiano semplice con cosa fare.
2. **Prima versione piccola e solida.** Meglio pochi strumenti che funzionano sempre che tanti a metà. Il resto arriva in release successive, se c'è chi lo usa.
3. **Uscite pronte all'uso.** Ogni strumento consegna file finiti (DOCX, IDML, PDF, JPG alla misura giusta, EPUB), non semilavorati.
4. **Tutto in locale.** I manoscritti non lasciano il computer. La rete serve solo a scaricare i componenti (Blender, LanguageTool), i materiali e i font liberi che l'utente cerca. Nessun font incluso: si usano quelli già presenti sul computer.
5. **Leggero e scattante.** L'app si apre in un attimo e risponde subito; i pezzi grossi (Blender, LanguageTool) si scaricano solo quando servono, con un clic, dentro l'app. L'obiettivo è che giri anche su un portatile vecchio con Linux avviato da una chiavetta (con poca memoria e senza scheda grafica), almeno per gli strumenti di testo, stampa, copertina ed ebook; i mockup 3D possono restare per i computer più forti. Senza i componenti facoltativi (LanguageTool e Blender, qualche GB in tutto, più i materiali di Poly Haven) Pecia deve essere completa e a prova di bomba: i componenti la potenziano, non la completano. Peso dell'app di base: massimo 100 MB, ideale sotto i 50 (oggi circa 165 MB in prova: si riduce alla tappa 0.3).
6. **Complementare, non concorrente.** Non rifacciamo InDesign, Affinity o Photoshop: prepariamo il lavoro prima e lo controlliamo dopo.
7. **Fatto con l'IA, e lo si dice.** Il README spiega come è nato e cosa aspettarsi dalla manutenzione: progetto volontario, mantenuto quando si può.
8. **Professionale e universale.** Gli strumenti si comportano in modo neutro e standard, adatto a qualsiasi editore, genere e stile: niente gusti personali, abitudini di un cliente o nomi di stile presi da un template reale. Il carattere di Pecia sta nel logo e nella cura dell'interfaccia.
9. **Struttura da programma professionale.** Leggero non vuol dire giocattolo: Pecia deve sembrare un cugino di Photoshop, Affinity, Premiere o DaVinci per serietà e struttura, non un simpatico strumento di passaggio. Quindi: documenti di progetto (`.pecia`) con File › Nuovo, Apri, Salva, Salva con nome e le scorciatoie standard del sistema; il lavoro non si perde mai (salvataggio automatico, versioni precedenti); menu, scorciatoie e preferenze dove un professionista se li aspetta.

## Cosa NON è (non-obiettivi)

- Un programma di impaginazione o di ritocco immagini (niente livelli, metodi di fusione, tracciati, rimozione sfondo).
- Un motore 3D: Blender resta il motore, invisibile.
- Un servizio online: nessun account, nessun dato inviato.
- Un correttore basato su IA generativa: regole, dizionari e LanguageTool, tutto verificabile.

## Lingue

- Interfaccia: italiano e inglese dalla 1.0.
- Correzione del testo: italiano e inglese curati a mano (regole editoriali di Pulisci); le altre lingue tramite LanguageTool e dizionari Hunspell importabili dagli utenti.
