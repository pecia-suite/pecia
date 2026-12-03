#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["lxml", "pdfplumber", "pypdf"]
# ///
"""
Pulisci – prepara un manoscritto Word per l'importazione in InDesign, Affinity o altri programmi di impaginazione.

Uso:  pulisci.py MANOSCRITTO.docx|.doc|.pdf [PROFILO.json] [CARTELLA_USCITA] [--scelte "chiave=valore<TAB>…"]
      pulisci.py --spec   (la finestra delle scelte, in JSON)
      senza profilo usa l'unico profilo nella cartella «profili»; senza cartella crea
      «<nome> – Pulisci» accanto al manoscritto. L'ultima riga stampata è il .docx pulito.

Cosa fa, in ordine:
  1. converte .doc/.rtf/.odt in .docx (LibreOffice) e lavora sempre su una copia;
     un PDF (con testo, non scansionato) lo legge direttamente (da_pdf.py)
  2. legge testo, corsivi, note, immagini ed evidenziazioni
  3. pulizia tipografica: le correzioni sicure le applica, quelle di convenzione
     le propone come revisioni di Word, i dubbi li lascia come commenti
  4. assegna a ogni paragrafo uno stile del template (nomi presi dal profilo)
  5. estrae le immagini e lascia un segnaposto [IMG nn] nel testo
  6. scrive il .docx pulito e un rapporto
"""
import sys, os, re, json, zipfile, shutil, subprocess, datetime, collections, tempfile
from xml.sax.saxutils import escape
from lxml import etree
from condivisi import avanzamento
from condivisi.uscite import cartella_di as cartella_uscite
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import testo_check
except ImportError:
    testo_check = None
DIZ_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dizionari')

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = '{%s}' % WNS
RNS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
R = '{%s}' % RNS
ANS = 'http://schemas.openxmlformats.org/drawingml/2006/main'
VNS = 'urn:schemas-microsoft-com:vml'
MCNS = 'http://schemas.openxmlformats.org/markup-compatibility/2006'
PKG_REL = 'http://schemas.openxmlformats.org/package/2006/relationships'

TOK_FN, TOK_IMG, TOK_BR, TOK_FNMARK = '', '', '', ''
TOKENS = TOK_FN + TOK_IMG + TOK_BR + TOK_FNMARK


# ---------------------------------------------------------------- modello
class Cell:
    """Un carattere (o un segnaposto: rimando a nota, immagine, a capo) con il suo formato."""
    __slots__ = ('ch', 'props', 'data', 'flag', 'hl')

    def __init__(self, ch, props=None, data=None, flag=None, hl=None):
        self.ch, self.props, self.data, self.flag, self.hl = ch, props or {}, data, flag, hl


class Para:
    def __init__(self, cells, jc=None, src=None):
        self.cells = cells
        self.jc = jc
        self.src = src            # indice del paragrafo nell'originale
        self.pagebreak = False
        self.style = None         # chiave di stile del profilo
        self.comments = []        # (cella_inizio, cella_fine, testo)
        self.blank_before = 0
        self.lead = 0
        self.flags = set()

    def text(self, include_deleted=False):
        return ''.join(c.ch for c in self.cells if include_deleted or c.flag != 'del')

    def plain(self):
        return ''.join(c.ch for c in self.cells if c.ch not in TOKENS and c.flag != 'del')


# ---------------------------------------------------------------- lettura
def is_on(el):
    if el is None:
        return False
    v = el.get(W + 'val')
    return v is None or v not in ('0', 'false', 'off', 'none')


def run_props(rpr, base_size):
    p = {}
    if rpr is None:
        p['size'] = base_size
        return p
    if is_on(rpr.find(W + 'i')):
        p['i'] = True
    if is_on(rpr.find(W + 'b')):
        p['b'] = True
    va = rpr.find(W + 'vertAlign')
    if va is not None and va.get(W + 'val') in ('superscript', 'subscript'):
        p['va'] = va.get(W + 'val')
    if is_on(rpr.find(W + 'smallCaps')):
        p['sc'] = True
    sz = rpr.find(W + 'sz')
    p['size'] = int(sz.get(W + 'val')) / 2 if sz is not None else base_size
    hl = rpr.find(W + 'highlight')
    if hl is not None and hl.get(W + 'val') not in (None, 'none'):
        p['hl'] = hl.get(W + 'val')
    shd = rpr.find(W + 'shd')
    if shd is not None and shd.get(W + 'fill') not in (None, 'auto', 'FFFFFF', 'ffffff'):
        p['hl'] = 'shd:' + shd.get(W + 'fill')
    return p


class Reader:
    def __init__(self, docx_path):
        self.z = zipfile.ZipFile(docx_path)
        self.doc = etree.fromstring(self.z.read('word/document.xml'))
        self.rels = {}
        try:
            rx = etree.fromstring(self.z.read('word/_rels/document.xml.rels'))
            for r in rx:
                self.rels[r.get('Id')] = r.get('Target')
        except KeyError:
            pass
        self.footnotes = {}
        try:
            self.fn_xml = etree.fromstring(self.z.read('word/footnotes.xml'))
        except KeyError:
            self.fn_xml = None
        self.base_size = self._base_size()
        self.style_italic = self._styles_with('i')
        self.style_bold = self._styles_with('b')

    def _base_size(self):
        try:
            st = etree.fromstring(self.z.read('word/styles.xml'))
        except KeyError:
            return 12.0
        size = 12.0
        dd = st.find(W + 'docDefaults')
        if dd is not None:
            for sz in dd.iter(W + 'sz'):
                size = int(sz.get(W + 'val')) / 2
        for s in st.findall(W + 'style'):
            if s.get(W + 'default') == '1' and s.get(W + 'type') == 'paragraph':
                for sz in s.iter(W + 'sz'):
                    size = int(sz.get(W + 'val')) / 2
        return size

    def _styles_with(self, tag):
        out = set()
        try:
            st = etree.fromstring(self.z.read('word/styles.xml'))
        except KeyError:
            return out
        for s in st.findall(W + 'style'):
            rpr = s.find(W + 'rPr')
            if rpr is not None and is_on(rpr.find(W + tag)):
                out.add(s.get(W + 'styleId'))
        return out

    def paragraph_cells(self, p):
        cells, pagebreak = [], False
        ppr = p.find(W + 'pPr')
        para_size = self.base_size
        if ppr is not None:
            rpr = ppr.find(W + 'rPr')
            if rpr is not None and rpr.find(W + 'sz') is not None:
                para_size = int(rpr.find(W + 'sz').get(W + 'val')) / 2
            if ppr.find(W + 'pageBreakBefore') is not None and is_on(ppr.find(W + 'pageBreakBefore')):
                pagebreak = True
        field_state = []

        def walk(el):
            nonlocal pagebreak
            for ch in el:
                tag = ch.tag
                if tag == W + 'r':
                    rpr = ch.find(W + 'rPr')
                    props = run_props(rpr, para_size)
                    if rpr is not None:
                        rs = rpr.find(W + 'rStyle')
                        if rs is not None:
                            if rs.get(W + 'val') in self.style_italic:
                                props['i'] = True
                            if rs.get(W + 'val') in self.style_bold:
                                props['b'] = True
                    for c in ch:
                        t = c.tag
                        if t == W + 'fldChar':
                            ft = c.get(W + 'fldCharType')
                            if ft == 'begin':
                                field_state.append('code')
                            elif ft == 'separate' and field_state:
                                field_state[-1] = 'result'
                            elif ft == 'end' and field_state:
                                field_state.pop()
                            continue
                        if field_state and field_state[-1] == 'code':
                            continue
                        if t == W + 't':
                            for x in (c.text or ''):
                                cells.append(Cell(x, dict(props)))
                        elif t == W + 'tab':
                            cells.append(Cell('\t', dict(props)))
                        elif t in (W + 'br', W + 'cr'):
                            if c.get(W + 'type') == 'page':
                                pagebreak = True
                            elif c.get(W + 'type') != 'column':
                                cells.append(Cell(TOK_BR, dict(props)))
                        elif t == W + 'noBreakHyphen':
                            cells.append(Cell('‑', dict(props)))
                        elif t == W + 'footnoteReference':
                            cells.append(Cell(TOK_FN, {}, data=c.get(W + 'id')))
                        elif t == W + 'footnoteRef':
                            cells.append(Cell(TOK_FNMARK, {}))
                        elif t in (W + 'drawing', W + 'pict', '{%s}AlternateContent' % MCNS, W + 'object'):
                            ids = [b.get(R + 'embed') for b in c.iter('{%s}blip' % ANS) if b.get(R + 'embed')]
                            ids += [b.get(R + 'id') for b in c.iter('{%s}imagedata' % VNS) if b.get(R + 'id')]
                            if ids:
                                cells.append(Cell(TOK_IMG, {}, data=ids[0]))
                elif tag in (W + 'hyperlink', W + 'smartTag', W + 'ins', W + 'fldSimple', W + 'customXml',
                             W + 'sdt', W + 'sdtContent', W + 'moveTo'):
                    walk(ch)
                elif tag in (W + 'del', W + 'moveFrom', W + 'pPr'):
                    continue
        walk(p)
        jc = None
        if ppr is not None and ppr.find(W + 'jc') is not None:
            jc = {'center': 'C', 'both': 'J', 'distribute': 'J', 'left': 'L', 'start': 'L',
                  'right': 'R', 'end': 'R'}.get(ppr.find(W + 'jc').get(W + 'val'), None)
        return cells, jc, pagebreak

    def body_paragraphs(self):
        body = self.doc.find(W + 'body')
        out, tables = [], 0

        def visit(el):
            nonlocal tables
            for ch in el:
                if ch.tag == W + 'p':
                    cells, jc, pb = self.paragraph_cells(ch)
                    para = Para(cells, jc, src=len(out))
                    para.pagebreak = pb
                    out.append(para)
                elif ch.tag == W + 'tbl':
                    tables += 1
                    for p in ch.iter(W + 'p'):
                        cells, jc, pb = self.paragraph_cells(p)
                        para = Para(cells, jc, src=len(out))
                        para.flags.add('tabella')
                        out.append(para)
                elif ch.tag in (W + 'sdt', W + 'sdtContent', W + 'customXml'):
                    visit(ch)
        visit(body)
        return out, tables

    def footnote_paragraphs(self):
        """{id_originale: [Para, ...]}"""
        out = {}
        if self.fn_xml is None:
            return out
        for fn in self.fn_xml.findall(W + 'footnote'):
            if fn.get(W + 'type') in ('separator', 'continuationSeparator', 'continuationNotice'):
                continue
            paras = []
            for p in fn.findall(W + 'p'):
                cells, jc, pb = self.paragraph_cells(p)
                paras.append(Para(cells, jc))
            out[fn.get(W + 'id')] = paras
        return out

    def media(self, rid):
        target = self.rels.get(rid)
        if not target:
            return None, None
        path = 'word/' + target if not target.startswith('/') else target[1:]
        path = os.path.normpath(path).replace('\\', '/')
        try:
            return self.z.read(path), os.path.splitext(path)[1].lower()
        except KeyError:
            return None, None


# ---------------------------------------------------------------- correzioni
class Log:
    def __init__(self):
        self.direct = collections.Counter()
        self.rev = collections.Counter()
        self.com = collections.Counter()
        self.examples = collections.defaultdict(list)

    def add(self, kind, rule, example=None):
        getattr(self, kind)[rule] += 1
        if example and len(self.examples[(kind, rule)]) < 4:
            self.examples[(kind, rule)].append(example)


def snippet(s, a, b, ctx=18):
    s = ''.join(' ' if ch in TOKENS else ch for ch in s)
    return '…' + s[max(0, a - ctx):b + ctx].replace('\n', ' ') + '…'


def apply_direct(para, pattern, repl, rule, log, flags=0):
    """Sostituzione applicata subito (correzioni sicure). Lavora sulle celle non cancellate."""
    live = [c for c in para.cells if c.flag != 'del']
    s = ''.join(c.ch for c in live)
    matches = list(re.finditer(pattern, s, flags))
    if not matches:
        return
    for m in reversed(matches):
        new = repl(m) if callable(repl) else m.expand(repl)
        if new == m.group(0):
            continue
        seg = live[m.start():m.end()]
        if any(c.ch in TOKENS for c in seg) and not all(t in new for t in [c.ch for c in seg if c.ch in TOKENS]):
            continue  # non toccare mai rimandi a note o immagini
        log.add('direct', rule, snippet(s, m.start(), m.end()))
        proto = seg[0] if seg else (live[m.start() - 1] if m.start() > 0 else Cell(' '))
        # ricostruisci: celle nuove ereditano il formato della prima cella sostituita
        tokens = {c.ch: c for c in seg if c.ch in TOKENS}
        new_cells = [tokens[ch] if ch in tokens else Cell(ch, dict(proto.props), hl=proto.hl) for ch in new]
        idx_start = para.cells.index(seg[0]) if seg else para.cells.index(live[m.start() - 1]) + 1
        idx_end = para.cells.index(seg[-1]) + 1 if seg else idx_start
        para.cells[idx_start:idx_end] = new_cells
        live = [c for c in para.cells if c.flag != 'del']


