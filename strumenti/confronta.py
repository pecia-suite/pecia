#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
Confronta documenti – differenze tra due .docx puliti (per esempio profilo prudente e profilo spinto).

Uso:  confronta.py PRIMO.docx SECONDO.docx

Considera il testo come apparirebbe accettando tutte le revisioni (corpo e note), e confronta
paragrafo per paragrafo e parola per parola. Per ogni differenza riporta la frase in entrambe
le versioni, con le parole che cambiano tra [[ ]], lo stile del paragrafo e il numero di riga.
In fondo: le sostituzioni più frequenti, le differenze di stile, i commenti presenti solo in una versione.

Crea accanto al primo file  <primo>__<secondo>_differenze.txt  e stampa il percorso come ultima riga.
"""
import sys, os, re, zipfile, difflib, collections
from xml.etree import ElementTree as ET

VERSIONE = '1.0'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def leggi(path, parte):
    with zipfile.ZipFile(path) as z:
        if parte not in z.namelist():
            return None
        return ET.fromstring(z.read(parte))


def paragrafi(root):
    """[(stile, testo)] con le revisioni accettate (w:del escluso, w:ins incluso)."""
    out = []
    if root is None:
        return out
    for p in root.iter(W + 'p'):
        st = ''
        ppr = p.find(W + 'pPr')
        if ppr is not None:
            ps = ppr.find(W + 'pStyle')
            if ps is not None:
                st = ps.get(W + 'val', '')
        parts = []
        for el in p.iter():
            if el.tag == W + 't':
                parts.append(el.text or '')
            elif el.tag == W + 'tab':
                parts.append('\t')
            elif el.tag == W + 'br':
                parts.append(' ')
        # w:t dentro w:del non esiste (si usa w:delText): basta così
        t = re.sub(r'\s+', ' ', ''.join(parts)).strip()
        out.append((st, t))
    return out


def commenti(path):
    root = leggi(path, 'word/comments.xml')
    res = []
    if root is None:
        return res
    for c in root.iter(W + 'comment'):
        res.append(re.sub(r'\s+', ' ', ''.join(t.text or '' for t in c.iter(W + 't'))).strip())
    return res


def parole(t):
    return re.findall(r'\w+\s*|[^\w\s]\s*', t)


def diff_parole(a, b):
    """Restituisce (a_marcato, b_marcato, coppie) con [[ ]] attorno alle parole diverse."""
    A, B = parole(a), parole(b)
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    ra, rb, coppie = [], [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        x, y = ''.join(A[i1:i2]), ''.join(B[j1:j2])
        if op == 'equal':
            ra.append(x); rb.append(y)
        else:
            ra.append('[[%s]] ' % x.rstrip() if x else '[[]]')
            rb.append('[[%s]] ' % y.rstrip() if y else '[[]]')
            coppie.append((x.strip(), y.strip()))
    return ''.join(ra).strip(), ''.join(rb).strip(), coppie


def contesto(marcato, span=140):
    """Accorcia attorno alla prima differenza."""
    i = marcato.find('[[')
    if i < 0 or len(marcato) <= span * 2:
        return marcato
    l = max(0, i - span // 2)
    r = min(len(marcato), l + span * 2)
    return ('…' if l else '') + marcato[l:r] + ('…' if r < len(marcato) else '')


def allinea(PA, PB):
    """Allinea i paragrafi con difflib sul testo; i blocchi 'replace' si appaiano per somiglianza."""
    ta = [t for _, t in PA]
    tb = [t for _, t in PB]
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    coppie = []   # (indice A o None, indice B o None)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal':
            coppie += [(i1 + k, j1 + k) for k in range(i2 - i1)]
        elif op == 'delete':
            coppie += [(i, None) for i in range(i1, i2)]
        elif op == 'insert':
            coppie += [(None, j) for j in range(j1, j2)]
        else:
            a_idx, b_idx = list(range(i1, i2)), list(range(j1, j2))
            if len(a_idx) == len(b_idx):
                coppie += list(zip(a_idx, b_idx))
            else:   # appaiamento goloso per somiglianza, in ordine
                j0 = 0
                for i in a_idx:
                    best, bj = 0.0, None
                    for j in b_idx[j0:j0 + 6]:
                        r = difflib.SequenceMatcher(None, ta[i], tb[j], autojunk=False).quick_ratio()
                        if r > best:
                            best, bj = r, j
                    if bj is not None and best > 0.6:
                        coppie += [(None, j) for j in b_idx[j0:bj]]
                        coppie.append((i, bj))
                        j0 = b_idx.index(bj) + 1
                    else:
                        coppie.append((i, None))
                coppie += [(None, j) for j in b_idx[j0:]]
    return coppie


def confronta(fa, fb):
    na, nb = os.path.basename(fa), os.path.basename(fb)
    corpo_a, corpo_b = paragrafi(leggi(fa, 'word/document.xml')), paragrafi(leggi(fb, 'word/document.xml'))
    nota_a, nota_b = paragrafi(leggi(fa, 'word/footnotes.xml')), paragrafi(leggi(fb, 'word/footnotes.xml'))
    ca, cb = commenti(fa), commenti(fb)

    diffs, stili, sost = [], [], collections.Counter()
    for etich, PA, PB in (('testo', corpo_a, corpo_b), ('nota', nota_a, nota_b)):
        for i, j in allinea(PA, PB):
            if i is not None and j is not None:
                (sa, ta), (sb, tb) = PA[i], PB[j]
                if ta != tb:
                    ma, mb, cp = diff_parole(ta, tb)
                    for x, y in cp:
                        sost[(x, y)] += 1
                    diffs.append((etich, j + 1, sb or sa, 'mod', contesto(ma), contesto(mb), len(cp)))
                elif sa != sb:
                    stili.append((etich, j + 1, sa, sb, tb[:70]))
            elif i is not None:
                if PA[i][1]:
                    diffs.append((etich, i + 1, PA[i][0], 'solo1', PA[i][1][:200], '', 1))
            else:
                if PB[j][1]:
                    diffs.append((etich, j + 1, PB[j][0], 'solo2', '', PB[j][1][:200], 1))

    L = []
    L.append('CONFRONTO TRA DUE VERSIONI')
    L.append('  [1] %s' % na)
    L.append('  [2] %s' % nb)
    L.append('')
    nmod = sum(1 for d in diffs if d[3] == 'mod')
    ncam = sum(d[6] for d in diffs if d[3] == 'mod')
    L.append('Paragrafi: %d contro %d. Con differenze nel testo: %d (%d punti che cambiano). '
             'Solo in [1]: %d. Solo in [2]: %d. Differenze di solo stile: %d.'
             % (len(corpo_a), len(corpo_b), nmod, ncam,
                sum(1 for d in diffs if d[3] == 'solo1'), sum(1 for d in diffs if d[3] == 'solo2'), len(stili)))
    L.append('Commenti: [1] %d, [2] %d. Il confronto è sul testo con tutte le revisioni accettate.' % (len(ca), len(cb)))
    L.append('Legenda: le parole tra [[ ]] sono quelle che cambiano; «riga» è il numero del paragrafo nel documento [2]'
             ' (cerca il pezzo di frase con Trova).')
    L.append('')

    if sost:
        L.append('== SOSTITUZIONI PIÙ FREQUENTI ([1] → [2])')
        for (x, y), n in sost.most_common(60):
            L.append('   %3d×  %-28s → %s' % (n, x or '(niente)', y or '(niente)'))
        L.append('')

    L.append('== DIFFERENZE, IN ORDINE DI DOCUMENTO')
    n = 0
    for etich, riga, stile, tipo, a, b, k in sorted(diffs, key=lambda d: (d[0] != 'testo', d[1])):
        n += 1
        L.append('')
        L.append('#%d  %s riga %d  [%s]' % (n, etich, riga, stile or 'senza stile'))
        if tipo == 'mod':
            L.append('  [1] %s' % a)
            L.append('  [2] %s' % b)
        elif tipo == 'solo1':
            L.append('  solo in [1]: %s' % a)
        else:
            L.append('  solo in [2]: %s' % b)
    if not diffs:
        L.append('   nessuna differenza di testo')
    L.append('')

    if stili:
        L.append('== DIFFERENZE DI STILE (stesso testo)')
        for etich, riga, sa, sb, t in stili:
            L.append('   %s riga %d: %s → %s    %s' % (etich, riga, sa or '-', sb or '-', t))
        L.append('')

    sa, sb = collections.Counter(ca), collections.Counter(cb)
    s1, s2 = sa - sb, sb - sa
    if s1 or s2:
        L.append('== COMMENTI DIVERSI')
        for c, k in s1.most_common(40):
            L.append('   solo in [1]%s: %s' % (' (%d×)' % k if k > 1 else '', c[:160]))
        for c, k in s2.most_common(40):
            L.append('   solo in [2]%s: %s' % (' (%d×)' % k if k > 1 else '', c[:160]))
        L.append('')
    return '\n'.join(L), len(diffs)


def main(fa, fb):
    for f in (fa, fb):
        if not os.path.exists(f):
            sys.exit('File non trovato: %s' % f)
        if not f.lower().endswith('.docx'):
            sys.exit('Servono due file .docx: %s' % os.path.basename(f))
    testo, _ = confronta(fa, fb)
    base = lambda f: os.path.splitext(os.path.basename(f))[0]
    if base(fa) == base(fb):   # stesso nome in cartelle diverse: aggiungo la cartella
        base = lambda f: os.path.basename(os.path.dirname(f)) + '_' + os.path.splitext(os.path.basename(f))[0]
    out = os.path.join(os.path.dirname(os.path.abspath(fa)), '%s__%s_differenze.txt' % (base(fa)[:40], base(fb)[:40]))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(testo + '\n')
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--verifica']:
        print('ok: Python %s' % sys.version.split()[0])
        sys.exit(0)
    if len(a) != 2:
        print(__doc__)
        sys.exit(1)
    print(main(os.path.abspath(a[0]), os.path.abspath(a[1])))
