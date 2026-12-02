# Pulisci → IDML e libreria di stili

*Ultimo aggiornamento: 2 dicembre 2026 · tappa 0.5*

## Cos'è l'IDML

Il formato di scambio di InDesign: un archivio ZIP di file XML (documento, spread, storie, stili, risorse). Adobe lo descrive come formato aperto pensato perché altri programmi creino e modifichino documenti InDesign. Non è open source, ma è leggibile e scrivibile da chiunque. InDesign lo apre; Affinity lo importa (non tutto: da verificare).

Ostacolo noto: i PDF della specifica completa non sono più pubblicati da Adobe. Si lavora dal *IDML Cookbook* nell'SDK di InDesign e, soprattutto, da file d'esempio: si salva un IDML vero con la caratteristica che serve, lo si legge e lo si imita.

## Lo scheletro che Pulisci produce

| Elemento | Tappa | Note |
| --- | --- | --- |
| Formato, margini, abbondanza, colonne | 0.5 | Dalla scheda per l'editore o dal profilo |
| Griglia di base (inizio e passo) | 0.5 | Gli stili del testo vi si allineano |
| Stili di paragrafo, carattere e oggetto | 0.5 | Dalla libreria, con «basato su» e stile successivo |
| Pagine mastro con nome | 0.5 | Es. A-Testo, B-Apertura capitolo, C-Pagine iniziali; testatine e numero di pagina automatico già piazzati |
| Sezioni con numerazione diversa | 0.5 | Romani per le pagine iniziali, arabi dal capitolo 1 |
| Testo scorso in cornici concatenate, con gli stili applicati | 0.5 | Pulisci sa già cos'è titolo, citazione, dialogo, didascalia |
| Note a piè di pagina vere | 0.5 | Si rinumerano da sole nel programma |
| Campioni colore | 0.5 | Anche dalla palette della copertina |
| Indice dei nomi | 0.5 | Segnaposti sulle voci (da Indice dei nomi); l'indice vero lo genera InDesign con un clic |
| Sommario | 0.5 | Stile del sommario pronto; lo genera il programma con un clic |
| Immagini piazzate | dopo la 1.0 | Con i segnaposto [IMG nn] già presenti |

Da decidere durante la tappa: quante pagine creare. All'apertura InDesign non aggiunge pagine da solo: si stima il numero (Pulisci stima già le pagine) e si lascia un margine, oppure si usa una cornice primaria sulla mastro.

## Primo test da fare

Prima di costruire tutto: un IDML minimo per ogni elemento della tabella, aperto in Affinity e in InDesign. Si scrive in questo file cosa arriva intatto, cosa arriva diverso, cosa si perde. Affinity è il programma che usa l'autore del progetto: è il banco di prova principale.

## Libreria di stili

- **Nomi di stile neutri**: quelli dei profili di oggi («Corpo (no indent)», «Dediche o Ringraziamenti», «Firma in calce (ruolo, data, fonte)»…) vengono dal template di un editore. Alla 0.5 i set predefiniti usano nomi standard e chiari, in italiano e in inglese, e chi ha un proprio template li rinomina o li importa.
- **Set riutilizzabili** (es. «Narrativa 14×21», «Saggistica con note», «Dizionario a voci»), salvati come file di testo leggibili (TOML o JSON), condivisibili e importabili. Si scelgono prima di Pulisci e finiscono nell'IDML (e nel DOCX).
- **Importazione da un IDML esistente**: chi ha un modello in InDesign ne prende gli stili.
- **Creazione automatica**: Pulisci riconosce gli elementi presenti (titoli su più livelli, citazioni, note, dialoghi, didascalie, firme in calce, voci di dizionario) e crea uno stile per ciascuno. I valori partono da regole tipografiche, non da tentativi: interlinea dal passo della griglia, corpi da una scala, margini dal formato. Buon punto di partenza, non progetto finito.
- **Impostazioni**: il modello interno è quello dell'IDML (il più completo). L'interfaccia mostra con controlli veri le impostazioni comuni a InDesign e Affinity, divise in gruppi come nei loro pannelli — Carattere, Rientri e spaziature, Sillabazione, Giustificazione, Capolettera, Elenchi, Mantieni insieme, Griglia di base — e tutto il resto in un elenco testuale modificabile riga per riga. Ciò che Affinity non conosce viene ignorato all'importazione.
- **Anteprima dal vivo** accanto a ogni stile, con un paragrafo vero del manoscritto o un testo italiano (il lorem ipsum non mostra la sillabazione italiana). Fedele ma non identica al pixel: ogni programma giustifica a modo suo.

## Editor di stili: cosa passa nell'IDML e cosa no

*Scritto il 02/12/2026 per il piano dell'editor di stili (STATO.md). La colonna Affinity è **un'attesa, non una prova**: si basa su documentazione ed esperienza e va confermata con il passo 0 del piano (un IDML di prova aperto da te in Affinity, e in InDesign se qualcuno può). Dopo la prova questa tabella diventa quella vera.*

Regola di fondo: il modello interno degli stili usa **gli stessi nomi e le stesse unità delle proprietà IDML** (per esempio `PointSize`, `Leading`, `FirstLineIndent`, `HyphenateWordsLongerThan`, `DropCapLines`, `RuleAbove`). Così tutto quello che si imposta nell'editor si scrive nell'IDML senza traduzioni: **in InDesign arriva tutto**, perché l'IDML è il suo formato. Il rischio vero è Affinity, e in parte l'anteprima dell'app.

