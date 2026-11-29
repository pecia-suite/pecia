"""Confronta gli stili del .docx prodotto con quelli del .docx di riferimento (uso interno)."""
import sys, re, difflib, collections, docx
def norm(s):
    s = s.replace('’', "'").replace('–', '-').replace('\n', ' ')
    return re.sub(r'\W+', ' ', s).strip().lower()
RENAME = {'Titoli (da guardare caso per caso)': 'Titoli', 'Corpo (primo paragrafo no indent)': 'Corpo (no indent)'}
def paras(path):
    d = docx.Document(path)
    return [(RENAME.get(p.style.name, p.style.name), p.text, norm(p.text)) for p in d.paragraphs if p.text.strip()]
out, ref = paras(sys.argv[1]), paras(sys.argv[2])
used = set(); ok = 0; rows = []
for i, (st, txt, n) in enumerate(out):
    best, bj = 0, None
    for j, (rs, rt, rn) in enumerate(ref):
        if j in used or abs(j - i) > 40: continue
        r = difflib.SequenceMatcher(None, n[:200], rn[:200]).ratio()
        if r > best: best, bj = r, j
    if bj is not None and best > 0.6:
        used.add(bj); rs = ref[bj][0]
        if rs == st: ok += 1
        else: rows.append((i, st, rs, txt[:70]))
    else:
        rows.append((i, st, '— (non nel riferimento)', txt[:70]))
print(f'paragrafi prodotti: {len(out)}  riferimento: {len(ref)}  stile uguale: {ok}')
for r in rows: print('  %3d  %-36s ≠ %-36s | %s' % (r[0], r[1][:36], r[2][:36], r[3]))
miss = [ref[j] for j in range(len(ref)) if j not in used]
print('nel riferimento ma non trovati:', len(miss))
for m in miss: print('     ', m[0], '|', m[1][:70])
