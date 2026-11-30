#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pypdf", "pdfplumber"]
# ///
"""
Elenco correzioni – dalla bozza annotata dal cliente (o dall'editore) alla lista delle cose da fare.

Uso:  correzioni.py BOZZA_ANNOTATA.pdf

Legge i commenti messi sul PDF con Anteprima, Acrobat, Adobe Reader, Foxit, Edge, iPad…:
note, evidenziazioni, testo barrato, sottolineato, inserimenti (^), caselle di testo, disegni a mano.
Per evidenziato e barrato riporta anche le parole che coprono, e per ogni correzione la frase intorno,
così la si ritrova subito nel file impaginato con Trova.

Crea accanto al PDF:
  <nome>_correzioni.html   lista da spuntare (si apre nel browser, le spunte restano)
  <nome>_correzioni.txt    la stessa lista in testo, da girare o stampare
L'ultima riga stampata è il percorso del file HTML.
"""
import sys, os, re, html, json, datetime
from pypdf import PdfReader
import pdfplumber

VERSIONE = '1.0'
TIPI = {
    '/Text': 'Nota', '/FreeText': 'Testo', '/Highlight': 'Evidenziato', '/StrikeOut': 'Da togliere',
    '/Underline': 'Sottolineato', '/Squiggly': 'Sottolineato', '/Caret': 'Da inserire', '/Ink': 'Segno a mano',
    '/Square': 'Riquadro', '/Circle': 'Cerchio', '/Line': 'Linea', '/Polygon': 'Forma', '/PolyLine': 'Forma',
    '/Stamp': 'Timbro', '/FileAttachment': 'Allegato', '/Sound': 'Audio',
}
SKIP = {'/Link', '/Popup', '/Widget', '/PrinterMark', '/TrapNet', '/Watermark'}


def clean(s):
    s = (s or '').replace('\r', '\n').replace('\x00', '')
    return re.sub(r'[ \t]+', ' ', s).strip()


def quads(a):
    q = a.get('/QuadPoints')
    if not q:
        r = a.get('/Rect')
        return [tuple(float(v) for v in r)] if r else []
    q = [float(v) for v in q]
    out = []
    for i in range(0, len(q) - 7, 8):
        xs, ys = q[i:i + 8:2], q[i + 1:i + 8:2]
        out.append((min(xs), min(ys), max(xs), max(ys)))
    return out


def words_in(page, boxes, h):
    """Parole coperte dai riquadri (coordinate PDF, origine in basso) della pagina."""
    got = []
    for w in page['words']:
        cx, cy = (w['x0'] + w['x1']) / 2, h - (w['top'] + w['bottom']) / 2
        for x0, y0, x1, y1 in boxes:
            if x0 - 1 <= cx <= x1 + 1 and y0 - 1 <= cy <= y1 + 1:
                got.append(w)
                break
    return got


def context(page, boxes, h, span=10):
    """La frase intorno al punto annotato: qualche parola prima e dopo, sulla stessa pagina."""
    ws = page['words']
    if not ws or not boxes:
        return ''
    x0, y0, x1, y1 = boxes[0]
    cy = h - (y0 + y1) / 2
    best = min(range(len(ws)), key=lambda i: abs((ws[i]['top'] + ws[i]['bottom']) / 2 - cy) * 4 +
               abs((ws[i]['x0'] + ws[i]['x1']) / 2 - (x0 + x1) / 2))
    a, b = max(0, best - span), min(len(ws), best + span)
    return ' '.join(w['text'] for w in ws[a:b])