def apply_revision(para, pattern, repl, rule, log, flags=0):
    """Sostituzione proposta come revisione di Word (cancellato + inserito)."""
    live = [c for c in para.cells if c.flag != 'del']
    s = ''.join(c.ch for c in live)
    for m in reversed(list(re.finditer(pattern, s, flags))):
        new = repl(m) if callable(repl) else m.expand(repl)
        if new == m.group(0):
            continue
        seg = live[m.start():m.end()]
        if any(c.ch in TOKENS for c in seg) or any(c.flag for c in seg):
            continue
        # riduci al minimo la parte cambiata (prefisso/suffisso comuni)
        old = m.group(0)
        a = 0
        while a < min(len(old), len(new)) and old[a] == new[a]:
            a += 1
        b = 0
        while b < min(len(old), len(new)) - a and old[-1 - b] == new[-1 - b]:
            b += 1
        del_cells = seg[a:len(seg) - b]
        ins_text = new[a:len(new) - b]
        log.add('rev', rule, snippet(s, m.start(), m.end()))
        anchor = seg[a - 1] if a > 0 else None
        proto = del_cells[0] if del_cells else seg[min(a, len(seg) - 1)]
        for c in del_cells:
            c.flag = 'del'
        ins_cells = [Cell(ch, dict(proto.props), flag='ins') for ch in ins_text]
        if del_cells:
            pos = para.cells.index(del_cells[-1]) + 1
        elif anchor is not None:
            pos = para.cells.index(anchor) + 1
        else:
            pos = para.cells.index(seg[0])
        para.cells[pos:pos] = ins_cells
        live = [c for c in para.cells if c.flag != 'del']


def add_comment(para, start, end, text, rule, log):
    """Commento ancorato ai caratteri [start, end) del testo vivo del paragrafo."""
    live = [c for c in para.cells if c.flag != 'del']
    if not live:
        return
    start = max(0, min(start, len(live) - 1))
    end = max(start + 1, min(end, len(live)))
    para.comments.append((live[start], live[end - 1], text))
    log.add('com', rule)


def comment_matches(para, pattern, text_fn, rule, log, flags=0):
    s = para.text()
    for m in re.finditer(pattern, s, flags):
        add_comment(para, m.start(), m.end(), text_fn(m), rule, log)


ELISIONI = (r"(?:l|un|dell|dall|nell|sull|all|coll|pell|quell|quest|bell|sant|"
            r"d|c|s|m|t|v|n|gl|anch|tutt|nient|com|dov|cos|tant|quant|buon|ciascun|nessun|qualcun)")


# ---------------------------------------------------------------- convenzioni
CONVENZIONI = {
    'leggero': {'nome': 'Italiano – interventi leggeri', 'lingua': 'it-IT', 'virgolette': 'rispetta',
                'lineette': 'applica', 'inciso': ' – '},
    'italiano': {'nome': 'Italiano – norme editoriali complete', 'lingua': 'it-IT', 'virgolette': 'caporali',
                 'lineette': 'proponi', 'inciso': ' – '},
    'inglese-us': {'nome': 'Inglese (US)', 'lingua': 'en-US', 'virgolette': 'doppie', 'lineette': 'proponi',
                   'inciso': '—'},
    'inglese-uk': {'nome': 'Inglese (UK)', 'lingua': 'en-GB', 'virgolette': 'singole', 'lineette': 'proponi',
                   'inciso': ' – '},
}
VIRGOLETTE = {  # (apertura, chiusura) di primo livello, poi di secondo livello
    'caporali': (('«', '»'), ('“', '”')),
    'alte': (('“', '”'), ('‘', '’')),
    'doppie': (('“', '”'), ('‘', '’')),
    'singole': (('‘', '’'), ('“', '”')),
}
TITOLI_EN = ['preface', 'foreword', 'introduction', 'prologue', 'epilogue', 'afterword', 'acknowledgments',
             'acknowledgements', 'contents', 'table of contents', 'dedication', 'appendix', 'bibliography',
             'references', 'notes', 'glossary', 'index', 'conclusion', 'about the author', 'author’s note',
             "author's note", 'part one', 'part two', 'part three']


def apply_convention(profile, scelte):
    """unisce al profilo (stili del template) la convenzione scelta nella finestra"""
    key = scelte.get('convenzione') or profile.get('convenzione') or 'italiano'
    conv = dict(CONVENZIONI.get(key, CONVENZIONI['italiano']))
    if scelte.get('virgolette') and scelte['virgolette'] != 'convenzione':
        conv['virgolette'] = scelte['virgolette']
    profile['_convenzione'] = key
    profile['_convenzione_nome'] = conv['nome']
    profile['lingua'] = conv['lingua']
    profile['virgolette'] = conv['virgolette']
    profile['lineette'] = profile.get('lineette', conv['lineette']) if key == 'leggero' else conv['lineette']
    profile['_inciso'] = conv['inciso']
    profile['_tutto_revisioni'] = scelte.get('modifiche') == 'revisioni'
    profile['_ortografia'] = scelte.get('ortografia', 'commenti')
    profile['_immagini'] = scelte.get('immagini', 'estrai') != 'no'
    if conv['lingua'].startswith('en'):
        profile['titoli_noti'] = list(profile.get('titoli_noti', [])) + TITOLI_EN
    return profile


def replace_chars(para, changes, rule, log, direct=False):
    """sostituisce singoli caratteri del testo vivo: changes = [(indice, nuovo_carattere)]"""
    live = [c for c in para.cells if c.flag != 'del']
    s = ''.join(c.ch for c in live)
    for i, new in sorted(changes, reverse=True):
        cell = live[i]
        if cell.ch == new or cell.flag:
            continue
        log.add('direct' if direct else 'rev', rule, snippet(s, i, i + 1))
        if direct:
            cell.ch = new
        else:
            cell.flag = 'del'
            pos = para.cells.index(cell) + 1
            para.cells.insert(pos, Cell(new, dict(cell.props), flag='ins'))


def uniform_quotes(para, mode, log, direct=False):
    """virgolette uniformate allo stile scelto: primo livello e secondo livello (citazione nella citazione)"""
    if mode not in VIRGOLETTE:
        return
    (o1, c1), (o2, c2) = VIRGOLETTE[mode]
    live = [c for c in para.cells if c.flag != 'del']
    s = ''.join(c.ch for c in live)
    stack, changes = [], []
    for i, ch in enumerate(s):
        prev_ch = s[i - 1] if i else ' '
        next_ch = s[i + 1] if i + 1 < len(s) else ' '
        if ch in '«“' or (ch == '‘' and not next_ch.isspace()):
            stack.append(ch)
            want = o1 if len(stack) == 1 else o2
            changes.append((i, want))
        elif ch in '»”' and stack:
            want = c1 if len(stack) == 1 else c2
            stack.pop()
            changes.append((i, want))
        elif ch == '’' and stack and stack[-1] == '‘' and not (prev_ch.isalpha() and next_ch.isalpha()):
            want = c1 if len(stack) == 1 else c2   # chiude una virgoletta singola, non è un apostrofo
            stack.pop()
            changes.append((i, want))
    if stack:
        return  # virgolette sbilanciate: le lascia com'erano (c'è già il commento)
    replace_chars(para, changes, 'virgolette uniformate (%s %s)' % (o1, c1), log, direct)


def clean_typography(para, log, profile):
    # spazi a inizio e fine paragrafo (rientri fatti a mano)
    apply_direct(para, r'^[ \t ]+', '', 'spazi a inizio paragrafo tolti', log)
    apply_direct(para, r'(?<=' + TOK_FNMARK + r')[ \t ]{2,}', ' ', 'spazi dopo il numero della nota', log)
    apply_direct(para, r'[ \t ]+$', '', 'spazi a fine paragrafo tolti', log)
    apply_direct(para, r'[ \t ]+(?=' + TOK_BR + ')', '', 'spazi prima di un a capo tolti', log)
    apply_direct(para, r'(?<=' + TOK_BR + r')[ \t ]+', '', 'spazi dopo un a capo tolti', log)
    # tabulazioni e spazi multipli
    apply_direct(para, r'\t+', ' ', 'tabulazioni sostituite da uno spazio', log)
    apply_direct(para, r' {2,}', ' ', 'spazi doppi ridotti a uno', log)
    # spazi attorno alla punteggiatura
    apply_direct(para, r' +([,;:])(?=[A-Za-zÀ-ÿ])', r'\1 ', 'spazio spostato dopo la punteggiatura («parola ,altra»)', log)
    apply_direct(para, r' +(?=[,;:.!?…)\]»”])', '', 'spazio prima della punteggiatura tolto', log)
    apply_direct(para, r'(?<=[(\[«“]) +', '', 'spazio dopo parentesi o virgolette aperte tolto', log)
    italiano = profile.get('lingua', 'it-IT').startswith('it')
    # con «tutto come revisioni» anche apostrofi, puntini e virgolette diventano revisioni (non gli spazi)
    typo = apply_revision if profile.get('_tutto_revisioni') else apply_direct
    # apostrofi
    typo(para, r"(?<=\w)'(?=\w)", '’', 'apostrofo dritto → tipografico', log)
    typo(para, r"(?<=\w)'(?=\s|$|[,.;:!?])", '’', 'apostrofo dritto → tipografico', log)
    typo(para, r"(?<![\w’])'(?=\d)", '’', "apostrofo dritto → tipografico ('800 → ’800)", log)
    typo(para, r"‘(?=\d{2,3}(?!\d)(?![^’\n]{0,40}’))", '’', "apostrofo rovesciato davanti agli anni (‘69 → ’69)", log)
    # in italiano «'sto», «'na» sono aferesi (apostrofo): la virgoletta di apertura la propongo soltanto
    (apply_revision if italiano else typo)(
        para, r"(?:(?<=^)|(?<=[\s(\[“«" + TOK_BR + r"]))'(?=[A-Za-zÀ-ÿ])", '‘', 'virgoletta singola dritta → ‘', log)
    typo(para, r"(?<=[.,;:!?…])'", '’', 'virgoletta singola dritta → ’', log)
    if italiano:
        apply_direct(para, r"(?i)\b(" + ELISIONI + r")’ (?=[A-Za-zÀ-ÿ])", r"\1’", 'spazio dopo l’apostrofo tolto', log)
    # puntini
    typo(para, r'\.\s?\.\s?\.', '…', 'tre punti → carattere dei puntini (…)', log)
    # virgolette dritte → tipografiche, nella convenzione prevalente dell'autore (o in quella scelta)
    if '"' in para.text():
        o, c = profile.get('_virgolette_aperta', '“'), profile.get('_virgolette_chiusa', '”')
        if profile.get('virgolette') in VIRGOLETTE:
            o, c = VIRGOLETTE[profile['virgolette']][0]
            if o == '‘':
                o, c = '“', '”'   # le dritte doppie diventano doppie; poi l'uniformazione le porta a singole
        typo(para, r'(?:(?<=^)|(?<=[\s(\[' + TOK_BR + r']))"', o, 'virgolette dritte → tipografiche', log)
        typo(para, r'"', c, 'virgolette dritte → tipografiche', log)
    # virgolette uniformate allo stile della convenzione (intervento pesante: sempre come revisione)
    if profile.get('virgolette') in VIRGOLETTE:
        uniform_quotes(para, profile['virgolette'], log)

    # --- lineette: proposte come revisioni, o applicate subito se la convenzione lo prevede
    dash = apply_direct if (profile.get('lineette') == 'applica' and not profile.get('_tutto_revisioni')) \
        else apply_revision
    inciso = profile.get('_inciso', ' – ')
    if inciso == '—':   # inglese americano: lineetta lunga senza spazi
        dash(para, r'(?<=\w) ?(?: - | – | — |—|--) ?(?=\w)', '—', 'inciso → lineetta lunga senza spazi (—)', log)
    else:
        dash(para, r'(?<=\S) - (?=\S)', ' – ', 'trattino tra spazi → lineetta', log)
    # solo coppie di numeri (1858-1860, pp. 326-27), non codici con più trattini (ISBN, date 12-3-1862)
    dash(para, r'(?<![\d\-–])(\d+)-(\d+)(?![\d\-–])', r'\1–\2', 'trattino tra numeri → lineetta (1858–1860)', log)

    # --- revisioni: parola spezzata a mano (non è certo)
    apply_revision(para, r'\b([a-zà-ù]{2,})- ([a-zà-ù]{2,})\b',
                   lambda m: m.group(0) if m.group(2) in ('e', 'o', 'ed', 'od', 'and', 'or') else m.group(1) + m.group(2),
                   'parola spezzata a mano riunita', log)
    # --- ortografia certa: corretta subito (con «tutto come revisioni» resta una revisione da accettare)
    cert = apply_revision if profile.get('_tutto_revisioni') else apply_direct
    if italiano:
        for wrong, right in [('perchè', 'perché'), ('poichè', 'poiché'), ('affinchè', 'affinché'),
                             ('benchè', 'benché'), ('finchè', 'finché'), ('purchè', 'purché'),
                             ('cosicchè', 'cosicché'), ('sicchè', 'sicché'), ('macchè', 'macché'),
                             ('nè', 'né'), ('sè', 'sé'), ('trentatrè', 'trentatré'), ('ventitrè', 'ventitré'),
                             ('diciasette', 'diciassette'), ('diciasettenne', 'diciassettenne'),
                             ('diciasettenni', 'diciassettenni'), ('diciasettesimo', 'diciassettesimo'),
                             ('sopratutto', 'soprattutto'), ('propio', 'proprio'), ('pultroppo', 'purtroppo'),
                             ('qual’è', 'qual è'), ("qual'è", 'qual è')]:
            cert(para, r'\b' + wrong + r'\b', right, 'accento o refuso certo (%s → %s)' % (wrong, right), log)
            cert(para, r'\b' + wrong.capitalize() + r'\b', right.capitalize(),
                 'accento o refuso certo (%s → %s)' % (wrong, right), log)
        cert(para, r'(?i)\b(venti|trenta|quaranta|cinquanta|sessanta|settanta|ottanta|novanta)(?:tre|trè)\b',
             lambda m: m.group(0)[:len(m.group(1))] + ('TRÉ' if m.group(0).isupper() else 'tré'),
             'accento sbagliato (trentatre → trentatré)', log)
        cert(para, r'\bpò\b', 'po’', 'pò → po’', log)
        cert(para, r"(?i)\bqual[’']\s?è\b", lambda m: m.group(0)[:4] + ' è', 'qual’è → qual è', log)
        cert(para, r"\bE[’'](?=\s)", 'È', 'E’ → È', log)
        # accento scritto con l'apostrofo («piu'», «perche'», «citta'»)
        for w, r in [('piu', 'più'), ('cosi', 'così'), ('gia', 'già'), ('puo', 'può'), ('cioe', 'cioè'),
                     ('pero', 'però'), ('giu', 'giù'), ('perche', 'perché'), ('poiche', 'poiché'),
                     ('affinche', 'affinché'), ('benche', 'benché'), ('finche', 'finché'), ('purche', 'purché'),
                     ('citta', 'città'), ('universita', 'università'), ('liberta', 'libertà'),
                     ('qualita', 'qualità'), ('verita', 'verità'), ('societa', 'società'),
                     ('attivita', 'attività'), ('possibilita', 'possibilità'), ('difficolta', 'difficoltà'),
                     ('felicita', 'felicità'), ('comunita', 'comunità'), ('antichita', 'antichità'),
                     ('eta', 'età'), ('caffe', 'caffè')]:
            cert(para, r"(?i)\b" + w + r"[’'](?!\w)",
                 lambda m, r=r: r.upper() if m.group(0)[:-1].isupper() and len(r) > 2 else
                 (r[:1].upper() + r[1:] if m.group(0)[:1].isupper() else r),
                 'accento scritto con l’apostrofo (%s’ → %s)' % (w, r), log)
        # «un’altro» → «un altro» (davanti a un nome maschile l’apostrofo non va)
        cert(para, r"(?i)\b(un)[’'] ?(altro|amico|anno|uomo|esempio|errore|elemento|episodio|inverno|occhio|orologio)\b",
             lambda m: m.group(1) + ' ' + m.group(2), '«un’altro» → «un altro»', log)
        # mese e anno attaccati («novembre1974»)
        cert(para, r'(?i)\b(gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)(?=\d{4}\b)',
             lambda m: m.group(1) + ' ', 'spazio tra mese e anno', log)
    # virgolette di chiusura scritte come aperte («“ambasciate“erano», «“GRANDI“della»): solo se il paragrafo è sbilanciato
    t_ = para.text()
    if t_.count('“') > t_.count('”'):
        apply_direct(para, r'(?<=\w)“(?=[A-Za-zÀ-ÿ])', '” ', 'virgoletta di chiusura rovesciata', log)
        apply_direct(para, r'(?<=\w) ?“(?=[:;,.!?)]|$)', '”', 'virgoletta di chiusura rovesciata', log)


