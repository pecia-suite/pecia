#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pypdfium2", "pdfplumber", "pypdf", "lxml", "pillow"]
# ///
"""
Mockup – griglia 2×2 di doppie pagine viste dall'alto, dal PDF impaginato (per presentare il libro: portfolio, negozi, social).

Uso:  mockup.py LIBRO.pdf [--doppie 1|2|4] [--pagine 8,20,42,60] [--sfondo sabbia|#RRGGBB]
                 [--formato fiverr|quadrato|verticale] [--carta avorio|bianca]
                 [--ombra morbida|marcata|nessuna] [--inclinazione 0|1]
                 [--copertina grigio|antracite|chiara|brossura]
- senza --pagine sceglie da solo doppie pagine diverse: apertura di capitolo, pagina con immagine,
  pagina con note, testo pieno
- salva accanto al PDF «<nome>_mockup_<doppie>_<formato>.png» (grande) e «….jpg» (misura da pubblicare)
L'ultima riga stampata è il percorso del PNG.
"""
import sys, os, re, random, bisect, collections
import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFilter, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import controlla_pdf as cp
from condivisi import avanzamento

VERSIONE = '1.9'
FORMATI = {  # immagine grande (PNG) e piccola (JPG)
    'fiverr': ((4000, 2403), (1280, 769)),       # gallerie di Fiverr e Reedsy: massimo e misura consigliata
    'quadrato': ((3000, 3000), (1080, 1080)),    # portfolio, Instagram
    'verticale': ((2400, 3000), (1080, 1350)),   # 4:5, Instagram e Behance
}
CARTE = {'avorio': (252, 250, 244), 'bianca': (253, 253, 251)}
OMBRE = {'morbida': (0.42, 40, 70), 'marcata': (0.62, 30, 40), 'nessuna': None}  # opacità, sfocatura, spostamento
TAVOLOZZA = {
    'sabbia': '#E7DCCB', 'crema': '#F2ECE1', 'salvia': '#B9C5B1', 'ardesia': '#4B5661',
    'terracotta': '#C47A5C', 'blu notte': '#1F2B3B', 'carta da zucchero': '#9FB3C8', 'arancio': '#E9772E',
}
PAPER = CARTE['avorio']


def hex2rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------------- scelta delle doppie pagine
def spread_of(p):
    """p 0-based → (sinistra, destra) 0-based; la pagina 1 è una destra da sola"""
    one = p + 1
    left = one if one % 2 == 0 else one - 1
    return (left - 1, left) if left >= 1 else (None, 0)


def choose_spreads(path, n_pages, count=4):
    pdfp, pages, body, note_size = cp.read_pdf(path)
    lines, refs, nums = cp.classify(pages, body, note_size)
    by_page = collections.defaultdict(list)
    for ln in lines:
        by_page[ln.page].append(ln)
    info = {}
    for p in range(n_pages):
        pg = pages[p]
        ls = by_page.get(p, [])
        text = [l for l in ls if l.kind == 'testo']
        area = sum((im['x1'] - im['x0']) * (im['bottom'] - im['top']) for im in pg['images'])
        info[p] = {
            'lines': len([l for l in text if abs(l.size - body) < 0.3]),
            'title': any(l.size >= body * 1.15 for l in text),
            'image': area / (pg['width'] * pg['height']) if pg['images'] else 0,
            'notes': len([l for l in ls if l.kind == 'nota']),
            'empty': not pg['words'] and not pg['images'],
        }
    spreads = []
    for left in range(1, n_pages - 1, 2):
        L, R = info.get(left), info.get(left + 1)
        if not L or not R or L['empty'] or R['empty']:
            continue
        spreads.append((left, left + 1))
    if not spreads:
        return [(p, p + 1) if p + 1 < n_pages else (p - 1, p) for p in range(1, min(n_pages, 9), 2)][:count]
    full = lambda p: info[p]['lines'] >= 18
    cand = {
        'capitolo': [s for s in spreads if info[s[1]]['title'] and info[s[1]]['lines'] >= 6 and info[s[0]]['lines'] >= 6],
        'immagine': sorted([s for s in spreads if max(info[s[0]]['image'], info[s[1]]['image']) > 0.12],
                           key=lambda s: -(info[s[0]]['lines'] + info[s[1]]['lines'])),
        'note': sorted([s for s in spreads if info[s[0]]['notes'] and info[s[1]]['notes']],
                       key=lambda s: -(info[s[0]]['notes'] + info[s[1]]['notes'])),
        'testo': [s for s in spreads if full(s[0]) and full(s[1]) and not info[s[0]]['image'] and not info[s[1]]['image']],
    }
    chosen = []
    for k in ('capitolo', 'immagine', 'note', 'testo'):
        for s in cand[k]:
            if s not in chosen and all(abs(s[0] - c[0]) > 6 for c in chosen):
                chosen.append(s)
                break
    rest = [s for s in spreads if s not in chosen]
    random.Random(len(spreads)).shuffle(rest)
    chosen = chosen[:count]
    while len(chosen) < count and rest:
        chosen.append(rest.pop())
    return sorted(chosen)


