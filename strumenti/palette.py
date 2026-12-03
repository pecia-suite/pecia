#!/usr/bin/env python3
"""Palette dalla copertina (Pecia, tappa 0.2).

Uso:  palette.py COPERTINA [--scelte "colori=6\tstampa=pod"]
      palette.py --spec        le opzioni per il pannello di Pecia (JSON)

COPERTINA è un'immagine (JPG, PNG, TIFF) o un PDF (si guarda la prima pagina), anche l'anteprima di una copertina
fatta con Pecia. Trova i colori principali raggruppando i pixel per colore percepito (CIELAB, come lo sfondo
automatico di Copertina 3D) e tiene anche i piccoli accenti saturi, purché ben distinti.

Crea accanto al file:
  <nome>_palette.png        la tavola dei colori, da guardare
  <nome>_palette.txt        HEX, RGB, CMYK indicativo, quota sulla copertina, testo che ci si legge sopra
  <nome>_palette_rgb.ase    i campioni per Affinity, InDesign, Illustrator (schermo e web)
  <nome>_palette_cmyk.ase   gli stessi in CMYK (stampa), con la copertura d'inchiostro limitata
Non modifica la copertina.
"""
import sys, os, json, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apri_copertina  # noqa: E402

VERSIONE = '1.0'
STAMPE = {'pod': ('Stampa su richiesta (KDP, IngramSpark, Lulu)', 240),
          'tipografia': ('Tipografia (offset)', 300)}


def window_spec():
    return {
        'titolo': 'Palette dalla copertina', 'bottone': 'Trova i colori',
        'testo': 'I colori principali della copertina, con i codici e i campioni da importare.',
        'righe': [
            {'tipo': 'sezione', 'etichetta': 'Colori'},
            {'etichetta': 'Quanti colori', 'tipo': 'popup', 'chiave': 'colori', 'predefinito': '6',
             'voci': [['4', '4'], ['5', '5'], ['6', '6'], ['8', '8'], ['10', '10']],
             'aiuto': 'I piccoli accenti molto colorati entrano anche se occupano poco'},
            {'tipo': 'sezione', 'etichetta': 'Stampa'},
            {'etichetta': 'CMYK per', 'tipo': 'popup', 'chiave': 'stampa', 'predefinito': 'pod',
             'voci': [[k, v[0]] for k, v in STAMPE.items()],
             'aiuto': 'Valori indicativi, senza profilo colore: da controllare con una prova di stampa'},
        ],
    }


# ---------------------------------------------------------------- colore
def lab(rgb):
    """sRGB 0..255 (N×3) → CIELAB D65 (N×3)."""
    c = rgb / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], axis=1)


