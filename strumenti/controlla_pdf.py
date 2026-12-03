#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pdfplumber", "pypdf", "lxml"]
# ///
"""
Controlla PDF – controlli sul PDF impaginato, con confronto facoltativo con il .docx importato.

Uso:  controlla_pdf.py LIBRO.pdf [TESTO.docx]
      controlla_pdf.py VECCHIO.pdf NUOVO.pdf      (confronto tra due versioni: «<nuovo>_confronto.txt»)
Scrive «<nome>_controllo.txt» accanto al PDF. L'ultima riga stampata è il percorso del rapporto.

Controlli:
  - testo perso, cambiato o spostato rispetto al .docx (se c'è)
  - note: richiami e numeri in sequenza
  - virgolette aperte e mai chiuse, caratteri incoerenti (apostrofi, trattini, puntini…)
  - parole spezzate tra due pagine, troppe righe di fila con il trattino, probabili righe isolate
  - pagine, pagine e fogli bianchi, segnature
  - font non incorporati, immagini RGB o a bassa risoluzione, metadati
"""
import sys, os, re, bisect, collections, difflib, zipfile, unicodedata
import pdfplumber
from pypdf import PdfReader
from lxml import etree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import testo_check
except ImportError:
    testo_check = None
DIZ_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dizionari')

VERSIONE = '1.2'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
MM = 25.4 / 72
HYPHENS = ('-', '­', '‐')
OPEN_CLOSE = (('“', '”'), ('«', '»'))


def plain(s):
    """minuscole senza accenti, per i confronti"""
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(c for c in s if not unicodedata.combining(c))


# ---------------------------------------------------------------- lettura PDF
class Line:
    __slots__ = ('page', 'words', 'text', 'size', 'x0', 'x1', 'top', 'bottom', 'kind', 'note_start')

    def __init__(self, page, words):
        self.page = page
        self.words = sorted(words, key=lambda w: w['x0'])
        self.text = ' '.join(w['text'] for w in self.words)
        sizes = collections.Counter()
        for w in self.words:
            sizes[round(w['size'], 1)] += len(w['text'])
        self.size = sizes.most_common(1)[0][0]
        self.x0 = min(w['x0'] for w in self.words)
        self.x1 = max(w['x1'] for w in self.words)
        self.top = min(w['top'] for w in self.words)
        self.bottom = max(w['bottom'] for w in self.words)
        self.kind = None
        self.note_start = False


def visibili(p, items):
    """parole o immagini dentro la pagina (un PDF a doppie pagine diviso tiene anche il contenuto dell'altra metà)"""
    return [w for w in items if w['x1'] > p.bbox[0] + 0.5 and w['x0'] < p.bbox[2] - 0.5]


def read_pdf(path):
    pdf = pdfplumber.open(path)
    pages = []
    char_sizes = collections.Counter()
    for p in pdf.pages:
        words = p.extract_words(extra_attrs=['size'], x_tolerance=1.5, y_tolerance=2, keep_blank_chars=False)
        words = visibili(p, words)
        for w in words:
            char_sizes[round(w['size'], 1)] += len(w['text'])
        graphics = len(p.rects) + len(p.curves) + len(p.lines)
        pages.append({'words': words, 'images': visibili(p, p.images), 'graphics': graphics,
                      'width': p.width, 'height': p.height})
    body = char_sizes.most_common(1)[0][0] if char_sizes else 12.0
    smaller = [s for s in char_sizes if 0.6 * body <= s <= 0.85 * body]
    note_size = max(smaller, key=lambda s: char_sizes[s]) if smaller else None
    return pdf, pages, body, note_size


