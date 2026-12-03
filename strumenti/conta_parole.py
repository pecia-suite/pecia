#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["lxml", "pillow", "pdfplumber", "pypdf"]
# ///
"""
Conta parole – i numeri per il preventivo, senza produrre il .docx pulito.

Uso:  conta_parole.py MANOSCRITTO.docx|.doc|.pdf [--scelte "chiave=valore<TAB>…"]
Scrive «<nome>_preventivo.txt» accanto al manoscritto. L'ultima riga stampata è il percorso del rapporto.

Legge anche i manoscritti in PDF (con testo selezionabile, non scansioni).
Contiene: parole come le conta Word (testo, note, totale) e dopo Pulisci, battute e cartelle editoriali,
capitoli, note, immagini (e quali sono troppo piccole), tabelle, pagine stimate in vari formati,
lo stato del manoscritto (revisioni e commenti già presenti, righe vuote, font diversi, refusi probabili)
e, se scrivi le tue tariffe nella finestra, il conto del preventivo.
"""
import sys, os, re, json, glob, zipfile, tempfile, shutil, collections, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pulisci
from condivisi.uscite import cartella_di as cartella_uscite

VERSIONE = '1.0'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
FORMATI = [('5 × 8 in', 127, 203.2), ('5,5 × 8,5 in', 139.7, 215.9), ('6 × 9 in', 152.4, 228.6),
           ('14 × 21 cm', 140, 210), ('A5 14,8 × 21 cm', 148, 210), ('17 × 24 cm', 170, 240)]


def word_like_count(texts):
    """parole come le conta Word: gruppi di caratteri separati da spazi, con almeno una lettera o cifra"""
    return sum(1 for t in texts for w in t.split() if re.search(r'\w', w))


def docx_facts(path):
    """quello che c'è nel file così com'è arrivato"""
    z = zipfile.ZipFile(path)
    from lxml import etree
    doc = etree.fromstring(z.read('word/document.xml'))
    f = {}

    def ptexts(root):
        out = []
        for p in root.iter(W + 'p'):
            parts = []
            for el in p.iter(W + 't', W + 'tab', W + 'br'):
                if any(a.tag == W + 'del' for a in el.iterancestors()):
                    continue
                parts.append(el.text or '' if el.tag == W + 't' else ' ')
            out.append(''.join(parts))
        return out

    body = ptexts(doc.find(W + 'body'))
    notes = []
    try:
        fx = etree.fromstring(z.read('word/footnotes.xml'))
        for fn in fx.findall(W + 'footnote'):
            if fn.get(W + 'type') is None:
                notes += ptexts(fn)
    except KeyError:
        pass
    f['body_texts'], f['note_texts'] = body, notes
    f['ins'] = len(doc.findall('.//' + W + 'ins'))
    f['del'] = len(doc.findall('.//' + W + 'del'))
    try:
        f['comments'] = len(etree.fromstring(z.read('word/comments.xml')).findall(W + 'comment'))
    except KeyError:
        f['comments'] = 0
    f['tables'] = len(doc.findall('.//' + W + 'tbl'))
    f['highlights'] = len(doc.findall('.//' + W + 'highlight'))
    f['empty_paras'] = sum(1 for t in body if not t.strip())
    f['page_breaks'] = len([b for b in doc.iter(W + 'br') if b.get(W + 'type') == 'page'])
    f['tabs_or_spaces_indent'] = sum(1 for t in body if re.match(r'^(\t| {2,})', t))
    fonts, sizes = collections.Counter(), collections.Counter()
    for r in doc.iter(W + 'r'):
        rf = r.find(W + 'rPr/' + W + 'rFonts')
        if rf is not None and rf.get(W + 'ascii'):
            fonts[rf.get(W + 'ascii')] += 1
        sz = r.find(W + 'rPr/' + W + 'sz')
        if sz is not None:
            sizes[int(sz.get(W + 'val', '0')) / 2] += 1
    f['fonts'], f['sizes'] = fonts, sizes
    return f


