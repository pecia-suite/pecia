#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["reportlab", "pillow", "pypdf", "numpy"]
# ///
"""
Crea copertina – la copertina intera (retro, dorso, fronte, eventuali alette) già impostata, da rifinire in Affinity.

Uso:  copertina.py IMMAGINE [IMMAGINE2] [LOGO] [INTERNO.pdf] [TESTI.txt] [opzioni] [--scelte "chiave=valore<TAB>…"]
      copertina.py --spec stampa|grafica FILE…   (le due finestre delle scelte)

I file si riconoscono da soli:
  PDF                 l'interno impaginato: formato e numero di pagine (e titolo/autore dai metadati)
  immagine «logo»     il logo dell'editore (nome che contiene «logo» o «marchio»; senza nome, con tre immagini
                      è la più piccola, con due il PNG trasparente più piccolo)
  altre immagini      l'immagine della copertina (la più grande) e, per la «Vignetta», una seconda illustrazione
  .txt                i testi (facoltativo):  titolo: …  sottotitolo: …  autore: …  editore: …  isbn: …
                      prezzo: …  e poi i blocchi [quarta], [autore], [aletta anteriore], [aletta posteriore]

Impaginazioni del fronte: vivo (immagine a tutta pagina), riquadro (immagine incorniciata su fondo pieno),
cornice, collana, fascia, tipografica, vignetta (illustrazione libera su fondo pieno, anche due),
biblioteca (doppio filetto e toni pastello, alla maniera delle collane letterarie italiane),
bianca (carta bianca, testi a sinistra e un quadrato di colore, alla maniera dei progetti modernisti).

Illustrazioni: un PNG trasparente si usa così com'è; un disegno su fondo bianco o uniforme (scansione,
esportazione da Procreate) viene staccato dal suo fondo, e con il fondo «Automatico» la copertina prende il colore
della sua carta: di partenza il disegno resta com'è. Scontorno visibile e ricolorazione dei disegni a una tinta
(nero, bianco, tono scuro del fondo, colore del titolo) sono scelte, non automatismi.

Crea accanto all'immagine:
  <nome>_copertina.idml          da aprire in Affinity: livelli separati, cornici di testo, colori e stili
  <nome>_copertina_anteprima.pdf  com'è venuta (pag. 1) e con le guide (pag. 2)
  <nome>_copertina_misure.txt     misure, controlli sulle immagini, cosa rifinire
L'ultima riga stampata è il percorso del file IDML.
"""
import sys, os, re, io, json, glob, math, colorsys, functools
from PIL import Image, ImageOps, ImageStat, ImageFont
from reportlab import rl_config
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gabarit
# immagini nel PDF in binario compresso, non in ASCII85: stesso risultato, file più piccolo e anteprima molto
# più veloce (la codifica ASCII85 di ReportLab, senza la sua parte in C, prendeva metà del tempo)
rl_config.useA85 = 0
import idml

VERSIONE = '2.1'
PT = 72 / 25.4
IMG_EXT = ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.webp', '.heic', '.bmp')
# impaginazioni del fronte: chiave → nome nella finestra (l'ordine è quello della tendina)
LAYOUTS = {
    'classica_illustrata': 'Classica illustrata (testi sopra, disegno al centro, curatori e logo sotto)',
    'classica_foto': 'Classica con foto (foto nel filetto, testi sopra, curatori e logo sotto)',
    'vivo': 'Immagine al vivo', 'riquadro': 'Riquadro', 'cornice': 'Cornice (filetto sottile)',
    'collana': 'Collana (fascia di colore su carta)', 'fascia': 'Fascia (immagine sopra, testi sotto)',
    'tipografica': 'Tipografica', 'vignetta': 'Vignetta (illustrazione libera su fondo pieno)',
    'biblioteca': 'Biblioteca (doppio filetto, toni pastello)',
    'bianca': 'Bianca (testi a sinistra, quadrato di colore)',
    # nuove (2.0)
    'gigante': 'Titolo gigante (il titolo riempie il fronte)',
    'verticale': 'Titolo verticale (lungo il lato, il resto vuoto)',
    'griglia': 'Griglia di collana (schema fisso, numero d’uscita)',
    'oggetto': 'Oggetto unico (un solo soggetto su campo di colore)',
    'bicromia': 'Archivio in bicromia (foto a due tinte con grana)',
    'stirata': 'Immagine stirata (pixel stretch verso il titolo)',
    'galleria': 'Galleria (dipinto con passe-partout e didascalia)',
    'tondo': 'Tondo (immagine in un cerchio su campo di colore)',
}
CLASSICHE = ('classica_illustrata', 'classica_foto')
CODICE_FONT = 'Helvetica Neue'      # ISBN, cifre e prezzo: sempre questo
# impaginazioni che vogliono un'immagine (per gli avvisi e per la finestra)
CON_IMMAGINE = ('vivo', 'riquadro', 'cornice', 'collana', 'fascia', 'vignetta', 'biblioteca', 'bianca', 'oggetto',
                'bicromia', 'stirata', 'galleria', 'tondo', 'classica_illustrata', 'classica_foto')
# profili: le convenzioni di un editore applicate in un colpo solo
PROFILI = {
    'generico': {'nome': 'Generico', 'dorso_editore': 'logo', 'prezzo': 'linguetta', 'codice': None,
                 'barcode': 'genera', 'logo_retro': True},
    'italiano': {'nome': 'Italiano', 'dorso_editore': 'testo', 'prezzo': 'linguetta', 'codice': 'esterno',
                  'barcode': 'spazio', 'logo_retro': False},
}
# (i due profili sopra restano solo per le copertine salvate prima del riordino: ora si sceglie con le tre
# scelte che seguono lo stampatore, qui sotto)

# 9 famiglie di impaginazioni (docs/04_STRUMENTI.md, riordino del 29/11/2026): le impaginazioni di prima
# diventano varianti di una famiglia; il codice che le disegna è lo stesso
FAMIGLIE = [
    ('foto', 'Foto al vivo', [('vivo', 'Al vivo'), ('stirata', 'Immagine stirata verso il titolo')]),
    ('riquadro', 'Riquadro', [('riquadro', 'Riquadro su fondo pieno'), ('cornice', 'Con filetto sottile'),
                              ('classica_foto', 'Foto nel filetto, testi sopra e sotto'),
                              ('galleria', 'Dipinto con passe-partout e didascalia')]),
    ('fascia', 'Fascia', [('fascia', 'Immagine sopra, testi sotto')]),
    ('illustrazione', 'Illustrazione', [('vignetta', 'Libera su fondo pieno'), ('oggetto', 'Un soggetto al centro'),
                                        ('tondo', 'Nel cerchio'),
                                        ('classica_illustrata', 'Classica, testi sopra e sotto')]),
    ('tipografica', 'Tipografica', [('tipografica', 'Classica'), ('gigante', 'Titolo gigante'),
                                    ('verticale', 'Titolo verticale')]),
    ('collana', 'Collana', [('collana', 'Fascia di colore'), ('griglia', 'Schema fisso con numero d’uscita')]),
    ('letteraria', 'Letteraria', [('biblioteca', 'Doppio filetto e toni pastello')]),
    ('modernista', 'Modernista', [('bianca', 'Carta bianca, testi a sinistra, quadrato di colore')]),
    ('archivio', 'Archivio', [('bicromia', 'Foto in bicromia con grana')]),
]
assert sorted(v for _, _, vs in FAMIGLIE for v, _ in vs) == sorted(LAYOUTS), 'ogni impaginazione in una famiglia'

# Scelte che seguono lo stampatore (al posto dei profili dell'editore). Valori di partenza dalle guide ufficiali
# (ricontrollate il 30/11/2026): KDP aggiunge il codice se lo spazio è libero; IngramSpark lo dà gratis nel suo
# template; Lulu, per i PDF fatti fuori dal suo editor, lo vuole già sulla copertina; la tipografia non lo fa.
# Il prezzo stampato non si usa con la stampa su richiesta (cambia da negozio a negozio).
CODICE_BARRE = [['stampatore', 'Lo aggiunge lo stampatore (spazio libero)'],
                ['riquadro', 'Riquadro bianco con l’ISBN, il codice lo metti tu'], ['no', 'Nessun codice']]
EDITORE_DORSO = [['logo', 'Il logo (se non c’è, il nome)'], ['nome', 'Il nome scritto'], ['no', 'Niente']]
PREZZO_DOVE = [['no', 'Nessuno'], ['riquadro', 'Accanto al codice'], ['linguetta', 'Su una linguetta accanto al codice']]
PREDEFINITI_STAMPA = {
    'kdp': {'codice_barre': 'stampatore', 'prezzo_dove': 'no', 'editore_dorso': 'logo'},
    'ingram': {'codice_barre': 'stampatore', 'prezzo_dove': 'no', 'editore_dorso': 'logo'},
    'lulu': {'codice_barre': 'riquadro', 'prezzo_dove': 'no', 'editore_dorso': 'logo'},
    'tipografia': {'codice_barre': 'riquadro', 'prezzo_dove': 'riquadro', 'editore_dorso': 'logo'},
}
# area del codice che lo stampatore riempie (mm): KDP 2 × 1,2", IngramSpark 1,75 × 1", Lulu come KDP
AREA_CODICE = {'kdp': (50.8, 30.5), 'lulu': (50.8, 30.5), 'ingram': (44.45, 25.4), 'tipografia': (50.8, 30.5)}


def profilo_da_scelte(scelte, stampa):
    """Le tre scelte (codice a barre, editore sul dorso, prezzo) con i valori di partenza dello stampatore.
    Una copertina salvata prima del riordino con il vecchio profilo «Italiano» si rifà com'era."""
    p = dict(PREDEFINITI_STAMPA.get(stampa, PREDEFINITI_STAMPA['kdp']))
    if scelte.get('profilo') == 'italiano' and not any(k in scelte for k in p):
        p = {'codice_barre': 'riquadro', 'prezzo_dove': 'linguetta', 'editore_dorso': 'nome'}
    validi = {'codice_barre': CODICE_BARRE, 'prezzo_dove': PREZZO_DOVE, 'editore_dorso': EDITORE_DORSO}
    for k, voci in validi.items():
        if scelte.get(k) in [v for v, _ in voci]:
            p[k] = scelte[k]
    minuscola = lambda x: x[:1].lower() + x[1:]
    nome = '; '.join('%s: %s' % (t, minuscola(dict(validi[k])[p[k]])) for k, t in (
        ('codice_barre', 'codice'), ('editore_dorso', 'editore sul dorso'), ('prezzo_dove', 'prezzo')))
    return {'nome': nome, 'dorso_editore': {'logo': 'logo', 'nome': 'testo', 'no': 'no'}[p['editore_dorso']],
            'prezzo': p['prezzo_dove'], 'codice': None, 'barcode': p['codice_barre'], 'logo_retro': True}

# ---------------------------------------------------------------- regole comuni (valgono per tutte le impaginazioni)
# Distanze in mm, corpi in pt. Le misure dello stampatore (abbondanza, sicurezza) vengono dal gabarit: qui si
# prende sempre la più prudente tra le due.
REGOLE = {
    'taglio': 5.0,            # nessun testo a meno di 5 mm dal rifilo (KDP ne chiede 3,2: si tiene 5)
    'piega': 2.5,             # nessun testo a meno di 2,5 mm dalle pieghe del dorso, sul dorso e accanto
    'dorso_niente': 5.0,      # dorso più sottile: niente testo (anche KDP sotto le 79 pagine)
    'dorso_solo_titolo': 6.5,  # tra 5 e 6,5 mm: solo il titolo
    'dorso_due_righe': 20.0,  # da 20 mm il titolo del dorso può andare su due righe
    'corpo_min': 7.0,         # nessun testo sotto i 7 pt (le cifre del codice a barre a parte)
    'corpo_min_negativo': 8.5,  # testo chiaro su fondo scuro: almeno 8,5 pt e mai pesi Light/Thin
    'corpo_min_dorso': 6.0,
    'interlinea_titolo': 1.05, 'interlinea_testo': 1.3,
    'contrasto_titolo': 3.0, 'contrasto_testo': 4.5,
    'copertura_max': 240,     # copertura totale d'inchiostro CMYK: 240% IngramSpark (vale anche per KDP e Lulu)
    'copertura_tipografia': 280,  # offset: chiedere alla tipografia (patinata 300–330, uso mano 260–280)
    'nero_ricco': (60, 40, 40, 100),  # nero ricco consigliato da IngramSpark (240%): solo grandi campiture
    # codice a barre (KDP: suggerito 50,8 × 30,5 mm, minimo 35,56 × 20,3, almeno 6,3 mm da rifilo e dorso)
    'codice': (40.0, 24.0), 'codice_min': (35.56, 20.3), 'codice_distanza': 6.3, 'linguetta': 7.0,
    # spaziature verticali (mm su un libro alto 210 mm; si scalano con l'altezza del libro)
    'spazi': {'minimo': 1.5, 'piccolo': 3.5, 'medio': 7.0, 'ampio': 10.0, 'grande': 14.0},
    # logo del fronte: superficie costante (mm² ogni mm² di fronte), così un logo quadrato e una scritta lunga
    # hanno la stessa presenza; poi limiti di altezza e larghezza
    'logo_area': 0.0034, 'logo_h_min': 4.2, 'logo_h_max': 0.058, 'logo_w_max': 0.34, 'logo_w_min': 0.07,
}
MARGINI = {   # margine del fronte (e del retro) dal rifilo, in base al carattere dell'impaginazione
    'stretto': lambda fw, s: max(s, REGOLE['taglio']) + 3,
    'normale': lambda fw, s: max(s + 6, REGOLE['taglio'] + 5, fw * 0.08),
    'ampio': lambda fw, s: max(s + 8, REGOLE['taglio'] + 8, fw * 0.10),
}
COLORI = {'auto': None, 'avorio': (243, 238, 226), 'bianco': (250, 248, 243), 'nero': (26, 26, 26),
          'blu': (31, 42, 68), 'bordeaux': (107, 30, 42), 'verde': (47, 74, 58), 'ardesia': (74, 80, 88),
          'ocra': (200, 150, 62), 'terracotta': (168, 85, 58),
          # pieni medi: stanno bene sotto un disegno nero
          'mattone': (166, 72, 60), 'salvia': (143, 163, 133), 'zucchero': (128, 155, 180),
          'lavanda': (163, 160, 214), 'senape': (207, 162, 64), 'petrolio': (33, 79, 89),
          'oltremare': (30, 50, 108), 'klein': (18, 47, 160),
          # pastelli da collana letteraria
          'rosa_antico': (228, 203, 195), 'paglia': (238, 226, 180), 'salvia_chiaro': (205, 214, 194),
          'polvere': (201, 215, 224), 'lilla': (214, 206, 226), 'perla': (222, 219, 210), 'pesca': (241, 212, 188),
          'mattu': (192, 156, 116),
          # accesi (copertine 2025–26: verde acido, rosa elettrico, arancio)
          'acido': (196, 222, 62), 'fucsia': (226, 52, 122), 'arancio': (238, 112, 42)}
NOMI_COLORI = {'auto': 'Automatico (adatto all’impaginazione)', 'avorio': 'Avorio', 'bianco': 'Bianco carta',
               'nero': 'Nero', 'blu': 'Blu notte', 'bordeaux': 'Bordeaux', 'verde': 'Verde bosco',
               'ardesia': 'Grigio ardesia', 'ocra': 'Ocra', 'terracotta': 'Terracotta',
               'mattone': 'Rosso mattone', 'salvia': 'Verde salvia', 'zucchero': 'Carta da zucchero',
               'lavanda': 'Lavanda', 'senape': 'Senape', 'petrolio': 'Petrolio', 'oltremare': 'Blu oltremare',
               'klein': 'Blu Klein', 'rosa_antico': 'Pastello – rosa antico', 'paglia': 'Pastello – giallo paglia',
               'salvia_chiaro': 'Pastello – salvia', 'polvere': 'Pastello – azzurro polvere',
               'lilla': 'Pastello – lilla', 'perla': 'Pastello – grigio perla', 'pesca': 'Pastello – pesca',
               'mattu': 'Carta da pacco', 'acido': 'Acceso – verde acido',
               'fucsia': 'Acceso – rosa elettrico', 'arancio': 'Acceso – arancio',
               'hex': 'Personalizzato (HEX qui sotto)'}
PASTELLI = ['rosa_antico', 'paglia', 'salvia_chiaro', 'polvere', 'lilla', 'perla', 'pesca']
PIENI = ['blu', 'bordeaux', 'verde', 'petrolio', 'oltremare', 'mattone', 'ardesia']
GENOVA = (30, 58, 100)
ROSSO = (176, 36, 42)
MISURE = {'grande': 0.86, 'media': 0.66, 'piccola': 0.46}

# Come si comportano i testi in ogni impaginazione («ricette»). Ogni voce eredita da 'base'.
#  align        allineamento dei testi del fronte
#  a_style/a_caps/a_tr/a_size   autore: stile, maiuscolo, spaziatura (millesimi di em), corpo
#  t_caps/t_tr  titolo: maiuscolo e spaziatura;  t_max/t_min/t_righe: corpo massimo, minimo, righe massime
#  t_lead       interlinea del titolo (× corpo)   margine: 'stretto'|'normale'|'ampio'   logo: 'centro'|'sinistra'
RICETTE = {
    'base': dict(align='CenterAlign', a_style='Regular', a_caps=True, a_tr=120, a_size=13, t_caps=False, t_tr=0,
                 t_max=44, t_min=20, t_righe=3, t_lead=1.06, margine='normale', logo='centro'),
    'riquadro': dict(t_max=34, t_min=18),
    'cornice': dict(t_max=30, t_min=16),
    'collana': dict(t_max=32, t_min=16),
    'fascia': dict(t_max=34, t_min=18, t_righe=2),
    'tipografica': dict(t_max=58, t_min=24, t_righe=4, margine='ampio'),
    'vignetta': dict(t_max=40, t_min=20),
    'biblioteca': dict(a_style='Italic', a_caps=False, a_tr=0, a_size=13, t_caps=True, t_tr=70, t_max=26, t_min=14,
                       t_righe=4),
    'bianca': dict(align='LeftAlign', a_caps=False, a_tr=0, a_size=15, t_tr=-10, t_max=44, t_min=22, t_righe=4,
                   logo='sinistra'),
    'classica': dict(a_tr=220, a_size=12.5, t_tr=-5, t_max=42, t_min=22, t_lead=1.03, margine='ampio'),
    'gigante': dict(align='LeftAlign', a_caps=True, a_tr=80, a_size=12, t_caps=True, t_tr=-15, t_max=150, t_min=40,
                    t_righe=5, t_lead=0.9, margine='stretto', logo='sinistra'),
    'verticale': dict(align='LeftAlign', a_caps=True, a_tr=150, a_size=11, t_caps=False, t_tr=-10, t_max=160,
                      t_min=36, t_righe=1, t_lead=0.95, margine='normale', logo='sinistra'),
    'griglia': dict(align='LeftAlign', a_caps=False, a_tr=0, a_size=14, t_caps=False, t_tr=-10, t_max=40, t_min=22,
                    t_righe=4, t_lead=1.02, margine='normale', logo='sinistra'),
    'oggetto': dict(a_caps=True, a_tr=200, a_size=9.5, t_tr=0, t_max=22, t_min=14, t_righe=2, margine='ampio'),
    'bicromia': dict(align='LeftAlign', a_caps=True, a_tr=150, a_size=11, t_tr=-10, t_max=40, t_min=20, t_righe=3,
                     logo='sinistra'),
    'stirata': dict(a_caps=True, a_tr=200, a_size=11, t_caps=True, t_tr=40, t_max=40, t_min=18, t_righe=3),
    'galleria': dict(align='LeftAlign', a_style='Italic', a_caps=False, a_tr=0, a_size=12, t_tr=0, t_max=24,
                     t_min=15, t_righe=3, margine='ampio'),
    'tondo': dict(a_caps=True, a_tr=180, a_size=11, t_tr=-5, t_max=36, t_min=18, t_righe=3),
}


def ricetta(layout):
    r = dict(RICETTE['base'])
    r.update(RICETTE.get('classica' if layout in CLASSICHE else layout, {}))
    return r


SEGNAPOSTO = {
    'titolo': 'Titolo del libro', 'sottotitolo': '', 'autore': 'Nome Autore', 'editore': 'Editore',
    'quarta': 'Testo della quarta di copertina. Qui va la presentazione del libro: poche righe che '
              'raccontano di cosa parla e perché leggerlo, senza svelare il finale. Di solito tra le 120 e le '
              '200 parole.',
    'bio': 'Nome Autore è nato a … Qui due o tre righe sull’autore: cosa fa, cosa ha scritto, dove vive.',
    'aletta anteriore': 'Testo dell’aletta anteriore: la presentazione più lunga del libro.',
    'aletta posteriore': 'Nota sull’autore, con eventuale foto.',
}


# ---------------------------------------------------------------- file in ingresso
def classify(files):
    pdfs = [f for f in files if f.lower().endswith('.pdf')]
    txts = [f for f in files if f.lower().endswith('.txt')]
    imgs = [f for f in files if f.lower().endswith(IMG_EXT)]
    interior = None
    if pdfs:
        def npages(p):
            try:
                from pypdf import PdfReader
                return len(PdfReader(p).pages)
            except Exception:
                return 0
        interior = max(pdfs, key=npages)
    logo = next((f for f in imgs if re.search(r'logo|marchio', os.path.basename(f), re.I)), None)
    author = next((f for f in imgs if f != logo and re.search(r'autore|autrice|author|ritratto', os.path.basename(f), re.I)), None)
    back = next((f for f in imgs if f not in (logo, author) and
                 re.search(r'quarta|retro|back', os.path.basename(f), re.I)), None)
    rest = [f for f in imgs if f not in (logo, author, back)]

    def area(f):
        try:
            im = Image.open(f)
            return im.width * im.height
        except Exception:
            return 0
    if logo is None and len(rest) >= 3:
        logo = min(rest, key=area)                      # tre immagini: la più piccola è il logo
        rest = [f for f in rest if f != logo]
    elif logo is None and len(rest) == 2:
        def score(f):
            try:
                im = Image.open(f)
                alpha = im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info)
                return (0 if alpha else 1, im.width * im.height)
            except Exception:
                return (2, 0)
        logo = min(rest, key=score)
        rest = [f for f in rest if f != logo]
    rest.sort(key=area, reverse=True)
    cover = rest[0] if rest else None
    second = rest[1] if len(rest) > 1 else None
    if back is None and second is not None and not re.search(r'second|vignett|sotto|2', os.path.basename(second), re.I):
        back, second = second, None      # due immagini: la seconda va in quarta (si cambia nella finestra)
    return cover, logo, interior, (txts[0] if txts else None), second, author, back


RUOLI = [('copertina', 'Copertina (immagine principale)'), ('quarta', 'Quarta (a destra di codice e prezzo)'),
         ('seconda', 'Seconda illustrazione (Vignetta)'), ('autore', 'Foto dell’autore (in quarta)'),
         ('logo', 'Logo dell’editore'), ('no', 'Non usare')]


def image_files(files):
    return [f for f in files if f.lower().endswith(IMG_EXT)]


def guess_roles(files):
    """Ruolo indovinato per ogni immagine (dal nome del file e dalla forma): la finestra lo propone, si cambia lì."""
    cover, logo, interior, txt, second, author, back = classify(files)
    r = {}
    for f in image_files(files):
        r[f] = ('copertina' if f == cover else 'logo' if f == logo else 'autore' if f == author else
                'quarta' if f == back else 'seconda' if f == second else 'no')
    return r


def assign(files, scelte):
    """Come classify, ma con i ruoli scelti nella finestra (chiavi img1, img2… nell'ordine dei file)."""
    cover, logo, interior, txt, second, author, back = classify(files)
    imgs = image_files(files)
    if not any(('img%d' % (i + 1)) in scelte for i in range(len(imgs))):
        return cover, logo, interior, txt, second, author, back
    roles = guess_roles(files)
    for i, f in enumerate(imgs):
        v = scelte.get('img%d' % (i + 1))
        if v in dict(RUOLI):
            roles[f] = v
    pick = lambda k: next((f for f in imgs if roles[f] == k), None)
    return pick('copertina'), pick('logo'), interior, txt, pick('seconda'), pick('autore'), pick('quarta')


def tipografia(s):
    """Apostrofi e virgolette tipografiche, puntini di sospensione, lineette: quello che si scrive di fretta nella
    finestra o nel .txt diventa giusto per la stampa."""
    if not s:
        return s
    s = re.sub(r"(\w)'(\w)", '\\1’\\2', s)                   # l'amico → l’amico
    s = re.sub(r"(^|[\s(\[«“])'", '\\1‘', s)
    s = s.replace("'", '’')
    s = re.sub(r'(^|[\s(\[])"', '\\1«', s)
    s = s.replace('"', '»')
    s = re.sub(r'\.\.\.', '…', s)
    s = re.sub(r'(?<=\s)-(?=\s)', '–', s)
    s = re.sub(r'[ \t]{2,}', ' ', s)
    return s


def format_prezzo(s):
    """«16» → «€ 16,00», «16.5» → «€ 16,50», «€16,00» → «€ 16,00»."""
    if not s:
        return s
    m = re.match(r'^\s*(?:€|eur|euro)?\s*(\d+)(?:[.,](\d{1,2}))?\s*(?:€|eur|euro)?\s*$', s, re.I)
    if not m:
        return s.strip()
    return '€ %s,%s' % (m.group(1), (m.group(2) or '00').ljust(2, '0'))


def read_texts(path):
    t = {}
    if not path:
        return t
    block = None
    for line in open(path, encoding='utf-8', errors='replace').read().splitlines():
        m = re.match(r'^\s*\[(.+?)\]\s*$', line)
        if m:
            block = m.group(1).strip().lower()
            if block in ('autore', "l'autore", 'l’autore', 'bio'):
                block = 'bio'
            t[block] = ''
            continue
        if block:
            t[block] += line + '\n'
            continue
        m = re.match(r'^\s*([\wàèéìòù ]+?)\s*:\s*(.*)$', line)
        if m:
            t[m.group(1).strip().lower()] = m.group(2).strip()
    alias = {'a cura di': 'curatori', 'curatore': 'curatori', 'curatela': 'curatori', 'crediti': 'credito',
             'credito foto': 'credito', 'in copertina': 'credito', 'sinossi': 'quarta', 'biografia': 'bio',
             'occhiello': 'nota', 'sopratitolo': 'collana'}
    for k in list(t):
        t[k] = re.sub(r'\n{3,}', '\n\n', t[k]).strip()
        if k in alias and not t.get(alias[k]):
            t[alias[k]] = t.pop(k)
    return t


