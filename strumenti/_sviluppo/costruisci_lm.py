"""Costruisce dizionari/it_trigrammi.json.gz: modello a trigrammi di lettere dell'italiano, ricavato dal dizionario
Hunspell (radici + forme con un suffisso). Serve a scegliere, tra le correzioni possibili di un refuso, quella
che «suona» più italiana (espode → esplode e non esapode).   Uso:  python3 costruisci_lm.py dizionari"""
import sys, os, json, gzip, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import testo_check as T

folder = sys.argv[1] if len(sys.argv) > 1 else 'dizionari'
h = T.Hunspell(os.path.join(folder, 'it_IT.aff'), os.path.join(folder, 'it_IT.dic'))
by_flag = collections.defaultdict(list)
for add, lst in h.sfx.items():
    for a in lst:
        by_flag[a.flag].append(a)
tri, bi = collections.Counter(), collections.Counter()
n = 0
def feed(w):
    global n
    w = w.lower()
    if not w.isalpha() or len(w) < 3:
        return
    s = '^^' + w + '$'
    for i in range(len(s) - 2):
        tri[s[i:i + 3]] += 1
        bi[s[i:i + 2]] += 1
    n += 1
for stem, fls in h.words.items():
    feed(stem)
    seen = set()
    for fl in fls:
        for f in fl:
            for a in by_flag.get(f, ()):
                if a.strip and not stem.endswith(a.strip):
                    continue
                if a.cond and not a.cond.search(stem):
                    continue
                form = (stem[:len(stem) - len(a.strip)] if a.strip else stem) + a.add
                if form not in seen:
                    seen.add(form)
                    feed(form)
out = {'n': n, 'tri': dict(tri), 'bi': dict(bi)}
with gzip.open(os.path.join(folder, 'it_trigrammi.json.gz'), 'wt', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print(n, 'forme;', len(tri), 'trigrammi')