def pdf_facts(path):
    """manoscritto in PDF: letto come lo legge Pulisci (testo, note, corsivi), più i dati del PDF"""
    import da_pdf
    m = da_pdf.PdfManuscript(path, pulisci)
    body, _ = m.body_paragraphs()
    notes = m.footnote_paragraphs()
    f = {'body_texts': [pulisci.spaced(p) for p in body],
         'note_texts': [pulisci.spaced(q) for ps in notes.values() for q in ps],
         'ins': 0, 'del': 0, 'comments': 0, 'tables': 0, 'highlights': 0, 'page_breaks': 0,
         'tabs_or_spaces_indent': 0, 'pdf_pages': len(m.pages)}
    f['empty_paras'] = 0
    fonts, sizes = collections.Counter(), collections.Counter()
    for pg in m.pages:
        for w in pg['words']:
            name = re.sub(r'^[A-Z]{6}\+', '', w.get('fontname', ''))
            fonts[re.split(r'[-,]', name)[0]] += 1
            sizes[round(w['size'] * 2) / 2] += 1
    f['fonts'], f['sizes'] = fonts, sizes
    return f


def image_check(folder, profile):
    """immagini estratte: quante sono troppo piccole per stamparle a piena gabbia"""
    try:
        from PIL import Image
    except ImportError:
        return None
    cfg = {'gabbia_mm': [101, 159], 'dpi': 300, 'dpi_minimo': 200}
    cfg.update(profile.get('immagini', {}))
    gw, gh = cfg['gabbia_mm']
    out = []
    for fpath in sorted(glob.glob(os.path.join(folder, '*'))):
        try:
            w, h = Image.open(fpath).size
        except Exception:
            continue
        dpi = max(w / (gw / 25.4), h / (gh / 25.4))
        out.append((os.path.basename(fpath), w, h, dpi))
    return out


def window_spec():
    spec = pulisci.window_spec()
    righe = [{'tipo': 'sezione', 'etichetta': 'Libro'}]
    righe += [r for r in spec['righe'] if r.get('chiave') in ('profilo', 'convenzione')]
    righe += [
        {'tipo': 'sezione', 'etichetta': 'Tariffe (facoltative)'},
        {'etichetta': '€ per 1000 parole', 'tipo': 'campo', 'chiave': 'tariffa_parole', 'suggerimento': 'facoltativo',
         'aiuto': 'Se le scrivi, il rapporto fa anche il conto del preventivo'},
        {'etichetta': '€ per pagina', 'tipo': 'campo', 'chiave': 'tariffa_pagina', 'suggerimento': 'facoltativo'},
        {'etichetta': '€ per immagine', 'tipo': 'campo', 'chiave': 'tariffa_immagine', 'suggerimento': 'facoltativo'},
        {'etichetta': '€ per tabella', 'tipo': 'campo', 'chiave': 'tariffa_tabella', 'suggerimento': 'facoltativo'},
        {'tipo': 'sezione', 'etichetta': 'Stima delle pagine'},
        {'etichetta': 'Formato per il conto', 'tipo': 'popup', 'chiave': 'formato_conto',
         'voci': [['template', 'Quello del template']] + [[n, n] for n, _, _ in FORMATI]},
    ]
    return {'titolo': 'Conta parole', 'bottone': 'Conta', 'righe': righe,
            'testo': 'Numeri per il preventivo: nessun file viene modificato o creato, tranne il rapporto.'}


def money(x):
    return ('%.2f' % x).replace('.', ',') + ' €'


def num(x):
    return '{:,}'.format(int(round(x))).replace(',', '.')


