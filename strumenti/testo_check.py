"""
testo_check – controllo ortografico (dizionari Hunspell di LibreOffice) e di coerenza interna.
Usato da pulisci.py e controlla_pdf.py; nessuna dipendenza esterna.

  diz = Dizionari(cartella)              # carica *.aff/*.dic quando servono
  diz.known('parola', 'it_IT')
  trovati = ortografia(paragrafi, diz, 'it_IT')     # paragrafi: [(testo, posizione_qualsiasi)]
  coppie  = coerenza(paragrafi, diz, 'it_IT')
"""
import os, re, glob, collections, unicodedata

LETTERS = 'A-Za-zÀ-ÖØ-öø-ÿĀ-žḀ-ỿ'
WORD_RE = re.compile(r"[%s]+(?:[’'ʼ][%s]+)*" % (LETTERS, LETTERS))
APOS = "’'ʼ"


def strip_accents(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))


# ---------------------------------------------------------------- Hunspell essenziale
class Affix:
    __slots__ = ('flag', 'strip', 'add', 'cond', 'cont', 'cross')

    def __init__(self, flag, strip, add, cond, cont, cross, suffix):
        self.flag, self.strip, self.add, self.cont, self.cross = flag, strip, add, cont, cross
        if cond in ('.', ''):
            self.cond = None
        else:
            self.cond = re.compile((cond + '$') if suffix else ('^' + cond))


class Hunspell:
    """Basta per dire se una parola esiste: prefissi e suffissi (anche due suffissi di fila), prodotto
    incrociato prefisso+suffisso, NEEDAFFIX, FORBIDDENWORD, ONLYINCOMPOUND, ICONV, IGNORE.
    Le parole composte (COMPOUNDRULE) non sono gestite: qualche falso allarme in più."""

    def __init__(self, aff_path, dic_path):
        raw = open(aff_path, 'rb').read()
        m = re.search(rb'^SET\s+(\S+)', raw, re.M)
        enc = (m.group(1).decode() if m else 'ISO8859-1').replace('UTF8', 'UTF-8')
        try:
            text = raw.decode(enc)
        except (LookupError, UnicodeDecodeError):
            enc = 'latin-1'
            text = raw.decode(enc)
        self.flagmode = 'char'
        self.needaffix = self.forbidden = self.onlyincompound = None
        self.iconv, self.ignore = [], ''
        self.sfx, self.pfx = collections.defaultdict(list), collections.defaultdict(list)
        headers = {}
        for line in text.splitlines():
            line = line.split('#', 1)[0].rstrip() if not line.startswith(('SFX', 'PFX')) else line.rstrip()
            parts = line.split()
            if not parts:
                continue
            key = parts[0]
            if key == 'FLAG' and len(parts) > 1:
                self.flagmode = parts[1].lower()
            elif key == 'NEEDAFFIX' and len(parts) > 1:
                self.needaffix = parts[1]
            elif key == 'FORBIDDENWORD' and len(parts) > 1:
                self.forbidden = parts[1]
            elif key == 'ONLYINCOMPOUND' and len(parts) > 1:
                self.onlyincompound = parts[1]
            elif key == 'IGNORE' and len(parts) > 1:
                self.ignore = parts[1]
            elif key == 'ICONV' and len(parts) == 3:
                self.iconv.append((parts[1], parts[2]))
            elif key in ('SFX', 'PFX') and len(parts) >= 4:
                flag = parts[1]
                if (key, flag) not in headers and len(parts) == 4 and parts[3].isdigit():
                    headers[(key, flag)] = parts[2] == 'Y'
                    continue
                if len(parts) < 5:
                    continue
                strip = '' if parts[2] == '0' else parts[2]
                add, _, cont = parts[3].partition('/')
                add = '' if add == '0' else add
                aff = Affix(flag, strip, add, parts[4], set(self.flags(cont)) if cont else set(),
                            headers.get((key, flag), False), key == 'SFX')
                (self.sfx if key == 'SFX' else self.pfx)[add].append(aff)
        self.maxs = max((len(a) for a in self.sfx), default=0)
        self.maxp = max((len(a) for a in self.pfx), default=0)
        # .dic
        self.words = collections.defaultdict(list)
        draw = open(dic_path, 'rb').read()
        try:
            dtext = draw.decode(enc)
        except UnicodeDecodeError:
            dtext = draw.decode('latin-1')
        for i, line in enumerate(dtext.splitlines()):
            if i == 0 and line.strip().isdigit():
                continue
            line = line.strip()
            if not line or line.startswith(('#', '/')):
                continue
            line = re.split(r'\s', line, 1)[0]
            m = re.match(r'((?:[^/\\]|\\.)+)(?:/(\S*))?$', line)
            if not m:
                continue
            word = m.group(1).replace('\\/', '/')
            self.words[word].append(frozenset(self.flags(m.group(2) or '')))

    def flags(self, s):
        if not s:
            return []
        if self.flagmode == 'long':
            return [s[i:i + 2] for i in range(0, len(s), 2)]
        if self.flagmode == 'num':
            return [x for x in s.split(',') if x]
        return list(s)

    def _ok_entry(self, fl, need_affix_done):
        if self.forbidden and self.forbidden in fl:
            return False
        if self.onlyincompound and self.onlyincompound in fl:
            return False
        if self.needaffix and self.needaffix in fl and not need_affix_done:
            return False
        return True

    def _has(self, stem, flag, extra=None):
        for fl in self.words.get(stem, ()):
            if flag in fl and (extra is None or extra in fl) and self._ok_entry(fl, True):
                return True
        return False

    def _suffix_forms(self, word):
        """(stem, affisso) possibili togliendo un suffisso"""
        n = len(word)
        for k in range(0, min(self.maxs, n - 1) + 1):
            add = word[n - k:] if k else ''
            for a in self.sfx.get(add, ()):
                stem = word[:n - k] + a.strip
                if not stem or (a.cond and not a.cond.search(stem)):
                    continue
                yield stem, a

    def _check_suffix(self, word, pfx=None):
        for stem, a in self._suffix_forms(word):
            if pfx is not None and not (a.cross and pfx.cross):
                continue
            if self._has(stem, a.flag, pfx.flag if pfx else None):
                return True
            # due suffissi: il primo deve ammettere il secondo nella sua classe di continuazione
            if pfx is None:
                for stem2, a2 in self._suffix_forms(stem):
                    if a.flag in a2.cont and self._has(stem2, a2.flag):
                        return True
            # parola del dizionario con NEEDAFFIX, resa valida da questo suffisso
        return False

    def _check(self, word):
        for fl in self.words.get(word, ()):
            if self._ok_entry(fl, False):
                return True
        if self._check_suffix(word):
            return True
        n = len(word)
        for k in range(1, min(self.maxp, n - 1) + 1):
            for a in self.pfx.get(word[:k], ()):
                stem = a.strip + word[k:]
                if a.cond and not a.cond.search(stem):
                    continue
                if self._has(stem, a.flag) or self._check_suffix(stem, a):
                    return True
        for a in self.pfx.get('', ()):  # prefissi che tolgono solo lettere
            stem = a.strip + word
            if (not a.cond or a.cond.search(stem)) and self._has(stem, a.flag):
                return True
        return False

    def known(self, word):
        for a, b in self.iconv:
            word = word.replace(a, b)
        if self.ignore:
            word = ''.join(c for c in word if c not in self.ignore)
        if self._check(word):
            return True
        if word[:1].isupper():
            low = word[0].lower() + word[1:]
            if word.isupper() and len(word) > 1:
                cap = word[0] + word[1:].lower()
                if self._check(cap) or self._check(word.lower()):
                    return True
            elif self._check(low):
                return True
        return False


