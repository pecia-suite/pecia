#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["reportlab", "pillow"]
# ///
"""
Gabarit copertina – la copertina aperta alla misura giusta per lo stampatore e la legatura scelti.

Uso:  gabarit.py [FRONTE.jpg] --stampa kdp|ingram|lulu|tipografia --legatura brossura|alette|rigida|sovraccoperta
                 --formato 6x9 --pagine 240 [--carta bianca|crema|colore-premium|colore-standard|spessore=0.1]
                 [--dorso 15.2] [--totale 330x235mm] [--aletta 80] [--abbondanza 3.175]
      gabarit.py --spec   (la finestra delle scelte)

Legature e stampatori (misure dalle guide ufficiali, ottobre 2026):
  brossura       KDP, IngramSpark, Lulu, tipografia
  rigida         KDP (case laminate), IngramSpark (case laminate), Lulu (casewrap: misure dal template),
                 tipografia (cartonato: valori tipici da confermare)
  sovraccoperta  IngramSpark (dust jacket), Lulu (dal template), tipografia
  alette         tipografia (brossura con alette / bandelle)
--dorso   il dorso esatto dal template ufficiale (vince sui calcoli)
--totale  larghezza × altezza totali del template ufficiale: se non coincidono con i calcoli, la differenza
          va sul dorso e il rapporto lo dice

Crea accanto all'immagine (o nella cartella attuale):
  <nome>_gabarit.pdf   la copertina aperta alla misura esatta, con abbondanza/rimbocco, pieghe, cerniere,
                       dorso, alette, margini di sicurezza e area del codice a barre
  <nome>_tela.png      (se dai il fronte) tela a 300 dpi con il fronte già piazzato
  <nome>_misure.txt    tutte le misure, da dove vengono e cosa verificare
L'ultima riga stampata è il percorso del PDF.
"""
import sys, os, re
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color
from PIL import Image, ImageStat

VERSIONE = '2.1'
# regole di casa, uguali a Crea copertina (REGOLE in copertina.py): più prudenti dei minimi degli stampatori
CASA = {'sicurezza': 5.0, 'dorso': 2.5, 'codice': (40.0, 24.0), 'linguetta': 7.0}
IN = 25.4
PT = 72 / 25.4  # punti per mm
KDP_CARTA = {'bianca': 0.002252, 'crema': 0.0025, 'colore-premium': 0.002347, 'colore-standard': 0.002252}
STAMPE = {'kdp': 'Amazon KDP', 'ingram': 'IngramSpark', 'lulu': 'Lulu', 'tipografia': 'Tipografia'}
LEGATURE = {'brossura': 'Brossura (paperback)', 'alette': 'Brossura con alette',
            'rigida': 'Copertina rigida (cartonato)', 'sovraccoperta': 'Sovraccoperta (dust jacket)'}
FONTI = {
    'kdp': 'KDP Help: «Paperback cover» e «Create a hardcover cover» (kdp.amazon.com/help); ricontrollate il 30/11/2026',
    'ingram': 'IngramSpark File Creation Guide 2026, pp. 18–27 e 42; help center «Cover File Creation»',
    'lulu': 'Lulu Book Creation Guide (formula del dorso, tabella della copertina rigida, margini) e «Upload your cover file»',
    'tipografia': 'valori tipici: chiedi sempre il template o le misure alla tipografia',
}
# Lulu, copertina rigida: dorso a scaglioni di pagine (Lulu Book Creation Guide)
LULU_HC = [(84, 6.35), (140, 12.7), (168, 15.875), (194, 17.475), (222, 19.05), (250, 20.65), (278, 22.225),
           (306, 23.825), (334, 25.4), (360, 27.0), (388, 28.575), (416, 30.175), (444, 31.75), (472, 33.35),
           (500, 34.925), (528, 36.525), (556, 38.1), (582, 39.7), (610, 41.275), (638, 42.875), (666, 44.45),
           (694, 46.05), (722, 47.625), (750, 49.225), (778, 50.8), (799, 52.4), (800, 53.975)]


def parse_size(s):
    m = re.match(r'^\s*([\d.,]+)\s*[x×]\s*([\d.,]+)\s*(mm|cm|in|")?\s*$', (s or '').lower())
    if not m:
        sys.exit('Misura non valida: %s (esempi: 6x9, 5.5x8.5, 140x210mm)' % s)
    w, h = float(m.group(1).replace(',', '.')), float(m.group(2).replace(',', '.'))
    unit = m.group(3) or ('in' if max(w, h) < 30 else 'mm')
    k = {'mm': 1, 'cm': 10, 'in': IN, '"': IN}[unit]
    return w * k, h * k