# ---------------------------------------------------------------- disegno
def render_page(pdf, p, h_px, paper):
    if p is None or p < 0 or p >= len(pdf):
        return None
    page = pdf[p]
    pw, ph = page.get_size()
    img = page.render(scale=h_px / ph).to_pil().convert('RGB')
    img = img.point(lambda v: int(30 + v * 0.882))  # l'inchiostro stampato non è nero assoluto
    img = img.filter(ImageFilter.GaussianBlur(max(0.3, h_px / 4500)))  # stampa, non schermo
    img = ImageChops.multiply(img, Image.new('RGB', img.size, paper))
    return ImageChops.multiply(img, mottle(img.size, 0.012, seed=p))


def mottle(size, amount, seed=0, cells=(9, 13)):
    """irregolarità di tono a bassa frequenza (carta, luce non perfettamente uniforme)"""
    rnd = random.Random(seed)
    small = Image.new('L', cells)
    for y in range(cells[1]):
        for x in range(cells[0]):
            small.putpixel((x, y), int(255 * (1 - amount * rnd.random())))
    m = small.resize(size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(max(size) / 40))
    return Image.merge('RGB', (m, m, m))


def round_corners(img, r):
    """angoli della pagina appena arrotondati, come la carta vera"""
    img = img.convert('RGBA')
    S = 3
    m = Image.new('L', (img.width * S, img.height * S), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, img.width * S - 1, img.height * S - 1], radius=r * S, fill=255)
    img.putalpha(m.resize(img.size, Image.LANCZOS))
    return img


def page_edges(img, side):
    """i bordi liberi della pagina (esterno, sopra, sotto) prendono un filo d'ombra"""
    w, h = img.size
    ex, ey = max(4, int(w * 0.035)), max(3, int(h * 0.022))
    def fx(t):
        X = t * w
        d = (w - X) if side == 'right' else X      # distanza dal bordo esterno
        return 1.0 - 0.025 * (1 - smooth(d / ex))
    def fy(t):
        Y = t * h
        d = min(Y, h - Y)
        return 1.0 - 0.018 * (1 - smooth(d / ey))
    gx = gradient_row(w, fx).resize((w, h))
    gy = gradient_row(h, fy).resize((h, w)).transpose(Image.ROTATE_270).transpose(Image.FLIP_LEFT_RIGHT).resize((w, h))
    g = ImageChops.multiply(gx, gy)
    out = ImageChops.multiply(img.convert('RGB'), Image.merge('RGB', (g, g, g)))
    if img.mode == 'RGBA':
        out.putalpha(img.split()[3])
    return out


# ---- libro aperto visto dall'alto, alla maniera di una foto da studio
COPERTINE = {'grigio': (122, 118, 112), 'antracite': (62, 60, 58), 'chiara': (205, 200, 191), 'brossura': None}
CURVE, ANGLE, PINCH = 0.10, 0.30, 0.0   # curvatura appena accennata verso la piega


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def gradient_row(w, fn):
    """riga di grigi (0-255) da una funzione 0..1 → luminosità"""
    row = Image.new('L', (w, 1))
    for x in range(w):
        row.putpixel((x, 0), max(0, min(255, int(round(255 * fn((x + 0.5) / w))))))
    return row


