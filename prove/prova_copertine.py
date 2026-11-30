"""Prova di Crea copertina: ogni impaginazione di ogni famiglia con ogni stampatore (e le scelte che seguono
lo stampatore). Uso: prove/prova_copertine.sh  ·  Uscite in prove/uscite/copertine/ e un provino PDF da guardare.
Le immagini sono inventate qui (nessun file di clienti)."""
import sys, os, subprocess, shutil, json
from PIL import Image, ImageDraw, ImageFilter

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'strumenti'))
import copertina  # noqa: E402

U = os.path.join(R, 'prove', 'uscite', 'copertine')
shutil.rmtree(U, ignore_errors=True)
os.makedirs(U)
PY = [sys.executable, '-B', '-E', '-s', '-X', 'utf8']

# una «foto» inventata: sfumatura con forme morbide, nessun fondo uniforme (così non viene scontornata)
foto = os.path.join(U, 'foto_prova.jpg')
im = Image.new('RGB', (2400, 3600))
d = ImageDraw.Draw(im)
for y in range(3600):
    d.line([(0, y), (2400, y)], fill=(40 + y // 40, 70 + y // 60, 110 + y // 50))
for i in range(14):
    d.ellipse((i * 160, 400 + i * 180, i * 160 + 900, 1300 + i * 180), fill=(200 - i * 8, 140 + i * 4, 90 + i * 6))
im.filter(ImageFilter.GaussianBlur(6)).save(foto, quality=90)

STAMPE = ['kdp', 'ingram', 'lulu', 'tipografia']
TESTI = {'titolo': 'Il custode delle maree', 'autore': 'Livia Arcangeli', 'editore': 'Edizioni d’Esempio',
         'sottotitolo': 'Romanzo', 'quarta': 'Una storia inventata per le prove.\\n\\nSecondo capoverso.',
         'isbn': '978-88-0000-000-2', 'prezzo': '16', 'collana': 'Narrativa', 'numero': '7'}
ok, errori, pagine = 0, [], []
for fam, nome_fam, varianti in copertina.FAMIGLIE:
    for layout, nome_var in varianti:
        for stampa in STAMPE:
            sc = dict(TESTI, stampa=stampa, legatura='brossura', formato='6x9', pagine='240', layout=layout)
            sc.update(copertina.PREDEFINITI_STAMPA[stampa])
            if stampa == 'tipografia':
                sc['prezzo_dove'] = 'linguetta'      # così si prova anche la linguetta
            dove = os.path.join(U, '%s_%s_%s' % (fam, layout, stampa))
            os.makedirs(dove)
            img = shutil.copy(foto, os.path.join(dove, 'fronte.jpg'))
            testo = '\t'.join('%s=%s' % kv for kv in sc.items())
            r = subprocess.run(PY + [os.path.join(R, 'strumenti', 'copertina.py'), img, '--scelte', testo],
                               cwd=dove, capture_output=True, text=True)
            idml = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
            prev = idml.replace('_copertina.idml', '_copertina_anteprima.pdf')
            if r.returncode or not os.path.isfile(idml) or not os.path.isfile(prev):
                ultima = (r.stderr.strip().splitlines() or ['?'])[-1]
                errori.append('%s / %s / %s: %s' % (nome_fam, nome_var, stampa, ultima))
                continue
            misure = open(idml.replace('_copertina.idml', '_copertina_misure.txt'), encoding='utf-8').read()
            if 'Dorso' not in misure:
                errori.append('%s / %s / %s: nelle misure manca il dorso' % (nome_fam, nome_var, stampa))
                continue
            ok += 1
            pagine.append((prev, '%s · %s · %s' % (nome_fam, nome_var, copertina.gabarit.STAMPE[stampa])))

# Palette dalla copertina e Miniatura in negozio su due copertine appena fatte
for cart in ('foto_vivo_kdp', 'illustrazione_vignetta_kdp'):
    prev = os.path.join(U, cart, 'fronte_copertina_anteprima.pdf')
    for script, uscita in (('palette.py', 'fronte_copertina_anteprima_palette.png'),
                           ('miniatura.py', os.path.join('fronte – Miniatura', 'fronte_vetrina.png')),
                           ('esporta_social.py', os.path.join('fronte – Social', 'fronte_provino.png'))):
        r = subprocess.run(PY + [os.path.join(R, 'strumenti', script), prev, '--scelte', 'colori=6'],
                           capture_output=True, text=True)
        atteso = os.path.join(U, cart, uscita)
        if r.returncode or r.stdout.strip().splitlines()[-1] != atteso or not os.path.isfile(atteso):
            errori.append('%s su %s: %s' % (script, cart, (r.stderr.strip().splitlines() or ['niente uscita'])[-1]))
    rap = os.path.join(U, cart, 'fronte – Miniatura', 'fronte_miniatura.txt')
    if os.path.isfile(rap) and 'il fronte esatto' not in open(rap, encoding='utf-8').read():
        errori.append('miniatura.py su %s: il fronte non è ritagliato dalle misure' % cart)
    ase = os.path.join(U, cart, 'fronte_copertina_anteprima_palette_rgb.ase')
    if os.path.isfile(ase) and open(ase, 'rb').read(4) != b'ASEF':
        errori.append('palette.py su %s: il file dei campioni non è un .ase' % cart)
    soc = os.path.join(U, cart, 'fronte – Social')
    for f in ('fronte_verticale_1080x1350.jpg', 'fronte_storia_1080x1920.jpg', 'fronte_link_1200x630.jpg'):
        if os.path.isdir(soc) and not os.path.isfile(os.path.join(soc, f)):
            errori.append('esporta_social.py su %s: manca %s' % (cart, f))
        elif os.path.isfile(os.path.join(soc, f)):
            from PIL import Image as _I
            w, h = _I.open(os.path.join(soc, f)).size
            if '%dx%d' % (w, h) not in f:
                errori.append('esporta_social.py su %s: %s è %dx%d' % (cart, f, w, h))
print('  Palette, Miniatura ed Esporta per social: provati su 2 copertine')

# il provino: la prima pagina di ogni anteprima, con il nome sopra, in un solo PDF da sfogliare
from pypdf import PdfReader, PdfWriter  # noqa: E402
w = PdfWriter()
for f, _ in pagine:
    w.add_page(PdfReader(f).pages[0])
for i, (_, titolo) in enumerate(pagine):
    w.add_outline_item(title=titolo, page_number=i)
provino = os.path.join(U, 'provino_copertine.pdf')
with open(provino, 'wb') as fh:
    w.write(fh)
tot = sum(len(v) for _, _, v in copertina.FAMIGLIE) * len(STAMPE)
print('  %d copertine su %d (9 famiglie, %d varianti, %d stampatori)' % (
    ok, tot, sum(len(v) for _, _, v in copertina.FAMIGLIE), len(STAMPE)))
for e in errori:
    print('  NO  ' + e)
print('  provino: ' + os.path.relpath(provino, R))
sys.exit(1 if errori else 0)
