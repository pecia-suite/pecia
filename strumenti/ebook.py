#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["lxml", "pdfplumber", "pypdf", "pypdfium2", "pillow"]
# ///
"""
Ebook – dal PDF finale del libro a un EPUB 3 a testo che scorre (reflowable), pronto per KDP e gli altri store.

Uso:  ebook.py LIBRO.pdf [COPERTINA.jpg|.png] [--scelte "chiave=valore<TAB>…"]
      ebook.py --spec [LIBRO.pdf]   (la finestra delle scelte, in JSON)
Scrive «<nome>.epub» e «<nome>_ebook.txt» accanto al PDF. L'ultima riga stampata è il percorso dell'EPUB.

Parte dal PDF definitivo perché le ultime correzioni si fanno in pagina: il testo giusto sta lì.
Cosa fa:
  - ricostruisce paragrafi, corsivi, grassetti, titoli e note (stesso lettore di Pulisci per i PDF);
  - toglie numeri di pagina, testatine, l'indice stampato, i «finito di stampare», gli occhietti;
  - divide il libro nei capitoli dai titoli e fa l'indice cliccabile;
  - porta le note in fondo al libro con il collegamento di andata e ritorno (finestrella su Kindle e Apple Books);
  - immagini ridotte per i lettori, didascalie sotto; le pagine disegnate a vettori (es. alberi genealogici)
    diventano immagini;
  - copertina dall'immagine del fronte, se la selezioni insieme al PDF;
  - rapporto con parole del PDF e dell'EPUB, note, immagini e cosa controllare.
"""
import sys, os, re, io, json, uuid, zipfile, datetime, collections, html

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pulisci
import da_pdf
import controlla_pdf as cp
from condivisi import avanzamento

VERSIONE = '1.1'
LINGUE = {'it': ('it', 'Italiano'), 'en-US': ('en-US', 'Inglese (US)'), 'en-GB': ('en-GB', 'Inglese (UK)'),
          'es': ('es', 'Spagnolo'), 'fr': ('fr', 'Francese'), 'de': ('de', 'Tedesco')}
STAMPA_SOLO = re.compile(r'finito di stampare|printed in|stampato (presso|da|nel)|stampa:\s', re.I)
TITOLI_INDICE = re.compile(r'^(indice|sommario|contents|table of contents|índice)$', re.I)
TITOLI_BIBLIO = re.compile(r'bibliograf|riferimenti|references|sources|fonti', re.I)
TITOLI_NOTE = re.compile(r'^(note|notes)$', re.I)
NOJOIN = da_pdf.NOJOIN


# ---------------------------------------------------------------- lettura del PDF
class LibroPdf(da_pdf.PdfManuscript):
    """Il PDF di un libro impaginato: come un manoscritto, più le pagine disegnate a vettori."""

    def __init__(self, path, modello, known=None):
        self.known = known   # dizionario: «dura-mente» a fine riga è «duramente», non una parola composta
        super().__init__(path, modello)

    def _collect_images(self, pdf):
        out = super()._collect_images(pdf)
        self.vettoriali = []
        for pi, p in enumerate(pdf.pages):
            shapes = list(p.rects) + list(p.lines) + list(p.curves)
            if len(shapes) <= 20:
                continue
            x0 = min(s['x0'] for s in shapes)
            x1 = max(s['x1'] for s in shapes)
            y0 = min(s['top'] for s in shapes)
            y1 = max(s['bottom'] for s in shapes)
            if (x1 - x0) * (y1 - y0) < 0.08 * p.width * p.height:
                continue  # filetti e piccoli fregi
            # le scritte dentro il disegno fanno parte dell'immagine; il titolo sopra resta testo
            for ln in self.lines:
                if ln.page == pi and ln.kind == 'testo' and ln.top >= y0 - 2 and ln.bottom <= y1 + 2 \
                        and ln.size <= self.base_size + 0.5:
                    ln.kind = 'grafica'
                    x0, x1 = min(x0, ln.x0), max(x1, ln.x1)
            rid = 'vettoriale%d' % pi
            self._media[rid] = (render_region(self.path, pi, (x0 - 6, y0 - 6, x1 + 6, y1 + 6)), '.png')
            out.append({'page': pi, 'top': y0, 'bottom': y1, 'rid': rid})
            self.vettoriali.append(pi + 1)
        out.sort(key=lambda im: (im['page'], im['top']))
        return out

    def _line_cells(self, ln, refs):
        cells = super()._line_cells(ln, refs)
        # il richiamo porta anche la pagina, per abbinarlo alla nota giusta se la numerazione ricomincia
        pages = {str(r[3]): r[0] for r in refs}
        for c in cells:
            if c.ch == da_pdf.TOK_FN and c.data in pages:
                c.data = '%s@%d' % (c.data, pages[c.data])
        return cells

    def note_list(self):
        """[(numero, pagina, [Para])] nell'ordine del libro"""
        lines = [ln for ln in self.lines if ln.kind == 'nota']
        paras = self._build(lines, {}, 'nota')
        starts = {id(ln): n for ln, n in zip([l for l in lines if l.note_start], self.nums)}
        out = []
        for p in paras:
            fl = getattr(p, 'first_line', None)
            if fl is not None and id(fl) in starts:
                n = starts[id(fl)]
                out.append([str(n[3]), n[0], []])
            if out and p.cells:
                out[-1][2].append(p)
        return out