REPEAT_SUSPECT = set('''il lo la i gli le un uno una di a da in con su per tra fra del dello della dei degli delle
al allo alla ai agli alle dal dallo dalla dai dagli dalle nel nello nella nei negli nelle sul sullo sulla sui sugli
sulle e ed o ma che chi cui non se si ci vi ne mi ti è era erano sono sei siamo siete fu furono ho hai ha abbiamo
avete hanno aveva avevano avevo essere avere stato stata stati state come quando dove perché anche più già
the a an of to in on at for and or but is was are were be been has have had that this with from by as'''.split())


def flag_doubts(para, log, kind):
    s = para.text()
    comment_matches(para, r'\b(?!(?i:under|over|covid|sars|euro|serie)\d)[A-Za-zà-ù]*[a-zà-ù]{3,}\d+|\d+[a-zà-ù]{3,}',
                    lambda m: f'Manca uno spazio tra parola e numero («{m.group(0)}»)?', 'parola e numero attaccati', log)
    comment_matches(para, r'(?<!\b[ad])(?<=[a-zà-ù]{2})[.;:,](?=[A-ZÀ-Ù][a-zà-ù])',
                    lambda m: 'Manca lo spazio dopo la punteggiatura?', 'spazio mancante dopo la punteggiatura', log)
    comment_matches(para, r'([,;:])\1|(?<=\d)\.,',
                    lambda m: f'Punteggiatura doppia («{m.group(0)}»)?', 'punteggiatura doppia', log)
    # parola ripetuta: solo parole di servizio e verbi ausiliari («di di», «che che», «era era»).
    # Le ripetizioni espressive («via via», «piano piano», «fresca fresca», «tic tic») sono volute.
    for m in re.finditer(r'\b(\w{1,}) \1\b(?!-)', s, re.I):
        a, b = m.group(0).split(' ', 1)
        if a == 'A' or (a[:1].islower() and b[:1].isupper()):   # «serie A a», «al Al-Nasr»: maiuscola = nome
            continue
        if m.group(1).lower() in REPEAT_SUSPECT and \
                not re.search(r"(\b[cv][’']|\b[cv]i )$", s[:m.start()], re.I):   # «se c’era era», «ci sono sono»
            add_comment(para, m.start(), m.end(), f'Parola ripetuta («{m.group(1)}»)?', 'parola ripetuta', log)
    # evidenziazioni dell'autore → commento (registrate prima della pulizia)
    for rng in getattr(para, 'hl_ranges', []):
        alive = [c for c in rng if c.flag != 'del' and any(c is x for x in para.cells)]
        live = [c for c in para.cells if c.flag != 'del']
        if alive:
            para.comments.append((alive[0], alive[-1], "Nell'originale questo punto era evidenziato dall'autore: "
                                                       "c'era un dubbio da sciogliere?"))
        elif live:
            para.comments.append((live[-1], live[-1], "Nell'originale qui c'era un'evidenziazione su uno spazio "
                                                      "(ora tolto): c'era un dubbio dell'autore?"))
        log.add('com', 'evidenziazione dell’autore')


def record_highlights(para):
    ranges, cur = [], []
    for c in para.cells:
        if c.props.get('hl'):
            cur.append(c)
        elif cur:
            ranges.append(cur)
            cur = []
    if cur:
        ranges.append(cur)
    # evidenziazioni vicine (separate da pochi caratteri) contano come una sola
    merged = []
    for r in ranges:
        if merged and para.cells.index(r[0]) - para.cells.index(merged[-1][-1]) <= 3:
            merged[-1] = merged[-1] + r
        else:
            merged.append(r)
    para.hl_ranges = merged


# ---------------------------------------------------------------- stili
def features(p, body_size):
    chars = [c for c in p.cells if c.ch not in TOKENS and c.flag != 'del' and not c.ch.isspace()]
    n = len(chars) or 1
    sizes = collections.Counter(c.props.get('size') for c in chars)
    return {
        'text': p.plain().strip(),
        'italic': sum(1 for c in chars if c.props.get('i')) / n,
        'bold': sum(1 for c in chars if c.props.get('b')) / n,
        'size': sizes.most_common(1)[0][0] if sizes else body_size,
        'n': len(chars),
    }


OPEN_Q, CLOSE_Q = '“«‘', '”»’'


def pure_quote(t):
    """Il paragrafo è interamente una citazione tra virgolette? 'closed', 'open' (continua) o None."""
    t = t.strip()
    if not t or t[0] not in '“«':
        return None
    o, c = ('“', '”') if t[0] == '“' else ('«', '»')
    depth = 0
    for i, ch in enumerate(t):
        if ch == o:
            depth += 1
        elif ch == c:
            depth -= 1
            if depth == 0:
                rest = re.sub(r'[\s.,;:…\d]', '', t[i + 1:])
                return 'closed' if not rest else None
    return 'open'


SOURCE_RE = re.compile(
    r'^[(\[]?\s*(articolo\s+)?(apparso|apparsa|pubblicat[oa]|uscit[oa]|tratt[oa]|ripres[oa]|edit[oa])\s+'
    r'(su|sul|sulla|sullo|in|nel|nella|da|dal|dalla|il|l’|l\')\b', re.I)


