#!/bin/zsh
# Prova automatica degli strumenti di testo sul manoscritto di esempio.
# Uso:  prove/prova_testo.sh      Le uscite vanno in prove/uscite/ (fuori da git).
cd "$(dirname "$0")/.." || exit 1
U="prove/uscite"; rm -rf "$U"; mkdir -p "$U"
cp esempi/manoscritto_esempio.docx "$U/"
ok=1
controlla() { if [ -e "$1" ]; then echo "  ok  $2"; else echo "  MANCA  $2"; ok=0; fi }
echo "Pulisci"
uv run strumenti/pulisci.py "$U/manoscritto_esempio.docx" --scelte "profilo=Italiano	convenzione=leggero" >/dev/null 2>&1
controlla "$U/manoscritto_esempio – Pulisci/manoscritto_esempio_pulito.docx" "docx pulito"
controlla "$U/manoscritto_esempio – Pulisci/manoscritto_esempio_rapporto.txt" "rapporto"
echo "Conta parole"
uv run strumenti/conta_parole.py "$U/manoscritto_esempio.docx" --scelte "profilo=Italiano	convenzione=leggero" >/dev/null 2>&1
controlla "$U/manoscritto_esempio_preventivo.txt" "preventivo"
[ $ok = 1 ] && echo "Tutto bene." || { echo "Qualcosa non va."; exit 1; }
