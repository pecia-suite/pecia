#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["lxml", "pdfplumber", "pypdf"]
# ///
"""
Diagnosi per Claude – rapporto ANONIMO sugli errori di un manoscritto, da mandare a Claude per migliorare
gli script (dizionario, regole, riconoscimento degli stili) senza mandargli il libro.

Uso:  diagnosi.py MANOSCRITTO [PROFILO.json]

Fa girare Pulisci senza toccare l'originale e scrive accanto al manoscritto:
  <nome>_diagnosi.txt    da leggere (e da mandare)
  <nome>_diagnosi.json   lo stesso, in forma che Claude legge e unisce agli altri

Cosa contiene:
  1  errori certi        corretti in automatico (parola → correzione, tipo di errore)
  2  errori quasi certi  una sola parola italiana vicina, ben diversa dalle altre
  3  dubbi               più parole possibili, o nessuna
  4  non errori probabili dialetto/ligure, forestierismi, composte, espressive, sigle
  5  coerenza            parole scritte in due modi
  6  possibili errori dello script  paragrafi spezzati o uniti male, titoli sospetti, numeri romani
                         persi, note vuote, parole perse, regole che scattano troppo
  7  statistica          quanti paragrafi per stile, regole applicate

Privacy: non c'è il testo del libro. Le parole sconosciute in minuscolo ci sono (servono per il
dizionario); i nomi propri sono nascosti («N7» = nome di 7 lettere). Dove serve un contesto, le parole
attorno restano solo se sono parole comuni dell'italiano: tutto il resto diventa «▢».
"""
import sys, os, re, json, gzip, io, collections, contextlib, tempfile, shutil, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
VERSIONE = '1.0'
ROMAN = re.compile(r'^(?=[IVXLC])M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})\.?$')

# ---------------------------------------------------------------- anonimato
_COMMON = None


def common():
    """le ~6000 parole più frequenti dell'italiano: le sole che restano nei contesti"""
    global _COMMON
    if _COMMON is None:
        try:
            f = json.load(gzip.open(os.path.join(HERE, 'dizionari', 'it_frequenze.json.gz'), 'rt', encoding='utf-8'))
            _COMMON = {w for w, _ in sorted(f.items(), key=lambda x: -x[1])[:6000]}
        except Exception:
            _COMMON = set()
    return _COMMON


def mask_word(w):
    if not re.search(r'\w', w) or w.isdigit():
        return w
    if w.lower() in common():
        return w
    if w[:1].isupper():
        return 'N%d' % len(w)
    return '▢'


def mask(text, keep=()):
    """maschera un pezzo di testo lasciando le parole comuni, la punteggiatura e le parole in `keep`"""
    out = []
    for tok in re.findall(r"\w+|[^\w\s]|\s+", text):
        if tok.isspace() or not re.search(r'\w', tok) or tok in keep:
            out.append(tok)
        else:
            out.append(mask_word(tok))
    s = ''.join(out)
    return re.sub(r'(▢\s*){3,}', '▢▢▢ ', s)


def safe_word(w, caps_ok=False):
    """una parola sconosciuta: resta se è minuscola (utile al dizionario), nascosta se è un nome"""
    if w[:1].isupper() and not caps_ok and not w.isupper():
        return 'N%d' % len(w)
    if w.isupper() and len(w) > 4:
        return 'MAIUSC%d' % len(w)
    return w


def ctx_of(s):
    out = []
    for c in s.get('ctx', [])[:2]:
        m = re.search(r'«([^»]*)»', c)
        w = m.group(1) if m else ''
        left, right = (c[:m.start()], c[m.end():]) if m else (c, '')
        left, right = left[-40:], right[:40]
        out.append(mask(left) + '«' + safe_word(w) + '»' + mask(right))
    return out


# ---------------------------------------------------------------- analisi
def run_pulisci(src, profile):
    import pulisci
    out = tempfile.mkdtemp(prefix='diagnosi_')
    with contextlib.redirect_stdout(io.StringIO()):
        pulisci.main(src, profile, out, {'ortografia': 'commenti'})
    v = pulisci.ULTIMO
    shutil.rmtree(out, ignore_errors=True)
    return pulisci, v