def warp_right(img):
    """curvatura leggera vicino alla piega (a sinistra): il testo si stringe appena, i bordi restano quasi dritti"""
    import math
    w, h = img.size
    R = CURVE / ANGLE
    N = 300
    xs, zs = [], []
    for i in range(N + 1):
        u = i / N
        if u < CURVE:
            a_ = (CURVE - u) / R
            xs.append(CURVE - R * math.sin(a_))
            zs.append(R * (1 - math.cos(a_)))
        else:
            xs.append(u)
            zs.append(0.0)
    x0, zmax = xs[0], max(zs) or 1
    xs = [(x - x0) / (1 - x0) for x in xs]
    tw = int(round(w * (1 - x0)))
    cy = h / 2
    mesh, cols = [], 48

    def at(X):
        t = X / tw
        k = min(max(bisect.bisect_left(xs, t), 1), N)
        f = (t - xs[k - 1]) / ((xs[k] - xs[k - 1]) or 1)
        return (k - 1 + f) / N, zs[k] / zmax

    for c in range(cols):
        X0, X1 = c * tw / cols, (c + 1) * tw / cols
        (u0, z0), (u1, z1) = at(X0), at(X1)
        s0, s1 = 1 - PINCH * z0, 1 - PINCH * z1
        src = lambda u, s_, Y: (u * w, cy + (Y - cy) / s_)
        quad = src(u0, s0, 0) + src(u0, s0, h) + src(u1, s1, h) + src(u1, s1, 0)
        mesh.append(((int(X0), 0, int(X1) if c < cols - 1 else tw, h), quad))
    return img.convert('RGBA').transform((tw, h), Image.MESH, mesh, resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))


def shade(img, fn):
    w, h = img.size
    g = gradient_row(w, fn).resize((w, h))
    rgb = ImageChops.multiply(img.convert('RGB'), Image.merge('RGB', (g, g, g)))
    if img.mode == 'RGBA':
        rgb.putalpha(img.split()[3])
    return rgb


def grain(img, sigma):
    """grana fotografica leggera, uguale sui tre canali"""
    if sigma <= 0:
        return img
    n = Image.effect_noise(img.size, sigma)
    nrgb = Image.merge('RGB', (n, n, n))
    out = ImageChops.add(img.convert('RGB'), nrgb, 1.0, -128)
    if img.mode == 'RGBA':
        out.putalpha(img.split()[3])
    return out


# luce misurata su una foto vera (luce da sinistra, dall'alto): la pagina sinistra è chiara e scende solo
# vicino alla piega; nella piega una valle morbida e stretta; la destra riparte chiara subito dopo la piega
# (il foglio risale verso la luce) e poi si spegne piano verso il bordo esterno
def LEFT_LIGHT(t):          # t: 0 = bordo esterno, 1 = piega
    v = 1.0 - 0.05 * smooth((t - 0.78) / 0.20)
    return v - 0.07 * smooth((t - 0.955) / 0.045) ** 1.5


def RIGHT_LIGHT(t):         # t: 0 = piega, 1 = bordo esterno
    valley = 0.89 + 0.11 * smooth(t / 0.035)
    return valley * (1.0 - 0.065 * smooth((t - 0.05) / 0.95) ** 0.9)


def bell(x, center, half):
    """1 al centro (la piega), 0 oltre «half»: serve per la deformazione dovuta alla rilegatura"""
    import math
    d = abs(x - center) / half
    return 0.0 if d >= 1 else 0.5 + 0.5 * math.cos(math.pi * d)


def edge_polygon(x0, x1, y0, y1, spine, half, dip, steps=120):
    """rettangolo i cui lati sopra e sotto si incurvano verso l'interno vicino alla piega"""
    top = [(x0 + (x1 - x0) * i / steps, 0) for i in range(steps + 1)]
    top = [(x, y0 + dip * bell(x, spine, half)) for x, _ in top]
    bot = [(x, y1 - dip * bell(x, spine, half)) for x, _ in reversed(top)]
    return top + bot


