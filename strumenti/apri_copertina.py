"""Apre una copertina per gli strumenti che la guardano (Palette dalla copertina, Miniatura in negozio):
un'immagine o un PDF (la prima pagina). Se è una copertina fatta con Pecia (l'anteprima PDF, l'IDML o il rapporto
delle misure), legge anche le misure, i colori e il corpo del titolo, e sa ritagliare il fronte esatto."""
import os, re, zipfile
from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = None
IMMAGINI = ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.webp')
SUFFISSI = ('_copertina_anteprima.pdf', '_copertina.idml', '_copertina_misure.txt', '_copertina.pecia')


def scelte_da_testo(testo):
    """«chiave=valore» separati da tabulazioni (il protocollo dell'app) → dizionario, tutto come testo."""
    return {k.strip(): str(v).strip() for k, v in (x.split('=', 1) for x in (testo or '').split('\t') if '=' in x)}


def _pecia(percorso):
    """La base dei file di una copertina fatta con Pecia («…/nome» di «nome_copertina_…»), o None."""
    for suf in SUFFISSI:
        if percorso.endswith(suf):
            base = percorso[:-len(suf)]
            if os.path.isfile(base + '_copertina_misure.txt'):
                return base
    return None


def _da_pdf(percorso, alto=2400):
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(percorso)
    try:
        pag = pdf[0]
        scala = alto / float(pag.get_height())
        return pag.render(scale=scala).to_pil().convert('RGB')
    finally:
        pdf.close()


def dati_pecia(base):
    """Misure (mm), colori (#hex) e corpo del titolo (pt) di una copertina fatta con Pecia."""
    d = {}
    testo = open(base + '_copertina_misure.txt', encoding='utf-8').read()
    m = re.search(r'Pagina rifilata\s+([\d.]+) × ([\d.]+) mm', testo)
    if m:
        d['rifilo'] = (float(m.group(1)), float(m.group(2)))
    m = re.search(r'File intero\s+([\d.]+) × ([\d.]+) mm', testo)
    if m:
        d['file'] = (float(m.group(1)), float(m.group(2)))
    m = re.search(r'Fronte\s+da ([\d.]+) a ([\d.]+) mm', testo)
    if m:
        d['fronte'] = (float(m.group(1)), float(m.group(2)))
    m = re.search(r'^Impaginazione: (.+)$', testo, re.M)
    if m:
        d['impaginazione'] = m.group(1).strip()
    for nome in ('Fondo', 'Testo', 'Titolo'):
        m = re.search(r'^  %s +#([0-9A-F]{6})' % nome, testo, re.M)
        if m:
            d[nome.lower()] = tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
    try:
        with zipfile.ZipFile(base + '_copertina.idml') as z:
            stili = z.read('Resources/Styles.xml').decode('utf-8')
        m = re.search(r'Name="Fronte – Titolo"[^>]*?PointSize="([\d.]+)"', stili)
        if m:
            d['corpo_titolo'] = float(m.group(1))
    except (OSError, KeyError, zipfile.BadZipFile):
        pass
    return d


def apri(percorso):
    """→ (immagine RGB intera, dati di Pecia o {}). Messaggi d'errore in italiano semplice."""
    p = os.path.abspath(percorso)
    base = _pecia(p)
    dati = dati_pecia(base) if base else {}
    if base and not p.lower().endswith(IMMAGINI + ('.pdf',)):
        p = base + '_copertina_anteprima.pdf'           # dall'IDML o dalle misure si guarda l'anteprima
        if not os.path.isfile(p):
            raise SystemExit('Manca l’anteprima PDF di questa copertina: rifalla con Crea copertina.')
    est = os.path.splitext(p)[1].lower()
    try:
        if est == '.pdf':
            img = _da_pdf(p)
        elif est in IMMAGINI:
            img = ImageOps.exif_transpose(Image.open(p))
            if img.mode in ('RGBA', 'LA', 'P', 'PA'):
                img = img.convert('RGBA')
                fondo = Image.new('RGBA', img.size, (255, 255, 255, 255))
                fondo.alpha_composite(img)
                img = fondo
            img = img.convert('RGB')
        else:
            raise SystemExit('Scegli un’immagine (JPG, PNG, TIFF) o il PDF della copertina.')
    except SystemExit:
        raise
    except Exception:
        raise SystemExit('Non riesco ad aprire questo file come immagine: è danneggiato o di un tipo che non conosco.')
    return img, dati


def fronte(img, dati, come='auto'):
    """Il solo fronte. Con una copertina di Pecia lo ritaglia esatto (senza abbondanza); altrimenti, se l'immagine
    è più larga che alta (copertina aperta), prende la parte destra in proporzione 2:3.
    → (immagine, come l'ho preso)"""
    if come in ('auto', 'aperta') and dati.get('fronte') and dati.get('file') and dati.get('rifilo'):
        fw, fh = dati['file']
        x0, x1 = dati['fronte']
        ab = (fh - dati['rifilo'][1]) / 2
        k = img.width / fw
        return img.crop((round(x0 * k), round(ab * k), round(x1 * k), round((fh - ab) * k))), \
            'il fronte esatto, dalle misure della copertina fatta con Pecia'
    if come == 'aperta' or (come == 'auto' and img.width > img.height):
        w = round(img.height * 2 / 3)
        return img.crop((img.width - w, 0, img.width, img.height)), \
            'la parte destra dell’immagine, in proporzione 2:3 (copertina aperta)'
    return img, 'l’immagine intera'
