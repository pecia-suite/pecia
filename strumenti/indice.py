#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pdfplumber", "pypdf", "lxml"]
# ///
"""
Indice dei nomi – dal PDF impaginato, l'indice dei nomi (persone, luoghi, opere) con i numeri di pagina.

Uso:  indice.py LIBRO.pdf [VOCI.txt]

Primo giro, solo il PDF: trova da solo i nomi propri (parole con la maiuscola in mezzo alla frase, anche di più
parole: «Mario Rossi», «Porto Fiorito», «Corriere del Molo») e crea:
  <nome>_indice_voci.txt   l'elenco delle voci trovate, da ripulire: cancella le righe che non vuoi,
                           correggi, unisci le varianti («Rossi, Mario = Mario Rossi = Rossi»)
  <nome>_indice.txt        l'indice già pronto con le pagine (nome, TAB, pagine): da incollare nel programma di impaginazione
Secondo giro, PDF + il file delle voci ripulito: l'indice esatto, solo con quelle voci.

I numeri di pagina sono quelli stampati sul libro (li ricava dai numeri a piè di pagina), raggruppati
(33–35). Le pagine dell'indice e del sommario non vengono contate.
L'ultima riga stampata è il percorso dell'indice.
"""
import sys, os, re, collections, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import controlla_pdf as C

VERSIONE = '1.1'
STOP = set('''A Ad Al Alla Alle Agli Ai Anche Ancora Allora Altro Altri Altre Ah Bene Ben Ci Che Chi Come Con Così
Cosa Cioè Da Dal Dalla Dalle Dai Dagli Del Della Delle Dei Degli Di Dopo Dove Dunque E Ecco Ed Era Erano Essere Fu
Fra Già Gli Ha Hanno Ho Il In Invece Io Insomma La Le Li Lo Lui Lei Loro Ma Mai Mi Mio Mia Mie Miei Molto Ne Nel
Nella Nelle Nei Negli Neanche Nemmeno Né No Noi Non Nostra Nostro Nulla Oggi Ora Ormai O Oh Ok Per Perché Però Più
Poi Pure Qua Qual Quale Quando Quanto Quasi Quella Quelle Quello Quelli Questa Queste Questo Questi Qui Se Sempre
Senza Si Sì Sia Siamo Solo Sono Su Sua Sue Sul Sulla Suo Suoi Tra Tu Tutti Tutto Tutta Tutte Un Una Uno Va Vi Voi
Signor Signora Signore Don Donna Padre Madre Zio Zia Nonno Nonna San Santa Santo Via Piazza Corso Capitolo Pagina
Gennaio Febbraio Marzo Aprile Maggio Giugno Luglio Agosto Settembre Ottobre Novembre Dicembre Lunedì Martedì
Mercoledì Giovedì Venerdì Sabato Domenica Natale Pasqua Dio Signore Madonna Apparso PREFAZIONE INDICE'''.split())
JOIN = {'di', 'de', 'del', 'della', 'dei', 'da', 'dal', 'la', 'lo', 'van', 'von', "d'", 'd’', 'degli'}
NOMI = set('''Alberto Alessandro Andrea Angelo Antonio Bruno Carlo Claudio Cesare Dario Davide Domenico Edoardo Enrico
Enzo Ernesto Fabio Fabrizio Federico Francesco Franco Gabriele Giacomo Gian Giancarlo Gianni Giorgio Giovanni
Giulio Giuseppe Guido Ivo Lorenzo Luca Luciano Luigi Marco Mario Massimo Matteo Maurizio Michele Nicola Paolo Pietro
Raffaele Renato Riccardo Roberto Sandro Sergio Silvio Simone Stefano Tommaso Umberto Valerio Vincenzo Vittorio
Alba Alessandra Angela Anna Antonella Barbara Carla Caterina Chiara Cristina Daniela Elena Elisa Emma Federica
Francesca Gabriella Giovanna Giulia Grazia Laura Lucia Luisa Marta Maria Marzia Monica Paola Rita Rosa Sara Silvia
Simona Teresa Valeria'''.split())


def folio_offset(pages, lines):
    """Differenza tra numero stampato e pagina del PDF (di solito 0)."""
    offs = collections.Counter()
    for pi, p in enumerate(pages):
        ws = [w for w in p['words'] if w['top'] > 0.85 * p['height'] and re.fullmatch(r'\d{1,4}', w['text'])]
        for w in ws:
            offs[int(w['text']) - (pi + 1)] += 1
    return offs.most_common(1)[0][0] if offs else 0


