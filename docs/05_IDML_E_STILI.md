# Pulisci → IDML e libreria di stili

*Ultimo aggiornamento: 29 novembre 2026 · tappa 0.5*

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
