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
    # un'operazione esclusa da «Aggiorna tutto» è «Disattivata» (giro UX, punto 15)
    r"\bSpenta\b", r"\bSpegni\b",
    r"\w\(s\)",  # «file(s)»: si scrive la frase giusta per uno e per tanti
]

# Negli script: le fasi dell'avanzamento senza prima persona e nessun nome legato a una persona o a un servizio
# (principio 8 di docs/01_VISIONE.md).
STRUMENTI = TESTI.parents[3] / "strumenti"
FASE_IN_PRIMA = re.compile(r"avanzamento\.passo\([^'\"]*['\"](?:%s)?(Leggo|Scrivo|Riconosco|Preparo|Salvo|Cerco|Disegno|Scelgo|Pulisco|Controllo (?:il|la|l’|lo|le|i|gli))\b")
NOMI_NON_NEUTRI = re.compile(r"Blu di Genova|tec-it|Fiverr|Reedsy")

testo = TESTI.read_text(encoding="utf-8")
valori = re.findall(r"'((?:[^'\\]|\\.)*)'", testo)
errori = [(p, v) for v in valori for p in SCARTATI if re.search(p, v)]
for f in sorted(STRUMENTI.glob("*.py")) + sorted(STRUMENTI.glob("condivisi/*.py")):
    for n, riga in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        if riga.lstrip().startswith("#"):
            continue
        codice = re.split(r"\s#\s", riga)[0]  # i commenti in fondo alla riga non si vedono nell'app
        for rx in (FASE_IN_PRIMA, NOMI_NON_NEUTRI):
            if rx.search(codice):
                errori.append((rx.pattern[:30], f"{f.name}:{n}: {riga.strip()[:100]}"))
for p, v in errori:
    print(f"  termine scartato «{p}» in: {v}")
if errori:
    sys.exit(1)
print(f"  {len(valori)} testi controllati: nessun termine scartato")