def assign_styles_testo(paras, body_size, profile, log):
    known = [k.lower() for k in profile['titoli_noti']]
    nonempty = [p for p in paras if p.plain().strip() or p.flags & {'img'}]
    for p in nonempty:
        p.f = features(p, body_size) if 'img' not in p.flags else {'text': '', 'italic': 0, 'bold': 0,
                                                                    'size': body_size, 'n': 0}

    def is_title(p, f):
        t = f['text']
        if not t or len(t) > 90 or t.endswith('.') or 'img' in p.flags:
            return False
        lowered = re.sub(r'^\d+[.)]?\s*', '', t).lower()
        if any(lowered == k or lowered.startswith(k + ' ') for k in known) and len(t) < 40:
            return True
        centered = p.jc == 'C' or p.lead >= 10
        if centered and (f['bold'] > 0.5 or f['size'] >= body_size + 3):
            return True
        if f['bold'] > 0.8 and re.match(r'^(\d+|[IVXLC]+)[.)]?\s+\S', t) and len(t) < 70:
            return True
        # «Capitolo 3», «Chapter One», «Parte II»…
        if re.match(r'^(capitolo|chapter|parte|part|libro|book|sezione|section)\s+(\d+|[ivxlcdm]+|[a-zà-ù]+)\b',
                    lowered) and len(t) <= 60:
            return True
        if f['size'] >= body_size + 4 and f['bold'] > 0.5 and len(t) <= 60:
            return True
        return False

    # 1) frontespizio: righe grandi all'inizio, prima del primo salto pagina che le segue
    front = []
    for p in nonempty[:8]:
        if 'img' in p.flags:
            break
        if p.f['size'] > body_size and p.f['n'] < 80:
            front.append(p)
            if p.pagebreak:
                break
        else:
            break
    # senza salto pagina basta che siano righe centrate all'inizio, con almeno una molto grande
    centered_front = (front and all(p.jc == 'C' or p.lead >= 10 for p in front) and
                      max(p.f['size'] for p in front) >= body_size + 6)
    if 2 <= len(front) <= 5 and (any(p.pagebreak for p in front) or centered_front):
        big = max(front, key=lambda p: p.f['size'])
        for p in front:
            p.style = ('titolo_frontespizio' if p is big else
                       'autore_frontespizio' if front.index(p) < front.index(big) else
                       'sottotitolo_frontespizio')
        log.add('com', 'frontespizio riconosciuto')
        # righe brevi che seguono sulla stessa pagina («A cura di…», «Scelta di pezzi…»)
        if not front[-1].pagebreak:
            start = nonempty.index(front[-1]) + 1
            tail = []
            for p in nonempty[start:start + 10]:
                if 'img' in p.flags or p.f['n'] > 250 or p.f['size'] > body_size + 3:
                    tail = []
                    break
                tail.append(p)
                if p.pagebreak:
                    break
            if tail and tail[-1].pagebreak:
                for p in tail:
                    p.style = 'sottotitolo_frontespizio'
    # 2) classificazione riga per riga
    section = None            # titolo di sezione corrente (minuscolo)
    prev = None
    after_img = False
    in_quote = False
    seen_body = False         # finché è False siamo nelle pagine iniziali (dedica, esergo…)

    def heading_like(q):
        """Paragrafo che apre qualcosa: titolo grande/centrato o riga breve tutta in grassetto."""
        if q is None or 'img' in q.flags:
            return False
        fq = q.f
        return bool(fq['text']) and len(fq['text']) <= 120 and not fq['text'].endswith('.') and (
            fq['bold'] > 0.8 or fq['size'] >= body_size + 3 or (q.jc == 'C' and fq['bold'] > 0.5))

    def standalone(q_next):
        """Il paragrafo che segue è staccato (riga vuota, immagine, titolo, fine testo)?"""
        return (q_next is None or 'img' in q_next.flags or q_next.blank_before > 0 or
                heading_like(q_next))
    for idx, p in enumerate(nonempty):
        f = p.f
        t = f['text']
        nxt = nonempty[idx + 1] if idx + 1 < len(nonempty) else None
        if p.style:
            prev = p
            continue
        if 'img' in p.flags:
            p.style = 'segnaposto_immagine'
            after_img = True
            prev = p
            continue
        right = p.jc == 'R' or p.lead >= 20
        # riga di fonte in calce all'articolo: «Apparso su “Il Giornale” del…», «Pubblicato in…»
        if len(t) <= 160 and SOURCE_RE.match(t) and (f['italic'] > 0.3 or standalone(nxt) or right):
            p.style = 'firma_ruolo'
            after_img = False
            log.add('direct', 'riga di fonte («Apparso su…») → %s' % profile['stili']['firma_ruolo'])
            prev = p
            continue
        # testo che sta nello stesso paragrafo di un'immagine, o subito dopo un'immagine e staccato
        # dal resto: è la didascalia anche se non è in corsivo né più piccola
        if f['size'] < body_size + 3 and f['bold'] < 0.8 and len(t) <= 200 and \
                not re.search(r'©|\bISBN\b|diritti riservati|all rights reserved', t, re.I) and (
                'con_img' in p.flags or
                (after_img and len(t) <= 160 and standalone(nxt) and not t.endswith(':'))):
            p.style = 'didascalia'
            after_img = False
            prev = p
            continue
        # pagine iniziali: dedica o esergo spostati a destra o centrati, in corsivo
        if not seen_body and (right or p.jc == 'C') and f['italic'] > 0.5 and not is_title(p, f) and len(t) <= 400 \
                and f['size'] <= body_size + 1:
            p.style = 'dediche'
            prev = p
            continue
        # titolo di articolo: riga breve tutta in grassetto (anche corsivo), allineata a sinistra,
        # seguita dal testo. Senza questa regola il grassetto+corsivo finiva in «Firma in calce».
        nxt2 = nonempty[idx + 2] if idx + 2 < len(nonempty) else None
        follows_text = nxt is not None and 'img' not in nxt.flags and nxt.f['bold'] < 0.5 and \
            nxt.blank_before <= 3 and (len(nxt.f['text']) > 150 or (
                nxt2 is not None and 'img' not in nxt2.flags and len(nxt2.f['text']) > 150 and
                nxt2.blank_before <= 1))
        after_end = prev is None or prev.style in ('firma', 'firma_ruolo', 'didascalia', 'segnaposto_immagine',
                                                   'titolo', 'titolo_parte')
        strong = f['bold'] > 0.8 or (f['italic'] > 0.8 and p.blank_before >= 3 and after_end)
        if (strong and not right and p.jc != 'C' and len(t) <= 120 and
                not t.endswith(('.', ':', ',')) and follows_text):
            p.style = 'titolo'
            section = t.lower()
            after_img = False
            in_quote = False
            seen_body = True
            prev = p
            continue
        # nome in fondo a destra senza corsivo (firma della prefazione) prima di un salto pagina
        if right and len(t) <= 60 and not t.endswith(('.', ':')) and f['bold'] < 0.5 and f['italic'] < 0.3 \
                and not (prev is not None and prev.style in ('firma', 'firma_ruolo')) and \
                (p.pagebreak or nxt is None or heading_like(nxt)) and \
                re.match(r"^[A-ZÀ-Ý][\w’'.-]*(\s+[A-ZÀ-Ýa-zà-ÿ][\w’'.-]*){0,4}$", t):
            p.style = 'firma'
            prev = p
            continue
        if (p.jc == 'R' or p.lead >= 20) and f['italic'] > 0.8 and f['bold'] > 0.5 and len(t) <= 90:
            p.style = 'firma_ruolo' if prev is not None and prev.style == 'firma' and p.blank_before <= 3 else 'firma'
            prev = p
            continue
        if is_title(p, f):
            p.style = 'titolo'
            section = re.sub(r'^\d+[.)]?\s*', '', t).lower()
            after_img = False
            in_quote = False
            seen_body = True
            prev = p
            continue
        small = f['size'] <= body_size - 1.5
        italic = f['italic'] > 0.8
        short = len(t) <= 160
        next_is_block = (nxt is not None and 'img' not in nxt.flags and nxt.f['italic'] > 0.8 and
                         nxt.f['size'] <= body_size - 1.5 and nxt.f['size'] > 10.5 and nxt.blank_before == 0)
        centered_ish = p.jc == 'C' or p.lead >= 6
        if italic and (f['size'] <= 10.5 and len(t) <= 400 or short and (p.jc == 'C' and small or
                                 after_img and (centered_ish or not next_is_block))):
            p.style = 'didascalia'
            after_img = False
            prev = p
            continue
        after_img = False
        if section and re.match(r'(bibliograf|fonti|sitografia|opere citate)', section):
            p.style = 'bibliografia'
            prev = p
            continue
        if section and re.match(r'(ringraziament|dedic)', section) and prev is not None and \
                prev.style in ('titolo', 'dediche'):
            p.style = 'dediche'
            prev = p
            continue
        if (right or (f['bold'] > 0.8 and italic)) and len(t) <= 90 and (f['bold'] > 0.5 or italic):
            if prev is not None and prev.style == 'firma' and p.blank_before <= 3:
                p.style = 'firma_ruolo'
            elif prev is not None and prev.style == 'firma_ruolo' and not f['bold'] > 0.5 and p.blank_before == 0:
                p.style = 'firma_ruolo'
            else:
                p.style = 'firma'
            prev = p
            continue
        if italic and small:
            p.style = 'trascrizione'
            prev = p
            continue
        q = pure_quote(t)
        if in_quote:
            p.style = 'citazione'
            if '”' in t or '»' in t:
                in_quote = False
            prev = p
            continue
        if q == 'closed':
            p.style = 'citazione'
            prev = p
            continue
        if q == 'open' and (italic or f['italic'] > 0.5):
            p.style = 'citazione'
            in_quote = True
            prev = p
            continue
        if q == 'open' and prev is not None and prev.style == 'citazione':
            p.style = 'citazione'
            prev = p
            continue
        # corpo
        seen_body = True
        if prev is None or prev.style not in ('corpo', 'corpo_primo') or p.blank_before > 0:
            p.style = 'corpo_primo'
            if prev is not None and prev.style in ('corpo', 'corpo_primo') and p.blank_before > 0:
                p.comments.append((p.cells[0], p.cells[-1],
                                   "Nell'originale prima di questo paragrafo c'è una riga vuota: è uno stacco "
                                   "voluto? Ora è impostato come primo paragrafo senza rientro."))
                log.add('com', 'riga vuota tra paragrafi (stacco?)')
        else:
            p.style = 'corpo'
        # formattazione particolare che nessuna regola ha riconosciuto: segnala invece di tacere
        odd = []
        if f['italic'] > 0.8 and not t.startswith(('“', '«')):
            odd.append('tutto in corsivo')
        if f['bold'] > 0.8:
            odd.append('tutto in grassetto')
        if p.jc in ('C', 'R') or (p.lead >= 6 and len(t) <= 90):
            odd.append('centrato o spostato a destra')
        if abs(f['size'] - body_size) >= 1.5:
            odd.append('corpo del carattere diverso (%g pt invece di %g)' % (f['size'], body_size))
        if odd:
            p.comments.append((p.cells[0], p.cells[-1], 'Paragrafo non riconosciuto (%s): l’ho messo in «%s», '
                               'controlla se serve un altro stile.' % (', '.join(odd), profile['stili'][p.style])))
            log.add('com', 'paragrafo non riconosciuto, messo nel corpo')
        prev = p
    # due livelli di titolo (es. sezioni grandi e centrate che raccolgono articoli con titolo
    # piccolo): i grandi vanno in «Titoli parte», così la gerarchia non si perde
    titles = [p for p in nonempty if p.style == 'titolo']
    big_t = [p for p in titles if p.f['size'] >= body_size + 6]
    small_t = [p for p in titles if p.f['size'] <= body_size + 1]
    if len(big_t) >= 2 and len(small_t) >= 2 * len(big_t) and 'titolo_parte' in profile['stili']:
        for p in big_t:
            p.style = 'titolo_parte'
        log.add('com', 'due livelli di titolo')
    return nonempty


# ---------------------------------------------------------------- modalità dizionario
# Per i libri fatti di voci in ordine alfabetico («ABATE GIOVANNI, centrocampista, nato a…» + righe di dati).
# Si attiva con  "struttura": "dizionario"  nel profilo. Il testo che precede la prima lettera (dedica,
# prefazione, storia…) passa dalle regole normali; da lì in poi ogni paragrafo è una lettera, una voce
# o una riga di dati: niente indovinare, niente commenti sulle righe vuote.
RE_LETTERA = re.compile(r'^[A-ZÀ-Ý]$')
RE_DATI = re.compile(r"^(Bilancio|In campionato|In Nazionale|Albo d[’']oro)\b", re.I)
RE_NASCITA = re.compile(r'nato\s+(?:a|ad|in)\s+([^,.]+?)\s*(?:,[^.]*?)?\s*il\s+(\d{1,2}\s+[a-zì]+\s+\d{4})', re.I)


def diz_testa(t):
    """la parte prima della prima virgola, se somiglia a un nome di voce (quasi tutto maiuscolo)"""
    if ',' not in t:
        return None
    head = t.split(',')[0].strip()
    letters = [ch for ch in head if ch.isalpha()]
    if len(letters) < 3 or len(head) > 70 or not head[0].isupper():
        return None
    upper = sum(1 for ch in letters if ch.isupper())
    return head if upper / len(letters) >= 0.75 else None