def colori(img, n):
    """→ elenco di (rgb, quota 0..1) dal più presente, ben distinti tra loro (ΔE > 14).
    I pixel si contano per fasce di colore percepito (CIELAB): ogni colore presente ha la sua fascia, così anche un
    piccolo accento non si perde. Poi si scelgono le fasce dalla più importante, unendo quelle simili."""
    small = img.copy()
    small.thumbnail((800, 800))
    rgb = np.asarray(small.convert('RGB')).reshape(-1, 3).astype(np.float64)
    L = lab(rgb)
    chiave = (np.floor(L[:, 0] / 8) * 10000 + np.floor((L[:, 1] + 128) / 10) * 100
              + np.floor((L[:, 2] + 128) / 10)).astype(np.int64)
    _, inv, conta = np.unique(chiave, return_inverse=True, return_counts=True)
    tot = len(rgb)
    fasce = []
    for i, c in enumerate(conta):
        sel = inv == i
        m = L[sel].mean(0)
        fasce.append({'lab': m, 'rgb': rgb[sel].mean(0), 'quota': c / tot, 'croma': float(np.hypot(m[1], m[2]))})
    # quanto pesa ogni fascia insieme alle sue vicine (un tratto sottile si sparge su molte fasce di grigio)
    if fasce:
        P = np.array([f['lab'] for f in fasce])
        Q = np.array([f['quota'] for f in fasce])
        vic = np.zeros(len(fasce))
        for k in range(0, len(fasce), 512):
            d = np.linalg.norm(P[k:k + 512, None, :] - P[None], axis=2)
            vic[k:k + 512] = (Q[None] * (d < 14)).sum(1)
        for f, v in zip(fasce, vic):
            f['sostegno'] = float(v)
    # un accento molto saturo vale come uno più grande (è il colore che si ricorda)
    peso = lambda f: f['sostegno'] * (1 + max(0.0, f['croma'] - 30) / 15)
    fasce.sort(key=lambda f: -peso(f))
    scelti = []
    for f in fasce:
        vicino = min(scelti, key=lambda s: np.linalg.norm(s['lab'] - f['lab'])) if scelti else None
        dist = np.linalg.norm(vicino['lab'] - f['lab']) if vicino is not None else 1e9
        minima = 0.0008 if f['croma'] > 35 else 0.003
        if dist >= 14 and len(scelti) < 2 * n and f['sostegno'] >= minima:
            scelti.append(dict(f))
        elif vicino is not None and dist < 30:      # si somma al colore simile già scelto
            q = vicino['quota'] + f['quota']
            if dist < 14:                           # le sfumature vicine spostano anche il colore medio
                vicino['rgb'] = (vicino['rgb'] * vicino['quota'] + f['rgb'] * f['quota']) / q
                vicino['lab'] = (vicino['lab'] * vicino['quota'] + f['lab'] * f['quota']) / q
            vicino['quota'] = q
    # i colori di passaggio (il bordo sfumato tra un tratto e la carta) sono miscele di due colori scelti: via
    def miscela(c, altri):
        for i, a in enumerate(altri):
            for b in altri[i + 1:]:
                ab = b['rgb'] - a['rgb']
                t = float(np.dot(c['rgb'] - a['rgb'], ab) / max(1e-6, np.dot(ab, ab)))
                if 0.08 < t < 0.92 and np.linalg.norm(a['rgb'] + t * ab - c['rgb']) < 14:
                    return a if t < 0.5 else b
        return None
    for c in sorted(scelti, key=lambda s: s['quota']):
        altri = [x for x in scelti if x is not c and x['quota'] > c['quota']]
        dove = miscela(c, altri)
        if dove is not None:
            dove['quota'] += c['quota']
            scelti = [x for x in scelti if x is not c]
    scelti = sorted(scelti, key=lambda f: -peso(f))[:n]
    scelti.sort(key=lambda s: -s['quota'])
    return [(tuple(int(round(v)) for v in s['rgb']), float(s['quota'])) for s in scelti]


def hexs(rgb):
    return '#%02X%02X%02X' % rgb


