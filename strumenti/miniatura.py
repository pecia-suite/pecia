#!/usr/bin/env python3
"""Miniatura in negozio (Pecia, tappa 0.2).

Uso:  miniatura.py COPERTINA [--scelte "genere=misti\tparte=auto"]
      miniatura.py --spec        le opzioni per il pannello di Pecia (JSON)

COPERTINA è un'immagine o un PDF; con una copertina fatta con Pecia (l'anteprima PDF, l'IDML o le misure) il fronte
si ritaglia esatto e si controlla anche il titolo (corpo e contrasto). Mostra la copertina alle misure dei negozi,
in mezzo a copertine inventate, alla misura vera in pixel: su un fondo bianco, su un fondo scuro (app in tema scuro),
su un telefono, nei consigliati e su un lettore a inchiostro elettronico.

Crea una cartella «<nome> – Miniatura» accanto al file, con:
  <nome>_vetrina.png        la vetrina da guardare al 100%
  <nome>_miniatura.txt      cosa rischia di non leggersi e cosa fare
Non modifica la copertina.
"""
import sys, os, json, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apri_copertina  # noqa: E402
from condivisi.uscite import cartella_di as cartella_uscite  # noqa: E402

VERSIONE = '1.0'
PT_MM = 25.4 / 72
GENERI = {
    'misti': ('Generi diversi', None),
    'narrativa': ('Narrativa', [(38, 52, 64), (196, 170, 128), (122, 46, 46), (226, 222, 210), (70, 92, 80),
                                (172, 104, 70)]),
    'gialli': ('Gialli e thriller', [(18, 18, 20), (60, 14, 16), (28, 34, 44), (214, 172, 40), (230, 230, 226),
                                     (150, 20, 24)]),
    'rosa': ('Rosa e romance', [(240, 200, 204), (250, 234, 222), (186, 70, 104), (214, 232, 236), (120, 52, 90),
                                (246, 214, 150)]),
    'ragazzi': ('Ragazzi', [(250, 196, 40), (40, 150, 210), (236, 90, 60), (110, 190, 90), (250, 246, 236),
                            (150, 90, 190)]),
    'saggistica': ('Saggistica', [(246, 244, 238), (20, 20, 20), (220, 60, 40), (30, 70, 140), (236, 200, 60),
                                  (200, 200, 196)]),
}
# misure dei negozi (altezza in pixel della copertina): indicative, cambiano con il sito e lo schermo
FILE = [('Ricerca nel negozio, su fondo bianco', 150, 7, (255, 255, 255)),
        ('Ricerca in un’app con il tema scuro', 150, 7, (24, 24, 26)),
        ('Su un telefono, in elenco', 90, 10, (255, 255, 255)),
        ('Consigliati e carrello', 60, 14, (255, 255, 255))]


def window_spec():
    return {
        'titolo': 'Miniatura in negozio', 'bottone': 'Mostra in vetrina',
        'testo': 'La copertina piccola come nei negozi online, tra altre copertine: il titolo si legge?',
        'righe': [
            {'tipo': 'sezione', 'etichetta': 'Vetrina'},
            {'etichetta': 'Accanto a copertine di', 'tipo': 'popup', 'chiave': 'genere', 'predefinito': 'misti',
             'voci': [[k, v[0]] for k, v in GENERI.items()],
             'aiuto': 'Copertine inventate, solo colori e forme: servono a vedere se la tua si distingue'},
            {'etichetta': 'L’immagine è', 'tipo': 'popup', 'chiave': 'parte', 'predefinito': 'auto',
             'voci': [['auto', 'Riconoscila da sola'], ['fronte', 'Solo il fronte'],
                      ['aperta', 'La copertina aperta: prendi il fronte a destra']],
             'aiuto': 'Con una copertina fatta con Pecia il fronte si ritaglia esatto'},
        ],
    }


# ---------------------------------------------------------------- copertine inventate
SILLABE = ['ma', 're', 'lo', 'ti', 'na', 'sa', 've', 'ro', 'li', 'da', 'mi', 'to', 'ra', 'ne', 'co', 'ba', 'tel',
           'mor', 'san', 'ler', 'vin', 'dor']


