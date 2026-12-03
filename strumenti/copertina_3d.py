#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pypdfium2", "pillow", "pdfplumber", "pypdf", "lxml"]
# ///
"""
Copertina 3D – mockup realistici del libro finito, resi con Blender (senza aprirlo).

Uso:  copertina_3d.py COPERTINA.pdf|.jpg|.png [--formato 140x210mm] [--dorso 6.7] [--scene in_piedi,appoggiato,…]
                      [--sfondo auto|sabbia|#RRGGBB|trasparente]
                      [--superficie liscia|lino|intonaco|boucle|legno|rovere|marmo]
                      [--atmosfera minimal|cozy|romance|thriller|horror|fantasy|fantascienza|classici|saggistica|
                                   natura|avventura|ragazzi] [--oggetti atmosfera|nessuno] [--lettore classico|tasti]
                      [--ombre nessuna|finestra|foglie] [--legatura brossura|rigida] [--luce studio|calda|finestra]
                      [--finitura opaca|lucida] [--qualita lampo|bozza|buona|finale]
                      [--immagine fiverr|verticale|tre_quarti|quadrato|storia|pin|link|largo] [--kit si|no]
                      [--uscita CARTELLA]
- la copertina può essere aperta (quarta + dorso + fronte, con o senza abbondanza) o il solo fronte;
  l'abbondanza la riconosce e la toglie da solo; formato e dorso li ricava dalle misure (o li scrivi tu)
- scene: in_piedi (tre quarti, si vede il dorso), dritto (fronte), appoggiato, dall_alto (flat lay), pila,
  fronte_retro (fronte e quarta), dorso (di costa), ebook (lettore accanto al libro), formati (rigida, brossura, ebook)
- salva in «<nome>_3d/»: <scena>.png grande e <scena>.jpg da pubblicare (1280 px di larghezza)
"""
import sys, os, json, re, subprocess, shutil, tempfile, glob, threading
from condivisi import avanzamento

VERSIONE = '0.6'
HERE = os.path.dirname(os.path.abspath(__file__))
MM_PT = 25.4 / 72
SCENE = ['in_piedi', 'dritto', 'appoggiato', 'dall_alto', 'pila', 'fronte_retro', 'dorso', 'ebook', 'formati',
         'aperto', 'aperto_alto', 'aperto_chiuso']
