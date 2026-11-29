#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "lxml", "pdfplumber", "pypdf"]
# ///
"""
Prepara immagini – le immagini pronte per la stampa, e quali sono troppo piccole.

Uso:  prepara_immagini.py CARTELLA | IMMAGINI… | MANOSCRITTO(.docx .doc .odt .rtf .pdf) [--profilo P.json]
                          [--scelte "chiave=valore<TAB>…"]
      prepara_immagini.py --spec   (la finestra delle scelte, in JSON)

- da un manoscritto estrae le immagini nell'ordine del testo, con gli stessi numeri dei segnaposto
  [IMG nn] di Pulisci;
- colore: scala di grigi per la stampa in bianco e nero, oppure a colori come sono;
- toglie la trasparenza (fondo bianco); a scelta livelli automatici leggeri;
- a scelta porta a 300 dpi a piena gabbia quelle più piccole (ingrandimento con nitidezza leggera:
  non aggiunge dettaglio, il rapporto lo dice);
- salva in TIFF senza perdita, con i dpi impostati in modo che in Affinity entrino già nella gabbia.
L'ultima riga stampata è il percorso della cartella creata.
"""
import sys, os, io, json, glob, tempfile, shutil
from PIL import Image, ImageOps, ImageFilter

VERSIONE = '2.0'
EXT = ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp', '.gif', '.webp', '.heic')
DOCS = ('.docx', '.doc', '.odt', '.rtf', '.pdf')
MM = 25.4
MAX_UPSCALE = 4.0
HERE = os.path.dirname(os.path.abspath(__file__))


def profiles_dir():
    return os.path.join(HERE, 'profili')


def load_profile(path, scelte=None):
    if scelte and scelte.get('profilo'):
        p = os.path.join(profiles_dir(), scelte['profilo'] + '.json')
        if os.path.exists(p):
            path = p
    if path and os.path.exists(path):
        return json.load(open(path, encoding='utf-8'))
    profs = sorted(glob.glob(os.path.join(profiles_dir(), '*.json')))
    return json.load(open(profs[0], encoding='utf-8')) if profs else {}


def window_spec():
    profs = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(profiles_dir(), '*.json')))
    return {'titolo': 'Prepara immagini', 'bottone': 'Prepara',
            'testo': 'Da una cartella, da immagini o direttamente dal manoscritto (.docx, .doc, PDF).',
            'righe': [
                {'tipo': 'sezione', 'etichetta': 'Libro'},
                {'etichetta': 'Template (gabbia)', 'tipo': 'popup', 'chiave': 'profilo', 'voci': [[p, p] for p in profs],
                 'aiuto': 'Dalla gabbia del template viene la larghezza massima delle immagini'},
                {'tipo': 'sezione', 'etichetta': 'Immagini'},
                {'etichetta': 'Colore', 'tipo': 'popup', 'chiave': 'colore',
                 'voci': [['grigio', 'Scala di grigi, per la stampa in b/n'], ['colori', 'A colori, come sono']]},
                {'etichetta': 'Immagini piccole', 'tipo': 'popup', 'chiave': 'ingrandisci',
                 'voci': [['no', 'Lasciale come sono (segnalate nel rapporto)'],
                          ['si', 'Portale a 300 dpi a piena gabbia']]},
                {'etichetta': 'Ritocco', 'tipo': 'popup', 'chiave': 'ritocco',
                 'voci': [['no', 'Nessuno'], ['livelli', 'Livelli automatici leggeri (scansioni spente)']]},
            ]}


def parse_scelte(text):
    out = {}
    for kv in (text or '').split('\t'):
        if '=' in kv:
            k, v = kv.split('=', 1)
            out[k.strip()] = v.strip()
    return out


# ---------------------------------------------------------------- raccolta
def extract_from_document(path, work):
    """immagini di un manoscritto, nell'ordine del testo e numerate come i segnaposto di Pulisci"""
    sys.path.insert(0, HERE)
    import pulisci
    if path.lower().endswith('.pdf'):
        import da_pdf
        rd = da_pdf.PdfManuscript(path, pulisci)
    else:
        docx, _ = pulisci.convert_if_needed(path, work)
        rd = pulisci.Reader(docx)
    paras, _ = rd.body_paragraphs()
    out, missing = [], []
    n = 0
    for p in paras:
        for c in p.cells:
            if c.ch != pulisci.TOK_IMG:
                continue
            n += 1
            data, ext = rd.media(c.data)
            name = 'IMG_%02d' % n
            if not data:
                missing.append(name)
                continue
            if ext in ('.emf', '.wmf'):
                missing.append('%s (formato %s: aprilo in Word e salvalo come immagine)' % (name, ext))
                continue
            f = os.path.join(work, name + (ext or '.img'))
            open(f, 'wb').write(data)
            out.append(f)
    return out, missing


