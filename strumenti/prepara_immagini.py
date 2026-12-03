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
- per la stampa: grigi con la compensazione dell'allargamento del punto (profilo ISO Coated v2 Grey), a colori
  come sono (RGB con il loro profilo, li converte lo stampatore) oppure in CMYK con un profilo standard
  (ISO Coated v2 300% per la carta patinata, PSO Uncoated per la carta uso mano), sempre dal profilo
  dell'immagine; TIFF senza perdita o JPG di alta qualità, con i dpi impostati in modo che nel programma
  d'impaginazione entrino già nella gabbia;
- per il web: sRGB, ridotte al lato scelto, in WebP o JPG;
- toglie la trasparenza (fondo bianco); a scelta livelli automatici leggeri;
- a scelta porta a 300 dpi a piena gabbia quelle più piccole (ingrandimento con nitidezza leggera:
  non aggiunge dettaglio, il rapporto lo dice);
- dal manoscritto: l'elenco delle immagini nell'ordine del testo con le didascalie trovate (didascalie.txt).
Profili colore in strumenti/colore (basICColor, licenza Zlib: vedi CREDITI.md).
L'ultima riga stampata è il percorso della cartella creata.
"""
import sys, os, io, re, json, glob, tempfile, shutil
from PIL import Image, ImageOps, ImageFilter, ImageCms
from condivisi import avanzamento
from condivisi.uscite import cartella_di as cartella_uscite

VERSIONE = '2.1'
EXT = ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp', '.gif', '.webp', '.heic')
DOCS = ('.docx', '.doc', '.odt', '.rtf', '.pdf')
MM = 25.4
MAX_UPSCALE = 4.0
HERE = os.path.dirname(os.path.abspath(__file__))


COLORE = os.path.join(HERE, 'colore')
# destinazione → (nome per il rapporto, file del profilo o None, modo dell'immagine)
DESTINAZIONI = {
    'grigio': ('grigi per la stampa (ISO Coated v2 Grey, con la compensazione dell’allargamento del punto)',
               'ISOcoated_v2_grey1c_bas.ICC', 'L'),
    'colori': ('a colori come sono (RGB con il loro profilo: li converte lo stampatore)', None, 'RGB'),
    'cmyk_patinata': ('CMYK per carta patinata (ISO Coated v2 300%, FOGRA39)', 'ISOcoated_v2_300_bas.ICC', 'CMYK'),
    'cmyk_usomano': ('CMYK per carta uso mano (PSO Uncoated, FOGRA47)', 'PSO_Uncoated_ISO12647_bas.ICC', 'CMYK'),
}
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB'))
FLAG_BPC = ImageCms.Flags.BLACKPOINTCOMPENSATION


def profilo(nome):
    return ImageCms.ImageCmsProfile(os.path.join(COLORE, nome))


def profilo_di(im):
    """Il profilo colore dell'immagine, se ne ha uno leggibile; altrimenti quello standard del suo modo."""
    icc = im.info.get('icc_profile')
    if icc:
        try:
            pr = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            spazio = pr.profile.xcolor_space.strip()
            atteso = {'CMYK': 'CMYK', 'L': 'GRAY', 'LA': 'GRAY'}.get(im.mode, 'RGB')
            if spazio == atteso:                    # un profilo che non è del tipo dell'immagine non vale
                return pr, True
        except Exception:
            pass
    if im.mode == 'CMYK':
        return profilo(DESTINAZIONI['cmyk_patinata'][1]), False
    return SRGB, False