def dizionario(lang):
    """funzione parola → nota al dizionario della lingua del libro (None se i dizionari mancano)"""
    try:
        import testo_check
        d = testo_check.Dizionari(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dizionari'))
        code = {'it': 'it_IT', 'en-US': 'en_US', 'en-GB': 'en_GB', 'es': 'es_ES'}.get(lang)
        codes = [c for c in [code, 'it_IT', 'en_US', 'es_ES'] if c and d.has(c)]
        if not codes:
            return None
        # un nome proprio spezzato a fine riga («Sar-/miento») si riunisce; i doppi nomi hanno la maiuscola dopo
        return lambda w: w[:1].isupper() or any(d.known(w, c) or d.known(w.lower(), c) for c in codes)
    except Exception:
        return None


MM = 25.4 / 72
BLEEDS = (3.175, 0.0, 3.0, 5.0)              # abbondanze comuni in mm (KDP prima, poi nessuna, tipografia, ampia)
PAPERS = (0.0572, 0.0635, 0.0596, 0.07, 0.1)  # spessore per pagina in mm (KDP bianca, crema, colore; tipografie)


def front_cover(path, trim_w, trim_h, pages):
    """Il fronte della copertina come immagine. Se il file è la copertina aperta (quarta + dorso + fronte,
    con o senza abbondanza) ritaglia il fronte: la misura della pagina viene dal PDF interno, l'abbondanza
    e il dorso si ricavano dalle proporzioni (dorso atteso = pagine × spessore della carta)."""
    from PIL import Image
    trim = None
    if path.lower().endswith('.pdf'):
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(path)
        page = doc[0]
        try:
            from pypdf import PdfReader
            pg = PdfReader(path).pages[0]
            mb, tb = pg.mediabox, pg.trimbox
            if (float(tb.width), float(tb.height)) != (float(mb.width), float(mb.height)):
                trim = (float(tb.left) - float(mb.left), float(mb.top) - float(tb.top), float(tb.width), float(tb.height))
        except Exception:
            trim = None
        scale = 2700 / page.get_height()
        im = page.render(scale=scale).to_pil().convert('RGB')
        if trim:
            x, y, w, h = [v * scale for v in trim]
            im = im.crop((round(x), round(y), round(x + w), round(y + h)))
    else:
        im = Image.open(path)
        im.load()
        im = im.convert('RGB') if im.mode not in ('RGB', 'L') else im
    W, H = im.size
    if W / H < 0.95:
        return im, 'fronte usato così com’è'
    # copertina aperta: se il PDF aveva il rifilo l'abbondanza è già tolta
    best = None
    for b in ((0.0,) if trim else BLEEDS):
        s = H / (trim_h + 2 * b)                      # pixel per mm
        spine = W / s - 2 * trim_w - 2 * b
        if spine < -1:
            continue
        for t in PAPERS:
            err = abs(spine - pages * t)
            if best is None or err < best[0] - 0.3:   # a parità vince la prima (KDP)
                best = (err, b, s, spine)
    if best is None or best[0] > max(3.0, 0.25 * best[3]):
        # proporzioni che non tornano: prendo la metà destra alla proporzione della pagina
        fw = round(H * trim_w / trim_h)
        return im.crop((W - fw, 0, W, H)), 'copertina aperta: preso il fronte a destra (misure non riconosciute, controllalo)'
    _, b, s, spine = best
    x1 = W - b * s
    x0 = x1 - trim_w * s
    y0, y1 = b * s, H - b * s
    front = im.crop((round(x0), round(y0), round(x1), round(y1)))
    return front, ('copertina aperta: ritagliato il fronte (dorso %.1f mm, abbondanza %s)'
                   % (spine, ('%g mm' % b) if not trim else 'già esclusa dal rifilo del PDF'))


def render_region(pdf_path, page_index, box, scale=3.0):
    """una zona di pagina come PNG (per i disegni vettoriali)"""
    import pypdfium2 as pdfium
    from PIL import Image
    doc = pdfium.PdfDocument(pdf_path)
    page = doc[page_index]
    img = page.render(scale=scale).to_pil().convert('L')
    x0, y0, x1, y1 = [max(0, v) * scale for v in box]
    img = img.crop((int(x0), int(y0), int(min(x1, img.width)), int(min(y1, img.height))))
    buf = io.BytesIO()
    img.save(buf, 'PNG', optimize=True)
    return buf.getvalue()


# ---------------------------------------------------------------- testo → HTML
def count_words(text):
    """parole per il controllo di completezza: i trattini a fine riga non devono contare"""
    return len(re.findall(r'\w+', re.sub(r'[-\u2010\u00ad]\s*', '', text)))


def esc(s):
    return html.escape(s, quote=False)


def para_size(p):
    sizes = collections.Counter()
    for c in p.cells:
        if c.ch.isalpha():
            sizes[c.props.get('size')] += 1
    return sizes.most_common(1)[0][0] if sizes else None


def share(p, key):
    letters = [c for c in p.cells if c.ch.isalpha()]
    return sum(1 for c in letters if c.props.get(key)) / len(letters) if letters else 0


def plain(p):
    return ''.join(c.ch for c in p.cells if c.ch not in pulisci.TOKENS).strip()


def inline_html(cells, notes_ref):
    """celle → HTML con corsivi, grassetti e richiami di nota"""
    out, cur_i, cur_b = [], False, False
    for c in cells:
        if c.ch == da_pdf.TOK_FN:
            href = notes_ref(c.data)
            if href:
                if cur_b:
                    out.append('</b>'); cur_b = False
                if cur_i:
                    out.append('</i>'); cur_i = False
                out.append(href)
            continue
        if c.ch in pulisci.TOKENS:
            continue
        i, b = bool(c.props.get('i')), bool(c.props.get('b'))
        if c.ch == ' ':
            i, b = cur_i, cur_b   # uno spazio non apre né chiude un corsivo
        if b != cur_b or i != cur_i:
            if cur_b:
                out.append('</b>')
            if cur_i:
                out.append('</i>')
            cur_i = cur_b = False
            if i:
                out.append('<i>'); cur_i = True
            if b:
                out.append('<b>'); cur_b = True
        out.append(esc(c.ch))
    if cur_b:
        out.append('</b>')
    if cur_i:
        out.append('</i>')
    s = ''.join(out).strip()
    s = re.sub(r'\s+', ' ', s)
    return s.replace('<i> ', ' <i>').replace(' </i>', '</i> ')


# ---------------------------------------------------------------- struttura del libro
def classify(paras, base, block):
    """ogni paragrafo: titolo, immagine, didascalia, citazione, firma, centro, testo, vuoto"""
    items = []
    prev = None
    first_on_page = {}
    for p in paras:
        for ln in getattr(p, 'plines', []):
            first_on_page.setdefault(ln.page, ln)
    for p in paras:
        img = [c for c in p.cells if c.ch == da_pdf.TOK_IMG]
        t = plain(p)
        if img:
            for c in img:
                items.append({'k': 'img', 'rid': c.data, 'p': p})
            prev = 'img'
            continue
        if not t:
            items.append({'k': 'vuoto', 'p': p})
            continue
        size = para_size(p) or base
        lines = getattr(p, 'plines', [])
        page = lines[0].page if lines else None
        b = block.get(page % 2) if page is not None else None
        bold = share(p, 'b')
        if (size >= base + 2.5 or (bold > 0.8 and size >= base + 0.9)) and len(t) < 140:
            k = 'titolo'
        elif prev == 'img' and len(t) < 500 and (size < base - 0.3 or p.jc == 'C' or share(p, 'i') > 0.8):
            k = 'didascalia'
        elif p.jc == 'C' and len(t) < 80 and not re.search(r'[.;:,]$', t) and lines and \
                lines[0] is first_on_page.get(page):
            k = 'titolo'   # titolo in corpo normale, da solo in apertura di pagina
        elif p.jc == 'R' or getattr(p, 'rientro', 0) or (p.jc != 'C' and b and lines and all(l.x0 - b[0] > 60 for l in lines)
                                                         and len(lines) <= 3 and len(t) < 200):
            k = 'firma'
        elif size < base - 0.3 or (b and len(lines) >= 2 and all(l.x0 - b[0] > 8 for l in lines)
                                   and all(b[1] - l.x1 > 8 for l in lines[:-1])):
            k = 'citazione'
        elif p.jc == 'C':
            k = 'centro'
        else:
            k = 'testo'
        items.append({'k': k, 'p': p, 'page': page, 'size': size})
        prev = k
    return items


def sections(items):
    """[{'titolo': [Para], 'items': [...]}] – il primo, senza titolo, è il frontespizio"""
    secs = [{'titolo': [], 'items': [], 'page': 0}]
    for it in items:
        if it['k'] == 'titolo':
            cur = secs[-1]
            # due righe di titolo di seguito sulla stessa pagina = un titolo solo (titolo + sottotitolo)
            if cur['titolo'] and not any(x['k'] != 'vuoto' for x in cur['items']) and it.get('page') == cur['page']:
                cur['titolo'].append(it['p'])
                continue
            secs.append({'titolo': [it['p']], 'items': [], 'page': it.get('page')})
        else:
            secs[-1]['items'].append(it)
    # frontespizio, colophon, occhietti: tutto prima della prima sezione con almeno due paragrafi di testo
    first = next((i for i, sec in enumerate(secs) if sec['titolo'] and
                  sum(1 for x in sec['items'] if x['k'] == 'testo') >= 2), None)
    if first and first > 1:
        front = {'titolo': [], 'items': [], 'page': 0}
        for sec in secs[:first]:
            front['items'] += [{'k': 'centro', 'p': p, 'page': sec['page'],
                                'size': para_size(p)} for p in sec['titolo']] + sec['items']
        secs = [front] + secs[first:]
    return secs


def rebuild_hanging(items, m):
    """bibliografie a rientro sporgente: una voce comincia a sinistra, le righe seguenti sono rientrate"""
    lines = []
    for it in items:
        if it['k'] in ('img', 'vuoto'):
            continue
        lines += getattr(it['p'], 'plines', [])
    if len(lines) < 4:
        return items
    left = {}
    for ln in lines:
        b = m.block.get(ln.page % 2)
        left[id(ln)] = (ln.x0 - b[0]) if b else 0
    ind = [v for v in left.values() if 6 <= v <= 30]
    if len(ind) < 0.3 * len(lines):
        return items   # non è a rientro sporgente
    entries, cur = [], []
    for ln in lines:
        if left[id(ln)] < 5 and cur:
            entries.append(cur)
            cur = []
        cur.append(ln)
    if cur:
        entries.append(cur)
    out = []
    for e in entries:
        cells = []
        for j, ln in enumerate(e):
            lc = m._line_cells(ln, [])
            if cells:
                prev = ''.join(c.ch for c in cells[-2:])
                if prev.endswith('-') and lc and lc[0].ch.islower() and not prev.endswith(' -'):
                    cells.pop()
                else:
                    cells.append(pulisci.Cell(' ', {}))
            cells += lc
        p = pulisci.Para(cells, None)
        p.plines = e
        out.append({'k': 'testo', 'p': p, 'page': e[0].page, 'size': e[0].size})
    return out


# ---------------------------------------------------------------- EPUB
CSS = """@charset "utf-8";
body { font-family: serif; line-height: 1.4; margin: 0 2%; }
p { margin: 0; text-indent: 1.2em; text-align: justify; -webkit-hyphens: auto; hyphens: auto; widows: 2; orphans: 2; }
p.noind, p.centro, p.firma, .front p, figcaption p, blockquote p, .biblio p { text-indent: 0; }
p.centro { text-align: center; }
p.firma { text-align: right; margin-top: 0.6em; }
p.firma + p.firma { margin-top: 0; }
p.stacco { margin-top: 1.2em; }
h1 { font-size: 1.35em; font-weight: bold; text-align: center; margin: 2.5em 0 1.6em; -webkit-hyphens: none; hyphens: none; page-break-after: avoid; }
h1 .sotto { display: block; font-size: 0.8em; font-weight: normal; font-style: italic; margin-top: 0.4em; }
blockquote { margin: 1em 1.5em; font-size: 0.95em; }
figure { margin: 1.4em 0; text-align: center; page-break-inside: avoid; }
figure img { max-width: 100%; height: auto; }
figcaption { font-size: 0.85em; margin-top: 0.5em; text-align: center; }
figcaption p { text-align: center; }
.front { text-align: center; }
.front p { text-align: center; margin: 0.4em 0; }
.front p.grande { font-size: 1.6em; font-weight: bold; margin: 1.2em 0 0.4em; }
.front p.medio { font-size: 1.15em; margin: 0.8em 0; }
.front p.piccolo { font-size: 0.8em; }
.biblio p { margin: 0 0 0.5em 1.5em; text-indent: -1.5em; text-align: left; }
section.endnotes ol { font-size: 0.9em; padding-left: 1.6em; }
section.endnotes li { margin-bottom: 0.6em; }
section.endnotes p { text-indent: 0; }
a.noteref { vertical-align: super; font-size: 0.7em; line-height: 0; text-decoration: none; }
a.backlink { text-decoration: none; }
img.cover { display: block; margin: 0 auto; max-width: 100%; max-height: 100%; }
"""

XHTML = """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{lang}" lang="{lang}">
<head>
<meta charset="utf-8"/>
<title>{title}</title>
<link rel="stylesheet" type="text/css" href="../css/stile.css"/>
</head>
<body{bodyattr}>
{body}
</body>
</html>
"""


def window_spec(pdf=None):
    tit, aut = '', ''
    if pdf and os.path.exists(pdf):
        try:
            from pypdf import PdfReader
            md = PdfReader(pdf).metadata or {}
            tit = (md.get('/Title') or '').strip()
        except Exception:
            pass
    return {'titolo': 'Crea ebook', 'bottone': 'Crea EPUB',
            'testo': 'EPUB a testo che scorre, dal PDF finale.',
            'righe': [
                {'tipo': 'sezione', 'etichetta': 'Dati del libro'},
                {'etichetta': 'Titolo', 'tipo': 'campo', 'chiave': 'titolo', 'predefinito': tit,
                 'suggerimento': 'vuoto = dal frontespizio'},
                {'etichetta': 'Sottotitolo', 'tipo': 'campo', 'chiave': 'sottotitolo', 'suggerimento': 'facoltativo'},
                {'etichetta': 'Autore', 'tipo': 'campo', 'chiave': 'autore', 'suggerimento': 'vuoto = dal frontespizio'},
                {'etichetta': 'Editore', 'tipo': 'campo', 'chiave': 'editore', 'suggerimento': 'facoltativo'},
                {'etichetta': 'ISBN dell’ebook', 'tipo': 'campo', 'chiave': 'isbn',
                 'suggerimento': 'facoltativo', 'aiuto': 'Non quello del cartaceo; su KDP non serve (Amazon dà l’ASIN)'},
                {'tipo': 'sezione', 'etichetta': 'Ebook'},
                {'etichetta': 'Lingua', 'tipo': 'popup', 'chiave': 'lingua',
                 'voci': [[k, v[1]] for k, v in LINGUE.items()]},
                {'etichetta': 'Copertina', 'tipo': 'popup', 'chiave': 'copertina',
                 'voci': [['auto', 'Quella selezionata, o con «copertina» nel nome'],
                          ['scegli', 'Scelgo un file (anche la copertina aperta)'],
                          ['no', 'Nessuna']],
                 'aiuto': 'Anche la copertina aperta (quarta, dorso e fronte): il fronte lo ritaglio io'},
                {'etichetta': 'Rientro dei paragrafi', 'tipo': 'popup', 'chiave': 'rientro',
                 'voci': [['dopo', 'Non dopo titoli e immagini (uso ebook)'], ['tutti', 'Su tutti (come il libro)']]},
            ]}


def main(pdf_path, cover_path=None, scelte=None):
    scelte = scelte or {}
    pdf_path = os.path.abspath(pdf_path)
    base_name = os.path.splitext(pdf_path)[0]
    pdf_path, doppi = cp.pagine_singole(pdf_path)     # PDF esportato a doppie pagine: pagine vere
    if doppi:
        import atexit
        atexit.register(lambda p=pdf_path: os.path.exists(p) and os.remove(p))
    lang = LINGUE.get(scelte.get('lingua') or 'it', LINGUE['it'])[0]
    avanzamento.passo(0, 5, 'Leggo il libro')
    m = LibroPdf(pdf_path, pulisci, known=dizionario(lang))
    paras, _ = m.body_paragraphs()
    notes = m.note_list()
    base = m.base_size
    avanzamento.passo(1, 5, 'Riconosco capitoli e note')
    items = classify(paras, base, m.block)
    secs = sections(items)
    tolti = []
    words_tolte = 0

    # parti solo per la stampa
    keep = []
    for s in secs:
        tt = ' '.join(plain(p) for p in s['titolo'])
        if TITOLI_INDICE.match(tt.strip()):
            words_tolte += count_words(tt) + sum(count_words(plain(it['p'])) for it in s['items'] if it['k'] not in ('img', 'vuoto'))
            tolti.append('indice stampato («%s», pag. %s)' % (tt, (s['page'] or 0) + 1))
            continue
        new_items = []
        for it in s['items']:
            if it['k'] not in ('img', 'vuoto') and STAMPA_SOLO.search(plain(it['p'])):
                words_tolte += count_words(plain(it['p']))
                tolti.append('«%s»' % plain(it['p'])[:60])
                continue
            new_items.append(it)
        s['items'] = new_items
        has_content = any(it['k'] != 'vuoto' for it in s['items'])
        if s['titolo'] and not has_content:
            words_tolte += count_words(tt)
            tolti.append('pagina con il solo titolo «%s» (pag. %s)' % (tt, (s['page'] or 0) + 1))
            continue
        if not s['titolo'] and not has_content:
            continue
        keep.append(s)
    secs = keep

    # titolo e autore: dalla finestra o dal frontespizio (le righe più grandi prima del primo capitolo)
    front = secs[0] if secs and not secs[0]['titolo'] else None
    big = []
    if front:
        big = sorted([it for it in front['items'] if it['k'] not in ('img', 'vuoto')],
                     key=lambda it: -(it.get('size') or 0))
    md_title = ''
    try:
        from pypdf import PdfReader
        md_title = ((PdfReader(pdf_path).metadata or {}).get('/Title') or '').strip()
    except Exception:
        pass
    titolo = scelte.get('titolo') or md_title or (plain(big[0]['p']) if big else os.path.basename(base_name))
    titolo = re.sub(r'\s+', ' ', titolo).strip()
    if titolo.isupper():
        titolo = titolo.title() if len(titolo) > 3 else titolo
    autore = scelte.get('autore') or ''
    if not autore and front:
        caps = [plain(it['p']) for it in front['items'] if it['k'] not in ('img', 'vuoto')
                and plain(it['p']).isupper() and 1 <= len(plain(it['p']).split()) <= 4
                and plain(it['p']).lower() != titolo.lower()]
        if caps:
            autore = caps[0].title()
    editore = scelte.get('editore', '')
    isbn = re.sub(r'[^0-9Xx]', '', scelte.get('isbn', ''))
    ident = ('urn:isbn:' + isbn) if isbn else ('urn:uuid:' + str(uuid.uuid5(uuid.NAMESPACE_URL, titolo + '|' + autore)))

    # note: abbinate ai richiami in ordine di lettura (numero uguale, stessa pagina o dopo)
    note_seq = []           # (numero originale, paragrafi)
    used = [False] * len(notes)
    ref_map = {}            # data del richiamo → indice progressivo

    def note_for(data):
        if data in ref_map:
            return ref_map[data]
        num, _, pg = data.partition('@')
        pg = int(pg) if pg else -1
        for i, (n, npg, ps) in enumerate(notes):
            if not used[i] and n == num and npg >= pg:
                used[i] = True
                note_seq.append((n, ps))
                ref_map[data] = len(note_seq)
                return len(note_seq)
        ref_map[data] = None
        return None

    # file dei capitoli
    avanzamento.passo(2, 5, 'Scrivo i capitoli')
    files = []            # (id, nome file, titolo per l'indice, html)
    images = []           # (nome file, bytes, media-type)
    img_names = {}
    small_imgs = []
    sec_of_note = {}

    seen_data = {}

    def img_file(rid, dedupe=False):
        if rid in img_names:
            return img_names[rid]
        data, ext = m.media(rid)
        if not data:
            return None
        from PIL import Image
        try:
            probe = Image.open(io.BytesIO(data)).convert('L').resize((24, 24))
            sig = probe.tobytes()
        except Exception:
            sig = data[:64]
        if dedupe:   # nel frontespizio: lo stesso logo su frontespizio e colophon basta una volta
            for old_sig, old_name in seen_data.items():
                if len(old_sig) == len(sig) and sum(abs(a - b) for a, b in zip(old_sig, sig)) / len(sig) < 6:
                    img_names[rid] = old_name
                    return None
        from PIL import Image
        try:
            im = Image.open(io.BytesIO(data))
            im.load()
        except Exception:
            return None
        if max(im.size) < 600:
            small_imgs.append(rid)
        if max(im.size) > 1600:
            r = 1600 / max(im.size)
            im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
        buf = io.BytesIO()
        if ext == '.png' or im.mode in ('RGBA', 'LA', 'P'):
            if im.mode == 'CMYK':
                im = im.convert('RGB')
            im.save(buf, 'PNG', optimize=True)
            name, mt = 'img%02d.png' % (len(images) + 1), 'image/png'
        else:
            if im.mode not in ('RGB', 'L'):
                im = im.convert('RGB')
            im.save(buf, 'JPEG', quality=85, optimize=True, progressive=True)
            name, mt = 'img%02d.jpg' % (len(images) + 1), 'image/jpeg'
        images.append((name, buf.getvalue(), mt))
        img_names[rid] = name
        seen_data[sig] = name
        return name

    words_epub = 0
    indent_all = scelte.get('rientro') == 'tutti'
    for si, s in enumerate(secs):
        fname = 'cap%02d.xhtml' % si
        cur_file = fname

        def noteref(data, fname=fname):
            k = note_for(data)
            if k is None:
                return ''
            sec_of_note[k] = fname
            return ('<a class="noteref" epub:type="noteref" role="doc-noteref" id="rimando%d" '
                    'href="note.xhtml#nota%d">%d</a>' % (k, k, k))

        out = []
        is_front = not s['titolo']
        biblio = bool(s['titolo']) and bool(TITOLI_BIBLIO.search(' '.join(plain(p) for p in s['titolo'])))
        if s['titolo']:
            main_t = inline_html(s['titolo'][0].cells, noteref)
            subs = ''.join('<span class="sotto">%s</span>' % inline_html(p.cells, noteref) for p in s['titolo'][1:])
            out.append('<h1>%s%s</h1>' % (main_t, subs))
            toc_title = re.sub('<[^>]+>', '', main_t)
        else:
            toc_title = 'Frontespizio'
        noind = not indent_all
        i = 0
        its = s['items']
        if biblio:
            out.append('<div class="biblio">')
            its = rebuild_hanging(its, m)
        while i < len(its):
            it = its[i]
            k = it['k']
            if k == 'vuoto':
                noind = True
                i += 1
                continue
            if k == 'img':
                name = img_file(it['rid'], dedupe=is_front)
                cap = None
                if name and i + 1 < len(its) and its[i + 1]['k'] == 'didascalia':
                    cap = its[i + 1]
                    i += 1
                if name:
                    alt = esc(plain(cap['p'])[:150]) if cap else ''
                    fig = '<figure><img src="../img/%s" alt="%s"/>' % (name, alt)
                    if cap:
                        fig += '<figcaption><p>%s</p></figcaption>' % inline_html(cap['p'].cells, noteref)
                        words_epub += len(plain(cap['p']).split())
                    out.append(fig + '</figure>')
                noind = not indent_all
                i += 1
                continue
            text = inline_html(it['p'].cells, noteref)
            words_epub += len(plain(it['p']).split())
            if is_front:
                size = it.get('size') or base
                cls = 'grande' if size >= base + 4 else 'medio' if size >= base + 1 else 'piccolo' if size < base - 0.5 else ''
                out.append('<p%s>%s</p>' % (' class="%s"' % cls if cls else '', text))
            elif k == 'citazione':
                block = [text]
                while i + 1 < len(its) and its[i + 1]['k'] == 'citazione':
                    i += 1
                    block.append(inline_html(its[i]['p'].cells, noteref))
                    words_epub += len(plain(its[i]['p']).split())
                out.append('<blockquote>%s</blockquote>' % ''.join('<p>%s</p>' % b for b in block))
                noind = not indent_all
            elif k in ('firma', 'centro', 'didascalia'):
                out.append('<p class="%s">%s</p>' % ('firma' if k == 'firma' else 'centro', text))
                noind = not indent_all
            else:
                cls = 'noind' if (noind and not biblio) else ''
                if its[i - 1]['k'] == 'vuoto' if i > 0 else False:
                    cls = (cls + ' stacco').strip()
                out.append('<p%s>%s</p>' % (' class="%s"' % cls if cls else '', text))
                noind = False
            i += 1
        if biblio:
            out.append('</div>')
        body = '\n'.join(out)
        if is_front:
            body = '<section class="front" epub:type="titlepage">\n%s\n</section>' % body
        else:
            body = '<section epub:type="chapter" role="doc-chapter">\n%s\n</section>' % body
        words_epub += sum(len(plain(p).split()) for p in s['titolo'])
        files.append(('c%02d' % si, fname, toc_title, XHTML.format(lang=lang, title=esc(toc_title), body=body, bodyattr='')))

    # note
    if note_seq:
        lis = []
        for k, (n, ps) in enumerate(note_seq, 1):
            parts = []
            for j, p in enumerate(ps):
                cells = [c for c in p.cells if c.ch != da_pdf.TOK_FNMARK]
                t = inline_html(cells, lambda d: '')
                words_epub += len(plain(p).split())
                if j == len(ps) - 1:
                    t += ' <a class="backlink" epub:type="backlink" role="doc-backlink" href="%s#rimando%d">↩</a>' % (
                        sec_of_note.get(k, ''), k)
                parts.append('<p>%s</p>' % t)
            lis.append('<li id="nota%d" epub:type="endnote">%s</li>' % (k, ''.join(parts)))
        nt = 'Notes' if lang.startswith('en') else 'Note'
        body = ('<section class="endnotes" epub:type="endnotes" role="doc-endnotes">\n<h1>%s</h1>\n<ol>\n%s\n</ol>\n</section>'
                % (nt, '\n'.join(lis)))
        files.append(('note', 'note.xhtml', nt, XHTML.format(lang=lang, title=nt, body=body, bodyattr='')))
    orphan_notes = [n for i, (n, _, _) in enumerate(notes) if not used[i]]
    missing_refs = [d.partition('@')[0] for d, v in ref_map.items() if v is None]

    avanzamento.passo(3, 5, 'Preparo copertina e indice')
    # copertina: il fronte, anche se arriva la copertina aperta (quarta + dorso + fronte)
    cover = None
    cover_note = ''
    if cover_path:
        from PIL import Image
        trim_w = m.pages[0]['width'] * MM
        trim_h = m.pages[0]['height'] * MM
        im, cover_note = front_cover(cover_path, trim_w, trim_h, len(m.pages))
        if im.height > 2560:
            r = 2560 / im.height
            im = im.resize((round(im.width * r), 2560), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, 'JPEG', quality=90, optimize=True)
        open(base_name + '_copertina_ebook.jpg', 'wb').write(buf.getvalue())
        cover = (buf.getvalue(), im.size)

    # pacchetto
    out_path = base_name + '.epub'
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    manifest, spine = [], []
    if cover:
        manifest.append('<item id="copertina-img" href="img/copertina.jpg" media-type="image/jpeg" properties="cover-image"/>')
        manifest.append('<item id="copertina" href="text/copertina.xhtml" media-type="application/xhtml+xml"/>')
        spine.append('<itemref idref="copertina" linear="yes"/>')
    for fid, fname, _, _ in files:
        manifest.append('<item id="%s" href="text/%s" media-type="application/xhtml+xml"/>' % (fid, fname))
        spine.append('<itemref idref="%s"/>' % fid)
    for name, _, mt in images:
        manifest.append('<item id="%s" href="img/%s" media-type="%s"/>' % (name.replace('.', '-'), name, mt))
    manifest.append('<item id="nav" href="text/indice.xhtml" media-type="application/xhtml+xml" properties="nav"/>')
    manifest.append('<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>')
    manifest.append('<item id="css" href="css/stile.css" media-type="text/css"/>')
    meta = ['<dc:identifier id="bookid">%s</dc:identifier>' % esc(ident),
            '<dc:title id="t1">%s</dc:title>' % esc(titolo),
            '<dc:language>%s</dc:language>' % lang,
            '<meta property="dcterms:modified">%s</meta>' % now]
    if scelte.get('sottotitolo'):
        meta.append('<dc:title id="t2">%s</dc:title>' % esc(scelte['sottotitolo']))
        meta.append('<meta refines="#t2" property="title-type">subtitle</meta>')
    if autore:
        meta.append('<dc:creator id="a1">%s</dc:creator>' % esc(autore))
        meta.append('<meta refines="#a1" property="role" scheme="marc:relators">aut</meta>')
    if editore:
        meta.append('<dc:publisher>%s</dc:publisher>' % esc(editore))
    if cover:
        meta.append('<meta name="cover" content="copertina-img"/>')
    opf = """<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="%s">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
%s
</metadata>
<manifest>
%s
</manifest>
<spine toc="ncx">
%s
</spine>
</package>
""" % (lang, '\n'.join(meta), '\n'.join(manifest), '\n'.join(spine))
    first_body = next((f for f in files if f[0] != 'c00'), files[0]) if files else None
    toc_items = ''.join('<li><a href="%s">%s</a></li>\n' % (f[1], esc(f[2])) for f in files)
    toc_word = 'Contents' if lang.startswith('en') else 'Indice'
    land = []
    if cover:
        land.append('<li><a epub:type="cover" href="copertina.xhtml">%s</a></li>' % ('Cover' if lang.startswith('en') else 'Copertina'))
    if first_body:
        land.append('<li><a epub:type="bodymatter" href="%s">%s</a></li>' % (first_body[1], esc(first_body[2])))
    nav = XHTML.format(lang=lang, title=toc_word, bodyattr='', body=(
        '<nav epub:type="toc" role="doc-toc" id="toc">\n<h1>%s</h1>\n<ol>\n%s</ol>\n</nav>\n'
        '<nav epub:type="landmarks" hidden="">\n<ol>\n%s\n</ol>\n</nav>' % (toc_word, toc_items, '\n'.join(land))))
    nav = nav.replace('../css/', '../css/')
    ncx_points = ''.join(
        '<navPoint id="np%d" playOrder="%d"><navLabel><text>%s</text></navLabel><content src="text/%s"/></navPoint>\n'
        % (i + 1, i + 1, esc(f[2]), f[1]) for i, f in enumerate(files))
    ncx = """<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
<head><meta name="dtb:uid" content="%s"/></head>
<docTitle><text>%s</text></docTitle>
<navMap>
%s</navMap>
</ncx>
""" % (esc(ident), esc(titolo), ncx_points)
    with zipfile.ZipFile(out_path, 'w') as z:
        z.writestr(zipfile.ZipInfo('mimetype'), 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml', '<?xml version="1.0" encoding="utf-8"?>\n<container version="1.0" '
                   'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile '
                   'full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',
                   compress_type=zipfile.ZIP_DEFLATED)
        zw = lambda n, d: z.writestr('OEBPS/' + n, d, compress_type=zipfile.ZIP_DEFLATED)
        zw('content.opf', opf)
        zw('toc.ncx', ncx)
        zw('css/stile.css', CSS)
        zw('text/indice.xhtml', nav)
        if cover:
            zw('img/copertina.jpg', cover[0])
            zw('text/copertina.xhtml', XHTML.format(
                lang=lang, title='Copertina', bodyattr=' epub:type="cover"',
                body='<img class="cover" src="../img/copertina.jpg" alt="%s"/>' % esc(titolo)))
        for _, fname, _, x in files:
            zw('text/' + fname, x)
        for name, data, _ in images:
            zw('img/' + name, data)

    avanzamento.passo(4, 5, 'Controllo l’ebook')
    # controllo: ogni pagina XHTML deve essere XML valido
    from lxml import etree
    bad = []
    with zipfile.ZipFile(out_path) as z:
        for n in z.namelist():
            if n.endswith(('.xhtml', '.opf', '.ncx')):
                try:
                    etree.fromstring(z.read(n))
                except etree.XMLSyntaxError as e:
                    bad.append('%s: %s' % (n, e))

    # parole dell'EPUB contate sui file finali (senza numeri di nota e frecce di ritorno)
    words_epub = 0
    with zipfile.ZipFile(out_path) as z:
        for n in z.namelist():
            if re.search(r'text/(cap\d+|note)\.xhtml$', n):
                x = z.read(n).decode('utf-8')
                x = x[x.index('>', x.index('<body')) + 1:]
                x = re.sub(r'<a class="noteref"[^>]*>\d+</a>', '', x)
                x = re.sub(r'<h1>(Note|Notes)</h1>', '', x)
                x = html.unescape(re.sub(r'<[^>]+>', ' ', x)).replace('↩', ' ')
                words_epub += count_words(x)
    # parole nel PDF (testo e note) per il confronto
    vocab = set()
    for ln in m.lines:
        vocab.update(cp.plain(x) for x in cp.WORD.findall(ln.text))
    words_pdf = sum(count_words(cp.build_stream([ln for ln in m.lines if ln.kind == k], vocab)[0])
                    for k in ('testo', 'nota'))
    R = ['EBOOK – rapporto', 'PDF: %s' % os.path.basename(base_name + '.pdf'), 'EPUB: %s' % os.path.basename(out_path),
         'Data: %s' % datetime.date.today().strftime('%d/%m/%Y'), '',
         '== DATI DEL LIBRO (modificabili nella finestra)',
         '   Titolo: %s' % titolo, '   Autore: %s' % (autore or '— (scrivilo nella finestra)'),
         '   Editore: %s' % (editore or '—'), '   Lingua: %s' % lang,
         '   Identificativo: %s' % ident + ('' if isbn else '  (nessun ISBN ebook: su KDP non serve, Amazon assegna l’ASIN)'),
         '',
         '== CONTENUTO']
    R.append('   %d capitoli/sezioni nell’indice, %d note, %d immagini%s' % (
        len(files) - (1 if note_seq else 0), len(note_seq), len(images),
        (' (di cui pagine disegnate trasformate in immagine: pag. %s)' % ', '.join(map(str, m.vettoriali))) if m.vettoriali else ''))
    for f in files:
        R.append('      %-10s %s' % (f[1], f[2]))
    R.append('   Copertina: %s' % ('sì (%d × %d px) – %s; salvata anche come «%s» per caricarla su KDP'
                                  % (cover[1] + (cover_note, os.path.basename(base_name) + '_copertina_ebook.jpg'))
                                  if cover else
                                  'no – selezionala insieme al PDF; su KDP la copertina si carica comunque a parte'))
    R.append('')
    R.append('== CONTROLLO DI COMPLETEZZA')
    diff = words_epub - (words_pdf - words_tolte)
    R.append('   Parole nel PDF (testo, didascalie, note): %d · tolte perché solo per la stampa: %d · nell’EPUB: %d'
             % (words_pdf, words_tolte, words_epub))
    R.append('   → ' + ('nessun testo perso' if abs(diff) <= max(3, words_pdf // 1000) else
                       'DIFFERENZA DI %+d PAROLE: controlla' % diff))
    if tolti:
        R.append('   Tolto perché serve solo alla stampa:')
        R += ['      – ' + t for t in tolti]
    if missing_refs:
        R.append('   ATTENZIONE: richiami senza nota: %s' % ', '.join(missing_refs[:20]))
    if orphan_notes:
        R.append('   ATTENZIONE: note senza richiamo nel testo: %s' % ', '.join(orphan_notes[:20]))
    if small_imgs:
        R.append('   Immagini piccole (sotto i 600 px): %d – su un tablet si vedranno sgranate' % len(small_imgs))
    if bad:
        R.append('   ERRORE nei file dell’EPUB: ' + '; '.join(bad[:5]))
    front_text = ' '.join(plain(it['p']) for s in secs if not s['titolo'] for it in s['items']
                          if it['k'] not in ('img', 'vuoto'))
    for code, ok in cp.find_isbns(front_text):
        if isbn and re.sub(r'[^0-9Xx]', '', code) == isbn:
            continue
        R.append('   ATTENZIONE: nel frontespizio/colophon c’è l’ISBN %s%s: se è quello del cartaceo, per l’ebook '
                 'va sostituito con quello dell’ebook o tolto' % (code, '' if ok else ' (e la cifra di controllo è sbagliata)'))
    if isbn and not cp.isbn_valid(isbn):
        R.append('   ATTENZIONE: l’ISBN dell’ebook scritto nella finestra ha la cifra di controllo sbagliata')
    R.append('')
    R.append('== DA GUARDARE PRIMA DI CONSEGNARE')
    R.append('   1. Apri l’EPUB in Libri (Apple Books) sul Mac e sfoglialo: titoli, corsivi, note (tocca un numero:')
    R.append('      deve aprirsi la nota e la freccia ↩ deve riportare al testo), immagini e didascalie.')
    R.append('   2. Per Kindle: aprilo con Kindle Previewer (programma gratuito di Amazon), che mostra come lo')
    R.append('      vedranno i lettori Kindle e segnala i problemi prima del caricamento su KDP.')
    R.append('   3. Il frontespizio e il colophon sono quelli del PDF: controlla che non resti l’ISBN del cartaceo.')
    R.append('')
    R.append('Ebook %s' % VERSIONE)
    rep = base_name + '_ebook.txt'
    open(rep, 'w', encoding='utf-8').write('\n'.join(R) + '\n')
    return out_path, rep


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--verifica']:
        import pypdfium2
        print('Ebook', VERSIONE)
        sys.exit(0)
    if args and args[0] == '--spec':
        print(json.dumps(window_spec(args[1] if len(args) > 1 else None), ensure_ascii=False))
        sys.exit(0)
    scelte = {}
    if '--scelte' in args:
        i = args.index('--scelte')
        scelte = pulisci.parse_scelte(args[i + 1] if i + 1 < len(args) else '')
        args = args[:i] + args[i + 2:]
    cover = None
    if '--copertina' in args:
        i = args.index('--copertina')
        cover = args[i + 1] if i + 1 < len(args) else 'none'
        args = args[:i] + args[i + 2:]
    pdfs = [a for a in args if a.lower().endswith('.pdf')]
    imgs = [a for a in args if a.lower().endswith(('.jpg', '.jpeg', '.png', '.tif', '.tiff'))]
    if not pdfs:
        sys.exit('Seleziona il PDF finale del libro (e, se vuoi, la copertina).')
    # più PDF selezionati: l'interno è quello con più pagine, la copertina è l'altro
    if len(pdfs) > 1:
        from pypdf import PdfReader
        pdfs.sort(key=lambda p: -len(PdfReader(p).pages))
        if not imgs and cover is None:
            imgs = [pdfs[1]]
        pdfs = pdfs[:1]
    if cover is None:
        cover = imgs[0] if imgs else None
    elif cover == 'none':
        cover = None
    for p in pdfs:
        epub, rep = main(p, cover, scelte)
        print(rep)
        print(epub)
