#!/bin/zsh
# Prova di Pecia.app come la vedrebbe un Mac che non ha mai visto gli script:
# copia l'app in una cartella a parte e fa girare gli strumenti con una cartella personale vuota,
# senza Terminale, senza uv, senza il repository. Controlla anche che l'app non si modifichi.
# Uso:  prove/prova_pacchetto.sh   (prima: npm run tauri build -- --debug --bundles app, in app/)
cd "$(dirname "$0")/.." || exit 1
APP="app/src-tauri/target/debug/bundle/macos/Pecia.app"
[ -d "$APP" ] || { echo "Manca Pecia.app: costruiscila prima (vedi app/LEGGIMI.md)"; exit 1; }
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
mkdir -p "$T/casa" "$T/lavoro"
cp -R "$APP" "$T/"; cp esempi/manoscritto_esempio.docx "$T/lavoro/"
R="$T/Pecia.app/Contents/Resources"
P=(env -i HOME="$T/casa" PATH=/usr/bin:/bin "$R/python/bin/python3.13" -B -E -s -X utf8)
ok=1
controlla() { if eval "$1"; then echo "  ok  $2"; else echo "  NO  $2"; ok=0; fi }
controlla 'codesign --verify --deep --strict "$T/Pecia.app" 2>/dev/null' "firma del pacchetto"
controlla '"${P[@]}" "$R/strumenti/pulisci.py" --spec | grep -q "\"bottone\""' "opzioni di Pulisci dal pacchetto"
controlla '"${P[@]}" "$R/strumenti/pulisci.py" "$T/lavoro/manoscritto_esempio.docx" --scelte "profilo=Italiano	convenzione=leggero" >/dev/null 2>&1 && [ -f "$T/lavoro/manoscritto_esempio – Pulisci/manoscritto_esempio_pulito.docx" ]' "Pulisci dal pacchetto"
controlla '"${P[@]}" "$R/strumenti/conta_parole.py" "$T/lavoro/manoscritto_esempio.docx" >/dev/null 2>&1 && [ -f "$T/lavoro/manoscritto_esempio_preventivo.txt" ]' "Conta parole dal pacchetto"
cp esempi/libro_esempio.pdf "$T/lavoro/"
controlla '"${P[@]}" "$R/strumenti/controlla_pdf.py" "$T/lavoro/libro_esempio.pdf" >/dev/null 2>&1 && [ -f "$T/lavoro/libro_esempio_controllo.txt" ]' "Controlla PDF dal pacchetto"
controlla '( cd "$T/lavoro" && "${P[@]}" "$R/strumenti/gabarit.py" --scelte "stampa=kdp	formato=6x9	pagine=240" >/dev/null 2>&1 ) && [ -f "$T/lavoro/copertina_gabarit.pdf" ]' "Gabarit dal pacchetto"
controlla '"${P[@]}" "$R/strumenti/ebook.py" "$T/lavoro/libro_esempio.pdf" --copertina none --scelte "lingua=it" >/dev/null 2>&1 && [ -f "$T/lavoro/libro_esempio.epub" ]' "Crea ebook dal pacchetto"
controlla '"${P[@]}" "$R/strumenti/prepara_immagini.py" "$T/lavoro/manoscritto_esempio.docx" --scelte "colore=grigio" >/dev/null 2>&1 && [ -f "$T/lavoro/manoscritto_esempio – immagini stampa/immagini_rapporto.txt" ]' "Prepara immagini dal pacchetto"
controlla '( cd "$T/lavoro" && "${P[@]}" "$R/strumenti/copertina.py" "$T/lavoro/libro_esempio.pdf" --scelte "stampa=kdp	formato=dal-pdf	pagine=160" >/dev/null 2>&1 ) && [ -f "$T/lavoro/libro_esempio_copertina_anteprima.pdf" ]' "Crea copertina dal pacchetto"
controlla '"${P[@]}" "$R/strumenti/palette.py" "$T/lavoro/libro_esempio_copertina_anteprima.pdf" >/dev/null 2>&1 && [ -f "$T/lavoro/libro_esempio_copertina_anteprima_palette_cmyk.ase" ]' "Palette dalla copertina dal pacchetto"
controlla '"${P[@]}" "$R/strumenti/miniatura.py" "$T/lavoro/libro_esempio_copertina_anteprima.pdf" >/dev/null 2>&1 && [ -f "$T/lavoro/libro_esempio – Miniatura/libro_esempio_vetrina.png" ]' "Miniatura in negozio dal pacchetto"
controlla '"${P[@]}" "$R/strumenti/esporta_social.py" "$T/lavoro/libro_esempio_copertina_anteprima.pdf" >/dev/null 2>&1 && [ -f "$T/lavoro/libro_esempio – Social/libro_esempio_storia_1080x1920.jpg" ]' "Esporta per social dal pacchetto"
controlla '"${P[@]}" "$R/strumenti/mockup.py" "$T/lavoro/libro_esempio.pdf" --scelte "doppie=1	formato=quadrato" >/dev/null 2>&1 && [ -f "$T/lavoro/libro_esempio_mockup_1_quadrato.png" ]' "Mockup 2D dal pacchetto"
controlla '"${P[@]}" "$R/strumenti/colore_lut.py" usomano | grep -q FOGRA47' "Tabelle del selettore colore dal pacchetto"
controlla '"${P[@]}" "$R/strumenti/anteprima.py" "$T/lavoro/libro_esempio.pdf" 200 | grep -q "data:image/jpeg"' "Anteprima dal pacchetto"
controlla 'echo "{\"script\": \"$R/strumenti/copertina.py\", \"argomenti\": [\"--verifica\"]}" | "${P[@]}" "$R/strumenti/motore.py" | grep -q "\"codice\": 0, \"uscita\": \"Crea copertina"' "Motore sempre acceso dal pacchetto"
controlla 'codesign --verify --deep --strict "$T/Pecia.app" 2>/dev/null' "l'app non si è modificata usandola"
# l'unica cosa ammessa è la cache dell'elenco dei caratteri, nel posto standard del Mac per le cache
controlla '[ -z "$(cd "$T/casa" && find . -type f ! -path "./Library/Caches/Pecia/*" ! -path "./.cache/pecia_caratteri.json" ! -path "./.cache/pecia/*")" ]' "nessun file nella cartella personale (solo la cache dei caratteri)"
# peso dell'app di base: massimo 100 MB, ideale sotto i 50 (docs/03_ARCHITETTURA.md, «Peso dell'app»).
# Dalla tappa 0.3 è una regola, misurata sulla versione definitiva (release): quella di prova (debug) porta
# con sé i simboli per il debug del programma e pesa di più.
DEF="app/src-tauri/target/release/bundle/macos/Pecia.app"
if [ -d "$DEF" ]; then
  MB=$(( $(du -sk "$DEF" | cut -f1) / 1024 ))
  if [ $MB -le 50 ]; then echo "  ok  peso della versione definitiva: $MB MB (sotto i 50)"
  elif [ $MB -le 100 ]; then echo "  ok  peso della versione definitiva: $MB MB (sotto i 100; ideale 50)"
  else echo "  NO  peso della versione definitiva: $MB MB, oltre il massimo di 100 MB"; ok=0; fi
else
  echo "  avviso  peso non misurato: costruisci la versione definitiva (npm run tauri build -- --bundles app)"
fi
[ $ok = 1 ] && echo "Il pacchetto funziona da solo." || { echo "Il pacchetto ha un problema."; exit 1; }