def parola(rnd):
    """Una parola inventata, che sembra vera ma non vuol dire niente."""
    return ''.join(rnd.choice(SILLABE) for _ in range(rnd.randint(2, 3)))


def finta(rnd, colori, alto):
    """Una copertina inventata: fondo, una forma e le righe del titolo, senza testo vero. Disegnata grande e
    rimpicciolita, come una vera miniatura."""
    W, H = 400, 600
    pal = colori or [c for _, v in GENERI.values() if v for c in v]
    fondo = rnd.choice(pal)
    altri = [c for c in pal if c != fondo] or [(255 - fondo[0], 255 - fondo[1], 255 - fondo[2])]
    im = Image.new('RGB', (W, H), fondo)
    d = ImageDraw.Draw(im)
    forma = rnd.choice(['cerchio', 'fascia', 'foto', 'niente'])
    c2 = rnd.choice(altri)
    if forma == 'cerchio':
        r = rnd.randint(90, 160)
        cx, cy = rnd.randint(120, 280), rnd.randint(260, 420)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c2)
    elif forma == 'fascia':
        y = rnd.randint(200, 380)
        d.rectangle((0, y, W, y + rnd.randint(80, 200)), fill=c2)
    elif forma == 'foto':                                   # una «foto» sfumata
        a, b = c2, rnd.choice(altri)
        for y in range(240, H):
            t = (y - 240) / (H - 240)
            d.line([(0, y), (W, y)], fill=tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3)))
    lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    sotto = fondo
    inch = (250, 250, 248) if lum(sotto) < 128 else (24, 24, 24)
    if rnd.random() < 0.4:
        cand = [c for c in altri if abs(lum(c) - lum(sotto)) > 90]
        inch = rnd.choice(cand) if cand else inch
    maiusc = rnd.random() < 0.5
    parole = [parola(rnd) for _ in range(rnd.randint(1, 3))]
    righe = [' '.join(parole[:2]), ' '.join(parole[2:])] if len(parole) > 2 else parole
    righe = [r.upper() if maiusc else r.capitalize() for r in righe if r]
    corpo = rnd.choice([54, 64, 76]) if maiusc else rnd.choice([60, 72, 86])
    f = carattere(corpo)
    while max(d.textlength(r, font=f) for r in righe) > W - 50 and corpo > 30:
        corpo -= 4
        f = carattere(corpo)
    y = rnd.choice([46, 60, 360])
    for r in righe:                                         # titolo inventato
        d.text(((W - d.textlength(r, font=f)) / 2, y), r, font=f, fill=inch)
        y += corpo * 1.08
    autore = (parola(rnd).capitalize() + ' ' + parola(rnd).capitalize())
    fa = carattere(26)
    ya = y + 24 if y < 300 else 540
    d.text(((W - d.textlength(autore.upper(), font=fa)) / 2, ya), autore.upper(), font=fa, fill=inch)
    return im.resize((round(alto * W / H), alto), Image.LANCZOS)


# ---------------------------------------------------------------- vetrina
def carattere(corpo):
    return ImageFont.load_default(size=corpo)