def diz_chiave(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper()
    return re.sub(r'[^A-Z ]', '', s).strip()


def assign_styles_dizionario(paras, body_size, profile, log):
    nonempty = [p for p in paras if p.plain().strip() or 'img' in p.flags]
    start = None
    for i, p in enumerate(nonempty[:-1]):
        if RE_LETTERA.match(p.plain().strip()) and diz_testa(nonempty[i + 1].plain().strip()):
            start = i
            break
    if start is None:      # nessuna struttura a voci: trattato come un testo normale
        return assign_styles_testo(paras, body_size, profile, log)
    # dediche e ringraziamenti: tutto ciò che precede la prima intestazione (Prefazione, Introduzione…)
    known = [k.lower() for k in profile.get('titoli_noti', [])]
    for p in nonempty[:start]:
        t = re.sub(r'^\d+[.)]?\s*', '', p.plain().strip()).lower()
        if any(t == k or t.startswith(k + ' ') for k in known):
            break
        p.style = 'dediche'
    # le parti introduttive hanno spesso un corpo diverso da quello delle voci (12 pt invece di 14): come
    # corpo del testo prendo la misura più usata nei paragrafi lunghi, così non ogni paragrafo è «non riconosciuto»
    dim = collections.Counter()
    for p in nonempty[:start]:
        if len(p.plain().strip()) > 150:
            dim[features(p, body_size)['size']] += len(p.plain())
    head_body = dim.most_common(1)[0][0] if dim else body_size
    head = assign_styles_testo(nonempty[:start], body_size, profile, log)
    # il corpo dell'introduzione è quello più usato nei suoi paragrafi lunghi: non è un'anomalia (la misura serve
    # solo a riconoscere gli stili, quindi tolgo soltanto la segnalazione)
    for p in head:
        if not p.comments or head_body == body_size or features(p, body_size)['size'] != head_body:
            continue
        nuovi = []
        for c in p.comments:
            t = c[2]
            if t.startswith('Paragrafo non riconosciuto'):
                t2 = re.sub(r', corpo del carattere diverso \([^)]*\)', '', t)
                if re.match(r'Paragrafo non riconosciuto \(corpo del carattere diverso \([^)]*\)\)', t2):
                    continue
                t2 = t2.replace('(corpo del carattere diverso', '(corpo del carattere diverso')
                c = (c[0], c[1], t2)
            nuovi.append(c)
        if len(nuovi) != len(p.comments):
            log.add('com', 'corpo diverso nell’introduzione: non segnalato')
        p.comments = nuovi
    stili_d = profile.get('stili', {})
    # parti introduttive: «Firmano per…» → firma; sottotitolo di sezione → occhiello; «Nome Cognome:» → nome testimone
    for i, p in enumerate(head):
        if p.style not in ('corpo', 'corpo_primo', 'titolo') or 'img' in p.flags:
            continue
        stile_prima = p.style
        t = p.plain().strip()
        parole = t.split()
        prec = head[i - 1] if i > 0 else None
        seg = head[i + 1] if i + 1 < len(head) else None
        if 'firma' in stili_d and re.match(r'^firm(ano|a)\s+per\b', t.lower()):
            p.style = 'firma'
            p.comments = [c for c in p.comments if not c[2].startswith('Paragrafo non riconosciuto')]
            log.add('direct', 'riga «Firmano per…» → %s' % stili_d['firma'])
            continue
        if p.style == 'titolo':
            continue
        if ('occhiello' in stili_d and prec is not None and prec.style == 'titolo' and 1 <= len(parole) <= 6
                and t[-1] not in '.:;?!…' and seg is not None and len(seg.plain().strip()) > 60):
            p.style = 'occhiello'
            p.comments = [c for c in p.comments if not c[2].startswith('Paragrafo non riconosciuto')]
            log.add('direct', 'sottotitolo di sezione → %s' % stili_d['occhiello'])
            continue
        if ('nome_testimone' in stili_d and t.endswith(':') and 2 <= len(parole) <= 4 and not re.search(r'\d', t)
                and all(w[:1].isupper() or w.lower() in ('de', 'di', 'del', 'della', 'da', 'dal', 'van', 'von', 'la', 'lo')
                        for w in parole)
                and seg is not None and seg.style in ('corpo', 'corpo_primo') and len(seg.plain().strip()) > 40):
            p.style = 'nome_testimone'
            p.comments = [c for c in p.comments if not c[2].startswith('Paragrafo non riconosciuto')]
            log.add('direct', 'nome di chi testimonia («Nome Cognome:») → %s' % stili_d['nome_testimone'])
    tail = nonempty[start:]
    info = {'voci': [], 'fuori_schema': [], 'senza_dati': [], 'dati_orfani': [], 'nome_non_grassetto': [],
            'grassetto_nel_testo': 0, 'lettere': collections.OrderedDict(), 'fuori_ordine': [],
            'lettera_sbagliata': [], 'senza_punto': [], 'nomi_dichiarati': None}
    m = re.search(r'\b(\d{3,4})\s+nomi\b', ' '.join(p.plain() for p in head))
    if m:
        info['nomi_dichiarati'] = int(m.group(1))
    letter, prev, prev_key = None, None, None
    for p in tail:
        p.f = features(p, body_size)
        t = p.plain().strip()
        if RE_LETTERA.match(t):
            if prev == 'voce':
                info['senza_dati'].append(info['voci'][-1]['nome'])
            p.style, letter, prev, prev_key = 'lettera', t, 'lettera', None
            info['lettere'][letter] = 0
            continue
        if RE_DATI.match(t):
            p.style = 'voce_dati'
            if prev in (None, 'lettera'):
                info['dati_orfani'].append(t[:50])
            prev = 'dati'
            continue
        nome = diz_testa(t)
        if nome:
            p.style = 'voce'
            live = [c for c in p.cells if c.ch not in TOKENS and c.flag != 'del']
            # le celle del nome: dall'inizio fino alla prima virgola compresa
            upto = next((c for c in live if c.ch == ','), None)
            name_cells = []
            for c in p.cells:
                if c.ch in TOKENS or c.flag == 'del':
                    continue
                name_cells.append(c)
                if c is upto:
                    break
            if not any(c.props.get('b') for c in name_cells if c.ch.strip()):
                info['nome_non_grassetto'].append(nome)
            for c in name_cells:
                c.props = dict(c.props)
                c.props['nome'] = True
                c.props.pop('b', None)
            if any(c.props.get('b') for c in live if c.ch.strip() and not c.props.get('nome')):
                info['grassetto_nel_testo'] += 1
            if prev == 'voce':
                info['senza_dati'].append(info['voci'][-1]['nome'])
            if letter and diz_chiave(nome)[:1] != letter:
                info['lettera_sbagliata'].append((letter, nome))
            key = diz_chiave(nome)
            if prev_key and key.split()[0] != prev_key.split()[0] and key < prev_key:
                info['fuori_ordine'].append((info['voci'][-1]['nome'], nome))
            prev_key = key
            if t[-1] not in '.!?…”»)':
                info['senza_punto'].append(nome)
            nm = RE_NASCITA.search(t)
            info['voci'].append({'nome': nome, 'nascita': (diz_chiave(nm.group(1)), nm.group(2).lower()) if nm else None})
            if letter:
                info['lettere'][letter] += 1
            prev = 'voce'
            continue
        # né lettera, né voce, né riga di dati
        p.style = 'corpo_primo'
        info['fuori_schema'].append(t[:70])
        prev = 'altro'
    if prev_key is not None and prev == 'voce':
        info['senza_dati'].append(info['voci'][-1]['nome'])
    # le voci che finiscono con la riga dati mancante: controllo anche tra due voci consecutive già fatto sopra
    seen, doppioni = {}, []
    for v in info['voci']:
        for k in (diz_chiave(v['nome']), v['nascita']):
            if k is None:
                continue
            if k in seen and seen[k] != v['nome']:
                doppioni.append((seen[k], v['nome']))
            seen.setdefault(k, v['nome'])
    nomi_uguali = [n for n, c in collections.Counter(diz_chiave(v['nome']) for v in info['voci']).items() if c > 1]
    info['doppioni'] = doppioni
    info['nomi_uguali'] = nomi_uguali
    # prima di ogni lettera un segnaposto per la foto a piena pagina: nel template ha «Inizia: nella prossima
    # pagina pari» e la lettera «nella prossima pagina dispari», così la foto cade sempre a sinistra e la
    # lettera a destra. Non è testo del libro: non entra nel conteggio parole né nei controlli.
    if 'foto_lettera' in profile.get('stili', {}):
        nt = []
        for p in tail:
            if p.style == 'lettera':
                ph = Para([Cell(ch, {}) for ch in '[FOTO %s]' % p.plain().strip()], src=p.src)
                ph.flags.add('img')
                ph.style = 'foto_lettera'
                nt.append(ph)
            nt.append(p)
        tail = nt
    profile['_diz'] = info
    log.add('com', 'modalità dizionario: %d voci in %d lettere' % (len(info['voci']), len(info['lettere'])))
    return head + tail


def assign_styles(paras, body_size, profile, log):
    if profile.get('struttura') == 'dizionario':
        return assign_styles_dizionario(paras, body_size, profile, log)
    return assign_styles_testo(paras, body_size, profile, log)


def merge_lines(paras, log):
    """Didascalie e titoli spezzati su più righe → un solo paragrafo con a capo."""
    out = []
    for p in paras:
        if out and p.blank_before == 0:
            q = out[-1]
            if p.style == q.style == 'didascalia':
                q.cells += [Cell(TOK_BR, {})] + p.cells
                q.comments += p.comments
                log.add('direct', 'didascalia su più righe unita in un paragrafo')
                continue
            if p.style == q.style == 'sottotitolo_frontespizio':   # «A cura di X, / Y / Z»
                q.cells += [Cell(TOK_BR, {})] + p.cells
                q.comments += p.comments
                continue
            if p.style == q.style == 'titolo' and p.f['text'][:1].islower():
                q.cells += [Cell(TOK_BR, {})] + p.cells
                q.comments += p.comments
                log.add('direct', 'titolo su più righe unito in un paragrafo')
                continue
        out.append(p)
    return out




# ---------------------------------------------------------------- scrittura
def xml_text(s):
    return escape(s, {'"': '&quot;'})


class Writer:
    def __init__(self, profile):
        self.profile = profile
        self.styles = profile['stili']
        self.no_italic = set(profile['stili_che_sono_gia_corsivi'])
        self.no_bold = set(profile['stili_senza_grassetto'])
        self.rev_id = 1
        self.comments = []        # (id, testo)
        self.author = profile.get('autore_revisioni', 'Pulisci')
        self.date = datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ')
        self.used_styles = collections.Counter()
        self.used_char = False
        self.used_sc = False
        self.used_nome = False

    def style_id(self, key):
        # un solo stile per nome: chiavi diverse con lo stesso nome (es. segnaposto e primo paragrafo) coincidono
        name = self.styles[key]
        return 'P_' + re.sub(r'[^A-Za-z0-9]', '', name)[:40] + '_%04x' % (sum(map(ord, name)) % 65536)

    def rpr(self, props, key):
        parts = []
        if props.get('nome') and 'nome_voce' in self.styles:
            parts.append('<w:rStyle w:val="C_nomevoce"/>')
            self.used_nome = True
        elif props.get('i') and key not in self.no_italic:
            parts.append('<w:rStyle w:val="C_corsivo"/>')
            self.used_char = True
        if props.get('b') and key not in self.no_bold:
            parts.append('<w:b/>')
        if props.get('sc'):
            if 'maiuscoletto' in self.styles and not any('rStyle' in x for x in parts):
                parts.insert(0, '<w:rStyle w:val="C_maiuscoletto"/>')
                self.used_sc = True
            else:
                parts.append('<w:smallCaps/>')
        if props.get('va'):
            parts.append('<w:vertAlign w:val="%s"/>' % props['va'])
        return '<w:rPr>%s</w:rPr>' % ''.join(parts) if parts else ''

    def runs(self, para, key):
        starts = collections.defaultdict(list)
        ends = collections.defaultdict(list)
        for (a, b, text) in para.comments:
            cid = len(self.comments)
            self.comments.append((cid, text))
            starts[id(a)].append(cid)
            ends[id(b)].append(cid)
        out = []
        buf, buf_key = [], None

        def flush():
            nonlocal buf, buf_key
            if not buf:
                return
            flag, rpr = buf_key
            text = ''.join(buf)
            if flag == 'del':
                out.append('<w:del w:id="%d" w:author="%s" w:date="%s"><w:r>%s<w:delText xml:space="preserve">%s'
                           '</w:delText></w:r></w:del>' % (self.rev_id, xml_text(self.author), self.date, rpr,
                                                          xml_text(text)))
                self.rev_id += 1
            elif flag == 'ins':
                out.append('<w:ins w:id="%d" w:author="%s" w:date="%s"><w:r>%s<w:t xml:space="preserve">%s'
                           '</w:t></w:r></w:ins>' % (self.rev_id, xml_text(self.author), self.date, rpr,
                                                     xml_text(text)))
                self.rev_id += 1
            else:
                out.append('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, xml_text(text)))
            buf, buf_key = [], None

        for c in para.cells:
            for cid in starts.get(id(c), []):
                flush()
                out.append('<w:commentRangeStart w:id="%d"/>' % cid)
            if c.ch == TOK_FN:
                flush()
                out.append('<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'
                           '<w:footnoteReference w:id="%s"/></w:r>' % c.data)
            elif c.ch == TOK_FNMARK:
                flush()
                out.append('<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteRef/></w:r>')
            elif c.ch == TOK_BR:
                flush()
                out.append('<w:r><w:br/></w:r>')
            elif c.ch == TOK_IMG:
                pass
            else:
                k = (c.flag, self.rpr(c.props, key))
                if buf_key is not None and k != buf_key:
                    flush()
                buf_key = k
                buf.append(c.ch)
            for cid in ends.get(id(c), []):
                flush()
                out.append('<w:commentRangeEnd w:id="%d"/><w:r><w:commentReference w:id="%d"/></w:r>' % (cid, cid))
        flush()
        return ''.join(out)

    def paragraph(self, para, key):
        self.used_styles[key] += 1
        return '<w:p><w:pPr><w:pStyle w:val="%s"/></w:pPr>%s</w:p>' % (self.style_id(key), self.runs(para, key))

    def styles_xml(self, keys):
        lang = self.profile.get('lingua', 'it-IT')
        s = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<w:styles xmlns:w="%s"><w:docDefaults><w:rPrDefault><w:rPr>'
             '<w:rFonts w:ascii="Georgia" w:hAnsi="Georgia" w:cs="Georgia"/><w:sz w:val="22"/>'
             '<w:lang w:val="%s"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>'
             '<w:spacing w:after="0" w:line="300" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
             % (WNS, lang)]
        looks = {
            'titolo': '<w:pPr><w:spacing w:before="360" w:after="240"/><w:jc w:val="center"/></w:pPr><w:rPr><w:sz w:val="32"/></w:rPr>',
            'titolo_parte': '<w:pPr><w:pageBreakBefore/><w:spacing w:before="1200" w:after="480"/><w:jc w:val="center"/></w:pPr><w:rPr><w:sz w:val="44"/></w:rPr>',
            'corpo': '<w:pPr><w:ind w:firstLine="340"/><w:jc w:val="both"/></w:pPr>',
            'corpo_primo': '<w:pPr><w:jc w:val="both"/></w:pPr>',
            'citazione': '<w:pPr><w:spacing w:before="120" w:after="120"/><w:ind w:left="567" w:right="567"/></w:pPr><w:rPr><w:sz w:val="20"/></w:rPr>',
            'trascrizione': '<w:pPr><w:ind w:left="567"/></w:pPr><w:rPr><w:i/><w:sz w:val="20"/></w:rPr>',
            'didascalia': '<w:pPr><w:spacing w:after="240"/><w:jc w:val="center"/></w:pPr><w:rPr><w:i/><w:sz w:val="18"/></w:rPr>',
            'dediche': '<w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:i/></w:rPr>',
            'firma': '<w:pPr><w:spacing w:before="240"/><w:jc w:val="right"/></w:pPr><w:rPr><w:i/></w:rPr>',
            'firma_ruolo': '<w:pPr><w:jc w:val="right"/></w:pPr><w:rPr><w:i/><w:sz w:val="20"/></w:rPr>',
            'bibliografia': '<w:pPr><w:ind w:left="340" w:hanging="340"/></w:pPr><w:rPr><w:sz w:val="20"/></w:rPr>',
            'note': '<w:rPr><w:sz w:val="18"/></w:rPr>',
            'autore_frontespizio': '<w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:caps/></w:rPr>',
            'titolo_frontespizio': '<w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:sz w:val="44"/></w:rPr>',
            'sottotitolo_frontespizio': '<w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:i/><w:sz w:val="28"/></w:rPr>',
            'segnaposto_immagine': '<w:rPr><w:color w:val="C00000"/></w:rPr>',
            'lettera': '<w:pPr><w:keepNext/><w:spacing w:before="480" w:after="240"/><w:jc w:val="center"/></w:pPr><w:rPr><w:b/><w:sz w:val="48"/></w:rPr>',
            'voce': '<w:pPr><w:spacing w:before="60"/><w:jc w:val="both"/></w:pPr>',
            'voce_dati': '<w:pPr><w:jc w:val="both"/></w:pPr><w:rPr><w:i/></w:rPr>',
            'foto_lettera': '<w:pPr><w:pageBreakBefore/></w:pPr><w:rPr><w:color w:val="C00000"/></w:rPr>',
            'occhiello': '<w:pPr><w:keepNext/><w:spacing w:after="120"/></w:pPr><w:rPr><w:i/></w:rPr>',
            'nome_testimone': '<w:pPr><w:keepNext/><w:spacing w:before="120"/></w:pPr><w:rPr><w:b/></w:rPr>',
        }
        written = set()
        for key in keys:
            name = self.styles[key]
            sid = self.style_id(key)
            if sid in written:
                continue
            written.add(sid)
            s.append('<w:style w:type="paragraph" w:customStyle="1" w:styleId="%s"><w:name w:val="%s"/>'
                     '<w:qFormat/>%s</w:style>' % (sid, xml_text(name), looks.get(key, '')))
        s.append('<w:style w:type="character" w:customStyle="1" w:styleId="C_corsivo"><w:name w:val="%s"/>'
                 '<w:qFormat/><w:rPr><w:i/></w:rPr></w:style>' % xml_text(self.styles['corsivo']))
        if 'maiuscoletto' in self.styles:
            s.append('<w:style w:type="character" w:customStyle="1" w:styleId="C_maiuscoletto"><w:name w:val="%s"/>'
                     '<w:qFormat/><w:rPr><w:smallCaps/></w:rPr></w:style>' % xml_text(self.styles['maiuscoletto']))
        if 'nome_voce' in self.styles:
            s.append('<w:style w:type="character" w:customStyle="1" w:styleId="C_nomevoce"><w:name w:val="%s"/>'
                     '<w:qFormat/><w:rPr><w:b/></w:rPr></w:style>' % xml_text(self.styles['nome_voce']))
        s.append('</w:styles>')
        return ''.join(s)

    def comments_xml(self):
        s = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:comments xmlns:w="%s">' % WNS]
        for cid, text in self.comments:
            s.append('<w:comment w:id="%d" w:author="%s" w:date="%s" w:initials="P"><w:p><w:r>'
                     '<w:t xml:space="preserve">%s</w:t></w:r></w:p></w:comment>'
                     % (cid, xml_text(self.author), self.date, xml_text(text)))
        s.append('</w:comments>')
        return ''.join(s)


def write_docx(path, body_xml, footnotes_xml, writer, style_keys):
    has_comments = bool(writer.comments)
    ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>',
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>',
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>',
          '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>',
          '<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/>']
    if has_comments:
        ct.append('<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/>')
    ct.append('</Types>')
    rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="%s">' % PKG_REL,
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>',
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/>']
    if has_comments:
        rels.append('<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="comments.xml"/>')
    rels.append('</Relationships>')
    settings = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:settings xmlns:w="%s">'
                '<w:footnotePr><w:footnote w:id="-1"/><w:footnote w:id="0"/></w:footnotePr></w:settings>' % WNS)
    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s" xmlns:r="%s">'
           '<w:body>%s<w:sectPr><w:footnotePr><w:numRestart w:val="continuous"/></w:footnotePr>'
           '<w:pgSz w:w="7937" w:h="11906"/><w:pgMar w:top="1134" w:right="1021" w:bottom="1134" w:left="1021" '
           'w:header="0" w:footer="0" w:gutter="0"/></w:sectPr></w:body></w:document>' % (WNS, RNS, body_xml))
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ''.join(ct))
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="%s"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
                   'officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
                   % PKG_REL)
        z.writestr('word/_rels/document.xml.rels', ''.join(rels))
        z.writestr('word/document.xml', doc)
        z.writestr('word/styles.xml', writer.styles_xml(style_keys))
        z.writestr('word/settings.xml', settings)
        z.writestr('word/footnotes.xml', footnotes_xml)
        if has_comments:
            z.writestr('word/comments.xml', writer.comments_xml())


