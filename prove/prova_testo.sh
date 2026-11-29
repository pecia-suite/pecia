#!/bin/zsh
# Prova automatica degli strumenti di testo sul manoscritto di esempio.
# Uso:  prove/prova_testo.sh      Le uscite vanno in prove/uscite/ (fuori da git).
cd "$(dirname "$0")/.." || exit 1
U="prove/uscite"; rm -rf "$U"; mkdir -p "$U"
cp esempi/manoscritto_esempio.docx "$U/"
ok=1
# gli strumenti girano con il Python incluso nell'app, come per l'utente
PY="app/python/incluso/bin/python3.13"
[ -x "$PY" ] || { echo "Manca il Python incluso: lancia prima app/python/prepara.sh"; exit 1; }
P=("$PY" -B -E -s -X utf8)
controlla() { if [ -e "$1" ]; then echo "  ok  $2"; else echo "  MANCA  $2"; ok=0; fi }
echo "Pulisci"
"${P[@]}" strumenti/pulisci.py "$U/manoscritto_esempio.docx" --scelte "profilo=Italiano	convenzione=leggero" >/dev/null 2>&1
controlla "$U/manoscritto_esempio – Pulisci/manoscritto_esempio_pulito.docx" "docx pulito"
controlla "$U/manoscritto_esempio – Pulisci/manoscritto_esempio_rapporto.txt" "rapporto"
echo "Conta parole"
"${P[@]}" strumenti/conta_parole.py "$U/manoscritto_esempio.docx" --scelte "profilo=Italiano	convenzione=leggero" >/dev/null 2>&1
controlla "$U/manoscritto_esempio_preventivo.txt" "preventivo"
[ $ok = 1 ] && echo "Tutto bene." || { echo "Qualcosa non va."; exit 1; }