def read(path):
    r = PdfReader(path)
    pl = pdfplumber.open(path)
    pages = []
    for i, p in enumerate(pl.pages):
        pages.append({'words': p.extract_words(keep_blank_chars=False, use_text_flow=True), 'h': float(p.height)})
    items, replies = [], {}
    for pi, page in enumerate(r.pages):
        annots = page.get('/Annots') or []
        for ref in annots:
            try:
                a = ref.get_object()
            except Exception:
                continue
            sub = a.get('/Subtype')
            if sub in SKIP or sub is None:
                continue
            nm = a.get('/NM')
            irt = a.get('/IRT')
            text = clean(a.get('/Contents'))
            if irt is not None and a.get('/RT') != '/Group':
                # risposta a un altro commento: la attacco al suo
                try:
                    replies.setdefault(id(irt.get_object()), []).append((clean(a.get('/T')), text))
                except Exception:
                    pass
                continue
            boxes = quads(a)
            h = pages[pi]['h']
            covered = ' '.join(w['text'] for w in words_in(pages[pi], boxes, h)) \
                if sub in ('/Highlight', '/StrikeOut', '/Underline', '/Squiggly') else ''
            y = max(b[3] for b in boxes) if boxes else 0
            x = min(b[0] for b in boxes) if boxes else 0
            items.append({'page': pi + 1, 'type': TIPI.get(sub, sub.lstrip('/')), 'sub': sub, 'text': text,
                          'covered': covered, 'context': context(pages[pi], boxes, h), 'author': clean(a.get('/T')),
                          'date': clean(a.get('/M') or a.get('/CreationDate') or ''), 'y': -y, 'x': x,
                          'obj': id(a), 'group': id(irt.get_object()) if irt is not None else None})
    # «sostituisci» di Acrobat: barrato + inserimento raggruppati → una sola voce
    by_obj = {it['obj']: it for it in items}
    for it in list(items):
        if it['group'] and it['group'] in by_obj:
            main = by_obj[it['group']]
            if it['sub'] == '/Caret' or main['sub'] == '/Caret':
                strike = main if main['sub'] == '/StrikeOut' else it
                caret = it if strike is main else main
                strike['type'] = 'Da sostituire'
                strike['text'] = strike['text'] or caret['text']
                items.remove(caret)
    for it in items:
        it['replies'] = replies.get(it['obj'], [])
    items.sort(key=lambda it: (it['page'], it['y'], it['x']))
    return items, len(r.pages)


def what_to_do(it):
    t, c, txt = it['type'], it['covered'].strip(' ,.;:!?»”"'), it['text']
    if t == 'Da sostituire':
        return 'sostituisci «%s» con «%s»' % (c, txt) if c else 'sostituisci con «%s»' % txt
    if t == 'Da togliere':
        return 'togli «%s»' % c + (' – %s' % txt if txt else '')
    if t == 'Da inserire':
        return 'inserisci «%s»' % txt if txt else 'inserimento senza testo: guarda il segno sulla pagina'
    if t in ('Evidenziato', 'Sottolineato'):
        return ('«%s»: %s' % (c, txt)) if txt else 'controlla «%s» (evidenziato senza commento)' % c
    if t in ('Segno a mano', 'Riquadro', 'Cerchio', 'Linea', 'Forma'):
        return txt or 'segno a mano: guarda la pagina'
    return txt or '(nota vuota)'


