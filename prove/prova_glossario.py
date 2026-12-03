"""Controlla che i testi dell'interfaccia non usino i termini scartati dal glossario (docs/12_GLOSSARIO.md).
Uso:  python3 prove/prova_glossario.py"""
import re
import sys
from pathlib import Path

TESTI = Path(__file__).resolve().parent.parent / "app/src/lib/testi.ts"

# Termini scartati e confermati: non devono comparire nei testi (solo dentro le virgolette).
SCARTATI = [
    r"\bTogli\b", r"\bIn lavorazione\b", r"per attivare il pulsante",
    r"\bWorking…", r"to enable the button",
    # niente prima persona di Pecia dove basta lo stato (piano interfaccia §1)
    r"\bHo (trovato|copiato|preso)\b", r"\briprendo\b", r"\bI (found|copied|took|will)\b",
]

testo = TESTI.read_text(encoding="utf-8")
valori = re.findall(r"'((?:[^'\\]|\\.)*)'", testo)
errori = [(p, v) for v in valori for p in SCARTATI if re.search(p, v)]
for p, v in errori:
    print(f"  termine scartato «{p}» in: {v}")
if errori:
    sys.exit(1)
print(f"  {len(valori)} testi controllati: nessun termine scartato")
