"""Prova della famiglia Illustrazione di Crea copertina: le 4 varianti con 5 tipi di immagine (disegno a tratto
su carta, tratto con un tocco di colore, illustrazione a colori su carta bianca, PNG trasparente, dipinto senza
fondo uniforme), più quattro scelte fatte a mano (fondo scelto, disegno ricolorato, spunta «rendilo nero o bianco da solo», scontorno spento).
Uso: prove/prova_illustrazione.sh  ·  Uscite in prove/uscite/illustrazione/ e un provino PDF da guardare.
Le immagini sono inventate qui (nessun file di clienti).
Per confrontare con un'altra versione dello script: PECIA_COPERTINA=/percorso/copertina.py e PECIA_USCITE=cartella."""
import sys, os, re, subprocess, shutil, random
from PIL import Image, ImageDraw, ImageFilter

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.environ.get('PECIA_COPERTINA') or os.path.join(R, 'strumenti', 'copertina.py')
U = os.environ.get('PECIA_USCITE') or os.path.join(R, 'prove', 'uscite', 'illustrazione')
shutil.rmtree(U, ignore_errors=True)
os.makedirs(U)
PY = [sys.executable, '-B', '-E', '-s', '-X', 'utf8']
W, H = 2000, 2400
NERO, ROSSO, BLU, GIALLO, VERDE = (28, 26, 26), (196, 48, 40), (46, 96, 168), (238, 190, 60), (92, 150, 90)


def faro(d, linea, lampada=None, colori=False):
    """Un faro su uno scoglio, onde e gabbiani: disegno inventato per le prove."""
    lw = 9
    if colori:
        d.ellipse((1250, 250, 1650, 650), fill=GIALLO)                                    # sole
        d.polygon([(0, 1900), (600, 1500), (1300, 1650), (2000, 1550), (2000, 2400), (0, 2400)], fill=VERDE)
        d.rectangle((0, 2050, 2000, 2400), fill=BLU)                                     # mare
    base = [(760, 1750), (1240, 1750), (1150, 700), (850, 700)]
    if colori:
        d.polygon(base, fill=(245, 244, 240))
        for y0 in (900, 1150, 1400):                                                     # fasce rosse
            k0, k1 = (y0 - 700) / 1050, (y0 + 120 - 700) / 1050
            d.polygon([(850 - 90 * k0, y0), (1150 + 90 * k0, y0), (1150 + 90 * k1, y0 + 120),
                       (850 - 90 * k1, y0 + 120)], fill=ROSSO)
    d.line(base + [base[0]], fill=linea, width=lw, joint='curve')
    d.rectangle((820, 560, 1180, 700), outline=linea, width=lw, fill=lampada)           # lanterna
    d.polygon([(800, 560), (1200, 560), (1000, 420)], outline=linea, fill=lampada or (ROSSO if colori else None))
    d.line([(800, 560), (1200, 560), (1000, 420), (800, 560)], fill=linea, width=lw)
    d.rectangle((950, 1550, 1050, 1750), outline=linea, width=lw)                        # porta
    for y in (1000, 1300):
        d.ellipse((965, y, 1035, y + 90), outline=linea, width=lw)
    d.arc((300, 1680, 1700, 2000), 190, 350, fill=linea, width=lw)                       # scoglio
    for i, y in enumerate((2030, 2130, 2230)):                                           # onde
        for x in range(150 + 80 * i, 1900, 260):
            d.arc((x, y, x + 260, y + 90), 200, 340, fill=linea, width=lw)
    for x, y, s in ((380, 500, 70), (520, 420, 50), (1500, 900, 60)):                    # gabbiani
        d.arc((x - s, y, x, y + s), 200, 340, fill=linea, width=lw - 2)
        d.arc((x, y, x + s, y + s), 200, 340, fill=linea, width=lw - 2)