def skip_pages(pages):
    """Indice e sommario: pagine dove quasi ogni riga finisce con un numero."""
    out = set()
    for pi, p in enumerate(pages):
        lines = C.group_lines(pi, p['words'])
        if len(lines) >= 5 and sum(1 for l in lines if re.search(r'\d+$', l.text)) >= 0.6 * len(lines):
            out.add(pi)
    return out


def ranges(nums):
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else '%d–%d' % (nums[i], nums[j]))
        i = j + 1
    return ', '.join(out)


def sort_key(s):
    s = unicodedata.normalize('NFKD', s.lower())
    return re.sub(r'[^a-z0-9 ,]', '', s)


def stream(path):
    pdfp, pages, body, ns = C.read_pdf(path)
    lines, refs, nums = C.classify(pages, body, ns)
    skip = skip_pages(pages)
    use = [l for l in lines if l.kind in ('testo', 'nota') and l.page not in skip]
    vocab = C.line_vocab(lines)
    text, pm, _ = C.build_stream(use, vocab)
    return text, pm, pages, folio_offset(pages, lines)


WORD = r"[A-ZÀ-Ý][\w’'.-]*"


def candidates(text, pm, off):
    """Sequenze di parole con la maiuscola che non aprono una frase."""
    found = collections.defaultdict(list)
    mid = collections.Counter()           # quante volte il nome compare a metà frase
    lower_seen = set(w.lower() for w in re.findall(r'\b[a-zà-ù]{3,}\b', text))
    tok = re.compile(r"[A-Za-zÀ-ÿ’'-]+|[0-9]+|\n|[^\sA-Za-zÀ-ÿ0-9]")
    toks = [(m.group(0), m.start()) for m in tok.finditer(text)]
    i = 0
    while i < len(toks):
        w, pos = toks[i]
        if re.fullmatch(WORD, w) and not w.isupper() or re.fullmatch(r'[A-Z]{2,}', w) and i > 0 and \
                re.fullmatch(WORD, toks[i - 1][0] or ''):
            prev = toks[i - 1][0] if i else '.'
            start_sent = prev in '.!?…:«“"”»—–()\n' or i == 0
            seq = [w]
            j = i + 1
            while j < len(toks):
                t = toks[j][0]
                if re.fullmatch(WORD, t) or re.fullmatch(r'[IVXLC]+', t):
                    seq.append(t)
                    j += 1
                elif t.lower() in JOIN and j + 1 < len(toks) and re.fullmatch(WORD, toks[j + 1][0]):
                    seq += [t, toks[j + 1][0]]
                    j += 2
                else:
                    break
            if start_sent and seq[0] in STOP:
                seq = seq[1:]
            while seq and seq[0] in STOP:
                seq = seq[1:]
            name = ' '.join(seq).strip(" .’'-")
            name = re.sub(r'[’\']$', '', name)
            if name and len(name) > 2 and not (start_sent and len(seq) == 1 and name.lower() in lower_seen):
                page = pm[min(pos, len(pm) - 1)] + 1 + off
                found[name].append(page)
                if not start_sent:
                    mid[name] += 1
            i = j
        else:
            i += 1
    # una parola sola che esiste anche minuscola («Anni», «Cantiere», «Amianto») è un nome solo se compare
    # almeno due volte a metà frase con la maiuscola
    for name in list(found):
        if re.match(r"^[A-ZÀ-Ý][’'][a-zà-ù]", name) or (name.isupper() and (' ' in name or len(name) > 6)):
            del found[name]            # «C’era», «L’altro», titoli tutti in maiuscolo
            continue
        if len(name.split()) == 1 and name.lower() in lower_seen and mid[name] < 2:
            del found[name]
        elif mid[name] == 0 and len(name.split()) == 1:
            del found[name]
    return found


def person_form(name):
    parts = name.split()
    if len(parts) >= 2 and parts[0] in NOMI and parts[-1][0].isupper():
        return '%s, %s' % (' '.join(parts[1:]), parts[0])
    return name


def merge(found):
    """Unisce «Rossi» a «Mario Rossi» quando il cognome da solo compare anche nel nome completo."""
    full = {n: p for n, p in found.items() if len(n.split()) >= 2}
    out = dict(found)
    for n, pages in found.items():
        if len(n.split()) == 1:
            owners = [f for f in full if f.split()[-1] == n and f.split()[0] in NOMI]
            if len(owners) == 1:
                out[owners[0]] = out[owners[0]] + pages
                out.pop(n, None)
    return out