TAVOLOZZA = {
    'sabbia': '#E7DCCB', 'crema': '#F2ECE1', 'salvia': '#B9C5B1', 'ardesia': '#4B5661',
    'terracotta': '#C47A5C', 'blu notte': '#1F2B3B', 'carta da zucchero': '#9FB3C8', 'arancio': '#E9772E',
    'bianco': '#F4F3F0', 'grigio': '#CFCECB', 'grigio caldo': '#A9A39A', 'oliva': '#8E8B6C',
    'argilla': '#B98B73', 'blu polvere': '#7D93A8', 'salvia scura': '#7E8C78', 'carbone': '#2E2F31',
}
# Atmosfere: ognuna è un set coerente di luce (HDRI, temperatura, durezza, forza), superficie e parete, colore
# dello sfondo, ombre, al massimo due elementi naturali e una correzione colore finale. Sempre minimal e sempre
# leggibile: il libro è il soggetto, l'atmosfera sta nell'ambiente. Se un file non c'è, lo script ripiega sul
# successivo o su una tinta unita.
#   oggetti: (tipo, posto); tipo: 'sasso', 'legno' o 'lunare', pescato a caso tra quelli che ci sono nella
#   cartella Oggetti (cambia a ogni scena e a ogni libro); posti: dietro_dx, dietro_sx, lato_dx, lato_sx.
#   Solo sassi e legni: le piante che spuntano dal tessuto o dal legno del piano non sono credibili.
ATMOSFERE = {
    'minimal': dict(nome='Minimal – studio pulito, nessun elemento', hdri=['white_studio_05', 'studio_small_09', 'monochrome_studio_02'],
                    kelvin=5400, durezza='morbida', ombre='nessuna', superficie='liscia', colore=None, oggetti=[],
                    grade=dict(contrasto=1.02, saturazione=1.0, calore=0.0, vignetta=0.04)),
    'cozy': dict(nome='Cozy – lana, legno secco e un sasso, luce calda (narrativa, feel good)',
                 hdri=['lythwood_lounge', 'fireplace', 'brown_photostudio_02', 'wooden_studio_05', 'story_studio_02'], kelvin=4300, durezza='media',
                 ombre='finestra', superficie=['knitted_fleece', 'curly_teddy_natural', 'cotton_jersey'], parete=['beige_wall_001', 'clay_plaster'], colore='#CDB79E',
                 oggetti=[('legno', 'lato_sx'), ('sasso', 'dietro_dx')],
                 grade=dict(contrasto=1.0, saturazione=0.98, calore=0.02, vignetta=0.05, ombre=('#5A3A28', 0.12), luci=('#FFE6C8', 0.05))),
    'romance': dict(nome='Romance – velluto rosa cipria, sassi chiari, ombre di foglie',
                    hdri=['brown_photostudio_07', 'fireplace', 'small_empty_room_3', 'provence_studio', 'story_studio_02'], kelvin=4600, durezza='media',
                    ombre='foglie', superficie=['velour_velvet', 'crepe_satin', 'terlenka'], parete=['white_plaster_02', 'painted_plaster_wall'], colore='#E2C3BB',
                    oggetti=[('sasso', 'lato_dx'), ('sasso', 'dietro_sx')],
                    grade=dict(contrasto=0.98, saturazione=0.97, calore=0.0, vignetta=0.04, ombre=('#6B3B4A', 0.12), luci=('#FFE4E6', 0.05))),
    'thriller': dict(nome='Thriller – sera, veneziane, legno scuro, una roccia',
                     hdri=['unfinished_office_night', 'dresden_station_night', 'monochrome_studio_02'], kelvin=6600, durezza='dura',
                     chiave=1.0, riempimento=0.45, ambiente=0.8, ombre='finestra', superficie=['black_oak_veneer', 'flamed_black_veneer'],
                     parete=['grey_plaster', 'grey_plaster_03'], colore='#4A5059', ombre_sul_libro=0.3,
                     oggetti=[('sasso', 'dietro_sx'), ('sasso', 'lato_dx')],
                     grade=dict(contrasto=1.03, saturazione=0.92, calore=0.0, vignetta=0.06, ombre=('#1E3550', 0.18), luci=('#E8F0F5', 0.03)), esposizione=1.0),
    'horror': dict(nome='Horror – penombra, luce radente, assi consumate, ramo secco',
                   hdri=['castle_zavelstein_cellar'], kelvin=3400, durezza='media', chiave=1.0, riempimento=0.4,
                   ambiente=0.7, luce_el=16, luce_az=20, ombre='nessuna', superficie='dark_wooden_planks',
                   parete=['plaster_grey_04', 'grey_plaster_03'], colore='#3A3532',
                   oggetti=[('legno', 'lato_sx'), ('sasso', 'dietro_dx')],
                   grade=dict(contrasto=1.03, saturazione=0.88, calore=0.0, vignetta=0.08, ombre=('#2B3A2C', 0.2), luci=('#F0E6D0', 0.03)), esposizione=1.0),
    'fantasy': dict(nome='Fantasy – legno antico, corteccia e pietra con licheni, luce dorata tra le foglie',
                    hdri=['pine_attic', 'fireplace', 'wooden_studio_05'], kelvin=3700, durezza='media', ombre='foglie',
                    superficie=['fine_grained_wood', 'brown_leather'], parete=['beige_wall_001', 'patterned_clay_plaster'], colore='#7A6A55',
                    oggetti=[('legno', 'lato_sx'), ('sasso', 'dietro_dx')],
                    grade=dict(contrasto=1.02, saturazione=1.0, calore=0.01, vignetta=0.05, ombre=('#2F3A2A', 0.14), luci=('#FFE2A8', 0.06))),
    'fantascienza': dict(nome='Fantascienza – ardesia, luci di taglio ciano e magenta, rocce lunari',
                         hdri=['neon_photostudio', 'wooden_studio_14'], kelvin=7000, durezza='media', chiave=0.95,
                         riempimento=0.42, ambiente=0.8, ombre='nessuna', superficie='slate_floor',
                         parete=['grey_plaster', 'grey_plaster_03'], colore='#2A3444',
                         controluce=[('#18D6FF', 130, 25, 32), ('#FF3DB8', -130, 25, 15)],
                         oggetti=[('lunare', 'dietro_dx'), ('lunare', 'lato_sx')],
                         grade=dict(contrasto=1.03, saturazione=1.0, calore=0.0, vignetta=0.06, ombre=('#1A2C48', 0.18), luci=('#E6F4FF', 0.04)), esposizione=1.0),
    'classici': dict(nome='Classici e storici – noce, foglia secca e pietra, luce da biblioteca',
                     hdri=['reading_room', 'combination_room', 'brown_photostudio_02', 'photo_studio_london_hall', 'studio_kominka_02'], kelvin=3800, durezza='media',
                     ombre='finestra', superficie=['european_walnut_veneer_04', 'brown_leather'], parete=['beige_wall_001', 'clay_plaster'],
                     colore='#7D6B57',
                     oggetti=[('legno', 'lato_dx'), ('sasso', 'dietro_sx')],
                     grade=dict(contrasto=1.02, saturazione=0.95, calore=0.01, vignetta=0.05, ombre=('#4A3A2A', 0.12), luci=('#FFF0D8', 0.04))),
    'saggistica': dict(nome='Saggistica – rovere chiaro, un sasso piatto, luce del mattino',
                       hdri=['poly_haven_studio', 'white_studio_05', 'studio_small_09', 'ferndale_studio_03', 'monochrome_studio_02'], kelvin=5200,
                       durezza='media', ombre='finestra', superficie=['white_oak_veneer', 'liscia'], parete=['white_plaster_02', 'painted_plaster_wall'],
                       colore='#E4E1DB', oggetti=[('sasso', 'lato_dx')],
                       grade=dict(contrasto=1.02, saturazione=0.98, calore=0.0, vignetta=0.03, ombre=('#3A4048', 0.06))),
    'natura': dict(nome='Natura e memoir – lino, sasso e legno, ombre di foglie',
                   hdri=['brown_photostudio_03', 'photo_studio_loft_hall', 'small_empty_room_3', 'ferndale_studio_03', 'provence_studio'], kelvin=5000,
                   durezza='media', ombre='foglie', superficie='rough_linen', parete=['white_stucco', 'clay_plaster'], colore=None,
                   oggetti=[('sasso', 'lato_sx'), ('legno', 'dietro_dx')],
                   grade=dict(contrasto=1.0, saturazione=0.97, calore=0.0, vignetta=0.04, ombre=('#3A4A35', 0.1), luci=('#FFF6E0', 0.03))),
    'avventura': dict(nome='Avventura e viaggio – roccia e legno di deriva, luce di finestra',
                      hdri=['photo_studio_loft_hall', 'brown_photostudio_02', 'provence_studio', 'studio_kominka_02'], kelvin=4800, durezza='media',
                      ombre='finestra', superficie='oak_veneer_02', parete=['beige_wall_001', 'patterned_clay_plaster'], colore='#B4A387',
                      oggetti=[('sasso', 'lato_sx'), ('legno', 'dietro_dx')],
                      grade=dict(contrasto=1.02, saturazione=1.0, calore=0.0, vignetta=0.05, ombre=('#4A3E2E', 0.1), luci=('#FFEBCB', 0.04))),
    'ragazzi': dict(nome='Ragazzi – pastello morbido, luce allegra, nessun elemento',
                    hdri=['white_home_studio', 'photo_studio_loft_hall', 'studio_small_09'], kelvin=5600,
                    durezza='morbida', ombre='nessuna', superficie='polar_fleece', parete='white_plaster_02',
                    colore=None, pastello=True, oggetti=[],
                    grade=dict(contrasto=1.0, saturazione=1.03, calore=0.01, vignetta=0.03)),
}
PASTELLI = {'pesca': '#F3D3C3', 'cielo': '#CDE3F2', 'limone': '#F6E7A8', 'menta': '#D3ECD8', 'lilla': '#DFD3EE'}

# formati: (larghezza, altezza) della resa grande; PUBBLICA = la misura del JPG pronto da caricare
IMMAGINI = {'fiverr': (3200, 1922),       # Fiverr e Reedsy, 1,66:1 (Fiverr: consigliato 1280×769, max 4000×2416)
            'verticale': (2400, 3000),    # Instagram feed 4:5
            'tre_quarti': (2400, 3200),   # Instagram 3:4 (la griglia del profilo dal 2025)
            'quadrato': (2700, 2700),     # 1:1 (Facebook, marketplace, avatar del negozio)
            'storia': (1800, 3200),       # storie e reel, TikTok 9:16
            'pin': (2000, 3000),          # Pinterest 2:3
            'link': (3200, 1676),         # anteprima link Facebook, LinkedIn, X, sito 1,91:1
            'largo': (3200, 1800)}        # 16:9 (X, YouTube, banner)
PUBBLICA = {'fiverr': (1280, 769), 'verticale': (1080, 1350), 'tre_quarti': (1080, 1440), 'quadrato': (1080, 1080),
            'storia': (1080, 1920), 'pin': (1000, 1500), 'link': (1200, 630), 'largo': (1600, 900)}
KIT_SOCIAL = ['verticale', 'storia', 'link']      # «kit social»: la prima scena anche in questi formati
LUCI = {'studio': 'studio_small_09', 'calda': 'brown_photostudio_02', 'finestra': 'small_empty_room_3',
        'contrasto': 'studio_small_03'}
# formati rifilati comuni (mm): servono a riconoscere abbondanza e larghezza dei piatti
FORMATI = [(140, 210), (148, 210), (150, 210), (135, 205), (120, 190), (110, 180), (130, 200), (160, 230),
           (165, 240), (170, 240), (170, 250), (150, 230), (210, 297), (200, 280), (105, 148),
           (127, 203.2), (133.4, 203.2), (139.7, 215.9), (152.4, 228.6), (156, 234), (177.8, 254), (215.9, 279.4)]