# ---------------------------------------------------------------- principale
def convert_if_needed(src, workdir):
    ext = os.path.splitext(src)[1].lower()
    if ext == '.docx':
        dst = os.path.join(workdir, 'originale.docx')
        shutil.copy(src, dst)
        return dst, None
    office = shutil.which('soffice') or shutil.which('libreoffice') or \
        '/Applications/LibreOffice.app/Contents/MacOS/soffice'
    if not os.path.exists(office) and not shutil.which(office):
        sys.exit('Questo è un file %s. Aprilo in Word, salvalo come .docx (Salva con nome) e trascina '
                 'il .docx su Pulisci. In alternativa installa LibreOffice: da quel momento la conversione '
                 'la fa Pulisci da solo.' % ext)
    tmp = os.path.join(workdir, 'conv')
    os.makedirs(tmp, exist_ok=True)
    subprocess.run([office, '--headless', '--convert-to', 'docx', '--outdir', tmp, src],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
    out = os.path.join(tmp, os.path.splitext(os.path.basename(src))[0] + '.docx')
    return out, ext


def spaced(p):
    return ''.join(' ' if c.ch in TOKENS else c.ch for c in p.cells if c.flag != 'del')


def word_count(texts):
    return sum(len(re.findall(r'[A-Za-zÀ-ÿ0-9]+', t)) for t in texts)


def main(src, profile_path, outdir, scelte=None):
    avanzamento.passo(0, 4, 'Lettura del manoscritto')
    profile = apply_convention(json.load(open(profile_path, encoding='utf-8')), scelte or {})
    # secondo livello di titolo (sezioni che raccolgono capitoli/articoli): se il profilo non lo
    # prevede si chiama «Titoli parte» e si comporta come «Titoli»
    if 'titolo_parte' not in profile['stili']:
        profile['stili']['titolo_parte'] = profile['stili']['titolo'] + ' parte'
        profile['_titolo_parte_nuovo'] = True
    for k in ('stili_che_sono_gia_corsivi', 'stili_senza_grassetto'):
        if 'titolo' in profile.get(k, []) and 'titolo_parte' not in profile[k]:
            profile[k].append('titolo_parte')
    global DIZIONARIO
    DIZIONARIO = profile.get('struttura') == 'dizionario'
    os.makedirs(outdir, exist_ok=True)
    work = tempfile.mkdtemp(prefix='pulisci_')
    if src.lower().endswith('.pdf'):
        import da_pdf   # manoscritto in PDF: letto direttamente (testo, corsivi, note, immagini)
        rd = da_pdf.PdfManuscript(src, sys.modules[__name__])
        converted_from = '.pdf'
    else:
        docx_path, converted_from = convert_if_needed(src, work)
        rd = Reader(docx_path)
    log = Log()
    paras, tables = rd.body_paragraphs()
    notes = rd.footnote_paragraphs()
    words_before = word_count([spaced(p) for p in paras] + [spaced(q) for ps in notes.values() for q in ps])
    pagebreaks = sum(1 for p in paras if p.pagebreak)

    # corpo del testo: dimensione prevalente
    sizes = collections.Counter()
    for p in paras:
        for c in p.cells:
            if c.ch.isalpha():
                sizes[c.props.get('size')] += 1
    body_size = sizes.most_common(1)[0][0] if sizes else 12.0

    # virgolette prevalenti dell'autore
    alltext = ''.join(p.plain() for p in paras)
    if alltext.count('«') > alltext.count('“'):
        profile['_virgolette_aperta'], profile['_virgolette_chiusa'] = '«', '»'

    # immagini: segnaposto e file
    img_dir = os.path.join(outdir, 'immagini')
    images = []
    expanded = []
    for p in paras:
        img_cells = [c for c in p.cells if c.ch == TOK_IMG]
        if not img_cells:
            expanded.append(p)
            continue
        p.cells = [c for c in p.cells if c.ch != TOK_IMG]
        has_text = bool(p.plain().strip())
        if has_text:
            p.flags.add('con_img')
            expanded.append(p)
        for c in img_cells:
            n = len(images) + 1
            data, ext = rd.media(c.data)
            fname = 'IMG_%02d%s' % (n, ext or '')
            if data:
                os.makedirs(img_dir, exist_ok=True)
                open(os.path.join(img_dir, fname), 'wb').write(data)
            ph = Para([Cell(ch, {}) for ch in '[IMG %02d]' % n], src=p.src)
            ph.flags.add('img')
            ph.pagebreak = p.pagebreak if not has_text else False
            images.append({'n': n, 'file': fname if data else '(non trovata)', 'src': p.src})
            expanded.append(ph)
    paras = expanded

    # righe vuote e rientri a spazi
    content = []
    blank = 0
    for p in paras:
        if not p.plain().strip() and 'img' not in p.flags:
            blank += 1
            if p.pagebreak and content:
                content[-1].pagebreak = True
            continue
        m = re.match(r'^[ \t ]*', p.plain())
        p.lead = max(len(m.group(0).replace('\t', '    ')), getattr(p, 'rientro', 0))
        p.blank_before = blank
        blank = 0
        content.append(p)
    empties = len(paras) - len(content)

    # pulizia tipografica
    avanzamento.passo(1, 4, 'Pulizia della tipografia')
    for p in content:
        record_highlights(p)
    for ps in notes.values():
        for q in ps:
            record_highlights(q)
    for p in content:
        clean_typography(p, log, profile)
        flag_doubts(p, log, 'body')
    note_order = []
    for p in content:
        for c in p.cells:
            if c.ch == TOK_FN:
                note_order.append(c.data)
    for nid in note_order:
        for q in notes.get(nid, []):
            clean_typography(q, log, profile)
            flag_doubts(q, log, 'note')

    # paragrafi spezzati a metà frase: riuniti
    joined = []
    for p in content:
        t = p.plain()
        if joined and p.blank_before == 0 and re.match(r'^[a-zà-ù]', t) and 'img' not in p.flags:
            q = joined[-1]
            qt = q.plain().rstrip()
            fq, fp = features(q, body_size), features(p, body_size)
            if qt and 'img' not in q.flags and qt[-1] not in '.!?…:;”»)]' and fq['size'] == fp['size'] \
                    and fp['size'] <= body_size and not (q.jc == 'C' and fq['bold'] > 0.5):
                q.cells += [Cell(' ', dict(q.cells[-1].props))] + p.cells
                q.comments += p.comments
                if features(p, body_size)['italic'] < 0.8:
                    q.comments.append((p.cells[0], p.cells[min(20, len(p.cells) - 1)],
                                       'Qui il paragrafo era spezzato a metà frase: l’ho riunito al precedente.'))
                    log.add('com', 'paragrafo spezzato a metà frase, riunito')
                else:
                    log.add('direct', 'riga spezzata a mano riunita (didascalie, trascrizioni)')
                continue
        joined.append(p)
    content = joined

    # stili
    avanzamento.passo(2, 4, 'Riconoscimento degli stili')
    styled = assign_styles(content, body_size, profile, log)
    styled = merge_lines(styled, log)

    # paragrafi che finiscono senza punteggiatura
    ends_open = set()
    for i, p in enumerate(styled):
        if p.style not in ('corpo', 'corpo_primo', 'citazione'):
            continue
        t = p.plain().rstrip()
        nxt = styled[i + 1] if i + 1 < len(styled) else None
        if t.endswith(('“', '«')):
            p.comments.append((p.cells[-1], p.cells[-1], 'Il paragrafo finisce con una virgoletta aperta («%s»): '
                               'dovrebbe essere di chiusura?' % t[-1]))
            log.add('com', 'virgoletta aperta a fine paragrafo')
            ends_open.add(id(p))
        elif t and t[-1] not in '.!?…:;”»’)]' and not t[-1].isdigit() and p.style != 'citazione':
            if nxt is not None and nxt.style == 'citazione':
                msg = 'Il paragrafo finisce senza punteggiatura e continua nella citazione: mancano i due punti?'
            else:
                msg = 'Il paragrafo finisce senza punto («…%s»): manca una parte della frase?' % t[-25:]
            p.comments.append((p.cells[-1], p.cells[-1], msg))
            log.add('com', 'paragrafo che finisce senza punto')
    # virgolette sbilanciate: un'apertura può continuare solo in un paragrafo di citazione
    carry, open_para = 0, None
    for p in styled:
        t = p.plain()
        o, c = t.count('“') + t.count('«'), t.count('”') + t.count('»')
        if carry > 0 and p.style == 'citazione':
            bal = carry + o - c
        else:
            if carry > 0 and open_para is not None and id(open_para) not in ends_open:
                open_para.comments.append((open_para.cells[0], open_para.cells[-1],
                                           'Virgolette aperte e mai chiuse in questo paragrafo.'))
                log.add('com', 'virgolette sbilanciate')
            bal, open_para = o - c, (p if o > c else None)
        if bal < 0:
            p.comments.append((p.cells[0], p.cells[-1], 'C’è una virgoletta di chiusura senza la sua apertura.'))
            log.add('com', 'virgolette sbilanciate')
            bal = 0
        if bal > 0 and open_para is None:
            open_para = p
        carry = bal
        if p.style == 'titolo':
            carry, open_para = 0, None
    text_res = check_text(styled, notes, note_order, profile, log)
    # note: numerazione nuova nell'ordine di apparizione
    note_map = {old: str(i + 1) for i, old in enumerate(note_order)}
    for p in styled:
        for c in p.cells:
            if c.ch == TOK_FN:
                old = c.data
                c.data = note_map.get(old, old)
                # i commenti sulle note vanno nel testo, sul rimando (più compatibile con Word, LibreOffice, Affinity)
                for q in notes.get(old, []):
                    for (_, _, text) in q.comments:
                        p.comments.append((c, c, 'Nota %s: %s' % (c.data, text)))
                    q.comments = []

    # scrittura
    avanzamento.passo(3, 4, 'Scrittura del documento pulito')
    wr = Writer(profile)
    body = ''.join(wr.paragraph(p, p.style) for p in styled)
    fn_parts = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:footnotes xmlns:w="%s">' % WNS,
                '<w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:pStyle w:val="%s"/></w:pPr><w:r>'
                '<w:separator/></w:r></w:p></w:footnote>' % wr.style_id('note'),
                '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:pStyle w:val="%s"/></w:pPr>'
                '<w:r><w:continuationSeparator/></w:r></w:p></w:footnote>' % wr.style_id('note')]
    for old in note_order:
        qs = notes.get(old, [])
        fn_parts.append('<w:footnote w:id="%s">' % note_map[old])
        for q in qs:
            fn_parts.append(wr.paragraph(q, 'note'))
        if not qs:
            fn_parts.append('<w:p/>')
        fn_parts.append('</w:footnote>')
    fn_parts.append('</w:footnotes>')
    style_keys = [k for k in profile['stili'] if k not in ('corsivo', 'maiuscoletto', 'nome_voce')]
    if DIZIONARIO and profile.get('_titolo_parte_nuovo') and not wr.used_styles.get('titolo_parte'):
        style_keys = [k for k in style_keys if k != 'titolo_parte']   # niente stile «Titoli parte» inutilizzato al Place
    base = os.path.splitext(os.path.basename(src))[0]
    out_docx = os.path.join(outdir, base + '_pulito.docx')
    write_docx(out_docx, body, ''.join(fn_parts), wr, style_keys)

    words_after = word_count([spaced(p) for p in styled if 'img' not in p.flags] +
                             [spaced(q) for old in note_order for q in notes.get(old, [])])
    write_report(os.path.join(outdir, base + '_rapporto.txt'), locals())
    shutil.rmtree(work, ignore_errors=True)
    global ULTIMO
    ULTIMO = dict(locals())   # per Conta parole
    return out_docx