def write(path, items, npages):
    base = os.path.splitext(path)[0]
    name = os.path.basename(path)
    pages = sorted({it['page'] for it in items})
    kinds = {}
    for it in items:
        kinds[it['type']] = kinds.get(it['type'], 0) + 1
    # ---- testo
    L = ['ELENCO CORREZIONI – %s' % name, '%d correzioni su %d pagine (di %d)' % (len(items), len(pages), npages),
         ', '.join('%s %d' % kv for kv in sorted(kinds.items(), key=lambda kv: -kv[1])), '']
    for n, it in enumerate(items, 1):
        L.append('[ ] %3d  pag. %-4d %-14s %s' % (n, it['page'], it['type'], what_to_do(it)))
        if it['context']:
            L.append('                          dove: …%s…' % it['context'])
        for who, rep in it['replies']:
            L.append('                          risposta%s: %s' % (' di ' + who if who else '', rep))
    L += ['', 'Per ritrovare il punto nel file impaginato: cerca (Trova) due o tre parole della riga «dove».',
          'Elenco correzioni %s' % VERSIONE]
    open(base + '_correzioni.txt', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    # ---- pagina HTML da spuntare
    rows = []
    for n, it in enumerate(items, 1):
        ctx = html.escape(it['context'])
        if it['covered'] and it['covered'] in it['context']:
            ctx = ctx.replace(html.escape(it['covered']), '<mark>%s</mark>' % html.escape(it['covered']), 1)
        reps = ''.join('<p class="rep">↳ %s%s</p>' % (html.escape(w + ': ') if w else '', html.escape(r))
                       for w, r in it['replies'])
        rows.append('<li data-k="%d"><label><input type="checkbox"><span class="n">%d</span></label>'
                    '<div><p class="what"><span class="pg">pag. %d</span><span class="tp t-%s">%s</span>%s</p>'
                    '<p class="ctx">…%s…</p>%s%s</div></li>'
                    % (n, n, it['page'], re.sub(r'\W', '', it['type']).lower(), html.escape(it['type']),
                       html.escape(what_to_do(it)), ctx,
                       ('<p class="who">%s</p>' % html.escape(it['author'])) if it['author'] else '', reps))
    key = re.sub(r'\W', '', name)[:40] + str(len(items))
    page = '''<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Correzioni – %(name)s</title><style>
:root{--bg:#f4f5f7;--card:#fff;--ink:#1d2329;--mut:#66707a;--line:#d9dde2;--acc:#2c4f8a;--ok:#2e6b47;--mark:#ffe58a}
@media (prefers-color-scheme:dark){:root{--bg:#15181c;--card:#1e2228;--ink:#e4e7eb;--mut:#9aa4af;--line:#323940;--acc:#93b2e6;--ok:#7cc49a;--mark:#6b5a12}}
body{background:var(--bg);color:var(--ink);font:15px/1.45 -apple-system,system-ui,sans-serif;margin:0;padding:24px 16px 60px}
.w{max-width:860px;margin:0 auto}h1{font:500 26px/1.2 Georgia,serif;margin:0 0 4px}.sub{color:var(--mut);margin:0 0 16px}
.bar{position:sticky;top:0;background:var(--bg);padding:8px 0;display:flex;gap:12px;align-items:center;flex-wrap:wrap;z-index:2}
.bar b{color:var(--acc)}button{font:inherit;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:6px;padding:4px 10px;cursor:pointer}
ol{list-style:none;padding:0;margin:0;display:grid;gap:8px}li{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px;display:flex;gap:12px}
li.done{opacity:.45}li.done .what{text-decoration:line-through}label{display:flex;flex-direction:column;align-items:center;gap:2px;cursor:pointer}
input{width:18px;height:18px;accent-color:var(--ok)}.n{font-size:11px;color:var(--mut)}li>div{min-width:0}
.what{margin:0;font-weight:500}.pg{font-variant-numeric:tabular-nums;color:var(--acc);margin-right:8px}.tp{font-size:11px;text-transform:uppercase;letter-spacing:.06em;border:1px solid var(--line);border-radius:99px;padding:1px 7px;margin-right:8px;color:var(--mut)}
.ctx{margin:4px 0 0;color:var(--mut);font-family:Georgia,serif}mark{background:var(--mark);color:inherit}.who,.rep{margin:4px 0 0;font-size:13px;color:var(--mut)}
.hide-done li.done{display:none}
</style></head><body><div class="w"><h1>Correzioni</h1><p class="sub">%(name)s · %(n)d correzioni su %(np)d pagine · %(date)s</p>
<div class="bar"><span><b id="c">0</b> di %(n)d fatte</span><button id="h">Nascondi le fatte</button>
<span class="sub" style="margin:0">Per ritrovare il punto nel file impaginato cerca due o tre parole della riga in grigio.</span></div>
<ol id="l">%(rows)s</ol></div><script>
(function(){var K='corr-%(key)s',s={};try{s=JSON.parse(localStorage.getItem(K)||'{}')}catch(e){}
var lis=[].slice.call(document.querySelectorAll('li'));function r(){var n=0;lis.forEach(function(li){var on=!!s[li.dataset.k];li.classList.toggle('done',on);li.querySelector('input').checked=on;if(on)n++});document.getElementById('c').textContent=n}
lis.forEach(function(li){li.querySelector('input').addEventListener('change',function(e){s[li.dataset.k]=e.target.checked;try{localStorage.setItem(K,JSON.stringify(s))}catch(x){}r()})});
document.getElementById('h').onclick=function(){document.getElementById('l').parentNode.classList.toggle('hide-done')};r()})();
</script></body></html>''' % {'name': html.escape(name), 'n': len(items), 'np': len(pages), 'rows': ''.join(rows),
                              'date': datetime.date.today().strftime('%d/%m/%Y'), 'key': key}
    out = base + '_correzioni.html'
    open(out, 'w', encoding='utf-8').write(page)
    return out


def main(args):
    pdfs = [a for a in args if a.lower().endswith('.pdf')]
    if not pdfs:
        sys.exit('Seleziona il PDF con i commenti.')
    out = None
    for p in pdfs:
        items, n = read(p)
        if not items:
            print('%s: nessun commento trovato.' % os.path.basename(p), file=sys.stderr)
            continue
        out = write(p, items, n)
    if not out:
        sys.exit('Nei PDF selezionati non ci sono commenti (note, evidenziazioni, barrati). Se il cliente ha scritto '
                 'le correzioni in un messaggio o in un documento, non sono dentro il PDF.')
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--verifica']:
        print('Elenco correzioni', VERSIONE)
        sys.exit(0)
    print(main(a))