class Dizionari:
    """Dizionari *.aff/*.dic di una cartella, caricati alla prima richiesta."""

    def __init__(self, folder):
        self.paths = {}
        if folder and os.path.isdir(folder):
            for aff in glob.glob(os.path.join(folder, '*.aff')):
                code = os.path.splitext(os.path.basename(aff))[0]
                dic = os.path.splitext(aff)[0] + '.dic'
                if os.path.exists(dic):
                    self.paths[code] = (aff, dic)
        self.loaded = {}
        self.cache = {}
        self.folder = folder
        self._lig = None
        self.liguri_visti = set()      # parole riconosciute come genovese dall'ultima ortografia()
        # parole da non segnalare mai (una per riga): nomi, termini, dialetto
        self.personal = set()
        # Pecia: anche le parole dell'utente, in una cartella sua (PECIA_PAROLE) che gli aggiornamenti non toccano
        extra = os.environ.get('PECIA_PAROLE', '')
        files = glob.glob(os.path.join(folder, '*.txt')) if folder and os.path.isdir(folder) else []
        if extra and os.path.isdir(extra):
            files += glob.glob(os.path.join(extra, '*.txt'))
        for f in files:
            for line in open(f, encoding='utf-8', errors='replace'):
                w = line.split('#', 1)[0].strip()
                if w:
                    self.personal.add(w)
                    self.personal.add(w.lower())

    def langs(self):
        return sorted(self.paths)

    def ligure(self):
        """Elenco delle forme genovesi (dizionari/ligure/*.txt.gz), caricato la prima volta che serve."""
        if self._lig is None:
            self._lig = Ligure(self.folder)
        return self._lig

    def has(self, code):
        return code in self.paths

    def get(self, code):
        if code not in self.loaded:
            self.loaded[code] = Hunspell(*self.paths[code]) if code in self.paths else None
        return self.loaded[code]

    def known(self, word, code):
        if word in self.personal or word.lower() in self.personal:
            return True
        key = (word, code)
        if key not in self.cache:
            h = self.get(code)
            self.cache[key] = h.known(word) if h else True
        return self.cache[key]