def strong_one(word, sug):
    """quasi certo: un solo suggerimento, a distanza 1, e la parola è lunga"""
    if len(sug) != 1 or len(word) < 6:
        return False
    a, b = word.lower(), sug[0].lower()
    if abs(len(a) - len(b)) > 1:
        return False
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.85


def script_doubts(pulisci, v):
    """dove è probabile che a sbagliare sia lo script e non l'autore"""
    found = collections.defaultdict(list)
    styled = v.get('styled') or []
    paras = v.get('paras') or []
    texts = [(p.text().strip(), p.style) for p in styled if 'img' not in getattr(p, 'flags', ())]
    style_names = v['profile']['stili']

    def sname(k):
        return style_names.get(k, k) if isinstance(style_names.get(k, k), str) else k
    # 1. paragrafo che comincia in minuscolo dopo uno che non finisce con un punto: spezzato?
    for i in range(1, len(texts)):
        t, st = texts[i]
        pt, pst = texts[i - 1]
        if t[:1].islower() and pt and pt[-1] not in '.!?:;»”…' and st == pst:
            found['paragrafo spezzato in due (fine senza punto, segue minuscola)'].append(
                mask(pt[-35:]) + ' ¶ ' + mask(t[:35]))
        elif t[:1].islower() and st not in ('note',) and pt and pt[-1] in '.!?':
            found['paragrafo che comincia in minuscolo'].append(mask(t[:45]))
    # 2. paragrafo molto lungo che contiene un a capo «nascosto» (frase finita + maiuscola senza spazio)
    for t, st in texts:
        for m in re.finditer(r'[a-zà-ù][.!?][A-ZÀ-Ý][a-zà-ù]', t):
            found['manca lo spazio dopo il punto (o due paragrafi uniti)'].append(
                mask(t[max(0, m.start() - 25):m.end() + 25]))
    # 3. titoli sospetti
    for t, st in texts:
        if st in ('titolo', 'titolo_parte') and len(t.split()) > 14:
            found['titolo troppo lungo (forse è testo)'].append(mask(t[:60]))
        if st == 'corpo' and ROMAN.match(t):
            found['numero romano da solo rimasto come testo (è un titolo?)'].append(t)
        if st == 'corpo' and re.fullmatch(r'[_\-–—=*·•\s]{3,}', t):
            found['riga di separatori rimasta nel testo'].append(t[:20])
        if st == 'corpo' and len(t) < 60 and t.isupper() and len(t.split()) <= 8:
            found['riga in maiuscolo trattata come testo (titolo?)'].append(mask(t))
    # 4. numeri romani spariti (scambiati per numeri di pagina)
    orig = collections.Counter(p.text().strip().rstrip('.') for p in paras if ROMAN.match(p.text().strip()))
    after = collections.Counter(t.rstrip('.') for t, _ in texts if ROMAN.match(t))
    for r, n in orig.items():
        if after.get(r, 0) < n:
            found['numero romano perso (scambiato per numero di pagina?)'].append(r)
    # 5. note
    notes, order = v.get('notes') or {}, v.get('note_order') or []
    empty = [o for o in order if not ''.join(q.text() for q in notes.get(o, [])).strip()]
    if empty:
        found['nota senza testo'].append('%d note: %s' % (len(empty), ', '.join(map(str, empty[:15]))))
    nums = []
    for o in order:
        try:
            nums.append(int(o))
        except (TypeError, ValueError):
            pass
    gaps = [n for n in range(1, max(nums) + 1) if n not in nums] if nums else []
    if gaps:
        found['numeri di nota mancanti nel manoscritto'].append(', '.join(map(str, gaps[:20])))
    # 6. parole perse
    wb, wa = v.get('words_before'), v.get('words_after')
    if wb and wa and abs(wb - wa) > max(3, wb * 0.002):
        found['parole prima/dopo non tornano'].append('%d → %d' % (wb, wa))
    # 7. didascalie: non riconosciute, o attaccate al testo che segue
    cap = re.compile(r'(?i)^(foto|fig\.?|figura|tavola|immagine|grafico)\s*\d+\b')
    for t, st in texts:
        if cap.match(t) and st != 'didascalia':
            if re.search(r'[A-ZÀ-Ý]{3,}[.,]?\s+[a-zà-ù]{3,}', t):
                found['didascalia attaccata al testo che segue'].append(mask(t[:60]))
            else:
                found['didascalia non riconosciuta (rimasta come testo)'].append(mask(t[:50]))
    return {k: v_[:25] for k, v_ in found.items()}, {k: len(v_) for k, v_ in found.items()}