def estimate_parts(v):
    """parti della stima delle pagine (testo, note, immagini…) e totale; None se il profilo non ha i dati"""
    cfg = v['profile'].get('stima_pagine')
    if not cfg:
        return None, None, None
    chars = collections.Counter()
    images = titles = 0
    for p in v['styled']:
        if 'img' in p.flags:
            images += 1
            continue
        chars[p.style] += len(p.plain())
        titles += p.style in ('titolo', 'lettera')
    note_chars = sum(len(q.plain()) for old in v['note_order'] for q in v['notes'].get(old, []))
    small = chars['citazione'] + chars['trascrizione']
    skip = ('citazione', 'trascrizione', 'didascalia', 'titolo', 'lettera',
            'autore_frontespizio', 'titolo_frontespizio', 'sottotitolo_frontespizio')
    text = sum(n for k, n in chars.items() if k not in skip)
    parts = [('testo', text / cfg['caratteri_pagina']),
             ('citazioni e trascrizioni', small / cfg['caratteri_pagina_citazioni']),
             ('note', note_chars / cfg['caratteri_pagina_note']),
             ('immagini (%d)' % images, images * cfg['pagine_per_immagine']),
             ('aperture di capitolo (%d titoli)' % titles, titles * cfg['pagine_per_capitolo']),
             ('pagine fisse (occhietto, frontespizio, colophon, indice…)', cfg['pagine_fisse'])]
    total = sum(x for _, x in parts)
    return parts, total, cfg