def group_lines(pi, words):
    words = sorted(words, key=lambda w: (w['bottom'], w['x0']))
    groups = []
    for w in words:
        if groups and abs(groups[-1][-1]['bottom'] - w['bottom']) <= 2.5:
            groups[-1].append(w)
        else:
            groups.append([w])
    # capolettera: una lettera grande da sola, accanto alla prima riga del paragrafo → torna attaccata alla parola
    sizes = sorted(w['size'] for w in words)
    if sizes:
        small = sizes[len(sizes) // 2]
        for g in list(groups):
            if len(g) != 1 or not re.fullmatch(r'[A-ZÀ-Ý«“]{1,2}', g[0]['text']) or g[0]['size'] < 1.8 * small:
                continue
            cap = g[0]
            near = [h for h in groups if h is not g and h[0]['x0'] > cap['x1'] - 1
                    and abs(h[0]['top'] - cap['top']) < 0.5 * (cap['bottom'] - cap['top'])]
            if not near:
                continue
            h = min(near, key=lambda h: abs(h[0]['top'] - cap['top']))
            first = dict(h[0])
            first['text'] = cap['text'] + CAP + first['text']   # unito o staccato lo decide build_stream
            first['x0'] = cap['x0']
            h[0] = first
            groups.remove(g)
    return [Line(pi, g) for g in groups]


IMG_PLACEHOLDER = r'\[IMG \d+\]'
CAP = '\u2063'   # tra capolettera e resto della parola
NOTE_NUM = re.compile(r'^(\d{1,3})(?:[.)]$|$|(?=[A-Za-zÀ-ÿ“«(]))')


def classify(pages, body, note_size):
    """Divide ogni pagina in: richiami di nota, numeri di nota, righe di testo, righe di nota, folio, testatine.
    Le note possono avere il numero in apice o a grandezza normale («3 Testo», «3. Testo»)."""
    refs, nums = [], []
    all_lines = []
    expected = 1
    prev_had_notes = False
    for pi, pg in enumerate(pages):
        h = pg['height']
        small = [w for w in pg['words'] if re.fullmatch(r'\d{1,3}', w['text']) and w['size'] <= 0.7 * body]
        lines = group_lines(pi, [w for w in pg['words'] if w not in small])
        for ln in lines:
            if re.fullmatch(r'[\divxlcIVXLC]{1,6}', ln.text) and (ln.top > 0.85 * h or ln.bottom < 0.12 * h):
                ln.kind = 'folio'
        content = sorted([ln for ln in lines if ln.kind != 'folio'], key=lambda l: l.top)
        # blocco delle note: righe nel corpo delle note in fondo alla pagina
        block = []
        if note_size:
            for ln in reversed(content):
                if abs(ln.size - note_size) >= 0.35:
                    break
                block.insert(0, ln)
        # numeri in apice all'inizio di una riga del blocco note; gli altri sono richiami
        page_refs = []
        for d in sorted(small, key=lambda w: (w['top'], w['x0'])):
            owner = next((ln for ln in block if ln.top - 6 <= d['top'] <= ln.bottom
                          and d['x1'] - 1.5 <= ln.x0 <= d['x1'] + 8), None)
            item = (pi, d['top'], d['x0'], int(d['text']), d['bottom'])
            if owner is not None:
                owner.note_start = True
                nums.append(item)
                expected = item[3] + 1
            else:
                refs.append(item)
                page_refs.append(item[3])
        # numeri a grandezza normale all'inizio della riga («3 Testo», «3. Testo», «3Testo»)
        if block and not any(ln.note_start for ln in block):
            for i, ln in enumerate(block):
                m = NOTE_NUM.match(ln.words[0]['text'])
                if not m:
                    continue
                k = int(m.group(1))
                after = ln.words[0]['text'][len(m.group(0)):] or (ln.words[1]['text'] if len(ln.words) > 1 else '')
                # «5 marzo 1841» a inizio riga dentro una nota non è l'inizio della nota 5
                looks_start = i == 0 or re.search(r'[.)»”!?]$', block[i - 1].text) or re.match(r'[A-ZÀ-Ý“«"(]', after)
                in_seq = (k == expected and k in [r[3] for r in refs[-80:]]) or \
                         (k in page_refs and (expected < k <= expected + 2 or k == 1))
                if in_seq and looks_start:
                    w0 = ln.words[0]
                    rest = w0['text'][len(m.group(0)):]
                    nums.append((pi, ln.top, ln.x0, k, ln.bottom))
                    if rest:
                        w0 = dict(w0, text=rest)
                        ln.words[0] = w0
                    else:
                        ln.words.pop(0)
                    if ln.words:
                        ln.text = ' '.join(w['text'] for w in ln.words)
                        ln.x0 = min(w['x0'] for w in ln.words)
                    ln.note_start = True
                    expected = k + 1
        starts = [i for i, ln in enumerate(block) if ln.note_start]
        if starts:
            first = 0 if prev_had_notes else starts[0]
            for ln in block[first:]:
                ln.kind = 'nota'
        elif block and prev_had_notes and block[0].top > 0.6 * h:
            for ln in block:
                ln.kind = 'nota'  # nota che prosegue dalla pagina prima
        prev_had_notes = any(ln.kind == 'nota' for ln in block)
        for ln in lines:
            if ln.kind is None:
                ln.kind = 'testo'
        all_lines.extend([ln for ln in lines if ln.words])
    # testatine: righe in alto ripetute su più pagine
    key = lambda ln: re.sub(r'\d', '', ln.text).strip().lower()
    is_top = lambda ln: ln.kind == 'testo' and ln.bottom < 0.12 * pages[ln.page]['height']
    heads = collections.Counter(key(ln) for ln in all_lines if is_top(ln))
    for ln in all_lines:
        if is_top(ln) and heads[key(ln)] >= 3:
            ln.kind = 'testatina'
    refs.sort()
    nums.sort()
    return all_lines, refs, nums


def build_stream(lines, vocab):
    """Testo continuo di uno stream di righe: parole spezzate a fine riga riunite, «\\n» tra i paragrafi.
    Restituisce (testo, mappa carattere→pagina, corpo del carattere di ogni paragrafo)."""
    # bordo destro per pagine pari/dispari e corpo del carattere: se quasi tutte le righe arrivano lì il testo
    # è giustificato e una riga più corta chiude il paragrafo; se è a bandiera (es. note) non si può dire
    xs = collections.defaultdict(list)
    for ln in lines:
        xs[(ln.page % 2, round(ln.size))].append(round(ln.x1))
    edge = {}
    for k, v in xs.items():
        mode = collections.Counter(v).most_common(1)[0][0]
        near = sum(1 for x in v if abs(x - mode) <= 3)
        edge[k] = mode if len(v) >= 5 and near >= 0.5 * len(v) else None
    out, pages, sizes = [], [], []
    for i, ln in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else None
        e = edge.get((ln.page % 2, round(ln.size)))
        short = e is not None and ln.x1 < e - 6
        new_par = nxt is None or short or abs(nxt.size - ln.size) > 0.5 or nxt.note_start or \
            (nxt.page == ln.page and nxt.top - ln.bottom > 1.2 * ln.size)
        t = ln.text
        if CAP in t:   # «A» + «ciascuna» o «S» + «tienti»: staccati solo se è una parola d'una lettera e il resto esiste
            m = re.match(r'(\S*)%s([^\s]+)' % CAP, t)
            if m:
                cap, rest = m.group(1), re.match(r"[A-Za-zÀ-ÿ’']*", m.group(2)).group(0)
                apart = (cap.lower() in ('a', 'e', 'i', 'o', 'è', 'ò') and plain(cap + rest) not in vocab
                         and plain(rest) in vocab)
                t = t.replace(CAP, ' ' if apart else '', 1)
            t = t.replace(CAP, '')
        # parola spezzata a fine riga e riga dopo in minuscolo: è sempre lo stesso paragrafo (anche accanto a un
        # capolettera, che altera corpo e larghezza della riga)
        if new_par and nxt is not None and t.endswith(HYPHENS) and re.match(r'[a-zà-ÿ]', nxt.text) \
                and nxt.page - ln.page in (0, 1) and abs(nxt.size - ln.size) <= 3:
            new_par = False
        sep = '\n' if new_par else ' '
        if t.endswith(HYPHENS) and nxt is not None and not new_par:
            m_l = re.search(r'([A-Za-zÀ-ÿ]+)[-­‐]$', t)
            m_r = re.match(r'([a-zà-ÿ]+)', nxt.text)
            if m_r:
                left, rest = (m_l.group(1) if m_l else ''), m_r.group(1)
                joined = plain(left + rest)
                keep = (joined not in vocab and len(left) >= 3 and len(rest) >= 3
                        and plain(left) in vocab and plain(rest) in vocab)
                if not keep:
                    t, sep = t[:-1], ''
                else:
                    sep = ''
        out.append(t + sep)
        pages.extend([ln.page] * len(t + sep))
        if new_par:
            sizes.append(ln.size)
    return ''.join(out), pages, sizes


# ---------------------------------------------------------------- lettura docx
def docx_streams(path):
    z = zipfile.ZipFile(path)

    def para_text(p):
        parts = []
        for el in p.iter(W + 't', W + 'tab', W + 'br', W + 'cr'):
            if any(a.tag in (W + 'del', W + 'moveFrom') for a in el.iterancestors()):
                continue
            parts.append(el.text or '' if el.tag == W + 't' else ' ')
        return ''.join(parts)

    doc = etree.fromstring(z.read('word/document.xml'))
    body = [para_text(p) for p in doc.find(W + 'body').iter(W + 'p')]
    body = [re.sub(IMG_PLACEHOLDER, ' ', t) for t in body]
    notes = []
    try:
        fx = etree.fromstring(z.read('word/footnotes.xml'))
        for fn in fx.findall(W + 'footnote'):
            if fn.get(W + 'type') in ('separator', 'continuationSeparator', 'continuationNotice'):
                continue
            notes.append(' '.join(para_text(p) for p in fn.iter(W + 'p')))
    except KeyError:
        pass
    return '\n'.join(body), '\n'.join(notes)


# ---------------------------------------------------------------- confronto
WORD = re.compile(r'[0-9A-Za-zÀ-ÖØ-öø-ÿĀ-ž]+')


def tokens(text, page_map=None):
    # normalizza carattere per carattere (legature ecc.) senza perdere la pagina di ciascuno
    chars, pm = [], []
    for i, ch in enumerate(text):
        if ch == '­':
            continue
        n = unicodedata.normalize('NFKC', ch)
        chars.append(n)
        if page_map:
            pm.extend([page_map[i]] * len(n))
    text, page_map = ''.join(chars), (pm or None)
    out = []
    for m in WORD.finditer(text):
        shown = m.group(0)
        nxt = text[m.end():m.end() + 2]
        if nxt and nxt[0] in "’'ʼ":  # per mostrare «dell’Ottocento» e non «dell Ottocento»
            shown += nxt[0] + ('\x00' if nxt[1:2].isalpha() else '')
        out.append((shown, m.group(0).lower(), page_map[m.start()] if page_map else None))
    return out


def join_words(words):
    return ' '.join(words).replace('\x00 ', '').replace('\x00', '')


def anchored_opcodes(A, B):
    """Come SequenceMatcher.get_opcodes ma veloce anche su libri lunghi (patience diff): le parole che compaiono
    una volta sola in entrambi i testi fanno da punti fermi, e il confronto fine si fa solo tra un punto e l'altro."""
    ca, cb = collections.Counter(A), collections.Counter(B)
    posb = {w: j for j, w in enumerate(B) if cb[w] == 1}
    pairs = [(i, posb[w]) for i, w in enumerate(A) if ca[w] == 1 and w in posb]
    # sottosequenza crescente più lunga sulle posizioni in B
    tails, tails_idx, back = [], [], [None] * len(pairs)
    for k, (_, j) in enumerate(pairs):
        p = bisect.bisect_left(tails, j)
        if p == len(tails):
            tails.append(j)
            tails_idx.append(k)
        else:
            tails[p] = j
            tails_idx[p] = k
        back[k] = tails_idx[p - 1] if p > 0 else None
    chain = []
    k = tails_idx[-1] if tails_idx else None
    while k is not None:
        chain.append(pairs[k])
        k = back[k]
    chain.reverse()
    raw = []
    pi = pj = 0
    for i, j in chain + [(len(A), len(B))]:
        if i > pi or j > pj:
            sm = difflib.SequenceMatcher(None, A[pi:i], B[pj:j], autojunk=False)
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                raw.append((tag, pi + i1, pi + i2, pj + j1, pj + j2))
        if i < len(A):
            raw.append(('equal', i, i + 1, j, j + 1))
        pi, pj = i + 1, j + 1
    ops = []
    for op in raw:
        if ops and ops[-1][0] == op[0] == 'equal':
            ops[-1] = ('equal', ops[-1][1], op[2], ops[-1][3], op[4])
        elif ops and ops[-1][0] != 'equal' and op[0] != 'equal':
            t = 'replace'
            ops[-1] = (t, ops[-1][1], op[2], ops[-1][3], op[4])
        else:
            ops.append(op)
    return [(('delete' if j1 == j2 else 'insert' if i1 == i2 else t) if t != 'equal' else t, i1, i2, j1, j2)
            for t, i1, i2, j1, j2 in ops]


def compare(doc_text, pdf_text, pdf_pages, doc_pages=None, only_pages=True):
    """Confronta parola per parola. Restituisce un dizionario con mancanti, cambiati, spostati, aggiunti,
    pagine solo-PDF."""
    pdf_text = re.sub(IMG_PLACEHOLDER, lambda m: ' ' * len(m.group(0)), pdf_text)  # segnalati a parte
    doc_text = re.sub(IMG_PLACEHOLDER, lambda m: ' ' * len(m.group(0)), doc_text)
    a = tokens(doc_text, doc_pages)
    b = tokens(pdf_text, pdf_pages)
    page_of_a = lambda i: a[min(max(i, 0), len(a) - 1)][2] if a and doc_pages else None
    A = [t[1] for t in a]
    B = [t[1] for t in b]
    ops = anchored_opcodes(A, B)
    matching = [(i1, j1, i2 - i1) for tag, i1, i2, j1, j2 in ops if tag == 'equal']

    def page_of_b(j):
        if not b:
            return 0
        return b[min(max(j, 0), len(b) - 1)][2]

    starts_a = [m[0] for m in matching]

    def a2b(i):
        k = bisect.bisect_right(starts_a, i) - 1
        if k < 0:
            return 0
        ma, mb, size = matching[k]
        return mb + min(i - ma, size)

    # 1. blocchi di differenza (uniti se separati da 1-2 parole uguali)
    blocks = []
    for tag, i1, i2, j1, j2 in ops:
        if tag == 'equal':
            if blocks and blocks[-1][4] and (i2 - i1) <= 2:
                blocks[-1][1], blocks[-1][3] = i2, j2
            elif blocks:
                blocks[-1][4] = False
            continue
        if blocks and blocks[-1][4]:
            blocks[-1][1], blocks[-1][3] = i2, j2
        else:
            blocks.append([i1, i2, j1, j2, True])

    dels, ins, chg = [], [], []
    for i1, i2, j1, j2, _ in blocks:
        if i2 > i1 and j2 > j1:
            m = difflib.SequenceMatcher(None, A[i1:i2], B[j1:j2], autojunk=False)
            r = m.quick_ratio() if max(i2 - i1, j2 - j1) > 3000 else m.ratio()
            if r < 0.5 and max(i2 - i1, j2 - j1) >= 6:
                dels.append([i1, i2])
                ins.append([j1, j2])
            else:
                chg.append((i1, i2, j1, j2))
        elif i2 > i1:
            dels.append([i1, i2])
        elif j2 > j1:
            ins.append([j1, j2])

    # 2. spostamenti: un pezzo che manca in un punto e compare in un altro
    moves = []
    for d in dels:
        if d[1] - d[0] < 4:
            continue
        best = None
        dset = set(A[d[0]:d[1]])
        for k, (j1, j2) in enumerate(ins):
            if j2 - j1 < 0.5 * (d[1] - d[0]) or len(dset & set(B[j1:j2])) < 0.7 * len(dset):
                continue  # scrematura veloce: troppe poche parole in comune
            s = difflib.SequenceMatcher(None, A[d[0]:d[1]], B[j1:j2], autojunk=False)
            covered = sum(m.size for m in s.get_matching_blocks())
            if covered >= 0.7 * (d[1] - d[0]) and (best is None or covered > best[0]):
                best = (covered, k, s)
        if not best:
            continue
        _, k, s = best
        j1, j2 = ins[k]
        mbs = [m for m in s.get_matching_blocks() if m.size]
        lo, hi = j1 + mbs[0].b, j1 + mbs[-1].b + mbs[-1].size
        lo_a, hi_a = d[0] + mbs[0].a, d[0] + mbs[-1].a + mbs[-1].size
        moves.append({'from': page_of_b(a2b(d[0])), 'from_old': page_of_a(d[0]), 'to': page_of_b(lo), 'n': d[1] - d[0],
                      'words': [t[0] for t in a[d[0]:d[1]]]})
        inner = difflib.SequenceMatcher(None, A[lo_a:hi_a], B[lo:hi], autojunk=False)
        for tag, i1, i2, k1, k2 in inner.get_opcodes():
            if tag != 'equal':
                chg.append((lo_a + i1, lo_a + i2, lo + k1, lo + k2))
        # quello che resta fuori dal pezzo spostato rimane da segnalare
        dels.append([d[0], lo_a]) if lo_a > d[0] else None
        dels.append([hi_a, d[1]]) if d[1] > hi_a else None
        ins[k:k + 1] = [x for x in ([j1, lo], [hi, j2]) if x[1] > x[0]]
        d[1] = d[0]
    dels = [d for d in dels if d[1] > d[0]]

    # 3. pagine che esistono solo nel PDF (frontespizio, colophon, indice…)
    per_page = collections.Counter(t[2] for t in b)
    cnt = collections.Counter(b[j][2] for j1, j2 in ins for j in range(j1, j2))
    full = {p for p, c in cnt.items() if c >= 0.6 * per_page[p]} if only_pages else set()
    only_pdf_pages = set(full)
    added = []
    for j1, j2 in ins:
        run = []
        for j in range(j1, j2):
            if b[j][2] in full:
                if run:
                    added.append(run)
                run = []
            else:
                run.append(j)
        if run:
            added.append(run)

    res = {'words_doc': len(a), 'words_pdf': len(b), 'moves': moves, 'only_pdf_pages': only_pdf_pages,
           'missing': [], 'changed': [], 'added': [], '_a': a, '_b': b, '_matching': matching}
    for i1, i2 in dels:
        j = a2b(i1) - 1 if i1 else 0  # pagina del testo che precede il pezzo mancante
        res['missing'].append({'page': page_of_b(j), 'page_old': page_of_a(i1), 'doc': [t[0] for t in a[i1:i2]],
                               'ctx': join_words(t[0] for t in a[max(0, i1 - 5):i1]),
                               'after': join_words(t[0] for t in a[i2:i2 + 4])})
    for i1, i2, j1, j2 in chg:
        da, pb = [t[0] for t in a[i1:i2]], [t[0] for t in b[j1:j2]]
        if da == pb:
            continue
        if not pb:
            res['missing'].append({'page': page_of_b(a2b(i1) - 1 if i1 else 0), 'page_old': page_of_a(i1), 'doc': da,
                                   'ctx': join_words(t[0] for t in a[max(0, i1 - 5):i1]),
                                   'after': join_words(t[0] for t in a[i2:i2 + 4])})
        elif not da:
            res['added'].append({'page': page_of_b(j1), 'pdf': pb})
        else:
            res['changed'].append({'page': page_of_b(j1), 'page_old': page_of_a(i1), 'doc': da, 'pdf': pb})
    for run in added:
        res['added'].append({'page': page_of_b(run[0]), 'pdf': [b[j][0] for j in run]})
    for k in ('missing', 'changed', 'added'):
        res[k].sort(key=lambda d: d['page'])
    return res


def short(words, n=14):
    if len(words) <= n:
        return join_words(words)
    return join_words(words[:n // 2]) + ' … ' + join_words(words[-n // 2:])


# ---------------------------------------------------------------- preflight
def preflight(path, pdfp):
    out = {'fonts_not_embedded': set(), 'type3': set(), 'fonts': set(), 'meta': {}, 'boxes': None}
    r = PdfReader(path)
    try:
        md = r.metadata or {}
        out['meta'] = {'titolo': md.get('/Title'), 'autore': md.get('/Author')}
    except Exception:
        pass
    seen = set()

    def walk_fonts(res, depth=0):
        if res is None or depth > 4:
            return
        res = res.get_object()
        fonts = res.get('/Font')
        if fonts:
            for _, fref in fonts.get_object().items():
                key = getattr(fref, 'idnum', None) or id(fref)
                if key in seen:
                    continue
                seen.add(key)
                f = fref.get_object()
                name = re.sub(r'^[A-Z]{6}\+', '', str(f.get('/BaseFont', '?')).lstrip('/'))
                out['fonts'].add(name)
                if f.get('/Subtype') == '/Type3':
                    out['type3'].add(name)
                    continue
                desc = f.get('/FontDescriptor')
                if desc is None and '/DescendantFonts' in f:
                    desc = f['/DescendantFonts'][0].get_object().get('/FontDescriptor')
                desc = desc.get_object() if desc is not None else None
                if desc is None or not any(k in desc for k in ('/FontFile', '/FontFile2', '/FontFile3')):
                    out['fonts_not_embedded'].add(name)
        xo = res.get('/XObject')
        if xo:
            for _, xref in xo.get_object().items():
                x = xref.get_object()
                if x.get('/Subtype') == '/Form':
                    walk_fonts(x.get('/Resources'), depth + 1)

    for i, page in enumerate(r.pages):
        try:
            walk_fonts(page.get('/Resources'))
        except Exception:
            pass
        if i == 0:
            mb = page.mediabox
            tb = page.trimbox if '/TrimBox' in page else None
            out['boxes'] = (float(mb.width) * MM, float(mb.height) * MM,
                            (float(tb.width) * MM, float(tb.height) * MM) if tb is not None else None)
    imgs = []
    for pi, p in enumerate(pdfp.pages):
        for im in visibili(p, p.images):
            try:
                w_px, h_px = im['srcsize']
                dpi = min(w_px / (im['width'] / 72), h_px / (im['height'] / 72)) if im['width'] and im['height'] else 0
            except Exception:
                dpi = 0
            cs = str(im.get('colorspace'))
            if 'RGB' in cs:
                kind = 'RGB'
            elif 'CMYK' in cs:
                kind = 'CMYK'
            elif 'Gray' in cs:
                kind = 'scala di grigi'
            elif 'ICCBased' in cs:
                kind = 'ICC'
            else:
                kind = cs
            imgs.append((pi, round(dpi), kind))
    out['images'] = imgs
    return out


# ---------------------------------------------------------------- colophon
ISBN_RE = re.compile(r'(?:ISBN(?:[- ]?1[03])?[:\s]*)?\b(97[89](?:[\s\u2010-]?\d){10}|(?<=ISBN )\d(?:[\s\u2010-]?\d){8}[\s\u2010-]?[\dXx])\b', re.I)


def isbn_valid(code):
    d = re.sub(r'[^\dXx]', '', code).upper()
    if len(d) == 13 and d.isdigit():
        return sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(d)) % 10 == 0
    if len(d) == 10:
        tot = sum((10 - i) * (10 if c == 'X' else int(c)) for i, c in enumerate(d) if c.isdigit() or c == 'X')
        return tot % 11 == 0
    return False


def find_isbns(text):
    """[(ISBN come scritto, valido?)] senza doppioni"""
    out, seen = [], set()
    for m in ISBN_RE.finditer(text):
        code = m.group(1)
        key = re.sub(r'[^\dXx]', '', code)
        if key in seen:
            continue
        seen.add(key)
        out.append((code, isbn_valid(code)))
    return out


def colophon_check(lines, n_pages):
    """© e ISBN nelle prime e nelle ultime pagine (dove sta il colophon)"""
    zone = [ln for ln in lines if ln.page < 8 or ln.page >= n_pages - 4]
    text = ' '.join(ln.text for ln in zone)
    msgs, warn = [], []
    if not re.search(r'©|\(c\)\s*\d{4}|copyright|tutti i diritti|all rights reserved', text, re.I):
        msgs.append('ATTENZIONE: nelle prime e nelle ultime pagine non trovo © né «tutti i diritti riservati»: '
                    'manca il colophon?')
        warn.append('colophon da controllare')
    isbns = find_isbns(' '.join(ln.text for ln in lines))
    for code, ok in isbns:
        msgs.append('ISBN %s: %s' % (code, 'cifra di controllo giusta' if ok else
                                     'ATTENZIONE, cifra di controllo SBAGLIATA (numero copiato male?)'))
        if not ok:
            warn.append('ISBN sbagliato')
    if not isbns:
        msgs.append('nessun ISBN nel libro (va bene se il libro non ne ha uno)')
    if re.search(r'finito di stampare', text, re.I):
        msgs.append('c’è un «finito di stampare»: giusto per una tipografia; con la stampa su richiesta (KDP) '
                    'data e tipografia non si sanno, meglio solo «Prima edizione: mese anno»')
    return msgs, warn


# ---------------------------------------------------------------- controlli sul testo
def quote_problems(label, txt, pm, sizes, body):
    """Virgolette per paragrafo. Va bene una citazione su più paragrafi che riapre la virgoletta a ogni
    paragrafo, e un blocco di citazione (corpo più piccolo) che la chiude solo alla fine."""
    found = []
    paras, pos = [], 0
    for k, p in enumerate(txt.split('\n')):
        paras.append((p, pos, sizes[k] if k < len(sizes) else body))
        pos += len(p) + 1
    for o, c in OPEN_CLOSE:
        depth, first_open = 0, None
        for idx, (p, start, size) in enumerate(paras):
            for i, ch in enumerate(p):
                if ch == o:
                    if depth == 0:
                        first_open = start + i
                    depth += 1
                elif ch == c:
                    depth -= 1
                    if depth < 0:
                        found.append('pag. %d (%s): %s chiusa senza apertura: «…%s»'
                                     % (pm[start + i] + 1, label, c, p[max(0, i - 50):i + 1]))
                        depth = 0
            if depth > 0:
                nxt, nsize = (paras[idx + 1][0].lstrip(), paras[idx + 1][2]) if idx + 1 < len(paras) else ('', None)
                if nxt.startswith(o):
                    depth = 0  # citazione che prosegue: il paragrafo dopo riapre la virgoletta
                    continue
                if nsize is not None and abs(nsize - size) < 0.3 and abs(size - body) >= 0.5:
                    continue  # stesso blocco di citazione: la chiusura può arrivare più avanti
                found.append('pag. %d (%s): %s aperta e mai chiusa: «%s…»'
                             % (pm[first_open] + 1, label, o, txt[first_open:first_open + 50].replace('\n', ' ')))
                depth = 0
    return found


CHECKS = [
    ('segnaposto immagine rimasto nel testo', IMG_PLACEHOLDER),
    ('apostrofo diverso (ʼ invece di ’)', r'\wʼ'),
    ('apostrofo dritto (\' invece di ’)', r"\w'"),
    ('virgolette dritte (")', r'"'),
    ('tre punti invece dei puntini (…)', r'\.\.\.'),
    ('trattino tra spazi (forse una lineetta –)', r'(?<=\w) - (?=\w)'),
    ('trattino tra numeri (forse una lineetta –)', r'(?<=\d)-(?=\d)'),
    ('accento sbagliato', r'\b(?:[Pp]erchè|[Pp]oichè|[Aa]ffinchè|[Bb]enchè|[Ff]inchè|[Nn]è|[Ss]è|pò)\b'),
    ('E con apostrofo invece di È', r"\bE[’'ʼ]\s"),
    ('parola e numero attaccati', r'\b[a-zà-ù]{3,}\d+\b'),
    ('manca lo spazio dopo la punteggiatura', r'(?<=[a-zà-ù]{2})[,;:](?=[A-Za-zÀ-ÿ])'),
    ('punteggiatura doppia', r',,|;;|::|(?<!\.)\.\.(?!\.)|\.,|,\.'),
    ('spazio prima della punteggiatura', r'\w \.(?!\.)|\w ,'),
]


def char_problems(label, txt, pm):
    found = []
    for name, pat in CHECKS:
        ms = []
        for m in re.finditer(pat, txt):
            around = txt[max(0, m.start() - 15):m.end() + 15]
            if re.search(r'www\.|@|\.it\b|\.com\b|https?:', around):
                continue
            if m.group(0) == '.,' and re.search(r'(?:\b\w{1,4}|\b[A-ZÀ-Ý]+)\.,$', txt[max(0, m.start() - 8):m.end()]):
                continue  # abbreviazione: «op. cit.,», «M.,»
            ms.append(m)
        if ms:
            ex = txt[max(0, ms[0].start() - 25):ms[0].end() + 20].replace('\n', ' ')
            found.append('%s (%s): %d volt%s, pag. %s – es. «…%s…»'
                         % (name, label, len(ms), 'a' if len(ms) == 1 else 'e',
                            fmt_pages(pm[m.start()] for m in ms), ex))
    return found


# ---------------------------------------------------------------- principale
def pl(n, one, many):
    return '%d %s' % (n, one if n == 1 else many)


def fmt_pages(ps, limit=25):
    ps = sorted(set(ps))
    s = ', '.join(str(p + 1) for p in ps[:limit])
    return s + (' … (%d in tutto)' % len(ps) if len(ps) > limit else '')


def spelling_section(streams):
    """Ortografia e coerenza sul testo finale. streams: [(etichetta, testo, mappa pagine)]"""
    if testo_check is None:
        return [], []
    paras = []
    for label, txt, pm in streams:
        pos = 0
        for p in txt.split('\n'):
            paras.append((p, (label, pos, pm)))
            pos += len(p) + 1
    diz = testo_check.Dizionari(DIZ_DIR)
    base = testo_check.guess_lang(paras, diz)
    page = lambda t: t.loc[2][min(t.loc[1] + t.start, len(t.loc[2]) - 1)] + 1
    R, summary = [], []
    sospette, ricorrenti = testo_check.ortografia(paras, diz, base)
    if sospette is None:
        R.append('   Dizionari non trovati: controllata solo la coerenza.')
    else:
        R.append('   Lingua del testo: %s. Dizionari: %s.' % (base, ', '.join(diz.langs())))
        refusi = [s for s in sospette if s.get('kind', 'refuso') in ('refuso', 'spazio', 'refuso ligure')]
        altre = [s for s in sospette if s not in refusi]
        R.append('   -- Probabili refusi')
        for s in refusi:
            R.append('     pag. %-8s %-22s %s' % (','.join(sorted({str(page(t)) for t in s['toks']}, key=int)), s['word'],
                                                  ('→ ' + ' / '.join(s['suggest'])) if s['suggest'] else ''))
        if not refusi:
            R.append('     nessuno')
        if altre:
            R.append('   -- Dialetto, parole composte, termini ed esclamazioni (non nel dizionario, di solito volute): ' +
                     ', '.join(s['word'] for s in altre))
        if ricorrenti:
            R.append('   -- Non nel dizionario ma usate spesso (controlla solo la grafia): ' +
                     ', '.join('%s (%d)' % (w, n) for w, n in ricorrenti[:30]))
        if refusi:
            summary.append('%d probabil%s refus%s' % (len(refusi), 'e' if len(refusi) == 1 else 'i',
                                                       'o' if len(refusi) == 1 else 'i'))
    co = testo_check.coerenza(paras, diz, base)
    R.append('   -- Parole scritte in modi diversi')
    for f in co:
        R.append('     %-18s %s' % (f['kind'], ' · '.join(
            '%s %d (pag. %s)' % (w, n, ','.join(sorted({str(page(t)) for t in toks}, key=int)[:6]))
            for w, n, toks in f['forms'])))
    if not co:
        R.append('     nessuna')
    else:
        summary.append('%d parol%s scritt%s in modi diversi' % (len(co), 'a' if len(co) == 1 else 'e',
                                                                 'a' if len(co) == 1 else 'e'))
    return R, summary


def texture_check(by_page, geo, body):
    """Controlli da tipografo sulle righe giustificate:
    - righe lasche (spazi tra le parole oltre il doppio della media del libro) o strette (meno della metà)
    - la stessa parola all'inizio o alla fine di 3 righe di fila (si vede come una colonna)
    - ultima riga di paragrafo con una sola parola corta (es. «di.» da sola)"""
    import statistics
    R, summary = [], []
    meas = []
    for pi, lns in by_page.items():
        g = geo.get(pi % 2)
        if not g:
            continue
        right = g[1]
        for ln in lns:
            if ln.x1 < right - 3 or len(ln.words) < 5:
                continue
            gaps = [(b['x0'] - a['x1']) / ln.size for a, b in zip(ln.words, ln.words[1:])]
            if max(gaps) > 2.5:              # tabulazioni (indice, elenchi): non è testo giustificato
                continue
            gg = [x for x in gaps if x > 0.08]
            if len(gg) >= 3:
                meas.append((statistics.median(gg), pi, ln))
    if len(meas) < 30:
        return ['   testo giustificato non trovato o troppo poco: controllo non fatto.'], []
    med = statistics.median(m for m, _, _ in meas)
    loose = sorted([m for m in meas if m[0] > 2.0 * med], key=lambda m: -m[0])
    tight = sorted([m for m in meas if m[0] < 0.5 * med], key=lambda m: m[0])
    R.append('   spazio medio tra le parole: %.2f em (riferimento del libro)' % med)
    for label, items, why in (('righe lasche', loose, 'spazi più del doppio del normale: si vedono «buchi»'),
                              ('righe strette', tight, 'spazi meno della metà del normale: parole quasi attaccate')):
        if not items:
            continue
        R.append('   %s (%s): %d, pag. %s' % (label, why, len(items), fmt_pages([pi for _, pi, _ in items])))
        for m, pi, ln in items[:6]:
            R.append('      pag. %-4d %.2f em  «%s»' % (pi + 1, m, ln.text[:60]))
        summary.append('%d %s' % (len(items), label))
    stacks, runts = [], []
    word = lambda w: re.sub(r'[^\w]', '', w).lower()
    for pi, lns in sorted(by_page.items()):
        g = geo.get(pi % 2)
        for side in (0, -1):
            run, prev = 1, None
            for ln in lns:
                w = word(ln.words[side]['text']) if ln.words else ''
                if w and w == prev and len(w) >= 2:
                    run += 1
                    if run == 3:
                        stacks.append((pi, ln.words[side]['text'], 'inizio' if side == 0 else 'fine'))
                else:
                    run = 1
                prev = w
        if g:
            right = g[1]
            for a, b in zip(lns, lns[1:]):
                if a.x1 >= right - 3 and len(b.words) == 1 and len(word(b.words[0]['text'])) <= 4 \
                        and b.x1 < right - 30 and not b.text.endswith(HYPHENS):
                    runts.append((pi, b.text))
    if stacks:
        R.append('   stessa parola su 3 righe di fila (fa colonna): %s' %
                 '; '.join('pag. %d «%s» a %s riga' % (pi + 1, w, side) for pi, w, side in stacks[:10]))
        summary.append(pl(len(stacks), 'parola impilata', 'parole impilate'))
    if runts:
        R.append('   ultima riga di paragrafo con una sola parolina: %s' %
                 '; '.join('pag. %d «%s»' % (pi + 1, t) for pi, t in runts[:12]) +
                 (' … (%d in tutto)' % len(runts) if len(runts) > 12 else ''))
        summary.append(pl(len(runts), 'parolina sola', 'paroline sole') + ' in fondo al paragrafo')
    if not (loose or tight or stacks or runts):
        R.append('   nessun problema trovato.')
    R.append('   Si sistemano con la crenatura/spaziatura del paragrafo (±10–20), una parola sillabata a mano o un '
             'a capo spostato nel paragrafo, non allargando le singole righe.')
    return R, summary


def line_vocab(lines):
    """Parole intere delle righe del PDF: esclude i pezzi delle parole spezzate a fine riga («ripor-» / «tava»),
    altrimenti sembrerebbero parole vere e la sillabazione non verrebbe più riunita."""
    v = set()
    for i, ln in enumerate(lines):
        ws = WORD.findall(re.sub(r'\S*%s\S*' % CAP, ' ', ln.text))   # la parola col capolettera è incerta
        if i > 0 and lines[i - 1].text.endswith(HYPHENS) and ws:
            ws = ws[1:]
        if ln.text.endswith(HYPHENS) and ws:
            ws = ws[:-1]
        v.update(plain(w) for w in ws)
    return v


def pdf_streams(path, vocab_extra=()):
    pdfp, pages, body, note_size = read_pdf(path)
    lines, refs, nums = classify(pages, body, note_size)
    return {'pdfp': pdfp, 'pages': pages, 'lines': lines, 'body': body, 'note_size': note_size}


def compare_pdfs(old_path, new_path):
    """Confronto tra due versioni del PDF impaginato: cosa è cambiato e da dove si è spostata l'impaginazione."""
    old, new = pdf_streams(old_path), pdf_streams(new_path)
    vocab = set()
    for d in (old, new):
        vocab |= line_vocab(d['lines'])
    for d in (old, new):
        d['testo'] = build_stream([ln for ln in d['lines'] if ln.kind == 'testo'], vocab)
        d['note'] = build_stream([ln for ln in d['lines'] if ln.kind == 'nota'], vocab)
    no, nn = len(old['pages']), len(new['pages'])
    R = ['CONFRONTA PDF – rapporto', 'Versione precedente: %s (%d pagine)' % (os.path.basename(old_path), no),
         'Versione nuova:      %s (%d pagine)' % (os.path.basename(new_path), nn), '']
    summary, total = [], 0
    reflow_from = None
    for label in ('testo', 'note'):
        ot, op_, _ = old[label]
        nt, np_, _ = new[label]
        r = compare(ot, nt, np_, doc_pages=op_, only_pages=False)
        R.append('== %s: %d parole prima, %d ora' % (label.upper(), r['words_doc'], r['words_pdf']))
        items = []
        for d in r['changed']:
            items.append((d['page'], 'pag. %3d → %-3d «%s»  →  «%s»' % (d['page_old'] + 1, d['page'] + 1,
                                                                    short(d['doc'], 10), short(d['pdf'], 10))))
        for d in r['missing']:
            items.append((d['page'], 'pag. %3d → %-3d TOLTO   «%s»' % (d['page_old'] + 1, d['page'] + 1, short(d['doc']))))
        for d in r['added']:
            items.append((d['page'], 'pag.     → %-3d AGGIUNTO «%s»' % (d['page'] + 1, short(d['pdf']))))
        for m in r['moves']:
            items.append((m['to'], 'pag. %3d → %-3d SPOSTATO «%s» (%d parole)' % (m['from_old'] + 1, m['to'] + 1,
                                                                                short(m['words'], 8), m['n'])))
        items.sort(key=lambda x: x[0])
        R += ['   ' + x for _, x in items] or ['   nessuna differenza.']
        R.append('')
        total += len(items)
        # impaginazione: la prima pagina il cui inizio non corrisponde più
        if label == 'testo':
            a, b, matching = r['_a'], r['_b'], r['_matching']
            b2a = {}
            for ma, mb, size in matching:
                for k in range(size):
                    b2a[mb + k] = ma + k
            first_tok = {}
            for j, t in enumerate(b):
                first_tok.setdefault(t[2], j)
            for p in sorted(first_tok):
                j = first_tok[p]
                i = b2a.get(j)
                if i is None:
                    continue
                prev_same = i == 0 or a[i - 1][2] != a[i][2]
                if a[i][2] != p or not prev_same:
                    reflow_from = p
                    break
    R.append('== IMPAGINAZIONE')
    if reflow_from is None:
        R.append('   Tutte le pagine iniziano con le stesse parole di prima: le correzioni non hanno spostato niente.')
    else:
        R.append('   Dalla pag. %d in poi le pagine non iniziano più dove iniziavano prima:' % (reflow_from + 1))
        R.append('   controlla da lì righe isolate, parole spezzate tra pagine, titoli e immagini.')
        summary.append('impaginazione spostata dalla pag. %d' % (reflow_from + 1))
    if nn != no:
        R.append('   Pagine: %d → %d (%+d).%s' % (no, nn, nn - no, '' if nn % 4 == 0 else ' Non è un multiplo di 4.'))
        summary.append('pagine %d → %d' % (no, nn))
    R.append('')
    R.append('Per i controlli completi sulla versione nuova usa Controlla PDF solo su quel PDF.')
    R.append('Controlla PDF %s' % VERSIONE)
    R[4:4] = ['IN BREVE: %d differenz%s nel testo%s.' % (total, 'a' if total == 1 else 'e',
                                                      ('; ' + '; '.join(summary)) if summary else ''), '']
    out = os.path.join(os.path.dirname(os.path.abspath(new_path)),
                       os.path.splitext(os.path.basename(new_path))[0] + '_confronto.txt')
    open(out, 'w', encoding='utf-8').write('\n'.join(R) + '\n')
    return out


def pagine_singole(path):
    """PDF esportato «a doppie pagine» (Affinity: Esporta → Doppie pagine): ogni foglio largo il doppio diventa
    due pagine, così il mockup e la scelta automatica lavorano sulle pagine vere. Altrimenti il PDF com'è."""
    from pypdf import PdfReader, PdfWriter, Transformation, PageObject
    import tempfile
    r = PdfReader(path)
    ws = [float(pg.mediabox.width) for pg in r.pages]
    hs = [float(pg.mediabox.height) for pg in r.pages]
    if not ws:
        return path, 0
    single = min(ws)
    doppi = [i for i, w in enumerate(ws) if 1.8 <= w / single <= 2.2 and abs(hs[i] - hs[ws.index(single)]) < 2]
    if len(doppi) < max(1, len(ws) // 3) or single / hs[ws.index(single)] > 1.0:
        return path, 0
    w = PdfWriter()
    for i, pg in enumerate(r.pages):
        if i not in doppi:
            w.add_page(pg)
            continue
        x0, y0 = float(pg.mediabox.left), float(pg.mediabox.bottom)
        half = float(pg.mediabox.width) / 2
        for k in (0, 1):
            nq = PageObject.create_blank_page(width=half, height=float(pg.mediabox.height))
            nq.merge_transformed_page(pg, Transformation().translate(tx=-(x0 + k * half), ty=-y0))
            w.add_page(nq)
    try:
        if r.metadata:
            w.add_metadata({k: v for k, v in r.metadata.items() if isinstance(v, str)})
    except Exception:
        pass
    fd, out = tempfile.mkstemp(suffix='_pagine.pdf')
    os.close(fd)
    with open(out, 'wb') as f:
        w.write(f)
    return out, len(doppi)


def main(pdf_path, docx_path=None):
    tmp, doppi = pagine_singole(pdf_path)
    try:
        return _main(tmp, docx_path, pdf_path, doppi)
    finally:
        if tmp != pdf_path:
            try:
                os.remove(tmp)
            except OSError:
                pass


def _main(pdf_path, docx_path, orig, doppi):
    pdfp, pages, body, note_size = read_pdf(pdf_path)
    lines, refs, nums = classify(pages, body, note_size)
    n = len(pages)
    text_lines = [ln for ln in lines if ln.kind == 'testo']
    note_lines = [ln for ln in lines if ln.kind == 'nota']

    d_body = d_notes = None
    docx_error = None
    if docx_path:
        try:
            d_body, d_notes = docx_streams(docx_path)
        except Exception as e:
            docx_error, docx_path = '%s (%s)' % (os.path.basename(docx_path), str(e)[:120]), None
    vocab = line_vocab(lines)
    for t in [d_body or '', d_notes or '']:
        vocab.update(plain(w) for w in WORD.findall(t))
    body_text, body_pages, body_sizes = build_stream(text_lines, vocab)
    notes_text, notes_pages, notes_sizes = build_stream(note_lines, vocab)

    R = ['CONTROLLA PDF – rapporto', 'PDF: %s' % os.path.basename(orig)]
    if doppi:
        R.append('Il PDF è esportato a doppie pagine: ho diviso %d fogli doppi, i numeri di pagina sono quelli '
                 'delle pagine vere.' % doppi)
    if docx_path:
        R.append('Confrontato con: %s' % os.path.basename(docx_path))
    R.append('')
    summary = []

    # ---- 1. testo
    R.append('== 1. TESTO PERSO, CAMBIATO O SPOSTATO')
    if docx_path:
        for label, dt, pt, pm in (('testo', d_body, body_text, body_pages), ('note', d_notes, notes_text, notes_pages)):
            r = compare(dt, pt, pm)
            R.append('-- %s: %d parole nel .docx, %d nel PDF' % (label.upper(), r['words_doc'], r['words_pdf']))
            if not (r['missing'] or r['changed'] or r['added'] or r['moves']):
                R.append('   identico.')
            if r['missing']:
                summary.append(pl(len(r['missing']), 'pezzo', 'pezzi') + ' di %s mancante nel PDF' % label
                               if len(r['missing']) == 1 else
                               pl(len(r['missing']), 'pezzo', 'pezzi') + ' di %s mancanti nel PDF' % label)
                R.append('   MANCANTE NEL PDF (controlla per primo: può essere testo perso):')
                for d in r['missing'][:40]:
                    R.append('     ~pag. %-4d «%s»   (nel .docx tra «…%s» e «%s…»)'
                             % (d['page'] + 1, short(d['doc']), d['ctx'], d['after']))
            if r['changed']:
                R.append('   CAMBIATO dopo l’importazione (correzioni: verifica che siano tutte volute):')
                for d in r['changed'][:80]:
                    R.append('     pag. %-4d «%s»  →  «%s»' % (d['page'] + 1, short(d['doc'], 10), short(d['pdf'], 10)))
                if len(r['changed']) > 80:
                    R.append('     … e altri %d' % (len(r['changed']) - 80))
            if r['added']:
                R.append('   SOLO NEL PDF (aggiunto in impaginazione):')
                for d in r['added'][:40]:
                    R.append('     pag. %-4d «%s»' % (d['page'] + 1, short(d['pdf'])))
            big = [m for m in r['moves'] if abs(m['to'] - m['from']) > 2]
            small = [m for m in r['moves'] if abs(m['to'] - m['from']) <= 2]
            if big:
                R.append('   SPOSTATO (in un altro punto del libro rispetto al .docx):')
                for m in big:
                    R.append('     da ~pag. %d a pag. %d: «%s» (%d parole)' % (m['from'] + 1, m['to'] + 1, short(m['words'], 8), m['n']))
            if small:
                R.append('   %d pezzi brevi in posizione un po’ diversa (didascalie, riquadri: di solito normale), pag. %s'
                         % (len(small), fmt_pages(m['to'] for m in small)))
            if r['only_pdf_pages']:
                R.append('   Pagine che esistono solo nel PDF (frontespizio, colophon, indice…): %s'
                         % fmt_pages(r['only_pdf_pages']))
    elif docx_error:
        R.append('   Saltato: non riesco a leggere il .docx %s.' % docx_error)
        summary.append('confronto del testo saltato (.docx illeggibile)')
    else:
        R.append('   Saltato: seleziona insieme il PDF e il .docx importato per confrontare il testo.')
    R.append('')

    # ---- 2. note
    R.append('== 2. NOTE')
    issues = []
    for label, seq in (('richiamo', refs), ('numero di nota', nums)):
        prev = 0
        for item in seq:
            pi, k = item[0], item[3]
            if k != prev + 1:
                issues.append('pag. %d: %s %d dopo il %d' % (pi + 1, label, k, prev))
            prev = k
    if len(refs) != len(nums):
        issues.append('richiami nel testo: %d, note a piè di pagina: %d' % (len(refs), len(nums)))
    ref_page = {it[3]: it[0] for it in refs}
    for it in nums:
        k, np_ = it[3], it[0]
        if k in ref_page and np_ != ref_page[k]:
            issues.append('nota %d: richiamo a pag. %d, nota a pag. %d' % (k, ref_page[k] + 1, np_ + 1))
    R.append('   %d richiami, %d note.' % (len(refs), len(nums)))
    R += ['   ' + x for x in issues] or ['   sequenza regolare, ogni nota sulla pagina del suo richiamo.']
    if issues:
        summary.append('note: ' + pl(len(issues), 'cosa', 'cose') + ' da controllare')
    R.append('')

    # ---- 3. virgolette e caratteri
    R.append('== 3. VIRGOLETTE E CARATTERI')
    found = quote_problems('testo', body_text, body_pages, body_sizes, body) + \
        quote_problems('note', notes_text, notes_pages, notes_sizes, note_size or body)
    q = len(found)
    found += char_problems('testo', body_text, body_pages) + char_problems('note', notes_text, notes_pages)
    if q:
        summary.append(pl(q, 'virgoletta', 'virgolette') + ' da controllare')
    if len(found) > q:
        summary.append(pl(len(found) - q, 'tipo', 'tipi') + ' di caratteri incoerenti')
    R += ['   ' + x for x in found] or ['   nessun problema trovato.']
    R.append('')

    # ---- 3b. ortografia e coerenza
    R.append('== 3b. ORTOGRAFIA E COERENZA')
    sp, sp_sum = spelling_section([('testo', body_text, body_pages), ('note', notes_text, notes_pages)])
    R += sp
    summary += sp_sum
    R.append('')

    # ---- 4. sillabazione e righe isolate
    R.append('== 4. PAROLE SPEZZATE E RIGHE ISOLATE')
    by_page = collections.defaultdict(list)
    for ln in text_lines:
        if abs(ln.size - body) < 0.3:
            by_page[ln.page].append(ln)
    hy = lambda ln: ln.text.endswith(HYPHENS)
    split_pages, ladders = [], []
    for pi, lns in by_page.items():
        lns.sort(key=lambda l: l.top)
        if lns and hy(lns[-1]):
            split_pages.append(pi)
        run = 0
        for ln in lns:
            run = run + 1 if hy(ln) else 0
            if run == 3:
                ladders.append(pi)
    rows = []
    if split_pages:
        worst = [p for p in split_pages if (p + 1) % 2 == 1]
        rows.append('parola spezzata tra una pagina e la successiva: pag. %s' % fmt_pages(split_pages) +
                    ('\n     di queste, si gira il foglio a pag. %s (le più fastidiose)' % fmt_pages(worst) if worst else ''))
    if ladders:
        rows.append('3 o più righe di fila che finiscono con il trattino: pag. %s' % fmt_pages(ladders))
    # margini per pagine pari e dispari (possono essere diversi)
    geo = {}
    for par in (0, 1):
        ls = [ln for pi, lns in by_page.items() if pi % 2 == par for ln in lns]
        if len(ls) < 10:
            continue
        left = collections.Counter(round(ln.x0) for ln in ls).most_common(1)[0][0]
        right = collections.Counter(round(ln.x1) for ln in ls).most_common(1)[0][0]
        ind = collections.Counter(round(ln.x0) - left for ln in ls if 4 <= round(ln.x0) - left <= 30).most_common(1)
        firsts = collections.Counter(round(lns[0].top) for pi, lns in by_page.items() if pi % 2 == par and lns)
        geo[par] = (left, right, ind[0][0] if ind else None, firsts.most_common(1)[0][0])
    widows, orphans, lone_titles = [], [], []
    for pi, lns in sorted(by_page.items()):
        g = geo.get(pi % 2)
        if not g or not g[2]:
            continue
        left, right, ind, text_top = g
        starts = lambda ln: abs(ln.x0 - (left + ind)) <= 2.5
        full = lambda ln: ln.x1 >= right - 6
        first = lns[0]
        second = lns[1] if len(lns) > 1 else None
        if abs(first.x0 - left) <= 2.5 and not full(first) and abs(first.top - text_top) < 3 and \
                (second is None or starts(second) or second.top - first.bottom > 1.5 * body):
            widows.append(pi)
        if len(lns) >= 2:
            last, before = lns[-1], lns[-2]
            if starts(last) and not full(before) and last.bottom > 0.6 * pages[pi]['height']:
                orphans.append(pi)
    # titoli in fondo alla pagina, con il testo che parte solo nella pagina dopo
    for pi in range(n):
        tl = [ln for ln in text_lines if ln.page == pi and ln.size >= body + 1.5]
        if not tl:
            continue
        low = max(tl, key=lambda l: l.bottom)
        below = [ln for ln in text_lines if ln.page == pi and ln.top > low.bottom]
        if not below and low.bottom > 0.6 * pages[pi]['height'] and pi + 1 < n and pages[pi + 1]['words']:
            lone_titles.append(pi)
    ind = any(g[2] for g in geo.values())
    if widows:
        rows.append('probabile riga vedova (ultima riga di un paragrafo in cima alla pagina): pag. %s'
                    % fmt_pages(widows))
    if orphans:
        rows.append('probabile riga orfana (prima riga di un paragrafo da sola in fondo alla pagina): pag. %s'
                    % fmt_pages(orphans))
    if split_pages:
        summary.append(pl(len(split_pages), 'parola spezzata', 'parole spezzate') + ' tra due pagine')
    if lone_titles:
        rows.append('titolo in fondo alla pagina, con il testo che inizia nella pagina dopo: pag. %s'
                    % fmt_pages(lone_titles))
        summary.append(pl(len(lone_titles), 'titolo', 'titoli') + ' in fondo alla pagina')
    if widows or orphans:
        summary.append(pl(len(widows) + len(orphans), 'probabile riga isolata', 'probabili righe isolate'))
    R += ['   ' + x for x in rows] or ['   nessun problema trovato.']
    if not ind:
        R.append('   (righe isolate non controllate: non ho trovato un rientro di prima riga)')
    R.append('')

    # ---- 4b. colore tipografico: righe lasche o strette, parole impilate, ultime righe con una parolina
    R.append('== 4b. SPAZIATURA E COLORE DEL TESTO')
    tc, tc_sum = texture_check(by_page, geo, body)
    R += tc
    summary += tc_sum
    R.append('')

    # ---- 5. pagine
    R.append('== 5. PAGINE')
    sizes = collections.Counter((round(pg['width'] * MM), round(pg['height'] * MM)) for pg in pages)
    R.append('   %d pagine, formato %s mm.' % (n, ' / '.join('%d×%d' % s for s in sizes)))
    if len(sizes) > 1:
        R.append('   ATTENZIONE: pagine di formati diversi.')
    for k in (4, 8, 16):
        extra = (-n) % k
        R.append('   multiplo di %-2d: %s' % (k, 'sì' if extra == 0 else 'no, mancano %d pagine (→ %d)' % (extra, n + extra)))
    if n % 4:
        summary.append('%d pagine: non è un multiplo di 4' % n)
    blank = {i for i, pg in enumerate(pages) if not pg['words'] and not pg['images'] and not pg['graphics']}
    if blank:
        R.append('   pagine bianche: %s' % fmt_pages(blank))
        leaves = [i for i in sorted(blank) if i % 2 == 0 and i + 1 in blank]  # dispari (destra) + pari (retro)
        if leaves:
            R.append('   fogli interamente bianchi (fronte e retro): %s'
                     % ', '.join('%d-%d' % (i + 1, i + 2) for i in leaves))
            R.append('     → se non sono voluti, ognuno toglie 2 pagine; il capitolo dopo partirebbe due pagine prima,')
            R.append('       sempre a destra.')
            summary.append(pl(len(leaves), 'foglio interamente bianco', 'fogli interamente bianchi'))
        lone = [i for i in sorted(blank) if i % 2 == 0 and i + 1 not in blank and i not in (0, n - 1, n - 2)]
        if lone:
            R.append('   pagine bianche a destra (dispari) con testo sul retro: %s' % fmt_pages(lone))
    R.append('')

    # ---- 6. preflight
    pf = preflight(orig, pdfp)
    R.append('== 6. PREFLIGHT')
    if pf['boxes']:
        w, h, tb = pf['boxes']
        bleed = tb and (abs(tb[0] - w) > 0.5 or abs(tb[1] - h) > 0.5)
        R.append('   pagina %.1f × %.1f mm%s' % (w, h, ('; rifilo %.1f × %.1f mm (abbondanza presente)' % tb) if bleed else
                                                   '; senza abbondanza (serve solo se qualcosa arriva al bordo)'))
    R.append('   font usati: %s' % (', '.join(sorted(pf['fonts'])) or '—'))
    if pf['fonts_not_embedded']:
        R.append('   ATTENZIONE, font non incorporati: %s' % ', '.join(sorted(pf['fonts_not_embedded'])))
        summary.append('font non incorporati')
    else:
        R.append('   tutti i font sono incorporati.')
    if pf['type3']:
        R.append('   font Type 3 (possono stampare male): %s' % ', '.join(sorted(pf['type3'])))
    imgs = pf['images']
    R.append('   immagini: %d (%s)' % (len(imgs), ', '.join('%d %s' % (c, k) for k, c in
                                                          collections.Counter(k for _, _, k in imgs).items()) or '—'))
    rgb = [p for p, _, k in imgs if k == 'RGB']
    if rgb:
        R.append('   ATTENZIONE, immagini RGB: pag. %s' % fmt_pages(rgb))
        summary.append('immagini RGB')
    low = [(p, d) for p, d, _ in imgs if 0 < d < 285]
    if low:
        R.append('   risoluzione sotto i 300 dpi: %s' % ', '.join('pag. %d (%d dpi)' % (p + 1, d) for p, d in low[:20]))
        if any(d < 200 for _, d in low):
            summary.append('immagini sotto i 200 dpi')
    elif imgs:
        R.append('   risoluzione: tutte intorno ai 300 dpi o più.')
    meta = pf['meta']
    R.append('   metadati: titolo «%s», autore «%s»' % (meta.get('titolo') or '—', meta.get('autore') or '—'))
    first_text = plain(' '.join(ln.text for ln in lines if ln.page < 6))
    for k in ('titolo', 'autore'):
        if meta.get(k) and plain(str(meta[k])) not in first_text:
            R.append('   ATTENZIONE: %s nei metadati non compare nelle prime pagine del libro.' %
                     ('il titolo' if k == 'titolo' else 'l’autore'))
            summary.append('metadati: %s da controllare' % k)
    cmsg, cwarn = colophon_check([ln for ln in lines if ln.kind in ('testo', 'nota')], len(pdfp.pages))
    R += ['   colophon: ' + m for m in cmsg]
    summary += cwarn
    R.append('')
    R.append('«Probabile» = il controllo si basa sulla posizione delle righe: verifica a occhio.')
    R.append('Controlla PDF %s' % VERSIONE)

    head = ['IN BREVE: ' + ('; '.join(summary) + '.' if summary else 'nessun problema trovato.'), '']
    i = R.index('') + 1
    R[i:i] = head
    out = os.path.join(os.path.dirname(os.path.abspath(orig)),
                       os.path.splitext(os.path.basename(orig))[0] + '_controllo.txt')
    open(out, 'w', encoding='utf-8').write('\n'.join(R) + '\n')
    return out


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--verifica']:
        print('Controlla PDF', VERSIONE)
        sys.exit(0)
    pdfs = [a for a in args if a.lower().endswith('.pdf')]
    docs = [a for a in args if a.lower().endswith('.docx')]
    if len(pdfs) == 2 and not docs:
        for p in pdfs:
            try:
                pdfplumber.open(p).close()
            except Exception:
                sys.exit('Il PDF «%s» non si apre: è danneggiato o protetto da password. '
                         'Esportalo di nuovo e riprova.' % os.path.basename(p))
        # la versione precedente è il file modificato prima
        old, new = sorted((os.path.abspath(p) for p in pdfs), key=os.path.getmtime)
        print(compare_pdfs(old, new))
        sys.exit(0)
    if len(pdfs) != 1 or len(docs) > 1:
        print(__doc__)
        sys.exit('Seleziona un solo PDF (e, se vuoi il confronto del testo, un solo .docx).')
    try:
        pdfplumber.open(pdfs[0]).close()
    except Exception:
        sys.exit('Il PDF non si apre: è danneggiato o protetto da password. Esportalo di nuovo e riprova.')
    print(main(os.path.abspath(pdfs[0]), os.path.abspath(docs[0]) if docs else None))