def image_from_pdf(path, work):
    """immagine più grande contenuta in un PDF di una pagina (scansioni, tavole esportate in PDF);
    salvata come PNG con il nome del PDF. None se non ne contiene."""
    try:
        import pypdf
        best = None
        for pg in pypdf.PdfReader(path).pages[:1]:
            for im in pg.images:
                i = im.image
                if best is None or i.size[0] * i.size[1] > best.size[0] * best.size[1]:
                    best = i
        if best is None:
            return None
        out = os.path.join(work, os.path.splitext(os.path.basename(path))[0] + '.png')
        best.save(out)
        return out
    except Exception:
        return None


def collect(args, work):
    files, missing, sources = [], [], []
    for a in args:
        if os.path.isdir(a):
            for f in sorted(os.listdir(a)):
                if f.startswith('.'):
                    continue
                if f.lower().endswith(EXT):
                    files.append(os.path.join(a, f))
                elif f.lower().endswith('.pdf'):      # PDF in una cartella di immagini: l'immagine che contiene
                    got = image_from_pdf(os.path.join(a, f), work)
                    if got:
                        files.append(got)
                    else:
                        missing.append(f + ' (PDF senza immagini dentro: inseriscilo direttamente in Affinity)')
        elif a.lower().endswith(EXT):
            files.append(a)
        elif a.lower().endswith(DOCS):
            got, miss = extract_from_document(a, work)
            files += got
            missing += miss
            sources.append(a)
    return files, missing, sources


# ---------------------------------------------------------------- lavorazione
def flatten(im):
    if im.mode in ('RGBA', 'LA', 'P', 'PA'):
        im = im.convert('RGBA')
        bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        return bg.convert('RGB')
    if im.mode in ('I;16', 'I', 'F'):
        return im.convert('L')
    if im.mode not in ('RGB', 'L', 'CMYK'):
        return im.convert('RGB')
    return im