def main(src, scelte):
    src = os.path.abspath(src)
    R = ['CONTA PAROLE – per il preventivo', 'Manoscritto: %s' % os.path.basename(src),
         'Data: %s' % datetime.date.today().strftime('%d/%m/%Y'), '']
    out_path = os.path.join(cartella_uscite(src), os.path.splitext(os.path.basename(src))[0] + '_preventivo.txt')
    tariffe = {}
    for k in ('tariffa_parole', 'tariffa_pagina', 'tariffa_immagine', 'tariffa_tabella'):
        v = (scelte.get(k) or '').replace('€', '').replace(',', '.').strip()
        try:
            tariffe[k] = float(v) if v else None
        except ValueError:
            tariffe[k] = None

    pdir = pulisci.profiles_dir()
    profs = sorted(glob.glob(os.path.join(pdir, '*.json')))
    prof = os.path.join(pdir, scelte['profilo'] + '.json') if scelte.get('profilo') else (profs[0] if profs else None)
    if not prof or not os.path.exists(prof):
        sys.exit('Nessun profilo trovato in %s' % pdir)
    work = tempfile.mkdtemp(prefix='conta_')
    try:
        if src.lower().endswith('.pdf'):
            facts, conv = pdf_facts(src), '.pdf'
        else:
            docx, conv = pulisci.convert_if_needed(src, work)
            facts = docx_facts(docx)
        # Pulisci per intero, ma in una cartella temporanea che poi si butta
        pulisci.main(src, prof, os.path.join(work, 'out'), dict(scelte, ortografia='rapporto'))
        v = pulisci.ULTIMO
        imgs = image_check(os.path.join(work, 'out', 'immagini'), v['profile'])
    finally:
        pass
    body_w = word_like_count(facts['body_texts'])
    note_w = word_like_count(facts['note_texts'])
    chars_body = sum(len(t) for t in facts['body_texts'])
    chars_notes = sum(len(t) for t in facts['note_texts'])
    styled = v['styled']
    styles = collections.Counter(p.style for p in styled)
    titles = styles.get('titolo', 0)
    log = v['log']

    # dopo Pulisci, contate allo stesso modo di Word (così i due numeri si confrontano)
    after_body = word_like_count([pulisci.spaced(p) for p in styled if 'img' not in p.flags])
    after_notes = word_like_count([pulisci.spaced(q) for old in v['note_order'] for q in v['notes'].get(old, [])])
    R.insert(3, 'Template: %s · Convenzione: %s' % (v['profile'].get('nome', ''), v['profile'].get('_convenzione_nome', '')))
    R.append('== PAROLE (contate come fa Word)')
    R.append('   Manoscritto così com’è:  testo %s · note %s · totale %s' % (num(body_w), num(note_w), num(body_w + note_w)))
    R.append('   Dopo Pulisci:            testo %s · note %s · totale %s%s'
             % (num(after_body), num(after_notes), num(after_body + after_notes),
                '' if after_body + after_notes == body_w + note_w else
                '  (%+d: parole spezzate a mano riunite, spazi e segni sistemati)' % (after_body + after_notes - body_w - note_w)))
    cart = (chars_body + chars_notes) / 1800
    R.append('   Battute spazi inclusi:   %s (testo %s, note %s) = %s cartelle da 1800 battute'
             % (num(chars_body + chars_notes), num(chars_body), num(chars_notes), ('%.1f' % cart).replace('.', ',')))
    R.append('')
    R.append('== CONTENUTO')
    R.append('   titoli e capitoli: %d · paragrafi: %d · note: %d · tabelle: %d'
             % (titles, sum(1 for p in styled if 'img' not in p.flags), len(v['note_order']), facts['tables']))
    special = [(k, styles[k]) for k in ('citazione', 'trascrizione', 'didascalia', 'bibliografia', 'dediche', 'firma')
               if styles.get(k)]
    if special:
        names = v['profile']['stili']
        R.append('   elementi particolari: ' + ', '.join('%s %d' % (names.get(k, k), n) for k, n in special))
    if imgs is not None:
        small = [i for i in imgs if i[3] < 200]
        R.append('   immagini: %d%s' % (len(imgs), (' – %d troppo piccole per la piena gabbia (sotto i 200 dpi): %s'
                                                     % (len(small), ', '.join(i[0] for i in small[:12]))) if small else ''))
    R.append('')

    R.append('== PAGINE STIMATE')
    parts, total, cfg = pulisci.estimate_parts(v)
    est_pages = None
    if parts:
        R.append('   Con il template «%s» (%s): circa %d pagine' % (v['profile'].get('nome', ''), cfg.get('riferimento', ''),
                                                                     round(total)))
        ref_w, ref_h = cfg.get('formato_mm', [140, 210])
        fixed = sum(x for name, x in parts if name.startswith(('aperture', 'pagine fisse')))
        scalable = total - fixed
        R.append('   In altri formati (stesso corpo del testo, indicativo):')
        for name, w_, h_ in FORMATI:
            pages = scalable * (ref_w * ref_h) / (w_ * h_) + fixed
            R.append('      %-18s circa %d pagine' % (name, round(pages)))
            if scelte.get('formato_conto') == name:
                est_pages = pages
        if est_pages is None:
            est_pages = total
    else:
        R.append('   Il profilo non ha i dati per la stima delle pagine.')
    R.append('')

    R.append('== STATO DEL MANOSCRITTO (quanto lavoro di pulizia serve)')
    rows = []
    if conv == '.pdf':
        rows.append('arrivato in PDF (%d pagine): letto direttamente; righe vuote, tab e revisioni nel PDF non si vedono'
                    % facts['pdf_pages'])
    elif conv:
        rows.append('arrivato in formato %s (convertito per il conteggio)' % conv)
    if facts['ins'] or facts['del']:
        rows.append('revisioni non accettate nel file: %d inserimenti, %d cancellazioni' % (facts['ins'], facts['del']))
    if facts['comments']:
        rows.append('commenti già presenti nel file: %d' % facts['comments'])
    if facts['highlights']:
        rows.append('parti evidenziate: %d' % facts['highlights'])
    if facts['empty_paras']:
        rows.append('righe vuote usate per fare spazio: %d' % facts['empty_paras'])
    if facts['page_breaks']:
        rows.append('salti pagina inseriti a mano: %d' % facts['page_breaks'])
    if facts['tabs_or_spaces_indent']:
        rows.append('paragrafi rientrati con tab o spazi: %d' % facts['tabs_or_spaces_indent'])
    if len(facts['fonts']) > 2:
        rows.append('font diversi: %d (%s)' % (len(facts['fonts']), ', '.join(f for f, _ in facts['fonts'].most_common(6))))
    if len(facts['sizes']) > 4:
        rows.append('corpi del carattere diversi: %d' % len(facts['sizes']))
    rows.append('correzioni sicure che Pulisci farebbe: %d · revisioni da proporre: %d · dubbi da segnalare: %d'
                % (sum(log.direct.values()), sum(log.rev.values()), sum(log.com.values())))
    tr = v.get('text_res') or {}
    if tr.get('sospette') or tr.get('coerenza'):
        rows.append('parole non nel dizionario (refusi probabili): %d · parole scritte in modi diversi: %d'
                    % (len(tr.get('sospette') or []), len(tr.get('coerenza') or [])))
    if tr.get('varianti'):
        va = tr['varianti']
        es = ', '.join('%s→%s' % (x['word'], x['suggest']) if x.get('suggest') else x['word'] for x in va[:4])
        rows.append('parole in grafia %s in un testo %s: %d (es. %s)'
                    % (va[0]['tipo'], 'britannico' if va[0]['tipo'] == 'americana' else 'americano', len(va), es))
    R += ['   ' + x for x in rows]
    R.append('')

    if any(t for t in tariffe.values()):
        R.append('== PREVENTIVO (con le tariffe scritte nella finestra)')
        tot = 0
        words_q = after_body + after_notes
        if tariffe['tariffa_parole']:
            x = words_q / 1000 * tariffe['tariffa_parole']
            tot += x
            R.append('   %s parole × %s ogni 1000 = %s' % (num(words_q), money(tariffe['tariffa_parole']), money(x)))
        if tariffe['tariffa_pagina'] and est_pages:
            x = round(est_pages) * tariffe['tariffa_pagina']
            tot += x
            R.append('   circa %d pagine × %s = %s' % (round(est_pages), money(tariffe['tariffa_pagina']), money(x)))
        if tariffe['tariffa_immagine'] and imgs:
            x = len(imgs) * tariffe['tariffa_immagine']
            tot += x
            R.append('   %d immagini × %s = %s' % (len(imgs), money(tariffe['tariffa_immagine']), money(x)))
        if tariffe['tariffa_tabella'] and facts['tables']:
            x = facts['tables'] * tariffe['tariffa_tabella']
            tot += x
            R.append('   %d tabelle × %s = %s' % (facts['tables'], money(tariffe['tariffa_tabella']), money(x)))
        R.append('   TOTALE: %s' % money(tot))
        R.append('')
    R.append('Il manoscritto non è stato modificato. Conta parole %s' % VERSIONE)
    shutil.rmtree(work, ignore_errors=True)
    open(out_path, 'w', encoding='utf-8').write('\n'.join(R) + '\n')
    return out_path


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--verifica']:
        print('Conta parole', VERSIONE)
        sys.exit(0)
    if args == ['--spec']:
        print(json.dumps(window_spec(), ensure_ascii=False))
        sys.exit(0)
    scelte = {}
    if '--scelte' in args:
        i = args.index('--scelte')
        scelte = pulisci.parse_scelte(args[i + 1] if i + 1 < len(args) else '')
        args = args[:i] + args[i + 2:]
    files = [a for a in args if a.lower().endswith(('.docx', '.doc', '.pdf', '.odt', '.rtf'))]
    if not files:
        sys.exit('Seleziona il manoscritto (.docx, .doc o .pdf).')
    for f in files:
        print(main(f, scelte))