def read_interior(path):
    from pypdf import PdfReader
    r = PdfReader(path)
    p = r.pages[0]
    box = p.trimbox if p.get('/TrimBox') else p.mediabox
    w, h = float(box.width) / PT, float(box.height) / PT
    meta = r.metadata or {}
    title = (meta.get('/Title') or '').strip()
    author = (meta.get('/Author') or '').strip()
    if re.search(r'template|untitled|senza titolo|\.indd|\.afpub|microsoft word', title, re.I):
        title = ''
    return {'pages': len(r.pages), 'w': round(w, 1), 'h': round(h, 1), 'title': title, 'author': author}


# ---------------------------------------------------------------- colori e caratteri
def lum(rgb):
    r, g, b = [c / 255 for c in rgb]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def text_on(bg):
    """Bianco o quasi nero, quello che si legge meglio sul fondo (contrasto vero, non soglia di luminosità)."""
    dark = (29, 29, 27)
    return (255, 255, 255) if contrast((255, 255, 255), bg) > contrast(dark, bg) else dark


def auto_color(img, layout):
    """Colore di fondo preso dall'immagine: il colore principale, reso più scuro e meno saturo se serve
    perché un titolo chiaro ci si legga sopra."""
    small = img.convert('RGB').resize((120, int(120 * img.height / img.width) or 1))
    pal = small.quantize(colors=6, method=Image.Quantize.MEDIANCUT)
    counts = sorted(pal.getcolors(), reverse=True)
    palette = pal.getpalette()
    cols = [tuple(palette[i * 3:i * 3 + 3]) for _, i in counts]
    # il più presente con un minimo di colore, altrimenti il più presente
    pick = next((c for c in cols if colorsys.rgb_to_hsv(*[v / 255 for v in c])[1] > 0.18), cols[0])
    h, s, v = colorsys.rgb_to_hsv(*[x / 255 for x in pick])
    s, v = min(s, 0.45), min(v, 0.40)              # fondo scuro e quieto: l'immagine resta protagonista
    return tuple(int(round(c * 255)) for c in colorsys.hsv_to_rgb(h, s, v))


def adapt_logo(img, ink):
    """Logo a una tinta (nero su bianco, o già trasparente) → PNG trasparente nel colore dei testi, così sta bene
    anche su un fondo scuro. Un logo a colori resta com'è. Restituisce (immagine, cambiato?)"""
    rgba = img.convert('RGBA')
    small = rgba.copy()
    small.thumbnail((200, 200))
    px = [p for p in (small.get_flattened_data() if hasattr(small, 'get_flattened_data') else small.getdata()) if p[3] > 128]
    if not px:
        return img, False
    sat = sum(colorsys.rgb_to_hsv(*[v / 255 for v in p[:3]])[1] for p in px) / len(px)
    if sat > 0.25:
        return img, False
    has_alpha = img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info)
    a0 = rgba.getchannel('A')
    if has_alpha and a0.getextrema()[0] < 250:
        alpha = a0
    else:
        g = ImageOps.autocontrast(rgba.convert('L'))
        alpha = ImageOps.invert(g)
    out = Image.new('RGBA', rgba.size, tuple(ink) + (0,))
    out.putalpha(alpha)
    out.info['dpi'] = img.info.get('dpi', (300, 300))
    return out, True


def trim_logo(img):
    """Toglie i margini vuoti attorno al logo (trasparenti o del colore del bordo): le misure e gli allineamenti
    valgono per il segno, non per la cornice del file."""
    try:
        if has_alpha(img):
            bbox = img.convert('RGBA').getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
        else:
            rgb = img.convert('RGB')
            bg = Image.new('RGB', rgb.size, rgb.getpixel((0, 0)))
            from PIL import ImageChops
            diff = ImageChops.difference(rgb, bg).convert('L').point(lambda v: 255 if v > 18 else 0)
            bbox = diff.getbbox()
        if bbox and (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]) < img.width * img.height * 0.98:
            out = img.crop(bbox)
            out.info['dpi'] = img.info.get('dpi', (300, 300))
            return out, True
    except Exception:
        pass
    return img, False


def parse_hex(s):
    m = re.match(r'^#?([0-9a-f]{6})$', (s or '').strip(), re.I)
    return tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)) if m else None


def hexs(rgb):
    return '#%02X%02X%02X' % tuple(int(v) for v in rgb[:3])


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def tone_of(bg, ratio=3.6):
    """Lo stesso colore del fondo, più scuro (o più chiaro su un fondo scuro) quanto basta a leggersi:
    il «tono su tono» delle copertine illustrate."""
    h, s, v = colorsys.rgb_to_hsv(*[c / 255 for c in bg])
    dark = lum(bg) > 0.16
    for k in range(1, 80):
        t = k / 80
        if dark:
            v2, s2 = v * (1 - t), min(1.0, s + (1 - s) * 0.5 * t) if s > 0.06 else s
        else:
            v2, s2 = v + (1 - v) * t, s * (1 - t * 0.8)
        col = tuple(int(round(c * 255)) for c in colorsys.hsv_to_rgb(h, s2, v2))
        if contrast(col, bg) >= ratio:
            return col
    return (24, 24, 24) if dark else (250, 250, 250)


def ensure_contrast(col, bg, ratio=3.0):
    """Scurisce (o schiarisce) un colore finché si legge sul fondo."""
    if contrast(col, bg) >= ratio:
        return tuple(col)
    target = (0, 0, 0) if contrast((0, 0, 0), bg) > contrast((255, 255, 255), bg) else (255, 255, 255)
    for k in range(1, 21):
        t = k / 20
        c2 = tuple(int(round(a + (b - a) * t)) for a, b in zip(col, target))
        if contrast(c2, bg) >= ratio:
            return c2
    return target


def pastel_of(rgb):
    h, s, v = colorsys.rgb_to_hsv(*[c / 255 for c in rgb])
    return tuple(int(round(c * 255)) for c in colorsys.hsv_to_rgb(h, min(s, 0.20), 0.89))


def pick_by_title(names, title):
    """Scelta stabile da una tavolozza: lo stesso titolo dà sempre lo stesso colore, titoli diversi colori diversi
    (come le collane che cambiano tinta a ogni uscita)."""
    import zlib
    return names[zlib.crc32((title or 'copertina').encode('utf-8')) % len(names)]


# ---------------------------------------------------------------- illustrazioni scontornate
def has_alpha(img):
    return img.mode in ('RGBA', 'LA', 'PA') or (img.mode == 'P' and 'transparency' in img.info)


def _border_bg(arr):
    """Colore del bordo dell'immagine e se è uniforme su tutti e quattro i lati (fondo di un disegno)."""
    import numpy as np
    k = max(2, min(arr.shape[:2]) // 60)
    sides = [arr[:k].reshape(-1, 3), arr[-k:].reshape(-1, 3), arr[:, :k].reshape(-1, 3), arr[:, -k:].reshape(-1, 3)]
    allpx = np.concatenate(sides)
    med = np.median(allpx, axis=0)
    mad = np.median(np.abs(allpx - med).max(axis=1))
    spread = max(float(np.abs(np.median(sd, axis=0) - med).max()) for sd in sides)
    return med, (spread < 16 and mad < 10)


def _hsv(img):
    import numpy as np
    return np.asarray(img.convert('RGB').convert('HSV')).astype(np.float32) / 255


def key_out(img, bgc, mono):
    """Toglie il fondo uniforme: trasparenza proporzionale alla distanza dal colore del fondo e colori «ripuliti»
    dal fondo, così i bordi del tratto non restano bianchi su un fondo colorato."""
    import numpy as np
    arr = np.asarray(img.convert('RGBA')).astype(np.float32)
    rgb, a0 = arr[..., :3], arr[..., 3] / 255
    bg = np.asarray(bgc, np.float32)
    dist = np.sqrt(((rgb - bg) ** 2).sum(axis=2) / 3)
    t0 = 10.0
    t1 = max(60.0, float(np.percentile(dist, 99.5)) * 0.85) if mono else 55.0
    al = np.clip((dist - t0) / (t1 - t0), 0, 1)
    col = np.clip((rgb - (1 - al[..., None]) * bg) / np.maximum(al, 0.02)[..., None], 0, 255)
    out = Image.fromarray(np.dstack([col, al * a0 * 255]).astype(np.uint8), 'RGBA')
    return out


def autocrop(img):
    bbox = img.getchannel('A').point(lambda v: 255 if v > 10 else 0).getbbox()
    if not bbox:
        return img
    pad = int(max(img.size) * 0.015)
    x0, y0, x1, y1 = bbox
    return img.crop((max(0, x0 - pad), max(0, y0 - pad), min(img.width, x1 + pad), min(img.height, y1 + pad)))


def _dominant(px_rgb, px_h):
    """Il colore più presente tra i pixel colorati (per tinta), come media dei pixel di quella tinta."""
    import numpy as np
    bins = (px_h * 18).astype(int) % 18
    top = np.bincount(bins, minlength=18).argmax()
    sel = px_rgb[bins == top]
    return tuple(int(round(v * 255)) for v in sel.mean(axis=0))


def prepare_art(img, scontorna='auto'):
    """Prepara l'immagine: riconosce se è scontornata (o la scontorna se ha il fondo uniforme), la ritaglia
    sul disegno, e capisce se è a una tinta, con un colore d'accento o a colori."""
    import numpy as np
    dpi = img.info.get('dpi', (300, 300))
    info = {'cut': False, 'keyed': False, 'mono': False, 'accent': None, 'main': None, 'ink': None}
    rgba = img.convert('RGBA')
    if has_alpha(img) and (np.asarray(rgba.getchannel('A')) < 128).mean() > 0.01:
        info['cut'] = True
    elif scontorna != 'tieni':
        small = img.convert('RGB')
        small.thumbnail((400, 400))
        arr = np.asarray(small).astype(np.float32)
        bgc, uniform = _border_bg(arr)
        close = float((np.abs(arr - bgc).max(axis=2) < 28).mean())
        if scontorna == 'togli' or (uniform and close > 0.30):
            far = np.abs(arr - bgc).max(axis=2) > 40
            hs = _hsv(small)
            colored = far & (hs[..., 1] > 0.30) & (hs[..., 2] > 0.25)
            mono = colored.sum() < 0.05 * max(1, far.sum())
            rgba = key_out(rgba, bgc, mono)
            info.update(cut=True, keyed=True, keyed_bg=tuple(int(v) for v in bgc))
    out = autocrop(rgba) if info['cut'] else img
    # analisi dei colori
    sm = out.convert('RGBA')
    sm.thumbnail((256, 256))
    a = np.asarray(sm.getchannel('A')).astype(np.float32) / 255
    rgb = np.asarray(sm.convert('RGB')).astype(np.float32) / 255
    hs = _hsv(sm)
    op = a > 0.6 if info['cut'] else np.ones(a.shape, bool)
    n = max(1, int(op.sum()))
    # un colore «vero» è saturo e non troppo scuro (i bordi scuri e tinti di un fondo tolto non contano)
    colored = op & (hs[..., 1] > 0.38) & (hs[..., 2] > 0.38)
    kh, ks, _ = colorsys.rgb_to_hsv(*[v / 255 for v in info.get('keyed_bg', (255, 255, 255))])
    if info.get('keyed') and colored.sum() and ks > 0.12:  # una carta bianca o grigia non ha tinta: niente da escludere
        dh = np.abs(hs[..., 0] - kh)
        colored &= np.minimum(dh, 1 - dh) > 0.06          # la tinta del fondo tolto non è un accento
    frac = colored.sum() / n
    info['frac_colore'] = float(frac)
    if colored.sum() > 10:
        info['main'] = _dominant(rgb[colored], hs[..., 0][colored])
    if info['cut']:
        # un tratto con un solo colore (una tinta, anche se riempie molto rispetto a linee sottili) è un disegno a
        # una tinta con un tocco di colore; più tinte diverse fanno un'illustrazione a colori
        una_tinta = False
        if info['main']:
            mh = colorsys.rgb_to_hsv(*[v / 255 for v in info['main']])[0]
            dh = np.abs(hs[..., 0][colored] - mh)
            una_tinta = float((np.minimum(dh, 1 - dh) < 0.06).mean()) > 0.85
        if frac < 0.015:
            info['mono'] = True
        elif frac < 0.35 or (una_tinta and frac < 0.6):
            info['mono'] = True
            info['accent'] = info['main']
        neutral = op & ~colored
        if neutral.sum():
            dark = neutral & (hs[..., 2] < 0.5)
            px = rgb[dark] if dark.sum() > 20 else rgb[neutral]
            info['ink'] = tuple(int(round(v * 255)) for v in np.median(px, axis=0))
    out.info['dpi'] = dpi
    return out, info


def recolor(img, target):
    """Ricolora un disegno a una tinta: il tratto (bianchi, grigi e neri) diventa del colore scelto con la
    trasparenza secondo il nero, i tocchi di colore restano com'erano."""
    import numpy as np
    arr = np.asarray(img.convert('RGBA')).astype(np.float32)
    hs = _hsv(img)
    neutral = ~((hs[..., 1] > 0.38) & (hs[..., 2] > 0.38))
    L = (0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]) / 255
    newa = arr[..., 3] * np.clip(1 - L, 0, 1) ** 0.8
    out = arr.copy()
    out[neutral, 0], out[neutral, 1], out[neutral, 2] = target
    out[neutral, 3] = newa[neutral]
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
    im.info['dpi'] = img.info.get('dpi', (300, 300))
    return im


FONT_DIRS = ['~/Library/Fonts', '/Library/Fonts', '/System/Library/Fonts', '/System/Library/Fonts/Supplemental',
             '/System/Library/AssetsV2/com_apple_MobileAsset_Font7', '/usr/share/fonts', '~/.fonts',
             '~/Library/Application Support/Adobe/CoreSync/plugins/livetype'] + \
            [d for d in os.environ.get('COPERTINA_FONTS', '').split(':') if d]
FONT_EXT = ('.ttf', '.otf', '.ttc', '.otc')


def _norm(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


@functools.lru_cache(maxsize=None)
def font_index():
    """Tutti i caratteri installati: {famiglia normalizzata: {stile normalizzato: (file, indice, famiglia, stile,
    variante)}}. Legge i nomi veri dentro i file (anche le raccolte .ttc del Mac e i caratteri variabili), così
    «EB Garamond Medium» o «Avenir Next Demi Bold» si trovano anche se il file si chiama in un altro modo.
    L'elenco si salva in una cache e si rifà solo se le cartelle cambiano."""
    dirs = [os.path.expanduser(d) for d in FONT_DIRS]
    sig = []
    for d in dirs:
        try:
            sig.append('%s:%d' % (d, int(os.stat(d).st_mtime)))
        except OSError:
            pass
    cache = os.path.expanduser('~/Library/Caches/Pecia/caratteri.json')  # accanto alla cartella cartella_cache()
    if not os.path.isdir(os.path.expanduser('~/Library')):
        cache = os.path.expanduser('~/.cache/pecia_caratteri.json')
    try:
        c = json.load(open(cache, encoding='utf-8'))
        if c.get('sig') == sig and c.get('v') == 2:
            return {k: {s: tuple(v) for s, v in d.items()} for k, d in c['idx'].items()}
    except Exception:
        pass
    idx = {}
    seen = set()
    for d in dirs:
        for f in glob.glob(os.path.join(d, '**', '*'), recursive=True):
            if not f.lower().endswith(FONT_EXT) or f in seen:
                continue
            seen.add(f)
            for i in range(64):
                try:
                    ft = ImageFont.truetype(f, 10, index=i)
                except Exception:
                    break
                fam, st = ft.getname()
                if not fam:
                    continue
                names = [None]
                try:
                    names = [n.decode() if isinstance(n, bytes) else n for n in ft.get_variation_names()] or [None]
                except Exception:
                    pass
                for vn in names:
                    style = vn or st or 'Regular'
                    idx.setdefault(_norm(fam), {}).setdefault(_norm(style), (f, i, fam, style, vn))
                if not f.lower().endswith(('.ttc', '.otc')):
                    break
    try:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        json.dump({'v': 2, 'sig': sig, 'idx': idx}, open(cache, 'w', encoding='utf-8'))
    except Exception:
        pass
    return idx


PESI = {'thin': 100, 'hairline': 100, 'extralight': 200, 'ultralight': 200, 'light': 300, 'book': 400,
        'regular': 400, 'roman': 400, 'normal': 400, 'medium': 500, 'semibold': 600, 'demibold': 600, 'demi': 600,
        'bold': 700, 'extrabold': 800, 'ultrabold': 800, 'heavy': 850, 'black': 900, 'ultra': 900}


def _peso(style):
    s = _norm(style).replace('italic', '').replace('oblique', '')
    best = 400
    for k in sorted(PESI, key=len, reverse=True):
        if k in s:
            return PESI[k]
    return best


def _corsivo(style):
    return bool(re.search(r'italic|oblique|corsivo', style or '', re.I))


@functools.lru_cache(maxsize=None)
def resolve_font(family, style='Regular'):
    """(file, indice, variante, stile trovato) per famiglia e stile; se lo stile non c'è, il più vicino per peso e
    corsivo (es. «SemiBold» → «Bold»). None se la famiglia non è installata."""
    fams = font_index()
    styles = fams.get(_norm(family))
    if not styles:
        # nome scritto in modo diverso («EBGaramond», «EB Garamond 12»)
        k = next((k for k in fams if k.startswith(_norm(family)) or _norm(family).startswith(k)), None)
        styles = fams.get(k) if k else None
    if not styles:
        return None
    want = _norm(style)
    if want in styles:
        f, i, fam, st, vn = styles[want]
        return f, i, vn, st
    if want in ('regular', 'book', 'roman', 'normal'):
        for alt in ('regular', 'book', 'roman', 'normal', 'medium'):
            if alt in styles:
                f, i, fam, st, vn = styles[alt]
                return f, i, vn, st
    w, it = _peso(style), _corsivo(style)
    cands = sorted(styles.values(), key=lambda v: (_corsivo(v[3]) != it, abs(_peso(v[3]) - w), len(v[3])))
    f, i, fam, st, vn = cands[0]
    return f, i, vn, st


def font_styles(family):
    """Gli stili installati di una famiglia, dal più leggero al più nero."""
    styles = font_index().get(_norm(family)) or {}
    return sorted({v[3] for v in styles.values()}, key=lambda s: (_corsivo(s), _peso(s), s))


def find_font(family, style='Regular'):
    """Compatibilità: solo il percorso del file."""
    r = resolve_font(family, style)
    return r[0] if r else None


@functools.lru_cache(maxsize=256)
def pil_font(family, style, size10):
    r = resolve_font(family, style)
    if not r:
        return None
    f, i, vn, st = r
    try:
        ft = ImageFont.truetype(f, size10, index=i)
        if vn:
            ft.set_variation_by_name(vn)
        return ft
    except Exception:
        return None


class Measure:
    """Misure dei testi con le metriche vere del carattere installato (stima se non c'è). Ogni stile può avere
    la sua famiglia: famiglia dei titoli e famiglia dei testi."""

    def __init__(self, family, title_family=None):
        self.family = family
        self.title_family = title_family or family

    def width(self, text, size, style='Regular', caps=False, tracking=0, family=None):
        if caps:
            text = text.upper()
        fam = family or (self.title_family if style == '@titolo' else self.family)
        if style == '@titolo':
            style = self.title_style
        f = pil_font(fam, style, int(round(size * 10)))
        track = len(text) * size * tracking / 1000 / PT
        if f is None:
            return len(text) * size * (0.62 if caps else 0.47) / PT + track   # stima: mezzo em a lettera
        return f.getlength(text) / 10 / PT + track           # in mm

    def wrap(self, text, size, width_mm, style='Regular', caps=False, tracking=0):
        lines, cur = [], ''
        for word in text.split():
            t = (cur + ' ' + word).strip()
            if cur and self.width(t, size, style, caps, tracking) > width_mm:
                lines.append(cur)
                cur = word
            else:
                cur = t
        if cur:
            lines.append(cur)
        return lines or ['']

    def balanced_width(self, text, size, width_mm, style='Regular', caps=False, tracking=0):
        """Larghezza della cornice che fa andare a capo il titolo in righe di lunghezza simile (niente parola
        orfana): si cercano le interruzioni che rendono più corta la riga più lunga, e si controlla che a quella
        larghezza l'impaginatore vada a capo proprio lì. Restituisce None se non serve o non funziona."""
        words = text.split()
        greedy = self.wrap(text, size, width_mm, style, caps, tracking)
        n = len(greedy)
        if n < 2 or len(words) < 3:
            return None
        import itertools
        best = None
        for cuts in itertools.combinations(range(1, len(words)), n - 1):
            idx = (0,) + cuts + (len(words),)
            lines = [' '.join(words[idx[i]:idx[i + 1]]) for i in range(n)]
            mw = max(self.width(l, size, style, caps, tracking) for l in lines)
            if best is None or mw < best[0]:
                best = (mw, lines)
        frame = min(width_mm, best[0] * 1.03 + 1.5)
        if self.wrap(text, size, frame, style, caps, tracking) == best[1] and best[1] != greedy:
            return frame
        return None

    def fit(self, text, width_mm, max_size, min_size, max_lines, style='Regular', caps=False, tracking=0):
        size = max_size
        while size > min_size:
            lines = self.wrap(text, size, width_mm, style, caps, tracking)
            if len(lines) <= max_lines and all(self.width(l, size, style, caps, tracking) <= width_mm for l in lines):
                return size, lines
            size -= 1
        return min_size, self.wrap(text, min_size, width_mm, style, caps, tracking)


# ---------------------------------------------------------------- codice a barre EAN-13
L_CODE = ['0001101', '0011001', '0010011', '0111101', '0100011', '0110001', '0101111', '0111011', '0110111', '0001011']
G_CODE = ['0100111', '0110011', '0011011', '0100001', '0011101', '0111001', '0000101', '0010001', '0001001', '0010111']
R_CODE = ['1110010', '1100110', '1101100', '1000010', '1011100', '1001110', '1010000', '1000100', '1001000', '1110100']
PARITY = ['LLLLLL', 'LLGLGG', 'LLGGLG', 'LLGGGL', 'LGLLGG', 'LGGLLG', 'LGGGLL', 'LGLGLG', 'LGLGGL', 'LGGLGL']


def isbn13(s):
    d = re.sub(r'[^0-9Xx]', '', s or '')
    if len(d) == 10:
        core = '978' + d[:9]
    elif len(d) == 13:
        core = d[:12]
    else:
        return None, 'L’ISBN deve avere 10 o 13 cifre.'
    check = (10 - sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(core)) % 10) % 10
    full = core + str(check)
    if len(d) == 13 and d[12] != str(check):
        return full, 'Attenzione: l’ultima cifra dell’ISBN %s non torna (dovrebbe essere %d). Controlla il numero.' % (d, check)
    return full, None


def isbn_hyphen(full, given):
    g = re.sub(r'[^0-9Xx-]', '', given or '')
    return g if g.count('-') >= 3 and len(re.sub(r'\D', '', g)) == 13 else full


def ean13_modules(code):
    first, left, right = int(code[0]), code[1:7], code[7:]
    bits = '101'
    for i, ch in enumerate(left):
        bits += (L_CODE if PARITY[first][i] == 'L' else G_CODE)[int(ch)]
    bits += '01010'
    for ch in right:
        bits += R_CODE[int(ch)]
    return bits + '101'


