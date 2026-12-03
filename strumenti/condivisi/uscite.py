"""Dove uno strumento mette le sue uscite.

Di solito accanto al file di partenza. Con un progetto salvato Pecia indica invece la cartella delle uscite del
progetto («Libro – Uscite») nella variabile d'ambiente PECIA_USCITE: lo strumento crea lì la sua cartella
(«romanzo – Pulisci»), con lo stesso nome e lo stesso contenuto di sempre. Protocollo in
docs/10_PROPOSTA_STRUTTURA.md.
"""
import os


def cartella_di(sorgente):
    """La cartella in cui creare le uscite di `sorgente` (un file o una cartella)."""
    u = str(os.environ.get('PECIA_USCITE', '') or '').strip()
    if u:
        os.makedirs(u, exist_ok=True)
        return os.path.abspath(u)
    return os.path.dirname(os.path.abspath(str(sorgente)).rstrip('/'))
