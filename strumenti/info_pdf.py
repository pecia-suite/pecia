#!/usr/bin/env python3
"""Pagine e misure di uno o più PDF, per riconoscere il ruolo di un file nella libreria di Pecia.

Uso:  info_pdf.py FILE.pdf [FILE.pdf ...]
Stampa un elenco JSON, uno per file e nello stesso ordine:
  {"pagine": 240, "larghezza_mm": 140.0, "altezza_mm": 210.0}   (misure della prima pagina)
  {"errore": "illeggibile"}                                       se il file non si apre
Non scrive nessun file e non tocca gli originali.
"""
import sys, json

PT_MM = 25.4 / 72


def info(p):
    import pypdfium2 as pdfium
    try:
        pdf = pdfium.PdfDocument(p)
    except Exception:
        return {"errore": "illeggibile"}
    try:
        n = len(pdf)
        if n < 1:
            return {"errore": "vuoto"}
        w, h = pdf[0].get_size()
        return {"pagine": n, "larghezza_mm": round(w * PT_MM, 1), "altezza_mm": round(h * PT_MM, 1)}
    except Exception:
        return {"errore": "illeggibile"}
    finally:
        pdf.close()


if __name__ == "__main__":
    print(json.dumps([info(p) for p in sys.argv[1:]]))