def converti(im, src, dest_prof, modo, intento):
    """Conversione con LittleCMS e compensazione del punto nero, come Photoshop e Affinity."""
    if im.mode not in ('RGB', 'CMYK', 'L'):
        im = im.convert('RGB')
    try:
        return ImageCms.profileToProfile(im, src, dest_prof, renderingIntent=intento, outputMode=modo, flags=FLAG_BPC)
    except Exception:
        # profilo dell'immagine illeggibile per LittleCMS: si riparte dai colori trattati come sRGB
        if im.mode != 'RGB':
            im = im.convert('RGB')
        return ImageCms.profileToProfile(im, SRGB, dest_prof, renderingIntent=intento, outputMode=modo, flags=FLAG_BPC)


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
                {'tipo': 'sezione', 'etichetta': 'Destinazione'},
                {'etichetta': 'Per', 'tipo': 'popup', 'chiave': 'uscita', 'predefinito': 'stampa',
                 'voci': [['stampa', 'La stampa del libro'], ['web', 'Il web (sito, ebook, social)']]},
                {'tipo': 'sezione', 'etichetta': 'Stampa', 'mostra_se': {'chiave': 'uscita', 'valori': ['stampa']}},
                {'etichetta': 'Colore', 'tipo': 'popup', 'chiave': 'colore', 'predefinito': 'grigio',
                 'voci': [['grigio', 'Grigi, per gli interni in bianco e nero'],
                          ['colori', 'A colori, come sono (RGB)'],
                          ['cmyk_patinata', 'CMYK, carta patinata (FOGRA39)'],
                          ['cmyk_usomano', 'CMYK, carta uso mano (FOGRA47)']],
                 'aiuto': 'Stampa su richiesta (KDP, IngramSpark): grigi o RGB, converte lo stampatore. '
                          'Tipografia: chiedi quale profilo CMYK usa',
                 'mostra_se': {'chiave': 'uscita', 'valori': ['stampa']}},
                {'etichetta': 'File', 'tipo': 'popup', 'chiave': 'formato', 'predefinito': 'tiff',
                 'voci': [['tiff', 'TIFF, senza perdita'], ['jpg', 'JPG, qualità massima (più leggero)']],
                 'mostra_se': {'chiave': 'uscita', 'valori': ['stampa']}},
                {'etichetta': 'Immagini piccole', 'tipo': 'popup', 'chiave': 'ingrandisci',
                 'voci': [['no', 'Lasciale come sono (segnalate nel rapporto)'],
                          ['si', 'Portale a 300 dpi a piena gabbia']],
                 'mostra_se': {'chiave': 'uscita', 'valori': ['stampa']}},
                {'tipo': 'sezione', 'etichetta': 'Web', 'mostra_se': {'chiave': 'uscita', 'valori': ['web']}},
                {'etichetta': 'Lato lungo', 'tipo': 'popup', 'chiave': 'lato', 'predefinito': '1600',
                 'voci': [['1200', '1200 px (leggere)'], ['1600', '1600 px'], ['2400', '2400 px (schermi grandi)']],
                 'mostra_se': {'chiave': 'uscita', 'valori': ['web']}},
                {'etichetta': 'File', 'tipo': 'popup', 'chiave': 'formato_web', 'predefinito': 'webp',
                 'voci': [['webp', 'WebP (più leggero)'], ['jpg', 'JPG (va ovunque)']],
                 'mostra_se': {'chiave': 'uscita', 'valori': ['web']}},
                {'tipo': 'sezione', 'etichetta': 'Ritocco'},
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
    out, missing, didascalie = [], [], {}
    n = 0
    for k, p in enumerate(paras):
        for c in p.cells:
            if c.ch != pulisci.TOK_IMG:
                continue
            n += 1
            data, ext = rd.media(c.data)
            name = 'IMG_%02d' % n
            dida = didascalia(p, paras[k + 1] if k + 1 < len(paras) else None, pulisci)
            if dida:
                didascalie[name] = dida
            if not data:
                missing.append(name)
                continue
            if ext in ('.emf', '.wmf'):
                missing.append('%s (formato %s: aprilo in Word e salvalo come immagine)' % (name, ext))
                continue
            f = os.path.join(work, name + (ext or '.img'))
            open(f, 'wb').write(data)
            out.append(f)
    return out, missing, didascalie