def main(args, profile, scelte=None):
    scelte = scelte or {}
    cfg = {'colore': 'grigio', 'gabbia_mm': [101, 159], 'dpi': 300, 'dpi_minimo': 200}
    cfg.update(profile.get('immagini', {}))
    colore = scelte.get('colore') or ('grigio' if cfg['colore'] == 'grigio' else 'colori')
    upscale = scelte.get('ingrandisci') == 'si'
    livelli = scelte.get('ritocco') == 'livelli'
    work = tempfile.mkdtemp(prefix='immagini_')
    try:
        files, missing, sources = collect(args, work)
        if not files and not missing:
            sys.exit('Nessuna immagine trovata: seleziona la cartella «immagini», delle immagini o il manoscritto.')
        first = os.path.abspath(args[0]).rstrip('/')
        if first.lower().endswith(DOCS):
            out_dir = os.path.splitext(first)[0] + ' – immagini stampa'
            label = os.path.basename(first)
        else:
            base_dir = first if os.path.isdir(first) else os.path.dirname(first)
            out_dir = base_dir.rstrip('/') + ' – stampa'
            label = base_dir
        os.makedirs(out_dir, exist_ok=True)
        gw, gh = cfg['gabbia_mm']
        target, minimum = cfg['dpi'], cfg['dpi_minimo']
        rows, small, enlarged, problems = [], [], [], [m if '(PDF' in m else '%s: non trovata nel documento' % m for m in missing]
        for f in files:
            name = os.path.splitext(os.path.basename(f))[0]
            try:
                im = Image.open(f)
                im = ImageOps.exif_transpose(im)
                im.load()
            except Exception as e:
                problems.append('%s: non riesco ad aprirla (%s)' % (os.path.basename(f), e))
                continue
            orig_mode, (w0, h0) = im.mode, im.size
            im = flatten(im)
            if colore == 'grigio' and im.mode != 'L':
                im = im.convert('RGB').convert('L')
            if livelli and im.mode == 'L':
                im = ImageOps.autocontrast(im, cutoff=0.5)
            elif livelli and im.mode == 'RGB':
                im = ImageOps.autocontrast(im, cutoff=0.5, preserve_tone=True)   # senza cambiare i colori
            w, h = im.size
            fit_dpi = max(w / (gw / MM), h / (gh / MM))     # dpi alla misura più grande che entra nella gabbia
            note = ''
            if upscale and fit_dpi < target:
                factor = min(target / fit_dpi, MAX_UPSCALE)
                nw, nh = round(w * factor), round(h * factor)
                big = im.convert('RGB') if im.mode == 'CMYK' else im
                big = big.resize((nw, nh), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
                im = big.convert('CMYK') if orig_mode == 'CMYK' and colore != 'grigio' else big
                note = 'ingrandita ×%.1f (da %d×%d px)' % (factor, w, h)
                enlarged.append((name, factor, fit_dpi))
                w, h = im.size
                fit_dpi = max(w / (gw / MM), h / (gh / MM))
            dpi = max(fit_dpi, target)
            out_w, out_h = w / dpi * MM, h / dpi * MM
            fit_mm = (w / fit_dpi * MM, h / fit_dpi * MM)
            out = os.path.join(out_dir, name + '.tif')
            im.save(out, 'TIFF', compression='tiff_lzw', dpi=(dpi, dpi))
            real_dpi = fit_dpi if not note else enlarged[-1][2]   # la risoluzione vera, prima dell'ingrandimento
            if real_dpi >= target - 0.5:
                verdict = 'ok anche a piena gabbia'
            elif real_dpi >= minimum:
                verdict = 'a piena gabbia %d dpi veri: accettabile per una foto' % real_dpi
            else:
                verdict = 'PICCOLA: a piena gabbia solo %d dpi veri' % real_dpi
                small.append('%s: %d×%d px, a 300 dpi al massimo %d×%d mm (a 200 dpi %d×%d mm)'
                             % (name, w0, h0, w0 / target * MM, h0 / target * MM, w0 / minimum * MM, h0 / minimum * MM))
            if note:
                verdict += ' · ' + note
            rows.append('%-8s %5d×%-5d px %-5s → %-7s si piazza a %3d×%-3d mm  %s'
                        % (name, w0, h0, orig_mode, 'grigio' if im.mode == 'L' else im.mode, out_w, out_h, verdict))
        R = ['PREPARA IMMAGINI – rapporto', 'Da: %s' % label,
             'Gabbia del testo: %d×%d mm, stampa a %d dpi (minimo accettabile %d).' % (gw, gh, target, minimum),
             'Scelte: %s; %s; %s.' % ('scala di grigi' if colore == 'grigio' else 'a colori come sono',
                                     'piccole portate a 300 dpi' if upscale else 'nessun ingrandimento',
                                     'livelli automatici leggeri' if livelli else 'nessun ritocco'), '']
        brief = '%d immagini preparate' % len(rows)
        brief += '; %d troppo piccole' % len(small) if small else ', nessuna troppo piccola'
        if enlarged:
            brief += '; %d ingrandite' % len(enlarged)
        if problems:
            brief += '; %d problemi' % len(problems)
        R += ['IN BREVE: %s.' % brief, '']
        R += rows
        if problems:
            R += ['', '== PROBLEMI'] + ['   ' + p for p in problems]
        if small:
            R += ['', '== TROPPO PICCOLE per stamparle grandi (chiedi un originale migliore o usale piccole)']
            R += ['   ' + p for p in small]
        if enlarged:
            R += ['', '== INGRANDITE fino a 300 dpi a piena gabbia',
                  '   L’ingrandimento non aggiunge dettaglio: l’immagine è più morbida dell’originale. Guardale a 100%.']
            for name, factor, real in enlarged:
                R.append('   %-8s ×%.1f  (risoluzione vera a piena gabbia %d dpi)%s'
                         % (name, factor, real, '  – MOLTO ingrandita: meglio un originale' if factor >= 2 else ''))
            if any(f >= MAX_UPSCALE for _, f, _ in enlarged):
                R.append('   (ingrandimento fermato a ×%g: oltre peggiora soltanto)' % MAX_UPSCALE)
        if colore == 'colori':
            R += ['', 'A colori: Affinity le converte in CMYK all’esportazione del PDF di stampa (PDF/X).']
        R += ['', 'Le immagini sono in TIFF senza perdita, senza trasparenza. In Affinity entrano già nella gabbia:',
              'se le ingrandisci oltre quella misura scendono sotto i %d dpi.' % target, '',
              'Prepara immagini %s' % VERSIONE]
        open(os.path.join(out_dir, 'immagini_rapporto.txt'), 'w', encoding='utf-8').write('\n'.join(R) + '\n')
        return out_dir
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--verifica']:
        print('Prepara immagini', VERSIONE)
        sys.exit(0)
    if args == ['--spec']:
        print(json.dumps(window_spec(), ensure_ascii=False))
        sys.exit(0)
    scelte = {}
    if '--scelte' in args:
        i = args.index('--scelte')
        scelte = parse_scelte(args[i + 1] if i + 1 < len(args) else '')
        args = args[:i] + args[i + 2:]
    prof = None
    if '--profilo' in args:
        i = args.index('--profilo')
        prof = args[i + 1]
        args = args[:i] + args[i + 2:]
    print(main(args, load_profile(prof, scelte), scelte))
