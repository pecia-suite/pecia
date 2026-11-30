# Passaggio a Claude Code

*Come partire con la tappa 0 e la 0.1.*

## Cosa preparare sul Mac (una volta)

1. **Claude Code** installato e collegato al tuo account Claude.
2. **Strumenti di sviluppo**: Claude Code può installarli per te nella prima sessione (strumenti da riga di comando di Xcode, Rust con rustup, Node, uv). Diglielo esplicitamente e approva i comandi uno alla volta.
3. **Account GitHub** (se non l'hai già).
4. Una cartella vuota per il progetto, per esempio `~/Progetti/pecia`.

## Cosa dargli

- Questa cartella di documenti → dentro il repository in `docs/` (tranne `CLAUDE.md`, che va nella radice, e `STATO.md`, anche lui nella radice).
- **Pulisci 5.7**: la cartella `Pulisci` (dallo zip `Pulisci_v5.7.zip` in Download). Va copiata in una cartella di lavoro fuori dal repository: sarà Claude Code a portarne dentro gli script ripuliti, senza profili e dati personali.
- **Nessun file di clienti**: le cartelle con i libri veri restano fuori.

## Il primo messaggio da incollare in Claude Code

```
Leggi CLAUDE.md, STATO.md e tutti i file in docs/. Poi:
1. Riassumimi in 5 righe cosa hai capito del progetto e della tappa 0.
2. Fai la tappa 0 della roadmap, un punto alla volta:
   - inizializza il repository git con .gitignore (escludi cartelle di prova e file di clienti),
     LICENSE GPL-3, README provvisorio in italiano e inglese, CREDITI.md;
   - crea la struttura di cartelle di docs/03_ARCHITETTURA.md;
   - porta gli script di Pulisci da <percorso della cartella Pulisci> in /strumenti,
     togliendo profili personali, percorsi assoluti e riferimenti a clienti
     (elencami cosa togli prima di farlo);
   - crea in /esempi un manoscritto .docx e una copertina PDF inventati per le prove.
3. Aggiorna STATO.md e dimmi cosa devo controllare io.
Non pubblicare niente su GitHub senza chiedermelo.
L'organizzazione GitHub è pecia-suite (fino al 30/11/2026 si chiamava pecia-project).
```

Il nome dell'app è **Pecia** (vedi docs/01_VISIONE.md). Su GitHub l'account «pecia» e l'organizzazione `pecia-app` sono occupati (quest'ultima dall'app spagnola Pecia.app): si usa l'organizzazione **`pecia-project`**, con nome visualizzato «Pecia». Il dominio pecia.app è già usato dalla stessa app spagnola: si sceglie tra pecia.dev e getpecia.org.

## Modelli ed effort consigliati

In Claude Code si cambia modello con `/model` e l'effort con il selettore dell'effort. Regola semplice: Sonnet per il lavoro di tutti i giorni, Opus per le parti difficili, Haiku per le cose meccaniche.

| Lavoro | Modello | Effort |
| --- | --- | --- |
| Inizio di ogni tappa: piano e struttura | Opus 5.5 | alto |
| Lavoro quotidiano: interfaccia, collegamento degli script, prove, correzioni | Sonnet 5.5 | medio |
| Scrittore IDML, libreria di stili, motore delle anteprime, bug ostinati | Opus 5.5 | alto |
| Revisione prima di ogni release (`/code-review`) | Opus 5.5 | alto |
| Cose meccaniche: rinominare, tradurre il README, aggiornare CREDITI | Haiku 5.5 | basso |

Combinazione comoda: Sonnet 5.5 come modello principale con Opus come «advisor», a cui Sonnet chiede consiglio solo sulle decisioni difficili. Consuma meno dei limiti che usare Opus sempre.

Fable non serve per questo progetto: è il modello più potente, per i lavori più duri e lunghi, e consuma molto di più.

## Ritmo consigliato

- Una sessione = un pezzo provabile + STATO.md aggiornato.
- Quando la sessione si ferma per i limiti, alla ripresa basta: «Leggi STATO.md e continua dal prossimo passo».
- A fine tappa: prova tu sul tuo Mac, poi si chiude la tappa in STATO.md e in docs/02_ROADMAP.md.
