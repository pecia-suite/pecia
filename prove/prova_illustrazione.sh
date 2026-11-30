#!/bin/zsh
# Prova della famiglia Illustrazione di Crea copertina: 4 varianti con 5 tipi di immagine, e un provino PDF.
# Uso:  prove/prova_illustrazione.sh
cd "$(dirname "$0")/.." || exit 1
PY="app/python/incluso/bin/python3.13"
[ -x "$PY" ] || { echo "Manca il Python incluso: lancia prima app/python/prepara.sh"; exit 1; }
"$PY" -B -E -s -X utf8 prove/prova_illustrazione.py