def analizza(src, profile):
    pulisci, v = run_pulisci(src, profile)
    res = v.get('text_res') or {}
    log = v['log']
    caps = set()
    sosp = res.get('sospette', [])

    certi, quasi, dubbi, non_err = [], [], [], collections.defaultdict(list)
    corr = {w: (r, k) for w, r, k, n in res.get('corretti', [])}
    for s in sosp:
        w, kind, sug = s['word'], s.get('kind', 'refuso'), s.get('suggest') or []
        sw = safe_word(w)
        item = {'parola': sw, 'volte': s.get('count', 1), 'tipo': kind,
                'proposte': [safe_word(x) for x in sug[:3]], 'contesto': ctx_of(s)}
        if w in corr:
            item['corretto'] = safe_word(corr[w][0])
            item['errore'] = corr[w][1]
            certi.append(item)
        elif kind == 'spazio' or kind == 'refuso' and strong_one(w, sug):
            quasi.append(item)
        elif kind in ('refuso', 'altro', 'refuso ligure'):
            dubbi.append(item)
        else:
            k = 'dialetto (dizionari genovesi)' if s.get('ligure') else kind
            non_err[k].append({'parola': sw, 'volte': item['volte']})
    lig = res.get('liguri', set())
    ricorrenti = [dict({'parola': safe_word(w), 'volte': n}, **({'genovese': True} if w in lig else {}))
                  for w, n in res.get('ricorrenti', [])]
    coer = []
    for f in res.get('coerenza', []):
        forms = [(safe_word(w), n) for w, n, _ in f['forms']]
        if all(x.startswith('N') and x[1:].isdigit() for x, _ in forms):
            forms = [('(nomi propri)', sum(n for _, n in forms))]
        coer.append({'tipo': f['kind'], 'forme': forms})
    sd, sd_n = script_doubts(pulisci, v)
    regole = {
        'corrette subito': dict(log.direct.most_common()),
        'come revisioni': dict(log.rev.most_common()),
        'commenti': dict(log.com.most_common()),
    }
    esempi = {}
    for (kind, rule), ex in log.examples.items():
        esempi['%s | %s' % (kind, rule)] = [mask(str(e))[:90] for e in ex[:3]]
    stili = collections.Counter(p.style for p in v.get('styled') or [])
    lingua = res.get('base', '')
    return {
        'diagnosi': VERSIONE, 'data': datetime.date.today().isoformat(),
        'profilo': os.path.splitext(os.path.basename(profile))[0],
        'formato_origine': os.path.splitext(src)[1].lower(), 'lingua': lingua,
        'parole': v.get('words_before'), 'paragrafi': len(v.get('styled') or []),
        'note': len(v.get('note_order') or []),
        '1_certi': certi, '2_quasi_certi': quasi, '3_dubbi': dubbi,
        '4_non_errori': {k: sorted(x, key=lambda d: -d['volte']) for k, x in non_err.items()},
        '4b_ricorrenti_non_nel_dizionario': ricorrenti[:300],
        '5_coerenza': coer, '6_script': sd, '6_script_conteggi': sd_n,
        '7_regole': regole, '7_esempi_regole': esempi, '7_stili': dict(stili.most_common()),
    }