def page_estimate(v):
    """Stima delle pagine con i valori del profilo (misurati su un libro già impaginato con quel template)."""
    parts, total, cfg = estimate_parts(v)
    if parts is None:
        return []
    lo, hi = int(total * 0.9), int(total * 1.1 + 0.999)
    L = ['== STIMA DELLE PAGINE',
         'Con il template del profilo (%s):' % cfg.get('riferimento', 'valori del profilo')]
    for name, x in parts:
        if x >= 0.5:
            L.append('   %5.1f  %s' % (x, name))
    up = lambda n, k: -(-n // k) * k
    L.append('   circa %d pagine (tra %d e %d). Per la stampa: %d (multiplo di 8) o %d (multiplo di 16).'
             % (round(total), lo, hi, up(round(total), 8), up(round(total), 16)))
    L.append('   È una stima: dipende da quante immagini metti, da come apri i capitoli e dalle pagine bianche.')
    L.append('')
    return L


def check_text(styled, notes, note_order, profile, log):
    """Ortografia (dizionari) e coerenza interna: commenti sulle parole e dati per il rapporto."""
    if testo_check is None or profile.get('_ortografia') == 'no':
        return None
    comment = profile.get('_ortografia', 'commenti') == 'commenti'
    if not comment:   # solo rapporto: i commenti vanno in un registro che poi si butta
        log = Log()

    skip = {'autore_frontespizio', 'titolo_frontespizio', 'sottotitolo_frontespizio'}
    paras = [(p.text(), p) for p in styled if 'img' not in p.flags and p.style not in skip]
    paras += [(q.text(), q) for old in note_order for q in notes.get(old, [])]
    diz = testo_check.Dizionari(DIZ_DIR)
    base = testo_check.lang_code(profile.get('lingua'))
    res = {'dict': diz.has(base), 'base': base, 'langs': diz.langs()}
    sospette, ricorrenti = testo_check.ortografia(paras, diz, base)
    res['sospette'], res['ricorrenti'] = sospette or [], ricorrenti or []
    res['liguri'] = set(getattr(diz, 'liguri_visti', ()))   # riconosciute come genovese (Frisoni, Casaccia)
    # parola in corsivo dentro un paragrafo in tondo: l'autore l'ha già segnata come dialetto o
    # forestierismo, non è un refuso
    def italic_marked(t):
        live = [c for c in t.loc.cells if c.flag != 'del']
        word = live[t.start:t.end]
        rest = [c for c in live if c.ch.isalpha()]
        if not word or not rest:
            return False
        par_italic = sum(1 for c in rest if c.props.get('i')) / len(rest)
        return all(c.props.get('i') for c in word if c.ch.isalpha()) and par_italic < 0.6
    for s in res['sospette']:
        if s.get('kind') == 'refuso' and all(italic_marked(t) for t in s['toks']):
            s['kind'] = 'dialetto'
    def snippet(t, span=45):
        live = [c for c in t.loc.cells if c.flag != 'del']
        txt = ''.join(c.ch for c in live)
        i, j = t.start, t.end
        l, r = max(0, i - span), min(len(txt), j + span)
        return ('…' if l else '') + txt[l:i] + '«' + txt[i:j] + '»' + txt[j:r] + ('…' if r < len(txt) else '')
    for s in res['sospette']:
        try:
            s['ctx'] = [snippet(t) for t in s['toks'][:2]]
        except Exception:
            s['ctx'] = []

    # --- refusi evidenti: li correggo io (elenco nel rapporto) invece di commentarli. Solo in modalità «commenti»:
    # con «solo rapporto» il testo non si tocca. La sostituzione avviene alla fine, dopo tutti i commenti.
    res['corretti'], pending = [], []
    if comment and base.startswith('it') and diz.has(base):
        lm = testo_check.LM(DIZ_DIR)
        if lm.ok:
            toks_all = testo_check.tokenize(paras)
            freq = collections.Counter(t.text.lower() for t in toks_all if diz.known(t.text, base))
            # paragrafi con parole in dialetto: niente correzioni automatiche. Le parole riconosciute dai dizionari
            # genovesi senza segni del dialetto fermano le correzioni solo nella loro battuta (in_genovese)
            dialect_pars = {id(t.loc) for s in res['sospette'] if s.get('kind') == 'dialetto'
                            and (not s.get('ligure') or s.get('blocca_paragrafo')) for t in s['toks']}
            for s in res['sospette']:
                if s.get('kind', 'refuso') != 'refuso' or len(s['toks']) > 3:
                    continue
                w = s['word']
                if any(id(t.loc) in dialect_pars for t in s['toks']) or s.get('in_genovese'):
                    continue                  # passo in dialetto: non è un refuso dell'autore
                if w[:1].isupper() and (DIZIONARIO or not all(t.sentence_start for t in s['toks'])):
                    continue                  # nome proprio sconosciuto: non si tocca
                fix = testo_check.auto_fix(w, lambda x: diz.known(x, base), lm, freq)
                if not fix and w.islower() and diz.known(w.capitalize(), base):
                    fix = (w.capitalize(), 'maiuscola')
                if not fix:
                    continue
                right = fix[0]
                if w[:1].isupper():
                    right = right[:1].upper() + right[1:]
                s['corretto'] = right
                for t in s['toks']:
                    pending.append((t.loc, r"(?<![\w’'])" + re.escape(w) + r"(?![\w’'])", right,
                                    'refuso evidente corretto (%s → %s)' % (w, right)))
                res['corretti'].append((w, right, fix[1], len(s['toks'])))

    done = set()
    for s in res['sospette']:
        for t in s['toks']:
            done.add((id(t.loc), t.start))
        # commento solo dove è probabile un errore di battitura: dialetto, composte, parole
        # espressive e termini senza parole vicine vanno solo nel rapporto
        if s.get('kind', 'refuso') not in ('refuso', 'spazio', 'refuso ligure') or s.get('corretto'):
            continue
        if s.get('kind') == 'refuso ligure':
            msg = '«%s» nel genovese: refuso? Forse «%s» (le grafie del dialetto variano: controlla, non è stato corretto).' % (
                s['word'], s['suggest'][0])
            for t in s['toks']:
                if comment:
                    add_comment(t.loc, t.start, t.end, msg, 'possibile refuso nel genovese', log)
            continue
        if s['suggest'] and ' ' in s['suggest'][0]:
            msg = '«%s»: manca uno spazio o un a capo? («%s»)' % (s['word'], s['suggest'][0])
        else:
            msg = '«%s» non è nel dizionario: refuso?%s' % (
                s['word'], (' Forse «%s».' % '», «'.join(s['suggest'])) if s['suggest'] else '')
        for t in s['toks']:
            if comment:
                add_comment(t.loc, t.start, t.end, msg, 'parola non nel dizionario (refuso?)', log)
    res['coerenza'] = testo_check.coerenza(paras, diz, base)
    res['varianti'] = testo_check.varianti_inglesi(paras, diz, base) if base.startswith('en') else []
    for v in res['varianti']:
        msg = ('Grafia %s in un testo %s: «%s»%s' % (v['tipo'], 'britannico' if base == 'en_GB' else 'americano',
               v['word'], (' → «%s»?' % v['suggest']) if v['suggest'] else '?'))
        for t in v['toks'][:12]:
            if comment:
                add_comment(t.loc, t.start, t.end, msg, 'grafia US/UK mescolata', log)
    dialect = {s['word'] for s in res['sospette'] if s.get('kind') == 'dialetto'} | res.get('liguri', set())
    for f in res['coerenza']:
        ref = f['forms'][0]
        if DIZIONARIO and not all(w[:1].islower() for w, _, _ in f['forms']):
            continue      # libro di nomi (giocatori): Luca/Lucca, Riccardo/Ricardo sono persone diverse, restano nel rapporto
        for w, n, toks in f['forms'][1:]:
            if w in dialect:      # «mâ» accanto a «ma»: è dialetto, non una svista
                continue
            others = ', '.join('«%s» %d volt%s' % (x, m, 'a' if m == 1 else 'e')
                               for x, m, _ in f['forms'] if x != w)
            msg = 'Scritto in due modi: qui «%s», altrove %s. Uniformare?' % (w, others)
            for t in [t for t in toks if (id(t.loc), t.start) not in done][:12]:
                if comment:
                    add_comment(t.loc, t.start, t.end, msg, 'parola scritta in due modi', log)
    ruled = apply_revision if profile.get('_tutto_revisioni') else apply_direct
    for loc, pat, right, rule in pending:
        ruled(loc, pat, right, rule, log)
    return res


def wrap_words(words, width=96):
    lines, cur = [], '  '
    for w in words:
        if len(cur) + len(w) + 2 > width:
            lines.append(cur.rstrip(', '))
            cur = '  '
        cur += ' ' + w + ','
    if cur.strip():
        lines.append(cur.rstrip(','))
    return lines


DIZIONARIO = False


def text_report(res):
    if res is None:
        return []
    L = ['== ORTOGRAFIA E COERENZA (commenti nel .docx)']
    if not res['dict']:
        L.append('Dizionario %s non trovato: controllata solo la coerenza.' % res['base'])
    else:
        L.append('Dizionari: %s. Le parole giuste ma segnalate si aggiungono a dizionari/parole.txt.'
                 % ', '.join(res['langs']))
        groups = [
            (('refuso', 'spazio'), 'Probabili refusi (commentati nel .docx)', True),
            (('refuso ligure',), 'Possibili refusi nel genovese (commentati, mai corretti: le grafie variano)', True),
            (('dialetto',), 'Dialetto o grafia straniera (non commentate; * = riconosciuta nei dizionari genovesi)', False),
            (('composta',), 'Parole composte o derivate da parole note (non commentate)', False),
            (('altro', 'breve', 'espressiva'), 'Altre parole non nel dizionario: termini, nomi, '
                                               'onomatopee (non commentate)', False),
        ]
        if res.get('corretti'):
            L.append('-- Refusi evidenti corretti da Pulisci (controlla l’elenco: sono già nel file)')
            for w, r, k, n in res['corretti']:
                L.append('   %-22s → %-22s %s%s' % (w, r, k, (' (%d volte)' % n) if n > 1 else ''))
        for kinds, title, detailed in groups:
            items = [s for s in res['sospette'] if s.get('kind', 'refuso') in kinds and not s.get('corretto')]
            if not items and not detailed:
                continue
            L.append('-- ' + title)
            if detailed:
                for s in items:
                    L.append('   %-22s %s' % (s['word'], ('→ ' + ' / '.join(s['suggest'])) if s['suggest'] else ''))
                    for c in s.get('ctx', [])[:2]:
                        L.append('        %s' % c.replace('\n', ' '))
                if not items:
                    L.append('   nessuno')
            else:
                L += wrap_words([s['word'] + ('*' if s.get('ligure') else '') for s in items])
        if res['ricorrenti']:
            L.append('-- Non nel dizionario ma usate spesso (nomi, termini, dialetto: controlla solo la grafia)')
            L.append('   ' + ', '.join('%s%s (%d)' % (w, '*' if w in res.get('liguri', ()) else '', n)
                                      for w, n in res['ricorrenti'][:40]))
            if any(w in res.get('liguri', ()) for w, n in res['ricorrenti'][:40]):
                L.append('   (* = forma genovese dei dizionari Frisoni/Casaccia)')
    if res.get('varianti'):
        L.append('-- Grafia dell\'altra varietà di inglese')
        for v in res['varianti']:
            L.append('   %-22s %s %s' % (v['word'], v['tipo'], ('→ ' + v['suggest']) if v['suggest'] else ''))
    L.append('-- Parole scritte in modi diversi')
    for f in res['coerenza']:
        if DIZIONARIO and f['kind'] == 'nomi simili':
            continue
        L.append('   %-18s %s' % (f['kind'], ' · '.join('%s %d' % (w, n) for w, n, _ in f['forms'])))
    if not res['coerenza']:
        L.append('   nessuna')
    L.append('')
    return L


def report_voci(d):
    L = ['== CONTROLLO DELLE VOCI (modalità dizionario)']
    n = len(d['voci'])
    L.append('Voci trovate: %d, in %d lettere.' % (n, len(d['lettere'])))
    if d.get('nomi_dichiarati') and d['nomi_dichiarati'] != n:
        L.append('   ATTENZIONE: il testo dichiara %d nomi, le voci sono %d: ne mancano %d o il numero è da correggere.'
                 % (d['nomi_dichiarati'], n, d['nomi_dichiarati'] - n))
    L.append('   per lettera: ' + ' '.join('%s %d' % (k, v) for k, v in d['lettere'].items()))
    def lista(titolo, items, fmt=lambda x: x):
        if items:
            L.append('-- %s (%d)' % (titolo, len(items)))
            for x in items[:25]:
                L.append('   ' + fmt(x))
            if len(items) > 25:
                L.append('   … e altre %d' % (len(items) - 25))
    lista('Possibili doppioni (stesso nome o stesso luogo e data di nascita)', d['doppioni'],
          lambda x: '%s  ↔  %s' % x)
    lista('Nomi ripetuti identici', d['nomi_uguali'])
    lista('Voci senza la riga «Bilancio…»', d['senza_dati'])
    lista('Righe di dati senza voce sopra', d['dati_orfani'])
    lista('Voci fuori ordine alfabetico (cognomi diversi)', d['fuori_ordine'], lambda x: '%s  →  %s' % x)
    lista('Voci sotto la lettera sbagliata', d['lettera_sbagliata'], lambda x: 'sotto «%s»: %s' % x)
    lista('Nome non in grassetto nell’originale (ora in stile nome voce)', d['nome_non_grassetto'])
    lista('Voci che finiscono senza punto', d['senza_punto'])
    lista('Paragrafi dopo la prima lettera che non sono né voci né righe di dati (messi in corpo)', d['fuori_schema'])
    if d['grassetto_nel_testo']:
        L.append('-- %d voci hanno altro grassetto nel testo oltre al nome (restano grassetti diretti).'
                 % d['grassetto_nel_testo'])
    L.append('')
    return L


def write_report(path, v):
    log, wr, profile, styled = v['log'], v['wr'], v['profile'], v['styled']
    L = []
    L.append('PULISCI – rapporto')
    L.append('Manoscritto: %s' % os.path.basename(v['src']))
    L.append('Profilo: %s' % profile.get('nome', ''))
    L.append('Convenzione: %s%s' % (profile.get('_convenzione_nome', ''),
                                     '; tutte le modifiche come revisioni' if profile.get('_tutto_revisioni') else ''))
    L.append('')
    L.append('== CONTROLLO DI COMPLETEZZA')
    if v['converted_from'] == '.pdf':
        L.append('Letto dal PDF: paragrafi, corsivi, grassetti, note e immagini ricostruiti dalla pagina.')
        L.append('   Controlla soprattutto i paragrafi (un a capo nel PDF può essere un paragrafo o solo una riga)')
        L.append('   e i titoli. Numeri di pagina e testatine del PDF sono già tolti.')
    elif v['converted_from']:
        L.append('Convertito da %s a .docx.' % v['converted_from'])
    joined = log.rev.get('parola spezzata a mano riunita', 0)
    # «novembre1974» → «novembre 1974» aggiunge una parola: è voluto
    joined -= log.direct.get('spazio tra mese e anno', 0) + log.rev.get('spazio tra mese e anno', 0)
    diff = v['words_before'] - v['words_after']
    L.append('Parole prima: %d   dopo: %d   → %s' % (v['words_before'], v['words_after'],
             'nessun testo perso' if diff == joined else
             'ATTENZIONE: differenza di %d parole non spiegata, controllare' % (diff - joined)))
    if joined:
        L.append('   (%s perché spezzat%s a mano e riunit%s)' % (('1 parola in meno', 'a', 'a') if joined == 1 else
                                                               ('%d parole in meno' % joined, 'e', 'e')))
    L.append('Note: %d nel manoscritto, %d nel file pulito.' % (len(v['notes']), len(v['note_order'])))
    if len(v['notes']) != len(v['note_order']):
        L.append('  ATTENZIONE: il numero delle note non corrisponde.')
    L.append('Immagini estratte: %d (cartella "immagini").' % len(v['images']))
    L.append('Righe vuote tolte: %d. Salti pagina tolti: %d.' % (v['empties'], v['pagebreaks']))
    if v['tables']:
        L.append('ATTENZIONE: il manoscritto contiene %d tabelle, trasformate in paragrafi.' % v['tables'])
    L.append('')
    L.append('== CORREZIONI GIÀ APPLICATE (sicure)')
    for rule, n in log.direct.most_common():
        ex = log.examples.get(('direct', rule), []) if 'lineetta' in rule else []
        L.append('%5d  %s%s' % (n, rule, ('   es. ' + ex[0]) if ex else ''))
    L.append('')
    L.append('== REVISIONI DA ACCETTARE IN WORD (Revisione → Accetta/Rifiuta)')
    for rule, n in log.rev.most_common():
        ex = log.examples.get(('rev', rule), [])
        L.append('%5d  %s%s' % (n, rule, ('   es. ' + ex[0]) if ex else ''))
    if not log.rev:
        L.append('   nessuna')
    L.append('')
    L.append('== COMMENTI DA LEGGERE IN WORD')
    for rule, n in log.com.most_common():
        if rule in ('frontespizio riconosciuto', 'due livelli di titolo'):
            continue
        L.append('%5d  %s' % (n, rule))
    L.append('')
    if profile.get('_diz'):
        L += report_voci(profile['_diz'])
    L.append('== STILI ASSEGNATI')
    names = profile['stili']
    by_name = collections.Counter()
    for key, n in wr.used_styles.items():
        by_name[names[key]] += n
    for name, n in by_name.most_common():
        L.append('%5d  %s' % (n, name))
    if wr.used_char:
        L.append('       + stile di carattere «%s» per i corsivi' % names['corsivo'])
    if wr.used_nome:
        L.append('       + stile di carattere «%s» per il nome in testa a ogni voce' % names['nome_voce'])
    if wr.used_styles.get('titolo_parte'):
        L.append('Ho trovato due livelli di titolo: i titoli grandi delle sezioni sono in «%s», quelli dei '
                 'capitoli/articoli in «%s».' % (names['titolo_parte'], names['titolo']))
        if profile.get('_titolo_parte_nuovo'):
            L.append('«%s» non c’è nel template: all’importazione arriva come stile nuovo. Definiscilo una volta '
                     'nel template (o sostituiscilo con lo stile che usi per le parti).' % names['titolo_parte'])
    if 'frontespizio riconosciuto' in log.com:
        L.append('Frontespizio riconosciuto all’inizio (autore, titolo, sottotitolo): se lo componi a parte,'
                 ' taglia quelle righe nel programma di impaginazione.')
    L.append('')
    L += text_report(v.get('text_res'))
    L += page_estimate(v)
    L.append('== PRIMA DI IMPORTARE')
    L.append('In Word: leggi i commenti, accetta o rifiuta le revisioni, poi elimina tutti i commenti.')
    L.append('Il file da importare non deve avere né revisioni aperte né commenti.')
    L.append('')
    L.append('== DOPO L’IMPORTAZIONE')
    L.append('Se il programma crea una copia numerata di uno stile (es. «Corpo 1»), sostituiscila con l’originale')
    L.append('usando la ricerca per stili (in InDesign: Trova/Cambia → Stile di paragrafo; in Affinity: Modifica → Trova):')
    used = [names[k] for k, _ in wr.used_styles.most_common()
            if k != 'note' and not (k == 'titolo_parte' and profile.get('_titolo_parte_nuovo'))]
    for name in sorted(set(used)):
        L.append('   [ ] %s N  →  %s' % (name, name))
    if wr.used_char:
        L.append('   [ ] %s N  →  %s   (stile di carattere)' % (names['corsivo'], names['corsivo']))
    if wr.used_sc:
        L.append('   [ ] %s N  →  %s   (stile di carattere)' % (names['maiuscoletto'], names['maiuscoletto']))
    if wr.used_nome:
        L.append('   [ ] %s N  →  %s   (stile di carattere)' % (names['nome_voce'], names['nome_voce']))
    L.append('Le note non vanno sostituite: prendono da sole lo stile delle note impostato nel template.')
    L.append('Poi elimina le copie rimaste dal pannello degli stili.')
    L.append('')
    if v['images']:
        L.append('== IMMAGINI')
        for im in v['images']:
            L.append('   [IMG %02d] → immagini/%s' % (im['n'], im['file']))
    open(path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


def parse_scelte(text):
    out = {}
    for kv in (text or '').split('\t'):
        if '=' in kv:
            k, v = kv.split('=', 1)
            out[k.strip()] = v.strip()
    return out


def profiles_dir():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'profili')


def window_spec():
    """la finestra delle scelte (la disegna finestra.js)"""
    pdir = profiles_dir()
    profs = sorted(os.path.splitext(f)[0] for f in os.listdir(pdir) if f.lower().endswith('.json')) \
        if os.path.isdir(pdir) else []
    return {
        'titolo': 'Pulisci', 'bottone': 'Pulisci',
        'testo': 'Prepara il manoscritto per InDesign, Affinity e altri programmi.',
        'righe': [
            {'tipo': 'sezione', 'etichetta': 'Libro'},
            {'etichetta': 'Template (stili)', 'tipo': 'popup', 'chiave': 'profilo', 'voci': [[p, p] for p in profs],
             'aiuto': 'I nomi degli stili del template in cui importerai il .docx'},
            {'etichetta': 'Lingua e convenzione', 'tipo': 'popup', 'chiave': 'convenzione',
             'voci': [[k, v['nome']] for k, v in CONVENZIONI.items()]},
            {'tipo': 'sezione', 'etichetta': 'Correzioni'},
            {'etichetta': 'Virgolette', 'tipo': 'popup', 'chiave': 'virgolette',
             'voci': [['convenzione', 'Come da convenzione'], ['rispetta', 'Rispetta quelle dell’autore'],
                      ['caporali', 'Uniforma a « » (e “ ” dentro)'], ['alte', 'Uniforma a “ ” (e ‘ ’ dentro)'],
                      ['singole', 'Uniforma a ‘ ’ (e “ ” dentro, uso UK)']]},
            {'etichetta': 'Modifiche', 'tipo': 'popup', 'chiave': 'modifiche',
             'voci': [['normali', 'Correzioni sicure subito, il resto come revisioni'],
                      ['revisioni', 'Tutto come revisioni (il cliente vede ogni modifica)']],
             'aiuto': 'Le revisioni si accettano o rifiutano in Word prima di importare'},
            {'etichetta': 'Ortografia e coerenza', 'tipo': 'popup', 'chiave': 'ortografia',
             'voci': [['commenti', 'Commenti nel .docx e nel rapporto'], ['rapporto', 'Solo nel rapporto'],
                      ['no', 'Non controllare']]},
        ]}


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--verifica']:
        import pdfplumber   # per i manoscritti in PDF
        print('ok: Python %s, lxml %s, pdfplumber %s' % (sys.version.split()[0], etree.__version__,
                                                        pdfplumber.__version__))
        sys.exit(0)
    if args == ['--spec']:
        print(json.dumps(window_spec(), ensure_ascii=False))
        sys.exit(0)
    scelte = {}
    if '--scelte' in args:
        i = args.index('--scelte')
        scelte = parse_scelte(args[i + 1] if i + 1 < len(args) else '')
        args = args[:i] + args[i + 2:]
    if not args or len(args) > 3:
        print(__doc__)
        sys.exit(1)
    src = os.path.abspath(args[0])
    if not os.path.exists(src):
        sys.exit('File non trovato: %s' % src)
    if len(args) >= 2:
        prof = args[1]
    elif scelte.get('profilo') and os.path.exists(os.path.join(profiles_dir(), scelte['profilo'] + '.json')):
        prof = os.path.join(profiles_dir(), scelte['profilo'] + '.json')
    else:
        pdir = profiles_dir()
        found = sorted(f for f in os.listdir(pdir) if f.lower().endswith('.json')) if os.path.isdir(pdir) else []
        if len(found) != 1:
            sys.exit('Indica il profilo da usare (trovati: %s).' % (', '.join(found) or 'nessuno'))
        prof = os.path.join(pdir, found[0])
    if len(args) == 3:
        out = args[2]
    else:
        out = os.path.join(cartella_uscite(src), os.path.splitext(os.path.basename(src))[0] + ' – Pulisci')
    print(main(src, prof, out, scelte))