Legenda Affinity: ✅ arriva · ◐ arriva in parte o con differenze · ✗ si perde · ? da verificare.
Legenda anteprima: ✅ si vede subito nell'app · ◐ si vede in modo approssimato · — non si vede (si legge solo nel pannello).

| Gruppo (come in InDesign) | Impostazioni | InDesign | Affinity (atteso) | Anteprima nell'app |
| --- | --- | --- | --- | --- |
| Generali | nome, gruppo, «basato su», stile successivo, scorciatoia | ✅ | ✅ nome, basato su, successivo; ? gruppi (cartelle di stili); ✗ scorciatoia | ✅ |
| Stile di base | [Paragrafo di base] / [Basic Paragraph]: la radice di tutti gli stili | ✅ | ? arriva come stile normale (in Affinity la radice è «Base»): da verificare se la propagazione resta | ✅ |
| Formati carattere di base | carattere, stile, corpo, interlinea, crenatura (metrica/ottica), spaziatura (tracking), maiuscolo/maiuscoletto, posizione (apice, pedice) | ✅ | ✅ (crenatura ottica ◐) | ✅ (crenatura ottica ◐) |
| Formati carattere avanzati | scala orizzontale e verticale, spostamento della linea di base, inclinazione, lingua | ✅ | ✅ scala e spostamento; ◐ lingua (dizionari diversi) | ✅ |
| Rientri e spaziature | allineamento (anche «giustificato, ultima riga…»), rientro sinistro, destro, prima riga, ultima riga, spazio prima e dopo, allinea alla griglia di base | ✅ | ✅; ◐ griglia di base (va attivata nel documento) | ✅; ◐ griglia (disegnata, non imposta) |
| Tabulazioni | posizioni, allineamento, carattere di riempimento | ✅ | ✅ | ◐ |
| Filetti di paragrafo | filetto sopra e sotto: spessore, colore, tipo, rientri, distanza | ✅ | ◐ (Affinity ha le «decorazioni di paragrafo»: la resa può cambiare) | ✅ |
| Bordi e sfondo di paragrafo | riquadro e ombreggiatura del paragrafo | ✅ | ? | ✅ |
| Opzioni di separazione | mantieni con le righe successive, mantieni unite, righe minime in testa e in coda (vedove e orfane), inizia in (colonna, pagina, pagina dispari) | ✅ | ◐ (mantieni e vedove/orfane sì; «inizia in pagina dispari» ?) | — (si vede solo impaginando) |
| Sillabazione | sì/no, parole di almeno N lettere, dopo le prime N, prima delle ultime N, massimo righe consecutive, zona, parole in maiuscolo, ultima parola | ✅ | ◐ (parametri principali sì; zona e «ultima parola» ?) | ◐ (sillabazione del Mac, con i limiti principali) |
| Giustificazione | spaziatura parole min/ottimale/max, lettere min/ottimale/max, scala glifi min/ottimale/max, interlinea automatica, composizione (paragrafo/riga) | ✅ | ◐ spaziature; ✗ composizione Adobe (Affinity giustifica a modo suo) | ◐ (solo il valore ottimale; la giustificazione la fa il browser) |
| Estendi/dividi colonne | paragrafo su più colonne | ✅ | ✗ | — |
| Capolettera | righe, lettere, stile di carattere della capolettera, allinea al margine | ✅ | ◐ (righe e lettere sì; stile di carattere ?) | ✅ |
| Stili annidati, stili riga annidati, stili GREP | | ✅ | ✗ (Affinity non li ha) | — |
| Elenchi puntati e numerati | tipo, segno o numero, rientri, livello | ✅ | ◐ | ◐ |
| Colore del carattere | campione, tinta, contorno | ✅ | ✅ campione e tinta; ◐ contorno | ✅ |
| Sottolineatura e barrato | spessore, distanza, colore | ✅ | ◐ (opzioni ridotte) | ◐ |
| OpenType | legature standard e discrezionali, alternative contestuali, maiuscoletto da OpenType, tutto maiuscoletto, frazioni, ordinali, numeri (proporzionali/tabellari, maiuscoli/minuscoli), barra a zero, set stilistici, varianti di posizione | ✅ | ◐ (legature, numeri, maiuscoletto e frazioni attesi; set stilistici ?) | ✅ (solo se il carattere ha la funzione) |
| Stili di carattere | tutto il gruppo carattere, con «basato su» | ✅ | ✅ | ✅ |
| Esportazione con tag | tag per EPUB e PDF accessibile | ✅ | ✗ | — |

Cosa ne segue per l'editor:
- Mostra **tutti** i gruppi, con controlli veri per quelli che Affinity tiene; quelli che Affinity perde stanno in fondo al pannello con l'etichetta «solo InDesign» e una riga di aiuto («in Affinity questo si perde»). Non si nasconde nulla a chi usa InDesign.
- Stili annidati e GREP: non nella prima versione dell'editor (Pulisci non ne ha bisogno, Affinity li perde). Se un IDML importato li ha, si **conservano così come sono** e si riscrivono identici, senza modificarli.
- L'anteprima è **fedele ma non identica al pixel**: la giustificazione e la sillabazione le fa il motore del Mac, non quello di InDesign o di Affinity. Il controllo vero è il pulsante «IDML di prova» (una pagina con tutti gli stili da aprire nei due programmi).
- Nel DOCX di Pulisci (per chi lavora in Word o lo importa) arrivano nome, «basato su», successivo, carattere, corpo, interlinea, spaziature, rientri, allineamento, mantieni, filetti come bordi; non arrivano sillabazione per stile, giustificazione fine, capolettera come stile, la maggior parte delle funzioni OpenType.