def unisci_varianti(res):
    """«Barilli Renato» (come in bibliografia) va con «Barilli, Renato»; «Annalena» da sola con «Annalena
    Tonelli» se è l'unica persona con quel nome."""
    out = dict(res)
    for k in list(out):
        if ',' in k or k not in out:
            continue
        w = k.split()
        if len(w) == 2 and '%s, %s' % (w[0], w[1]) in out:
            t = '%s, %s' % (w[0], w[1])
            out[t] = sorted(out[t] + out.pop(k))
        elif len(w) == 1 and w[0] in NOMI:
            owners = [x for x in out if x.endswith(', ' + w[0])]
            if len(owners) == 1:
                out[owners[0]] = sorted(out[owners[0]] + out.pop(k))
    return out


def read_list(path):
    """Righe «Voce = variante = variante»: la prima è come appare nell'indice."""
    entries = []
    for line in open(path, encoding='utf-8', errors='replace'):
        line = line.split('#')[0].strip()
        if not line:
            continue
        line = re.sub(r'\s{2,}.*$', '', line) if '=' not in line else line   # toglie le pagine del primo giro
        parts = [p.strip() for p in line.split('=') if p.strip()]
        head = parts[0]
        forms = parts[1:] or []
        if ',' in head and not forms:
            last, first = [x.strip() for x in head.split(',', 1)]
            forms = ['%s %s' % (first, last), last]
        entries.append((head, forms or [head]))
    return entries


def exact(text, pm, off, entries):
    res = {}
    for head, forms in entries:
        pages = []
        for f in forms:
            for m in re.finditer(r'(?<![\wÀ-ÿ])%s(?![\wÀ-ÿ])' % re.escape(f), text):
                pages.append(pm[min(m.start(), len(pm) - 1)] + 1 + off)
        res[head] = pages
    return res


def main(args):
    pdfs = [a for a in args if a.lower().endswith('.pdf')]
    lists = [a for a in args if a.lower().endswith('.txt')]
    if len(pdfs) != 1:
        sys.exit('Seleziona un solo PDF (il libro impaginato) e, se vuoi, il file delle voci.')
    pdf = pdfs[0]
    base = os.path.splitext(pdf)[0]
    tmp, doppi = C.pagine_singole(pdf)                # PDF esportato a doppie pagine: pagine vere
    try:
        text, pm, pages, off = stream(tmp)
    finally:
        if tmp != pdf:
            os.remove(tmp)
    if lists:
        entries = read_list(lists[0])
        res = exact(text, pm, off, entries)
        missing = [h for h, p in res.items() if not p]
        res = {h: p for h, p in res.items() if p}
        how = 'dalle voci di %s' % os.path.basename(lists[0])
    else:
        found = merge(candidates(text, pm, off))
        res = {}
        for n, p in found.items():
            if len(p) >= 2 or len(n.split()) >= 2:
                k = person_form(n)
                res[k] = sorted(res.get(k, []) + p)
        res = unisci_varianti(res)
        missing = []
        how = 'trovate da sole (da ripulire)'
        L = ['# Voci dell\'indice trovate in %s – ripulisci e rilancia «Indice dei nomi» con il PDF e questo file.' %
             os.path.basename(pdf),
             '# Una voce per riga. Cancella quelle che non vuoi. Varianti dello stesso nome sulla stessa riga:',
             '#   Rossi, Mario = Mario Rossi = Rossi',
             '# Le pagine a destra servono solo da promemoria: al secondo giro si ricalcolano.', '']
        for n in sorted(res, key=sort_key):
            L.append('%-40s  %d %s, pag. %s' % (n, len(res[n]), 'volta' if len(res[n]) == 1 else 'volte',
                                                 ranges(res[n])))
        open(base + '_indice_voci.txt', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    out = base + '_indice.txt'
    letter = None
    L = []
    for n in sorted(res, key=sort_key):
        first = sort_key(n)[:1].upper()
        if first != letter:
            if letter is not None:
                L.append('')
            L.append(first)
            letter = first
        L.append('%s\t%s' % (n, ranges(res[n])))
    open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    R = ['INDICE DEI NOMI – %s' % os.path.basename(pdf), '%d voci %s.' % (len(res), how),
         'Numeri di pagina: quelli stampati%s.' % (' (PDF + %d)' % off if off else ''),
         'Nel programma di impaginazione: incolla %s in una cornice, con uno stile di paragrafo che abbia una tabulazione a destra con '
         'i puntini di guida; le lettere (A, B, C…) hanno una riga a sé.' % os.path.basename(out)]
    if missing:
        R.append('Voci senza nessuna pagina (scritte diversamente nel libro?): %s' % ', '.join(missing))
    open(base + '_indice_rapporto.txt', 'w', encoding='utf-8').write('\n'.join(R) + '\n')
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--verifica']:
        print('Indice dei nomi', VERSIONE)
        sys.exit(0)
    print(main(a))