def stripes(length, thickness, paper, seed, vertical):
    """bordi delle pagine visti di taglio: filetti fitti, più scuri verso il basso del blocco"""
    rnd = random.Random(seed)
    line = Image.new('RGB', (thickness, 1) if vertical else (1, thickness))
    for i in range(thickness):
        depth = i / max(1, thickness - 1)            # 0 = sotto la pagina aperta, 1 = sulla copertina
        f = 0.96 - 0.14 * depth
        f *= 0.86 if rnd.random() < 0.28 else (0.94 + 0.06 * rnd.random())
        line.putpixel((i, 0) if vertical else (0, i), tuple(int(v * f) for v in paper))
    return line.resize((thickness, length) if vertical else (length, thickness), Image.NEAREST)


def make_spread(pdf, pair, h_px, paper, cover):
    left = render_page(pdf, pair[0], h_px, paper)
    right = render_page(pdf, pair[1], h_px, paper)
    ref = left or right
    pw, ph = ref.size
    left = left or Image.new('RGB', (pw, ph), paper)
    right = right or Image.new('RGB', (pw, ph), paper)
    rr = max(2, int(pw * 0.004))
    right = round_corners(page_edges(right, 'right'), rr)
    left = round_corners(page_edges(left, 'left'), rr)
    R_ = warp_right(right)
    L_ = warp_right(left.transpose(Image.FLIP_LEFT_RIGHT)).transpose(Image.FLIP_LEFT_RIGHT)
    L_, R_ = shade(L_, LEFT_LIGHT), shade(R_, RIGHT_LIGHT)
    lw = L_.width
    tb = max(4, int(pw * 0.013))        # spessore del blocco pagine visibile a destra e a sinistra
    tt = max(2, int(ph * 0.0035))       # … sopra e sotto
    border = max(3, int(pw * 0.008)) if cover else max(1, int(pw * 0.002))   # quanto sporge la copertina
    pad = tb + border + 6
    W, H = lw * 2 + pad * 2, ph + pad * 2
    ox, oy = pad, pad
    spine = ox + lw
    half = pw * 0.16
    S = 2  # disegno le sagome al doppio e riduco: bordi morbidi, non vettoriali
    up = lambda pts: [(x * S, y * S) for x, y in pts]

    def mask_of(pts):
        m = Image.new('L', (W * S, H * S), 0)
        ImageDraw.Draw(m).polygon(up(pts), fill=255)
        return m.resize((W, H), Image.LANCZOS)

    spread = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    # 1. copertina: rettangolare, ma tirata verso l'interno sopra e sotto in corrispondenza della piega
    cov_pts = edge_polygon(ox - tb - border, ox + 2 * lw + tb + border, oy - tt - border, oy + ph + tt + border,
                           spine, half, 0)
    if cover:
        cm = mask_of(cov_pts)
        edge_c = tuple(int(c * 0.78) for c in cover)
        spread.paste(Image.new('RGBA', (W, H), edge_c + (255,)), (0, 0), cm)
        inner = cm.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
        # la tela della copertina: un filo più chiara verso la luce, più scura verso la piega
        board = Image.new('RGB', (W, H), cover)
        g = gradient_row(W, lambda t: 1.0 - 0.08 * bell(t * W, spine, half * 0.5)).resize((W, H))
        board = ImageChops.multiply(board, Image.merge('RGB', (g, g, g)))
        spread.paste(board, (0, 0), inner)
        # testa e piede del dorso: un tratto più scuro al centro, sopra e sotto, con il capitello chiaro
        sd = ImageDraw.Draw(spread)
        hw = max(4, int(pw * 0.024))
        dark = tuple(int(c * 0.74) for c in cover) + (255,)
        cap = tuple(min(255, int(c * 0.55 + 95)) for c in cover) + (255,)
        for y0, y1, capy in ((oy - tt - border, oy - tt + 1, oy - tt - max(1, border // 3)),
                             (oy + ph + tt - 1, oy + ph + tt + border, oy + ph + tt + max(1, border // 3))):
            sd.rounded_rectangle([spine - hw, min(y0, y1), spine + hw, max(y0, y1)], radius=max(1, hw // 3), fill=dark)
            sd.line([(spine - hw + 2, capy), (spine + hw - 2, capy)], fill=cap, width=max(1, border // 4))
    # 2. blocco delle pagine sotto: si vede di taglio ai lati, sopra e sotto
    blk_pts = edge_polygon(ox - tb, ox + 2 * lw + tb, oy - tt, oy + ph + tt, spine, half, 0)
    bm = mask_of(blk_pts)
    # ombra del blocco sulla copertina
    sh = bm.filter(ImageFilter.GaussianBlur(max(2, tb // 2))).point(lambda v: int(v * 0.45))
    spread.paste(Image.new('RGBA', (W, H), (0, 0, 0, 255)), (0, 0), sh)
    # sfumatura continua: chiaro sotto la pagina aperta, più scuro verso la copertina (niente fogli singoli)
    def band(t):
        X = t * W
        if X < ox:
            d = (ox - X) / tb
        elif X > ox + 2 * lw:
            d = (X - ox - 2 * lw) / tb
        else:
            return 0.93
        return 0.95 - 0.20 * smooth(d) ** 0.9

    def band_v(t):
        Y = t * H
        if Y < oy:
            d = (oy - Y) / tt
        elif Y > oy + ph:
            d = (Y - oy - ph) / tt
        else:
            return 1.0
        return 1.0 - 0.14 * smooth(d)

    gx = gradient_row(W, band).resize((W, H))
    gy = gradient_row(H, band_v).resize((H, W)).transpose(Image.ROTATE_270).transpose(Image.FLIP_LEFT_RIGHT)
    g = ImageChops.multiply(gx, gy.resize((W, H)))
    tex = ImageChops.multiply(Image.new('RGB', (W, H), paper), Image.merge('RGB', (g, g, g)))
    tex = tex.filter(ImageFilter.GaussianBlur(0.6))
    spread.paste(tex, (0, 0), bm)
    # 3. le due pagine aperte, con una sottile ombra di contatto sui fogli sotto
    pages_mask = Image.new('L', (W, H), 0)
    pages_mask.paste(L_.split()[3], (ox, oy))
    pages_mask.paste(R_.split()[3], (ox + lw, oy))
    contact = pages_mask.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: int(v * 0.30))
    spread.paste(Image.new('RGBA', (W, H), (0, 0, 0, 255)), (1, 1), contact)
    spread.alpha_composite(L_, (ox, oy))
    spread.alpha_composite(R_, (ox + lw, oy))
    # 4. piega: una riga scura e sottile che sfuma subito
    over = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    gw = max(2, int(pw * 0.0025))
    for i in range(gw):
        a_ = int(28 * (1 - i / gw) ** 2)   # appena un velo: la piega la fanno le sfumature delle pagine
        od.line([(spine - 1 - i, oy - tt), (spine - 1 - i, oy + ph + tt)], fill=(22, 18, 14, a_))
        od.line([(spine + i, oy - tt), (spine + i, oy + ph + tt)], fill=(22, 18, 14, int(a_ * 0.8)))
    over.putalpha(ImageChops.multiply(over.split()[3], ImageChops.lighter(pages_mask, bm)))
    spread = Image.alpha_composite(spread, over)
    # 5. luce generale e grana
    diag = diag_gradient(W, H).point(lambda v: int(255 - 10 * v / 255))
    lit = ImageChops.multiply(spread.convert('RGB'), Image.merge('RGB', (diag, diag, diag)))
    lit = grain(lit, 3.2)
    lit.putalpha(spread.split()[3])
    return lit


def diag_gradient(W, H, dx=1.0, dy=1.0):
    """sfumatura lineare 0..255 lungo la direzione (dx, dy): 0 in alto a sinistra"""
    n = 64
    g = Image.new('L', (n, n))
    for y in range(n):
        for x in range(n):
            g.putpixel((x, y), int(255 * (dx * x / (n - 1) + dy * y / (n - 1)) / (dx + dy)))
    return g.resize((W, H), Image.BICUBIC)


def shadow_of(spread, blur, opacity):
    alpha = spread.split()[3].point(lambda v: int(v * opacity))
    pad = blur * 3
    sh = Image.new('L', (spread.width + pad * 2, spread.height + pad * 2), 0)
    sh.paste(alpha, (pad, pad))
    return sh.filter(ImageFilter.GaussianBlur(blur)), pad


def background(color, W, H):
    # luce morbida da in alto a sinistra, un po' di vignettatura e grana
    grad = diag_gradient(W, H, 1.0, 0.8)
    light = Image.new('RGB', (W, H), tuple(min(255, int(c * 1.07 + 5)) for c in color))
    dark = Image.new('RGB', (W, H), tuple(int(c * 0.91) for c in color))
    bg = Image.composite(dark, light, grad)
    mask = Image.new('L', (W // 8, H // 8), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([-W // 12, -H // 12, W // 8 + W // 12, H // 8 + H // 12], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(max(W, H) // 60)).resize((W, H))
    bg = Image.composite(bg, Image.eval(bg, lambda v: int(v * 0.95)), mask)
    bg = ImageChops.multiply(bg, mottle((W, H), 0.035, seed=7, cells=(14, 9)))
    return grain(bg, 4.0)


def layout(W, H, n, ratio):
    """la griglia (colonne, righe) che fa le doppie pagine più grandi"""
    mx, my = (0.10, 0.12) if n == 1 else (0.05, 0.07)
    best = None
    for cols in range(1, n + 1):
        rows = -(-n // cols)
        gap = int(min(W, H) * 0.05)
        cw = (W * (1 - 2 * mx) - (cols - 1) * gap) / cols
        ch = (H * (1 - 2 * my) - (rows - 1) * gap) / rows
        sp_h = min(ch, cw / ratio) * 0.93
        if best is None or sp_h > best[0]:
            best = (sp_h, cols, rows, cw, ch, gap, mx, my)
    return best


def build(pdf_path, pairs, color, size, paper, shadow, tilt, cover):
    W, H = size
    pdf = pdfium.PdfDocument(pdf_path)
    transparent = color is None
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0)) if transparent else background(color, W, H).convert('RGBA')
    ref = next(p for pair in pairs for p in pair if p is not None)
    pw, ph = pdf[ref].get_size()
    n = len(pairs)
    sp_h, cols, rows, cw, ch, gap, mx, my = layout(W, H, n, 2 * pw / ph)
    angles = [-1.2, 0.9, 0.8, -1.0] if tilt else [0, 0, 0, 0]
    # ombre del colore dello sfondo, non nere; su sfondo trasparente nere ma più leggere
    tone = (0, 0, 0) if transparent else tuple(int(c * 0.30) for c in color)
    soft = 0.75 if transparent else 1.0

    def put_shadow(mask, pos):
        layer = Image.new('RGBA', mask.size, tone + (0,))
        layer.putalpha(mask.point(lambda v: int(v * soft)))
        canvas.alpha_composite(layer, (max(0, pos[0]), max(0, pos[1])),
                               (max(0, -pos[0]), max(0, -pos[1])))
    for k, pair in enumerate(pairs):
        avanzamento.passo(k, n + 1, 'Doppia pagina %d di %d' % (k + 1, n))
        spread = make_spread(pdf, pair, int(sp_h), paper, cover)
        if angles[k]:
            spread = spread.rotate(angles[k], resample=Image.BICUBIC, expand=True)
        col, row = k % cols, k // cols
        in_row = min(cols, n - row * cols)
        x0 = W * mx + (cols - in_row) * (cw + gap) / 2
        cx = int(x0 + col * (cw + gap) + cw / 2)
        cy = int(H * my + row * (ch + gap) + ch / 2)
        x, y = cx - spread.width // 2, cy - spread.height // 2
        if shadow:
            op, bl, of = shadow
            # ombra diffusa (ambiente) + ombra di contatto stretta
            sh, pad = shadow_of(spread, blur=max(10, int(sp_h / bl * 1.6)), opacity=op * 0.75)
            off = max(4, int(sp_h / of * 0.6))
            put_shadow(sh, (x - pad + off // 2, y - pad + off))
            sh2, pad2 = shadow_of(spread, blur=max(3, int(sp_h / 220)), opacity=min(0.9, op * 1.1))
            put_shadow(sh2, (x - pad2 + 1, y - pad2 + 2))
        canvas.alpha_composite(spread, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))
    return canvas if transparent else canvas.convert('RGB')



def main(pdf_path, pages=None, color_name='sabbia', count=4, fmt='fiverr', paper='avorio', shadow='morbida',
         tilt=False, cover='grigio'):
    orig = pdf_path
    avanzamento.passo(0, 0, 'Scelgo le doppie pagine')
    pdf_path, doppi = cp.pagine_singole(pdf_path)
    if doppi:
        print('il PDF è a doppie pagine (%d fogli doppi): le divido' % doppi, file=sys.stderr)
    n = len(pdfium.PdfDocument(pdf_path))
    count = count if count in (1, 2, 4) else 4
    pairs = []
    for p in (pages or [])[:count]:
        s = spread_of(min(max(p, 1), n) - 1)
        pair = (s[0] if s[0] is not None and s[0] >= 0 else None, s[1] if s[1] < n else None)
        if pair not in pairs:
            pairs.append(pair)
    if len(pairs) < count:
        for s in choose_spreads(pdf_path, n, count):
            if len(pairs) < count and s not in pairs:
                pairs.append(s)
    if color_name == 'trasparente':
        rgb = None
    else:
        rgb = hex2rgb(color_name if color_name.startswith('#') else TAVOLOZZA.get(color_name, TAVOLOZZA['sabbia']))
    big, small = FORMATI.get(fmt, FORMATI['fiverr'])
    img = build(pdf_path, pairs, rgb, big, CARTE.get(paper, PAPER), OMBRE.get(shadow, OMBRE['morbida']),
                tilt, COPERTINE.get(cover, COPERTINE['grigio']))
    if pdf_path != orig:
        try:
            os.remove(pdf_path)
        except OSError:
            pass
    avanzamento.passo(len(pairs), len(pairs) + 1, 'Salvo l’immagine')
    base = os.path.splitext(os.path.abspath(orig))[0] + '_mockup_%d_%s' % (count, fmt)
    if rgb is None:
        base += '_trasparente'
        img.save(base + '.png', optimize=True)
        img.resize(small, Image.LANCZOS).save(base + '_piccolo.png', optimize=True)
    else:
        img.save(base + '.png', optimize=True)
        img.resize(small, Image.LANCZOS).save(base + '.jpg', quality=92)
    print('doppie pagine: ' + ', '.join('%s-%s' % ('' if a is None else a + 1, '' if b is None else b + 1)
                                        for a, b in pairs), file=sys.stderr)
    return base + '.png'


def window_spec():
    return {
        'titolo': 'Mockup', 'bottone': 'Crea mockup', 'testo': 'Doppie pagine viste dall’alto.',
        'righe': [
            {'tipo': 'sezione', 'etichetta': 'Pagine'},
            {'etichetta': 'Doppie pagine', 'tipo': 'popup', 'chiave': 'doppie',
             'voci': [['4', '4 – griglia 2×2'], ['2', '2 – affiancate'], ['1', '1 – una sola, grande']]},
            {'etichetta': 'Pagine', 'tipo': 'campo', 'chiave': 'pagine',
             'suggerimento': 'es. 8, 20, 42, 60',
             'aiuto': 'Vuoto = le scelgo io: apertura di capitolo, immagine, note, testo pieno'},
            {'tipo': 'sezione', 'etichetta': 'Immagine'},
            {'etichetta': 'Formato', 'tipo': 'popup', 'chiave': 'formato',
             'voci': [['fiverr', 'Orizzontale – 1280×769, gallerie Fiverr e Reedsy (+ PNG 4000×2403)'],
                      ['quadrato', 'Quadrato – 1080×1080 (+ PNG 3000×3000)'],
                      ['verticale', 'Verticale 4:5 – 1080×1350 (+ PNG 2400×3000)']]},
            {'etichetta': 'Sfondo', 'tipo': 'popup', 'chiave': 'sfondo',
             'voci': [[k, k.capitalize()] for k in TAVOLOZZA] + [['trasparente', 'Trasparente (PNG)']]},
            {'etichetta': 'Codice hex', 'tipo': 'campo', 'chiave': 'hex',
             'suggerimento': 'es. #E7DCCB', 'aiuto': 'Facoltativo: se lo scrivi, vale al posto dello sfondo scelto'},
            {'tipo': 'sezione', 'etichetta': 'Libro'},
            {'etichetta': 'Carta', 'tipo': 'popup', 'chiave': 'carta', 'voci': [['avorio', 'Avorio'], ['bianca', 'Bianca']]},
            {'etichetta': 'Copertina', 'tipo': 'popup', 'chiave': 'copertina',
             'voci': [['grigio', 'Grigio'], ['antracite', 'Antracite'], ['chiara', 'Chiara'],
                      ['brossura', 'Brossura (senza bordo)']]},
            {'etichetta': 'Ombra', 'tipo': 'popup', 'chiave': 'ombra',
             'voci': [['morbida', 'Morbida'], ['marcata', 'Marcata'], ['nessuna', 'Nessuna']]},
            {'etichetta': 'Disposizione', 'tipo': 'popup', 'chiave': 'inclinazione',
             'voci': [['0', 'Dritte'], ['1', 'Leggermente ruotate']]},
        ]}


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--verifica']:
        print('Mockup', VERSIONE)
        sys.exit(0)
    if args == ['--spec']:
        import json
        print(json.dumps(window_spec(), ensure_ascii=False))
        sys.exit(0)
    if '--scelte' in args:   # dalla finestra: chiave=valore separati da TAB
        i = args.index('--scelte')
        kv = dict(x.split('=', 1) for x in (args[i + 1] if i + 1 < len(args) else '').split('\t') if '=' in x)
        args = args[:i] + args[i + 2:]
        hexv = kv.pop('hex', '').strip()
        if hexv and hexv != '#':
            kv['sfondo'] = hexv
        for k, v in kv.items():
            if v.strip():
                args += ['--' + k, v.strip()]
    opts = {'pagine': '', 'sfondo': 'sabbia', 'doppie': '4', 'formato': 'fiverr', 'carta': 'avorio',
            'ombra': 'morbida', 'inclinazione': '0', 'copertina': 'grigio'}
    files, i = [], 0
    while i < len(args):
        if args[i].startswith('--') and args[i][2:] in opts and i + 1 < len(args):
            opts[args[i][2:]] = args[i + 1].strip()
            i += 2
        else:
            files.append(args[i])
            i += 1
    pdfs = [a for a in files if a.lower().endswith('.pdf')]
    if len(pdfs) != 1:
        sys.exit('Seleziona un PDF del libro impaginato.')
    colore = opts['sfondo'].lower()
    if re.fullmatch(r'#?[0-9a-f]{6}', colore):
        colore = '#' + colore.lstrip('#')
    elif colore not in TAVOLOZZA and colore != 'trasparente':
        sys.exit('Colore non valido: %s (un nome della tavolozza o un codice come #E7DCCB)' % opts['sfondo'])
    pages = [int(x) for x in re.findall(r'\d+', opts['pagine'])] or None
    print(main(os.path.abspath(pdfs[0]), pages, colore, int(re.sub(r'\D', '', opts['doppie']) or 4),
               opts['formato'].lower(), opts['carta'].lower(), opts['ombra'].lower(), opts['inclinazione'] in ('1', 'si', 'sì'),
               opts['copertina'].lower()))
