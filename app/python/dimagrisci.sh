#!/bin/zsh
# Dimagrimento del Python incluso (tappa 0.3, passo 1). Lo lancia prepara.sh alla fine; si può rilanciare
# da solo su app/python/incluso. Ogni taglio è provato da prove/prova_tutto.sh e prove/prova_pacchetto.sh.
# Uso:  app/python/dimagrisci.sh [cartella del Python incluso]
set -e
setopt null_glob
cd "$(dirname "$0")"
DEST="${1:-$PWD/incluso}"
L=$(ls -d "$DEST"/lib/python3.*)
SP="$L/site-packages"
PY=$(ls "$DEST"/bin/python3.*)
prima=$(du -sk "$DEST" | awk '{print $1}')

# 1. parti delle librerie che gli strumenti non usano
#    - pdfminer: le tabelle dei caratteri cinesi, giapponesi e coreani (senza, quei testi si leggono male ma
#      niente si ferma: pdfminer ripiega da solo). Pecia lavora con lingue a caratteri latini
#    - lxml: objectify e la parte per l'HTML (gli strumenti usano solo etree)
#    - Pillow: il formato AVIF
#    - la documentazione in linea e la riga di comando interattiva di Python
rm -rf "$SP"/pdfminer/cmap "$SP"/lxml/objectify.* "$SP"/lxml/html "$SP"/lxml/isoschematron \
       "$SP"/PIL/_avif.* "$SP"/PIL/.dylibs/libavif* "$L"/pydoc_data "$L"/_pyrepl "$L"/ensurepip "$L"/venv
#    - i sorgenti C e Cython lasciati dentro le librerie (servono solo a chi le compila)
find "$DEST" \( -name "*.c" -o -name "*.cpp" -o -name "*.pyx" -o -name "*.pxd" -o -name "*.pxi" \) -delete
#    - ReportLab: i disegni vettoriali (graphics) e i caratteri Type 1: Pecia usa solo la tela, i TrueType e le
#      misure dei 14 caratteri standard, che stanno nel codice
rm -rf "$SP"/reportlab/graphics "$SP"/reportlab/fonts/*.pfb "$SP"/reportlab/fonts/*.afm "$SP"/reportlab/fonts/*.sfd
#    - numpy: il collegamento col Fortran, i polinomi e le trasformate di Fourier (nessuno strumento li usa)
rm -rf "$SP"/numpy/f2py "$SP"/numpy/polynomial "$SP"/numpy/fft

# 2. solo il codice compilato (.pyc) al posto dei sorgenti delle librerie e di Python: i sorgenti restano
#    pubblici alle versioni fissate in librerie.txt (vedi CREDITI.md); gli script di Pecia restano in chiaro
"$PY" -B -m compileall -q -b -j0 "$L" >/dev/null || true
find "$L" -name "*.py" -delete
find "$L" -name __pycache__ -type d -prune -exec rm -rf {} +

# 3. la libreria standard di Python (solo il codice puro) in un archivio compresso, come le distribuzioni
#    «incorporabili»: Python la trova da sé in lib/python313.zip. Restano fuori site-packages e lib-dynload
ZIP="$DEST/lib/$(basename "$L" | sed 's/\.//').zip"
# (si può rilanciare: se la libreria standard è già nell'archivio non si tocca niente)
if [ -n "$(cd "$L" && find . -name "*.pyc" ! -path "./site-packages/*" ! -path "./lib-dynload/*" -print -quit)" ]; then
  ( cd "$L" && rm -f "$ZIP.nuovo" && find . -name "*.pyc" ! -path "./site-packages/*" ! -path "./lib-dynload/*" -print \
      | sort | zip -q -9 "$ZIP.nuovo" -@ && mv "$ZIP.nuovo" "$ZIP" \
      && find . -name "*.pyc" ! -path "./site-packages/*" ! -path "./lib-dynload/*" -delete )
fi
find "$L" -mindepth 1 -type d -empty ! -path "*/site-packages*" -delete

# 4. alcune librerie arrivano «universali» (Apple Silicon e Intel insieme): l’interprete è di un tipo solo,
#    l’altra metà non si userebbe mai
ARCH=$(lipo -archs "$PY")
if [ "$(echo "$ARCH" | wc -w | tr -d ' ')" = 1 ]; then
  for f in $(find "$DEST" -name "*.so" -o -name "*.dylib"); do
    case "$(lipo -archs "$f" 2>/dev/null)" in
      *" "*) lipo "$f" -thin "$ARCH" -output "$f.sottile" && mv "$f.sottile" "$f" ;;
    esac
  done
fi

# 5. niente simboli di debug nei programmi e nelle librerie compilate, poi di nuovo la firma (su Apple
#    Silicon un file senza firma valida non si apre)
for f in "$DEST"/bin/python3.* $(find "$DEST" -name "*.so" -o -name "*.dylib"); do
  strip -x "$f" 2>/dev/null || true
  codesign -f -s - "$f" 2>/dev/null || true
done

"$PY" -B -c "import lxml.etree, PIL.Image, pdfplumber, pypdf, pypdfium2, reportlab, numpy, fontTools.varLib.instancer, json, zipfile, email" \
  || { echo "Dopo il dimagrimento Python non parte: rifai app/python/prepara.sh"; exit 1; }
dopo=$(du -sk "$DEST" | awk '{print $1}')
echo "   dimagrimento: da $((prima / 1024)) MB a $((dopo / 1024)) MB"