TITOLO = re.compile(r'(?i)^(capitolo|parte|chapter|part|prologo|epilogo|appendice)\b|^[\dIVXLC]+\.?$')


def didascalia(p, dopo, pulisci):
    """La didascalia di un'immagine: il testo che segue l'immagine nello stesso paragrafo, oppure il paragrafo
    dopo se è corto e centrato o in corsivo (come si impagina una didascalia) e non è un titolo."""
    stesso = ''.join(c.ch for c in p.cells if isinstance(c.ch, str) and c.ch != pulisci.TOK_IMG
                     and len(c.ch) == 1 and ord(c.ch) < 0xE000).strip()
    if stesso:
        return stesso
    if dopo is None:
        return ''
    t = dopo.plain().strip()
    if not t or len(t) > 260 or TITOLO.match(t) or any(c.ch == pulisci.TOK_IMG for c in dopo.cells):
        return ''
    lettere = [c for c in dopo.cells if isinstance(c.ch, str) and c.ch.strip()]
    corsivo = lettere and sum(1 for c in lettere if c.props.get('i')) > 0.8 * len(lettere)
    return t if (dopo.jc == 'C' or corsivo) else ''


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
    files, missing, sources, didascalie = [], [], [], {}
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
                        missing.append(f + ' (PDF senza immagini dentro: inseriscilo direttamente nell’impaginazione)')
        elif a.lower().endswith(EXT):
            files.append(a)
        elif a.lower().endswith(DOCS):
            got, miss, dida = extract_from_document(a, work)
            files += got
            missing += miss
            didascalie.update(dida)
            sources.append(a)
    return files, missing, sources, didascalie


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
    web = scelte.get('uscita') == 'web'
    colore = scelte.get('colore') or ('grigio' if cfg['colore'] == 'grigio' else 'colori')
    if colore not in DESTINAZIONI:
        colore = 'grigio'
    jpg = scelte.get('formato') == 'jpg'
    upscale = scelte.get('ingrandisci') == 'si' and not web
    livelli = scelte.get('ritocco') == 'livelli'
    try:
        lato = max(300, min(6000, int(str(scelte.get('lato', '1600')).strip())))
    except ValueError:
        lato = 1600
    webp = scelte.get('formato_web', 'webp') != 'jpg'
    nome_dest, file_prof, modo = DESTINAZIONI[colore]
    dest_prof = profilo(file_prof) if file_prof else None
    work = tempfile.mkdtemp(prefix='immagini_')
    try:
        avanzamento.passo(0, 0, 'Ricerca delle immagini')
        files, missing, sources, didascalie = collect(args, work)
        if not files and not missing:
            sys.exit('Nessuna immagine trovata: scegli la cartella delle immagini, delle immagini o il manoscritto.')
        first = os.path.abspath(args[0]).rstrip('/')
        if first.lower().endswith(DOCS):
            out_dir = os.path.join(cartella_uscite(first), os.path.splitext(os.path.basename(first))[0]
                                   + (' – immagini web' if web else ' – immagini stampa'))
            label = os.path.basename(first)
        else:
            base_dir = first if os.path.isdir(first) else os.path.dirname(first)
            out_dir = os.path.join(cartella_uscite(base_dir), os.path.basename(base_dir.rstrip('/'))
                                   + (' – web' if web else ' – stampa'))
            label = base_dir
        os.makedirs(out_dir, exist_ok=True)
        gw, gh = cfg['gabbia_mm']
        target, minimum = cfg['dpi'], cfg['dpi_minimo']
        rows, small, enlarged, problems = [], [], [], [m if '(PDF' in m else '%s: non trovata nel documento' % m for m in missing]
        nomi, coperture, senza_profilo = [], [], []
        for k, f in enumerate(files):
            name = os.path.splitext(os.path.basename(f))[0]
            avanzamento.passo(k, len(files), 'Immagine %d di %d' % (k + 1, len(files)))
            try:
                im = Image.open(f)
                im = ImageOps.exif_transpose(im)
                im.load()
            except Exception:
                problems.append('%s: non riesco ad aprirla (file danneggiato o di un tipo che non conosco)'
                                % os.path.basename(f))
                continue
            orig_mode, (w0, h0) = im.mode, im.size
            src, dichiarato = profilo_di(im)
            if not dichiarato and im.mode in ('RGB', 'RGBA', 'P', 'CMYK'):
                senza_profilo.append(name)
            im = flatten(im)
            if livelli and im.mode == 'L':
                im = ImageOps.autocontrast(im, cutoff=0.5)
            elif livelli and im.mode == 'RGB':
                im = ImageOps.autocontrast(im, cutoff=0.5, preserve_tone=True)   # senza cambiare i colori
            nomi.append(name)
            if web:
                # sRGB, lato lungo al massimo come scelto (mai ingrandite), con il profilo dentro
                if im.mode == 'L':
                    im = im.convert('RGB')
                elif not (im.mode == 'RGB' and not dichiarato):
                    im = converti(im, src, SRGB, 'RGB', ImageCms.Intent.PERCEPTUAL)
                if max(im.size) > lato:
                    k = lato / max(im.size)
                    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
                out = os.path.join(out_dir, name + ('.webp' if webp else '.jpg'))
                if webp:
                    im.save(out, 'WEBP', quality=84, method=6, icc_profile=SRGB.tobytes())
                else:
                    im.save(out, 'JPEG', quality=86, optimize=True, progressive=True, icc_profile=SRGB.tobytes())
                rows.append('%-8s %5d×%-5d px → %5d×%-5d px  %5d KB' % (name, w0, h0, im.width, im.height,
                                                                         round(os.path.getsize(out) / 1024)))
                continue
            # stampa: dal profilo dell'immagine a quello scelto
            if colore == 'grigio' and im.mode != 'L':
                im = converti(im, src, dest_prof, 'L', ImageCms.Intent.RELATIVE_COLORIMETRIC)
            elif colore.startswith('cmyk') and im.mode != 'CMYK':
                if im.mode == 'L':
                    im = im.convert('RGB')
                im = converti(im, src, dest_prof, 'CMYK', ImageCms.Intent.PERCEPTUAL)
            elif colore.startswith('cmyk') and dichiarato:
                im = converti(im, src, dest_prof, 'CMYK', ImageCms.Intent.RELATIVE_COLORIMETRIC)
            icc = dest_prof.tobytes() if dest_prof and im.mode == modo and im.mode != 'RGB' else \
                (src.tobytes() if im.mode == 'RGB' else None)
            if im.mode == 'L' and colore != 'grigio':
                icc = None                                   # grigi già grigi lasciati come sono
            w, h = im.size
            fit_dpi = max(w / (gw / MM), h / (gh / MM))     # dpi alla misura più grande che entra nella gabbia
            note = ''
            if upscale and fit_dpi < target:
                factor = min(target / fit_dpi, MAX_UPSCALE)
                nw, nh = round(w * factor), round(h * factor)
                im = im.resize((nw, nh), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
                note = 'ingrandita ×%.1f (da %d×%d px)' % (factor, w, h)
                enlarged.append((name, factor, fit_dpi))
                w, h = im.size
                fit_dpi = max(w / (gw / MM), h / (gh / MM))
            dpi = max(fit_dpi, target)
            out_w, out_h = w / dpi * MM, h / dpi * MM
            out = os.path.join(out_dir, name + ('.jpg' if jpg else '.tif'))
            extra = {'icc_profile': icc} if icc else {}
            if jpg:
                im.save(out, 'JPEG', quality=95, subsampling=0, dpi=(dpi, dpi), **extra)
            else:
                im.save(out, 'TIFF', compression='tiff_lzw', dpi=(dpi, dpi), **extra)
            if im.mode == 'CMYK':
                coperture.append((name, _tac(im)))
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
        if web:
            R = ['PREPARA IMMAGINI – rapporto (per il web)', 'Da: %s' % label,
                 'Scelte: sRGB, lato lungo al massimo %d px (mai ingrandite), %s; %s.' % (
                     lato, 'WebP' if webp else 'JPG', 'livelli automatici leggeri' if livelli else 'nessun ritocco'), '']
        else:
            R = ['PREPARA IMMAGINI – rapporto', 'Da: %s' % label,
                 'Gabbia del testo: %d×%d mm, stampa a %d dpi (minimo accettabile %d).' % (gw, gh, target, minimum),
                 'Scelte: %s; %s; %s; %s.' % (nome_dest, 'JPG qualità massima' if jpg else 'TIFF senza perdita',
                                             'piccole portate a 300 dpi' if upscale else 'nessun ingrandimento',
                                             'livelli automatici leggeri' if livelli else 'nessun ritocco'), '']
        avanzamento.passo(len(files), len(files), 'Scrittura del rapporto')
        brief = '%d immagini preparate' % len(rows)
        if not web:
            brief += ('; %d troppo piccol%s' % (len(small), 'a' if len(small) == 1 else 'e')) if small else ', nessuna troppo piccola'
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
        R += ['', '== COLORE']
        if senza_profilo:
            R.append('   Senza profilo colore, trattate come sRGB: %s.' % ', '.join(senza_profilo))
        if web:
            R.append('   Convertite in sRGB con il profilo dentro: i colori si vedono uguali su ogni schermo.')
        elif colore == 'grigio':
            R.append('   Convertite in grigi con il profilo ISO Coated v2 Grey, che tiene conto dell’allargamento del punto:')
            R.append('   in stampa i grigi escono come li vedi sullo schermo, non slavati come con una conversione semplice.')
        elif colore == 'colori':
            R.append('   Lasciate in RGB con il loro profilo: le converte in CMYK lo stampatore o il programma')
            R.append('   d’impaginazione quando esporta il PDF di stampa (PDF/X).')
        else:
            R.append('   Convertite con %s, compensazione del punto nero, intento percettivo.' % nome_dest)
            for name, tac in coperture:
                R.append('   %-8s copertura d’inchiostro massima %d%%%s' % (
                    name, tac, '  – sopra il 300%: chiedi allo stampatore' if tac > 305 else ''))
            R.append('   Chiedi sempre allo stampatore quale profilo usa: se è un altro, converti da RGB con quello.')
        if nomi and (sources or didascalie):
            R += ['', '== ELENCO NELL’ORDINE DEL TESTO (le didascalie sono quelle trovate sotto le immagini)']
            for name in nomi:
                R.append('   %-8s %s' % (name, didascalie.get(name, '—')))
            with open(os.path.join(out_dir, 'didascalie.txt'), 'w', encoding='utf-8') as fh:
                fh.write('\n'.join('%s\t%s' % (n, didascalie.get(n, '')) for n in nomi) + '\n')
            R.append('   Lo stesso elenco è in didascalie.txt (nome, tabulazione, didascalia), da incollare.')
        if web:
            R += ['', 'Pronte per il sito, l’ebook o i social. Per la stampa rifalle con «Per: la stampa del libro».']
        else:
            R += ['', 'Le immagini sono senza trasparenza. Nel programma d’impaginazione entrano già nella gabbia:',
                  'se le ingrandisci oltre quella misura scendono sotto i %d dpi.' % target]
        R += ['', 'Prepara immagini %s' % VERSIONE]
        open(os.path.join(out_dir, 'immagini_rapporto.txt'), 'w', encoding='utf-8').write('\n'.join(R) + '\n')
        return out_dir
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _tac(im):
    """Copertura d'inchiostro massima (somma dei quattro canali, ignorando lo 0,1% dei pixel più carichi)."""
    import numpy as np
    a = np.asarray(im, dtype=np.uint16).sum(axis=2) / 2.55
    return round(float(np.percentile(a, 99.9)))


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
