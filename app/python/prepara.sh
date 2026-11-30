#!/bin/zsh
# Prepara il Python incluso in Pecia: un Python autonomo (python-build-standalone, via uv)
# con le librerie degli strumenti già installate, nelle versioni fissate in librerie.txt.
# Lo si lancia una volta su chi costruisce l'app (serve la rete); l'utente non scarica niente.
# Uso:  app/python/prepara.sh        → crea app/python/incluso/ (escluso da git)
set -e
setopt null_glob   # i nomi che non esistono si saltano
cd "$(dirname "$0")"
VERSIONE=3.13
DEST="$PWD/incluso"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "1/5 Scarico Python $VERSIONE autonomo"
uv python install "$VERSIONE" --install-dir "$TMP" --no-bin >/dev/null
SRC=$(find "$TMP" -maxdepth 1 -type d -name "cpython-3.*-macos-aarch64-none" | head -1)   # la cartella vera, non il collegamento
rm -rf "$DEST"; mv "$SRC" "$DEST"
PY="$DEST/bin/python3"   # (dopo il passo 3 resta solo python3.13: si usa questo)

echo "2/5 Installo le librerie (versioni e impronte fissate)"
uv pip install --python "$PY" --break-system-packages --require-hashes --no-deps -r librerie.txt -q

echo "3/5 Tolgo le parti che gli strumenti non usano"
L=$(ls -d "$DEST"/lib/python3.*)
# rimane un solo eseguibile (python3.13, autonomo); niente collegamenti simbolici nel pacchetto
find "$DEST/bin" -mindepth 1 ! -name "python3.*[0-9]" -delete
rm -rf "$L"/test "$L"/idlelib "$L"/tkinter "$L"/turtledemo "$L"/ensurepip "$L"/lib2to3 "$L"/config-* \
       "$L"/lib-dynload/_tkinter* "$DEST"/lib/libtcl* "$DEST"/lib/libtk* "$DEST"/lib/tcl* "$DEST"/lib/tk* \
       "$DEST"/lib/itcl* "$DEST"/lib/thread* "$DEST"/lib/libpython* "$DEST"/lib/pkgconfig \
       "$DEST"/share "$DEST"/include "$L"/site-packages/pip "$L"/site-packages/pip-*
# fontTools: serve solo a ricavare un peso preciso da un font variabile (anteprima della copertina);
# le sue parti per disegnare, convertire o unire font non servono
F="$L"/site-packages/fontTools
rm -rf "$F"/cu2qu "$F"/qu2cu "$F"/diff "$F"/merge "$F"/mtiLib "$F"/svgLib "$F"/t1Lib "$F"/ufoLib "$F"/voltLib \
       "$F"/afmLib.py "$F"/tfmLib.py "$F"/ttx.py "$F"/help.py "$F"/__main__.py "$L"/site-packages/fonttools-*/entry_points.txt
find "$DEST" \( -name __pycache__ -o -name tests -o -name testing \) -type d -prune -exec rm -rf {} +
find "$DEST" \( -name "*.a" -o -name "*.h" -o -name "*.pyi" \) -delete

PY=$(ls "$DEST"/bin/python3.*)
echo "4/5 Precompilo (così l'app non scrive mai dentro se stessa)"
"$PY" -m compileall -q -j0 "$L" >/dev/null || true
"$PY" -B -c "import lxml, PIL, pdfplumber, pypdf, pypdfium2, reportlab, numpy, fontTools.varLib.instancer; print('   ok: Python', __import__('sys').version.split()[0])"
echo "5/5 Dimagrisco (sorgenti compilati, libreria standard compressa, parti inutili, simboli di debug)"
./dimagrisci.sh "$DEST"
du -sh "$DEST" | awk '{print "   dimensione:", $1}'
