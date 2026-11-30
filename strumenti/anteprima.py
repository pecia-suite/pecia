#!/usr/bin/env python3
"""Anteprime per l'interfaccia di Pecia.

Uso:  anteprima.py PERCORSO [LATO_MAX] [QUANTE]
PERCORSO può essere un'immagine, un PDF (si vede la prima pagina) o una cartella di immagini.
Stampa un elenco JSON: [{"nome": "...", "img": "data:image/jpeg;base64,..."}]. Elenco vuoto se non c'è nulla da mostrare.
Non scrive nessun file e non tocca l'originale.
"""
import sys, os, io, json, base64
from PIL import Image, ImageOps

IMMAGINI = ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.webp', '.gif', '.bmp')
Image.MAX_IMAGE_PIXELS = None


def in_data_url(im, lato):
    im = ImageOps.exif_transpose(im)
    if im.mode in ('RGBA', 'LA', 'P', 'PA'):
        im = im.convert('RGBA')
        fondo = Image.new('RGBA', im.size, (255, 255, 255, 255))
        fondo.alpha_composite(im)
        im = fondo
    if im.mode in ('I;16', 'I', 'F'):
        im = im.convert('L')
    im = im.convert('RGB') if im.mode not in ('L', 'RGB') else im
    im.thumbnail((lato, lato), Image.LANCZOS)
    buf = io.BytesIO()
    im.convert('RGB').save(buf, 'JPEG', quality=82)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def da_immagine(p, lato):
    with Image.open(p) as im:
        im.draft('RGB', (lato * 2, lato * 2))
        im.load()
        return in_data_url(im, lato)


def da_pdf(p, lato):
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(p)
    try:
        pagina = pdf[0]
        w, h = pagina.get_size()
        im = pagina.render(scale=lato / max(w, h)).to_pil()
        return in_data_url(im, lato)
    finally:
        pdf.close()


def main(args):
    if not args:
        return []
    p = args[0]
    lato = int(args[1]) if len(args) > 1 else 900
    quante = int(args[2]) if len(args) > 2 else 12
    if os.path.isdir(p):
        nomi = [f for f in sorted(os.listdir(p)) if f.lower().endswith(IMMAGINI) and not f.startswith('.')][:quante]
        voci = [(os.path.join(p, f), f) for f in nomi]
    elif os.path.isfile(p) and p.lower().endswith(IMMAGINI + ('.pdf',)):
        voci = [(p, os.path.basename(p))]
    else:
        return []
    out = []
    for percorso, nome in voci:
        try:
            img = da_pdf(percorso, lato) if percorso.lower().endswith('.pdf') else da_immagine(percorso, lato)
            out.append({'nome': nome, 'img': img})
        except Exception:
            continue          # un file illeggibile non ferma le altre anteprime
    return out


if __name__ == '__main__':
    print(json.dumps(main(sys.argv[1:]), ensure_ascii=False))