def carta(colore, grana=6):
    im = Image.new('RGB', (W, H), colore)
    rnd = random.Random(7)
    px = im.load()
    for _ in range(W * H // 40):                                                         # grana da scansione
        x, y = rnd.randrange(W), rnd.randrange(H)
        c = px[x, y]
        v = rnd.randint(-grana, grana)
        px[x, y] = tuple(max(0, min(255, a + v)) for a in c)
    return im


def immagini():
    out = {}
    im = carta((244, 238, 224))
    faro(ImageDraw.Draw(im), NERO)
    out['tratto'] = ('Disegno a tratto su carta avorio', im.filter(ImageFilter.GaussianBlur(0.8)), 'jpg')
    im = carta((255, 255, 255), 3)
    faro(ImageDraw.Draw(im), NERO, lampada=ROSSO)
    out['tocco'] = ('Tratto nero con un tocco di rosso', im.filter(ImageFilter.GaussianBlur(0.8)), 'png')
    scena = Image.new('RGB', (W, H), (255, 255, 255))
    faro(ImageDraw.Draw(scena), NERO, colori=True)
    im = carta((255, 255, 255), 2)                         # la scena con un margine di carta attorno
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).ellipse((150, 150, W - 150, H - 150), fill=255)
    im.paste(scena.resize((W - 300, H - 300)), (150, 150), m.crop((150, 150, W - 150, H - 150)).resize((W - 300, H - 300)))
    out['colori'] = ('Illustrazione a colori su carta bianca', im.filter(ImageFilter.GaussianBlur(0.8)), 'jpg')
    alpha = Image.new('L', (W, H), 0)
    faro(ImageDraw.Draw(alpha), 255, lampada=255)
    ImageDraw.Draw(alpha).polygon([(760, 1750), (1240, 1750), (1150, 700), (850, 700)], fill=255)
    ImageDraw.Draw(alpha).ellipse((1250, 250, 1650, 650), fill=255)
    tr = Image.new('RGB', (W, H), (255, 255, 255))
    faro(ImageDraw.Draw(tr), NERO, colori=True)
    tr = tr.convert('RGBA')
    tr.putalpha(alpha.filter(ImageFilter.MaxFilter(5)))
    # il PNG trasparente tiene solo il faro, il sole e le onde (niente prato e mare pieni)
    out['trasparente'] = ('PNG trasparente a colori', tr, 'png')
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=(40 + y // 30, 70 + y // 45, 110 + y // 38))
    for i in range(12):
        d.ellipse((i * 150, 300 + i * 150, i * 150 + 800, 1100 + i * 150), fill=(200 - i * 8, 140 + i * 4, 90 + i * 6))
    out['dipinto'] = ('Dipinto senza fondo uniforme', im.filter(ImageFilter.GaussianBlur(6)), 'jpg')
    return out


IMG = immagini()
for k, (_, im, ext) in IMG.items():
    im.save(os.path.join(U, k + '.' + ext), dpi=(300, 300), **({'quality': 92} if ext == 'jpg' else {}))

VARIANTI = [('vignetta', 'Libera su fondo pieno'), ('oggetto', 'Un soggetto al centro'), ('tondo', 'Nel cerchio'),
            ('classica_illustrata', 'Classica, testi sopra e sotto')]
TESTI = {'titolo': 'Il custode delle maree', 'autore': 'Livia Arcangeli', 'editore': 'Edizioni d’Esempio',
         'sottotitolo': 'Romanzo', 'quarta': 'Una storia inventata per le prove.', 'isbn': '978-88-0000-000-2',
         'stampa': 'kdp', 'legatura': 'brossura', 'formato': '6x9', 'pagine': '240'}
CASI = [(v, nv, k, {}) for v, nv in VARIANTI for k in IMG]
CASI += [('vignetta', 'Libera su fondo pieno', 'tratto', {'colore': 'blu'}),
         ('vignetta', 'Libera su fondo pieno', 'tratto', {'colore': 'blu', 'inchiostro': 'bianco'}),
         ('vignetta', 'Libera su fondo pieno', 'tratto', {'colore': 'blu', 'inchiostro_auto': 'si'}),
         ('vignetta', 'Libera su fondo pieno', 'colori', {'scontorna': 'tieni', 'colore': 'salvia'})]
ok, errori, pagine = 0, [], []
for layout, nome_var, k, extra in CASI:
    nome = '%s_%s%s' % (layout, k, ''.join('_%s-%s' % kv for kv in extra.items()))
    dove = os.path.join(U, nome)
    os.makedirs(dove)
    img = shutil.copy(os.path.join(U, k + '.' + IMG[k][2]), os.path.join(dove, 'fronte.' + IMG[k][2]))
    sc = dict(TESTI, layout=layout, **extra)
    r = subprocess.run(PY + [SCRIPT, img, '--scelte', '\t'.join('%s=%s' % kv for kv in sc.items())],
                       cwd=dove, capture_output=True, text=True)
    idml = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
    prev = idml.replace('_copertina.idml', '_copertina_anteprima.pdf')
    if r.returncode or not os.path.isfile(prev):
        errori.append('%s / %s: %s' % (nome_var, k, (r.stderr.strip().splitlines() or ['?'])[-1]))
        continue
    rap = open(idml.replace('_copertina.idml', '_copertina_misure.txt'), encoding='utf-8').read()
    col = dict(re.findall(r'^  (Fondo|Testo|Titolo) +(#[0-9A-F]{6})', rap, re.M))
    attese = []
    if k == 'tocco' and not extra:                      # il tocco di rosso va al titolo
        attese.append((col.get('Titolo') != col.get('Testo'), 'il titolo non prende il colore del tocco'))
    if k in ('tratto', 'tocco', 'colori') and not extra:  # disegno su carta: il fondo è la sua carta
        attese.append(('il colore della carta del disegno' in rap, 'il fondo non è la carta del disegno'))
    if extra == {'colore': 'blu'}:                      # niente ricolorazione da sola, ma l'avviso
        attese.append(('si legge poco' in rap and 'ricolorata in' not in rap, 'manca l’avviso del disegno illeggibile'))
    if extra == {'colore': 'blu', 'inchiostro_auto': 'si'}:   # con la spunta diventa bianco da solo
        attese.append(('ricolorata in' in rap and 'si legge poco' not in rap, 'la spunta non ricolora il disegno'))
    sbagli = [m for v, m in attese if not v]
    if sbagli:
        errori.append('%s / %s: %s' % (nome_var, k, '; '.join(sbagli)))
        continue
    ok += 1
    scelte = ', '.join('%s %s' % kv for kv in extra.items())
    pagine.append((prev, '%s · %s%s' % (nome_var, IMG[k][0], (' · ' + scelte) if scelte else '')))

from pypdf import PdfReader, PdfWriter  # noqa: E402
w = PdfWriter()
for f, _ in pagine:
    w.add_page(PdfReader(f).pages[0])
for i, (_, titolo) in enumerate(pagine):
    w.add_outline_item(title=titolo, page_number=i)
provino = os.path.join(U, 'provino_illustrazione.pdf')
with open(provino, 'wb') as fh:
    w.write(fh)
print('  %d copertine su %d (famiglia Illustrazione: 4 varianti × 5 immagini, più 4 scelte a mano)' % (ok, len(CASI)))
for e in errori:
    print('  NO  ' + e)
print('  provino: ' + os.path.relpath(provino, R))
sys.exit(1 if errori else 0)