def vetrina(front, genere, percorso):
    rnd = random.Random(11)
    pal = GENERI[genere][1]
    W, M = 1180, 40
    fasce = []
    for titolo, alto, quante, fondo in FILE:
        fasce.append((titolo, alto, quante, fondo, False))
    fasce.append(('Lettore a inchiostro elettronico (grigi)', 150, 7, (236, 235, 230), True))
    H = M + 40 + sum(alto + 70 for _, alto, _, _, _ in fasce) + 20
    v = Image.new('RGB', (W, H), (246, 245, 242))
    d = ImageDraw.Draw(v)
    d.text((M, M - 10), 'Come appare in negozio · guarda questa immagine al 100%, senza ingrandirla',
           font=carattere(20), fill=(60, 60, 58))
    y = M + 40
    for titolo, alto, quante, fondo, grigi in fasce:
        d.rectangle((M - 16, y, W - M + 16, y + alto + 56), fill=fondo)
        scuro = sum(fondo) < 300
        d.text((M, y + 8), '%s · %d px' % (titolo, alto), font=carattere(15),
               fill=(200, 200, 196) if scuro else (110, 110, 106))
        x = M
        mia = quante // 2
        for i in range(quante):
            im = front.resize((round(alto * front.width / front.height), alto), Image.LANCZOS) if i == mia \
                else finta(rnd, pal, alto)
            if grigi:
                im = ImageOps.grayscale(im).convert('RGB')
            v.paste(im, (x, y + 36))
            if i == mia:                                    # un segno sotto la tua
                d.polygon([(x + im.width // 2 - 5, y + alto + 50), (x + im.width // 2 + 5, y + alto + 50),
                           (x + im.width // 2, y + alto + 43)], fill=(64, 90, 255))
            x += im.width + max(12, alto // 6)
        y += alto + 70
    v.save(percorso, dpi=(72, 72))


# ---------------------------------------------------------------- controlli
def lum(rgb):
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = [f(v / 255) for v in rgb]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrasto(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def controlli(front, dati):
    """→ elenco di (ok?, testo). Ok: True (bene), False (a rischio), None (da guardare)."""
    out = []
    small = front.resize((round(150 * front.width / front.height), 150), Image.LANCZOS)
    g = np.asarray(small.convert('L')).astype(np.float64) / 255
    rms = float(g.std())
    if rms < 0.12:
        out.append((False, 'A 150 px la copertina è quasi piatta (contrasto generale %.2f): tra le altre si perde. '
                           'Servono più stacco tra chiari e scuri, o un titolo più grande e più scuro (o più chiaro).'
                    % rms))
    elif rms < 0.18:
        out.append((None, 'Contrasto generale a 150 px contenuto (%.2f): guarda nella vetrina se si distingue.' % rms))
    else:
        out.append((True, 'Contrasto generale a 150 px buono (%.2f).' % rms))
    arr = np.asarray(small.convert('RGB')).astype(np.float64)
    bordo = np.concatenate([arr[:2].reshape(-1, 3), arr[-2:].reshape(-1, 3), arr[:, :2].reshape(-1, 3),
                            arr[:, -2:].reshape(-1, 3)])
    if (bordo.min(axis=1) > 236).mean() > 0.6:
        out.append((False, 'I bordi della copertina sono quasi bianchi: sulla pagina bianca del negozio non si vede '
                           'dove finisce. Per l’ebook KDP consiglia un filetto grigio sottile (3–4 pixel) attorno '
                           'alla copertina; per la stampa non serve.'))
    if (bordo.max(axis=1) < 40).mean() > 0.6:
        out.append((None, 'I bordi sono quasi neri: nelle app con il tema scuro la copertina si confonde con lo '
                          'sfondo. Guarda la seconda fila della vetrina.'))
    if not dati:
        out.append((None, 'Non è una copertina fatta con Pecia: il corpo e il contrasto del titolo non li conosco. '
                          'Guarda nella vetrina se il titolo si legge a 150 e a 90 px.'))
        return out
    corpo, alto_mm = dati.get('corpo_titolo'), (dati.get('rifilo') or (0, 0))[1]
    if corpo and alto_mm:
        maiusc = corpo * PT_MM * 0.68                       # altezza delle maiuscole, circa due terzi del corpo
        for px, dove in ((150, 'nella ricerca'), (90, 'sul telefono')):
            h = maiusc / alto_mm * px
            if h >= 6:
                out.append((True, 'Titolo %s (%d px): maiuscole alte %.1f px, si legge.' % (dove, px, h)))
            elif h >= 4:
                out.append((None, 'Titolo %s (%d px): maiuscole alte %.1f px, si legge a fatica. Prova un corpo più '
                                  'grande (oggi %.0f pt), un titolo più corto o l’impaginazione «Titolo gigante».'
                            % (dove, px, h, corpo)))
            else:
                out.append((False, 'Titolo %s (%d px): maiuscole alte %.1f px, non si legge. Serve un corpo molto più '
                                   'grande (oggi %.0f pt) o un titolo più corto.' % (dove, px, h, corpo)))
    sopra_foto = dati.get('impaginazione', '').startswith(('Immagine al vivo', 'Immagine stirata', 'Archivio'))
    if sopra_foto:
        out.append((None, 'Il titolo sta sopra l’immagine: il contrasto dipende dalla foto. Guarda nella vetrina se si '
                          'stacca, soprattutto nella fila in grigi.'))
    elif dati.get('titolo') and dati.get('fondo'):
        c = contrasto(dati['titolo'], dati['fondo'])
        if c >= 4.5:
            out.append((True, 'Contrasto del titolo sul fondo %.1f:1, buono anche in piccolo.' % c))
        elif c >= 3:
            out.append((None, 'Contrasto del titolo sul fondo %.1f:1: in grande va bene, in miniatura è al limite '
                              '(meglio almeno 4,5:1).' % c))
        else:
            out.append((False, 'Contrasto del titolo sul fondo %.1f:1: in miniatura il titolo sparisce. Scurisci o '
                               'schiarisci il titolo, o cambia il fondo.' % c))
        if abs(lum(dati['titolo']) - lum(dati['fondo'])) < 0.08:
            out.append((False, 'Titolo e fondo hanno quasi la stessa luminosità: sul lettore in grigi il titolo '
                               'non si vede.'))
    return out


def main(args):
    scelte = {}
    if '--scelte' in args:
        i = args.index('--scelte')
        scelte = apri_copertina.scelte_da_testo(args[i + 1] if i + 1 < len(args) else '')
        args = args[:i] + args[i + 2:]
    if not args:
        sys.exit('Scegli nella libreria la copertina (un’immagine o un PDF).')
    genere = scelte.get('genere') if scelte.get('genere') in GENERI else 'misti'
    parte = scelte.get('parte') if scelte.get('parte') in ('auto', 'fronte', 'aperta') else 'auto'
    img, dati = apri_copertina.apri(args[0])
    front, come = apri_copertina.fronte(img, dati, parte)
    sorgente = os.path.abspath(args[0])
    nome = os.path.splitext(os.path.basename(sorgente))[0]
    for suf in apri_copertina.SUFFISSI:                    # «x_copertina_anteprima.pdf» → «x»
        if os.path.basename(sorgente).endswith(suf):
            nome = os.path.basename(sorgente)[:-len(suf)]
    cartella = os.path.join(cartella_uscite(sorgente), '%s – Miniatura' % nome)
    os.makedirs(cartella, exist_ok=True)
    base = os.path.join(cartella, nome)
    vetrina(front, genere, base + '_vetrina.png')
    front.resize((round(600 * front.width / front.height), 600), Image.LANCZOS).save(base + '_fronte.jpg', quality=90)
    sep = '─' * 72
    simbolo = {True: '✓', False: '✗', None: '☐'}
    R = ['MINIATURA IN NEGOZIO %s' % VERSIONE, sep, 'File: %s' % os.path.basename(sorgente),
         'Fronte: %s.' % come, 'Vetrina accanto a copertine inventate: %s.' % GENERI[genere][0].lower(), '',
         'CONTROLLI', sep]
    for ok, testo in controlli(front, dati):
        R.append('  %s %s' % (simbolo[ok], testo))
    R += ['', 'COME GUARDARLA', sep,
          '  Apri %s al 100%% (senza ingrandire): le misure sono quelle vere dei negozi,' % os.path.basename(
              base + '_vetrina.png'),
          '  indicative (cambiano con il sito e lo schermo). Il triangolo blu segna la tua copertina.',
          '  Le altre copertine sono inventate: solo colori e forme, nessun libro vero.']
    with open(base + '_miniatura.txt', 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(R) + '\n')
    return base + '_vetrina.png'


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--spec']:
        print(json.dumps(window_spec(), ensure_ascii=False))
        sys.exit(0)
    if a == ['--verifica']:
        print('Miniatura in negozio', VERSIONE)
        sys.exit(0)
    print(main(a))
