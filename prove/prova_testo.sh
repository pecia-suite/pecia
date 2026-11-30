#!/bin/zsh
# Prova automatica degli strumenti di testo e di stampa sui file d'esempio.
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
echo "Confronta documenti"
"${P[@]}" strumenti/confronta.py "$U/manoscritto_esempio.docx" "$U/manoscritto_esempio – Pulisci/manoscritto_esempio_pulito.docx" >/dev/null 2>&1
controlla "$U/manoscritto_esempio__manoscritto_esempio_pulito_differenze.txt" "differenze"
echo "Controlla PDF"
cp esempi/libro_esempio.pdf "$U/"
"${P[@]}" strumenti/controlla_pdf.py "$U/libro_esempio.pdf" "$U/manoscritto_esempio.docx" >/dev/null 2>&1
controlla "$U/libro_esempio_controllo.txt" "controllo del libro con il testo di partenza"
echo "Gabarit copertina (senza immagine, solo il calcolo)"
R="$PWD"; ( cd "$U" && "$R/$PY" -B -E -s -X utf8 "$R/strumenti/gabarit.py" --scelte "stampa=kdp	formato=6x9	pagine=240" >/dev/null 2>&1 )
controlla "$U/copertina_gabarit.pdf" "gabarit"
controlla "$U/copertina_misure.txt" "misure"
echo "Crea ebook"
"${P[@]}" strumenti/ebook.py "$U/libro_esempio.pdf" --copertina none --scelte "lingua=it" >/dev/null 2>&1
controlla "$U/libro_esempio.epub" "epub"
controlla "$U/libro_esempio_ebook.txt" "rapporto dell'ebook"
echo "Prepara immagini"
"${P[@]}" strumenti/prepara_immagini.py "$U/manoscritto_esempio.docx" --scelte "colore=grigio" >/dev/null 2>&1
controlla "$U/manoscritto_esempio – immagini stampa/immagini_rapporto.txt" "rapporto delle immagini"
controlla "$U/manoscritto_esempio – immagini stampa/didascalie.txt" "didascalie nell'ordine del testo"
grep -q "Il faro di Punta Sbarra" "$U/manoscritto_esempio – immagini stampa/didascalie.txt" && echo "  ok  didascalia della prima immagine" || { echo "  NO  didascalia della prima immagine"; exit 1; }
"${P[@]}" strumenti/prepara_immagini.py "$U/manoscritto_esempio.docx" --scelte "colore=cmyk_patinata	formato=jpg" >/dev/null 2>&1
"${P[@]}" -c "import sys,io; from PIL import Image,ImageCms; im=Image.open(sys.argv[1]); sys.exit(not (im.mode=='CMYK' and 'ISO Coated' in ImageCms.getProfileDescription(ImageCms.ImageCmsProfile(io.BytesIO(im.info['icc_profile'])))))" "$U/manoscritto_esempio – immagini stampa/IMG_01.jpg" && echo "  ok  CMYK con il profilo ISO Coated v2 dentro" || { echo "  NO  CMYK con il profilo"; exit 1; }
"${P[@]}" strumenti/prepara_immagini.py "$U/manoscritto_esempio.docx" --scelte "uscita=web	lato=1200" >/dev/null 2>&1
controlla "$U/manoscritto_esempio – immagini web/IMG_01.webp" "immagini per il web (WebP)"
echo "Crea copertina (dal PDF interno, senza immagini)"
R="$PWD"; ( cd "$U" && "$R/$PY" -B -E -s -X utf8 "$R/strumenti/copertina.py" "$R/$U/libro_esempio.pdf" --scelte "stampa=kdp	formato=dal-pdf	pagine=160	titolo=Prova" >/dev/null 2>&1 )
controlla "$U/libro_esempio_copertina.idml" "copertina IDML"
controlla "$U/libro_esempio_copertina_anteprima.pdf" "anteprima della copertina"
[ -n "$("${P[@]}" strumenti/caratteri.py | grep -o '"Regular"' | head -1)" ] && echo "  ok  elenco dei caratteri" || { echo "  MANCA  elenco dei caratteri"; ok=0; }
echo "Anteprima"
[ -n "$("${P[@]}" strumenti/anteprima.py "$U/libro_esempio.pdf" 200 | grep -o 'data:image/jpeg')" ] && echo "  ok  anteprima del PDF" || { echo "  MANCA  anteprima del PDF"; ok=0; }
echo "(Elenco correzioni e Indice dei nomi: provati con PDF di prova dalle prove in Rust, prove/prova_tutto.sh)"
[ $ok = 1 ] && echo "Tutto bene." || { echo "Qualcosa non va."; exit 1; }
