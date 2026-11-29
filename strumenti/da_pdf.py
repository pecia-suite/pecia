"""
da_pdf – legge un manoscritto in PDF (un PDF di testo, non una scansione) e lo restituisce a Pulisci
come se fosse un .docx: paragrafi, corsivi e grassetti, corpo del carattere, titoli centrati, note con i
loro richiami, immagini con un segnaposto.

Usa la stessa analisi della pagina di Controlla PDF: righe, testo, note, numeri di pagina e testatine.
"""
import os, re, io, collections

import controlla_pdf as cp

# il modello (Cell, Para, segnaposto) arriva da Pulisci, che passa sé stesso: niente import circolari
Cell = Para = None
TOK_FN = TOK_FNMARK = TOK_IMG = None
NOJOIN = '\ue0ff'
HYPHENS = ('-', '\u00ad', '\u2010')


def usa_modello(m):
    global Cell, Para, TOK_FN, TOK_FNMARK, TOK_IMG
    Cell, Para, TOK_FN, TOK_FNMARK, TOK_IMG = m.Cell, m.Para, m.TOK_FN, m.TOK_FNMARK, m.TOK_IMG

ITALIC = re.compile(r'italic|oblique|-it\b|it$', re.I)
BOLD = re.compile(r'bold|black|heavy|semibold|demi', re.I)


def font_props(w):
    name = re.sub(r'^[A-Z]{6}\+', '', w.get('fontname', '') or '')
    p = {'size': round(w['size'] * 2) / 2}
    if ITALIC.search(name):
        p['i'] = True
    if BOLD.search(name):
        p['b'] = True
    return p


