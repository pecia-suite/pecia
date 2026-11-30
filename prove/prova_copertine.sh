#!/bin/zsh
# Prova di Crea copertina: ogni famiglia e variante con ogni stampatore, e un provino PDF da guardare.
# Uso:  prove/prova_copertine.sh
cd "$(dirname "$0")/.." || exit 1
PY="app/python/incluso/bin/python3.13"
[ -x "$PY" ] || { echo "Manca il Python incluso: lancia prima app/python/prepara.sh"; exit 1; }
"$PY" -B -E -s -X utf8 prove/prova_copertine.py