# ---------------------------------------------------------------- impaginazione
class Cover:
    """Tutte le misure in mm dall'angolo in alto a sinistra del file (abbondanza/rimbocco compresi).

    Regole comuni a tutte le impaginazioni (vedi REGOLE e MARGINI):
    - una gabbia per il fronte e una uguale per la quarta: margine dal rifilo secondo la ricetta, mai meno di 5 mm;
    - tre righe orizzontali condivise da fronte, dorso e quarta: Y_CAP (cima delle maiuscole della prima riga),
      LB (riga di base: fondo del logo, dell'editore sul dorso, del codice a barre) e il centro ottico tra le due;
    - testi del dorso su un'unica linea di base, ad almeno 2,5 mm dalle pieghe; sotto i 6,5 mm solo il titolo;
    - corpi minimi: 7 pt, 8,5 pt per il testo chiaro su fondo scuro."""

    def __init__(self, g, opt, texts, cover_img, logo_img, measure, img2=None, author_img=None, back_img=None):
        self.g, self.o, self.t, self.img, self.logo, self.m = g, opt, texts, cover_img, logo_img, measure
        self.W, self.H, self.e, self.ph = g['W'], g['H'], g['edge'], g['panel_h']
        self.p = {}
        for k, x, w in g['panels']:
            self.p.setdefault(k, []).append((x, w))
        self.items = []      # (livello, tipo, dati)
        self.extra = {'velo': velo_image()}   # immagini generate (velatura sfumata, bicromia, stirata…)
        if img2 is not None:
            self.extra['cover2'] = img2
        if author_img is not None:
            self.extra['autore'] = author_img
        if back_img is not None:
            self.extra['quarta'] = back_img
        self.prof = opt.get('prof') or PROFILI.get(opt.get('profilo', 'generico'), PROFILI['generico'])
        # righe d'allineamento comuni a fronte, dorso e quarta
        e_, ph_, s_ = g['edge'], g['panel_h'], g['safe']
        tg = REGOLE['taglio']
        self.Y_CAP = e_ + max(s_ + 8, tg + 8, ph_ * 0.075)     # cima delle maiuscole della prima riga
        self.LB = e_ + ph_ - max(s_ + 6, tg + 6, ph_ * 0.06)   # riga di base: logo, dorso, codice
        self.cut = bool(opt.get('cut'))       # immagine scontornata: niente ritaglio né cornice
        self.report = []
        self.styles, self.guides = {}, []
        self.k = ph_ / 210.0                   # le spaziature crescono con il formato
        self.logo_wh = self.logo_box()

    def sp(self, name):
        return REGOLE['spazi'][name] * self.k

    def logo_box(self, scale=1.0):
        """Misura ottica del logo del fronte (mm): stessa superficie per ogni forma, entro limiti di altezza e
        larghezza. Senza logo: l'altezza della riga dell'editore."""
        fw = self.panel('front')[1]
        if self.logo is None:
            return None, 6.0 * self.k
        ar = self.logo.width / self.logo.height
        area = REGOLE['logo_area'] * fw * self.ph * scale ** 2
        h = (area / ar) ** 0.5
        h = min(max(h, REGOLE['logo_h_min'] * scale), self.ph * REGOLE['logo_h_max'] * scale)
        w = h * ar
        if w > fw * REGOLE['logo_w_max'] * scale:
            w = fw * REGOLE['logo_w_max'] * scale; h = w / ar
        if w < fw * REGOLE['logo_w_min'] * scale:
            w = fw * REGOLE['logo_w_min'] * scale; h = w / ar
        return w, h

    def panel(self, k, i=0):
        return self.p[k][i]

    def add(self, layer, kind, **d):
        self.items.append((layer, kind, d))

    def front_bleed_box(self):
        """Area «al vivo» del fronte: fino al bordo del file se dopo il fronte c'è solo abbondanza."""
        fx, fw = self.panel('front')
        ks = [k for k, _, _ in self.g['panels']]
        i = ks.index('front')
        outer = all(k in ('bleed', 'wrap') for k in ks[i + 1:])
        x1 = self.W if outer else fx + fw
        return fx, 0, x1 - fx, self.H

    def margin(self, width, kind=None):
        """Margine dei testi dal rifilo per un pannello largo width (regola comune)."""
        R = ricetta(self.o['layout'])
        return MARGINI[kind or R['margine']](width, self.g['safe'])

    def title_h(self, n, size, lead=None):
        lead = lead or ricetta(self.o['layout'])['t_lead']
        return n * size * lead / PT + size * 0.28 / PT

    # ------------------------------------------------------------------ fronte
    def build(self):
        o, g, t = self.o, self.g, self.t
        fx, fw = self.panel('front')
        bx, bw = self.panel('back')
        e, ph, s = self.e, self.ph, g['safe']
        hz = g['hinge_zone'] or 0
        lay = o['layout']
        R = ricetta(lay)
        M = self.margin(fw)
        sx0, sx1 = fx + M + hz, fx + fw - M
        sy0, sy1 = e + M, self.LB                         # in basso tutto si ferma sulla riga di base
        cw = sx1 - sx0                                    # larghezza utile del fronte
        self.gabbia = (sx0, sy0, cw, sy1 - sy0)

        # ---- sfondo
        self.add('Sfondo', 'rect', x=0, y=0, w=self.W, h=self.H, fill='Fondo', name='Fondo copertina')

        # ---- immagine: casi che cambiano impaginazione
        if self.cut and o['estensione'] == 'tutta':
            self.report.append('L’illustrazione è scontornata: la metto solo sul fronte.')
            o['estensione'] = 'fronte'
        if self.cut and lay in ('vivo', 'fascia', 'stirata', 'bicromia'):
            self.report.append('Con un’illustrazione scontornata «%s» diventa «Vignetta».' % LAYOUTS[lay].split(' (')[0])
            lay = o['layout'] = 'vignetta'
            R = ricetta(lay)
        if 'cover2' in self.extra and lay != 'vignetta':
            self.report.append('La seconda illustrazione si usa solo nella «Vignetta»: qui non c’è.')
        frac = MISURE.get(o.get('misura', 'grande'), 0.86)
        if self.img and o['estensione'] == 'tutta':
            if lay in ('vivo', 'riquadro', 'cornice', 'collana', 'fascia', 'tipografica', 'biblioteca', 'bianca'):
                self.add('Immagini', 'image', x=0, y=0, w=self.W, h=self.H, focus=o['focus'],
                         name='Immagine (tutta la copertina)')
                if lay != 'vivo':
                    self.report.append('Con l’immagine su tutta la copertina «%s» diventa «al vivo».' % LAYOUTS[lay])
                    lay = o['layout'] = 'vivo'
                    R = ricetta(lay)
            else:
                self.report.append('«%s» usa l’immagine solo sul fronte.' % LAYOUTS[lay].split(' (')[0])
                o['estensione'] = 'fronte'
        if lay in CON_IMMAGINE and self.img is None:
            self.report.append('Nessuna immagine: al suo posto c’è una cornice vuota da riempire in Affinity.')
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        sotto = t.get('sottotitolo', '')
        autore = t.get('autore') or SEGNAPOSTO['autore']
        logo_h = self.logo_wh[1]                         # altezza vera del logo (uguale in tutte)

        if lay in CLASSICHE:
            self.build_classica(lay == 'classica_foto', frac)

        elif lay == 'vivo':
            x, y, w, h = self.front_bleed_box()
            if self.img and o['estensione'] != 'tutta':
                self.add('Immagini', 'image', x=x, y=y, w=w, h=h, focus=o['focus'], name='Immagine del fronte')
            elif not self.img:
                self.empty_frame(x, y, w, h)
            if self.img:
                # velatura sfumata (nera in alto, trasparente in basso): si sposta, si allunga o si cancella
                self.add('Velature', 'image', x=x, y=0, w=w, h=e + ph * 0.5, src='velo', fit='stretch',
                         name='Velatura sfumata (per leggere il titolo)')
            self.text_stack(sx0, cw, self.Y_CAP, titolo, sotto, autore, order='ats', cap_first=True)
            self.front_logo(sx0, cw, sy1 - logo_h, logo_h)

        elif lay in ('riquadro', 'cornice'):
            inset = 0
            if lay == 'cornice':
                # filetto sottile a metà tra il rifilo e i testi: tutto il fronte sta dentro la cornice
                inset = min(6.0, cw * 0.05)
                fr = max(s, REGOLE['taglio'])
                self.add('Filetti', 'rect', x=fx + hz + fr, y=e + fr, w=fw - hz - 2 * fr, h=ph - 2 * fr,
                         stroke='Testo', stroke_w=0.25, name='Cornice (filetto)')
            ix0, icw = sx0 + inset, cw - 2 * inset
            bottom_text = self.text_stack(ix0, icw, self.Y_CAP + inset, titolo, sotto, autore, order='ats',
                                          cap_first=True)
            top = bottom_text + 7
            bottom = sy1 - logo_h - 9 - inset
            self.framed_image(ix0, icw, top, bottom, border=(lay == 'cornice'), frac=frac)
            self.front_logo(ix0, icw, sy1 - logo_h - inset * 0.5, logo_h)

        elif lay == 'vignetta':
            # fondo pieno, testi e illustrazione «libera» (senza cornice) nel bianco della pagina, al centro ottico
            pos = o.get('posizione', 'alto')
            two = 'cover2' in self.extra
            th = self.text_stack(sx0, cw, 0, titolo, sotto, autore, order='ats', gap=3, dry=True)
            art_bottom = sy1 - logo_h - 7
            if two:
                ty = sy0 + (sy1 - sy0) * 0.30
                self.place_art(sx0, cw, sy0 + 2, ty - 6, frac * 0.62, name='Illustrazione (sopra)')
                tb = self.text_stack(sx0, cw, ty, titolo, sotto, autore, order='ats', gap=3)
                self.place_art(sx0, cw, tb + 7, art_bottom, frac, src='cover2', name='Illustrazione (sotto)', vpos=0.5)
            elif pos == 'basso':
                ty = art_bottom - th - 2
                self.place_art(sx0, cw, self.Y_CAP, ty - 9, frac, name='Illustrazione', vpos=0.55)
                self.text_stack(sx0, cw, ty, titolo, sotto, autore, order='ats', gap=3)
            else:
                tb = self.text_stack(sx0, cw, self.Y_CAP, titolo, sotto, autore, order='ats', gap=3, cap_first=True)
                self.place_art(sx0, cw, tb + 9, art_bottom, frac, name='Illustrazione', vpos=0.42)
            self.front_logo(sx0, cw, sy1 - logo_h, logo_h)

        elif lay == 'biblioteca':
            # doppio filetto attorno al fronte, una linea divide i testi (in alto) dall'immagine (in basso)
            ins = max(s, REGOLE['taglio'] - 1.5) + 1.0
            X0, X1 = fx + ins + hz, fx + fw - ins
            Y0, Y1 = e + ins, e + ph - ins
            self.double_frame(X0, Y0, X1 - X0, Y1 - Y0)
            div = Y0 + (Y1 - Y0) * 0.38
            for yy in (div - 0.6, div + 0.6):
                self.add('Filetti', 'rect', x=X0 + 1.4, y=yy - 0.07, w=X1 - X0 - 2.8, h=0.14, fill='Testo',
                         name='Filetto divisorio')
            pad = max(5.0, (X1 - X0) * 0.06)
            tx, tw_ = X0 + pad, X1 - X0 - 2 * pad
            collana = t.get('collana', '')
            th = self.text_stack(tx, tw_, 0, titolo, sotto, autore, order='ats', gap=4, dry=True)
            cy0, cy1 = Y0 + pad * 0.8, div - pad * 0.8
            if collana:
                self.add('Testi', 'text', x=tx, y=cy0, w=tw_, h=6, paras=[('Fronte – Collana', collana)], name='Collana')
                cy0 += 8
            ty = cy0 + max(0.0, (cy1 - cy0 - th) / 2)
            self.text_stack(tx, tw_, ty, titolo, sotto, autore, order='ats', gap=4, max_bottom=cy1)
            lh = logo_h
            ly = Y1 - pad * 0.7 - lh
            if self.cut:
                self.place_art(tx, tw_, div + pad, ly - 5, frac, name='Illustrazione', vpos=0.5)
            else:
                self.framed_image(tx, tw_, div + pad, ly - 6, border=True, frac=frac)
            self.front_logo(tx, tw_, ly, lh, keep=True)

        elif lay == 'bianca':
            # carta chiara, un quadrato di colore, testi allineati a sinistra, immagine sulla stessa linea
            q = max(6.0, cw * 0.075)
            self.add('Filetti', 'rect', x=sx0, y=self.Y_CAP, w=q, h=q, fill='Accento', name='Quadrato di colore')
            tb = self.text_stack(sx0, cw * 0.88, self.Y_CAP + q + 7, titolo, sotto, autore, order='ats', gap=4)
            top, bottom = tb + 12, sy1 - logo_h - 10
            if self.cut:
                self.place_art(sx0, cw, top, bottom, frac, name='Illustrazione', align='left', vpos=1.0)
            else:
                self.framed_image(sx0, cw, top, bottom, border=False, frac=frac, align='left', vpos=1.0)
            self.front_logo(sx0, cw, sy1 - logo_h, logo_h)

        elif lay == 'collana':
            # carta chiara, fascia di colore in alto con collana, autore e titolo, immagine sotto
            x, y, w, h = self.front_bleed_box()
            band_h = e + ph * 0.36
            self.add('Sfondo', 'rect', x=x, y=0, w=w, h=band_h, fill='Fascia', name='Fascia (collana)')
            collana = t.get('collana', '')
            yy = self.Y_CAP
            if collana:
                self.add('Testi', 'text', x=sx0, y=yy, w=cw, h=6, paras=[('Fronte – Collana', collana)],
                         name='Collana', fb='CapHeight')
                yy += 10
            self.text_stack(sx0, cw, yy, titolo, sotto, autore, order='ats', max_bottom=band_h - 5,
                            cap_first=not collana)
            self.framed_image(sx0, cw, band_h + ph * 0.06, sy1 - logo_h - 10, border=False, frac=frac)
            self.front_logo(sx0, cw, sy1 - logo_h, logo_h)

        elif lay == 'fascia':
            x, y, w, h = self.front_bleed_box()
            split = e + ph * 0.6
            if self.img:
                self.add('Immagini', 'image', x=x, y=0, w=w, h=split, focus=o['focus'], name='Immagine (fascia alta)')
            else:
                self.empty_frame(x, 0, w, split)
            self.text_stack(sx0, cw, split + ph * 0.045, titolo, sotto, autore, order='tsa',
                            max_bottom=sy1 - logo_h - 4)
            self.front_logo(sx0, cw, sy1 - logo_h, logo_h)

        elif lay == 'gigante':
            self.build_gigante(sx0, cw, sy1, logo_h, frac)
        elif lay == 'verticale':
            self.build_verticale(sx0, cw, sy1, logo_h, frac)
        elif lay == 'griglia':
            self.build_griglia(sx0, cw, sy1, logo_h)
        elif lay == 'oggetto':
            self.build_oggetto(sx0, cw, sy1, logo_h, frac)
        elif lay == 'bicromia':
            self.build_bicromia(sx0, cw, sy1, logo_h)
        elif lay == 'stirata':
            self.build_stirata(sx0, cw, sy1, logo_h)
        elif lay == 'galleria':
            self.build_galleria(sx0, cw, sy1, logo_h, frac)
        elif lay == 'tondo':
            self.build_tondo(sx0, cw, sy1, logo_h, frac)

        else:  # tipografica
            bottom_text = self.text_stack(sx0, cw, self.Y_CAP, titolo, sotto, autore, order='ats', gap=6,
                                          cap_first=True)
            if self.img:
                side = cw * (0.42 if o.get('misura', 'grande') == 'grande' else frac * 0.65)
                ar = self.img.width / self.img.height
                w, h = (side, side / ar) if ar >= 1 else (side * ar, side)
                y = max(bottom_text + 8, sy1 - logo_h - 14 - h)
                self.add('Immagini', 'image', x=sx0 + (cw - w) / 2, y=y, w=w, h=h, focus=o['focus'],
                         fit='fit' if self.cut else 'fill', name='Immagine (piccola)')
            self.front_logo(sx0, cw, sy1 - logo_h, logo_h)

        self.build_spine()
        self.build_back(bx, bw)
        self.build_flaps()
        self.build_guides()

    def build_classica(self, foto, frac):
        """Copertina classica: autore in maiuscoletto spaziato sulla riga
        d'attacco, titolo nel colore d'accento, sottotitolo e nota, al centro il disegno libero o la foto nel
        filetto, in basso i curatori e il logo sulla riga di base."""
        o, t, g = self.o, self.t, self.g
        fx, fw = self.panel('front')
        hz = g['hinge_zone'] or 0
        m = self.margin(fw)
        x, w = fx + m + hz, fw - 2 * m - hz
        R = ricetta(o['layout'])
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        autore = t.get('autore') or SEGNAPOSTO['autore']
        sotto, nota = t.get('sottotitolo', ''), t.get('nota', '')
        y = self.Y_CAP
        ah = R['a_size'] * 1.25 / PT + 1
        self.add('Testi', 'text', x=x, y=y, w=w, h=ah, paras=[('Fronte – Autore', autore)], name='Autore (fronte)',
                 fb='CapHeight')
        y += 7.0
        tsize, tl = self.m.fit(titolo, w * 0.94, R['t_max'], R['t_min'], R['t_righe'], '@titolo', R['t_caps'], R['t_tr'])
        self.styles['Fronte – Titolo'] = tsize
        th = self.title_h(len(tl), tsize)
        bw = self.m.balanced_width(titolo, tsize, w * 0.94, '@titolo', R['t_caps'], R['t_tr'])
        self.add('Testi', 'text', x=x + (w - bw) / 2 if bw else x, y=y, w=bw or w, h=th,
                 paras=[('Fronte – Titolo', titolo)], name='Titolo (fronte)')
        y += th + 1.5
        paras, sh = [], 0
        if sotto:
            sl = self.m.wrap(sotto, 16, w * 0.94, 'Italic')
            paras.append(('Fronte – Sottotitolo', sotto)); sh += len(sl) * 19 / PT + 1.6
        if nota:
            nl = sum(len(self.m.wrap(r, 10.5, w * 0.94)) for r in nota.split('\n'))
            paras.append(('Fronte – Nota', nota)); sh += nl * 13 / PT
        if paras:
            self.add('Testi', 'text', x=x, y=y, w=w, h=sh + 2, paras=paras, name='Sottotitolo e nota')
            y += sh + 2
        # in basso: logo sulla riga di base, sopra i curatori
        logo_top = self.front_logo(x, w, 0, self.logo_wh[1])
        bottom = logo_top - 6
        cur = t.get('curatori', '')
        if cur:
            if not re.match(r'(?i)a cura d', cur):
                cur = 'A cura di ' + cur
            cl = self.m.wrap(cur, 10, w * 0.8, 'Italic')
            if len(cl) == 2 and ',' in cur and '\n' not in cur:
                # due righe bilanciate: si va a capo dopo la virgola più vicina a metà
                cuts = [i for i, ch in enumerate(cur) if ch == ',']
                k = min(cuts, key=lambda i: abs(i - len(cur) / 2))
                cur = cur[:k + 1] + '\n' + cur[k + 1:].strip()
            chh = len(cl) * 12.5 / PT + 0.8
            self.add('Testi', 'text', x=x + w * 0.1, y=bottom - chh, w=w * 0.8, h=chh,
                     paras=[('Fronte – A cura di', cur)], name='A cura di', valign='BottomAlign')
            bottom -= chh + 7
        else:
            bottom -= 3
        top = y + 7
        if foto:
            if self.img is None:
                return self.framed_image(x, w, top, bottom, border=True, frac=frac)
            ar = min(max(self.img.width / self.img.height, 0.65), 1.6)
            iw = w * min(frac + 0.04, 0.96); ih = iw / ar
            if ih > bottom - top:
                ih = bottom - top; iw = ih * ar
            ix, iy = x + (w - iw) / 2, top + (bottom - top - ih) / 2
            self.add('Immagini', 'image', x=ix, y=iy, w=iw, h=ih, focus=o['focus'], fit='fill', name='Foto di copertina')
            b = 1.8
            self.add('Filetti', 'rect', x=ix - b, y=iy - b, w=iw + 2 * b, h=ih + 2 * b, stroke='Testo', stroke_w=0.12,
                     name='Filetto attorno alla foto')
        else:
            self.place_art(x, w, top, bottom, frac, name='Illustrazione', vpos=0.45)

    # ------------------------------------------------------------------ nuove impaginazioni (2.0)
    def build_gigante(self, x, w, bottom, logo_h, frac):
        """Il titolo riempie il fronte: maiuscolo, interlinea stretta, larghezza piena della gabbia.
        Con una foto: titolo in alto e foto al vivo fino al fondo, logo sulla riga dell'autore (a destra).
        Senza foto (o con un disegno): autore in alto, titolo appoggiato in basso sopra il logo."""
        o, t = self.o, self.t
        R = ricetta(o['layout'])
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        autore = t.get('autore') or SEGNAPOSTO['autore']
        sotto = t.get('sottotitolo', '')
        photo = self.img is not None and not self.cut
        ah = R['a_size'] * 1.25 / PT + 1
        aw = w * (0.62 if photo else 1.0)
        self.add('Testi', 'text', x=x, y=self.Y_CAP, w=aw, h=ah, paras=[('Fronte – Autore', autore)],
                 name='Autore (fronte)', fb='CapHeight')
        y = self.Y_CAP + ah + 5
        if photo:
            # logo in alto a destra, sulla riga dell'autore (in basso c'è la foto al vivo)
            if self.logo is not None:
                lw, lh = self.logo_box(0.8)
                self.add('Logo e codice', 'image', x=x + w - lw, y=self.Y_CAP - 0.3, w=lw, h=lh, fit='fit',
                         src='logo', name='Logo (fronte)')
            else:
                self.add('Logo e codice', 'text', x=x + w * 0.6, y=self.Y_CAP, w=w * 0.4, h=6,
                         paras=[('Fronte – Editore (destra)', t.get('editore') or SEGNAPOSTO['editore'])],
                         name='Editore (fronte)', fb='CapHeight')
        hmax = (bottom - y) * (0.55 if self.img is not None else 0.8)
        size, lines = R['t_max'], []
        while size > R['t_min']:
            lines = self.m.wrap(titolo, size, w, '@titolo', True, R['t_tr'])
            if len(lines) <= R['t_righe'] and self.title_h(len(lines), size) <= hmax and \
                    all(self.m.width(l, size, '@titolo', True, R['t_tr']) <= w for l in lines):
                break
            size -= 2
        lines = self.m.wrap(titolo, size, w, '@titolo', True, R['t_tr'])
        self.styles['Fronte – Titolo'] = size
        th = self.title_h(len(lines), size)
        ss = 14
        sh = (len(self.m.wrap(sotto, ss, w * 0.8, 'Italic')) * ss * 1.25 / PT + 2) if sotto else 0
        if photo:
            ty = y
        else:
            logo_top = self.front_logo(x, w, bottom - logo_h, logo_h)
            ty = logo_top - 8 - sh - th
            if self.img is not None:          # disegno libero tra l'autore e il titolo
                self.place_art(x, w, y + 4, ty - 6, frac * 0.8, align='right', vpos=0.6, name='Illustrazione')
        self.add('Testi', 'text', x=x, y=ty, w=w, h=th, paras=[('Fronte – Titolo', '\n'.join(lines))],
                 name='Titolo (fronte)', fb='CapHeight')
        if sotto:
            self.add('Testi', 'text', x=x, y=ty + th + 1, w=w * 0.8, h=sh, paras=[('Fronte – Sottotitolo', sotto)],
                     name='Sottotitolo (fronte)')
            self.styles['Fronte – Sottotitolo'] = ss
        if photo:
            fx, _, fw_, fh = self.front_bleed_box()
            top = ty + th + sh + 7
            self.add('Immagini', 'image', x=fx, y=top, w=fw_, h=fh - top, focus=o['focus'],
                     name='Immagine (al vivo sotto il titolo)')

    def build_verticale(self, x, w, bottom, logo_h, frac):
        """Titolo grande in verticale lungo il lato esterno del fronte; a sinistra autore, sottotitolo, logo e
        (se c'è) l'immagine in un pannello stretto."""
        o, t = self.o, self.t
        R = ricetta(o['layout'])
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        autore = t.get('autore') or SEGNAPOSTO['autore']
        sotto = t.get('sottotitolo', '')
        L = bottom - self.Y_CAP
        across = w * 0.48
        size = min(R['t_max'], across / (R['t_lead'] * 1.05) * PT)
        lines = [titolo]
        while size > R['t_min'] and self.m.width(titolo, size, '@titolo', R['t_caps'], R['t_tr']) > L:
            size -= 1
        if self.m.width(titolo, size, '@titolo', R['t_caps'], R['t_tr']) > L:
            # titolo lungo: due righe bilanciate
            words = titolo.split()
            best = min(range(1, len(words)), key=lambda k: abs(len(' '.join(words[:k])) - len(' '.join(words[k:])))) \
                if len(words) > 1 else 1
            lines = [' '.join(words[:best]), ' '.join(words[best:])] if len(words) > 1 else [titolo]
            size = min(R['t_max'], across / (2 * R['t_lead'] * 1.05) * PT)
            while size > R['t_min'] * 0.7 and max(self.m.width(l, size, '@titolo', R['t_caps'], R['t_tr'])
                                                  for l in lines) > L:
                size -= 1
        self.styles['Fronte – Titolo'] = size
        tw_ = len(lines) * size * R['t_lead'] / PT + size * 0.3 / PT
        rot = -90 if o['lettura'] == 'alto' else 90
        tx = x + w - tw_
        self.add('Testi', 'text', x=tx, y=self.Y_CAP, w=tw_, h=L, paras=[('Fronte – Titolo', '\n'.join(lines))],
                 name='Titolo (fronte, verticale)', rotate=rot, valign='CenterAlign')
        lw = tx - x - 6
        ah = R['a_size'] * 1.3 / PT * len(self.m.wrap(autore, R['a_size'], lw, 'Regular', True, R['a_tr'])) + 1
        self.add('Testi', 'text', x=x, y=self.Y_CAP, w=lw, h=ah, paras=[('Fronte – Autore', autore)],
                 name='Autore (fronte)', fb='CapHeight')
        y = self.Y_CAP + ah + 4
        if sotto:
            sl = self.m.wrap(sotto, 12, lw, 'Italic')
            sh = len(sl) * 12 * 1.25 / PT + 2
            self.add('Testi', 'text', x=x, y=y, w=lw, h=sh, paras=[('Fronte – Sottotitolo', sotto)],
                     name='Sottotitolo (fronte)')
            self.styles['Fronte – Sottotitolo'] = 12
            y += sh + 4
        logo_top = self.front_logo(x, lw, bottom - logo_h, logo_h)
        if self.img is not None:
            top = max(y + 6, self.Y_CAP + (bottom - self.Y_CAP) * 0.38)
            if self.cut:
                self.place_art(x, lw, top, logo_top - 8, 1.0, align='left', vpos=1.0, name='Illustrazione')
            else:
                self.add('Immagini', 'image', x=x, y=top, w=lw, h=logo_top - 8 - top, focus=o['focus'],
                         name='Immagine (pannello)')

    def build_griglia(self, x, w, bottom, logo_h):
        """Schema fisso da collana: in alto collana e numero d'uscita con un filetto, poi autore e titolo su una
        griglia regolare; in basso un filetto e il logo. Uguale per tutte le uscite: cambia solo il colore."""
        o, t = self.o, self.t
        R = ricetta(o['layout'])
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        autore = t.get('autore') or SEGNAPOSTO['autore']
        sotto = t.get('sottotitolo', '')
        collana = t.get('collana', '') or 'Collana'
        numero = t.get('numero', '')
        y = self.Y_CAP
        self.add('Testi', 'text', x=x, y=y, w=w * 0.7, h=5, paras=[('Fronte – Collana', collana)],
                 name='Collana', fb='CapHeight')
        self.add('Testi', 'text', x=x + w * 0.5, y=y, w=w * 0.5, h=5,
                 paras=[('Fronte – Numero', numero or '00')], name='Numero d’uscita', fb='CapHeight')
        if not numero:
            self.report.append('«Griglia di collana»: scrivi il numero d’uscita (riga «numero:» nel .txt o nella '
                               'finestra), per ora c’è «00».')
        y += 5.5
        self.add('Filetti', 'rect', x=x, y=y, w=w, h=0.25, fill='Testo', name='Filetto alto')
        step = (bottom - self.Y_CAP) / 12          # griglia di 12 righe tra la riga d'attacco e la base
        y = self.Y_CAP + step * 1.6
        ah = R['a_size'] * 1.3 / PT * len(self.m.wrap(autore, R['a_size'], w, 'Regular')) + 1
        self.add('Testi', 'text', x=x, y=y, w=w, h=ah, paras=[('Fronte – Autore', autore)], name='Autore (fronte)',
                 fb='CapHeight')
        y += ah + 2.5
        tsize, tl = self.m.fit(titolo, w, R['t_max'], R['t_min'], R['t_righe'], '@titolo', R['t_caps'], R['t_tr'])
        self.styles['Fronte – Titolo'] = tsize
        th = self.title_h(len(tl), tsize)
        self.add('Testi', 'text', x=x, y=y, w=w, h=th, paras=[('Fronte – Titolo', titolo)], name='Titolo (fronte)',
                 fb='CapHeight')
        y += th + 1.5
        if sotto:
            sl = self.m.wrap(sotto, 13, w, 'Italic')
            sh = len(sl) * 13 * 1.25 / PT + 2
            self.add('Testi', 'text', x=x, y=y, w=w, h=sh, paras=[('Fronte – Sottotitolo', sotto)],
                     name='Sottotitolo (fronte)')
            self.styles['Fronte – Sottotitolo'] = 13
            y += sh
        rule_y = bottom - logo_h - 5
        self.add('Filetti', 'rect', x=x, y=rule_y, w=w, h=0.25, fill='Testo', name='Filetto basso')
        self.front_logo(x, w, bottom - logo_h, logo_h)
        if self.img is not None:
            side = min(w * 0.46, rule_y - 6 - (y + 8))
            if side > 18:
                ix, iy = x + w - side, rule_y - 6 - side
                if self.cut:
                    self.place_art(ix, side, iy, iy + side, 1.0, align='right', vpos=1.0, name='Illustrazione')
                else:
                    self.add('Immagini', 'image', x=ix, y=iy, w=side, h=side, focus=o['focus'],
                             name='Immagine (riquadro della griglia)')

    def build_oggetto(self, x, w, bottom, logo_h, frac):
        """Campo di colore pieno e un solo soggetto al centro ottico, con tanta aria; autore in alto, titolo
        piccolo e preciso in basso sopra il logo."""
        o, t = self.o, self.t
        R = ricetta(o['layout'])
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        autore = t.get('autore') or SEGNAPOSTO['autore']
        sotto = t.get('sottotitolo', '')
        ah = R['a_size'] * 1.3 / PT + 1
        self.add('Testi', 'text', x=x, y=self.Y_CAP, w=w, h=ah, paras=[('Fronte – Autore', autore)],
                 name='Autore (fronte)', fb='CapHeight')
        logo_top = self.front_logo(x, w, bottom - logo_h, logo_h)
        tsize, tl = self.m.fit(titolo, w * 0.8, R['t_max'], R['t_min'], R['t_righe'], '@titolo', R['t_caps'], R['t_tr'])
        self.styles['Fronte – Titolo'] = tsize
        th = self.title_h(len(tl), tsize)
        sh = 0
        if sotto:
            sh = len(self.m.wrap(sotto, 11, w * 0.8, 'Italic')) * 11 * 1.25 / PT + 1
        ty = logo_top - 9 - th - sh
        bw = self.m.balanced_width(titolo, tsize, w * 0.8, '@titolo', R['t_caps'], R['t_tr'])
        self.add('Testi', 'text', x=x + (w - (bw or w)) / 2, y=ty, w=bw or w, h=th, paras=[('Fronte – Titolo', titolo)],
                 name='Titolo (fronte)')
        if sotto:
            self.add('Testi', 'text', x=x, y=ty + th, w=w, h=sh, paras=[('Fronte – Sottotitolo', sotto)],
                     name='Sottotitolo (fronte)')
            self.styles['Fronte – Sottotitolo'] = 11
        top, bot = self.Y_CAP + ah + 10, ty - 10
        f = min(frac, 0.72)
        if self.img is None:
            side = min(w * f, bot - top)
            self.empty_frame(x + (w - side) / 2, top + (bot - top - side) * 0.42, side, side)
        elif self.cut:
            self.place_art(x, w, top, bot, f, vpos=0.42, name='Oggetto')
        else:
            ar = min(max(self.img.width / self.img.height, 0.75), 1.33)
            iw = w * min(frac, 0.78)
            ih = iw / ar
            if ih > bot - top:
                ih = bot - top; iw = ih * ar
            self.add('Immagini', 'image', x=x + (w - iw) / 2, y=top + (bot - top - ih) * 0.42, w=iw, h=ih,
                     focus=o['focus'], name='Oggetto (foto)')

    def build_bicromia(self, x, w, bottom, logo_h):
        """Foto d'archivio a due tinte (inchiostro + carta) con grana, al vivo nella parte alta; sotto, sulla
        carta, titolo e autore allineati a sinistra."""
        o, t = self.o, self.t
        R = ricetta(o['layout'])
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        autore = t.get('autore') or SEGNAPOSTO['autore']
        sotto = t.get('sottotitolo', '')
        fx, _, fw_, _ = self.front_bleed_box()
        split = self.e + self.ph * 0.58
        if self.img is not None:
            self.extra['bicromia'] = duotone(self.img, o['duo_ink'], o['bg'], grain=o.get('grana', 0.06))
            self.add('Immagini', 'image', x=fx, y=0, w=fw_, h=split, src='bicromia', focus=o['focus'],
                     name='Foto in bicromia')
        else:
            self.empty_frame(fx, 0, fw_, split)
        self.text_stack(x, w, split + self.ph * 0.045, titolo, sotto, autore, order='tsa',
                        max_bottom=bottom - logo_h - 5, cap_first=True)
        self.front_logo(x, w, bottom - logo_h, logo_h)

    def build_stirata(self, x, w, bottom, logo_h):
        """La parte alta della foto resta com'è; dall'ultima riga in giù i pixel si allungano fino al fondo
        (pixel stretch). Titolo e autore stanno nella parte stirata, che è calma e si legge bene."""
        o, t = self.o, self.t
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        autore = t.get('autore') or SEGNAPOSTO['autore']
        sotto = t.get('sottotitolo', '')
        fx, fy, fw_, fh = self.front_bleed_box()
        split = 0.5
        if self.img is not None:
            im = o.get('stirata_img') or stretch_image(self.img, fw_, fh, o['focus'], split)[0]
            self.extra['stirata'] = im
            self.add('Immagini', 'image', x=fx, y=0, w=fw_, h=fh, src='stirata', fit='stretch',
                     name='Immagine stirata')
        else:
            self.empty_frame(fx, 0, fw_, fh * split)
        top = fh * split + self.ph * 0.06
        th = self.text_stack(x, w, 0, titolo, sotto, autore, order='ats', dry=True)
        ty = max(top, bottom - logo_h - 10 - th)
        self.text_stack(x, w, ty, titolo, sotto, autore, order='ats', max_bottom=bottom - logo_h - 6)
        self.front_logo(x, w, bottom - logo_h, logo_h)

    def build_galleria(self, x, w, bottom, logo_h, frac):
        """Il dipinto (o la foto) dentro un passe-partout chiaro, appeso al centro ottico su una parete di colore;
        sotto, la didascalia come in un museo: titolo, sottotitolo, autore."""
        o, t = self.o, self.t
        R = ricetta(o['layout'])
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        autore = t.get('autore') or SEGNAPOSTO['autore']
        sotto = t.get('sottotitolo', '')
        logo_top = self.front_logo(x, w, bottom - logo_h, logo_h)
        tsize, tl = self.m.fit(titolo, w * 0.86, R['t_max'], R['t_min'], R['t_righe'], '@titolo', R['t_caps'], R['t_tr'])
        self.styles['Fronte – Titolo'] = tsize
        th = self.title_h(len(tl), tsize)
        sh = len(self.m.wrap(sotto, 11, w * 0.86, 'Italic')) * 11 * 1.25 / PT + 1 if sotto else 0
        ah = R['a_size'] * 1.3 / PT + 1
        cap_h = th + sh + ah + 2
        ar = min(max((self.img.width / self.img.height) if self.img is not None else 0.8, 0.62), 1.45)
        mat_w = w * min(frac + 0.06, 0.9)
        pad = mat_w * 0.09
        iw = mat_w - 2 * pad
        ih = iw / ar
        mat_h = ih + pad * 2.25                      # il margine sotto un po' più alto (passe-partout classico)
        avail = logo_top - 10 - cap_h - 8 - self.Y_CAP
        if mat_h > avail:
            k = avail / mat_h
            mat_w, pad, iw, ih, mat_h = mat_w * k, pad * k, iw * k, ih * k, avail
        mx = x + (w - mat_w) / 2
        group = mat_h + 8 + cap_h                     # quadro e didascalia insieme, al centro ottico
        my = self.Y_CAP + max(0.0, (logo_top - 10 - self.Y_CAP - group) * 0.42)
        self.add('Filetti', 'rect', x=mx, y=my, w=mat_w, h=mat_h, fill='Passe-partout', name='Passe-partout')
        ix, iy = mx + pad, my + pad
        if self.img is not None:
            self.add('Immagini', 'image', x=ix, y=iy, w=iw, h=ih, focus=o['focus'],
                     fit='fit' if self.cut else 'fill', name='Dipinto')
        else:
            self.empty_frame(ix, iy, iw, ih)
        self.add('Filetti', 'rect', x=ix - 0.6, y=iy - 0.6, w=iw + 1.2, h=ih + 1.2, stroke='Filetto passe-partout',
                 stroke_w=0.2, name='Filetto interno')
        cy = my + mat_h + 8
        self.add('Testi', 'text', x=mx, y=cy, w=mat_w, h=th, paras=[('Fronte – Titolo', titolo)], name='Titolo (fronte)',
                 fb='CapHeight')
        cy += th
        if sotto:
            self.add('Testi', 'text', x=mx, y=cy, w=mat_w, h=sh, paras=[('Fronte – Sottotitolo', sotto)],
                     name='Sottotitolo (fronte)')
            self.styles['Fronte – Sottotitolo'] = 11
            cy += sh
        self.add('Testi', 'text', x=mx, y=cy + 1.5, w=mat_w, h=ah, paras=[('Fronte – Autore', autore)],
                 name='Autore (fronte)')

    def build_tondo(self, x, w, bottom, logo_h, frac):
        """Campo di colore e un grande tondo al centro ottico: la foto ritagliata nel cerchio, oppure un disco nel
        colore d'accento con il disegno scontornato sopra. Titolo in alto, autore sotto il tondo."""
        o, t = self.o, self.t
        R = ricetta(o['layout'])
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        autore = t.get('autore') or SEGNAPOSTO['autore']
        sotto = t.get('sottotitolo', '')
        tb = self.text_stack(x, w, self.Y_CAP, titolo, sotto, autore, order='ts', cap_first=True)
        logo_top = self.front_logo(x, w, bottom - logo_h, logo_h)
        ah = R['a_size'] * 1.3 / PT + 1
        top, bot = tb + 8, logo_top - 9 - ah - 6
        D = min(w * min(frac + 0.02, 0.86), bot - top)
        cx = x + (w - D) / 2
        cy = top + (bot - top - D) * 0.45
        if self.img is not None and not self.cut:
            self.add('Immagini', 'image', x=cx, y=cy, w=D, h=D, focus=o['focus'], shape='oval', name='Immagine nel tondo')
        else:
            self.add('Filetti', 'rect', x=cx, y=cy, w=D, h=D, fill='Disco', shape='oval', name='Tondo')
            if self.img is not None:
                self.place_art(cx + D * 0.12, D * 0.76, cy + D * 0.12, cy + D * 0.88, 1.0, vpos=0.5, name='Illustrazione')
        self.add('Testi', 'text', x=x, y=cy + D + 6, w=w, h=ah, paras=[('Fronte – Autore', autore)],
                 name='Autore (fronte)', fb='CapHeight')

    # ------------------------------------------------------------------ mattoni comuni
    def text_stack(self, x, w, y, titolo, sotto, autore, fit=None, order='ats', gap=None, max_bottom=None, dry=False,
                   cap_first=False):
        """Autore, titolo e sottotitolo uno sotto l'altro, con cornici alte quanto il testo misurato più un
        margine: così in Affinity si può incollare un testo più lungo senza che sparisca. Il titolo va a capo in
        righe bilanciate. Restituisce il fondo (con dry=True solo l'altezza, senza aggiungere niente).
        Un sottotitolo vuoto non lascia cornici."""
        R = ricetta(self.o['layout'])
        gap = self.sp('piccolo') if gap is None else gap * self.k
        tw = w * (0.97 if R['align'] == 'LeftAlign' else 0.9)
        mx, mn, ml = fit or (R['t_max'], R['t_min'], R['t_righe'])
        order = ''.join(k for k in order if k != 's' or sotto)
        while True:
            tsize, tlines = self.m.fit(titolo, tw, mx, mn, ml, '@titolo', R['t_caps'], R['t_tr'])
            ssize, slines = self.m.fit(sotto or 'x', tw, 14, 9.5, 4, 'Italic')
            asize = R['a_size']
            alines = self.m.wrap(autore, asize, tw, R['a_style'], R['a_caps'], R['a_tr'])
            blocks = {
                'a': ('Fronte – Autore', autore, len(alines) * asize * 1.25 / PT + 2, 'Autore (fronte)'),
                't': ('Fronte – Titolo', titolo, self.title_h(len(tlines), tsize), 'Titolo (fronte)'),
                's': ('Fronte – Sottotitolo', sotto, len(slines) * ssize * 1.25 / PT + 2.5, 'Sottotitolo (fronte)'),
            }
            total = sum(blocks[k][2] for k in order) + gap * (len(order) - 1)
            # se non ci sta (es. nella fascia della «Collana») il titolo rimpicciolisce, non si sposta
            if max_bottom is None or y + total <= max_bottom or mx <= mn:
                break
            mx -= 2
        if dry:
            return total
        self.styles['Fronte – Titolo'] = tsize
        self.styles['Fronte – Sottotitolo'] = ssize
        if max_bottom is not None and y + total > max_bottom:
            self.report.append('Titolo e sottotitolo sono lunghi per lo spazio disponibile: controlla in Affinity che '
                               'non escano dalla zona.')
        for i, k in enumerate(order):
            style, text, h, name = blocks[k]
            fx_, fw_ = x, w
            if k == 't':
                bw = self.m.balanced_width(titolo, tsize, tw, '@titolo', R['t_caps'], R['t_tr'])
                if bw:
                    fw_ = bw
                    fx_ = x + (w - bw) / 2 if R['align'] == 'CenterAlign' else x
            self.add('Testi', 'text', x=fx_, y=y, w=fw_, h=h, paras=[(style, text)], name=name,
                     fb='CapHeight' if (cap_first and i == 0) else None)
            y += h + gap
        return y - gap

    def empty_frame(self, x, y, w, h, name='Cornice immagine (vuota)'):
        self.add('Immagini', 'rect', x=x, y=y, w=w, h=h, content='GraphicType', placeholder=True, name=name)
        self.add('Guide (non stampare)', 'rect', x=x, y=y, w=w, h=h, stroke='Guida', stroke_w=0.25,
                 name='Posto per l’immagine')

    def framed_image(self, x, w, top, bottom, border=False, frac=0.86, align='center', vpos=0.5):
        """Immagine nello spazio libero, proporzioni tra 0,72 e 1,45; con il filetto se richiesto.
        Un'illustrazione scontornata va invece «libera», intera e senza cornice."""
        if self.cut and self.img is not None:
            return self.place_art(x, w, top, bottom, frac, align=align, vpos=0.45 if vpos == 0.5 else vpos)
        mw = w * frac
        ar = self.img.width / self.img.height if self.img else 1.0
        ar = min(max(ar, 0.72), 1.45)
        iw, ih = mw, mw / ar
        if ih > bottom - top:
            ih = max(20.0, bottom - top)
            iw = ih * ar
        ix = x + (w - iw) / 2 if align == 'center' else x
        iy = top + max(0.0, (bottom - top - ih) * vpos)
        if self.img:
            self.add('Immagini', 'image', x=ix, y=iy, w=iw, h=ih, focus=self.o['focus'], name='Immagine incorniciata')
        else:
            self.empty_frame(ix, iy, iw, ih)
        if border:
            b = 1.8
            self.add('Filetti', 'rect', x=ix - b, y=iy - b, w=iw + 2 * b, h=ih + 2 * b, stroke='Testo', stroke_w=0.25,
                     name='Filetto attorno all’immagine')

    def place_art(self, x, w, top, bottom, frac, src='cover', align='center', vpos=0.45, name='Illustrazione'):
        """Illustrazione intera (adattata, mai tagliata) nello spazio libero: larga al massimo frac della colonna,
        posata un po' sopra il centro geometrico (centro ottico) o dove dice vpos (0 in alto, 1 in basso)."""
        img = self.img if src == 'cover' else self.extra.get(src)
        if img is None:
            if src == 'cover':
                return self.framed_image(x, w, top, bottom, frac=frac)
            return None
        if bottom - top < 12:
            self.report.append('Poco spazio per «%s»: ingrandiscila o spostala a mano in Affinity.' % name)
            bottom = top + 12
        ar = img.width / img.height
        iw, ih = w * frac, w * frac / ar
        if ih > bottom - top:
            ih = bottom - top
            iw = ih * ar
        ix = x + (w - iw) / 2 if align == 'center' else (x + w - iw if align == 'right' else x)
        iy = top + (bottom - top - ih) * vpos
        self.add('Immagini', 'image', x=ix, y=iy, w=iw, h=ih, fit='fit', src=src, name=name)
        return ix, iy, iw, ih

    def double_frame(self, x, y, w, h):
        """Doppio filetto (spesso fuori, sottile dentro), come le cornici delle collane letterarie."""
        self.add('Filetti', 'rect', x=x, y=y, w=w, h=h, stroke='Testo', stroke_w=0.3, name='Filetto esterno')
        d = 1.2
        self.add('Filetti', 'rect', x=x + d, y=y + d, w=w - 2 * d, h=h - 2 * d, stroke='Testo', stroke_w=0.12,
                 name='Filetto interno')

    def front_logo(self, x, w, y, h, align=None, keep=False):
        """Logo del fronte (o il nome dell'editore), sempre della stessa misura ottica (logo_box). Poggia sulla
        riga di base (con keep=True dentro una cornice, a y + h); restituisce la sua cima."""
        align = align or ('left' if ricetta(self.o['layout'])['logo'] == 'sinistra' else 'center')
        bottom = y + h if keep else self.LB
        if self.logo is not None:
            lw, lh = self.logo_wh
            lw = min(lw, w * 0.5)
            lh = lw / (self.logo.width / self.logo.height)
            lx = x + (w - lw) / 2 if align == 'center' else (x + w - lw if align == 'right' else x)
            self.add('Logo e codice', 'image', x=lx, y=bottom - lh, w=lw, h=lh, fit='fit',
                     src='logo', name='Logo (fronte)')
            return bottom - lh
        style = 'Fronte – Editore' + (' (sinistra)' if align == 'left' else '')
        self.add('Logo e codice', 'text', x=x, y=bottom - 7, w=w, h=7,
                 paras=[(style, self.t.get('editore') or SEGNAPOSTO['editore'])], name='Editore (fronte)',
                 valign='BottomAlign')
        return bottom - 6

    # ------------------------------------------------------------------ dorso
    def build_spine(self):
        """Autore, titolo ed editore sulla stessa linea di base e di lettura: l'autore parte dalla riga
        d'attacco (come l'autore sul fronte), l'editore finisce sulla riga di base (come il logo del fronte).
        Il titolo si rimpicciolisce finché ci sta; da 20 mm può andare su due righe; sotto 6,5 mm resta solo lui."""
        g, o, t = self.g, self.o, self.t
        if 'spine' not in self.p:
            return
        x, w = self.panel('spine')
        if not g['spine_text'] or w < REGOLE['dorso_niente']:
            self.report.append('Dorso di %.1f mm: niente testo (sotto i %.0f mm o sotto il minimo di pagine).'
                               % (w, REGOLE['dorso_niente']))
            return
        R = ricetta(o['layout'])
        ss = max(g['spine_safe'], min(REGOLE['piega'], w * 0.2))     # distanza dalle pieghe
        inner = w - 2 * ss
        rot = -90 if o['lettura'] == 'alto' else 90
        top, bot = self.Y_CAP, self.LB
        only_title = w < REGOLE['dorso_solo_titolo']
        titolo = t.get('titolo') or SEGNAPOSTO['titolo']
        autore = t.get('autore') or SEGNAPOSTO['autore']
        editore = t.get('editore') or SEGNAPOSTO['editore']
        a_caps = R['a_style'] != 'Italic'
        size0 = max(REGOLE['corpo_min_dorso'], min(16.0 if w >= REGOLE['dorso_due_righe'] else 14.5, inner * 0.62 * PT))
        asz = max(REGOLE['corpo_min_dorso'], min(9.0, size0 * 0.62))
        self.styles['Dorso – Autore'] = self.styles['Dorso – Editore'] = asz
        # logo al piede (profilo generico) o editore scritto
        use_logo = (not only_title) and self.prof['dorso_editore'] == 'logo' and self.logo is not None and w >= 8
        if use_logo and self.logo.width / self.logo.height > 1.6:
            use_logo = False      # un logo largo, dritto sul dorso, diventerebbe minuscolo: si scrive l'editore
        if use_logo:
            ar = self.logo.width / self.logo.height
            lw = min(inner, 14); lh = min(lw / ar, (bot - top) * 0.12); lw = lh * ar
            self.add('Logo e codice', 'image', x=x + (w - lw) / 2, y=bot - lh, w=lw, h=lh, fit='fit', src='logo',
                     name='Logo (dorso)')
            bot = bot - lh - 5
        trk = R['a_tr'] if (R['a_caps'] and R['a_tr'] >= 60) else 150
        la = 0 if only_title else self.m.width(autore, asz, 'Regular' if a_caps else 'Italic', a_caps,
                                               trk if a_caps else 0) + 1.5
        le = 0 if (only_title or use_logo or self.prof['dorso_editore'] == 'no') else \
            self.m.width(editore, asz, 'Regular', True, trk) + 1.5
        gap = 6.0
        avail = (bot - top) - (la + gap if la else 0) - (le + gap if le else 0)
        caps_t = R['t_caps']
        tr = R['t_tr'] if caps_t else 0
        size, lines = size0, [titolo]
        while size > REGOLE['corpo_min_dorso'] and self.m.width(titolo, size, '@titolo', caps_t, tr) > avail:
            size -= 0.5
        if self.m.width(titolo, size, '@titolo', caps_t, tr) > avail:
            words = titolo.split()
            if w >= REGOLE['dorso_due_righe'] and len(words) > 1:
                k = min(range(1, len(words)), key=lambda k: abs(len(' '.join(words[:k])) - len(' '.join(words[k:]))))
                lines = [' '.join(words[:k]), ' '.join(words[k:])]
                size = min(size0, inner / 2.1 * PT)
                while size > REGOLE['corpo_min_dorso'] and max(self.m.width(l, size, '@titolo', caps_t, tr)
                                                               for l in lines) > avail:
                    size -= 0.5
            else:
                self.report.append('Il titolo è lungo per il dorso: è a %.1f pt ed esce lo stesso. Accorcialo sul dorso '
                                   '(titolo breve) o tieni solo il titolo.' % size)
        self.styles['Dorso – Titolo'] = size
        cap = cap_height(o.get('font_titolo') or o['font'], o['peso'], size)
        if len(lines) == 2:
            pitch = size * 1.05 / PT
            base_t = w / 2 + cap / 2 - pitch / 2
        else:
            base_t = w / 2 + cap / 2
        capa = cap_height(o['font'], 'Regular', asz)
        base_a = w / 2 + capa / 2 if len(lines) == 2 else base_t          # una riga: stessa base del titolo
        start_top = rot == -90                    # la lettura comincia in alto
        if only_title:
            self.add('Testi', 'text', x=x, y=top, w=w, h=bot - top, paras=[('Dorso – Titolo', '\n'.join(lines))],
                     name='Titolo (dorso)', rotate=rot, base=base_t)
            self.report.append('Dorso di %.1f mm: c’è solo il titolo (sotto i %.1f mm autore ed editore non stanno).'
                               % (w, REGOLE['dorso_solo_titolo']))
            return
        ya = top if start_top else bot - la
        self.add('Testi', 'text', x=x, y=ya, w=w, h=la, paras=[('Dorso – Autore', autore)], name='Autore (dorso)',
                 rotate=rot, base=base_a)
        if le:
            ye = bot - le if start_top else top
            self.add('Testi', 'text', x=x, y=ye, w=w, h=le, paras=[('Dorso – Editore', editore)],
                     name='Editore (dorso)', rotate=rot, base=base_a)
        t0 = (top + la + gap) if start_top else (top + (le + gap if le else 0))
        t1 = (bot - (le + gap if le else 0)) if start_top else (bot - la - gap)
        self.add('Testi', 'text', x=x, y=t0, w=w, h=t1 - t0, paras=[('Dorso – Titolo', '\n'.join(lines))],
                 name='Titolo (dorso)', rotate=rot, base=base_t)
        if size < 8:
            self.report.append('Dorso stretto (%.1f mm): il titolo è a %.1f pt. Se non si legge, tieni solo il titolo.'
                               % (w, size))

    # ------------------------------------------------------------------ quarta
    def build_back(self, bx, bw):
        """Citazione sulla riga d'attacco, sinossi, foto dell'autore con la biografia accanto, codice a barre
        verso il bordo scelto con prezzo (riquadro o linguetta), credito della foto e illustrazione di quarta a
        destra del codice, tutto sulla riga di base. Stessa gabbia del fronte."""
        g, t, o = self.g, self.t, self.o
        hz = g['hinge_zone'] or 0
        m = self.margin(bw, 'normale')
        x0, x1 = bx + m, bx + bw - m - hz
        cw = x1 - x0
        y = self.Y_CAP
        first = True
        y_text0 = y
        cit = t.get('citazione', '')
        if cit:
            cl = sum(len(self.m.wrap(r, 15, cw * 0.95, 'Italic')) for r in cit.split('\n'))
            ch = cl * 19 / PT + 1
            self.add('Testi', 'text', x=x0, y=y, w=cw, h=ch, paras=[('Quarta – Citazione', cit)], name='Citazione',
                     fb='CapHeight')
            y += ch + self.sp('ampio')
            first = False
        quarta = t.get('quarta') or SEGNAPOSTO['quarta']
        qp = [q for q in quarta.split('\n\n') if q.strip()]
        ql = sum(len(self.m.wrap(q.replace('\n', ' '), 11, cw * 0.98)) for q in qp)
        qh = ql * 11 * REGOLE['interlinea_testo'] / PT + (len(qp) - 1) * 3 + 2
        self.add('Testi', 'text', x=x0, y=y, w=cw, h=qh, paras=[('Quarta – Sinossi', q) for q in qp],
                 name='Sinossi (testo di quarta)', fb='CapHeight' if first else None)
        for q in qp:     # ultima riga di una sola parola corta (vedova di fine paragrafo)
            ln = self.m.wrap(q.replace('\n', ' '), 11, cw * 0.98)
            if len(ln) > 1 and len(ln[-1].split()) == 1 and len(ln[-1]) < 8:
                self.report.append('Quarta: il capoverso che inizia «%s…» finisce con una parola sola («%s»). '
                                   'Togli o aggiungi una parola, o stringi di poco la crenatura.' % (q[:30], ln[-1]))
        y += qh + self.sp('medio')
        # biografia, con la foto dell'autore accanto
        bio = t.get('bio', '')
        has_photo = 'autore' in self.extra
        want_frame = has_photo or o['layout'] in CLASSICHE or self.prof is PROFILI['italiano'] or bool(t.get('bio'))
        if bio or has_photo or want_frame:
            bio = bio or SEGNAPOSTO['bio']
            pw = min(24.0, cw * 0.22)
            if has_photo:
                ai = self.extra['autore']
                ph_ = pw / min(max(ai.width / ai.height, 0.55), 1.0)
                self.add('Immagini', 'image', x=x0, y=y, w=pw, h=ph_, src='autore', fit='fill',
                         name='Foto dell’autore')
            else:
                ph_ = pw * 1.5
                self.add('Immagini', 'rect', x=x0, y=y, w=pw, h=ph_, content='GraphicType', placeholder=True,
                         name='Foto dell’autore (2:3) – inserisci qui')
                self.add('Guide (non stampare)', 'rect', x=x0, y=y, w=pw, h=ph_, stroke='Guida', stroke_w=0.25,
                         name='Posto per la foto dell’autore')
            bx0 = x0 + pw + self.sp('piccolo') * 1.4
            bl = sum(len(self.m.wrap(b, 10, (x1 - bx0) * 0.97, 'Italic')) for b in bio.split('\n\n'))
            bh = max(ph_, bl * 10 * REGOLE['interlinea_testo'] / PT + 1)
            self.add('Testi', 'text', x=bx0, y=y, w=x1 - bx0, h=bh,
                     paras=[('Quarta – Biografia', b) for b in bio.split('\n\n')], name='Biografia', fb='CapHeight')
            y += bh
        text_bottom = y
        # ---- in basso, sulla riga di base: codice a barre e prezzo
        mode = self.prof['barcode']             # 'stampatore', 'riquadro' (o 'spazio'/'genera' dei vecchi profili), 'no'
        if mode in ('spazio', 'genera'):
            mode = 'riquadro'
        stampa = self.g.get('stampa', 'kdp')
        # lo stampatore mette il codice in basso a destra del retro, verso il dorso: lì la posizione non si sceglie
        outer = mode == 'riquadro' and (self.prof['codice'] or o.get('codice', 'esterno')) == 'esterno'
        bc_w, bc_h = AREA_CODICE.get(stampa, REGOLE['codice']) if mode == 'stampatore' else REGOLE['codice']
        prezzo_dove = self.prof['prezzo']
        tab = REGOLE['linguetta'] if (prezzo_dove == 'linguetta' and mode != 'no') else 0.0
        bc_y = self.LB - bc_h
        bc_x = x0 if outer else x1 - bc_w - tab
        if mode == 'no':
            bc_w = 0.0
            bc_x = x0 if prezzo_dove == 'no' else x1
        if mode != 'no' and text_bottom > bc_y - self.sp('medio'):
            self.report.append('Il testo di quarta è lungo: arriva fino al codice a barre. Accorcialo o riduci il corpo '
                               'dello stile «Quarta – Sinossi».')
        if self.img is not None and o['estensione'] == 'tutta':
            self.add('Velature', 'rect', x=x0 - 5, y=y_text0 - 6, w=cw + 10, h=text_bottom - y_text0 + 12,
                     fill='Velatura', opacity=45, name='Velatura (testi di quarta)')
        if mode == 'stampatore':
            # spazio libero: niente da stampare, solo la guida dell'area che riempie lo stampatore
            self.add('Guide (non stampare)', 'rect', x=bc_x, y=bc_y, w=bc_w, h=bc_h, stroke='Guida', stroke_w=0.25,
                     name='Area del codice a barre (la riempie lo stampatore: lasciala libera)')
        elif mode == 'riquadro':
            self.add('Logo e codice', 'rect', x=bc_x, y=bc_y, w=bc_w, h=bc_h, fill='Paper',
                     name='Fondo bianco codice a barre')
            label = ('ISBN ' + o['isbn_label']) if o.get('isbn_label') else 'ISBN 978-88-XXXX-XXX-X'
            self.add('Logo e codice', 'text', x=bc_x, y=bc_y + 1.5, w=bc_w, h=4.5, paras=[('Codice – ISBN', label)],
                     name='ISBN (testo)')
            # dove incollare il codice: solo una guida, in stampa resta bianco
            self.add('Guide (non stampare)', 'rect', x=bc_x + 3, y=bc_y + 6.5, w=bc_w - 6, h=bc_h - 8.5,
                     stroke='Guida', stroke_w=0.2, name='Posto per il codice a barre')
        prezzo = o.get('prezzo') or '€ 00,00'
        if prezzo_dove == 'no':
            if o.get('prezzo'):
                self.report.append('Hai scritto il prezzo, ma «Prezzo sulla copertina» è «Nessuno»: non lo stampo.')
            right_edge = bc_x + bc_w
        elif tab:
            rot = -90 if o['lettura'] == 'alto' else 90
            self.add('Logo e codice', 'rect', x=bc_x + bc_w, y=bc_y, w=tab, h=bc_h, fill='Black', name='Linguetta del prezzo')
            caph = cap_height(CODICE_FONT, 'Medium', 11)  # altezza delle cifre del prezzo
            self.add('Logo e codice', 'text', x=bc_x + bc_w, y=bc_y, w=tab, h=bc_h,
                     paras=[('Codice – Prezzo linguetta', prezzo)], name='Prezzo', rotate=rot, valign='CenterAlign',
                     base=tab / 2 + caph / 2)
            right_edge = bc_x + bc_w + tab
        else:
            pw_, phh = 24.0, 8.0
            if mode == 'no':
                px_ = x1 - pw_
            else:
                px_ = bc_x + bc_w + 4 if outer else bc_x - pw_ - 4
            self.add('Logo e codice', 'rect', x=px_, y=bc_y + bc_h - phh, w=pw_, h=phh, fill='Paper', name='Fondo prezzo')
            self.add('Logo e codice', 'text', x=px_, y=bc_y + bc_h - phh, w=pw_, h=phh,
                     paras=[('Codice – Prezzo', prezzo)], name='Prezzo', valign='CenterAlign')
            right_edge = (px_ + pw_) if outer else bc_x + bc_w
        if mode == 'no':
            outer = False
            right_edge = x0
        # credito della foto, a destra sulla riga di base
        cred = t.get('credito', '')
        has_back_art = 'quarta' in self.extra
        if cred:
            if not re.match(r'(?i)in copertina|illustrazion|foto|immagine', cred):
                cred = 'In copertina: ' + cred
            cy_ = self.LB + 0.8 - 6
            if has_back_art and outer:
                cy_ = bc_y - 9              # con l'illustrazione di quarta il credito sale sopra il codice
            self.add('Testi', 'text', x=x1 - 62 if not (has_back_art and outer) else x0, y=cy_, w=62, h=6,
                     paras=[('Quarta – Crediti' + (' (sinistra)' if has_back_art and outer else ''), cred)],
                     name='Credito della copertina', valign='BottomAlign')
        # illustrazione di quarta accanto al codice (a destra del codice e del prezzo, verso il dorso)
        free_l, free_r = (right_edge + self.sp('medio'), x1) if outer else (x0, bc_x - self.sp('medio'))
        if mode == 'no':
            free_l, free_r = x0, (x1 if prezzo_dove == 'no' else x1 - 24.0 - self.sp('medio'))
        if has_back_art and free_r - free_l > 18:
            qb = self.LB
            qt = max(text_bottom + self.sp('ampio'), self.LB - self.ph * 0.40)
            self.place_art(free_l, free_r - free_l, qt, qb, 1.0, src='quarta', vpos=1.0,
                           align='right' if outer else 'left', name='Illustrazione di quarta')
        elif has_back_art:
            self.report.append('Non c’è spazio accanto al codice per l’illustrazione di quarta: accorcia i testi.')
        elif self.prof['logo_retro']:
            if self.logo is not None:
                lw, lh = self.logo_box(0.7)
                lx = x1 - lw if outer else x0
                self.add('Logo e codice', 'image', x=lx, y=self.LB - lh, w=lw, h=lh, fit='fit', src='logo',
                         name='Logo (retro)')
            else:
                self.add('Logo e codice', 'text', x=(x1 - cw * 0.4) if outer else x0, y=self.LB - 7, w=cw * 0.4, h=7,
                         paras=[('Quarta – Editore' + (' (destra)' if outer else ''),
                                 t.get('editore') or SEGNAPOSTO['editore'])],
                         name='Editore (retro)', valign='BottomAlign')

    # ------------------------------------------------------------------ alette e guide
    def build_flaps(self):
        if 'flap' not in self.p:
            return
        (lx, lw), (rx, rw) = self.p['flap'][0], self.p['flap'][-1]
        t = self.t
        for (x, w), key, name, outer_right in (((rx, rw), 'aletta anteriore', 'Aletta anteriore', True),
                                               ((lx, lw), 'aletta posteriore', 'Aletta posteriore', False)):
            m_out = self.margin(w, 'normale')
            m_fold = max(m_out, REGOLE['taglio'] + 2)        # verso la piega: la cordonatura può spostarsi
            x0 = x + (m_fold if outer_right else m_out)
            x1 = x + w - (m_out if outer_right else m_fold)
            text = t.get(key) or (t.get('bio') if key == 'aletta posteriore' else None) or SEGNAPOSTO[key]
            hmax = self.ph * (0.62 if key == 'aletta posteriore' else 0.78)
            self.add('Testi', 'text', x=x0, y=self.Y_CAP, w=x1 - x0, h=hmax,
                     paras=[('Aletta – Testo', p) for p in text.split('\n\n')], name=name, fb='CapHeight')
        x, w = lx, lw
        pw_, ph_ = min(30.0, w * 0.45), min(30.0, w * 0.45) * 1.2
        fx_, fy_ = x + (w - pw_) / 2, self.LB - ph_
        self.add('Immagini', 'rect', x=fx_, y=fy_, w=pw_, h=ph_, content='GraphicType', placeholder=True,
                 name='Foto autore (cornice vuota, facoltativa)')
        self.add('Guide (non stampare)', 'rect', x=fx_, y=fy_, w=pw_, h=ph_, stroke='Guida', stroke_w=0.25,
                 name='Posto per la foto dell’autore')

    def build_guides(self):
        g = self.g
        e, ph, W, H = self.e, self.ph, self.W, self.H
        inner = [b for b in g['panels'] if b[0] not in ('bleed', 'wrap')]
        x0, x1 = inner[0][1], inner[-1][1] + inner[-1][2]
        self.add('Guide (non stampare)', 'rect', x=x0, y=e, w=x1 - x0, h=ph, stroke='Guida', stroke_w=0.25,
                 name='Rifilo')
        for k, x, w in g['panels']:
            if k in ('bleed', 'wrap'):
                continue
            col = 'Guida dorso' if k == 'spine' else 'Guida'
            for xx in (x, x + w):
                self.add('Guide (non stampare)', 'rect', x=xx - 0.05, y=0, w=0.1, h=H, fill=col,
                         name='Piega %s' % gabarit.LABELS[k])
                self.guides.append(xx)
            if k in ('back', 'front', 'flap'):
                s = max(g['safe'], REGOLE['taglio'])
                self.add('Guide (non stampare)', 'rect', x=x + s, y=e + s, w=w - 2 * s, h=ph - 2 * s,
                         stroke='Guida sicurezza', stroke_w=0.2, name='Sicurezza %s (%.0f mm)' % (gabarit.LABELS[k].lower(), s))
            if k == 'spine' and w > 2 * g['spine_safe'] + 1:
                ss = max(g['spine_safe'], min(REGOLE['piega'], w * 0.2))
                self.add('Guide (non stampare)', 'rect', x=x + ss, y=e + g['safe'], w=w - 2 * ss, h=ph - 2 * g['safe'],
                         stroke='Guida dorso', stroke_w=0.2, name='Sicurezza dorso')
        if getattr(self, 'gabbia', None):
            gx, gy, gw, gh = self.gabbia
            self.add('Guide (non stampare)', 'rect', x=gx, y=self.Y_CAP, w=gw, h=self.LB - self.Y_CAP,
                     stroke='Guida gabbia', stroke_w=0.15, name='Gabbia del fronte (riga d’attacco e di base)')
        if g['hinge_zone']:
            sx, sw = self.panel('spine')
            for xz in (sx - g['hinge_zone'], sx + sw):
                self.add('Guide (non stampare)', 'rect', x=xz, y=e, w=g['hinge_zone'], h=ph, stroke='Guida dorso',
                         stroke_w=0.2, name='Cerniera: niente testi')