class PdfManuscript:
    def __init__(self, path, modello):
        import pdfplumber
        usa_modello(modello)
        self.path = path
        pdf = pdfplumber.open(path)
        pages, sizes = [], collections.Counter()
        for p in pdf.pages:
            words = p.extract_words(extra_attrs=['size', 'fontname'], x_tolerance=1.5, y_tolerance=2)
            words = cp.visibili(p, words)
            for w in words:
                sizes[round(w['size'], 1)] += len(w['text'])
            pages.append({'words': words, 'images': cp.visibili(p, p.images), 'graphics': 0, 'width': p.width, 'height': p.height})
        if not sizes:
            raise SystemExit('Il PDF non contiene testo (è una scansione?): serve un PDF con testo selezionabile, '
                             'oppure il .docx.')
        self.base_size = sizes.most_common(1)[0][0]
        smaller = [s for s in sizes if 0.6 * self.base_size <= s <= 0.85 * self.base_size]
        note_size = max(smaller, key=lambda s: sizes[s]) if smaller else None
        self.pages = pages
        self.lines, self.refs, self.nums = cp.classify(pages, self.base_size, note_size)
        # «Capitolo 1», «Capitolo 2»… in cima alla pagina sembrano testatine ripetute: se sono più grandi del
        # testo o in grassetto sono titoli
        for ln in self.lines:
            if ln.kind == 'testatina' and (ln.size > self.base_size + 0.5 or
                                           all(font_props(w).get('b') for w in ln.words)):
                ln.kind = 'testo'
        self._media = {}
        self._images = self._collect_images(pdf)
        self._fix_captions()
        self.block = self._block()
        self.ends = self._page_ends()
        self._first_on_page = {}
        vocab = set()
        for ln in self.lines:
            vocab.update(cp.plain(x) for x in cp.WORD.findall(re.sub(r'\S*%s\S*' % cp.CAP, ' ', ln.text)))
        self.vocab = vocab

    # ---------------------------------------------------------------- immagini
    def _collect_images(self, pdf):
        out = []
        for pi, p in enumerate(pdf.pages):
            for k, im in enumerate(cp.visibili(p, p.images)):
                if (im['x1'] - im['x0']) < 20 or (im['bottom'] - im['top']) < 20:
                    continue  # fregi e punti
                rid = 'pdfimg%d_%d' % (pi, k)
                self._media[rid] = self._image_bytes(im)
                out.append({'page': pi, 'top': im['top'], 'bottom': im['bottom'], 'rid': rid})
        return out

    @staticmethod
    def _image_bytes(im):
        try:
            stream = im['stream']
            filters = str(stream.get_filters() if hasattr(stream, 'get_filters') else stream.attrs.get('Filter'))
            if 'DCT' in filters:
                return stream.get_rawdata(), '.jpg'
            from PIL import Image
            w, h = im['srcsize']
            data = stream.get_data()
            cs = str(im.get('colorspace'))
            mode = 'L' if 'Gray' in cs else 'CMYK' if 'CMYK' in cs else 'RGB'
            if im.get('bits', 8) != 8:
                return None, None
            img = Image.frombytes(mode, (int(w), int(h)), data)
            buf = io.BytesIO()
            (img.convert('RGB') if mode == 'CMYK' else img).save(buf, 'PNG')
            return buf.getvalue(), '.png'
        except Exception:
            return None, None

    def media(self, rid):
        return self._media.get(rid, (None, None))

    def _fix_captions(self):
        """una didascalia in corpo piccolo sotto un'immagine in fondo alla pagina non è una nota"""
        by_page = collections.defaultdict(list)
        for ln in self.lines:
            if ln.kind == 'nota':
                by_page[ln.page].append(ln)
        for pi, notes in by_page.items():
            imgs = [im for im in self._images if im['page'] == pi]
            if not imgs:
                continue
            prev = None
            for ln in sorted(notes, key=lambda l: l.top):
                if ln.note_start:
                    break
                under = any(-2 <= ln.top - im['bottom'] <= 3 * ln.size for im in imgs)
                if under or (prev is not None and ln.top - prev.bottom < 0.8 * ln.size):
                    ln.kind = 'testo'
                    prev = ln
                else:
                    break

    # ---------------------------------------------------------------- testo
    def _block(self):
        """gabbia del testo per pagine pari e dispari: margine sinistro e bordo destro più frequenti"""
        out = {}
        for par in (0, 1):
            body = [ln for ln in self.lines if ln.kind == 'testo' and ln.page % 2 == par and
                    abs(ln.size - self.base_size) < 0.3]
            if not body:
                continue
            left = collections.Counter(round(ln.x0) for ln in body).most_common(1)[0][0]
            right = collections.Counter(round(ln.x1) for ln in body).most_common(1)[0][0]
            ind = collections.Counter(round(ln.x0) - left for ln in body if 4 <= round(ln.x0) - left <= 40)
            out[par] = (left, right, ind.most_common(1)[0][0] if ind else None)
        return out

    def _page_ends(self):
        """dove finisce il contenuto di ogni pagina (testo, note, immagini)"""
        ends = collections.defaultdict(float)
        for ln in self.lines:
            if ln.kind in ('testo', 'nota'):
                ends[ln.page] = max(ends[ln.page], ln.bottom)
        for im in self._images:
            ends[im['page']] = max(ends[im['page']], im['bottom'])
        return ends

    def _line_cells(self, ln, refs):
        """caratteri della riga con il loro formato; i richiami di nota al loro posto"""
        items = [(w['x0'], 'w', w) for w in ln.words] + [(r[2], 'r', r) for r in refs]
        items.sort(key=lambda x: x[0])
        cells, prev = [], None
        for x0, kind, it in items:
            if kind == 'r':
                cells.append(Cell(TOK_FN, {}, data=str(it[3])))
                continue
            props = font_props(it)
            if prev is not None and it['x0'] - prev['x1'] > 0.06 * it['size']:
                cells.append(Cell(' ', dict(props)))
            cells.extend(Cell(ch, dict(props)) for ch in it['text'])
            prev = it
        return cells

    def _paragraph_breaks(self, lines, kind='testo'):
        """per ogni riga: (chiude il paragrafo?, dopo c'è uno stacco?) – stesse regole di Controlla PDF,
        più il rientro di prima riga"""
        xs = collections.defaultdict(list)
        for ln in lines:
            xs[(ln.page % 2, round(ln.size))].append(round(ln.x1))
        edge = {}
        for k, v in xs.items():
            mode = collections.Counter(v).most_common(1)[0][0]
            near = sum(1 for x in v if abs(x - mode) <= 3)
            edge[k] = mode if len(v) >= 5 and near >= 0.5 * len(v) else None
        # interlinea normale (i manoscritti sono spesso a interlinea 1,5 o doppia): lo stacco si misura su questa
        gaps = collections.defaultdict(list)
        for a, b in zip(lines, lines[1:]):
            if a.page == b.page and abs(a.size - b.size) < 0.3 and b.top > a.bottom - 1:
                gaps[round(a.size)].append(round(b.top - a.bottom))
        normal = {k: collections.Counter(v).most_common(1)[0][0] for k, v in gaps.items()}
        out = []
        for i, ln in enumerate(lines):
            nxt = lines[i + 1] if i + 1 < len(lines) else None
            e = edge.get((ln.page % 2, round(ln.size)))
            b = self.block.get(ln.page % 2)
            if e is not None:
                short = ln.x1 < e - 6
            else:   # testo a bandiera: chiude il paragrafo una riga ben più corta che finisce con un punto
                short = b is not None and ln.x1 < b[1] - 0.2 * (b[1] - b[0]) and \
                    re.search(r'[.!?:…»”"\')]$', ln.text) is not None
            norm = normal.get(round(ln.size), 0.3 * ln.size)
            gap = (nxt.top - ln.bottom) if (nxt is not None and nxt.page == ln.page) else 0
            other = nxt is None or abs(nxt.size - ln.size) > 0.5 or nxt.note_start or gap > norm + 0.45 * ln.size
            brk = other or short
            # pagina finita presto o pagine bianche in mezzo: il paragrafo non continua (fine capitolo, indice…)
            if nxt is not None and nxt.page != ln.page and \
                    (nxt.page - ln.page > 1 or self.ends.get(ln.page, 0) < 0.7 * self.pages[ln.page]['height']):
                brk = True
            # nelle note una riga corta senza punto finale è un a capo manuale («… Testamentaria de / Simon …»)
            if kind == 'nota' and short and not other and not re.search(r'[.!?:;…»”"\')]$', ln.text):
                brk = False
            if not brk and nxt is not None and abs(nxt.size - self.base_size) < 0.3:
                bn = self.block.get(nxt.page % 2)
                if bn and 4 <= round(nxt.x0) - bn[0] <= 40 and abs(nxt.x0 - ln.x0) > 2:
                    brk = True   # la riga dopo è rientrata: nuovo paragrafo anche se questa arriva al margine
            out.append((brk, gap > norm + max(0.95 * ln.size, 0.6 * (norm + ln.size))))   # riga vuota
        return out

    def _alignment(self, ln):
        b = self.block.get(ln.page % 2)
        if not b:
            return None
        left, right = ln.x0 - b[0], b[1] - ln.x1
        if b[2] is not None and abs(left - b[2]) <= 2:
            return None   # è il rientro di prima riga di un paragrafo di una riga sola
        if right > 15 and left > 15 and abs(left - right) < max(8, 0.1 * (left + right)):
            return 'C'
        return None

    def _build(self, lines, refs_by_line, kind):
        breaks = self._paragraph_breaks(lines, kind)
        paras, cur, cur_jc, first = [], [], None, None
        images = list(self._images) if kind == 'testo' else []
        plines = []

        def close():
            nonlocal cur, cur_jc, first, plines
            p = Para(cur, cur_jc)
            p.first_line = first
            p.plines = list(plines)
            b = self.block.get(first.page % 2) if first is not None else None
            if b and cur_jc is None and all(l.x0 - b[0] > 40 and b[1] - l.x1 < 4 for l in plines):
                p.jc = 'R'   # allineato a destra (tutte le righe)
            elif b and cur_jc is None:
                off = min(l.x0 for l in plines) - b[0]
                if off > 90:   # tutto il paragrafo spinto a destra (firme, date): non i rientri delle citazioni
                    p.rientro = int(off / (0.5 * first.size))
            plines = []
            # inizio di pagina dopo una pagina finita prima del fondo: salto pagina (capitoli)
            if kind == 'testo' and first is not None and first.page > 0 and \
                    first is self._first_on_page.get(first.page) and \
                    self.ends.get(first.page - 1, 0) < 0.72 * self.pages[first.page - 1]['height'] and paras:
                paras[-1].pagebreak = True
            paras.append(p)
            cur, cur_jc, first = [], None, None

        for i, ln in enumerate(lines):
            # immagini che stanno sopra questa riga
            while images and (images[0]['page'], images[0]['top']) < (ln.page, ln.top):
                im = images.pop(0)
                if cur:
                    close()
                paras.append(Para([Cell(TOK_IMG, {}, data=im['rid'])], None))
            cells = self._line_cells(ln, refs_by_line.get(id(ln), []))
            if not cur:
                cur_jc = self._alignment(ln)
                first = ln
            plines.append(ln)
            brk, big_gap = breaks[i]
            nxt = lines[i + 1] if i + 1 < len(lines) else None
            if cur and cells:
                cur.append(Cell(' ', dict(cells[0].props)))
            # parola spezzata a fine riga: riunita (il trattino resta solo nei composti, es. «socio-economico»)
            t = ln.text
            if not brk and nxt is not None and t.endswith(HYPHENS) and len(t) > 1 and not t[-2].isspace():
                if re.match(r'[a-zà-ÿ]', nxt.text):
                    m_l = re.search(r'([A-Za-zÀ-ÿ]+)[-\u00ad\u2010]$', t)
                    left_w, right_w = (m_l.group(1) if m_l else ''), re.match(r'([a-zà-ÿ]+)', nxt.text).group(1)
                    keep = (cp.plain(left_w + right_w) not in self.vocab and len(left_w) >= 3 and
                            len(right_w) >= 3 and cp.plain(left_w) in self.vocab and cp.plain(right_w) in self.vocab)
                    known = getattr(self, 'known', None)
                    if keep and known is not None and known(left_w + right_w):
                        keep = False   # la parola intera è nel dizionario: era solo la sillabazione
                    if not keep and cells and cells[-1].ch in HYPHENS:
                        cells = cells[:-1]
                cells.append(Cell(NOJOIN, {}))   # niente spazio con la riga dopo («1797-1814», «Rio-Grande»)
            elif not brk and nxt is not None and t.endswith(('\u2013', '/')) and len(t) > 1 and t[-2].isdigit() \
                    and nxt.text[:1].isdigit():
                cells.append(Cell(NOJOIN, {}))   # «1858–» a fine riga e «1860» sotto
            cur.extend(cells)
            if brk:
                close()
                if big_gap:
                    paras.append(Para([], None))   # stacco: diventa una riga vuota, come nei .docx
        if cur:
            close()
        for im in images:
            paras.append(Para([Cell(TOK_IMG, {}, data=im['rid'])], None))
        for p in paras:
            out, skip = [], False
            for c in p.cells:
                if c.ch == NOJOIN:
                    skip = True
                    continue
                if not (skip and c.ch == ' '):
                    out.append(c)
                skip = False
            p.cells = out
        for k, p in enumerate(paras):
            p.src = k
        return paras

    def _refs_by_line(self, lines):
        out = collections.defaultdict(list)
        by_page = collections.defaultdict(list)
        for ln in lines:
            by_page[ln.page].append(ln)
        for r in self.refs:
            pi, top = r[0], r[1]
            cands = [ln for ln in by_page.get(pi, []) if ln.top - 9 <= top <= ln.bottom]
            if cands:
                ln = min(cands, key=lambda l: abs(l.top - top))
                out[id(ln)].append(r)
        return out

    def body_paragraphs(self):
        text = [ln for ln in self.lines if ln.kind == 'testo']
        self._first_on_page = {}
        for ln in text:
            self._first_on_page.setdefault(ln.page, ln)
        return self._build(text, self._refs_by_line(text), 'testo'), 0

    def footnote_paragraphs(self):
        """{numero: [Para]} – ogni nota comincia dove c'è il suo numero"""
        notes = [ln for ln in self.lines if ln.kind == 'nota']
        paras = self._build(notes, {}, 'nota')
        starts = {id(ln): str(n[3]) for ln, n in zip([l for l in notes if l.note_start], self.nums)}
        out, key = {}, None
        for p in paras:
            if getattr(p, 'first_line', None) is not None and id(p.first_line) in starts:
                key = starts[id(p.first_line)]
                p.cells[:0] = [Cell(TOK_FNMARK, {}), Cell(' ', {})]
                out[key] = []
            if key is not None and p.cells:
                out[key].append(p)
        return out