def guess_lang(paragraphs, diz, default='it_IT'):
    """La lingua principale del testo: il dizionario che riconosce più parole."""
    langs = diz.langs()
    if not langs:
        return default
    words = [w for t, _ in paragraphs for w in WORD_RE.findall(t) if w.islower() and len(w) >= 3]
    step = max(1, len(words) // 400)
    sample = words[::step][:400]
    if not sample:
        return default if default in langs else langs[0]
    score = {c: sum(diz.known(w, c) for w in sample) for c in langs}
    best = max(score, key=score.get)
    return default if default in langs and score[default] >= score[best] * 0.97 else best


def lang_code(lingua):
    """it-IT → it_IT"""
    return (lingua or 'it_IT').replace('-', '_')


# ---------------------------------------------------------------- parole del testo
ROMAN = re.compile(r'^[IVXLCDM]+$')


class Tok:
    __slots__ = ('text', 'start', 'end', 'par', 'loc', 'sentence_start', 'elided')

    def __init__(self, text, start, end, par, loc, sentence_start, elided):
        self.text, self.start, self.end, self.par, self.loc = text, start, end, par, loc
        self.sentence_start, self.elided = sentence_start, elided


ABBREV = {'cit', 'op', 'pp', 'p', 'pag', 'pagg', 'vol', 'voll', 'n', 'nn', 'ecc', 'cfr', 'sig', 'sigg', 'dott',
          'prof', 'cap', 'capp', 's', 'ss', 'sgg', 'segg', 'ed', 'eds', 'trad', 'ivi', 'ibid', 'id', 'fig', 'figg',
          'tav', 'tavv', 'ca', 'sec', 'secc', 'ms', 'mss', 'f', 'ff', 'c', 'cc', 'r', 'v', 'es', 'dr', 'mr', 'st',
          'gen', 'col', 'magg', 'ten', 'avv', 'ing', 'on', 'mons', 'don', 'fr', 'vs', 'cf', 'art', 'artt', 'lett'}
URL_RE = re.compile(r'(?:https?://|www\.)\S+|\S+@\S+|\S+\.(?:com|it|org|net|eu|edu|gov|info)(?:/\S*)?', re.I)


def tokenize(paragraphs):
    """paragraphs: [(testo, loc)] → lista di Tok (le parole con l'apostrofo sono divise: dell’|Ottocento).
    Salta indirizzi web e abbreviazioni («pagg.», «op. cit.»)."""
    toks = []
    for pi, (text, loc) in enumerate(paragraphs):
        urls = [(u.start(), u.end()) for u in URL_RE.finditer(text)]
        for m in WORD_RE.finditer(text):
            if any(a <= m.start() < b for a, b in urls):
                continue
            if text[m.end():m.end() + 1] == '.' and (m.group(0).lower() in ABBREV or len(m.group(0)) == 1):
                continue
            before = text[:m.start()].rstrip('  “«"(—–-')
            sent = before == '' or before[-1] in '!?…:'
            if before.endswith('.'):
                prev = re.search(r'([%s]+)\.$' % LETTERS, before)
                # dopo un'iniziale («Pablo E. Arguindeguy») o un'abbreviazione non comincia una frase
                sent = not (prev and (len(prev.group(1)) == 1 or prev.group(1).lower() in ABBREV))
            parts = re.split('([%s])' % APOS, m.group(0))
            pos = m.start()
            for k in range(0, len(parts), 2):
                w = parts[k]
                elided = k + 1 < len(parts)  # seguita da apostrofo: «dell’», «l’», «po’»
                toks.append(Tok(w, pos, pos + len(w), pi, loc, sent and k == 0, elided))
                pos += len(w) + (1 if elided else 0)
    return toks


def para_lang(words, diz, base, others):
    """La lingua del paragrafo: quella che riconosce più parole (serve per citazioni e bibliografia straniere)."""
    sample = [w for w in words if len(w) >= 3 and w.islower()][:60]
    if len(sample) < 4 or not others:
        return base
    score = {c: sum(diz.known(w, c) for w in sample) for c in [base] + others}
    best = max(score, key=score.get)
    return best if score[best] > score[base] + 0.2 * len(sample) else base


# ---------------------------------------------------------------- ortografia
ALPHA_IT = 'abcdefghijklmnopqrstuvwxyzàèéìòù'


def suggest(word, ok, limit=3, freq=None):
    """Parole del dizionario a una lettera di distanza (lettera in più, in meno, cambiata o scambiata).
    Con freq (parole del testo → volte) mette prima quelle che l'autore usa davvero (bamini → bambini)."""
    w = word.lower()
    cands = []
    for i in range(len(w) + 1):
        for c in ALPHA_IT:
            cands.append(w[:i] + c + w[i:])
        if i < len(w):
            cands.append(w[:i] + w[i + 1:])
            for c in ALPHA_IT:
                if c != w[i]:
                    cands.append(w[:i] + c + w[i + 1:])
            if i + 1 < len(w):
                cands.append(w[:i] + w[i + 1] + w[i] + w[i + 2:])
    found = [c for c in dict.fromkeys(cands) if c and ok(c)]
    if freq:
        found.sort(key=lambda c: -freq.get(c, 0))   # sort stabile: a parità resta l'ordine di prima
    return [c if not word[:1].isupper() else c[:1].upper() + c[1:] for c in found[:limit]]


# ---------------------------------------------------------------- correzione automatica dei refusi evidenti
import math, gzip, json

_KEYB = ['qwertyuiop', 'asdfghjkl', 'zxcvbnm']
KEY_NEIGH = {}
for _r, _row in enumerate(_KEYB):
    for _i, _c in enumerate(_row):
        _n = set()
        for _dr in (-1, 0, 1):
            if 0 <= _r + _dr < 3:
                for _di in (-1, 0, 1):
                    j = _i + _di + (1 if _dr == 1 else 0) - (1 if _dr == -1 else 0) * 0
                    rr = _KEYB[_r + _dr]
                    if 0 <= _i + _di < len(rr) and (_dr or _di):
                        _n.add(rr[_i + _di])
        KEY_NEIGH[_c] = _n
PHON_PAIRS = {frozenset(p) for p in ('td', 'pb', 'cg', 'sz', 'fv', 'mn', 'lr', 'ei', 'ou', 'ae', 'qc', 'kc', 'jg', 'cq')}


class LM:
    """Trigrammi di lettere dell'italiano (dizionari/it_trigrammi.json.gz): log-probabilità di una parola."""

    def __init__(self, folder):
        self.ok = False
        p = os.path.join(folder or '', 'it_trigrammi.json.gz')
        try:
            with gzip.open(p, 'rt', encoding='utf-8') as f:
                d = json.load(f)
            self.tri, self.bi = d['tri'], d['bi']
            self.ok = True
        except Exception:
            self.tri, self.bi = {}, {}
        self.V = 40.0
        self.gf = {}
        try:     # frequenze dell'italiano parlato/scritto (it_frequenze.json.gz): aiuta a scegliere tra candidate
            with gzip.open(os.path.join(folder or '', 'it_frequenze.json.gz'), 'rt', encoding='utf-8') as f:
                self.gf = json.load(f)
        except Exception:
            pass

    def logp(self, w):
        if not self.ok:
            return 0.0
        s = '^^' + w.lower() + '$'
        tot = 0.0
        for i in range(len(s) - 2):
            t = s[i:i + 3]
            tot += math.log((self.tri.get(t, 0) + 0.05) / (self.bi.get(t[:2], 0) + 0.05 * self.V))
        return tot


def edit_kind(typo, cand):
    """Come si passa dalla cand (giusta) al refuso (typo): (tipo, posizione, prior log)."""
    t, c = typo.lower(), cand.lower()
    if len(t) == len(c):
        diff = [i for i in range(len(t)) if t[i] != c[i]]
        if len(diff) == 2 and diff[1] == diff[0] + 1 and t[diff[0]] == c[diff[1]] and t[diff[1]] == c[diff[0]]:
            return 'scambio', diff[0], -1.4
        if len(diff) == 1:
            i = diff[0]
            if t[i] in KEY_NEIGH.get(c[i], ()):
                return 'tasto vicino', i, -1.8
            if frozenset((t[i], c[i])) in PHON_PAIRS:
                return 'suono simile', i, -2.0
            if strip_accents(t[i]) == strip_accents(c[i]):
                return 'accento', i, -0.5
            return 'altra lettera', i, -3.8
    elif len(t) == len(c) - 1:       # nel refuso manca una lettera
        for i in range(len(c)):
            if c[:i] + c[i + 1:] == t:
                dbl = (i > 0 and c[i] == c[i - 1]) or (i + 1 < len(c) and c[i] == c[i + 1])
                return 'lettera mancante', i, (-0.8 if dbl else -1.6)
    elif len(t) == len(c) + 1:       # nel refuso c'è una lettera in più
        for i in range(len(t)):
            if t[:i] + t[i + 1:] == c:
                dbl = (i > 0 and t[i] == t[i - 1]) or (i + 1 < len(t) and t[i] == t[i + 1])
                near = (i > 0 and t[i] in KEY_NEIGH.get(t[i - 1], ())) or (i + 1 < len(t) and t[i] in KEY_NEIGH.get(t[i + 1], ()))
                return 'lettera in più', i, (-0.8 if dbl else (-2.0 if near else -3.0))
    return 'altro', 0, -6.0


GF_W, GF_ATT = 0.35, 300


def auto_fix(word, ok, lm, freq=None, margin=3.0, per_char=2.3, min_gain=-99.0):
    """(correzione, motivo) se il refuso è evidente, altrimenti None.
    Candidate: parole note a una lettera di distanza. Punteggio = «suona italiano» (trigrammi di lettere,
    normalizzato per la lunghezza) + tipo di errore (lettera mancante o doppia, tasto vicino…) + parole che
    l'autore usa davvero nel testo. Si corregge solo se la prima è nettamente avanti alle altre; se la
    differenza è soltanto nell'ultima lettera (desinenza: cartolino/cartolina) è ambiguo e non si tocca."""
    w = word.lower()
    if len(w) < 5 or not lm or not lm.ok:
        return None
    sc, ambigua = [], False
    for c in suggest(w, ok, limit=60, freq=None):
        c = c.lower()
        if c == w:
            continue
        kind, pos, prior = edit_kind(w, c)
        if kind == 'altro':
            continue
        if kind == 'lettera mancante' and pos and w[pos - 1:pos + 1] == 'uo' or \
                (kind == 'lettera mancante' and pos and c[pos - 1:pos + 1] == 'uo'):
            continue                    # giocatore / giuocatore: grafia antica, non un refuso
        if pos >= len(c) - 1 and kind != 'accento' and not (kind == 'lettera mancante' and c[pos] == c[pos - 1]):
            ambigua = True              # desinenza: ambigua (cartolino → cartolina/cartoline)
            continue
        if pos == 0 or len(c) < 5:
            ambigua = True              # la prima lettera si sbaglia di rado e le parole corte sono troppo vicine
            continue
        if kind == 'lettera in più' and w[pos:pos + 2] == 'uo':
            continue                    # giuocatori: grafia antica, non un refuso
        bonus = 2.2 * math.log(1 + (freq or {}).get(c, 0))
        g = getattr(lm, 'gf', {}).get(c, 0)
        bonus += GF_W * math.log(1 + g)
        sc.append((lm.logp(c) + per_char * len(c) + prior + bonus, c, kind, prior,
                   (freq or {}).get(c, 0) > 0 or g >= GF_ATT))
    if not sc or ambigua:
        return None                     # se una candidata cambia solo la desinenza, la parola è ambigua
    sc.sort(reverse=True)
    best = sc[0]
    gain = (lm.logp(best[1]) + per_char * len(best[1])) - (lm.logp(w) + per_char * len(w))
    if gain < min_gain:
        return None                     # il refuso suona bene quanto la candidata: forse è una parola vera, rara
    # la parola giusta non compare altrove nel testo: servono errori tipici (lettera doppia, scambio, accento)
    if not best[4] and best[3] < -1.5:
        return None
    if len(sc) == 1:
        if best[2] == 'altra lettera' and (len(w) < 8 or not best[4]):
            return None
        return best[1], best[2]
    if best[0] - sc[1][0] >= margin and best[2] != 'altra lettera':
        return best[1], best[2]
    return None


# ---------------------------------------------------------------- che tipo di parola sconosciuta
DIALECT_CHARS = set('âêîôûüçëäöœæ')
FUNCTION_WORDS = set("""a ad al allo alla ai agli alle da dal dallo dalla dai dagli dalle di del dello della dei degli
delle in nel nello nella nei negli nelle su sul sullo sulla sui sugli sulle con col per tra fra e ed o od ma che
se non ne ci vi si mi ti lo la li le gli il i un uno una mio mia miei mie tuo tua tuoi tue suo sua suoi sue
nostro nostra nostri nostre è era più anche come quando poi già""".split())
PREFIXES = ('avanti', 'contro', 'sopra', 'sotto', 'super', 'ultra', 'extra', 'video', 'turbo', 'micro', 'macro',
            'retro', 'inter', 'trans', 'sovra', 'pseudo', 'radio', 'mega', 'maxi', 'mini', 'semi', 'multi', 'auto',
            'anti', 'iper', 'tele', 'foto', 'stra', 'arci', 'vice', 'post', 'pre', 'neo', 'eco', 'bio', 'dis',
            'tra', 'fra', 'ri', 're', 'ex')
NAME_SUFFIXES = ('iano', 'iana', 'iani', 'iane', 'ese', 'esi', 'asco', 'asca', 'aschi', 'asche', 'ismo', 'ista',
                 'isti', 'iste', 'ino', 'ina', 'ini', 'ine')
ALTER_SUFFIXES = ('ettino', 'ettina', 'ettini', 'ettine', 'etto', 'etta', 'etti', 'ette', 'ino', 'ina', 'ini',
                  'ine', 'one', 'ona', 'oni', 'one', 'accio', 'accia', 'acci', 'acce', 'uccio', 'uccia',
                  'ello', 'ella', 'elli', 'elle')


SPACE_LEFT = set("""e ed o a ad di da il lo la le gli i un una uno che non per con del della dei delle al alla ai
nel nella sul sulla mio mia tuo tua tuoi tue suo sua suoi sue è""".split())
CLITICS = set('si gli lo la li le ne ci vi mi ti ce ve se'.split())


def split_space(lw, ok):
    """«inun» → (in, un), «equello» → (e, quello): una parola corta di servizio attaccata a un'altra.
    Non spezza i pronomi in coda (fattisi, giuntogli) né i prefissi (indimenticato)."""
    for i in range(1, len(lw)):
        a, b = lw[:i], lw[i:]
        if a == b or not (ok(a) and ok(b)) or b in CLITICS:
            continue
        if a in ('ad', 'ed', 'od') and b[:1] not in 'aeiouàèéìòù':
            continue
        if a in FUNCTION_WORDS and b in FUNCTION_WORDS:
            return a, b
        if a in SPACE_LEFT and len(b) >= 4:
            return a, b
        if b in FUNCTION_WORDS and len(a) >= 4 and b not in ('a', 'e', 'o', 'i'):
            return a, b
    return None


def strong_suggest(w, ok):
    """Parole note a una lettera in più, in meno o scambiata (non cambiata): i refusi tipici."""
    w = w.lower()
    c = set()
    for i in range(len(w)):
        c.add(w[:i] + w[i + 1:])
        if i + 1 < len(w):
            c.add(w[:i] + w[i + 1] + w[i] + w[i + 2:])
    for i in range(len(w) + 1):
        for ch in ALPHA_IT:
            c.add(w[:i] + ch + w[i:])
    return [x for x in c if len(x) > 2 and ok(x)]


def kind_of(w, ok, caps):
    """Perché una parola non è nel dizionario. ok(parola) → bool; caps = nomi propri visti nel testo.
    'spazio'    due parole attaccate (inun = in un)
    'dialetto'  grafia dialettale o straniera (â, ü, accento in mezzo, finale in -u / -eu)
    'composta'  parola composta o derivata da parole note (poggiapiatti, rivogliamo, carducciano)
    'espressiva' lettere ripetute per enfasi (donneeee)
    'breve'     una o due lettere, frammenti
    'refuso'    il resto: candidata a errore di battitura"""
    lw = w.lower()
    if len(lw) <= 3:
        return 'breve'
    if re.search(r'([aeiou])\1\1', lw):
        return 'espressiva'
    # accento fuori posto su una parola nota (bonaerènse → bonaerense): refuso, non dialetto
    m = re.search(r'[àèéìíòóùú](?=.)', lw)
    if m and ok(lw[:m.start()] + strip_accents(m.group(0)) + lw[m.end():]):
        return 'refuso'
    if any(c in DIALECT_CHARS for c in lw) or re.search(r'[àèéìíòóùú].', lw) or \
            re.search(r'(eu|u)$', lw) or re.search(r'[bcdfgkpqtvz]$', lw):
        return 'dialetto'
    # due parole attaccate
    if split_space(lw, ok):
        return 'spazio'
    for i in range(4, len(lw) - 3):
        if ok(lw[:i]) and ok(lw[i:]):
            return 'composta:split'
    for pre in PREFIXES:
        if lw.startswith(pre) and len(lw) - len(pre) >= 4 and ok(lw[len(pre):]):
            return 'composta'
    if lw.endswith('mente') and (ok(lw[:-5]) or ok(lw[:-5] + 'e')):
        return 'composta'
    for suf in NAME_SUFFIXES:
        stem = lw[:-len(suf)]
        if lw.endswith(suf) and len(stem) >= 3 and any(
                (stem + v) in caps or (stem[:1].upper() + stem[1:] + v) in caps for v in ('', 'i', 'a', 'o', 'e')):
            return 'composta'
    if re.search(r'(iano|iana|iani|iane)$', lw):     # carducciano, fantozziano: da un nome
        return 'composta'
    for suf in ALTER_SUFFIXES:
        stem = lw[:-len(suf)]
        if lw.endswith(suf) and len(stem) >= 3 and any(ok(stem + v) for v in 'aeio'):
            return 'composta'
    return 'refuso'


# ---------------------------------------------------------------- genovese (Frisoni 1910, Casaccia 1876)
# Elenchi in dizionari/ligure/*.txt.gz: servono SOLO a riconoscere il genovese (tipo «dialetto», nessun commento),
# mai a correggere. Non rendono «conosciuta» una parola: in un paragrafo italiano un refuso che per caso coincide
# con una forma genovese resta un refuso (vedi lig_context).
_LIG_TR = {}
for _cp in list(range(0xC0, 0x250)) + [0x1E00 + i for i in range(0x100)]:
    _ch = chr(_cp)
    _b = ''.join(c for c in unicodedata.normalize('NFD', _ch) if not unicodedata.combining(c))
    if _b != _ch and len(_b) == 1:
        _LIG_TR[_cp] = _b
_LIG_TR.update({ord('œ'): 'eu', ord('ö'): 'eu', ord('Ö'): 'eu', ord('ø'): 'eu', ord('æ'): 'e', ord('Æ'): 'e',
                ord('ç'): 's', ord('Ç'): 's', ord('x'): 's', ord('z'): 's', ord('j'): 'i',
                ord("'"): None, ord('’'): None, ord('ʼ'): None})
LIG_MARKS = set('âêîôûäëïöüæœçÂÊÎÔÛÄËÏÖÜÆŒÇ')
_NN_END = re.compile(r'nn(?=[aeiou]$)')


def norm_lig(w):
    """Chiave di riconoscimento del genovese: fêugo, fögo, feugo → fogo; personn-a, persunna → persona;
    caxa, casa → casa; çittæ, çittae → sitte… Uniforma le grafie (ofiçiâ, all'italiana, ottocentesche)."""
    w = w.lower().translate(_LIG_TR)
    if '-' in w:
        w = w.replace('n-n', 'n').replace('-', '')
    return _NN_END.sub('n', w).replace('eu', 'o').replace('ae', 'e')


class Ligure:
    """Forme genovesi dai dizionari di pubblico dominio (caricate alla prima richiesta, in un set)."""

    def __init__(self, folder):
        self.keys, self.freq, self.ok = set(), {}, False
        d = os.path.join(folder or '', 'ligure')
        for f in sorted(glob.glob(os.path.join(d, 'ligure_*.txt.gz'))):
            name = os.path.basename(f)
            if 'locuzioni' in name:
                continue
            try:
                with gzip.open(f, 'rt', encoding='utf-8') as fh:
                    words = [l.strip() for l in fh if l[:1] != '#' and l.strip()]
            except Exception:
                continue
            if 'frequenti' in name:
                for w in words:
                    self.freq.setdefault(norm_lig(w), w)
                continue
            for w in words:
                self.keys.add(norm_lig(w))
                if '-' in w:            # «personn-a» nel testo diventa «personn» + «a»
                    head = w.split('-')[0]
                    if len(head) >= 3:
                        self.keys.add(norm_lig(head))
            self.ok = True
        self.freq = {k: v for k, v in self.freq.items() if k in self.keys}

    def known(self, w):
        return self.ok and len(w) >= 2 and norm_lig(w) in self.keys


def lig_marks(w, text='', end=0):
    """Segni che solo il genovese usa: â ê ô û ä ö æ ç…, x tra vocali (caxa, dixe), nn-a / n-a."""
    if any(c in LIG_MARKS for c in w):
        return True
    if re.search(r'[aeiou]x[aeiouæ]', w.lower()):
        return True
    return bool(text) and w[-1:] in 'nN' and re.match(r'-[aeiou]\b', text[end:end + 3] + ' ') is not None


LIG_DENSITY = 0.25
_QUOTE_RE = re.compile(r'“[^”]{2,}”|«[^»]{2,}»|"[^"]{2,}"')


def lig_context(paragraphs, toks, lig, hun_known):
    """Per ogni parola del testo: è in un passo in genovese? Il passo è la battuta tra virgolette che la contiene,
    altrimenti il resto del paragrafo. Un passo è genovese se almeno 2 parole (e almeno una su 4) sono genovesi:
    fuori dall'italiano e negli elenchi, oppure con segni genovesi. Restituisce (funzione tok → passo genovese?,
    funzione tok → battuta breve tra virgolette)."""
    spans = collections.defaultdict(list)          # par → [(inizio, fine, n. parole)]
    for pi, (text, _) in enumerate(paragraphs):
        for m in _QUOTE_RE.finditer(text):
            spans[pi].append((m.start(), m.end(), len(WORD_RE.findall(m.group(0)))))

    def seg(t):
        for a, b, n in spans.get(t.par, ()):
            if a <= t.start < b:
                return (t.par, a)
        return (t.par, -1)
    count, words = collections.Counter(), collections.Counter()
    for t in toks:
        w = t.text
        if len(w) >= 3 and not (w[:1].isupper() and not t.sentence_start):
            words[seg(t)] += 1
        if len(w) < 2 or w[:1].isupper() and not t.sentence_start:
            continue
        text = paragraphs[t.par][0]
        if lig_marks(w, text, t.end) or (lig.known(w) and not hun_known(w) and len(w) >= 3):
            count[seg(t)] += 1

    def genovese(t):
        # almeno 2 parole genovesi e almeno una parola su 4: un paragrafo italiano con un paio di nomi
        # genovesi (o di refusi che per caso somigliano al genovese) resta italiano
        k = seg(t)
        return count[k] >= 2 and count[k] >= LIG_DENSITY * max(1, words[k])

    def short_quote(t):
        return any(a <= t.start < b and n <= 3 for a, b, n in spans.get(t.par, ()))
    return genovese, short_quote


_VOW_EQ = [frozenset(p) for p in ('ei', 'ou', 'ae', 'eo')]


def _lig_edits(k):
    """Chiavi a una modifica di distanza (lettera tolta, aggiunta, cambiata, scambiata)."""
    al = 'abcdefghilmnopqrstuv'
    out = set()
    for i in range(len(k) + 1):
        for c in al:
            out.add((k[:i] + c + k[i:], 'ins', i, c))
        if i < len(k):
            out.add((k[:i] + k[i + 1:], 'del', i, k[i]))
            for c in al:
                if c != k[i]:
                    out.add((k[:i] + c + k[i + 1:], 'sub', i, c))
            if i + 1 < len(k):
                out.add((k[:i] + k[i + 1] + k[i] + k[i + 2:], 'swap', i, ''))
    return out


def lig_typo(w, lig, text_forms):
    """Probabile refuso dentro una parola genovese: (forma giusta) se c'è UNA SOLA forma genovese frequente
    (o usata altrove nel testo) a una lettera di distanza. Le differenze tipiche delle grafie del dialetto
    (doppie, e/i, o/u) non contano: non sono errori. Solo per i commenti, mai per correggere."""
    k = norm_lig(w)
    if len(k) < 5:
        return None
    found = {}
    for k2, op, i, c in _lig_edits(k):
        form = text_forms.get(k2) or lig.freq.get(k2)
        if not form or k2 == k:
            continue
        if op in ('ins', 'del') and c not in 'aeiou' and not re.search(r'(.)\1\1', k) and \
                ((i > 0 and k[i - 1:i] == c) or k[i:i + 1] == c and op == 'ins' or
                 (op == 'del' and (k[i + 1:i + 2] == c or (i > 0 and k[i - 1] == c)))):
            continue                                     # consonante doppia / scempia: grafie diverse, non errori
        if op == 'sub' and frozenset((k[i], c)) in _VOW_EQ:
            continue                                     # e/i, o/u: grafie diverse
        if op in ('ins', 'del') and c in 'h':
            continue
        found[k2] = form
    return list(found.values())[0] if len(found) == 1 else None


def ortografia(paragraphs, diz, base, max_count=2):
    """Parole che nessun dizionario caricato conosce.
    Restituisce (sospette, ricorrenti):
      sospette   = [{'word', 'count', 'toks', 'suggest'}]  (1-2 volte: probabili refusi)
      ricorrenti = [(parola, volte)]  (non nel dizionario ma usate spesso: nomi, termini, dialetto)"""
    if not diz.has(base):
        return None, None
    others = [c for c in diz.langs() if c != base]
    toks = tokenize(paragraphs)
    by_par = collections.defaultdict(list)
    for t in toks:
        by_par[t.par].append(t)
    # nomi propri: parole con la maiuscola in mezzo alla frase
    caps_mid = {t.text for t in toks if t.text[:1].isupper() and not t.sentence_start}
    bad = collections.defaultdict(list)
    for pi, ts in by_par.items():
        lang = para_lang([t.text for t in ts], diz, base, others)
        langs = [lang] if lang == base else [lang, base]
        # quante parole del paragrafo esistono solo in un'altra lingua: se più d'una è una citazione straniera
        foreign_n = sum(1 for t in ts if len(t.text) >= 5 and not t.elided and t.text.islower()
                        and not diz.known(t.text, base)
                        and any(diz.known(t.text, c) for c in others))
        prev = None
        for t in ts:
            w = t.text
            p_, prev = prev, t
            if len(w) < 2 or t.elided and len(w) <= 5:
                continue  # elisioni (dell’, l’, un’, po’)
            if t.elided and any(diz.known(w + v, c) for v in 'aeoi' for c in langs):
                continue  # cinquant’anni, diciott’anni, quell’altro
            if p_ is not None and p_.elided and p_.end + 1 == t.start and \
                    any(diz.known(p_.text.lower() + "'" + w, c) for c in langs):
                continue  # «d’altronde» è nel dizionario solo intero
            if w.isupper() or ROMAN.match(w):
                continue  # sigle e cognomi in maiuscolo: li guarda il controllo di coerenza
            if w[:1].isupper() and (not t.sentence_start or w in caps_mid):
                continue  # nome proprio
            if any(diz.known(w, c) for c in langs):
                continue
            if any(diz.known(w, c) for c in others if c not in langs):
                # parola straniera in un paragrafo italiano: va bene, salvo che sia a una lettera da una parola
                # italiana (inteligente è spagnolo, ma qui è «intelligente» senza una elle)
                if not (lang == base and w.islower() and len(w) >= 6 and foreign_n <= 2 and
                        strong_suggest(w, lambda c: diz.known(c, base))):
                    continue
            bad[w].append(t)
    counts = collections.Counter({w: len(ts) for w, ts in bad.items()})
    # la stessa parola con e senza maiuscola conta insieme
    low = collections.Counter()
    for w, n in counts.items():
        low[w.lower()] += n
    sospette, ricorrenti = [], []
    ok = lambda c: diz.known(c, base)
    freq = collections.Counter(t.text.lower() for t in toks)
    # parole sconosciute tra virgolette insieme ad altre sconosciute: battute in dialetto
    unk_pos = collections.defaultdict(list)
    for w, ts in bad.items():
        for t in ts:
            unk_pos[t.par].append(t.start)
    def in_dialect_quote(t):
        text = paragraphs[t.par][0]
        for m in re.finditer(r'“[^”]{3,}”|«[^»]{3,}»|"[^"]{3,}"', text):
            if m.start() <= t.start < m.end():
                return sum(1 for st in unk_pos[t.par] if m.start() <= st < m.end()) >= 2
        return False
    frequent = [w for w, n in low.items() if n > max_count]
    # genovese: parole dei dizionari Frisoni/Casaccia, riconosciute solo nei passi in dialetto
    lig = diz.ligure() if hasattr(diz, 'ligure') and base.startswith('it') else None
    lig_ok = bool(lig and lig.ok)
    diz.liguri_visti = set()
    if lig_ok:
        hun, hcache = diz.get(base), {}

        def hun_known(x):
            if x not in hcache:
                hcache[x] = hun.known(x) if hun else True
            return hcache[x]
        seg_g, short_q = lig_context(paragraphs, toks, lig, hun_known)
        tf = collections.Counter(norm_lig(t.text) for t in toks if len(t.text) >= 4 and lig.known(t.text))
        text_forms = {}
        for t in toks:
            k = norm_lig(t.text)
            if tf.get(k, 0) >= 2:
                text_forms.setdefault(k, t.text.lower())

        def lig_here(w, ts):
            """parola genovese in un passo genovese: segni del dialetto, battuta (o paragrafo) in genovese,
            oppure parola sola tra virgolette"""
            return all(lig_marks(w, paragraphs[t.par][0], t.end) or seg_g(t) or short_q(t) for t in ts)
    for w, ts in sorted(bad.items(), key=lambda x: x[1][0].par):
        n = low[w.lower()]
        lw = w.lower()
        if n > max_count:
            if w == lw or lw not in low:
                ricorrenti.append((w, n))
            if lig_ok and lig.known(w) and lig_here(w, ts):
                diz.liguri_visti.add(w)
            continue
        if lig_ok:
            # la stessa parola può essere genovese in una battuta e un refuso in un paragrafo italiano («stradda»):
            # si decide occorrenza per occorrenza
            gen_ts = [t for t in ts if (lig.known(w) and lig_here(w, [t])) or
                      lig_marks(w, paragraphs[t.par][0], t.end) and not any(c in LIG_MARKS for c in w)
                      and w[-1:] in 'nN']
            if gen_ts:
                diz.liguri_visti.add(w)
                # blocca_paragrafo: come prima di questi elenchi, una parola con i segni del dialetto ferma le
                # correzioni automatiche in tutto il paragrafo; le altre parole genovesi solo nella loro battuta
                sospette.append({'word': w, 'count': len(gen_ts), 'toks': gen_ts, 'suggest': [], 'kind': 'dialetto',
                                 'ligure': True, 'blocca_paragrafo': kind_of(w, ok, caps_mid) == 'dialetto'})
                ts = [t for t in ts if t not in gen_ts]
                if not ts:
                    continue
                n = len(ts)
        # forma flessa di una parola ricorrente non nel dizionario (portofioritese → portofioritesi)
        if any(f[:5] == lw[:5] and abs(len(f) - len(lw)) <= 2 and len(lw) >= 6 for f in frequent):
            continue
        m = re.match(r'^([a-zà-ù]+)([A-ZÀ-Ý][a-zà-ù]+)$', w)
        if m and ok(m.group(1)) and (ok(m.group(2).lower()) or ok(m.group(2))):
            sug = ['%s %s' % (m.group(1), m.group(2))]  # «capitanoLa»: manca uno spazio o un a capo
            kind = 'spazio'
        else:
            kind = kind_of(w, ok, caps_mid)
            if kind == 'spazio':
                a, b = split_space(w.lower(), ok)
                sug = ['%s %s' % (w[:len(a)], w[len(a):])]
            else:
                sug = suggest(w, ok, freq=freq)
            strong = strong_suggest(w, ok) if kind.startswith('composta') or kind == 'refuso' else []
            # rettilinero → rettilineo: una lettera in più pesa più di una composizione casuale;
            # anzini → anziani: la parola vicina è usata altrove nel testo
            if kind == 'composta:split' and strong or \
                    kind.startswith('composta') and any(freq.get(c, 0) >= 2 for c in strong):
                kind = 'refuso'
            kind = kind.split(':')[0]
            if kind == 'refuso' and not strong and all(in_dialect_quote(t) for t in ts):
                kind = 'dialetto'
            if kind == 'refuso' and not sug:
                kind = 'altro'      # nessuna parola vicina: più probabilmente un termine che un refuso
            # nel genovese: refuso probabile se è a una lettera da una forma genovese frequente (solo commento)
            if lig_ok and kind != 'spazio' and len(w) >= 5 and all(seg_g(t) for t in ts):
                cand = lig_typo(w, lig, text_forms)
                if cand:
                    kind = 'refuso ligure'
                    sug = [cand[:1].upper() + cand[1:] if w[:1].isupper() else cand]
        sospette.append({'word': w, 'count': n, 'toks': ts, 'suggest': sug, 'kind': kind,
                         'in_genovese': lig_ok and all(seg_g(t) for t in ts)})
    ricorrenti = sorted(set(ricorrenti), key=lambda x: (-x[1], x[0]))
    return sospette, ricorrenti


# ---------------------------------------------------------------- coerenza
ACCENT_PAIRS_IT = {('e', 'è'), ('da', 'dà'), ('la', 'là'), ('li', 'lì'), ('si', 'sì'), ('se', 'sé'),
                   ('ne', 'né'), ('te', 'tè'), ('di', 'dì'), ('papa', 'papà'), ('meta', 'metà'),
                   ('pero', 'però'), ('ancora', 'àncora'), ('principi', 'princìpi'), ('perche', 'perché')}


def _deletes(w):
    return {w[:i] + w[i + 1:] for i in range(len(w))}


def coerenza(paragraphs, diz=None, base='it_IT'):
    """Parole scritte in due modi nello stesso testo.
    Restituisce [{'kind', 'forms': [(forma, volte, [Tok])]}] con la forma più usata per prima."""
    toks = tokenize(paragraphs)
    forms = collections.defaultdict(list)
    for t in toks:
        if len(t.text) >= 2:
            forms[t.text].append(t)
    have_dict = diz is not None and diz.has(base)

    def valid(w):
        if not have_dict:
            return False
        return diz.known(w, base) or any(diz.known(w, c) for c in diz.langs() if c != base)

    def norm_case(w):
        # «Lopez» a inizio frase e «lopez»: stessa forma; le maiuscole contano solo se tutta la parola lo è
        return w.lower() if not w.isupper() else w.lower()

    found, seen = [], set()

    def add(kind, ws):
        ws = sorted(set(ws), key=lambda w: -len(forms[w]))
        key = frozenset(w.lower() for w in ws)
        if len(key) < 2 or key in seen:
            return
        seen.add(key)
        found.append({'kind': kind, 'forms': [(w, len(forms[w]), forms[w]) for w in ws]})

    # una parola con la maiuscola solo a inizio frase è una parola comune, altrimenti è un nome
    def is_name(w):
        return w[:1].isupper() and not all(t.sentence_start for t in forms[w])

    pairs_ok = {tuple(sorted(p)) for p in ACCENT_PAIRS_IT}

    def check_groups(keyfn, kind, minlen=1):
        groups = collections.defaultdict(set)
        for w in forms:
            groups[keyfn(w)].add(w)
        for k, ws in groups.items():
            if len(k) < minlen:
                continue
            # nomi con nomi, parole comuni con parole comuni (Porto / portò non è un errore)
            for sub in ([w for w in ws if is_name(w)], [w for w in ws if not is_name(w)]):
                lows = {w.lower() for w in sub}
                if len(lows) < 2:
                    continue
                if len(lows) == 2 and tuple(sorted(lows)) in pairs_ok:
                    continue
                if not is_name(sub[0]) and have_dict and all(valid(w.lower()) for w in sub):
                    continue  # due parole vere diverse (parlo / parlò, caro / carro)
                add(kind, sub)

    # 1. accenti (López / Lopez, Josè / José)
    check_groups(lambda w: strip_accents(w.lower()), 'accenti')
    # 2. y/i, j/i, doppie (paraguayano / paraguaiano, sopranominata / soprannominata)
    check_groups(lambda w: re.sub(r'(.)\1', r'\1', strip_accents(w.lower()).replace('y', 'i').replace('j', 'i')),
                 'grafia', minlen=4)
    # 3. una lettera di differenza tra nomi propri o parole in maiuscolo (FIANO / FANO, Muratore / Muratori)
    names = [w for w in forms if w[:1].isupper() and len(w) >= 4 and
             not all(t.sentence_start for t in forms[w])]
    index = collections.defaultdict(set)
    for w in names:
        lw = w.lower()
        index[lw].add(w)
        for d in _deletes(lw):
            index[d].add(w)
    for w in names:
        lw = w.lower()
        cands = set(index.get(lw, ())) | {x for d in _deletes(lw) for x in index.get(d, ())}
        for v in cands:
            lv = v.lower()
            if lv == lw or len(lv) < 4:
                continue
            # stessa lunghezza: una sola lettera diversa; lunghezze diverse: una lettera in più
            if len(lv) == len(lw):
                if sum(a != b for a, b in zip(lv, lw)) != 1:
                    continue
            elif abs(len(lv) - len(lw)) != 1:
                continue
            if strip_accents(lw) == strip_accents(lv):
                continue  # già nel gruppo degli accenti
            if have_dict and valid(w) and valid(v):
                continue  # Maria / Mario, Carlo / Carla: nomi veri tutti e due
            nw, nv = len(forms[w]), len(forms[v])
            # una forma è nel dizionario e l'altra no, ed è una parola lunga (Reminisciencias / Reminiscencias)
            one_valid = have_dict and (valid(w) != valid(v)) and min(len(lw), len(lv)) >= 8
            if not (one_valid or (min(nw, nv) <= 2 and max(nw, nv) >= 2 * min(nw, nv))):
                continue  # Jose / Jole, Recco / Secco: troppo incerto
            add('nomi simili', [w, v])
    # 4. parole staccate o attaccate (filo governativa / filogovernativa)
    lower_forms = {w.lower(): w for w in forms}
    by_par = collections.defaultdict(list)
    for t in toks:
        by_par[t.par].append(t)
    pairs = collections.defaultdict(list)
    for ts in by_par.values():
        for a, b in zip(ts, ts[1:]):
            if len(a.text) >= 3 and len(b.text) >= 3 and not a.elided and \
                    (a.text + b.text).lower() in lower_forms and b.start - a.end <= 2:
                pairs[(a.text, b.text)].append(Tok(a.text + ' ' + b.text, a.start, b.end, a.par, a.loc,
                                                   a.sentence_start, False))
    for (a, b), ts in pairs.items():
        joined = lower_forms[(a + b).lower()]
        key = frozenset([(a + ' ' + b).lower(), joined.lower()])
        if key in seen:
            continue
        seen.add(key)
        found.append({'kind': 'staccata/attaccata',
                      'forms': sorted([(a + ' ' + b, len(ts), ts), (joined, len(forms[joined]), forms[joined])],
                                      key=lambda f: -f[1])})
    return found


# ---------------------------------------------------------------- inglese americano / britannico
_US_UK = [  # (americano, britannico): finali da scambiare per proporre la grafia giusta
    ('or', 'our'), ('ors', 'ours'), ('ored', 'oured'), ('oring', 'ouring'), ('orful', 'ourful'),
    ('ize', 'ise'), ('izes', 'ises'), ('ized', 'ised'), ('izing', 'ising'), ('ization', 'isation'),
    ('izations', 'isations'), ('yze', 'yse'), ('yzed', 'ysed'), ('yzing', 'ysing'),
    ('er', 're'), ('ers', 'res'), ('og', 'ogue'), ('ogs', 'ogues'), ('ense', 'ence'),
    ('eled', 'elled'), ('eling', 'elling'), ('eler', 'eller'), ('elers', 'ellers'),
    ('gray', 'grey'), ('program', 'programme'), ('check', 'cheque'), ('tire', 'tyre'), ('plow', 'plough'),
]


def varianti_inglesi(paragraphs, diz, base):
    """Parole scritte all'americana in un testo britannico (o il contrario): «color» in en_GB, «colour» in en_US."""
    other = 'en_US' if base == 'en_GB' else 'en_GB'
    if not (diz.has(base) and diz.has(other)):
        return []
    toks = tokenize(paragraphs)
    found = collections.defaultdict(list)
    for t in toks:
        w = t.text
        if len(w) < 4 or w.isupper() or (w[:1].isupper() and not t.sentence_start):
            continue
        lw = w.lower()
        if diz.known(lw, other) and not diz.known(lw, base):
            found[lw].append(t)
    out = []
    for w, ts in found.items():
        sug = ''
        for us, uk in _US_UK:
            src, dst = (us, uk) if base == 'en_GB' else (uk, us)
            if w.endswith(src):
                cand = w[:len(w) - len(src)] + dst
                if diz.known(cand, base):
                    sug = cand
                    break
        out.append({'word': w, 'count': len(ts), 'toks': ts, 'suggest': sug,
                    'tipo': 'americana' if base == 'en_GB' else 'britannica'})
    out.sort(key=lambda d: -d['count'])
    return out
