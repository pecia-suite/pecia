# strumenti/condivisi

Codice comune agli strumenti. Gli script si trovano in `/strumenti` (che è nel loro percorso di ricerca),
quindi si importa così: `from condivisi import avanzamento`.

- `avanzamento.py` — `avanzamento.passo(fatto, totale, testo)`: dice a Pecia a che punto è lo script (la barra
  nell'interfaccia). Protocollo in `docs/10_PROPOSTA_STRUTTURA.md`.
- `uscite.py` — `cartella_di(sorgente)`: la cartella in cui creare le uscite; con un progetto salvato è la sua
  cartella «… – Uscite» (variabile `PECIA_USCITE`), altrimenti quella del file. Protocollo nello stesso documento.

Il resto (lettura docx/pdf, rapporti, stili) arriva qui man mano che gli script si dividono. Vedi docs/07_DECISIONI.md.
