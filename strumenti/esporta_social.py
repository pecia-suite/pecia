#!/usr/bin/env python3
"""Esporta per social e negozi (Pecia, tappa 0.2).

Uso:  esporta_social.py IMMAGINE [--scelte "formati=verticale,storia\tadatta=adatta\tsfondo=colore\tparte=intera"]
      esporta_social.py --spec        le opzioni per il pannello di Pecia (JSON)

IMMAGINE è un'immagine o un PDF (la prima pagina). Con una copertina fatta con Pecia (anteprima PDF, IDML o misure)
si può prendere il solo fronte, ritagliato esatto. Ogni formato si fa in due modi:
  riempi   l'immagine riempie il formato e si taglia quello che avanza, tenendo la parte scelta
  adatta   l'immagine resta intera su un fondo (colore preso dall'immagine, sfocato, bianco o nero);
           nelle storie sta dentro la zona sicura, lontano dalle fasce coperte dall'app in alto e in basso
Crea una cartella «<nome> – Social» accanto al file con un JPG sRGB per formato, un provino con tutti i formati
(le zone coperte delle storie segnate in rosso) e un rapporto. Non modifica il file di partenza.
"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageCms

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apri_copertina  # noqa: E402
from condivisi.uscite import cartella_di as cartella_uscite  # noqa: E402

VERSIONE = '1.0'
# chiave: (nome, larghezza, altezza, fasce coperte in alto e in basso in px, peso massimo in MB o None)
# misure dei formati: le stesse di Copertina 3D (PUBBLICA); le fasce delle storie sono indicative (circa un sesto)
FORMATI = {
    'verticale': ('Instagram feed 4:5', 1080, 1350, (0, 0), None),
    'tre_quarti': ('Instagram griglia 3:4', 1080, 1440, (0, 0), None),
    'quadrato': ('Quadrato 1:1', 1080, 1080, (0, 0), None),
    'storia': ('Storie, reel, TikTok 9:16', 1080, 1920, (270, 380), None),
    'pin': ('Pinterest 2:3', 1000, 1500, (0, 0), None),
    'link': ('Anteprima dei link (Facebook, LinkedIn, X) 1,91:1', 1200, 630, (0, 0), None),
    'largo': ('Orizzontale 16:9 (YouTube, siti)', 1600, 900, (0, 0), None),
    'galleria': ('Gallerie Fiverr e Reedsy 1,66:1', 1280, 769, (0, 0), 5),
}
FUOCO = {'centro': (0.5, 0.5), 'alto': (0.5, 0.0), 'basso': (0.5, 1.0), 'sinistra': (0.0, 0.5), 'destra': (1.0, 0.5)}
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB'))


def window_spec():
    return {
        'titolo': 'Esporta per social e negozi', 'bottone': 'Esporta',
        'testo': 'Un’immagine nei formati dei social e delle gallerie, con le zone coperte delle storie.',
        'righe': [
            {'tipo': 'sezione', 'etichetta': 'Formati'},
            {'etichetta': 'Formati', 'tipo': 'spunte', 'chiave': 'formati',
             'predefinito': 'verticale,quadrato,storia,link',
             'voci': [[k, '%s · %d×%d' % (v[0], v[1], v[2])] for k, v in FORMATI.items()]},
            {'tipo': 'sezione', 'etichetta': 'Ritaglio'},
            {'etichetta': 'Immagine', 'tipo': 'popup', 'chiave': 'adatta', 'predefinito': 'adatta',
             'voci': [['adatta', 'Intera, su un fondo'], ['riempi', 'Riempie il formato (si taglia quello che avanza)']],
             'aiuto': 'Per una copertina «intera» è quasi sempre meglio: il titolo non si taglia'},
            {'etichetta': 'Fondo', 'tipo': 'popup', 'chiave': 'sfondo', 'predefinito': 'colore',
             'voci': [['colore', 'Un colore preso dall’immagine'], ['sfocato', 'L’immagine stessa, sfocata'],
                      ['bianco', 'Bianco'], ['nero', 'Nero']],
             'mostra_se': {'chiave': 'adatta', 'valori': ['adatta']}},
            {'etichetta': 'Parte da tenere', 'tipo': 'popup', 'chiave': 'fuoco', 'predefinito': 'centro',
             'voci': [['centro', 'Il centro'], ['alto', 'La parte alta'], ['basso', 'La parte bassa'],
                      ['sinistra', 'Il lato sinistro'], ['destra', 'Il lato destro']],
             'mostra_se': {'chiave': 'adatta', 'valori': ['riempi']},
             'aiuto': 'Guarda il provino: se si taglia qualcosa di importante, cambia qui'},
            {'tipo': 'sezione', 'etichetta': 'Da dove'},
            {'etichetta': 'Usa', 'tipo': 'popup', 'chiave': 'parte', 'predefinito': 'auto',
             'voci': [['auto', 'Il fronte, se è una copertina aperta'], ['intera', 'L’immagine intera']],
             'aiuto': 'Con una copertina fatta con Pecia il fronte si ritaglia esatto'},
        ],
    }


# ---------------------------------------------------------------- composizione
def colore_quieto(img):
    """Un colore di fondo dall'immagine: il più presente, smorzato perché l'immagine resti protagonista."""
    import colorsys
    small = img.convert('RGB').resize((64, max(1, round(64 * img.height / img.width))))
    pal = small.quantize(colors=6, method=Image.Quantize.MEDIANCUT)
    conta = sorted(pal.getcolors(), reverse=True)
    p = pal.getpalette()
    cols = [tuple(p[i * 3:i * 3 + 3]) for _, i in conta]
    scelto = next((c for c in cols if colorsys.rgb_to_hsv(*[v / 255 for v in c])[1] > 0.15), cols[0])
    h, s, v = colorsys.rgb_to_hsv(*[x / 255 for x in scelto])
    v = 0.22 if v < 0.55 else 0.9                       # molto scuro o molto chiaro: stacca dall'immagine
    s = min(s, 0.35) if v < 0.5 else min(s, 0.12)
    return tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h, s, v))


def riempi(img, W, H, fuoco):
    fx, fy = FUOCO.get(fuoco, (0.5, 0.5))
    k = max(W / img.width, H / img.height)
    w, h = round(img.width * k), round(img.height * k)
    g = img.resize((w, h), Image.LANCZOS)
    x, y = round((w - W) * fx), round((h - H) * fy)
    return g.crop((x, y, x + W, y + H))


def adatta(img, W, H, fasce, sfondo):
    alto, basso = fasce
    margine = round(min(W, H) * 0.06)                   # un po' d'aria attorno
    aw, ah = W - 2 * margine, H - alto - basso - 2 * margine
    k = min(aw / img.width, ah / img.height)
    w, h = round(img.width * k), round(img.height * k)
    if sfondo == 'sfocato':
        tela = riempi(img, W, H, 'centro').filter(ImageFilter.GaussianBlur(max(W, H) / 40))
        tela = Image.blend(tela, Image.new('RGB', (W, H), (0, 0, 0)), 0.25)
    else:
        col = {'bianco': (255, 255, 255), 'nero': (0, 0, 0)}.get(sfondo) or colore_quieto(img)
        tela = Image.new('RGB', (W, H), col)
    x = (W - w) // 2
    y = alto + margine + (ah - h) // 2
    # ombra morbida sotto l'immagine: la stacca dal fondo anche quando ne ha lo stesso colore
    r = max(4, round(min(W, H) / 70))
    ombra = Image.new('L', (W, H), 0)
    ImageDraw.Draw(ombra).rectangle((x, y + r // 2, x + w, y + h + r // 2), fill=110)
    ombra = ombra.filter(ImageFilter.GaussianBlur(r))
    tela = Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), tela, ombra)
    tela.paste(img.resize((w, h), Image.LANCZOS), (x, y))
    return tela


def provino(uscite, percorso):
    """Tutti i formati su un foglio, alla stessa altezza; le fasce coperte delle storie in rosso."""
    alto, gap, M = 420, 28, 40
    f = ImageFont.load_default(size=16)
    misura = ImageDraw.Draw(Image.new('L', (1, 1)))
    largo = lambda chiave, t: max(t.width, round(max(misura.textlength(FORMATI[chiave][0], font=f),
                                                      misura.textlength('0000 x 0000 px', font=f))))
    pezzi = []
    for chiave, im in uscite:
        k = alto / im.height
        t = im.resize((round(im.width * k), alto), Image.LANCZOS).convert('RGBA')
        sopra, sotto = FORMATI[chiave][3]
        if sopra or sotto:
            veli = Image.new('RGBA', t.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(veli)
            d.rectangle((0, 0, t.width, round(sopra * k)), fill=(220, 40, 40, 90))
            d.rectangle((0, t.height - round(sotto * k), t.width, t.height), fill=(220, 40, 40, 90))
            t = Image.alpha_composite(t, veli)
        pezzi.append((chiave, t.convert('RGB')))
    righe, riga, larga = [], [], 0
    for p in pezzi:                                     # va a capo oltre i 1800 px
        if riga and larga + largo(*p) > 1800:
            righe.append(riga)
            riga, larga = [], 0
        riga.append(p)
        larga += largo(*p) + gap
    if riga:
        righe.append(riga)
    W = max(sum(largo(*p) + gap for p in r) for r in righe) - gap + 2 * M
    H = M + len(righe) * (alto + 74) + 20
    foglio = Image.new('RGB', (W, H), (246, 245, 242))
    d = ImageDraw.Draw(foglio)
    y = M
    for r in righe:
        x = M
        for chiave, t in r:
            foglio.paste(t, (x, y))
            d.rectangle((x - 1, y - 1, x + t.width, y + t.height), outline=(200, 198, 192))
            nome, w, h = FORMATI[chiave][:3]
            d.text((x, y + alto + 8), nome, font=f, fill=(70, 70, 66))
            d.text((x, y + alto + 28), '%d x %d px' % (w, h), font=f, fill=(130, 130, 124))
            x += largo(chiave, t) + gap
        y += alto + 74
    foglio.save(percorso)


def main(args):
    scelte = {}
    if '--scelte' in args:
        i = args.index('--scelte')
        scelte = apri_copertina.scelte_da_testo(args[i + 1] if i + 1 < len(args) else '')
        args = args[:i] + args[i + 2:]
    if not args:
        sys.exit('Scegli nella libreria l’immagine da esportare.')
    formati = [f for f in (scelte.get('formati') or 'verticale,quadrato,storia,link').split(',') if f in FORMATI]
    if not formati:
        sys.exit('Scegli almeno un formato.')
    modo = 'riempi' if scelte.get('adatta') == 'riempi' else 'adatta'
    sfondo = scelte.get('sfondo') if scelte.get('sfondo') in ('colore', 'sfocato', 'bianco', 'nero') else 'colore'
    fuoco = scelte.get('fuoco') if scelte.get('fuoco') in FUOCO else 'centro'
    img, dati = apri_copertina.apri(args[0])
    if scelte.get('parte', 'auto') == 'intera':
        come = 'l’immagine intera'
    else:
        img, come = apri_copertina.fronte(img, dati, 'auto')
    sorgente = os.path.abspath(args[0])
    nome = os.path.splitext(os.path.basename(sorgente))[0]
    for suf in apri_copertina.SUFFISSI:
        if os.path.basename(sorgente).endswith(suf):
            nome = os.path.basename(sorgente)[:-len(suf)]
    cartella = os.path.join(cartella_uscite(sorgente), '%s – Social' % nome)
    os.makedirs(cartella, exist_ok=True)
    uscite, righe, note = [], [], []
    for chiave in formati:
        titolo, W, H, fasce, mb = FORMATI[chiave]
        im = riempi(img, W, H, fuoco) if modo == 'riempi' else adatta(img, W, H, fasce, sfondo)
        f = os.path.join(cartella, '%s_%s_%dx%d.jpg' % (nome, chiave, W, H))
        q = 90
        im.save(f, 'JPEG', quality=q, optimize=True, progressive=True, icc_profile=SRGB.tobytes())
        while mb and os.path.getsize(f) > mb * 1024 * 1024 and q > 60:   # sotto il peso massimo della piattaforma
            q -= 8
            im.save(f, 'JPEG', quality=q, optimize=True, progressive=True, icc_profile=SRGB.tobytes())
        uscite.append((chiave, im))
        righe.append('  %-52s %4d×%-4d  %5d KB  %s' % (titolo, W, H, round(os.path.getsize(f) / 1024),
                                                       os.path.basename(f)))
        perso = 1 - min(img.width / img.height, W / H) / max(img.width / img.height, W / H)
        if modo == 'riempi' and perso > 0.2:
            note.append('☐ %s: si taglia il %d%% dell’immagine. Guarda il provino; se si perde il titolo, usa «Intera, '
                        'su un fondo» o cambia la parte da tenere.' % (titolo, round(perso * 100)))
        if modo == 'riempi' and any(fasce):
            note.append('☐ %s: le fasce rosse del provino sono coperte dall’app (nome, pulsanti, risposte): '
                        'lì non devono stare titolo e autore.' % titolo)
        if min(img.width / W, img.height / H) < 1 and modo == 'riempi' or \
                modo == 'adatta' and max(W / img.width, H / img.height) > 1.6:
            note.append('☐ %s: l’immagine di partenza è piccola per questo formato (%d×%d px): può venire morbida.'
                        % (titolo, img.width, img.height))
    p = os.path.join(cartella, '%s_provino.png' % nome)
    provino(uscite, p)
    sep = '─' * 72
    R = ['ESPORTA PER SOCIAL E NEGOZI %s' % VERSIONE, sep, 'File: %s' % os.path.basename(sorgente),
         'Usata: %s (%d×%d px).' % (come, img.width, img.height),
         'Ritaglio: %s.' % ('riempie il formato, tenendo %s' % dict(window_spec()['righe'][5]['voci'])[fuoco].lower()
                            if modo == 'riempi' else 'intera su un fondo (%s)' % dict(
                                window_spec()['righe'][4]['voci'])[sfondo].lower()),
         '', 'FILE', sep] + righe + ['', 'DA CONTROLLARE', sep]
    R += ['  ' + n for n in note] or []
    R += ['  ☐ JPG in sRGB con il profilo dentro: i colori si vedono uguali su ogni schermo. Le misure sono quelle',
          '    consigliate oggi dalle piattaforme: cambiano spesso, controllale prima di una campagna.',
          '  ☐ Guarda il provino (%s): nelle storie le fasce rosse sono coperte dall’app.' % os.path.basename(p)]
    with open(os.path.join(cartella, '%s_social.txt' % nome), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(R) + '\n')
    return p


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--spec']:
        print(json.dumps(window_spec(), ensure_ascii=False))
        sys.exit(0)
    if a == ['--verifica']:
        print('Esporta per social e negozi', VERSIONE)
        sys.exit(0)
    print(main(a))