# ---------------------------------------------------------------- immagini generate
def duotone(img, ink, paper, grain=0.06):
    """Bicromia: i grigi della foto diventano una sfumatura dall'inchiostro (ombre) alla carta (luci), con una
    grana leggera come le vecchie stampe. Restituisce un RGB alla stessa risoluzione."""
    import numpy as np
    g = ImageOps.autocontrast(img.convert('L'), cutoff=1)
    a = np.asarray(g).astype(np.float32) / 255
    if grain:
        rng = np.random.default_rng(7)
        a = np.clip(a + rng.normal(0, grain, a.shape).astype(np.float32), 0, 1)
    a = a ** 0.95
    ink_, paper_ = np.asarray(ink, np.float32), np.asarray(paper, np.float32)
    out = ink_ * (1 - a[..., None]) + paper_ * a[..., None]
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB')
    im.info['dpi'] = img.info.get('dpi', (300, 300))
    return im


def stretch_image(img, w_mm, h_mm, focus, split=0.5):
    """Pixel stretch: l'immagine ritagliata sulla cornice; dalla riga a metà in giù ogni colonna ripete il suo
    ultimo pixel fino al fondo, con un leggero scurimento. Restituisce (immagine, colore medio della parte stirata)."""
    import numpy as np
    ar = w_mm / h_mm
    src = img.convert('RGB')
    sw, sh = src.size
    # ritaglio come «riempi»: la parte alta (fino a split) prende l'immagine con le sue proporzioni
    top_h_mm = h_mm * split
    ar_top = w_mm / top_h_mm
    if sw / sh > ar_top:
        cw = int(sh * ar_top); cx = int((sw - cw) * focus[0]); box = (cx, 0, cx + cw, sh)
    else:
        ch = int(sw / ar_top); cy = int((sh - ch) * focus[1]); box = (0, cy, sw, cy + ch)
    crop = src.crop(box)
    W = min(2400, max(800, crop.width))
    Ht = int(round(W / ar_top))
    top = crop.resize((W, Ht), Image.LANCZOS)
    H = int(round(W / ar))
    arr = np.zeros((H, W, 3), np.float32)
    t = np.asarray(top).astype(np.float32)
    arr[:Ht] = t
    row = t[-3:].mean(axis=0)
    n = H - Ht
    k = np.linspace(0, 1, n)[:, None, None]
    arr[Ht:] = row[None] * (1 - 0.22 * k)
    # una sfumatura di 1–2 mm tra foto e strisce, per non avere uno scalino netto
    blend = max(2, int(Ht * 0.01))
    for i in range(blend):
        a = i / blend
        arr[Ht - blend + i] = t[Ht - blend + i] * (1 - a) + row * a
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')
    dpi = W / (w_mm / 25.4)
    im.info['dpi'] = (dpi, dpi)
    avg = tuple(int(v) for v in arr[Ht + n // 2:].reshape(-1, 3).mean(axis=0))
    return im, avg


# ---------------------------------------------------------------- uscita IDML
def velo_image():
    """Sfumatura nera dal 60% di opacità in alto a trasparente in basso (PNG con trasparenza)."""
    h = 512
    im = Image.new('RGBA', (8, h), (0, 0, 0, 0))
    px = im.load()
    for y in range(h):
        t = y / (h - 1)
        a = int(round(255 * 0.6 * (1 - t) ** 1.6))
        for x in range(8):
            px[x, y] = (0, 0, 0, a)
    im.info['dpi'] = (72, 72)
    return im


def image_bytes(img, path):
    """JPEG o PNG da incorporare (gli altri formati si convertono)."""
    ext = os.path.splitext(path)[1].lower() if path else '.gen'
    if ext in ('.jpg', '.jpeg', '.png'):
        return open(path, 'rb').read()
    buf = io.BytesIO()
    if img.mode in ('RGBA', 'LA', 'P'):
        img.convert('RGBA').save(buf, 'PNG')
    else:
        img.convert('RGB').save(buf, 'JPEG', quality=95)
    return buf.getvalue()


@functools.lru_cache(maxsize=256)
def cap_height(family, style, size):
    """Altezza delle maiuscole in mm (dal carattere vero; 0,68 em se non c'è)."""
    f = pil_font(family, style, 200)
    if f is not None:
        try:
            b = f.getbbox('H')
            return (b[3] - b[1]) / 200 * size / PT
        except Exception:
            pass
    return size * 0.68 / PT


def style_name(family, want):
    """Il nome esatto dello stile installato (es. «Italic» → «Book Italic» se la famiglia lo chiama così)."""
    r = resolve_font(family, want)
    return r[3] if r else want


def style_defs(c, o):
    """Gli stili di paragrafo e di carattere, con la gerarchia «basato su»:
    Copertina – Base → Copertina – Titoli / Fronte – Base / Dorso – Base / Quarta – Base / Alette – Base → elementi.
    Cambiando il carattere della Base cambia tutta la copertina; cambiando quello di «Copertina – Titoli» cambiano
    i titoli del fronte e del dorso. Restituisce (paragrafi, caratteri): liste di (nome, basato su, attributi)."""
    R = ricetta(o['layout'])
    ft, ftit = o['font'], o.get('font_titolo') or o['font']
    st = c.styles
    al = R['align']
    front = 'Testo fascia' if o.get('band') else 'Testo'
    it = style_name(ft, 'Italic')
    reg = style_name(ft, o.get('peso_testo') or 'Regular')
    P = []
    # una sola spaziatura per tutte le maiuscole spaziate della copertina (autore, editore, dorso)
    trk = R['a_tr'] if (R['a_caps'] and R['a_tr'] >= 60) else 150
    lt = REGOLE['interlinea_testo']

    def p(name, based, **a):
        P.append((name, based, a))
    p('Copertina – Base', None, font=ft, style=reg, size=11, leading=14, align='LeftAlign', color='Testo', tracking=0,
      caps=False, hyphenate=False, language='it', kerning='optical', ligatures=True, space_before=0, space_after=0)
    p('Copertina – Titoli', 'Copertina – Base', font=ftit, style=style_name(ftit, o.get('peso') or 'Regular'),
      color='Titolo')
    # fronte
    p('Fronte – Base', 'Copertina – Base', align=al, color=front)
    a_size = R['a_size']
    p('Fronte – Autore', 'Fronte – Base', style=it if R['a_style'] == 'Italic' else reg, size=a_size,
      leading=a_size * 1.25, tracking=R['a_tr'], caps=R['a_caps'])
    p('Fronte – Collana', 'Fronte – Base', size=8.5, leading=10, tracking=200, caps=True)
    p('Fronte – Numero', 'Fronte – Collana', align='RightAlign')
    ts = st.get('Fronte – Titolo', 34)
    p('Fronte – Titolo', 'Copertina – Titoli', size=ts, leading=round(ts * R['t_lead'], 2), align=al,
      tracking=R['t_tr'], caps=R['t_caps'], balance=True)
    ss = 16 if o['layout'] in CLASSICHE else st.get('Fronte – Sottotitolo', 14)
    p('Fronte – Sottotitolo', 'Fronte – Base', style=it, size=ss, leading=round(ss * 1.19, 2),
      space_after=1.6 if o['layout'] in CLASSICHE else 0)
    p('Fronte – Nota', 'Fronte – Base', size=10.5, leading=13, tracking=10)
    p('Fronte – A cura di', 'Fronte – Base', style=it, size=10, leading=12.5, color='Testo')
    p('Fronte – Editore', 'Fronte – Base', size=10, leading=12, tracking=trk, caps=True, color='Testo',
      align='CenterAlign')
    p('Fronte – Editore (sinistra)', 'Fronte – Editore', align='LeftAlign')
    p('Fronte – Editore (destra)', 'Fronte – Editore', align='RightAlign')
    # dorso
    a_caps = R['a_style'] != 'Italic'
    p('Dorso – Base', 'Copertina – Base', color='Testo')
    da = st.get('Dorso – Autore', 9)
    p('Dorso – Autore', 'Dorso – Base', style=reg if a_caps else it, size=da, leading=da * 1.2,
      tracking=trk if a_caps else 0, caps=a_caps, align='LeftAlign')
    p('Dorso – Editore', 'Dorso – Base', size=st.get('Dorso – Editore', 8), leading=st.get('Dorso – Editore', 8) * 1.2,
      tracking=trk, caps=True, align='RightAlign')
    dt = st.get('Dorso – Titolo', 11)
    p('Dorso – Titolo', 'Copertina – Titoli', size=dt, leading=round(dt * 1.05, 2), align='CenterAlign',
      tracking=R['t_tr'] if R['t_caps'] else 0, caps=R['t_caps'], color='Titolo su fondo')
    # quarta
    p('Quarta – Base', 'Copertina – Base', size=11, leading=round(11 * lt, 2))
    p('Quarta – Sinossi', 'Quarta – Base', align='LeftJustified', hyphenate=True, space_after=3, keep_lines=2)
    p('Quarta – Citazione', 'Quarta – Base', style=it, size=15, leading=19, align='CenterAlign',
      color='Titolo su fondo')
    p('Quarta – Biografia', 'Quarta – Base', style=it, size=10, leading=round(10 * lt, 2), space_after=2, hyphenate=True)
    p('Quarta – Crediti', 'Quarta – Base', style=it, size=8, leading=round(8 * lt, 2), align='RightAlign')
    p('Quarta – Crediti (sinistra)', 'Quarta – Crediti', align='LeftAlign')
    p('Quarta – Editore', 'Quarta – Base', size=9, leading=11, tracking=trk, caps=True)
    p('Quarta – Editore (destra)', 'Quarta – Editore', align='RightAlign')
    # alette
    p('Alette – Base', 'Copertina – Base', size=9.5, leading=round(9.5 * lt, 2))
    p('Aletta – Testo', 'Alette – Base', align='LeftJustified', hyphenate=True, space_after=2, keep_lines=2)
    # codice a barre e prezzo: carattere fisso (Helvetica Neue, presente su ogni Mac), indipendente dalla copertina
    p('Codice – Base', None, font=CODICE_FONT, style='Regular', size=8, leading=9.6, align='CenterAlign',
      color='Black', tracking=0, caps=False, hyphenate=False, language='it', kerning='metric', ligatures=False)
    p('Codice – Nota', 'Codice – Base', size=7, leading=8.4)
    p('Codice – ISBN', 'Codice – Base', size=8.5, leading=10, tracking=20)
    p('Codice – Cifre', 'Codice – Base', size=9, leading=10.8)
    p('Codice – Prezzo', 'Codice – Base', style='Medium', size=11, leading=13)
    p('Codice – Prezzo linguetta', 'Codice – Prezzo', color='Paper', tracking=30)
    C = [('Copertina – Corsivo', None, dict(style=it)),
         ('Copertina – Maiuscoletto', None, dict(caps='small', tracking=50)),
         ('Copertina – Maiuscolo spaziato', None, dict(caps=True, tracking=120))]
    # regole sui corpi minimi: niente sotto i 7 pt, 8,5 pt per il testo chiaro su fondo scuro
    dark = lum(o['bg']) < 0.2
    res = resolve_defs(P)
    for i, (n, b, a) in enumerate(P):
        if n.startswith('Codice') or 'size' not in a:
            continue
        mn = REGOLE['corpo_min_negativo'] if dark and res[n]['color'] in ('Testo', 'Testo fascia') else REGOLE['corpo_min']
        if n.startswith('Dorso'):
            mn = min(mn, REGOLE['corpo_min_dorso'])
        if a['size'] < mn:
            a['size'] = mn
            if 'leading' in a:
                a['leading'] = max(a['leading'], mn * 1.2)
    return P, C


def resolve_defs(P):
    """Attributi completi di ogni stile, ereditati lungo la catena (per l'anteprima e i controlli)."""
    by = {n: (b, a) for n, b, a in P}
    out = {}

    def r(n):
        if n in out:
            return out[n]
        b, a = by[n]
        d = dict(r(b)) if b else {}
        d.update(a)
        out[n] = d
        return d
    for n in by:
        r(n)
    return out


def style_table(c, o):
    """Gli stili di paragrafo risolti (nome → attributi completi): li usa l'anteprima."""
    P, _ = style_defs(c, o)
    T = resolve_defs(P)
    for n, a in T.items():
        a.setdefault('leading', a.get('size', 11) * 1.2)
    return T


# colori della tavolozza con valori CMYK scelti a mano (FOGRA39)
CMYK_NOTI = {(243, 238, 226): (3, 5, 12, 0), (246, 239, 224): (2, 5, 14, 0), (250, 248, 243): (1, 1, 4, 0),
             (192, 156, 116): (6, 27, 45, 15), (30, 58, 100): (90, 65, 20, 25), (31, 42, 68): (90, 75, 35, 40),
             (107, 30, 42): (25, 95, 70, 35), (18, 47, 160): (100, 85, 0, 0), (176, 36, 42): (15, 95, 85, 5),
             (246, 242, 232): (2, 3, 8, 0)}


PROFILI_CMYK = {'patinata': 'carta patinata, FOGRA39', 'usomano': 'carta uso mano, FOGRA47'}
CMYK_SCELTI = {}     # colori scelti con il selettore: il loro CMYK vale così com'è (riempito da main)


def to_cmyk(rgb, campitura=False):
    """CMYK per la stampa. Un colore scelto con il selettore tiene il CMYK scelto. Testo quasi nero → solo nero (0/0/0/100), mai quadricromia; grandi campiture quasi
    nere → nero ricco; grigi → solo nero; gli altri con una sostituzione parziale del nero e la copertura totale
    limitata (REGOLE['copertura_max']). Conversione senza profilo: da controllare in prova colore."""
    rgb = tuple(int(v) for v in rgb[:3])
    if rgb in CMYK_SCELTI:
        return CMYK_SCELTI[rgb]
    if rgb in CMYK_NOTI:
        return CMYK_NOTI[rgb]
    if min(rgb) >= 250:
        return (0, 0, 0, 0)
    if lum(rgb) < 0.03 and max(rgb) - min(rgb) < 30:
        return REGOLE['nero_ricco'] if campitura else (0, 0, 0, 100)
    r, g, b = [v / 255 for v in rgb]
    if max(rgb) - min(rgb) < 8:                         # grigio neutro: solo nero
        return (0, 0, 0, round((1 - (r + g + b) / 3) * 100))
    c0, m0, y0 = 1 - r, 1 - g, 1 - b
    k = min(c0, m0, y0) * 0.75                        # sostituzione parziale del nero (GCR 75%)
    c, m, y = [(v - k) / (1 - k) if k < 1 else 0 for v in (c0, m0, y0)]
    vals = [c * 100, m * 100, y * 100, k * 100]
    tot = sum(vals)
    lim = REGOLE['copertura_max']
    if tot > lim:                                     # si toglie dai tre colori, il nero resta
        f = (lim - vals[3]) / max(1e-6, sum(vals[:3]))
        vals = [v * f for v in vals[:3]] + [vals[3]]
    return tuple(int(round(v)) for v in vals)


def swatches(o):
    """I colori del documento (nome → (RGB, campitura?)): testo, fondo e un solo colore d'accento (titolo,
    citazione, quadrato, tocchi dell'illustrazione), più i colori di servizio delle guide."""
    title = o.get('title') or o['ink']
    sw = {'Fondo': (o['bg'], True), 'Testo': (o['ink'], False), 'Titolo': (title, False),
          'Accento': (o.get('accent') or title, True)}
    # titolo su dorso e quarta: lo stesso colore se si legge sul fondo, altrimenti quello dei testi
    sw['Titolo su fondo'] = (title if contrast(title, o['bg']) >= REGOLE['contrasto_testo'] else o['ink'], False)
    if o.get('band'):
        sw['Fascia'] = (o['band'], True)
        sw['Testo fascia'] = (o['band_ink'], False)
    if o['layout'] == 'galleria':
        sw['Passe-partout'] = (o.get('passe', (246, 242, 232)), True)
        sw['Filetto passe-partout'] = (tuple(max(0, v - 40) for v in o.get('passe', (246, 242, 232))), False)
    if o['layout'] == 'tondo':
        sw['Disco'] = (o.get('disco') or title, True)
    sw.update({'Velatura': ((0, 0, 0), True), 'Guida': ((0, 160, 230), None), 'Guida dorso': ((220, 0, 150), None),
               'Guida sicurezza': ((0, 160, 60), None), 'Guida gabbia': ((255, 150, 0), None)})
    return sw


def write_idml(path, c, o, files):
    d = idml.Doc(c.W, c.H, 0, o['titolo_doc'])
    order = ['Sfondo', 'Immagini', 'Velature', 'Filetti', 'Testi', 'Logo e codice', 'Guide (non stampare)']
    used = {it[0] for it in c.items}
    layers = {n: d.layer(n, printable=not n.startswith('Guide')) for n in order if n in used}
    for name, (rgb, camp) in swatches(o).items():
        if camp is None:
            d.color(name, rgb=rgb)
        else:
            d.color(name, cmyk=to_cmyk(rgb, camp))
    P, C = style_defs(c, o)
    T = resolve_defs(P)
    for n, b, a in P:
        d.pstyle(n, based=b, **a)
    for n, b, a in C:
        d.cstyle(n, based=b, **a)
    datas = {}
    for layer, kind, a in c.items:
        L = layers[layer]
        name = a.get('name')
        if kind == 'rect':
            fill = a.get('fill')
            d.rect(L, a['x'], a['y'], a['w'], a['h'],
                   fill=('Color/' + fill) if fill else None,
                   stroke=('Color/' + a['stroke']) if a.get('stroke') else None, stroke_w=a.get('stroke_w', 0),
                   name=name, opacity=a.get('opacity', 100), content=a.get('content', 'Unassigned'),
                   shape=a.get('shape', 'rect'))
        elif kind == 'image':
            key = a.get('src', 'cover')
            if key in c.extra:
                img, p = c.extra[key], files.get(key)
            else:
                img, p = (c.logo, files['logo']) if key == 'logo' else (c.img, files['cover'])
            if key not in datas:
                datas[key] = image_bytes(img, p)
            dpi = img.info.get('dpi', (300, 300))
            try:
                dx, dy = float(dpi[0]) or 300, float(dpi[1]) or 300
            except Exception:
                dx = dy = 300
            d.image(L, a['x'], a['y'], a['w'], a['h'], datas[key], img.width, img.height, dx, dy,
                    fit=a.get('fit', 'fill'), focus=a.get('focus', (0.5, 0.5)), name=name, shape=a.get('shape', 'rect'))
        elif kind == 'text':
            x, y, w, h, fb, va = a['x'], a['y'], a['w'], a['h'], a.get('fb'), a.get('valign', 'TopAlign')
            if a.get('base') is not None:
                # Affinity non legge la «linea di base fissa» dell'IDML: si sposta la cornice in modo che, con la
                # cima delle maiuscole sul bordo (verificato in Affinity), la base cada dove deve
                S = T[a['paras'][0][0]]
                cap = cap_height(S['font'], S['style'], S['size'])
                d0 = max(0.0, a['base'] - cap)
                rot = a.get('rotate', 0)
                if rot == -90:          # il bordo «alto» della cornice è a destra
                    w = w - d0
                elif rot == 90:         # il bordo «alto» è a sinistra
                    x, w = x + d0, w - d0
                else:
                    y, h = y + d0, h - d0
                fb, va = 'CapHeight', 'TopAlign'
            d.text(L, x, y, w, h, a['paras'], name=name, rotate=a.get('rotate', 0), valign=va, first_baseline=fb)
        elif kind == 'barcode':
            write_barcode_idml(d, L, a)
    for x in sorted(set(round(v, 3) for v in c.guides)):
        d.guide('Vertical', x)
    d.guide('Horizontal', c.e)
    d.guide('Horizontal', c.e + c.ph)
    d.guide('Horizontal', c.Y_CAP)
    d.guide('Horizontal', c.LB)
    d.save(path)


def barcode_geometry(a):
    """Posizioni (mm) delle barre EAN-13 dentro il riquadro bianco: modulo 0,33 mm (dimensione 100%)."""
    mod = 0.33
    bits = ean13_modules(a['code'])
    bars_w = 95 * mod
    x0 = a['x'] + (a['w'] - bars_w) / 2 + 2.0
    top = a['y'] + 6.5                     # spazio per «ISBN …» sopra
    h = min(a['h'] - 13.5, 22.85)
    bars = []
    i = 0
    while i < len(bits):
        if bits[i] == '1':
            j = i
            while j < len(bits) and bits[j] == '1':
                j += 1
            guard = i < 3 or 45 <= i < 50 or i >= 92
            bars.append((x0 + i * mod, top, (j - i) * mod, h + (1.65 if guard else 0)))
            i = j
        else:
            i += 1
    return bars, x0, top, h, mod


def write_barcode_idml(d, layer, a):
    bars, x0, top, h, mod = barcode_geometry(a)
    ids = [d.rect(layer, bx, by, bw, bh, fill='Color/Black', name='barra') for bx, by, bw, bh in bars]
    code = a['code']
    d.text(layer, a['x'], a['y'] + 1.2, a['w'], 5, [('Codice – ISBN', a['label'])], name='ISBN (testo)')
    y = top + h + 0.3
    d.text(layer, x0 - 7 * mod - 1.5, y, 7 * mod + 1.5, 4.5, [('Codice – Cifre', code[0])], name='cifra')
    d.text(layer, x0 + 3 * mod, y, 42 * mod, 4.5, [('Codice – Cifre', ' '.join(code[1:7]))], name='cifre')
    d.text(layer, x0 + 50 * mod, y, 42 * mod, 4.5, [('Codice – Cifre', ' '.join(code[7:]))], name='cifre')
    d.group_last(len(ids) + 4, 'Codice a barre ISBN')


# ---------------------------------------------------------------- anteprima PDF
def cartella_cache():
    d = os.path.expanduser('~/Library/Caches/Pecia') if os.path.isdir(os.path.expanduser('~/Library')) \
        else os.path.expanduser('~/.cache/pecia')
    return d


def font_statico(f, i, vn):
    """Un font variabile (un solo file con tutti i pesi) ha bisogno di una copia «ferma» sullo stile scelto: il
    motore del PDF d'anteprima ne leggerebbe solo il peso di base. La copia si fa una volta e resta nella cache.
    None se non si riesce (l'anteprima userà il peso di base, l'IDML resta giusto comunque)."""
    try:
        import hashlib
        from fontTools.ttLib import TTFont as FT
        from fontTools.varLib import instancer
        chiave = hashlib.sha1(('v2|%s|%d|%s|%d' % (f, i, vn, int(os.stat(f).st_mtime))).encode()).hexdigest()[:16]
        dest = os.path.join(cartella_cache(), 'caratteri', chiave + '.ttf')
        if os.path.isfile(dest):
            return dest
        font = FT(f, fontNumber=i)
        nomi = font['name']
        inst = next((x for x in font['fvar'].instances
                     if _norm(nomi.getDebugName(x.subfamilyNameID) or '') == _norm(vn)), None)
        if inst is None:
            return None
        fermo = instancer.instantiateVariableFont(font, dict(inst.coordinates))
        # un nome tutto suo: con il nome del peso di base, nel PDF verrebbe scambiato con quello
        fam = nomi.getDebugName(16) or nomi.getDebugName(1) or 'Font'
        ps = re.sub(r'[^A-Za-z0-9-]', '', '%s-%s' % (fam, vn))[:60] or 'PeciaFont'
        for rec in list(fermo['name'].names):
            if rec.nameID in (1, 2, 3, 4, 6, 16, 17):
                fermo['name'].removeNames(nameID=rec.nameID)
        for nid, val in ((1, '%s %s' % (fam, vn)), (2, 'Regular'), (3, ps), (4, '%s %s' % (fam, vn)), (6, ps),
                         (16, fam), (17, vn)):
            fermo['name'].setName(val, nid, 3, 1, 0x409)
            fermo['name'].setName(val, nid, 1, 0, 0)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        fermo.save(dest + '.tmp')
        os.replace(dest + '.tmp', dest)
        return dest
    except Exception:
        return None


@functools.lru_cache(maxsize=None)
def rl_font(family, style):
    """Nome reportlab del carattere (registrato al primo uso); Times se il file non si può usare (es. .otf CFF)."""
    if family == 'Helvetica':
        return 'Helvetica'
    r = resolve_font(family, style)
    if r is None and family.startswith('Helvetica'):
        return 'Helvetica-Bold' if _peso(style) >= 500 else 'Helvetica'
    if r:
        f, i, vn, st = r
        name = 'Cov-%s-%s' % (re.sub(r'\W', '', family), re.sub(r'\W', '', st))
        if vn:                      # stile dentro un font variabile: la sua copia ferma
            fermo = font_statico(f, i, vn)
            if fermo:
                f, i = fermo, 0
        try:
            if f.lower().endswith(('.ttc', '.otc')):
                pdfmetrics.registerFont(TTFont(name, f, subfontIndex=i))
            else:
                pdfmetrics.registerFont(TTFont(name, f))
            return name
        except Exception:
            pass
    it, w = _corsivo(style), _peso(style)
    if w >= 600:
        return 'Times-BoldItalic' if it else 'Times-Bold'
    return 'Times-Italic' if it else 'Times-Roman'


def draw_line(cv, text, font, size, tracking, align, ox, width, base):
    cs = size * tracking / 1000
    tw = pdfmetrics.stringWidth(text, font, size) + cs * max(0, len(text) - 1)
    x = ox + (width - tw) / 2 if align == 'CenterAlign' else (ox + width - tw if align == 'RightAlign' else ox)
    t = cv.beginText(x, base)
    t.setFont(font, size)
    t.setCharSpace(cs)
    t.textOut(text)
    cv.drawText(t)


def draw_justified(cv, text, font, size, tracking, ox, width, base):
    words = text.split()
    if len(words) < 2:
        return draw_line(cv, text, font, size, tracking, 'LeftAlign', ox, width, base)
    cs = size * tracking / 1000
    ws = [pdfmetrics.stringWidth(w_, font, size) + cs * len(w_) for w_ in words]
    gap = (width - sum(ws)) / (len(words) - 1)
    x = ox
    for w_, wl in zip(words, ws):
        t = cv.beginText(x, base)
        t.setFont(font, size)
        t.setCharSpace(cs)
        t.textOut(w_)
        cv.drawText(t)
        x += wl + gap


def _ellipse_path(cv, x, y, w, h):
    p = cv.beginPath()
    p.ellipse(x, y, w, h)
    return p


def draw_preview(path, c, o, guides_page=True, rapida=False):
    W, H = c.W, c.H
    cv = canvas.Canvas(path, pagesize=(W * PT, H * PT))
    cv.setTitle('Anteprima copertina')
    T = style_table(c, o)
    col = lambda rgb: Color(*[v / 255 for v in rgb])
    colors = {k: v[0] for k, v in swatches(o).items()}
    colors.update({'Paper': (255, 255, 255), 'Black': (0, 0, 0)})
    colors.setdefault('Fascia', o['bg'])
    Y = lambda y, h: (H - y - h) * PT

    for page in (1, 2) if guides_page else (1,):
        for layer, kind, a in c.items:
            if layer.startswith('Guide') and page == 1:
                continue
            x, y, w, h = a.get('x', 0), a.get('y', 0), a.get('w', 0), a.get('h', 0)
            oval = a.get('shape') == 'oval'
            if kind == 'rect' and a.get('placeholder'):
                cv.saveState()
                cv.setFillColor(Color(0.6, 0.6, 0.6)); cv.setStrokeColor(Color(0.42, 0.42, 0.42)); cv.setLineWidth(0.6)
                cv.rect(x * PT, Y(y, h), w * PT, h * PT, fill=1, stroke=1)
                cv.line(x * PT, Y(y, h), (x + w) * PT, Y(y, 0)); cv.line(x * PT, Y(y, 0), (x + w) * PT, Y(y, h))
                cv.restoreState()
            elif kind == 'rect':
                cv.saveState()
                if a.get('fill'):
                    rgb = colors.get(a['fill'], (0, 0, 0))
                    cv.setFillColor(Color(*[v / 255 for v in rgb], alpha=a.get('opacity', 100) / 100))
                if a.get('stroke'):
                    cv.setStrokeColor(col(colors.get(a['stroke'], (0, 0, 0))))
                    cv.setLineWidth(max(0.3, a.get('stroke_w', 0.25) * PT))
                if oval:
                    cv.ellipse(x * PT, Y(y, h), (x + w) * PT, Y(y, 0), fill=1 if a.get('fill') else 0,
                               stroke=1 if a.get('stroke') else 0)
                else:
                    cv.rect(x * PT, Y(y, h), w * PT, h * PT, fill=1 if a.get('fill') else 0,
                            stroke=1 if a.get('stroke') else 0)
                cv.restoreState()
            elif kind == 'image':
                src = a.get('src', 'cover')
                img = c.extra[src] if src in c.extra else (c.logo if src == 'logo' else c.img)
                im, dx, dy, dw, dh = crop_for(img, w, h, a.get('fit', 'fill'), a.get('focus', (0.5, 0.5)))
                if rapida:                  # anteprima dal vivo: l'immagine alla misura dello schermo (150 dpi)
                    lato = max(1, round(max(dw, dh) / 25.4 * 150))
                    if max(im.size) > lato * 1.2:
                        k = lato / max(im.size)
                        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
                cv.saveState()
                pth = cv.beginPath()
                if oval:
                    pth.ellipse(x * PT, Y(y, h), w * PT, h * PT)
                else:
                    pth.rect(x * PT, Y(y, h), w * PT, h * PT)
                cv.clipPath(pth, stroke=0, fill=0)
                cv.drawImage(ImageReader(im), (x + dx) * PT, Y(y + dy, dh), dw * PT, dh * PT, mask='auto')
                cv.restoreState()
            elif kind == 'text':
                rot = a.get('rotate', 0)
                cv.saveState()
                if rot:
                    cx, cy = (x + w / 2) * PT, (H - y - h / 2) * PT
                    cv.translate(cx, cy)
                    cv.rotate(90 if rot == 90 else -90)
                    bw_, bh_ = h, w
                    ox, oy = -bw_ / 2 * PT, -bh_ / 2 * PT
                else:
                    bw_, bh_ = w, h
                    ox, oy = x * PT, Y(y, h)
                lines = []
                for style, text in a['paras']:
                    S = T.get(style, T['Quarta – Sinossi'])
                    if isinstance(text, list):
                        text = ''.join(tt for _, tt in text)
                    size = S['size']
                    font = rl_font(S['font'], S['style'])
                    caps = S.get('caps')
                    txt = text.upper() if caps else text
                    if caps == 'small':
                        size *= 0.8
                    paras_ = txt.split('\n')
                    for pi, para in enumerate(paras_):
                        wl = wrap_pdf(para, font, size, bw_ * PT, S.get('tracking', 0))
                        for li, ln in enumerate(wl):
                            last = li == len(wl) - 1
                            lines.append((ln, font, size, S, last))
                total = sum(S['leading'] for _, _, _, S, _ in lines)
                va = a.get('valign')
                if a.get('base') is not None:
                    cur = oy + bh_ * PT - a['base'] * PT        # prima linea di base fissa dal bordo alto
                    first = True
                elif va == 'CenterAlign':
                    cur = oy + bh_ * PT - (bh_ * PT - total) / 2
                    first = False
                elif va == 'BottomAlign':
                    cur = oy + total
                    first = False
                else:
                    cur = oy + bh_ * PT
                    first = False
                capfix = 0
                if a.get('fb') == 'CapHeight' and lines and va not in ('CenterAlign', 'BottomAlign') and not first:
                    # come Affinity: la cima delle maiuscole della prima riga sul bordo della cornice
                    s0 = lines[0][2]; L0 = lines[0][3]['leading']
                    capfix = (L0 - s0) * 0.5 + s0 * 0.08 + s0 * 0.66 - L0
                for i, (ln, font, size, S, last) in enumerate(lines):
                    cv.setFillColor(col(colors.get(S['color'], o['ink'])))
                    if first:
                        base = cur - (S['leading'] * i if i else 0)
                    else:
                        cur -= S['leading']
                        base = cur + (S['leading'] - size) * 0.5 + size * 0.08 - capfix
                    if S['align'] == 'LeftJustified' and not last:
                        draw_justified(cv, ln, font, size, S.get('tracking', 0), ox, bw_ * PT, base)
                    else:
                        draw_line(cv, ln, font, size, S.get('tracking', 0), S['align'], ox, bw_ * PT, base)
                    if last and not first:
                        cur -= S.get('space_after', 0) * PT
                cv.restoreState()
            elif kind == 'barcode':
                bars, x0, top, bh, mod = barcode_geometry(a)
                cv.setFillColor(Color(0, 0, 0))
                for bx, by, bw, bhh in bars:
                    cv.rect(bx * PT, Y(by, bhh), bw * PT, bhh * PT, fill=1, stroke=0)
                cv.setFont('Helvetica', 8)
                cv.drawCentredString((a['x'] + a['w'] / 2) * PT, Y(a['y'] + 1.2, 4), a['label'])
                cv.setFont('Helvetica', 9)
                code = a['code']
                yb = Y(top + bh + 0.6, 3.6)
                cv.drawString((x0 - 7 * mod - 1.2) * PT, yb, code[0])
                cv.drawCentredString((x0 + 24 * mod) * PT, yb, ' '.join(code[1:7]))
                cv.drawCentredString((x0 + 71 * mod) * PT, yb, ' '.join(code[7:]))
        cv.showPage()
    cv.save()


def wrap_pdf(text, font, size, width, tracking=0):
    words, lines, cur = text.split(), [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if cur and pdfmetrics.stringWidth(t, font, size) + len(t) * size * tracking / 1000 > width:
            lines.append(cur)
            cur = wd
        else:
            cur = t
    if cur or not lines:
        lines.append(cur)
    return lines


def crop_for(img, w, h, fit, focus):
    """Posizione dell'immagine nella cornice (mm): come la mette Affinity con lo stesso adattamento."""
    ar = img.width / img.height
    if fit == 'stretch':
        return img, 0, 0, w, h
    if fit == 'fill':
        dw, dh = (w, w / ar) if w / h > ar else (h * ar, h)
    else:
        dw, dh = (w, w / ar) if w / h < ar else (h * ar, h)
    fx, fy = focus
    dx, dy = (w - dw) * fx, (h - dh) * fy
    im = img
    if im.width * im.height > 9_000_000:
        im = im.copy()
        im.thumbnail((3000, 3000))
    return im, dx, dy, dw, dh


# ---------------------------------------------------------------- finestre
FOCUS = {'centro': (0.5, 0.5), 'alto': (0.5, 0.0), 'basso': (0.5, 1.0), 'sinistra': (0.0, 0.5), 'destra': (1.0, 0.5)}


# caratteri consigliati per le copertine (in cima alla tendina, solo quelli installati). Gratuiti = Google Fonts.
CARATTERI_CONSIGLIATI = [
    ('Graziati classici', ['EB Garamond', 'Cormorant Garamond', 'Libre Caslon Text', 'Libre Baskerville',
                           'Crimson Pro', 'Crimson Text', 'Spectral', 'Newsreader', 'Literata', 'Source Serif 4',
                           'Baskerville', 'Hoefler Text', 'Iowan Old Style', 'Big Caslon', 'Charter', 'Palatino',
                           'Didot', 'Bodoni 72', 'Bodoni Moda']),
    ('Senza grazie', ['Gill Sans', 'Futura', 'Avenir Next', 'Helvetica Neue', 'Inter', 'DM Sans', 'Work Sans',
                      'Josefin Sans', 'Tenor Sans', 'Archivo', 'Space Grotesk']),
    ('Da titolo (forti, condensati, display)', ['Fraunces', 'Playfair Display', 'DM Serif Display', 'Abril Fatface',
                                                'Anton', 'Bebas Neue', 'Oswald', 'Archivo Black',
                                                'Futura Condensed ExtraBold', 'DIN Condensed']),
]
GRATUITI = {'EB Garamond', 'Cormorant Garamond', 'Libre Caslon Text', 'Libre Baskerville', 'Crimson Pro',
            'Spectral', 'Newsreader', 'Literata', 'Source Serif 4', 'Bodoni Moda', 'Inter', 'DM Sans', 'Work Sans',
            'Josefin Sans', 'Tenor Sans', 'Archivo', 'Space Grotesk', 'Fraunces', 'Playfair Display',
            'DM Serif Display', 'Abril Fatface', 'Anton', 'Bebas Neue', 'Oswald', 'Archivo Black'}


def consigliati_mancanti():
    idx = font_index()
    return [f for f in sorted(GRATUITI) if _norm(f) not in idx]


def window_spec(which, files):
    if which in ('stampa', 'grafica'):
        return window_spec_vecchia(which, files)
    cover, logo, interior, txt, second, author_p, back_p = classify(files)
    info = read_interior(interior) if interior else {}
    texts = read_texts(txt)
    imgs = image_files(files)
    roles = guess_roles(files)
    # il disegno è a una tinta? (serve per mostrare «Colore del disegno» solo quando ha senso)
    mono = False
    if cover:
        try:
            th = Image.open(cover)
            th.thumbnail((500, 500))
            mono = bool(prepare_art(th)[1].get('mono'))
        except Exception:
            pass
    sez = lambda t: {'tipo': 'sezione', 'etichetta': t}
    lay_is = lambda *v: {'chiave': 'layout', 'valori': list(v)}
    ruoli = [list(v) for v in RUOLI]

    # ---- 1. Immagini
    immagini = [sez('Immagini scelte nel Finder')]
    for i, f in enumerate(imgs):
        immagini.append({'tipo': 'immagine', 'chiave': 'img%d' % (i + 1), 'percorso': os.path.abspath(f),
                         'etichetta': os.path.basename(f), 'voci': ruoli, 'predefinito': roles[f]})
    if not imgs:
        immagini.append({'tipo': 'info', 'etichetta': 'Nessuna immagine: la copertina avrà cornici vuote da riempire '
                                                      'in Affinity. Puoi aggiungerle qui sotto.', 'altezza': 2})
    for k in range(4):                      # posti per le immagini aggiunte con «Aggiungi immagine…»
        immagini.append({'tipo': 'immagine', 'chiave': 'img%d' % (len(imgs) + k + 1), 'voci': ruoli,
                         'slot': True, 'slot_n': k + 1, 'predefinito': 'quarta'})
    immagini.append({'tipo': 'pulsante', 'etichetta': 'Aggiungi immagine…',
                     'aiuto': 'Un’illustrazione per la quarta, la foto dell’autore, il logo… (fino a 4)'})
    immagini += [sez('Come usarle'),
                 {'etichetta': 'Fondo dei disegni', 'tipo': 'popup', 'chiave': 'scontorna',
                  'voci': [['auto', 'Staccalo se è uniforme (disegni, scansioni)'],
                           ['tieni', 'Tienilo (foto e dipinti)'], ['togli', 'Staccalo sempre']],
                  'aiuto': 'Con il fondo «Automatico» la copertina prende il colore della carta del disegno; '
                           'con un altro fondo il disegno resta scontornato sopra'},
                 {'etichetta': 'Inquadratura', 'tipo': 'popup', 'chiave': 'focus',
                  'voci': [['centro', 'Al centro'], ['alto', 'Tieni la parte alta'], ['basso', 'Tieni la parte bassa'],
                           ['sinistra', 'Tieni il lato sinistro'], ['destra', 'Tieni il lato destro']],
                  'aiuto': 'Quale parte della foto resta quando va ritagliata'}]
    if mono:
        immagini.append({'etichetta': 'Colore del disegno', 'tipo': 'popup', 'chiave': 'inchiostro',
                         'voci': [['originale', 'Com’è'], ['nero', 'Nero'], ['bianco', 'Bianco'],
                                  ['tono', 'Tono scuro del fondo'], ['titolo', 'Come il titolo']],
                         'predefinito': 'originale',
                         'aiuto': 'Per i disegni a una tinta: i tocchi di colore restano'})
        immagini.append({'tipo': 'spunte', 'chiave': 'inchiostro_auto', 'etichetta': '',
                         'voci': [['si', 'Se non si legge sul fondo, rendilo nero o bianco da solo']],
                         'mostra_se': {'chiave': 'inchiostro', 'valori': ['originale']}})
    if author_p:
        immagini.append({'etichetta': 'Foto dell’autore', 'tipo': 'popup', 'chiave': 'foto_autore',
                         'voci': [['bn', 'In bianco e nero'], ['originale', 'A colori, com’è']]})

    # ---- 2. Stampa
    by = {r['chiave']: dict(r) for r in gabarit.window_spec()['righe'] if r.get('chiave')}
    if interior:
        by['formato']['voci'] = [['dal-pdf', 'Dal PDF interno: %s × %s mm' % (info['w'], info['h'])]] + by['formato']['voci']
        by['formato']['predefinito'] = 'dal-pdf'
        by['pagine']['predefinito'] = str(info['pages'])
        by['pagine']['aiuto'] = 'Dal PDF interno: %d pagine' % info['pages']
    by['formato_altro'].update(mostra_se={'chiave': 'formato', 'valori': ['altro']}, etichetta='Formato (mm o pollici)')
    by['spessore'].update(mostra_se={'chiave': 'carta', 'valori': ['spessore']}, etichetta='Spessore del foglio')
    by['aletta'].update(mostra_se={'chiave': 'legatura', 'valori': ['alette', 'sovraccoperta']}, etichetta='Larghezza alette')
    by['legatura']['predefinito'] = 'brossura'
    by['dorso'].update(etichetta='Dorso', suggerimento='mm, dal template ufficiale')
    by['totale'].update(etichetta='Misure totali', suggerimento='es. 330.5x235mm')
    by['abbondanza'].update(etichetta='Abbondanza', suggerimento='mm (vuoto = quella dello stampatore)')
    by['pagine']['etichetta'] = 'Pagine'
    stampa = [sez('Stampatore e legatura'), by['stampa'], by['legatura'], by['aletta'],
              sez('Libro'), by['formato'], by['formato_altro'], by['pagine'], by['carta'], by['spessore'],
              sez('Dal template ufficiale (facoltativo)'), by['dorso'], by['totale'], by['abbondanza'],
              {'tipo': 'info', 'etichetta': 'Se le scrivi, vincono sui calcoli.'}]

    # ---- 3. Impaginazione
    con_frac = ['riquadro', 'cornice', 'collana', 'vignetta', 'biblioteca', 'bianca', 'tipografica', 'oggetto',
                'galleria', 'tondo', 'gigante', 'verticale', 'classica_illustrata', 'classica_foto']
    impag = [
        sez('Fronte'),
        {'etichetta': 'Impaginazione', 'tipo': 'popup', 'chiave': 'layout', 'voci': [[k, v] for k, v in LAYOUTS.items()],
         'famiglie': [[k, nome, [list(v) for v in var]] for k, nome, var in FAMIGLIE],
         'etichetta_famiglia': 'Famiglia', 'etichetta_variante': 'Variante',
         'predefinito': 'vivo' if cover else 'tipografica'},
        {'etichetta': 'Immagine', 'tipo': 'popup', 'chiave': 'estensione',
         'voci': [['fronte', 'Solo sul fronte'], ['tutta', 'Su tutta la copertina (avvolgente)']],
         'mostra_se': lay_is('vivo', 'riquadro', 'cornice', 'collana', 'fascia', 'tipografica', 'biblioteca', 'bianca')},
        {'etichetta': 'Misura dell’immagine', 'tipo': 'popup', 'chiave': 'misura',
         'voci': [['grande', 'Grande'], ['media', 'Media'], ['piccola', 'Piccola, con tanta aria']],
         'mostra_se': lay_is(*con_frac)},
        {'etichetta': 'Testi e illustrazione', 'tipo': 'popup', 'chiave': 'posizione',
         'voci': [['alto', 'Testi in alto, illustrazione sotto'], ['basso', 'Illustrazione in alto, testi sotto']],
         'mostra_se': lay_is('vignetta')},
        {'etichetta': 'Grana', 'tipo': 'popup', 'chiave': 'grana',
         'voci': [['si', 'Leggera, da stampa d’archivio'], ['no', 'Nessuna']], 'mostra_se': lay_is('bicromia')},
        sez('Dorso'),
        {'etichetta': 'Testo sul dorso', 'tipo': 'popup', 'chiave': 'lettura_dorso',
         'voci': [['alto', 'Dall’alto verso il basso'], ['basso', 'Dal basso verso l’alto']],
         'aiuto': 'Dall’alto: uso attuale, ISO e KDP (libro sdraiato, fronte in su, si legge dritto)'},
    ]

    # ---- 4. Colori
    hexmap = {k: hexs(v) for k, v in COLORI.items() if v}
    # il selettore colore (passo 8): HEX e CMYK scelti, il nome nel rapporto per l'anteprima istantanea,
    # la copertura d'inchiostro massima di ogni stampatore
    copertura = {k: (REGOLE['copertura_tipografia'] if k == 'tipografia' else 240) for k in gabarit.STAMPE}
    selettore = {'copertura': copertura, 'chiave_stampa': 'stampa'}
    colori = [
        sez('Colori della copertina'),
        dict({'etichetta': 'Fondo', 'tipo': 'colore', 'chiave': 'colore',
              'voci': [[k, v] for k, v in NOMI_COLORI.items()], 'colori': hexmap, 'chiave_hex': 'hex',
              'nome_rapporto': 'Fondo'}, **selettore),
        dict({'etichetta': 'Titolo', 'tipo': 'colore', 'chiave': 'colore_titolo', 'chiave_hex': 'hex_titolo',
              'voci': [['auto', 'Automatico (adatto all’impaginazione)'], ['testo', 'Come gli altri testi'],
                       ['tono', 'Tono su tono'], ['accento', 'Il colore dell’illustrazione'],
                       ['genova', 'Blu di Genova'], ['rosso', 'Rosso classico'], ['hex', 'Personalizzato (HEX)']],
              'colori': {'genova': hexs(GENOVA), 'rosso': hexs(ROSSO)}, 'nome_rapporto': 'Titolo'}, **selettore),
        {'tipo': 'info', 'etichetta': 'Con + scegli un colore qualsiasi, in RGB, HSB, CMYK o Lab: il CMYK che vedi '
                                      'è quello che finisce nell’IDML.', 'altezza': 2},
        {'tipo': 'info', 'etichetta': 'Tre colori al massimo: testo, fondo e un accento. «Automatico» li prende '
                                      'dall’immagine e dall’impaginazione; i testi piccoli restano in nero pieno.',
         'altezza': 2},
    ]

    # ---- 5. Caratteri
    mancano = consigliati_mancanti()
    caratteri = [
        sez('Titolo'),
        {'etichetta': 'Carattere', 'tipo': 'font', 'chiave': 'font_titolo', 'predefinito': 'EB Garamond',
         'consigliati': CARATTERI_CONSIGLIATI},
        {'etichetta': 'Stile', 'tipo': 'peso', 'chiave': 'peso', 'di': 'font_titolo',
         'auto': 'Automatico (seminero nelle classiche)'},
        sez('Testi'),
        {'etichetta': 'Carattere', 'tipo': 'font', 'chiave': 'font', 'predefinito': 'EB Garamond',
         'consigliati': CARATTERI_CONSIGLIATI},
        {'etichetta': 'Stile', 'tipo': 'peso', 'chiave': 'peso_testo', 'di': 'font', 'predefinito': 'Regular'},
        {'tipo': 'info', 'etichetta': 'In cima alla tendina: i caratteri consigliati che hai installato.' +
         (' Gratuiti che ti mancano (Google Fonts): %s.' % ', '.join(mancano[:8]) if mancano else ''), 'altezza': 3},
    ]

    # ---- 6. Testi
    t = texts
    testi = [
        sez('Fronte'),
        {'etichetta': 'Titolo', 'tipo': 'campo', 'chiave': 'titolo', 'predefinito': t.get('titolo') or info.get('title', ''),
         'suggerimento': 'vuoto = segnaposto'},
        {'etichetta': 'Sottotitolo', 'tipo': 'campo', 'chiave': 'sottotitolo', 'predefinito': t.get('sottotitolo', '')},
        {'etichetta': 'Autore', 'tipo': 'campo', 'chiave': 'autore', 'predefinito': t.get('autore') or info.get('author', '')},
        {'etichetta': 'Collana', 'tipo': 'campo', 'chiave': 'collana', 'predefinito': t.get('collana', ''),
         'mostra_se': lay_is('collana', 'biblioteca', 'griglia')},
        {'etichetta': 'Numero d’uscita', 'tipo': 'campo', 'chiave': 'numero', 'predefinito': t.get('numero', ''),
         'mostra_se': lay_is('griglia')},
        {'etichetta': 'A cura di', 'tipo': 'campo', 'chiave': 'curatori', 'predefinito': t.get('curatori', ''),
         'mostra_se': lay_is(*CLASSICHE)},
        {'etichetta': 'Nota', 'tipo': 'testo_lungo', 'chiave': 'nota', 'predefinito': t.get('nota', ''), 'altezza': 2,
         'mostra_se': lay_is(*CLASSICHE)},
        sez('Quarta'),
        {'etichetta': 'Citazione', 'tipo': 'testo_lungo', 'chiave': 'citazione', 'predefinito': t.get('citazione', ''),
         'altezza': 2},
        {'etichetta': 'Testo di quarta', 'tipo': 'testo_lungo', 'chiave': 'quarta', 'predefinito': t.get('quarta', ''),
         'altezza': 7, 'aiuto': 'Una riga vuota separa i capoversi'},
        {'etichetta': 'Sull’autore', 'tipo': 'testo_lungo', 'chiave': 'bio', 'predefinito': t.get('bio', ''), 'altezza': 3},
    ]

    # ---- 7. Quarta e codice
    dallo_stampatore = lambda k: {'dipende_da': 'stampa', 'predefiniti': {s: v[k] for s, v in PREDEFINITI_STAMPA.items()},
                                  'predefinito': PREDEFINITI_STAMPA['kdp'][k]}
    retro = [
        sez('Codice a barre'),
        dict({'etichetta': 'Codice a barre', 'tipo': 'popup', 'chiave': 'codice_barre', 'voci': CODICE_BARRE,
              'aiuto': 'Segue lo stampatore: KDP lo aggiunge nello spazio libero, IngramSpark lo dà nel suo template; '
                       'Lulu (con un PDF fatto qui) e la tipografia lo vogliono sulla copertina'},
             **dallo_stampatore('codice_barre')),
        {'etichetta': 'ISBN', 'tipo': 'campo', 'chiave': 'isbn', 'predefinito': t.get('isbn', ''),
         'suggerimento': '978-88-…', 'aiuto': 'Scritto sopra il codice a barre',
         'mostra_se': {'chiave': 'codice_barre', 'valori': ['riquadro']}},
        {'etichetta': 'Posizione', 'tipo': 'popup', 'chiave': 'codice',
         'voci': [['esterno', 'In basso, verso il bordo esterno'], ['dorso', 'In basso, verso il dorso']],
         'mostra_se': {'chiave': 'codice_barre', 'valori': ['riquadro']}},
        sez('Editore e prezzo'),
        {'etichetta': 'Editore', 'tipo': 'campo', 'chiave': 'editore', 'predefinito': t.get('editore', '')},
        dict({'etichetta': 'Sul dorso', 'tipo': 'popup', 'chiave': 'editore_dorso', 'voci': EDITORE_DORSO},
             **dallo_stampatore('editore_dorso')),
        dict({'etichetta': 'Prezzo sulla copertina', 'tipo': 'popup', 'chiave': 'prezzo_dove', 'voci': PREZZO_DOVE,
              'aiuto': 'Con la stampa su richiesta di solito no: il prezzo cambia da negozio a negozio'},
             **dallo_stampatore('prezzo_dove')),
        {'etichetta': 'Prezzo', 'tipo': 'campo', 'chiave': 'prezzo', 'predefinito': t.get('prezzo', ''),
         'suggerimento': '16', 'aiuto': 'Scrivi «16»: diventa «€ 16,00»',
         'mostra_se': {'chiave': 'prezzo_dove', 'valori': ['riquadro', 'linguetta']}},
        sez('Crediti'),
        {'etichetta': 'Credito della copertina', 'tipo': 'campo', 'chiave': 'credito', 'predefinito': t.get('credito', ''),
         'suggerimento': 'foto di …, illustrazione di …'},
        dict(sez('Alette'), mostra_se={'chiave': 'legatura', 'valori': ['alette', 'sovraccoperta']}),
        {'etichetta': 'Aletta anteriore', 'tipo': 'testo_lungo', 'chiave': 'aletta_anteriore',
         'predefinito': t.get('aletta anteriore', ''), 'altezza': 2,
         'mostra_se': {'chiave': 'legatura', 'valori': ['alette', 'sovraccoperta']}},
        {'etichetta': 'Aletta posteriore', 'tipo': 'testo_lungo', 'chiave': 'aletta_posteriore',
         'predefinito': t.get('aletta posteriore', ''), 'altezza': 2,
         'mostra_se': {'chiave': 'legatura', 'valori': ['alette', 'sovraccoperta']}},
    ]
    return {'titolo': 'Crea copertina %s' % VERSIONE, 'bottone': 'Crea copertina',
            'testo': 'Tutto è già proposto dai file e dall’ultima volta: controlla le schede e premi Crea copertina.',
            'schede': [{'titolo': 'Immagini', 'righe': immagini},
                       {'titolo': 'Stampa', 'righe': stampa},
                       {'titolo': 'Impaginazione', 'righe': impag},
                       {'titolo': 'Colori', 'righe': colori},
                       {'titolo': 'Caratteri', 'righe': caratteri},
                       {'titolo': 'Testi', 'righe': testi},
                       {'titolo': 'Quarta e codice', 'righe': retro}]}


def window_spec_vecchia(which, files):
    cover, logo, interior, txt, second, author_p, back_p = classify(files)
    info = read_interior(interior) if interior else {}
    texts = read_texts(txt)
    if which == 'stampa':
        spec = gabarit.window_spec()
        spec['titolo'] = 'Crea copertina – stampa'
        spec['bottone'] = 'Avanti'
        spec['testo'] = ('Immagine: %s%s\nLogo: %s\nInterno: %s' % (
            os.path.basename(cover) if cover else '—',
            ('  + seconda illustrazione: %s' % os.path.basename(second)) if second else '',
            os.path.basename(logo) if logo else '— (scrivo l’editore)',
            ('%s (%d pagine, %s × %s mm)' % (os.path.basename(interior), info['pages'], info['w'], info['h']))
            if interior else '— (scrivi formato e pagine)'))
        rows = []
        for r in spec['righe']:
            if r.get('chiave') == 'formato' and interior:
                r = dict(r, voci=[['dal-pdf', 'Dal PDF interno: %s × %s mm' % (info['w'], info['h'])]] + r['voci'],
                         predefinito='dal-pdf')
            if r.get('chiave') == 'pagine' and interior:
                r = dict(r, predefinito=str(info['pages']), suggerimento='dal PDF: %d' % info['pages'])
            rows.append(r)
        spec['righe'] = rows
        return spec
    return {
        'titolo': 'Crea copertina – grafica e testi', 'bottone': 'Crea copertina',
        'testo': 'I testi lasciati vuoti diventano segnaposto da scrivere in Affinity. Le illustrazioni su fondo '
                 'bianco o trasparente stanno meglio con Vignetta, Biblioteca o Bianca.',
        'righe': [
            {'etichetta': 'Profilo editore', 'tipo': 'popup', 'chiave': 'profilo',
             'voci': [['generico', 'Generico (logo sul dorso, prezzo nel riquadro, codice generato)'],
                      ['italiano', 'Italiano (editore scritto sul dorso, linguetta del prezzo, spazio per il codice)']]},
            {'etichetta': 'Impaginazione fronte', 'tipo': 'popup', 'chiave': 'layout',
             'voci': [[k, v] for k, v in LAYOUTS.items()]},
            {'etichetta': 'Immagine', 'tipo': 'popup', 'chiave': 'estensione',
             'voci': [['fronte', 'Solo sul fronte'], ['tutta', 'Su tutta la copertina (avvolgente)']]},
            {'etichetta': 'Misura immagine', 'tipo': 'popup', 'chiave': 'misura',
             'voci': [['grande', 'Grande'], ['media', 'Media'], ['piccola', 'Piccola (tanta aria attorno)']]},
            {'etichetta': 'Inquadratura', 'tipo': 'popup', 'chiave': 'focus',
             'voci': [['centro', 'Al centro'], ['alto', 'Tieni la parte alta'], ['basso', 'Tieni la parte bassa'],
                      ['sinistra', 'Tieni il lato sinistro'], ['destra', 'Tieni il lato destro']]},
            {'etichetta': 'Fondo dell’immagine', 'tipo': 'popup', 'chiave': 'scontorna',
             'voci': [['auto', 'Automatico: toglie il fondo uniforme dei disegni'],
                      ['tieni', 'Tienilo (è una foto o un dipinto)'], ['togli', 'Toglilo comunque']]},
            {'etichetta': 'Colore illustrazione', 'tipo': 'popup', 'chiave': 'inchiostro',
             'voci': [['originale', 'Originale'], ['auto', 'Cambialo solo se non si legge'],
                      ['nero', 'Nero'], ['bianco', 'Bianco'], ['tono', 'Tono scuro del fondo'],
                      ['titolo', 'Come il titolo']]},
            {'etichetta': 'Testi e illustrazione', 'tipo': 'popup', 'chiave': 'posizione',
             'voci': [['alto', 'Testi in alto, illustrazione sotto'], ['basso', 'Illustrazione in alto, testi sotto']]},
            {'etichetta': 'Colore di fondo', 'tipo': 'popup', 'chiave': 'colore',
             'voci': [[k, v] for k, v in NOMI_COLORI.items()]},
            {'etichetta': 'HEX fondo', 'tipo': 'campo', 'chiave': 'hex', 'suggerimento': 'es. #1F2A44'},
            {'etichetta': 'Colore del titolo', 'tipo': 'popup', 'chiave': 'colore_titolo',
             'voci': [['auto', 'Automatico (adatto all’impaginazione)'], ['testo', 'Come gli altri testi'],
                      ['tono', 'Tono su tono (il fondo più scuro)'], ['accento', 'Il colore dell’illustrazione'],
                      ['genova', 'Blu di Genova'], ['rosso', 'Rosso classico'],
                      ['hex', 'Personalizzato (HEX qui sotto)']]},
            {'etichetta': 'HEX titolo', 'tipo': 'campo', 'chiave': 'hex_titolo', 'suggerimento': 'es. #7A1E28'},
            {'etichetta': 'Carattere', 'tipo': 'font', 'chiave': 'font', 'predefinito': 'EB Garamond',
             'suggerimento': 'es. EB Garamond, Baskerville, Gill Sans'},
            {'etichetta': 'Peso del titolo', 'tipo': 'popup', 'chiave': 'peso',
             'voci': [['auto', 'Automatico (seminero nelle classiche)'], ['Regular', 'Normale'],
                      ['SemiBold', 'Seminero'], ['Bold', 'Neretto']]},
            {'etichetta': 'Foto dell’autore', 'tipo': 'popup', 'chiave': 'foto_autore',
             'voci': [['bn', 'In bianco e nero (resta nei tre colori)'], ['originale', 'Com’è']]},
            {'etichetta': 'Titolo', 'tipo': 'campo', 'chiave': 'titolo', 'nuova_colonna': True,
             'predefinito': texts.get('titolo') or info.get('title', ''), 'suggerimento': 'vuoto = segnaposto'},
            {'etichetta': 'Sottotitolo', 'tipo': 'campo', 'chiave': 'sottotitolo',
             'predefinito': texts.get('sottotitolo', '')},
            {'etichetta': 'Autore', 'tipo': 'campo', 'chiave': 'autore',
             'predefinito': texts.get('autore') or info.get('author', '')},
            {'etichetta': 'Collana', 'tipo': 'campo', 'chiave': 'collana', 'predefinito': texts.get('collana', ''),
             'suggerimento': 'facoltativa (impaginazione «Collana»)'},
            {'etichetta': 'A cura di', 'tipo': 'campo', 'chiave': 'curatori', 'predefinito': texts.get('curatori', ''),
             'suggerimento': 'facoltativo: nomi dei curatori'},
            {'etichetta': 'Citazione in quarta', 'tipo': 'campo', 'chiave': 'citazione',
             'predefinito': texts.get('citazione', ''), 'suggerimento': 'facoltativa; // per andare a capo'},
            {'etichetta': 'Credito copertina', 'tipo': 'campo', 'chiave': 'credito', 'predefinito': texts.get('credito', ''),
             'suggerimento': 'es. In copertina: foto di …'},
            {'etichetta': 'Editore', 'tipo': 'campo', 'chiave': 'editore', 'predefinito': texts.get('editore', ''),
             'suggerimento': 'serve se non c’è il logo'},
            {'etichetta': 'ISBN', 'tipo': 'campo', 'chiave': 'isbn', 'predefinito': texts.get('isbn', ''),
             'suggerimento': 'vuoto = solo lo spazio per il codice'},
            {'etichetta': 'Prezzo', 'tipo': 'campo', 'chiave': 'prezzo', 'predefinito': texts.get('prezzo', ''),
             'suggerimento': 'es. € 16,00 (vuoto = segnaposto)'},
            {'etichetta': 'Codice a barre', 'tipo': 'popup', 'chiave': 'codice',
             'voci': [['esterno', 'In basso, verso il bordo esterno'], ['dorso', 'In basso, verso il dorso (come KDP)']],
             'suggerimento': 'col profilo Italiano è sempre verso il bordo esterno'},
            {'etichetta': 'Testo sul dorso', 'tipo': 'popup', 'chiave': 'verso_dorso',
             'voci': [['giu', 'Dall’alto verso il basso (ISO, KDP, mercato inglese)'],
                      ['su', 'Dal basso verso l’alto (uso italiano tradizionale)']]},
        ]}


def parse_kv(text):
    return dict(x.split('=', 1) for x in (text or '').split('\t') if '=' in x)


# ---------------------------------------------------------------- main
def decode_field(v):
    """I campi lunghi della finestra arrivano con gli a capo scritti come \\n (e // per compatibilità)."""
    return (v or '').replace('\\n', '\n').replace(' // ', '\n').strip()


TESTI_FINESTRA = ('titolo', 'sottotitolo', 'autore', 'editore', 'isbn', 'prezzo', 'collana', 'numero', 'curatori',
                  'credito', 'citazione', 'nota', 'quarta', 'bio', 'aletta anteriore', 'aletta posteriore')


def main(args):
    scelte = {}
    if '--scelte' in args:
        i = args.index('--scelte')
        scelte = parse_kv(args[i + 1] if i + 1 < len(args) else '')
        args = args[:i] + args[i + 2:]
    files = [a for a in args if not a.startswith('--')]
    for a in args:
        if a.startswith('--') and '=' in a:
            k, v = a[2:].split('=', 1)
            scelte[k] = v
    # immagini aggiunte con «Aggiungi immagine…»: vengono dopo quelle scelte nel Finder, nello stesso ordine
    for k in range(1, 9):
        p = scelte.get('extra%d' % k, '').strip()
        if p and os.path.isfile(p) and p.lower().endswith(IMG_EXT) and p not in files:
            files.append(p)
    cover_p, logo_p, interior_p, txt_p, second_p, author_p, back_p = assign(files, scelte)
    texts = read_texts(txt_p)
    info = read_interior(interior_p) if interior_p else {}
    typed = False
    for k in TESTI_FINESTRA:
        key = k.replace(' ', '_')
        if key in scelte:
            v = decode_field(scelte[key])
            if v != (texts.get(k) or '').strip():
                typed = True
            if v:
                texts[k] = v
            elif k in texts and key in scelte and k not in ('titolo', 'autore'):
                texts.pop(k)                       # svuotato nella finestra: non si usa
    if not texts.get('titolo') and info.get('title'):
        texts['titolo'] = info['title']
    if not texts.get('autore') and info.get('author'):
        texts['autore'] = info['author']
    for k in list(texts):
        if k not in ('isbn', 'prezzo'):
            texts[k] = tipografia(texts[k])
    if texts.get('prezzo'):
        texts['prezzo'] = format_prezzo(texts['prezzo'])

    # ---- misure (le stesse del gabarit)
    fmt = scelte.get('formato', '')
    if fmt == 'dal-pdf' or (not fmt and info):
        trim_w, trim_h = info['w'], info['h']
    elif fmt == 'altro':
        trim_w, trim_h = gabarit.parse_size(scelte.get('formato_altro', ''))
    elif fmt:
        trim_w, trim_h = gabarit.parse_size(fmt)
    else:
        sys.exit('Serve il formato: seleziona anche il PDF interno o scegli il formato nella finestra.')
    pages = int(re.sub(r'\D', '', scelte.get('pagine', '') or '') or info.get('pages') or 0)
    if not pages:
        sys.exit('Serve il numero di pagine (o il PDF interno).')
    carta = scelte.get('carta', 'bianca')
    if carta == 'spessore':
        carta = 'spessore=' + (scelte.get('spessore', '').strip() or '0.1')
    stampa, legatura = scelte.get('stampa', 'kdp'), scelte.get('legatura', 'brossura')
    gopts = {k: scelte.get(k, '') for k in ('dorso', 'totale', 'aletta', 'abbondanza')}
    g = gabarit.geometry(stampa, legatura, trim_w, trim_h, pages, carta, gopts)
    REGOLE['copertura_max'] = REGOLE['copertura_tipografia'] if stampa == 'tipografia' else 240

    # ---- grafica
    layout = scelte.get('layout') or ('vivo' if cover_p else 'tipografica')
    if layout not in LAYOUTS:
        layout = 'vivo' if cover_p else 'tipografica'
    scontorna = scelte.get('scontorna', 'auto')
    note_art = []

    def load(p):
        if not p:
            return None, None
        im = ImageOps.exif_transpose(Image.open(p))
        im.info.setdefault('dpi', Image.open(p).info.get('dpi', (300, 300)))
        if scontorna == 'tieni' and not has_alpha(im):
            return im, {'cut': False, 'keyed': False, 'mono': False, 'accent': None, 'main': None, 'ink': None}
        if layout in ('bicromia', 'galleria') and not has_alpha(im):
            # foto e dipinti: mai scontornare, anche se il bordo è uniforme
            return im, {'cut': False, 'keyed': False, 'mono': False, 'accent': None, 'main': None, 'ink': None}
        return prepare_art(im, scontorna)
    cover_img, art = load(cover_p)
    img2, art2 = load(second_p)
    back_img, art_b = load(back_p)
    author_img = None
    if author_p:
        author_img = ImageOps.exif_transpose(Image.open(author_p))
        if scelte.get('foto_autore', 'bn') == 'bn' and author_img.mode not in ('L', 'LA'):
            author_img = ImageOps.grayscale(author_img.convert('RGB'))
            author_img.info['dpi'] = Image.open(author_p).info.get('dpi', (300, 300))
            author_img.info['_bn'] = True
    if img2 is not None and not (art2 or {}).get('cut'):
        note_art.append('La seconda immagine non è scontornata: la uso lo stesso, ma una foto sotto il titolo '
                        'sta meglio in un’altra impaginazione.')
    art = art or {'cut': False}
    cut = bool(art.get('cut'))
    if cut and layout in ('vivo', 'fascia', 'stirata', 'bicromia'):
        layout = 'vignetta'
    if scelte.get('estensione') == 'tutta' and cover_img is not None and not cut and layout in (
            'riquadro', 'cornice', 'collana', 'fascia', 'tipografica', 'biblioteca', 'bianca'):
        note_art.append('Con l’immagine su tutta la copertina l’impaginazione «%s» diventa «al vivo».' % LAYOUTS[layout])
        layout = 'vivo'
    logo_img = Image.open(logo_p) if logo_p else None
    titolo_doc = texts.get('titolo') or 'copertina'

    # colore di fondo
    colore = scelte.get('colore', 'auto')
    bg = parse_hex(scelte.get('hex')) if colore == 'hex' else COLORI.get(colore)
    # CMYK scelti con il selettore (profilo di stampa scritto nel rapporto)
    CMYK_SCELTI.clear()
    for k, chiave in (('hex', 'colore'), ('hex_titolo', 'colore_titolo')):
        c = parse_hex(scelte.get(k)) if scelte.get(chiave) == 'hex' else None
        v = re.findall(r'\d+(?:\.\d+)?', scelte.get('cmyk_' + k) or '')
        if c and len(v) == 4:
            CMYK_SCELTI[c] = tuple(max(0, min(100, int(round(float(x))))) for x in v)
    chosen = bg
    auto_name = ''
    duo_ink = None
    if layout == 'bicromia':
        # la tinta scelta: se è scura è l'inchiostro della bicromia, se è chiara è la carta
        if chosen is not None and lum(chosen) < 0.25:
            duo_ink, bg = chosen, COLORI['avorio']
        else:
            duo_ink = COLORI['blu']
    if bg is None:
        if layout == 'biblioteca':
            if cut or cover_img is None or not art.get('main'):
                auto_name = pick_by_title(PASTELLI, titolo_doc)
                bg = COLORI[auto_name]
            else:
                bg = pastel_of(art['main'])
        elif layout in ('bianca', 'gigante'):
            bg = COLORI['bianco'] if layout == 'bianca' else COLORI[pick_by_title(['acido', 'arancio', 'senape', 'bianco',
                                                                                 'klein', 'fucsia'], titolo_doc)]
            if layout == 'gigante':
                auto_name = [k for k, v in COLORI.items() if v == bg][0]
        elif layout in ('classica_foto', 'bicromia'):
            bg = COLORI['avorio']
        elif layout == 'griglia':
            auto_name = pick_by_title(PIENI, titolo_doc)
            bg = COLORI[auto_name]
        elif layout == 'galleria':
            bg = auto_color(cover_img, layout) if cover_img is not None else COLORI['ardesia']
        elif layout == 'stirata' and cover_img is not None:
            bg = None                                  # dal colore della parte stirata, più sotto
        elif cut:
            # colori presi dall'immagine (docs/04_STRUMENTI.md, passo 5 della 0.2): un disegno su carta tiene la
            # sua carta, così resta com'è; un PNG trasparente va su carta bianca
            if art.get('keyed'):
                bg = tuple(art['keyed_bg'])
                note_art.append('Fondo: il colore della carta del disegno (%s). Scegline un altro in «Colori» e il '
                                'disegno viene scontornato.' % hexs(bg))
            else:
                bg = COLORI['bianco']
        elif layout in ('oggetto', 'tondo') and cover_img is not None:
            bg = auto_color(cover_img, layout)
        elif layout == 'verticale':
            auto_name = pick_by_title(PASTELLI + ['bianco'], titolo_doc)
            bg = COLORI[auto_name]
        else:
            bg = auto_color(cover_img, layout) if cover_img is not None else COLORI['avorio']
    stirata_img = None
    if layout == 'stirata' and cover_img is not None:
        fx_ = next(x for k, x, w in g['panels'] if k == 'front')
        ks = [k for k, _, _ in g['panels']]
        i_ = ks.index('front')
        x1_ = g['W'] if all(k in ('bleed', 'wrap') for k in ks[i_ + 1:]) else fx_ + next(w for k, x, w in g['panels']
                                                                                         if k == 'front')
        stirata_img, avg = stretch_image(cover_img, x1_ - fx_, g['H'], FOCUS.get(scelte.get('focus', 'centro')), 0.5)
        if bg is None:
            bg = tuple(int(v * 0.82) for v in avg)    # spine e quarta: il colore delle strisce, un po' più scuro
    band = band_ink = None
    if layout == 'collana':
        # carta chiara + fascia di colore: se il colore scelto è chiaro fa da carta, altrimenti da fascia
        if lum(bg) > 0.55:
            paper, band = bg, (auto_color(cover_img, layout) if cover_img is not None and not cut else COLORI['blu'])
        else:
            paper, band = COLORI['avorio'], bg
        bg, band_ink = paper, text_on(band)
    ink = text_on(bg)
    if layout in ('vivo', 'stirata') and cover_img is not None:
        ink = (255, 255, 255) if layout == 'vivo' else text_on(bg)

    # colore del titolo e d'accento
    accent = art.get('accent') or (art2 or {}).get('accent')
    ct = scelte.get('colore_titolo', 'auto')
    if ct == 'auto':
        if layout in ('vignetta', 'oggetto', 'tondo') or layout in CLASSICHE:
            ct = 'accento' if accent else 'testo'      # il tocco di colore del disegno, se c'è
        elif layout == 'bianca':
            ct = 'accento' if accent else 'rosso'
        elif layout == 'bicromia':
            ct = 'bicromia'
        else:
            ct = 'testo'
    surface = band if band else bg
    if ct == 'tono':
        title = tone_of(surface, 3.6)
    elif ct == 'accento' and accent:
        title = ensure_contrast(accent, surface, REGOLE['contrasto_titolo'])
    elif ct == 'rosso':
        title = ensure_contrast(ROSSO, surface, REGOLE['contrasto_titolo'])
    elif ct == 'genova':
        title = ensure_contrast(GENOVA, surface, REGOLE['contrasto_titolo'])
    elif ct == 'bicromia':
        title = ensure_contrast(duo_ink, surface, REGOLE['contrasto_titolo'])
    elif ct == 'hex' and parse_hex(scelte.get('hex_titolo')):
        title = parse_hex(scelte.get('hex_titolo'))
    else:
        if ct == 'accento':
            note_art.append('Nessun colore d’accento nell’illustrazione: il titolo resta nel colore dei testi.')
        title = band_ink if band else ink
    accent_col = title if layout == 'bianca' else (accent or title)
    if contrast(title, surface) < REGOLE['contrasto_titolo']:
        note_art.append('Il titolo (%s) su questo fondo (%s) si legge poco: contrasto %.1f:1, meglio almeno 3:1.'
                        % (hexs(title), hexs(surface), contrast(title, surface)))
    disco = None
    if layout == 'tondo':
        disco = tone_of(bg, 1.25 if cut else 1.5)    # sotto un disegno: un tono appena più scuro del fondo

    # colore delle illustrazioni a una tinta
    inch = scelte.get('inchiostro', 'originale')
    if inch == 'originale' and 'si' in (scelte.get('inchiostro_auto') or '').split(','):
        inch = 'auto'                                  # la spunta «rendilo nero o bianco da solo»

    def ink_for(info):
        if not info or not info.get('cut') or not info.get('mono'):
            return None
        src = info.get('ink') or (20, 20, 20)
        under = disco if (layout == 'tondo' and info is art) else bg
        poco = contrast(src, under) < 2.6
        mode = inch
        if mode == 'originale':
            if poco:
                note_art.append('Il disegno si legge poco su questo fondo: in «Immagini» scegli «Colore del disegno: '
                                '%s» (o spunta «rendilo nero o bianco da solo»), oppure un fondo più %s.'
                                % (('Bianco', 'chiaro') if lum(under) < 0.25 else ('Nero', 'scuro')))
            return None
        if mode == 'auto':
            if not poco:
                return None
            mode = 'bianco' if lum(under) < 0.25 else 'nero'
        return {'nero': (24, 22, 22), 'bianco': (250, 249, 245), 'tono': tone_of(bg, 3.0),
                'titolo': title}.get(mode)
    for which, info in (('cover', art), ('cover2', art2), ('quarta', art_b)):
        target = ink_for(info)
        if target is None:
            if inch not in ('auto', 'originale') and info and info.get('cut') and not info.get('mono'):
                note_art.append('L’illustrazione è a colori: non la ricoloro (si ricolorano solo i disegni a una tinta).')
            continue
        if which == 'cover':
            cover_img = recolor(cover_img, target)
        elif which == 'cover2':
            img2 = recolor(img2, target)
        else:
            back_img = recolor(back_img, target)
        info['recolored'] = target

    logo_changed = False
    if logo_img is not None:
        logo_img, trimmed = trim_logo(logo_img)
        logo_img, logo_changed = adapt_logo(logo_img, ink)
        logo_changed = logo_changed or trimmed

    # caratteri: famiglia dei testi e dei titoli, con lo stile esatto installato
    font = (scelte.get('font') or 'EB Garamond').strip()
    font_t = (scelte.get('font_titolo') or font).strip()
    peso = scelte.get('peso', 'auto')
    if peso in ('auto', ''):
        peso = 'SemiBold' if layout in CLASSICHE else ('Bold' if layout == 'gigante' else 'Regular')
    font_notes = []
    for fam, st, what in ((font, scelte.get('peso_testo') or 'Regular', 'testi'), (font_t, peso, 'titolo')):
        r = resolve_font(fam, st)
        if r is None:
            if font_index():
                font_notes.append('Il carattere «%s» (%s) non è installato su questo Mac: Affinity lo segnalerà come '
                                  'mancante. Installalo o scegline un altro.' % (fam, what))
        elif _norm(r[3]) != _norm(st) and not (_norm(st) == 'regular' and _norm(r[3]) in ('book', 'roman', 'normal')):
            font_notes.append('«%s» non ha lo stile «%s»: per il %s uso «%s», il più vicino.' % (fam, st, what, r[3]))
            if what == 'titolo':
                peso = r[3]
    isbn_full, isbn_warn = isbn13(texts.get('isbn')) if texts.get('isbn') else (None, None)
    o = {'layout': layout, 'estensione': scelte.get('estensione', 'fronte'),
         'focus': FOCUS.get(scelte.get('focus', 'centro'), (0.5, 0.5)), 'bg': bg, 'ink': ink,
         'band': band, 'band_ink': band_ink, 'title': title, 'accent': accent_col, 'disco': disco,
         'duo_ink': duo_ink, 'grana': 0.06 if scelte.get('grana', 'si') != 'no' else 0, 'stirata_img': stirata_img,
         'misura': scelte.get('misura', 'grande'), 'posizione': scelte.get('posizione', 'alto'),
         'peso': peso, 'peso_testo': scelte.get('peso_testo') or 'Regular',
         'profilo': scelte.get('profilo', 'generico') if scelte.get('profilo') in PROFILI else 'generico',
         'prof': profilo_da_scelte(scelte, stampa),
         'cut': cut, 'font': font, 'font_titolo': font_t,
         'lettura': 'basso' if scelte.get('lettura_dorso') == 'basso' else 'alto',
         'isbn13': isbn_full, 'isbn_label': isbn_hyphen(isbn_full, texts.get('isbn')) if isbn_full else '',
         'prezzo': texts.get('prezzo', ''), 'titolo_doc': titolo_doc,
         'codice': scelte.get('codice', 'esterno')}
    m = Measure(font, font_t)
    m.title_style = peso
    c = Cover(g, o, texts, cover_img, logo_img, m, img2=img2, author_img=author_img, back_img=back_img)
    c.build()
    layout = o['layout']

    # senza file di partenza il nome viene dal titolo («Il porto_copertina.idml»), o «libro» se manca
    nome_libero = re.sub(r'\s+', ' ', re.sub(r'[\\/:*?"<>|]+', ' ', texts.get('titolo') or '')).strip()[:60] or 'libro'
    base_src = cover_p or interior_p or logo_p or txt_p or os.path.abspath(nome_libero)
    base = os.path.splitext(os.path.abspath(base_src))[0]
    if scelte.get('_uscita'):
        base = scelte['_uscita']
    out = base + '_copertina.idml'
    if logo_changed:
        logo_p = base + '_logo_copertina.png'
        logo_img.save(logo_p, dpi=logo_img.info.get('dpi', (300, 300)))
    files = {'cover': cover_p, 'logo': logo_p, 'autore': author_p}
    if author_img is not None and author_img.info.get('_bn'):
        files['autore'] = base + '_foto_autore_bn.jpg'
        author_img.save(files['autore'], quality=95, dpi=author_img.info.get('dpi', (300, 300)))
    if back_img is not None:
        files['quarta'] = back_p if not (art_b or {}).get('cut') else base + '_illustrazione_quarta.png'
        if files['quarta'] != back_p:
            back_img.save(files['quarta'], dpi=back_img.info.get('dpi', (300, 300)))
    # le illustrazioni scontornate o ricolorate e le immagini generate si salvano accanto, da usare anche altrove
    if cover_img is not None and art.get('cut'):
        files['cover'] = base + '_illustrazione.png'
        cover_img.save(files['cover'], dpi=cover_img.info.get('dpi', (300, 300)))
    if img2 is not None and any(a.get('src') == 'cover2' for _, _, a in c.items):
        files['cover2'] = base + '_illustrazione_2.png'
        img2.convert('RGBA').save(files['cover2'], dpi=img2.info.get('dpi', (300, 300)))
    for key, suf in (('bicromia', '_bicromia.jpg'), ('stirata', '_stirata.jpg')):
        if key in c.extra:
            files[key] = base + suf
            c.extra[key].save(files[key], quality=93, dpi=c.extra[key].info.get('dpi', (300, 300)))
    write_idml(out, c, o, files)
    prev = base + '_copertina_anteprima.pdf'
    vivo = bool(scelte.get('_vivo'))
    draw_preview(prev, c, o, rapida=vivo)
    if vivo:
        # anteprima dal vivo: l'immagine da mostrare si fa qui, senza avviare un altro processo
        import base64, pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(prev)
        try:
            pag = pdf[0]
            k = 1400 / max(pag.get_width(), pag.get_height())
            im = pag.render(scale=k).to_pil().convert('RGB')
        finally:
            pdf.close()
        buf = io.BytesIO()
        im.save(buf, 'JPEG', quality=82)
        with open(base + '_anteprima_vivo.txt', 'w') as fh:
            fh.write('data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode('ascii'))
    # testi scritti nella finestra senza un .txt: si salvano, così la prossima volta basta selezionarlo
    if typed and not txt_p:
        save_texts(base + '_testi_copertina.txt', texts)

    # ---- rapporto
    write_report(base + '_copertina_misure.txt', locals())
    return out


def save_texts(path, t):
    keys = ('titolo', 'sottotitolo', 'autore', 'editore', 'collana', 'numero', 'curatori', 'credito', 'isbn', 'prezzo')
    out = ['%s: %s' % (k if k != 'curatori' else 'a cura di', t[k]) for k in keys if t.get(k)]
    for k in ('nota', 'citazione', 'quarta', 'bio', 'aletta anteriore', 'aletta posteriore'):
        if t.get(k):
            out += ['', '[%s]' % ('autore' if k == 'bio' else k), t[k]]
    open(path, 'w', encoding='utf-8').write('\n'.join(out) + '\n')


def conformita(c, o, g, L):
    """Controlli sulle regole dello stampatore e su quelle tipografiche: (va bene?, descrizione)."""
    out = []
    e, ph = c.e, c.ph
    panels = [(k, x, w) for k, x, w in g['panels'] if k in ('back', 'front', 'flap', 'spine')]
    folds = sorted({round(v, 3) for k, x, w in panels for v in (x, x + w)})
    min_trim = min_fold = 99.0
    sizes = []
    T = style_table(c, o)
    for layer, kind, a in c.items:
        if layer.startswith('Guide') or layer == 'Sfondo' or kind not in ('text', 'image', 'barcode'):
            continue
        if kind == 'image' and a.get('src', 'cover') != 'logo':
            continue                         # immagini e velature possono andare al vivo
        x0, y0, x1, y1 = a['x'], a['y'], a['x'] + a['w'], a['y'] + a['h']
        cx = (x0 + x1) / 2
        pk = next((k for k, x, w in panels if x <= cx <= x + w), None)
        if pk is None:
            continue
        if kind == 'text':
            for st, _ in a['paras']:
                if st in T and not st.startswith('Codice'):
                    sizes.append(T[st]['size'])
        dv = min(y0 - e, e + ph - y1)
        if pk != 'spine':
            px, pw = next((x, w) for k, x, w in panels if k == pk and x <= cx <= x + w)
            edges = [px, px + pw]
            outer = [v for v in edges if round(v, 3) not in folds or v in (folds[0], folds[-1])]
            dh_trim = min([abs(cx - v) - (x1 - x0) / 2 for v in outer] or [99])
            dh_fold = min([abs(cx - v) - (x1 - x0) / 2 for v in edges if v not in outer] or [99])
            min_trim = min(min_trim, dv, dh_trim)
            min_fold = min(min_fold, dh_fold)
        else:
            min_trim = min(min_trim, dv)
    tg = max(REGOLE['taglio'], g['safe'])
    out.append((min_trim >= tg - 0.05, 'Testi e logo ad almeno %.0f mm dal rifilo (il più vicino: %.1f mm).' % (tg, min_trim)))
    out.append((min_fold >= REGOLE['piega'] - 0.05, 'Testi del fronte e della quarta lontani dalle pieghe del dorso '
                '(il più vicino: %.1f mm, minimo %.1f).' % (min_fold, REGOLE['piega'])))
    if 'spine' in c.p:
        sw = c.panel('spine')[1]
        if g['spine_text']:
            ss = max(g['spine_safe'], min(REGOLE['piega'], sw * 0.2))
            out.append((True, 'Dorso %.1f mm: testi ad almeno %.1f mm dalle pieghe.' % (sw, ss)))
        else:
            out.append((True, 'Dorso %.1f mm: niente testo, come richiesto sotto il minimo.' % sw))
    bw, bh = REGOLE['codice']
    mw, mh = REGOLE['codice_min']
    out.append((bw >= mw and bh >= mh, 'Riquadro del codice %.0f × %.0f mm (minimo KDP %.1f × %.1f), fondo bianco, '
                'codice in nero pieno.' % (bw, bh, mw, mh)))
    bc = next((a for l, k, a in c.items if a.get('name') == 'Fondo bianco codice a barre'), None)
    if bc:
        bx, bw_ = c.panel('back')
        d = min(bc['x'] - bx, bx + bw_ - (bc['x'] + bc['w'] + REGOLE['linguetta']), e + ph - (bc['y'] + bc['h']))
        out.append((d >= REGOLE['codice_distanza'], 'Codice ad almeno %.1f mm da rifilo e dorso (%.1f mm).'
                    % (REGOLE['codice_distanza'], d)))
    tac = max(sum(to_cmyk(rgb, camp)) for n, (rgb, camp) in swatches(o).items() if camp is not None)
    out.append((tac <= REGOLE['copertura_max'], 'Copertura d’inchiostro massima %d%% (limite %d%%).'
                % (tac, REGOLE['copertura_max'])))
    if sizes:
        mn = min(sizes)
        out.append((mn >= REGOLE['corpo_min_dorso'], 'Corpo più piccolo %.1f pt (minimo %.0f pt).' % (mn, REGOLE['corpo_min'])))
    ct = contrast(o['ink'], o['bg'])
    out.append((ct >= REGOLE['contrasto_testo'], 'Contrasto dei testi sul fondo %.1f:1 (almeno 4,5:1).' % ct))
    cimg = L['cover_img']
    if cimg is not None:
        frames = [a for l, k, a in c.items if k == 'image' and a.get('src', 'cover') == 'cover']
        if frames:
            a = max(frames, key=lambda a: a['w'] * a['h'])
            ar = cimg.width / cimg.height
            dw = min(a['w'], a['h'] * ar) if a.get('fit') == 'fit' else max(a['w'], a['h'] * ar)
            dpi = cimg.width / (dw / 25.4)
            out.append((dpi >= 250, 'Immagine di copertina a %d dpi in stampa (300 ideale, 250 accettabile).' % dpi))
    out.append((g['edge'] >= 3.0, 'Abbondanza/rimbocco %.2f mm su ogni lato.' % g['edge']))
    return out


def write_report(path, L):
    """Il file delle misure, a sezioni: cosa è stato fatto, cosa controllare, come procedere in Affinity."""
    g, o, c, texts = L['g'], L['o'], L['c'], L['texts']
    stampa, legatura, layout = L['stampa'], L['legatura'], o['layout']
    art, art2, cover_img, logo_img = L['art'], L['art2'], L['cover_img'], L['logo_img']
    prof = o.get('prof') or PROFILI[o['profilo']]
    sep = '─' * 72
    R = ['CREA COPERTINA %s' % VERSIONE, sep,
         'Impaginazione: %s' % LAYOUTS[layout], 'Stampa: %s, %s.   Quarta e dorso: %s.' % (
             gabarit.STAMPE[stampa], gabarit.LEGATURE[legatura], prof['nome']), '',
         'MISURE', sep,
         '  Pagina rifilata   %.1f × %.1f mm   (%d pagine%s)' % (L['trim_w'], L['trim_h'], L['pages'],
                                                             ', dal PDF interno' if L['interior_p'] else ''),
         '  Dorso             %.2f mm   (%s)' % (g['spine'], g['spine_note']),
         '  File intero       %.2f × %.2f mm   (abbondanza/rimbocco compresi)' % (g['W'], g['H']),
         '  Fronte            da %.2f a %.2f mm dal bordo sinistro del file' % next(
             (x, x + w) for k, x, w in g['panels'] if k == 'front'),
         '  Margini dei testi almeno %.0f mm dal rifilo, %.1f mm dalle pieghe del dorso' % (
             max(REGOLE['taglio'], g['safe']), REGOLE['piega']),
         '  Testo sul dorso   %s' % ('dall’alto verso il basso (libro sdraiato col fronte in su: si legge dritto)'
                                    if o['lettura'] == 'alto' else 'dal basso verso l’alto'), '',
         'COLORI (CMYK per la stampa)', sep]
    for name, (rgb, camp) in swatches(o).items():
        if camp is None or (name == 'Velatura' and not any(a.get('fill') == 'Velatura' for _, _, a in c.items)):
            continue
        if name in ('Accento', 'Titolo su fondo') and rgb in (o['title'], o['ink']):
            continue
        cm = to_cmyk(rgb, camp)
        R.append('  %-22s %s   C%d M%d Y%d K%d   (copertura %d%%)%s' % (
            name, hexs(rgb), cm[0], cm[1], cm[2], cm[3], sum(cm),
            '  nero ricco: solo per le campiture' if camp and cm == REGOLE['nero_ricco'] else
            ('  scelto con il selettore (%s)' % PROFILI_CMYK.get(L['scelte'].get('profilo_cmyk') or 'patinata', '')
             if tuple(int(v) for v in rgb[:3]) in CMYK_SCELTI else '')))
    if L['auto_name']:
        R.append('  Fondo scelto dalla tavolozza: %s' % NOMI_COLORI[L['auto_name']].replace('Pastello – ', 'pastello '))
    R += ['  Testi piccoli in solo nero (K 100) o in bianco carta; copertura massima %d%%.' % REGOLE['copertura_max'],
          '', 'CARATTERI', sep,
          '  Testi:  %s %s        Titoli:  %s %s' % (o['font'], o['peso_testo'], o['font_titolo'], o['peso']),
          '  Stili: «Copertina – Base» (carattere, lingua italiana, crenatura ottica) → Fronte / Dorso / Quarta /',
          '  Alette → singoli elementi. Cambi il carattere della Base e cambia tutta la copertina; cambi',
          '  «Copertina – Titoli» e cambiano i titoli di fronte e dorso.']
    R += ['  ' + n for n in L['font_notes']]
    R += ['', 'IMMAGINI', sep]
    for n, info, p in (('Copertina', art, L['cover_p']), ('Seconda illustrazione', art2, L['second_p'])):
        if not info or not p:
            continue
        if info.get('cut'):
            how = ('fondo %s tolto in automatico: controlla i bordi del tratto' % hexs(info['keyed_bg'])
                   if info.get('keyed') else 'già scontornata (PNG trasparente)')
            kind = ('a una tinta con un colore d’accento %s' % hexs(info['accent']) if info.get('accent')
                    else ('a una tinta' if info.get('mono') else 'a colori'))
            R.append('  %s: %s – %s, %s.' % (n, os.path.basename(p), how, kind))
            if info.get('recolored'):
                R.append('     ricolorata in %s (i tocchi di colore restano com’erano).' % hexs(info['recolored']))
        else:
            R.append('  %s: %s' % (n, os.path.basename(p)))
    if cover_img is not None:
        frames = [a for l, k, a in c.items if k == 'image' and a.get('src', 'cover') in ('cover', 'bicromia', 'stirata')]
        if frames:
            a = max(frames, key=lambda a: a['w'] * a['h'])
            im = c.extra.get(a.get('src')) if a.get('src') in ('bicromia', 'stirata') else cover_img
            ar = im.width / im.height
            dw = min(a['w'], a['h'] * ar) if a.get('fit') == 'fit' else (a['w'] if a.get('fit') == 'stretch'
                                                                          else max(a['w'], a['h'] * ar))
            dpi = im.width / (dw / 25.4)
            R.append('  Risoluzione in stampa: %d dpi%s' % (dpi, '  ok' if dpi >= 300 else (
                '  accettabile' if dpi >= 250 else '  BASSA: serve un file più grande (almeno 300 dpi)')))
    for key, label in (('bicromia', 'Foto in bicromia'), ('stirata', 'Immagine stirata')):
        if key in L['files']:
            R.append('  %s salvata accanto: %s' % (label, os.path.basename(L['files'][key])))
    if L['back_p']:
        R.append('  Quarta: %s (a destra di codice e prezzo)' % os.path.basename(L['back_p']))
    if L['author_p']:
        R.append('  Foto dell’autore: %s%s' % (os.path.basename(L['author_p']),
                 ' (convertita in bianco e nero)' if L['author_img'] is not None and L['author_img'].info.get('_bn') else ''))
    if logo_img is not None:
        R.append('  Logo: %d × %d px%s' % (logo_img.width, logo_img.height,
                 ' – ricolorato nel colore dei testi con il fondo trasparente' if L['logo_changed'] else ''))
    else:
        R.append('  Logo: nessuno – al suo posto c’è il nome dell’editore.')
    R += ['', 'CODICE A BARRE E PREZZO', sep]
    if L['isbn_warn']:
        R.append('  ' + L['isbn_warn'])
    R.append('  Riquadro bianco %.0f × %.0f mm con «%s» in alto: sotto resta bianco per il codice di tec-it'
             % (REGOLE['codice'][0], REGOLE['codice'][1], ('ISBN ' + o['isbn_label']) if o.get('isbn_label')
                else 'ISBN 978-88-XXXX-XXX-X'))
    R.append('  (la guida azzurra mostra dove incollarlo; mai un codice fatto con l’IA). Linguetta nera del prezzo a destra.')
    R.append('  Prezzo: %s' % (o['prezzo'] or 'segnaposto € 00,00'))
    R += ['', 'CONFORMITÀ (%s)' % gabarit.STAMPE[stampa], sep]
    R += ['  %s %s' % ('✓' if ok else '✗', txt) for ok, txt in conformita(c, o, g, L)]
    todo = [k for k in ('titolo', 'autore', 'quarta') if not texts.get(k)]
    notes = c.report + g['notes'] + L['note_art']
    R += ['', 'DA CONTROLLARE', sep]
    R += ['  ☐ ' + x for x in (['Segnaposto da riscrivere: %s.' % ', '.join(todo)] if todo else []) + notes]
    R += ['  ☐ ATTENZIONE: ' + w for w in g['warn']]
    R += ['  ☐ Colori: conversione senza profilo, da verificare con una prova di stampa.',
          '', 'IN AFFINITY', sep,
          '  1. File → Apri il file .idml. Se mancano caratteri, installa quelli indicati sopra.',
          '  2. Livelli: Sfondo, Immagini, Velature, Filetti, Testi, Logo e codice, Guide (non stampare).',
          '     Le guide arancioni sono la gabbia (riga d’attacco e riga di base); il livello va nascosto',
          '     o eliminato prima di esportare.',
          '  3. Per cambiare carattere a tutta la copertina modifica lo stile «Copertina – Base».',
          '  4. Esporta in PDF/X CMYK con l’abbondanza già nella pagina (il file è già alla misura totale),',
          '     senza segni di taglio, immagini a 300 dpi.',
          '', 'Fonte delle misure: %s.' % gabarit.FONTI[stampa]]
    open(path, 'w', encoding='utf-8').write('\n'.join(R) + '\n')



if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--spec']:
        print(json.dumps(window_spec(a[1] if len(a) > 1 else 'tutto', a[2:]), ensure_ascii=False))
        sys.exit(0)
    if a == ['--verifica']:
        print('Crea copertina', VERSIONE)
        sys.exit(0)
    print(main(a))
