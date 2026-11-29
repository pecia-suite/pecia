"""Seconda prova per Affinity: immagine in un'ellisse, linea di base fissa (anche nei testi ruotati del dorso).
Uso: python3 prova_affinity_2.py USCITA.idml"""
import sys, os, io
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import idml
from PIL import Image

PT = idml.PT
d = idml.Doc(210, 150, 0, 'Prova ellisse e linea di base')
Lg, Li, Lt = d.layer('Riquadri'), d.layer('Immagini'), d.layer('Testi')
d.color('Testo', cmyk=(0, 0, 0, 100)); d.color('Grigio', cmyk=(0, 0, 0, 12)); d.color('Rosso', cmyk=(0, 100, 100, 0))
d.color('Accento', cmyk=(80, 30, 0, 0))
d.pstyle('Base', font='EB Garamond', style='Regular', size=11, leading=13, align='LeftAlign', color='Testo',
         hyphenate=False, language='it', kerning='optical')
d.pstyle('Dorso maiuscolo', based='Base', size=8, leading=9, tracking=150, caps=True)
d.pstyle('Dorso titolo', based='Base', size=14, leading=15, align='CenterAlign')
d.pstyle('Dorso destra', based='Dorso maiuscolo', align='RightAlign')
# immagine sfumata in un'ellisse e un'ellisse piena
im = Image.new('RGB', (600, 400))
px = im.load()
for x in range(600):
    for y in range(400):
        px[x, y] = (int(255 * x / 600), int(255 * y / 400), 160)
buf = io.BytesIO(); im.save(buf, 'JPEG', quality=90)
d.image(Li, 10, 10, 60, 60, buf.getvalue(), 600, 400, 300, 300, fit='fill', name='Immagine nel tondo', shape='oval')
d.rect(Lg, 80, 10, 40, 40, fill='Color/Accento', name='Tondo pieno', shape='oval')
d.text(Lt, 10, 72, 110, 8, [('Base', 'Sopra: foto in un tondo e tondo pieno (devono essere cerchi).')])
# dorsi: tre cornici per dorso con la stessa linea di base; la linea rossa è dove deve cadere la base
for i, (lab, rot) in enumerate((('giu', -90), ('su', 90))):
    x, w, y0, y1 = 140 + i * 35, 14.0, 10, 140
    d.rect(Lg, x, y0, w, y1 - y0, fill='Color/Grigio', name='Dorso ' + lab)
    cap = 14 / PT * 0.66
    base = w / 2 + cap / 2                         # distanza della base dal bordo «alto» della cornice
    bx = x + w - base if rot == -90 else x + base  # dove cade sulla pagina
    d.rect(Lg, bx - 0.05, y0, 0.1, y1 - y0, fill='Color/Rosso', name='Base attesa ' + lab)
    first, last = ('AUTORE', 'EDITORE') if rot == -90 else ('EDITORE', 'AUTORE')
    d.text(Lt, x, y0, w, 30, [('Dorso maiuscolo', 'AUTORE' if rot == -90 else 'EDITORE')], rotate=rot,
           baseline_mm=base, name='inizio ' + lab)
    d.text(Lt, x, y0 + 32, w, 66, [('Dorso titolo', 'Titolo sul dorso')], rotate=rot, baseline_mm=base,
           name='titolo ' + lab)
    d.text(Lt, x, y1 - 30, w, 30, [('Dorso destra', 'EDITORE' if rot == -90 else 'AUTORE')], rotate=rot,
           baseline_mm=base, name='fine ' + lab)
# orizzontale: base a 10 mm dal bordo alto della cornice
d.rect(Lg, 10, 100, 110, 0.1, fill='Color/Rosso', name='Base attesa orizzontale')
d.text(Lt, 10, 90, 110, 20, [('Dorso titolo', 'Base a 10 mm dal bordo')], baseline_mm=10, name='orizzontale')
d.save(sys.argv[1])
print(sys.argv[1])
