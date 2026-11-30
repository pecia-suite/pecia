#!/bin/zsh
# Prova del selettore colore: tabelle dei profili e conti dell'interfaccia contro LittleCMS.
# Uso:  prove/prova_colore.sh   (serve Node, quello usato per costruire l'interfaccia)
cd "$(dirname "$0")/.." || exit 1
PY="app/python/incluso/bin/python3.13"
[ -x "$PY" ] || { echo "Manca il Python incluso: lancia prima app/python/prepara.sh"; exit 1; }
"$PY" -B -E -s -X utf8 -W ignore prove/prova_colore.py