def hex2rgb(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def parse_size(s):
    m = re.match(r'^\s*([\d.,]+)\s*[x×]\s*([\d.,]+)\s*(mm|cm|in|")?\s*$', (s or '').lower())
    if not m:
        return None
    w, h = float(m.group(1).replace(',', '.')), float(m.group(2).replace(',', '.'))
    unit = m.group(3) or ('mm' if w > 30 else 'in')
    k = {'mm': 1, 'cm': 10, 'in': 25.4, '"': 25.4}[unit]
    return w * k, h * k


# ---------------------------------------------------------------- lettura della copertina
def load_cover(path, dpi=450):
    """→ (immagine PIL RGB, larghezza mm, altezza mm)"""
    from PIL import Image
    if path.lower().endswith('.pdf'):
        import pypdfium2 as pdfium
        page = pdfium.PdfDocument(path)[0]
        wpt, hpt = page.get_size()
        img = page.render(scale=dpi / 72).to_pil().convert('RGB')
        return img, wpt * MM_PT, hpt * MM_PT
    img = Image.open(path)
    d = img.info.get('dpi', (300, 300))[0] or 300
    d = d if d >= 100 else 300
    img = img.convert('RGB')
    return img, img.width / d * 25.4, img.height / d * 25.4


def geometria(W, H, formato=None, dorso=None):
    """misure della copertina (mm) → dict con abbondanza, piatto, dorso; tutto quello che si può dedurre"""
    note = []
    if formato:
        w, h = formato
        b = max(0.0, (H - h) / 2)
    else:
        best = None
        for b in (0, 3.0, 3.175, 5.0):
            for fw, fh in FORMATI:
                if abs(H - 2 * b - fh) <= 0.8:
                    for ww in [fw] + [x for x, y in FORMATI if abs(y - fh) < 0.5 and x != fw]:
                        sp = W - 2 * b - 2 * ww
                        if 0 <= sp <= 90 or abs(W - 2 * b - ww) < 1:
                            score = abs(H - 2 * b - fh) + (0 if ww == fw else 2) + (0 if b in (0, 3.175) else 0.3)
                            if best is None or score < best[0]:
                                best = (score, b, ww, fh)
        if best:
            _, b, w, h = best
        else:     # formato sconosciuto: niente abbondanza, il fronte è la metà destra meno un dorso stimato
            b, h = 0.0, H
            w = W / 2 if W > H else W
            note.append('formato non riconosciuto: scrivilo con --formato')
    inner = W - 2 * b
    solo_fronte = inner < w * 1.5
    if solo_fronte:
        sp = dorso if dorso is not None else None
    else:
        sp = dorso if dorso is not None else max(0.0, inner - 2 * w)
    return {'abbondanza': round(b, 3), 'piatto': round(w, 2), 'altezza': round(h, 2),
            'dorso': round(sp, 2) if sp is not None else None, 'solo_fronte': solo_fronte, 'note': note}


def bordo_medio(img, lato):
    from PIL import ImageStat
    w, h = img.size
    box = {'sx': (0, 0, max(2, w // 40), h), 'dx': (w - max(2, w // 40), 0, w, h)}[lato]
    return tuple(int(v) for v in ImageStat.Stat(img.crop(box)).median)


def prepara_avvolgimento(img, Wmm, Hmm, g, pagine=None):
    """→ immagine quarta|dorso|fronte senza abbondanza, e lo spessore usato"""
    from PIL import Image
    px = img.width / Wmm
    b = g['abbondanza']
    crop = img.crop((round(b * px), round(b * px), round(img.width - b * px), round(img.height - b * px)))
    if not g['solo_fronte']:
        return crop, g['dorso']
    # solo il fronte: dorso e quarta del colore del bordo sinistro del fronte
    sp = g['dorso'] if g['dorso'] else (max(3.0, pagine * 0.057) if pagine else 12.0)
    fw = crop.width
    sw = round(sp * px)
    col = bordo_medio(crop, 'sx')
    wrap = Image.new('RGB', (fw * 2 + sw, crop.height), col)
    wrap.paste(crop, (fw + sw, 0))
    return wrap, sp


def _lab(rgb):
    """sRGB 0..1 → CIELAB (D65)"""
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = [lin(c) for c in rgb]
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def sfondo_auto(img, tutte=False):
    """lo sfondo che fa staccare di più il libro senza rubargli la scena. Prova tre strade: un tono della stessa
    famiglia ma più chiaro o più scuro, il tono opposto sulla ruota dei colori (smorzato), un neutro caldo o
    freddo; più la tavolozza. Vince lo stacco netto ma non violento (differenza di colore percepita ~35–55),
    con un fondo poco saturo (un fondo acceso rimbalza sul libro e lo tinge). → codice hex"""
    import colorsys
    from PIL import ImageStat
    small = img.convert('RGB').resize((48, 48))
    # colore dominante pesato sulla saturazione (il colore che si ricorda, non il grigio medio)
    px = [tuple(c / 255 for c in p) for p in (small.get_flattened_data() if hasattr(small, 'get_flattened_data') else small.getdata())]
    pesi = [0.15 + colorsys.rgb_to_hls(*p)[2] * 0.85 for p in px]
    dom = tuple(sum(p[k] * w_ for p, w_ in zip(px, pesi)) / sum(pesi) for k in range(3))
    lum = ImageStat.Stat(small.convert('L')).mean[0] / 255
    h, l, s = colorsys.rgb_to_hls(*dom)
    L1 = _lab(dom)
    cand = {n: hex2rgb(hx) for n, hx in TAVOLOZZA.items() if n not in ('arancio', 'carbone', 'bianco')}
    su = lum < 0.55                          # copertina scura → fondo chiaro, e viceversa
    for nome, (hh, ll, ss) in {
        'stessa famiglia': (h, 0.8 if su else 0.3, min(s, 0.22)),
        'opposto': ((h + 0.5) % 1, 0.74 if su else 0.32, 0.2 if s > 0.15 else 0.1),
        'opposto vicino': ((h + 0.42) % 1, 0.68 if su else 0.38, 0.18),
        'neutro caldo': (0.08, 0.82 if su else 0.3, 0.12),
        'neutro freddo': (0.58, 0.8 if su else 0.28, 0.1),
    }.items():
        cand[nome] = colorsys.hls_to_rgb(hh, ll, ss)
    classifica = []
    for nome, rgb in cand.items():
        L2 = _lab(rgb)
        de = ((L1[0] - L2[0]) ** 2 + (L1[1] - L2[1]) ** 2 + (L1[2] - L2[2]) ** 2) ** 0.5
        croma = (L2[1] ** 2 + L2[2] ** 2) ** 0.5
        score = -abs(de - 45) / 10 - max(0.0, croma - 22) / 6
        score -= abs(L2[0] - L1[0]) < 15 and 1.5 or 0          # serve anche stacco di luminosità
        # a parità di stacco meglio un tono che dialoga con la copertina o un neutro caldo: l'opposto
        # (spesso un blu ardesia) vince solo se stacca davvero meglio, così i fondi non sono tutti uguali
        score += {'stessa famiglia': 0.6, 'neutro caldo': 0.4, 'opposto vicino': 0.15, 'ardesia': -0.6,
                  'blu polvere': -0.5, 'blu notte': -0.4, 'carta da zucchero': -0.3}.get(nome, 0)
        classifica.append((score, nome, rgb, L2))
    classifica.sort(key=lambda t: -t[0])
    scelti = []                                   # i migliori, ma ben diversi tra loro (ΔE > 18)
    for sc_, nome, rgb, L2 in classifica:
        if all(sum((a - b) ** 2 for a, b in zip(L2, s[3])) ** 0.5 > 18 for s in scelti):
            scelti.append((sc_, nome, rgb, L2))
    hx = ['#%02X%02X%02X' % tuple(int(round(c * 255)) for c in s[2]) for s in scelti]
    log_sfondo.append('%s %s' % (scelti[0][1], hx[0]))
    return hx if tutte else hx[0]


log_sfondo = []


def sfondo_pastello(img):
    """per i ragazzi: il pastello che si accorda meglio alla tinta della copertina"""
    import colorsys
    from PIL import ImageStat
    r, g, b = [v / 255 for v in ImageStat.Stat(img.convert('RGB').resize((64, 64))).mean]
    h = colorsys.rgb_to_hls(r, g, b)[0]
    best = min(PASTELLI, key=lambda k: min(abs(colorsys.rgb_to_hls(*hex2rgb(PASTELLI[k]))[0] - h),
                                           1 - abs(colorsys.rgb_to_hls(*hex2rgb(PASTELLI[k]))[0] - h)))
    return best


def esposizione_auto(img):
    """copertine chiare: meno luce (non si slavano); scure: un filo di più"""
    from PIL import ImageStat
    l = ImageStat.Stat(img.convert('L').resize((64, 64))).mean[0] / 255
    return round(1.0 - max(0.0, l - 0.6) * 0.9 + max(0.0, 0.3 - l) * 0.6, 3)


def trova_risorse():
    """cartella con Luci/, Superfici/, Oggetti/ (la cartella 3d accanto agli script)"""
    for d in [os.path.join(HERE, '3d')]:
        if os.path.isdir(os.path.join(d, 'Luci')):
            return d
    return ''


def pagine_aperte(interno, pagina, cartella):
    """la doppia pagina da mostrare aperta: quella chiesta (numero di una delle due pagine) o la più bella
    secondo il Mockup (apertura di capitolo, immagine, note, testo pieno) → (png sinistra, png destra, frazione)"""
    import pypdfium2 as pdfium
    sys.path.insert(0, HERE)
    import controlla_pdf as cp
    import mockup
    tmp, _ = cp.pagine_singole(interno)
    try:
        doc = pdfium.PdfDocument(tmp)
        n = len(doc)
        if pagina:
            sx, dx = mockup.spread_of(max(0, min(n - 1, pagina - 1)))
        else:
            try:
                sx, dx = mockup.choose_spreads(tmp, n, 1)[0]
            except Exception:
                sx, dx = (n // 2 - 1) | 1, ((n // 2 - 1) | 1) + 1
        out = []
        for p in (sx, dx):
            if p is None or p < 0 or p >= n:
                out.append(None)
                continue
            img = mockup.render_page(doc, p, 2600, (255, 255, 255))
            f = os.path.join(cartella, 'pagina_%d.png' % (p + 1))
            img.save(f)
            out.append(f)
        return out[0], out[1], (sx if sx is not None else 0) / max(1, n - 1), (sx, dx)
    finally:
        if tmp != interno:
            os.remove(tmp)


# ---------------------------------------------------------------- finestra
NOMI_SCENE = [('in_piedi', 'In piedi, tre quarti'), ('dritto', 'In piedi, di fronte'), ('dorso', 'Dorsi (tre copie coricate)'),
              ('appoggiato', 'Appoggiato'), ('dall_alto', 'Dall’alto (flat lay)'), ('pila', 'Pila di copie'),
              ('fronte_retro', 'Fronte e quarta'), ('ebook', 'Ebook sul lettore'), ('formati', 'Tutti i formati'),
              ('aperto', 'Aperto (serve l’interno)'), ('aperto_alto', 'Aperto, dall’alto'),
              ('aperto_chiuso', 'Aperto e chiuso')]


def window_spec(path=None, interno=None):
    info = ''
    if path and os.path.exists(path):
        try:
            img, Wmm, Hmm = load_cover(path, dpi=40)
            g = geometria(Wmm, Hmm)
            info = ('Riconosciuto: %s × %s mm%s, dorso %s mm%s' % (
                ('%g' % g['piatto']).replace('.', ','), ('%g' % g['altezza']).replace('.', ','),
                ', abbondanza %s mm tolta' % ('%.1f' % g['abbondanza']).replace('.', ',') if g['abbondanza'] else '',
                ('%.1f' % (g['dorso'] or 0)).replace('.', ','), ' (solo il fronte)' if g['solo_fronte'] else ''))
        except Exception:
            info = ''
    sez = lambda t: {'tipo': 'sezione', 'etichetta': t}
    colori = [['auto', 'Automatico (dall’atmosfera o dalla copertina)']] + [[k, k.capitalize()] for k in TAVOLOZZA] + \
             [['hex', 'Codice hex…'], ['trasparente', 'Trasparente (PNG, solo libro e ombre)']]
    libro_ = [
        sez('Libro'),
        {'tipo': 'info', 'etichetta': info or 'Formato e dorso vengono dalle misure della copertina.'},
        {'etichetta': 'Formato', 'tipo': 'campo', 'chiave': 'formato', 'suggerimento': 'vuoto = riconosciuto',
         'aiuto': 'Solo se quello riconosciuto è sbagliato, es. 140x210mm'},
        {'etichetta': 'Dorso (mm)', 'tipo': 'campo', 'chiave': 'dorso', 'suggerimento': 'vuoto = riconosciuto'},
        {'etichetta': 'Legatura', 'tipo': 'popup', 'chiave': 'legatura',
         'voci': [['brossura', 'Brossura'], ['rigida', 'Copertina rigida']]},
        {'etichetta': 'Finitura', 'tipo': 'popup', 'chiave': 'finitura',
         'voci': [['opaca', 'Opaca (soft touch)'], ['lucida', 'Lucida']]},
        sez('Interno (per il libro aperto)'),
        {'tipo': 'info', 'etichetta': ('Interno: %s' % os.path.basename(interno)) if interno else
         'Nessun interno: per il libro aperto seleziona anche il PDF impaginato.'}] + ([
        {'etichetta': 'Pagina da aprire', 'tipo': 'campo', 'chiave': 'pagina', 'suggerimento': 'vuoto = la scelgo io',
         'aiuto': 'Il numero di una delle due pagine; vuoto: un’apertura di capitolo o una doppia pagina piena'}]
        if interno else [])
    scene_ = [
        sez('Inquadrature'),
        {'etichetta': 'Cosa rendere', 'tipo': 'popup', 'chiave': 'set',
         'voci': [['completo', 'Set completo (scene scelte da me + galleria)'], ['scelte', 'Solo le scene che spunto']],
         'aiuto': 'Set completo: tre quarti, dorsi, pila, fronte e quarta, tutti i formati%s, tre sfondi per la '
                  'prima scena e un’immagine di galleria che le mette insieme' % (', aperto e chiuso' if interno else '')},
        {'etichetta': 'Scene', 'tipo': 'spunte', 'chiave': 'scene', 'voci': NOMI_SCENE,
         'mostra_se': {'chiave': 'set', 'valori': ['scelte']},
         'predefinito': 'in_piedi,dall_alto,pila,fronte_retro,formati',
         'aiuto': '«Tutti i formati» mette insieme rigida, brossura ed ebook'},
        {'etichetta': 'Lettore ebook', 'tipo': 'popup', 'chiave': 'lettore',
         'voci': [['classico', 'Classico (cornice uniforme)'], ['tasti', 'Con i tasti voltapagina']]},
        sez('Immagini'),
        {'etichetta': 'Formato immagine', 'tipo': 'popup', 'chiave': 'immagine',
         'voci': [['fiverr', 'Gallerie di portfolio – orizzontale 1280×769'], ['verticale', 'Instagram feed – 4:5, 1080×1350'],
                  ['tre_quarti', 'Instagram griglia – 3:4, 1080×1440'], ['quadrato', 'Quadrato – 1:1, 1080×1080'],
                  ['storia', 'Storie, reel, TikTok – 9:16, 1080×1920'], ['pin', 'Pinterest – 2:3, 1000×1500'],
                  ['link', 'Anteprima link (Facebook, LinkedIn, X) – 1200×630'], ['largo', 'Largo 16:9 – 1600×900']]},
        {'etichetta': 'Qualità', 'tipo': 'popup', 'chiave': 'qualita',
         'voci': [['finale', 'Finale – la migliore (circa 10 minuti a scena)'],
                  ['buona', 'Buona – pulita e leggera, quando hai fretta (circa 3 minuti)'],
                  ['bozza', 'Bozza – per controllare luci e colori (circa 1 minuto)'],
                  ['lampo', 'Lampo – solo inquadrature, sgranata (circa 20 secondi)']],
         'aiuto': 'Le proposte di sfondo e il kit social si fanno al massimo in qualità Buona'},
        {'etichetta': 'Kit social', 'tipo': 'popup', 'chiave': 'kit',
         'voci': [['no', 'No'], ['si', 'Sì: la prima scena anche in 4:5, 9:16 e anteprima link']],
         'aiuto': 'Con il set completo è sempre incluso'},
    ]
    ambiente_ = [
        sez('Ambiente'),
        {'etichetta': 'Atmosfera', 'tipo': 'popup', 'chiave': 'atmosfera',
         'voci': [[k, v['nome']] for k, v in ATMOSFERE.items()],
         'aiuto': 'Luce, superficie, parete, colore, ombre e oggetti pensati insieme per il genere'},
        {'etichetta': 'Sfondo', 'tipo': 'popup', 'chiave': 'sfondo', 'voci': colori},
        {'etichetta': 'Proposte di sfondo', 'tipo': 'popup', 'chiave': 'varianti',
         'voci': [['1', 'Una (quella scelta)'], ['3', 'Tre colori diversi per la prima scena']],
         'aiuto': 'Con il set completo sono sempre tre', 'mostra_se': {'chiave': 'sfondo', 'non': ['trasparente']}},
        {'etichetta': 'Codice hex', 'tipo': 'campo', 'chiave': 'hex', 'suggerimento': 'es. #E7DCCB',
         'mostra_se': {'chiave': 'sfondo', 'valori': ['hex']}},
        {'etichetta': 'Superficie', 'tipo': 'popup', 'chiave': 'superficie',
         'voci': [['atmosfera', 'Quella dell’atmosfera'], ['liscia', 'Cartoncino fotografico (liscio)'],
                  ['lino', 'Lino'], ['boucle', 'Bouclé'], ['velour_velvet', 'Velluto'],
                  ['knitted_fleece', 'Maglia'], ['curly_teddy_natural', 'Teddy'], ['crepe_satin', 'Raso'], ['intonaco', 'Intonaco'], ['white_oak_veneer', 'Rovere chiaro'],
                  ['legno', 'Legno chiaro'], ['european_walnut_veneer_04', 'Noce'], ['black_oak_veneer', 'Legno scuro'],
                  ['marmo', 'Marmo crema'], ['grey_cartago_03', 'Marmo grigio'], ['slate_floor', 'Ardesia'],
                  ['terrazzo_tiles', 'Terrazzo'], ['brown_leather', 'Pelle']],
         'mostra_se': {'chiave': 'sfondo', 'non': ['trasparente']}},
        {'etichetta': 'Ombre', 'tipo': 'popup', 'chiave': 'ombre',
         'voci': [['atmosfera', 'Quelle dell’atmosfera'], ['nessuna', 'Nessuna (luce morbida)'],
                  ['finestra', 'Finestra (veneziane)'], ['foglie', 'Foglie (rametti fuori campo)']]},
        {'etichetta': 'Elementi di scena', 'tipo': 'popup', 'chiave': 'oggetti',
         'voci': [['atmosfera', 'Sassi e legni dell’atmosfera (scelti a caso)'],
                  ['nessuno', 'Nessuno, solo il libro']],
         'mostra_se': {'chiave': 'sfondo', 'non': ['trasparente']}},
    ]
    return {'titolo': 'Copertina 3D %s' % VERSIONE, 'bottone': 'Crea mockup',
            'testo': 'Mockup realistici del libro finito, resi con Blender: controlla le schede e premi Crea mockup.',
            'schede': [{'titolo': 'Libro', 'righe': libro_},
                       {'titolo': 'Scene e immagini', 'righe': scene_},
                       {'titolo': 'Atmosfera', 'righe': ambiente_}]}


def da_finestra(text):
    kv = dict(x.split('=', 1) for x in (text or '').split('\t') if '=' in x)
    if kv.get('sfondo') == 'hex':
        kv['sfondo'] = kv.get('hex', '').strip() or 'auto'
    kv.pop('hex', None)
    out = []
    for k, v in kv.items():
        if v.strip():
            out += ['--' + k, v.strip()]
    return out


# ---------------------------------------------------------------- Blender
def trova_blender():
    # il Blender scelto da Pecia (Impostazioni › Componenti): ha la precedenza su tutto
    scelto = os.environ.get('PECIA_BLENDER', '')
    if scelto and os.path.isfile(scelto):
        return scelto
    for p in ['/Applications/Blender.app/Contents/MacOS/Blender',
              os.path.expanduser('~/Applications/Blender.app/Contents/MacOS/Blender')]:
        if os.path.exists(p):
            return p
    for p in sorted(glob.glob('/Applications/Blender*.app/Contents/MacOS/Blender'), reverse=True):
        return p
    return shutil.which('blender')


def trova_luci():
    r = trova_risorse()
    return os.path.join(r, 'Luci') if r else None


def ritocco(png, trasparente, grade=None):
    """come una foto: correzione colore dell'atmosfera, alone leggero sulle luci, vignettatura e grana finissima
    (sullo sfondo trasparente niente)"""
    from PIL import Image, ImageChops, ImageFilter, ImageEnhance
    import random
    im = Image.open(png)
    if trasparente:
        return im
    g = dict(contrasto=1.0, saturazione=1.0, calore=0.0, vignetta=0.06)
    g.update(grade or {})
    im = im.convert('RGB')
    w, h = im.size
    if g['contrasto'] != 1.0:
        im = ImageEnhance.Contrast(im).enhance(g['contrasto'])
    if g['saturazione'] != 1.0:
        im = ImageEnhance.Color(im).enhance(g['saturazione'])
    if g['calore']:
        k = g['calore'] * 0.5
        r, gg, b = im.split()
        r = r.point(lambda v: min(255, int(v * (1 + k))))
        b = b.point(lambda v: min(255, int(v * (1 - k))))
        im = Image.merge('RGB', (r, gg, b))
    # viraggio: l'atmosfera sta nella tinta (ombre e luci), non nel buio o nella luce sparata
    for chiave, peso in (('ombre', lambda v: int(((255 - v) / 255) ** 1.6 * 255)),
                         ('luci', lambda v: int((v / 255) ** 1.6 * 255))):
        if g.get(chiave):
            hx, forza = g[chiave]
            col = [int(hx.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            lum = 0.2126 * col[0] + 0.7152 * col[1] + 0.0722 * col[2]
            gain = [c / max(lum, 1e-3) for c in col]          # solo la tinta, non la luminosità
            tinto = Image.merge('RGB', [ch.point(lambda v, k=k: min(255, int(v * k)))
                                        for ch, k in zip(im.split(), gain)])
            maschera = im.convert('L').point(peso).point(lambda v, f=forza * 2.5: min(255, int(v * f)))
            im = Image.composite(tinto, im, maschera)
    # alone (halation) sulle luci più forti: come una lente vera
    luci = im.convert('L').point(lambda v: 255 if v > 246 else 0).filter(ImageFilter.GaussianBlur(w / 160))
    im = ImageChops.add(im, Image.merge('RGB', [luci.point(lambda v: int(v * 0.05))] * 3))
    # vignettatura
    m = Image.radial_gradient('L').resize((w, h), Image.BILINEAR)
    m = m.point(lambda v: 255 - int(v * g['vignetta']))
    im = ImageChops.multiply(im, Image.merge('RGB', (m, m, m)))
    # grana: rumore grigio a bassa intensità
    random.seed(7)
    n = Image.effect_noise((w // 2, h // 2), 18).resize((w, h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(0.4))
    n = n.point(lambda v: 128 + (v - 128) // 11)
    im = ImageChops.add(im, Image.merge('RGB', (n, n, n)), 1.0, -128)
    im.save(png)
    return im


def galleria(finite, ordine, fondo, dest, W=3200, H=1922):
    """un'immagine sola con tre scene: la prima a sinistra grande, altre due impilate a destra, separate da un
    filo del colore di fondo (così regge anche come copertina del gig)"""
    from PIL import Image
    gap = 24
    pref = ['in_piedi', 'dorso', 'pila', 'formati', 'aperto_chiuso', 'fronte_retro']
    sc = sorted(ordine, key=lambda s: pref.index(s) if s in pref else 99)[:3]

    def riempi(im, w, h):
        im = im.convert('RGB')
        r = max(w / im.width, h / im.height)
        im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
        x, y = (im.width - w) // 2, (im.height - h) // 2
        return im.crop((x, y, x + w, y + h))
    wl = round((W - gap) * 0.62)
    # il filo tra le immagini prende il colore vero del fondo reso (non quello nominale)
    angolo = finite[sc[0]].convert('RGB').resize((40, 24)).crop((0, 0, 6, 6)).resize((1, 1), Image.BOX)
    tela = Image.new('RGB', (W, H), angolo.getpixel((0, 0)))
    tela.paste(riempi(finite[sc[0]], wl, H), (0, 0))
    hr = (H - gap) // 2
    tela.paste(riempi(finite[sc[1]], W - wl - gap, hr), (wl + gap, 0))
    tela.paste(riempi(finite[sc[2]], W - wl - gap, H - hr - gap), (wl + gap, hr + gap))
    tela.save(dest, quality=92)


def main(args):
    avanzamento.passo(0, 0, 'Lettura della copertina')
    opts = {'formato': '', 'dorso': '', 'pagine': '', 'scene': 'in_piedi,dritto,appoggiato,pila',
            'sfondo': 'auto', 'superficie': 'atmosfera', 'ombre': 'atmosfera', 'legatura': 'brossura', 'luce': '',
            'finitura': 'opaca', 'qualita': 'finale', 'uscita': '', 'immagine': 'fiverr', 'esposizione': '1',
            'carta': 'avorio', 'oggetti': 'atmosfera', 'lettore': 'classico', 'atmosfera': 'minimal',
            'interno': '', 'pagina': '', 'set': 'scelte', 'varianti': '1', 'kit': 'no'}
    if '--scelte' in args:
        i = args.index('--scelte')
        args = args[:i] + da_finestra(args[i + 1] if i + 1 < len(args) else '') + args[i + 2:]
    files, i = [], 0
    while i < len(args):
        a = args[i]
        if a.startswith('--') and a[2:] in opts and i + 1 < len(args):
            opts[a[2:]] = args[i + 1]
            i += 2
            continue
        files.append(a)
        i += 1
    if not files:
        sys.exit(__doc__)
    def pagine_pdf(f):
        try:
            import pypdfium2 as pdfium
            return len(pdfium.PdfDocument(f)) if f.lower().endswith('.pdf') else 1
        except Exception:
            return 1
    files = [os.path.abspath(f) for f in files]
    interni = [f for f in files if pagine_pdf(f) > 4]
    copertine = [f for f in files if f not in interni]
    if interni and not opts['interno']:
        opts['interno'] = interni[0]
    if not copertine:
        sys.exit('Manca la copertina: seleziona anche la copertina (PDF di una pagina o immagine).')
    src = copertine[0]
    img, Wmm, Hmm = load_cover(src)
    fmt = parse_size(opts['formato']) if opts['formato'] else None
    dorso = float(opts['dorso'].replace(',', '.')) if opts['dorso'].strip() else None
    pagine = int(re.sub(r'\D', '', opts['pagine'])) if re.search(r'\d', opts['pagine']) else None
    g = geometria(Wmm, Hmm, fmt, dorso)
    wrap, sp = prepara_avvolgimento(img, Wmm, Hmm, g, pagine)
    base = os.path.splitext(src)[0]
    out = opts['uscita'] or base + '_3d'
    os.makedirs(out, exist_ok=True)
    work = tempfile.mkdtemp(prefix='cop3d_')
    tex = os.path.join(work, 'avvolgimento.png')
    wrap.save(tex)
    # il fronte da solo (schermo del lettore ebook)
    px = wrap.width / (2 * g['piatto'] + sp)
    fronte = wrap.crop((round(wrap.width - g['piatto'] * px), 0, wrap.width, wrap.height))
    ftex = os.path.join(work, 'fronte.png')
    fronte.save(ftex)
    if opts['set'] == 'completo':
        opts['scene'] = 'in_piedi,dorso,pila,fronte_retro,formati' + (
            ',aperto_chiuso' if opts['interno'] and os.path.exists(opts['interno']) else '')
        opts['varianti'] = '3'
        opts['kit'] = 'si'
    mood = dict(ATMOSFERE.get(opts['atmosfera'], ATMOSFERE['minimal']))
    sf = opts['sfondo'].strip().lower()
    if sf in ('auto', 'automatico', ''):
        if mood.get('pastello'):
            scelto = PASTELLI[sfondo_pastello(fronte)]
        else:
            scelto = mood.get('colore') or sfondo_auto(fronte)
            # il colore dell'atmosfera cede il passo se la copertina gli somiglia troppo (libro che sparisce)
            if mood.get('colore'):
                from PIL import ImageStat
                med = [c / 255 for c in ImageStat.Stat(fronte.convert('RGB').resize((32, 32))).mean]
                # stessa tinta dell'atmosfera, ma più scura (copertina chiara) o più chiara finché il libro stacca
                import colorsys
                h_, l_, s_ = colorsys.rgb_to_hls(*hex2rgb(scelto))
                su_ = _lab(med)[0] < _lab(hex2rgb(scelto))[0]
                for _ in range(12):
                    rgb_ = colorsys.hls_to_rgb(h_, l_, s_)
                    if sum((a - b) ** 2 for a, b in zip(_lab(med), _lab(rgb_))) ** 0.5 >= 24:
                        break
                    l_ = min(0.9, l_ + 0.04) if su_ else max(0.12, l_ - 0.04)
                scelto = '#%02X%02X%02X' % tuple(int(round(c * 255)) for c in rgb_)
    else:
        scelto = sf
    # varietà: superficie, parete e luce dell'atmosfera pescate tra quelle presenti nella cartella, sempre le
    # stesse per uno stesso libro (tutte le sue scene coerenti), diverse da un libro all'altro
    import random as _r
    rnd = _r.Random(os.path.basename(src))
    ris_ = trova_risorse() or ''
    ALIAS_ = {'lino': 'rough_linen', 'intonaco': 'rough_concrete', 'legno': 'plywood', 'rovere': 'oak_veneer_02',
              'marmo': 'marble_01', 'boucle': 'wool_boucle'}

    def presenti(lista, cartella):
        lista = lista if isinstance(lista, (list, tuple)) else [lista]
        ok = [x for x in lista if x == 'liscia' or glob.glob(os.path.join(ris_, cartella, ALIAS_.get(x, x) + '*'))]
        return ok or list(lista)
    mood['superficie'] = rnd.choice(presenti(mood['superficie'], 'Superfici'))
    if mood.get('parete'):
        mood['parete'] = rnd.choice(presenti(mood['parete'], 'Superfici'))
    superficie = mood['superficie'] if opts['superficie'] in ('atmosfera', '') else opts['superficie']
    ombre = mood['ombre'] if opts['ombre'] in ('atmosfera', '') else opts['ombre']
    aperte, fraz, coppia = None, 0.5, None
    if opts['interno'] and os.path.exists(opts['interno']):
        pag = int(re.sub(r'\D', '', opts['pagina'])) if re.search(r'\d', opts['pagina']) else None
        a, b, fraz, coppia = pagine_aperte(opts['interno'], pag, work)
        aperte = [a, b]
    job = {
        'pagine_aperte': aperte, 'frazione_aperta': fraz,
        'texture': tex, 'fronte': ftex, 'piatto_mm': g['piatto'], 'altezza_mm': g['altezza'], 'dorso_mm': sp,
        'solo_fronte': g['solo_fronte'], 'scene': [s.strip() for s in opts['scene'].split(',') if s.strip() in SCENE],
        'sfondo': None if scelto == 'trasparente' else hex2rgb(scelto if scelto.startswith('#') else
                                                              TAVOLOZZA.get(scelto, '#E7DCCB')),
        'superficie': superficie, 'ombre': ombre, 'legatura': opts['legatura'], 'mood': mood,
        'luce': None, 'luce_nome': opts['luce'], 'finitura': opts['finitura'], 'qualita': opts['qualita'],
        'esposizione': float(opts['esposizione'].replace(',', '.') or 1) * esposizione_auto(fronte)
                       * mood.get('esposizione', 1.0),
        'carta': opts['carta'], 'oggetti': opts['oggetti'], 'lettore': opts['lettore'],
        'risorse': trova_risorse(), 'uscita': out,
        'seme': sum(ord(ch) for ch in os.path.basename(src)),   # elementi diversi da libro a libro
        'risoluzione': list(IMMAGINI.get(opts['immagine'], IMMAGINI['fiverr'])),
    }
    luci = trova_luci()
    if luci:
        nomi = ([LUCI.get(opts['luce'], opts['luce'])] if opts.get('luce') not in ('', 'atmosfera', None) else []) \
            + sorted(mood.get('hdri', []), key=lambda n: rnd.random()) + ['studio_small_09']
        for nome in nomi:
            c = sorted(glob.glob(os.path.join(luci, nome + '*.hdr')) + glob.glob(os.path.join(luci, nome + '*.exr')))
            if c:
                job['luce'] = c[0]
                break
    R = ['COPERTINA 3D – %s' % os.path.basename(src),
         'copertina %.1f × %.1f mm → abbondanza %.2f mm, piatto %.1f × %.1f mm, dorso %.2f mm%s'
         % (Wmm, Hmm, g['abbondanza'], g['piatto'], g['altezza'], sp, ' (solo fronte: dorso e quarta a tinta unita)'
            if g['solo_fronte'] else ''),
         'luce: %s' % (os.path.basename(job['luce']) if job['luce'] else 'nessuna HDRI trovata: luci di studio interne'),
         'atmosfera: %s · sfondo: %s · superficie: %s · parete: %s · ombre: %s · oggetti: %s' % (
             opts['atmosfera'], scelto, superficie, mood.get('parete') or '–', ombre, opts['oggetti']),
         'legatura: %s · finitura: %s · esposizione %.2f' % (opts['legatura'], opts['finitura'], job['esposizione']),
         'scene: %s' % ', '.join(job['scene'])] + g['note'] + \
        (['interno: %s, pagine aperte %s e %s' % (os.path.basename(opts['interno']),
                                                 *[str(p + 1) if p is not None else '–' for p in coppia])]
         if coppia else [])
    bl = trova_blender()
    if not bl:
        sys.exit('Non trovo Blender. In Pecia: Impostazioni › Componenti › Blender › Scarica e installa (oppure Trova… se ce l’hai già).')
    script = os.path.join(HERE, 'copertina_3d_blender.py')

    # Blender 5 scrive i campioni («Sample 12/128») solo con --log-level info; il 4 li scrive da sé
    try:
        vb = subprocess.run([bl, '--version'], capture_output=True, text=True, timeout=60).stdout
        nuovo = int(re.search(r'Blender (\d+)', vb).group(1)) >= 5
    except Exception:
        nuovo = False
    CAMPIONE = re.compile(r'Sample (\d+)\s*/\s*(\d+)')

    def blender(j, cartella, nome_log, fase=''):
        """Avvia Blender e ne legge l'uscita mentre lavora, per l'avanzamento (fase: «Altre proposte…»)."""
        jp_ = os.path.join(work, nome_log + '.json')
        j = dict(j, uscita=cartella)
        json.dump(j, open(jp_, 'w'), indent=1)
        p = subprocess.Popen([bl, '-b', '--factory-startup'] + (['--log-level', 'info'] if nuovo else [])
                             + ['--python', script, '--', jp_],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors='replace')
        errori = []
        lettore = threading.Thread(target=lambda: errori.append(p.stderr.read()), daemon=True)
        lettore.start()
        righe, scene, n = [], j['scene'], 0
        for riga in p.stdout:
            m = CAMPIONE.search(riga)
            if m:
                fatti, tot = int(m.group(1)), int(m.group(2))
                if tot:
                    n = max(n, 1)
                    quale = 'Scena %d di %d' % (n, len(scene)) if len(scene) > 1 else 'Disegno'
                    avanzamento.passo((n - 1) * tot + fatti, len(scene) * tot,
                                      '%s%s · campione %d di %d' % (fase, quale, fatti, tot))
                continue                    # i campioni non vanno nel registro (sarebbero migliaia di righe)
            if '| Fra:' in riga or '| Fra :' in riga:
                continue
            righe.append(riga)
            if riga.startswith('[copertina3d] rendo'):
                n += 1
                avanzamento.passo(n - 1, len(scene), '%sResa della scena%s' % (
                    fase, ' %d di %d' % (n, len(scene)) if len(scene) > 1 else ''))
        p.wait()
        lettore.join()
        open(os.path.join(out, '_%s.log' % nome_log), 'w').write(''.join(righe) + ''.join(errori))

    from PIL import Image

    def finisci(png, base, formato=None):
        im = ritocco(png, job['sfondo'] is None, job['mood'].get('grade'))
        pw, ph = PUBBLICA.get(formato or opts['immagine'], (1280, 0))
        small = im.resize((pw, ph or round(pw * im.height / im.width)), Image.LANCZOS)
        if job['sfondo'] is None:
            small.save(base + '_piccolo.png')
        else:
            small.convert('RGB').save(base + '.jpg', quality=92)
            if (formato or opts['immagine']) == 'fiverr':     # Fiverr accetta fino a 4000 px ma 5 MB: il PNG pesa troppo
                im.convert('RGB').save(base + '_grande.jpg', quality=90)
        return im

    # le rese in più (sfondi, kit social) servono a scegliere o a pubblicare in piccolo: al massimo qualità Buona
    LEGGERA = opts['qualita'] if opts['qualita'] in ('lampo', 'bozza', 'buona') else 'buona'

    avanzamento.passo(0, 0, 'Preparazione della scena')
    blender(job, out, 'blender')
    avanzamento.passo(0, 0, 'Salvataggio delle immagini')
    fatte, finite = [], {}
    for s in job['scene']:
        png = os.path.join(out, s + '.png')
        if os.path.exists(png):
            fatte.append(s)
            finite[s] = finisci(png, os.path.join(out, s))
    # altre proposte di sfondo per la prima scena (colori ben diversi dal primo)
    varianti = []
    if opts['varianti'] == '3' and job['sfondo'] is not None and fatte:
        altri = [h for h in sfondo_auto(fronte, tutte=True) + [mood.get('colore') or '']
                 if h and h.upper() != scelto.upper()]
        if not scelto.startswith('#'):
            scelto = TAVOLOZZA.get(scelto, '#E7DCCB')
        L0 = _lab(hex2rgb(scelto))
        dist = [h for h in altri if sum((a - b) ** 2 for a, b in zip(_lab(hex2rgb(h)), L0)) ** 0.5 > 15]
        for k, hx in enumerate(dist[:2], 2):
            tmp = os.path.join(work, 'var%d' % k)
            os.makedirs(tmp, exist_ok=True)
            blender(dict(job, scene=[fatte[0]], sfondo=hex2rgb(hx), qualita=LEGGERA), tmp, 'blender_sfondo_%d' % k,
                    'Altro sfondo %d di %d · ' % (k - 1, len(dist[:2])))
            png = os.path.join(tmp, fatte[0] + '.png')
            if os.path.exists(png):
                base = os.path.join(out, '%s – sfondo %d %s' % (fatte[0], k, hx.lstrip('#')))
                shutil.move(png, base + '.png')
                finisci(base + '.png', base)
                varianti.append(hx)
        R.append('altre proposte di sfondo: %s' % (', '.join(varianti) or 'nessuna'))
    # kit social: la prima scena rifatta (inquadratura compresa) nei formati dei social
    if opts['kit'] == 'si' and fatte:
        kit = []
        for fm in KIT_SOCIAL:
            if fm == opts['immagine']:
                continue
            tmp = os.path.join(work, 'kit_' + fm)
            os.makedirs(tmp, exist_ok=True)
            blender(dict(job, scene=[fatte[0]], risoluzione=list(IMMAGINI[fm]), qualita=LEGGERA), tmp, 'blender_kit_' + fm,
                    'Kit social, %s · ' % fm)
            png = os.path.join(tmp, fatte[0] + '.png')
            if os.path.exists(png):
                base = os.path.join(out, '%s – %s %dx%d' % ((fatte[0], fm) + PUBBLICA[fm]))
                shutil.move(png, base + '.png')
                finisci(base + '.png', base, fm)
                kit.append(fm)
        R.append('kit social: %s' % (', '.join(kit) or 'nessuno'))
    # immagine di galleria (1,66:1, come le gallerie di Fiverr e Reedsy): la prima scena grande, due accanto
    if opts['set'] == 'completo' and job['sfondo'] is not None and len(finite) >= 3:
        try:
            galleria(finite, fatte, scelto, os.path.join(out, 'galleria.jpg'))
            R.append('galleria: galleria.jpg')
        except Exception as e:
            R.append('galleria non riuscita: %s' % e)
    R.append('rese: %s' % (', '.join(fatte) or 'nessuna – guarda _blender.log'))
    R.append('Copertina 3D %s' % VERSIONE)
    open(os.path.join(out, '_misure.txt'), 'w').write('\n'.join(R) + '\n')
    shutil.rmtree(work, ignore_errors=True)
    print('\n'.join(R), file=sys.stderr)
    if not fatte:
        sys.exit('Blender non ha reso nessuna immagine: guarda %s' % os.path.join(out, '_blender.log'))
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--spec':
        import json as _j
        cop, intr = None, None
        for f in a[1:]:
            try:
                import pypdfium2 as _p
                n = len(_p.PdfDocument(f)) if f.lower().endswith('.pdf') else 1
            except Exception:
                n = 1
            if n > 4:
                intr = intr or f
            else:
                cop = cop or f
        print(_j.dumps(window_spec(cop, intr), ensure_ascii=False))
        sys.exit(0)
    if a == ['--verifica']:
        print('Copertina 3D', VERSIONE, trova_blender() or 'Blender non trovato')
        sys.exit(0)
    print(main(a))