def luminanza(rgb):
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = [f(v / 255) for v in rgb]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrasto(a, b):
    la, lb = luminanza(a), luminanza(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def cmyk(rgb, limite):
    """CMYK indicativo, senza profilo: grigi in solo nero, sostituzione parziale del nero (75%), copertura
    totale limitata. Lo stesso calcolo di Crea copertina, qui senza i colori di casa."""
    if min(rgb) >= 250:
        return (0, 0, 0, 0)
    r, g, b = [v / 255 for v in rgb]
    if max(rgb) - min(rgb) < 8:
        return (0, 0, 0, round((1 - (r + g + b) / 3) * 100))
    c0, m0, y0 = 1 - r, 1 - g, 1 - b
    k = min(c0, m0, y0) * 0.75
    v = [(x - k) / (1 - k) * 100 if k < 1 else 0 for x in (c0, m0, y0)] + [k * 100]
    if sum(v) > limite:
        f = (limite - v[3]) / max(1e-6, sum(v[:3]))
        v = [x * f for x in v[:3]] + [v[3]]
    return tuple(int(round(x)) for x in v)


# ---------------------------------------------------------------- uscite
def ase(percorso, voci, modello):
    """Adobe Swatch Exchange: lo leggono Affinity (Pannello Campioni › Importa palette), InDesign e Illustrator."""
    blocchi = b''
    for nome, valori in voci:
        nm = (nome + '\0').encode('utf-16-be')
        corpo = struct.pack('>H', len(nome) + 1) + nm + modello.encode('ascii') + \
            struct.pack('>' + 'f' * len(valori), *valori) + struct.pack('>H', 2)   # 2 = colore normale
        blocchi += struct.pack('>HI', 1, len(corpo)) + corpo
    with open(percorso, 'wb') as fh:
        fh.write(b'ASEF' + struct.pack('>HHI', 1, 0, len(voci)) + blocchi)


def quota(q):
    return 'meno dell’1%' if q < 0.005 else '%d%%' % round(q * 100)


def carattere(corpo):
    return ImageFont.load_default(size=corpo)


def tavola(img, voci, percorso):
    """La copertina a sinistra, i colori a destra: campione, HEX, RGB, CMYK e quota."""
    anteprima = img.copy()
    anteprima.thumbnail((620, 820))
    riga = 118
    H = max(anteprima.height, riga * len(voci) - 14) + 80
    W = 40 + anteprima.width + 50 + 640
    t = Image.new('RGB', (W, H), (246, 245, 242))
    t.paste(anteprima, (40, 40))
    d = ImageDraw.Draw(t)
    x = 40 + anteprima.width + 50
    f1, f2 = carattere(30), carattere(19)
    for i, v in enumerate(voci):
        y = 40 + i * riga
        d.rectangle((x, y, x + riga - 14, y + riga - 14), fill=v['rgb'], outline=(210, 208, 203))
        tx = x + riga + 10
        d.text((tx, y + 4), v['hex'], font=f1, fill=(28, 28, 26))
        d.text((tx, y + 42), 'RGB %d %d %d   ·   %s della copertina' % (*v['rgb'], quota(v['quota'])),
               font=f2, fill=(90, 90, 86))
        d.text((tx, y + 66), 'CMYK %d %d %d %d (indicativo)' % v['cmyk'], font=f2, fill=(90, 90, 86))
    t.save(percorso, dpi=(144, 144))


def main(args):
    scelte = {}
    if '--scelte' in args:
        i = args.index('--scelte')
        scelte = apri_copertina.scelte_da_testo(args[i + 1] if i + 1 < len(args) else '')
        args = args[:i] + args[i + 2:]
    if not args:
        sys.exit('Scegli nella libreria la copertina (un’immagine o un PDF).')
    try:
        n = int(str(scelte.get('colori', '6')).strip())
    except ValueError:
        n = 6
    n = max(2, min(12, n))
    stampa = scelte.get('stampa', 'pod') if scelte.get('stampa') in STAMPE else 'pod'
    nome_stampa, limite = STAMPE[stampa]
    img, _ = apri_copertina.apri(args[0])
    trovati = colori(img, n)
    voci = []
    for i, (rgb, q) in enumerate(trovati, 1):
        bianco, nero = contrasto((255, 255, 255), rgb), contrasto((29, 29, 27), rgb)
        voci.append({'nome': 'Copertina %d' % i, 'rgb': rgb, 'hex': hexs(rgb), 'quota': q, 'cmyk': cmyk(rgb, limite),
                     'testo': ('bianco', bianco) if bianco >= nero else ('nero', nero)})
    base = os.path.splitext(os.path.abspath(args[0]))[0]
    tavola(img, voci, base + '_palette.png')
    ase(base + '_palette_rgb.ase', [(v['nome'] + ' ' + v['hex'], [c / 255 for c in v['rgb']]) for v in voci], 'RGB ')
    ase(base + '_palette_cmyk.ase', [('%s C%d M%d Y%d K%d' % ((v['nome'],) + v['cmyk']), [c / 100 for c in v['cmyk']])
                                     for v in voci], 'CMYK')
    sep = '─' * 72
    R = ['PALETTE DALLA COPERTINA %s' % VERSIONE, sep, 'File: %s' % os.path.basename(args[0]),
         '%d colori, dal più presente. CMYK per: %s (copertura massima %d%%).' % (len(voci), nome_stampa, limite), '',
         '  %-8s %-13s %-20s %-7s %s' % ('HEX', 'RGB', 'CMYK', 'Quota', 'Testo sopra'), sep]
    for v in voci:
        R.append('  %-8s %-13s %-20s %6s  %s (contrasto %.1f:1)' % (
            v['hex'], '%d %d %d' % v['rgb'], 'C%d M%d Y%d K%d' % v['cmyk'], quota(v['quota']),
            v['testo'][0], v['testo'][1]))
    R += ['', 'CAMPIONI', sep,
          '  %s   per lo schermo e il web' % os.path.basename(base + '_palette_rgb.ase'),
          '  %s  per la stampa' % os.path.basename(base + '_palette_cmyk.ase'),
          '  In InDesign, Illustrator o Affinity: pannello Campioni › importa il file .ase.',
          '  In InDesign: pannello Campioni › menu › Carica campioni.', '',
          'DA CONTROLLARE', sep,
          '  ☐ I CMYK sono indicativi (conversione senza profilo): per i colori importanti chiedi una prova di stampa.',
          '  ☐ «Testo sopra» dice se su quel colore si legge meglio un testo bianco o nero; per un testo piccolo serve',
          '    almeno 4,5:1.']
    with open(base + '_palette.txt', 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(R) + '\n')
    return base + '_palette.png'


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--spec']:
        print(json.dumps(window_spec(), ensure_ascii=False))
        sys.exit(0)
    if a == ['--verifica']:
        print('Palette dalla copertina', VERSIONE)
        sys.exit(0)
    print(main(a))