# ---------------------------------------------------------------- rapporto
def testo(d):
    L = []
    w = L.append
    w('DIAGNOSI PER CLAUDE  (v%s, %s)' % (d['diagnosi'], d['data']))
    w('Profilo %s · origine %s · lingua %s · %s parole · %s paragrafi · %s note'
      % (d['profilo'], d['formato_origine'], d['lingua'], d['parole'], d['paragrafi'], d['note']))
    w('Anonimo: niente testo del libro, nomi propri nascosti (N7 = nome di 7 lettere), contesti con le sole')
    w('parole comuni (▢ = parola nascosta). Mandami il file .json (o questo .txt).')
    w('')

    def sezione(titolo, items, fmt):
        w('== %s  (%d)' % (titolo, len(items)))
        for it in items:
            w('   ' + fmt(it))
            for c in it.get('contesto', [])[:2]:
                w('        ' + c)
        w('')
    sezione('1. ERRORI CERTI, CORRETTI IN AUTOMATICO', d['1_certi'],
            lambda i: '%s → %s   [%s, %d×]' % (i['parola'], i['corretto'], i['errore'], i['volte']))
    sezione('2. ERRORI QUASI CERTI', d['2_quasi_certi'],
            lambda i: '%s → %s   [%s, %d×]' % (i['parola'], ' / '.join(i['proposte']) or '?', i['tipo'], i['volte']))
    sezione('3. DUBBI (più correzioni possibili, o nessuna)', d['3_dubbi'],
            lambda i: '%s → %s   [%d×]' % (i['parola'], ' / '.join(i['proposte']) or '(nessuna)', i['volte']))
    w('== 4. PROBABILMENTE NON ERRORI (dialetto, composte, forestierismi…)')
    for k, items in d['4_non_errori'].items():
        w('   %s (%d): %s' % (k, len(items), ', '.join('%s%s' % (i['parola'], ' ×%d' % i['volte'] if i['volte'] > 1 else '')
                                                 for i in items[:80])))
    r = d['4b_ricorrenti_non_nel_dizionario']
    w('   ricorrenti non nel dizionario (%d): %s' % (len(r), ', '.join('%s ×%d' % (i['parola'], i['volte']) for i in r[:120])))
    w('')
    w('== 5. COERENZA (stessa parola scritta in modi diversi)  (%d)' % len(d['5_coerenza']))
    for f in d['5_coerenza'][:80]:
        w('   %-18s %s' % (f['tipo'], ' · '.join('%s %d' % (x, n) for x, n in f['forme'])))
    w('')
    w('== 6. POSSIBILI ERRORI DELLO SCRIPT')
    if not d['6_script']:
        w('   nessuno trovato')
    for k, items in d['6_script'].items():
        w('   %s  (%d)' % (k, d['6_script_conteggi'][k]))
        for x in items[:8]:
            w('        ' + x)
    w('')
    w('== 7. STATISTICA')
    w('   stili: ' + ', '.join('%s %d' % kv for kv in d['7_stili'].items()))
    for k, rules in d['7_regole'].items():
        if rules:
            w('   %s: %s' % (k, '; '.join('%s %d' % kv for kv in rules.items())))
    return '\n'.join(L) + '\n'


def main(src, profile=None):
    if profile is None:
        pd = os.path.join(HERE, 'profili')
        cand = [os.path.join(pd, f) for f in sorted(os.listdir(pd)) if f.endswith('.json')]
        profile = next((c for c in cand if 'Dizionario' not in c), cand[0])
    d = analizza(src, profile)
    base = os.path.splitext(src)[0]
    with open(base + '_diagnosi.json', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    out = base + '_diagnosi.txt'
    with open(out, 'w', encoding='utf-8') as f:
        f.write(testo(d))
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--verifica']:
        print('ok')
        sys.exit(0)
    if not a or len(a) > 2:
        print(__doc__)
        sys.exit(1)
    print(main(os.path.abspath(a[0]), os.path.abspath(a[1]) if len(a) > 1 else None))