def num(s, default=None):
    s = (s or '').strip().replace(',', '.')
    try:
        return float(s) if s else default
    except ValueError:
        sys.exit('Numero non valido: %s' % s)


def paper_spine(pages, paper):
    """spessore del blocco pagine (come una brossura) e la sua provenienza"""
    if paper.startswith('spessore'):
        t = float(paper.split('=', 1)[1].replace(',', '.'))
        return pages / 2 * t, 'spessore del foglio %.3f mm × %d fogli' % (t, pages // 2)
    if paper not in KDP_CARTA:
        sys.exit('Carta non riconosciuta: %s' % paper)
    return pages * KDP_CARTA[paper] * IN, 'carta %s: %s" a pagina (KDP)' % (paper, KDP_CARTA[paper])


# ---------------------------------------------------------------- geometria
def geometry(stampa, legatura, trim_w, trim_h, pages, paper, opts):
    """Pannelli da sinistra a destra [(tipo, larghezza)], bordi sopra/sotto, dorso, regole e avvisi."""
    warn, notes = [], []
    dorso_tpl = num(opts.get('dorso'))
    bleed_opt = num(opts.get('abbondanza'))
    aletta = num(opts.get('aletta'))
    combos = {'kdp': ('brossura', 'rigida'), 'ingram': ('brossura', 'rigida', 'sovraccoperta'),
              'lulu': ('brossura', 'rigida', 'sovraccoperta'),
              'tipografia': ('brossura', 'alette', 'rigida', 'sovraccoperta')}
    if legatura not in combos[stampa]:
        sys.exit('%s non offre «%s». Possibili: %s.' % (STAMPE[stampa], LEGATURE[legatura],
                                                         ', '.join(LEGATURE[x] for x in combos[stampa])))
    g = {'stampa': stampa, 'legatura': legatura, 'trim_w': trim_w, 'trim_h': trim_h, 'pages': pages,
         'hinge_zone': 0.0, 'warn': warn, 'notes': notes}

    # ---- dorso
    block, block_note = paper_spine(pages, paper)
    if dorso_tpl:
        spine, spine_note = dorso_tpl, 'dal template ufficiale'
    elif legatura in ('brossura', 'alette'):
        if stampa == 'lulu':
            spine, spine_note = pages / 444 * IN + 0.06 * IN, 'formula Lulu: pagine / 444 + 0,06"'
        else:
            spine, spine_note = block, block_note
            if stampa == 'ingram':
                warn.append('IngramSpark calcola il dorso solo nel suo template (dipende dalla carta scelta): '
                            'qui è una STIMA con lo spessore KDP. Scrivi il dorso del template nella finestra.')
    else:  # rigida e sovraccoperta: il dorso comprende i cartoni
        if stampa == 'lulu':
            spine = next((mm for top, mm in LULU_HC if pages <= top), LULU_HC[-1][1])
            spine_note = 'tabella Lulu per la copertina rigida (%d pagine)' % pages
            if pages < 24:
                sys.exit('Lulu: copertina rigida da 24 pagine in su.')
        else:
            spine = block + 0.189 * IN
            spine_note = '%s + 4,8 mm di cartoni' % block_note
            warn.append('Dorso della copertina rigida STIMATO (blocco pagine + 4,8 mm, come i calcolatori che '
                        'riproducono il template %s): confrontalo con il template ufficiale e scrivilo nella finestra.'
                        % STAMPE[stampa])

    # ---- pannelli
    if legatura == 'brossura':
        b = bleed_opt if bleed_opt is not None else (3.175 if stampa != 'tipografia' else 3.0)
        panels = [('bleed', b), ('back', trim_w), ('spine', spine), ('front', trim_w), ('bleed', b)]
        edge, panel_h = b, trim_h
        safe = {'kdp': 3.2, 'ingram': 6.35, 'lulu': 12.7, 'tipografia': 5.0}[stampa]
        spine_safe = {'kdp': 1.6, 'ingram': 2.0 if spine >= 0.35 * IN else 1.0, 'lulu': 3.175, 'tipografia': 1.5}[stampa]
        if stampa == 'tipografia':
            notes.append('Margine di sicurezza 5 mm: valore prudente, la tipografia può chiederne un altro.')
    elif legatura == 'alette':
        b = bleed_opt if bleed_opt is not None else 3.0
        fl = aletta or round(trim_w * 0.6)
        if not aletta:
            notes.append('Larghezza delle alette non indicata: uso %d mm (circa 3/5 della pagina). Chiedila alla '
                         'tipografia: di solito l’aletta è qualche millimetro più stretta della pagina.' % fl)
        panels = [('bleed', b), ('flap', fl), ('back', trim_w), ('spine', spine), ('front', trim_w), ('flap', fl), ('bleed', b)]
        edge, panel_h = b, trim_h
        safe, spine_safe = 5.0, 1.5
        notes.append('Nelle alette lascia libero qualche millimetro vicino alla piega: la cordonatura può spostarsi.')
    elif legatura == 'rigida':
        if stampa == 'kdp':
            wrap, bw, bh, hinge = 15.0, trim_w + 5.0, trim_h + 6.0, 0.0
            g['hinge_zone'] = 10.0
            notes.append('KDP: rimbocco 15 mm su ogni lato, cartoni = pagina + 5 mm in larghezza e + 6 mm in altezza; '
                         'zona cerniera di 10 mm accanto al dorso senza testi né codice a barre.')
        elif stampa == 'ingram':
            wrap, bw, bh, hinge = 0.625 * IN, trim_w - 0.185 * IN, trim_h + 0.25 * IN, 0.5 * IN
            notes.append('IngramSpark: rimbocco 0,625" (16 mm), cartoni = pagina − 0,185" in larghezza e + 0,25" in '
                         'altezza, cerniera 0,5" (13 mm) per lato del dorso.')
        elif stampa == 'lulu':
            if not opts.get('totale'):
                sys.exit('Lulu non pubblica rimbocco e cerniera della copertina rigida: scarica il template dal '
                         'Pricing Calculator di Lulu e scrivi nella finestra le misure totali (es. 330x245mm).')
            tw, th = parse_size(opts['totale'])
            wrap = (th - trim_h) / 2
            bw, bh, hinge = (tw - 2 * wrap - spine) / 2, trim_h, 0.0
            notes.append('Lulu: rimbocco e piatti ricavati dalle misure totali del template.')
        else:
            wrap, bw, bh, hinge = 15.0, trim_w + 3.0, trim_h + 6.0, 8.0
            warn.append('Cartonato in tipografia: rimbocco 15 mm, unghiatura 3 mm, cerniera 8 mm sono valori TIPICI. '
                        'Chiedi alla tipografia le misure (o il loro template) prima di impaginare.')
        panels = [('wrap', wrap), ('back', bw), ('hinge', hinge), ('spine', spine), ('hinge', hinge), ('front', bw), ('wrap', wrap)]
        panels = [p for p in panels if p[1] > 0]
        edge, panel_h = wrap, bh
        safe, spine_safe = 6.35, 2.0 if spine >= 9 else 1.0
        notes.append('Margine di sicurezza 6,35 mm (0,25") dal bordo dei cartoni: il più prudente tra KDP e IngramSpark.')
    else:  # sovraccoperta
        if stampa == 'ingram':
            b, fl, fold = 0.125 * IN, 3.25 * IN, 0.25 * IN
            cw, ch = trim_w + 0.4375 * IN, trim_h + 0.25 * IN
            notes.append('IngramSpark: alette 3,25" (83 mm), piega 0,25" (6 mm) tra piatto e aletta, piatti = pagina '
                         '+ 0,4375" in larghezza e + 0,25" in altezza, abbondanza 0,125".')
            if trim_w > 6.14 * IN + 0.5 or trim_h > 9.252 * IN + 0.5:
                warn.append('IngramSpark fa la sovraccoperta solo fino a 6,14 × 9,25 pollici.')
        elif stampa == 'lulu':
            if not opts.get('totale'):
                sys.exit('Lulu non pubblica le misure della sovraccoperta: scarica il template dal Pricing Calculator '
                         'di Lulu e scrivi le misure totali nella finestra, più la larghezza delle alette.')
            tw, th = parse_size(opts['totale'])
            b = bleed_opt if bleed_opt is not None else 3.175
            fl = aletta or 3.25 * IN
            fold, ch = 0.0, th - 2 * b
            cw = (tw - 2 * b - 2 * fl - spine) / 2
            notes.append('Lulu: piatti ricavati dalle misure totali del template e dalla larghezza delle alette.')
        else:
            b = bleed_opt if bleed_opt is not None else 3.0
            fl = aletta or 80.0
            fold, cw, ch = 6.0, trim_w + 3.0, trim_h + 6.0
            warn.append('Sovraccoperta in tipografia: alette %d mm, piega 6 mm, piatti = pagina + 3 mm (unghiatura) '
                        'sono valori TIPICI da confermare con la tipografia.' % fl)
        panels = [('bleed', b), ('flap', fl), ('fold', fold), ('back', cw), ('spine', spine), ('front', cw),
                  ('fold', fold), ('flap', fl), ('bleed', b)]
        panels = [p for p in panels if p[1] > 0]
        edge, panel_h = b, ch
        safe, spine_safe = 3.175, 2.0 if spine >= 9 else 1.0

    W = sum(w for _, w in panels)
    H = edge + panel_h + edge
    # misure totali del template: la differenza va sul dorso
    if opts.get('totale') and not (stampa == 'lulu' and legatura in ('rigida', 'sovraccoperta')):
        tw, th = parse_size(opts['totale'])
        if abs(tw - W) > 0.3:
            d = tw - W
            panels = [(k, w + d if k == 'spine' else w) for k, w in panels]
            spine += d
            W = tw
            warn.append('Le misure totali del template differiscono di %+.2f mm dai calcoli: ho corretto il dorso '
                        '(ora %.2f mm). Il template ufficiale ha sempre ragione.' % (d, spine))
            spine_note += ' – corretto sulle misure del template'
        if abs(th - H) > 0.5:
            warn.append('L’altezza del template (%.2f mm) differisce dai calcoli (%.2f mm): controlla formato e legatura.'
                        % (th, H))
    # posizioni
    x, boxes = 0.0, []
    for k, w in panels:
        boxes.append((k, x, w))
        x += w
    g.update({'panels': boxes, 'W': W, 'H': H, 'edge': edge, 'panel_h': panel_h, 'spine': spine,
              'spine_note': spine_note, 'safe': safe, 'spine_safe': spine_safe})
    # testo sul dorso
    min_pages = {'kdp': 79, 'ingram': 48, 'lulu': 81, 'tipografia': 0}[stampa]
    g['spine_text'] = pages >= min_pages and spine >= 5
    if pages < min_pages:
        notes.append('Sotto le %d pagine %s non stampa testo sul dorso.' % (min_pages, STAMPE[stampa]))
    elif spine < 5:
        notes.append('Dorso sotto i 5 mm: niente testo sul dorso (non si legge e rischia di finire sulle pieghe).')
    # codice a barre (indicativo) in basso a destra del retro
    back = next(bx for bx in boxes if bx[0] == 'back')
    bw_, bh_ = (50.8, 30.5) if stampa in ('kdp', 'lulu', 'tipografia') else (1.75 * IN, 1.0 * IN)
    right_gap = max(safe, g['hinge_zone'] + 6.35) if legatura == 'rigida' else safe + 3
    bottom = 19.3 if (stampa == 'kdp' and legatura == 'rigida') else edge + safe + 3   # KDP rigida: 0,76" dal fondo
    g['barcode'] = (back[1] + back[2] - right_gap - bw_, bottom, bw_, bh_)
    return g


def regole_di_casa(g):
    """stessi margini e stesso riquadro codice + linguetta del prezzo di Crea copertina (i minimi dello
    stampatore restano nel rapporto)"""
    g = dict(g)
    g['safe_min'], g['spine_safe_min'] = g['safe'], g['spine_safe']
    g['safe'] = max(g['safe'], CASA['sicurezza'])
    sp = next(b for b in g['panels'] if b[0] == 'spine')
    if sp[2] > 2 * CASA['dorso'] + 1:
        g['spine_safe'] = max(g['spine_safe'], CASA['dorso'])
    if g['stampa'] != 'ingram':          # IngramSpark mette il suo codice: resta la loro area
        back = next(b for b in g['panels'] if b[0] == 'back')
        bw, bh = CASA['codice']
        tab = CASA['linguetta']
        e, ph = g['edge'], g['panel_h']
        margin = max(g['safe_min'] + 6, CASA['sicurezza'] + 5, back[2] * 0.08) + g['hinge_zone']
        bottom = e + max(g['safe_min'] + 6, CASA['sicurezza'] + 6, ph * 0.06)
        if g['stampa'] == 'kdp' and g['legatura'] == 'rigida':
            bottom = max(bottom, 19.3)
        g['barcode'] = (back[1] + back[2] - margin - bw - tab, bottom, bw, bh)
        g['tab'] = tab
    return g


# ---------------------------------------------------------------- PDF del gabarit
LABELS = {'back': 'RETRO', 'front': 'FRONTE', 'spine': 'DORSO', 'flap': 'ALETTA', 'hinge': 'cerniera',
          'wrap': 'rimbocco', 'bleed': 'abb.', 'fold': 'piega'}


def draw_pdf(path, g):
    W, H = g['W'], g['H']
    c = canvas.Canvas(path, pagesize=(W * PT, H * PT))
    c.setTitle('Gabarit copertina – %s, %s' % (STAMPE[g['stampa']], LEGATURE[g['legatura']]))
    mm = lambda v: v * PT
    cyan, mag, green, orange, red, grey = (Color(0, .6, .9), Color(.85, 0, .6), Color(0, .6, .2),
                                           Color(.95, .55, 0), Color(.9, .1, .1), Color(.45, .45, .45))
    e, ph = g['edge'], g['panel_h']
    c.setLineWidth(0.5)
    c.setStrokeColor(red)
    c.rect(0, 0, mm(W), mm(H))
    # bordo di rifilo / piega esterna: rettangolo dei pannelli visibili (senza abbondanza o rimbocco)
    inner = [b for b in g['panels'] if b[0] not in ('bleed', 'wrap')]
    x0 = inner[0][1]
    x1 = inner[-1][1] + inner[-1][2]
    c.setStrokeColor(cyan)
    c.rect(mm(x0), mm(e), mm(x1 - x0), mm(ph))
    # linee tra i pannelli
    for k, x, w in g['panels']:
        if k in ('bleed', 'wrap'):
            continue
        col = mag if k == 'spine' else (orange if k == 'hinge' else cyan)
        c.setStrokeColor(col)
        c.line(mm(x), 0, mm(x), mm(H))
        c.line(mm(x + w), 0, mm(x + w), mm(H))
    # zone: cerniera (KDP) e sicurezza
    c.setDash(3, 3)
    for k, x, w in g['panels']:
        if k in ('back', 'front', 'flap'):
            s = g['safe']
            xs, ws = x + s, w - 2 * s
            hz = g['hinge_zone']
            if hz and k == 'back':
                ws -= hz
            if hz and k == 'front':
                xs += hz
                ws -= hz
            c.setStrokeColor(green)
            c.rect(mm(xs), mm(e + s), mm(ws), mm(ph - 2 * s))
        if k == 'spine' and w > 2 * g['spine_safe'] + 1:
            s = g['spine_safe']
            c.setStrokeColor(mag)
            c.rect(mm(x + s), mm(e + s), mm(w - 2 * s), mm(ph - 2 * s))
    if g['hinge_zone']:
        sp = next(b for b in g['panels'] if b[0] == 'spine')
        c.setStrokeColor(orange)
        for xz in (sp[1] - g['hinge_zone'], sp[1] + sp[2]):
            c.rect(mm(xz), mm(e), mm(g['hinge_zone']), mm(ph))
    c.setDash()
    # codice a barre
    bx, by, bw, bh = g['barcode']
    c.setStrokeColor(orange)
    c.rect(mm(bx), mm(by), mm(bw), mm(bh))
    c.setFillColor(orange)
    c.setFont('Helvetica', 6.5)
    c.drawCentredString(mm(bx + bw / 2), mm(by + bh / 2), 'codice a barre')
    if g.get('tab'):
        c.rect(mm(bx + bw), mm(by), mm(g['tab']), mm(bh))
        c.saveState()
        c.translate(mm(bx + bw + g['tab'] / 2), mm(by + bh / 2))
        c.rotate(-90)
        c.setFont('Helvetica', 5.5)
        c.drawCentredString(0, -2, 'prezzo')
        c.restoreState()
    # etichette
    for k, x, w in g['panels']:
        if k in ('back', 'front', 'flap'):
            c.setFillColor(grey)
            c.setFont('Helvetica', 9 if w > 40 else 6)
            c.drawCentredString(mm(x + w / 2), mm(e + ph - 12), LABELS[k])
            c.drawCentredString(mm(x + w / 2), mm(e + ph - 17), '%.1f × %.1f mm' % (w, ph))
        elif k == 'spine':
            c.saveState()
            c.translate(mm(x + w / 2), mm(H / 2))
            c.rotate(90)
            c.setFillColor(mag)
            c.setFont('Helvetica', 7 if w > 4 else 4)
            c.drawCentredString(0, -2.5, 'DORSO %.2f mm%s' % (w, '' if g['spine_text'] else ' – senza testo'))
            c.restoreState()
        elif k in ('hinge', 'fold') and w >= 5:
            c.saveState()
            c.translate(mm(x + w / 2), mm(e + 10))
            c.rotate(90)
            c.setFillColor(orange if k == 'hinge' else cyan)
            c.setFont('Helvetica', 5)
            c.drawString(0, -1.8, '%s %.1f' % (LABELS[k], w))
            c.restoreState()
    c.setFont('Helvetica', 5.5)
    c.setFillColor(Color(.5, .5, .5))
    legend = ('%s · %s · rosso: bordo del file (%s %.2f mm) · azzurro: rifilo e pieghe · magenta: dorso · '
              'verde: sicurezza %.2f mm%s' % (STAMPE[g['stampa']], LEGATURE[g['legatura']],
                                              'rimbocco' if g['legatura'] == 'rigida' else 'abbondanza', e, g['safe'],
                                              ' · arancio: cerniera, nessun testo' if g['legatura'] == 'rigida' else ''))
    x_leg = next(b for b in g['panels'] if b[0] not in ('bleed', 'wrap'))[1]
    c.drawString(mm(x_leg + 2), mm(e + 1.3), legend)       # dentro il rifilo, sotto la linea di sicurezza
    c.showPage()
    c.save()


# ---------------------------------------------------------------- tela con il fronte
def make_canvas(front_path, out_path, g, dpi=300):
    px = lambda v: int(round(v / IN * dpi))
    W, H = px(g['W']), px(g['H'])
    im = Image.open(front_path).convert('RGB')
    front = next(b for b in g['panels'] if b[0] == 'front')
    i = [b[0] for b in g['panels']].index('front')
    outer_only = all(k in ('bleed', 'wrap') for k, _, _ in g['panels'][i + 1:])
    fx0 = px(front[1])
    fx1 = W if outer_only else px(front[1] + front[2])
    fw, fh = fx1 - fx0, H
    scale = max(fw / im.width, fh / im.height)
    nw, nh = int(round(im.width * scale)), int(round(im.height * scale))
    big = im.resize((nw, nh), Image.LANCZOS)
    top = (nh - fh) // 2
    left = 0 if outer_only else (nw - fw) // 2
    crop = big.crop((left, top, left + fw, top + fh))
    strip = im.crop((0, 0, max(1, im.width // 30), im.height))
    color = tuple(int(v) for v in ImageStat.Stat(strip).median)
    canvas_ = Image.new('RGB', (W, H), color)
    canvas_.paste(crop, (fx0, 0))
    canvas_.save(out_path, dpi=(dpi, dpi))
    eff_dpi = min(im.width / (fw / dpi), im.height / (fh / dpi))
    return {'size': (W, H), 'eff_dpi': eff_dpi, 'lost_w': (nw - fw) / nw * 100, 'lost_h': (nh - fh) / nh * 100,
            'color': color, 'src': im.size}


# ---------------------------------------------------------------- finestra
def window_spec():
    carte = [[k, '%s (%s mm a pagina · %s")' % (k.replace('-', ' ').capitalize(), ('%.4f' % (v * IN)).replace('.', ','),
                                               str(v).replace('.', ','))] for k, v in KDP_CARTA.items()]
    carte.append(['spessore', 'Tipografia: scrivo lo spessore del foglio'])
    formati = ['5x8', '5.25x8', '5.5x8.5', '6x9', '6.14x9.21', '7x10', '8.5x11', '140x210mm', '150x210mm',
               '170x240mm', '210x297mm']
    sez = lambda t: {'tipo': 'sezione', 'etichetta': t}
    return {
        'titolo': 'Gabarit copertina', 'bottone': 'Crea gabarit',
        'testo': 'Copertina aperta alla misura dello stampatore.',
        'righe': [
            sez('Stampatore e legatura'),
            {'etichetta': 'Stampa', 'tipo': 'popup', 'chiave': 'stampa', 'predefinito': 'tipografia', 'voci': [[k, v] for k, v in STAMPE.items()]},
            {'etichetta': 'Legatura', 'tipo': 'popup', 'chiave': 'legatura', 'predefinito': 'brossura',
             'voci': [[k, v] for k, v in LEGATURE.items()]},
            {'etichetta': 'Larghezza alette', 'tipo': 'campo', 'chiave': 'aletta', 'suggerimento': 'mm, es. 80',
             'mostra_se': {'chiave': 'legatura', 'valori': ['alette', 'sovraccoperta']}},
            sez('Libro'),
            {'etichetta': 'Formato', 'tipo': 'popup', 'chiave': 'formato', 'predefinito': '140x210mm',
             'voci': [[f, f.replace('x', ' × ').replace('mm', ' mm') + ('' if 'mm' in f else ' in')] for f in formati]
             + [['altro', 'Altro: lo scrivo qui sotto']]},
            {'etichetta': 'Formato (mm o pollici)', 'tipo': 'campo', 'chiave': 'formato_altro',
             'suggerimento': 'es. 135x205mm oppure 5.06x7.81',
             'mostra_se': {'chiave': 'formato', 'valori': ['altro']}},
            {'etichetta': 'Pagine', 'tipo': 'campo', 'chiave': 'pagine', 'suggerimento': 'es. 240'},
            {'etichetta': 'Carta', 'tipo': 'popup', 'chiave': 'carta', 'voci': carte},
            {'etichetta': 'Spessore del foglio', 'tipo': 'campo', 'chiave': 'spessore', 'suggerimento': 'mm, es. 0.1',
             'mostra_se': {'chiave': 'carta', 'valori': ['spessore']}},
            sez('Dal template ufficiale (facoltativo)'),
            {'etichetta': 'Dorso', 'tipo': 'campo', 'chiave': 'dorso', 'suggerimento': 'mm, dal template ufficiale'},
            {'etichetta': 'Misure totali', 'tipo': 'campo', 'chiave': 'totale', 'suggerimento': 'es. 330.5x235mm'},
            {'etichetta': 'Abbondanza', 'tipo': 'campo', 'chiave': 'abbondanza',
             'suggerimento': 'mm · vuoto: dello stampatore'},
            {'tipo': 'info', 'etichetta': 'Se le scrivi, vincono sui calcoli.'},
        ]}


def from_window(text):
    kv = dict(x.split('=', 1) for x in (text or '').split('\t') if '=' in x)
    fmt = kv.get('formato_altro', '').strip() if kv.get('formato') == 'altro' else kv.get('formato', '')
    carta = kv.get('carta', 'bianca')
    if carta == 'spessore':
        carta = 'spessore=' + (kv.get('spessore', '').strip() or '0.1')
    out = ['--formato', fmt, '--pagine', kv.get('pagine', '').strip(), '--carta', carta,
           '--stampa', kv.get('stampa', 'kdp'), '--legatura', kv.get('legatura', 'brossura')]
    for k in ('dorso', 'totale', 'aletta', 'abbondanza'):
        if kv.get(k, '').strip():
            out += ['--' + k, kv[k].strip()]
    return out


# ---------------------------------------------------------------- main
def main(args):
    opts = {'formato': None, 'pagine': None, 'carta': 'bianca', 'abbondanza': '', 'stampa': 'kdp',
            'legatura': 'brossura', 'dorso': '', 'totale': '', 'aletta': ''}
    if '--scelte' in args:
        i = args.index('--scelte')
        args = args[:i] + from_window(args[i + 1] if i + 1 < len(args) else '') + args[i + 2:]
    files, i = [], 0
    while i < len(args):
        a = args[i]
        if a.startswith('--') and a[2:] in opts and i + 1 < len(args):
            opts[a[2:]] = args[i + 1]
            i += 2
            continue
        files.append(a)
        i += 1
    if not opts['formato'] or not re.search(r'\d', opts['pagine'] or ''):
        sys.exit('Servono il formato (es. 6x9 o 140x210mm) e il numero di pagine.')
    stampa, legatura = opts['stampa'].strip().lower(), opts['legatura'].strip().lower()
    if stampa not in STAMPE or legatura not in LEGATURE:
        sys.exit('Stampa (%s) o legatura (%s) non riconosciuta.' % (stampa, legatura))
    trim_w, trim_h = parse_size(opts['formato'])
    pages = int(re.sub(r'\D', '', opts['pagine']))
    g = geometry(stampa, legatura, trim_w, trim_h, pages, opts['carta'].strip().lower(), opts)
    g = regole_di_casa(g)
    front = files[0] if files else None
    base = os.path.splitext(os.path.abspath(front))[0] if front else os.path.abspath('copertina')
    pdf = base + '_gabarit.pdf'
    draw_pdf(pdf, g)
    R = ['GABARIT COPERTINA – %s, %s' % (STAMPE[stampa], LEGATURE[legatura]), '',
         'Pagina rifilata: %.2f × %.2f mm (%.3f × %.3f in)   Pagine: %d' % (trim_w, trim_h, trim_w / IN, trim_h / IN, pages),
         'Dorso: %.2f mm (%.4f in) – %s' % (g['spine'], g['spine'] / IN, g['spine_note']),
         '',
         'FILE DELLA COPERTINA: %.2f × %.2f mm = %.4f × %.4f in = %d × %d px a 300 dpi'
         % (g['W'], g['H'], g['W'] / IN, g['H'] / IN, round(g['W'] / IN * 300), round(g['H'] / IN * 300)),
         '   da sinistra a destra:']
    for k, x, w in g['panels']:
        R.append('   %-9s %8.2f mm   (da %7.2f a %7.2f)' % (LABELS[k], w, x, x + w))
    R.append('   sopra e sotto: %s %.2f mm; altezza dei piatti %.2f mm'
             % ('rimbocco' if legatura == 'rigida' else 'abbondanza', g['edge'], g['panel_h']))
    R.append('Sicurezza: testi e immagini importanti ad almeno %.2f mm dal rifilo/pieghe, %.2f mm dai bordi del dorso%s.'
             % (g['safe'], g['spine_safe'], ', fuori dalla cerniera (%.0f mm)' % g['hinge_zone'] if g['hinge_zone'] else ''))
    R.append('   (minimi di %s: %.2f mm e %.2f mm; qui le regole di Crea copertina, più prudenti)'
             % (STAMPE[stampa], g['safe_min'], g['spine_safe_min']))
    if g.get('tab'):
        R.append('Codice a barre: riquadro bianco %.0f × %.0f mm + linguetta del prezzo %.0f mm, in basso a destra del retro '
                 '(come Crea copertina; il codice EAN-13 si genera a parte e si incolla lì).' % (g['barcode'][2], g['barcode'][3], g['tab']))
    else:
        R.append('Codice a barre: area indicativa %.1f × %.1f mm in basso a destra del retro.' % g['barcode'][2:])
    if g['notes']:
        R += [''] + ['NOTA: ' + n for n in g['notes']]
    if g['warn']:
        R += [''] + ['ATTENZIONE: ' + w for w in g['warn']]
    R += ['', 'Fonte delle misure: %s.' % FONTI[stampa],
          'Prima di consegnare confronta sempre con il template ufficiale per questo formato e queste pagine.',
          '', 'IN AFFINITY: apri il gabarit PDF (ha già la misura giusta), metti le guide su un livello bloccato',
          'e nascondilo prima di esportare. Esporta in PDF con abbondanza/rimbocco inclusi, senza segni di taglio.']
    if front:
        tela = base + '_tela.png'
        info = make_canvas(front, tela, g)
        R += ['', 'TELA: %s (%d × %d px, 300 dpi)' % (os.path.basename(tela), *info['size']),
              '   fronte: %d × %d px → in stampa arriva a %d dpi%s'
              % (info['src'][0], info['src'][1], info['eff_dpi'],
                 '' if info['eff_dpi'] >= 300 else (' (accettabile)' if info['eff_dpi'] >= 250 else
                                                    ' – BASSA: chiedi il file originale più grande')),
              '   per coprire il pannello sono stati tagliati %.1f%% in larghezza e %.1f%% in altezza: controlla '
              'che titolo e nome restino nella zona di sicurezza.' % (info['lost_w'], info['lost_h']),
              '   il resto (retro, dorso%s) è riempito con il colore del bordo del fronte: RGB %d, %d, %d (da rifinire).'
              % (((', alette' if any(k == 'flap' for k, _, _ in g['panels']) else ''),) + info['color'])]
    R += ['', 'Gabarit copertina %s' % VERSIONE]
    open(base + '_misure.txt', 'w', encoding='utf-8').write('\n'.join(R) + '\n')
    return pdf


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--spec']:
        import json
        print(json.dumps(window_spec(), ensure_ascii=False))
        sys.exit(0)
    if a == ['--verifica']:
        print('Gabarit copertina', VERSIONE)
        sys.exit(0)
    print(main(a))
