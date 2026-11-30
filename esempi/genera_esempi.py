#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["python-docx", "reportlab", "pillow", "lxml", "pypdf"]
# ///
"""
Genera i file d'esempio di Pecia, tutti INVENTATI (testi, nomi, luoghi, editore, ISBN):

  manoscritto_esempio.docx   un manoscritto «come arriva dall'autore», con i difetti tipici che Pulisci
                             deve sistemare o segnalare (virgolette dritte, doppi spazi, «perchè», refusi,
                             grafie diverse dello stesso nome, trattini al posto delle lineette, note,
                             un'immagine buona e una troppo piccola, righe vuote, tabulazioni…)
  copertina_esempio.pdf      copertina intera di una brossura 14×21 cm, 160 pagine, dorso 8 mm,
                             abbondanza 3 mm: 294 × 216 mm
  libro_esempio.pdf          l'interno impaginato dello stesso libro, 14×21 cm, 16 pagine, con frontespizio,
                             colophon (ISBN), numeri di pagina e note: il «PDF finale» per Controlla PDF,
                             Indice dei nomi, Crea ebook e Mockup. Testo corretto, con qualche difetto voluto
                             (una riga isolata in cima a una pagina, un'immagine RGB a bassa risoluzione)

Uso:  uv run esempi/genera_esempi.py            (riscrive tutti i file nella cartella esempi)
      uv run esempi/genera_esempi.py libro      (solo libro_esempio.pdf)
"""
import os, io, zipfile, math, random

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFilter
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor

QUI = os.path.dirname(os.path.abspath(__file__))

TITOLO = 'Il custode delle maree'
SOTTOTITOLO = 'Racconti di un faro che non c’è'
AUTRICE = 'Livia Arcangeli'
EDITORE = 'Edizioni dell’Esempio'
ISBN = '978-88-99999-01-'   # inventato; la cifra di controllo si calcola sotto


def isbn13(base):
    cifre = [int(c) for c in base if c.isdigit()]
    s = sum(c * (1 if i % 2 == 0 else 3) for i, c in enumerate(cifre))
    return base + str((10 - s % 10) % 10)


# ============================================================ immagini inventate

def immagine_faro(larghezza, altezza):
    """un faro stilizzato al tramonto: solo forme geometriche, nessuna foto"""
    img = Image.new('RGB', (larghezza, altezza))
    d = ImageDraw.Draw(img)
    for y in range(altezza):                       # cielo sfumato
        t = y / altezza
        d.line([(0, y), (larghezza, y)], fill=(int(235 - 90 * t), int(196 - 110 * t), int(150 - 40 * t)))
    mare = int(altezza * 0.68)
    d.rectangle([0, mare, larghezza, altezza], fill=(38, 62, 84))
    rnd = random.Random(7)
    for _ in range(60):                             # riflessi sull'acqua
        x, y = rnd.randrange(larghezza), rnd.randrange(mare + 5, altezza)
        d.line([(x, y), (x + rnd.randrange(20, 80) * larghezza // 1200, y)], fill=(190, 150, 110), width=2)
    s = larghezza / 1200
    d.polygon([(700 * s, mare), (1000 * s, mare), (930 * s, mare - 60 * s), (760 * s, mare - 70 * s)],
              fill=(52, 44, 40))                    # scoglio
    d.polygon([(820 * s, mare - 60 * s), (880 * s, mare - 60 * s), (868 * s, mare - 330 * s), (832 * s, mare - 330 * s)],
              fill=(240, 232, 214))                 # torre
    for k in range(3):
        y0 = mare - (110 + 75 * k) * s
        d.polygon([(825 * s, y0), (875 * s, y0), (873 * s, y0 - 25 * s), (827 * s, y0 - 25 * s)], fill=(160, 50, 45))
    d.rectangle([826 * s, mare - 375 * s, 874 * s, mare - 330 * s], fill=(255, 236, 160))
    d.polygon([(820 * s, mare - 375 * s), (880 * s, mare - 375 * s), (850 * s, mare - 405 * s)], fill=(52, 44, 40))
    return img.filter(ImageFilter.SMOOTH)


def png(img, dpi):
    b = io.BytesIO()
    img.save(b, 'PNG', dpi=(dpi, dpi))
    b.seek(0)
    return b


# ============================================================ manoscritto

# Il testo è scritto apposta «sporco»: ogni difetto è voluto ed è un caso di prova per Pulisci.
# [N1] [N2]… = punto in cui va il richiamo della nota corrispondente in NOTE.
NOTE = {
    'N1': 'Il faro di Punta Sbarra non è mai esistito: lo si vede solo nelle mappe disegnate a mano dai pescatori.',
    'N2': 'Così lo chiamavano tutti, anche se all’anagrafe era Giovanni Battista Rebora.',
    'N3': 'Si veda A. Merlo, "Fanali e fari della costa immaginaria", Porto Fiorito, Tipografia del Molo, 1931, p. 42.',
}

PREFAZIONE = [
    'Questi racconti sono nati in una estate senza vento, quando il mare stava fermo come un foglio e '
    'a Porto Fiorito non c\'era niente da fare se non ascoltare i vecchi.  Li ho trascritti come li ho sentiti, '
    'cambiando solo i nomi di chi me li ha chiesto.',
    'Il faro di cui si parla[N1] non compare su nessuna carta nautica ufficiale. Eppure, chi è nato qui, '
    'giura di averlo visto acceso almeno una volta...',
]

CAPITOLI = [
    ('Capitolo 1', 'La lanterna spenta', [
        '\tGiobatta[N2] saliva i centoventi gradini del faro ogni sera alle sei, d\'inverno e d\'estate.  Diceva '
        'che la scala aveva un gradino in più di notte, e che bisognava contarli bene perchè il mare se ne '
        'accorgeva.',
        'La nipote, Nina, lo aspettava in fondo con la lanterna a petrolio. - Nonno, oggi la contiamo insieme? '
        '- chiedeva ogni volta, e lui rispondeva sempre nello stesso modo: "Oggi no, oggi la conta il vento."',
        'Dalla cima si vedeva tutta la baia: le barche tirate in secco, le reti stese ad asciugare sulla terrra '
        'battuta, la chiesa con il campanile un pò storto. Gio Batta guardava lontano, verso il punto in cui '
        'il cielo e l\'acqua diventano dello stesso colore, e restava zitto per un tempo che a Nina sembrava '
        'lunghissimo.',
        'Quella sera, però, la lanterna non si accese.',
        '',
        '',
        '"Non è il meccanismo", disse il maestro Anselmo, che sapeva di tutto un pò e di meccanica '
        'più di tutti. "E\' il faro che ha deciso di riposarsi." I bamini del paese risero, ma i pescatori '
        'no: tirarono le barche ancora più in alto sulla spiaggia, e quella notte nessuno uscì inun mare '
        'così scuro.',
        '[IMMAGINE grande]',
        'Il faro di Punta Sbarra al tramonto, in un disegno conservato nella scuola del paese.',
        'Il giorno dopo Giobatta salì lo stesso, alle sei in punto. Contò i gradini ad alta voce, uno per uno, '
        'e quando arrivò in cima ne aveva contati centoventuno.',
    ]),
    ('Capitolo 2', 'Il quaderno delle maree', [
        'Nel cassetto della scrivania del guardiano c\'era un quaderno con la copertina di tela blu. Ogni '
        'pagina portava una data, l\'ora dell\'alta marea e una frase sola, scritta con una calligrafia minuta '
        'e ordinata.',
        'Alcune frasi Nina le imparò a memoria:',
        '«Il mare non ha fretta, ma arriva sempre.  Chi lo aspetta in piedi si stanca; chi lo aspetta seduto '
        'si addormenta; chi lo aspetta lavorando, quando arriva, è pronto.»',
        'Altre non le capì mai, come quella del 3 marzo, che diceva soltanto: "Oggi la luna ha sbagliato strada '
        '- ma è tornata indietro da sola".',
        'Il maestro Anselmo, che aveva studiato a Torino e citava gli inglesi quando voleva sembrare serio, '
        'disse che era poesia. Poi aggiunse, in inglese: "Time and tide wait for no man". E siccome nessuno '
        'capì, lo ripetè in italiano, ma più piano[N3].',
        '[IMMAGINE piccola]',
        'La pagina del 3 marzo, in una fotografia sgranata.',
    ]),
    ('Capitolo 3', 'Centoventuno', [
        'Da quel giorno il faro rimase spento, ma Giobatta continuò a salire. Diceva che un faro spento è '
        'come una persona che dorme: bisogna farle compagnia, altrimenti si sveglia sola e si spaventa.',
        'Nina crebbe, partì per la città, tornò. Ogni volta che tornava saliva con il nonno e contava i '
        'gradini: a volte erano centoventi, a volte centoventuno, e una volta, la notte in cui lui non c\'era '
        'più, furono centoventidue.',
        'Quella notte, dicono a Porto Fiorito, la lanterna si accese da sola per un minuto. Il tempo di un '
        'saluto.',
        'Apparso su «Il Corriere del Molo» del 3 marzo 1998',
    ]),
]

RINGRAZIAMENTI = [
    'Grazie a chi mi ha raccontato queste storie senza chiedermi di crederci, e a chi le leggerà allo '
    'stesso modo.',
]

BIBLIOGRAFIA = [
    'Merlo, A., Fanali e fari della costa immaginaria, Porto Fiorito, Tipografia del Molo, 1931.',
    'Rebora, G. B., Il quaderno delle maree, manoscritto, s.d.',
]


def richiamo_nota(par, numero):
    """inserisce un richiamo di nota vero (w:footnoteReference) nel paragrafo"""
    run = par.add_run()
    rpr = OxmlElement('w:rPr')
    va = OxmlElement('w:vertAlign')
    va.set(qn('w:val'), 'superscript')
    rpr.append(va)
    run._r.append(rpr)
    ref = OxmlElement('w:footnoteReference')
    ref.set(qn('w:id'), str(numero))
    run._r.append(ref)


def paragrafo_con_note(doc, testo, ids, **fmt):
    """scrive il testo spezzandolo sui segnaposto [N1]… e mette al loro posto i richiami di nota"""
    p = doc.add_paragraph()
    resto = testo
    while True:
        pos = [(resto.find('[%s]' % k), k) for k in NOTE if resto.find('[%s]' % k) >= 0]
        if not pos:
            break
        i, k = min(pos)
        if i:
            r = p.add_run(resto[:i]); _fmt(r, **fmt)
        richiamo_nota(p, ids[k])
        resto = resto[i + len(k) + 2:]
    if resto:
        r = p.add_run(resto); _fmt(r, **fmt)
    return p


def _fmt(run, corsivo=False, grassetto=False, corpo=None, font=None):
    run.italic = corsivo or None
    run.bold = grassetto or None
    if corpo:
        run.font.size = Pt(corpo)
    if font:
        run.font.name = font


def titolo_diretto(doc, testo, corpo=16, prima=False):
    """titolo fatto «a mano» come fanno gli autori: grassetto e corpo grande, nessuno stile Titolo"""
    p = doc.add_paragraph()
    r = p.add_run(testo); _fmt(r, grassetto=True, corpo=corpo)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if not prima:
        p.paragraph_format.page_break_before = True
    return p


def manoscritto(percorso):
    doc = Document()
    st = doc.styles['Normal']
    st.font.name = 'Times New Roman'
    st.font.size = Pt(12)
    st.paragraph_format.line_spacing = 1.5
    sez = doc.sections[0]
    sez.page_width, sez.page_height = Cm(21), Cm(29.7)
    for lato in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'):
        setattr(sez, lato, Cm(2.5))
    doc.core_properties.author = AUTRICE
    doc.core_properties.title = TITOLO
    doc.core_properties.comments = 'File d’esempio di Pecia: testo, nomi e luoghi inventati.'

    ids = {k: i + 1 for i, k in enumerate(NOTE)}   # w:id 1, 2, 3 (0 e -1 sono i separatori)

    # frontespizio senza salto pagina (caso di prova), poi dedica ed esergo
    for testo, corpo, cors in ((AUTRICE, 14, False), (TITOLO, 24, False), (SOTTOTITOLO, 14, True)):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(testo); _fmt(r, corsivo=cors, corpo=corpo, grassetto=(corpo == 24))
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.page_break_before = True
    r = p.add_run('A chi conta i gradini anche quando nessuno guarda'); _fmt(r, corsivo=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run('Il mare non ha paese nemmeno lui.'); _fmt(r, corsivo=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run('(proverbio inventato)'); _fmt(r, corpo=10)

    titolo_diretto(doc, 'Prefazione', 14)
    for t in PREFAZIONE:
        paragrafo_con_note(doc, t, ids)

    for num, nome, pars in CAPITOLI:
        titolo_diretto(doc, num, 16)
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(nome); _fmt(r, corsivo=True, corpo=14)
        dopo_immagine = False
        for t in pars:
            if t.startswith('[IMMAGINE'):
                grande = 'grande' in t
                img = immagine_faro(1800, 1200) if grande else immagine_faro(1200, 800).resize((240, 160))
                doc.add_picture(png(img, 300 if grande else 72), width=Cm(12 if grande else 8))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                dopo_immagine = True
                continue
            if dopo_immagine:          # didascalia: subito dopo l'immagine, in tondo e stesso corpo (caso di prova)
                p = doc.add_paragraph(t); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                dopo_immagine = False
                continue
            if t.startswith('«'):      # citazione rientrata
                p = paragrafo_con_note(doc, t, ids, corpo=11)
                p.paragraph_format.left_indent = Cm(1.5)
                p.paragraph_format.right_indent = Cm(1.5)
                continue
            if t.startswith('Apparso su'):   # riga di fonte in calce
                p = paragrafo_con_note(doc, t, ids, corsivo=True, corpo=10)
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                continue
            paragrafo_con_note(doc, t, ids)

    titolo_diretto(doc, 'Ringraziamenti', 14)
    for t in RINGRAZIAMENTI:
        doc.add_paragraph(t)
    titolo_diretto(doc, 'Bibliografia', 14)
    for t in BIBLIOGRAFIA:
        p = doc.add_paragraph()
        autore, resto = t.split(', ', 1)
        iniz, resto = resto.split(', ', 1)
        opera, resto = resto.split(', ', 1)
        p.add_run('%s, %s, ' % (autore, iniz))
        r = p.add_run(opera); r.italic = True
        p.add_run(', ' + resto)

    doc.save(percorso)
    aggiungi_note(percorso, ids)


FOOTNOTES_XML = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:footnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:r><w:separator/></w:r></w:p></w:footnote>
<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>
%s
</w:footnotes>'''
NOTA_XML = ('<w:footnote w:id="%d"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
            '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteRef/></w:r>'
            '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:t xml:space="preserve"> %s</w:t></w:r></w:p></w:footnote>')


def aggiungi_note(percorso, ids):
    """python-docx non scrive le note a piè di pagina: aggiungo footnotes.xml, la relazione e il tipo"""
    from xml.sax.saxutils import escape
    with zipfile.ZipFile(percorso) as z:
        parti = {n: z.read(n) for n in z.namelist()}
    note = '\n'.join(NOTA_XML % (ids[k], escape(t)) for k, t in NOTE.items())
    parti['word/footnotes.xml'] = (FOOTNOTES_XML % note).encode('utf-8')
    rels = parti['word/_rels/document.xml.rels'].decode('utf-8')
    rels = rels.replace('</Relationships>',
                        '<Relationship Id="rIdNote1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                        'relationships/footnotes" Target="footnotes.xml"/></Relationships>')
    parti['word/_rels/document.xml.rels'] = rels.encode('utf-8')
    ct = parti['[Content_Types].xml'].decode('utf-8')
    ct = ct.replace('</Types>', '<Override PartName="/word/footnotes.xml" ContentType="application/'
                    'vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/></Types>')
    parti['[Content_Types].xml'] = ct.encode('utf-8')
    tmp = percorso + '.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in ['[Content_Types].xml'] + [n for n in parti if n != '[Content_Types].xml']:
            z.writestr(n, parti[n])
    os.replace(tmp, percorso)


# ============================================================ copertina

def copertina(percorso):
    """brossura 14×21 cm, 160 pagine su carta da 0,1 mm → dorso 8 mm, abbondanza 3 mm"""
    W, H, D, A = 140 * mm, 210 * mm, 8 * mm, 3 * mm
    TW, TH = 2 * W + D + 2 * A, H + 2 * A
    c = canvas.Canvas(percorso, pagesize=(TW, TH))
    c.setTitle('%s – copertina (esempio)' % TITOLO)
    c.setAuthor(AUTRICE)
    c.setSubject('Copertina d’esempio di Pecia: tutto inventato')
    c.setCreator('Pecia · esempi/genera_esempi.py')
    # caselle di rifilo e abbondanza (servono a Controlla PDF, Gabarit e Copertina 3D)
    c.setBleedBox((0, 0, TW, TH))
    c.setTrimBox((A, A, TW - A, TH - A))

    antracite, pergamena, blu = HexColor('#1F3346'), HexColor('#EFE6D2'), HexColor('#405AFF')
    rosso = HexColor('#A8322D')
    c.setFillColor(antracite); c.rect(0, 0, TW, TH, stroke=0, fill=1)

    xq, xd, xf = A, A + W, A + W + D          # quarta, dorso, fronte (dal bordo di rifilo)
    # ---- fronte: mare, faro, titolo
    mare = A + 62 * mm
    c.setFillColor(HexColor('#2C4A63')); c.rect(xf, 0, W + A, mare, stroke=0, fill=1)
    c.setStrokeColor(HexColor('#8DA4B8')); c.setLineWidth(0.6)
    for k in range(7):                       # onde: si fermano sopra il nome dell'editore
        y = mare - 6 * mm - k * 5.5 * mm
        x0 = xf + 12 * mm + (k % 3) * 9 * mm
        c.line(x0, y, x0 + 30 * mm, y)
        c.line(x0 + 55 * mm, y - 2 * mm, x0 + 80 * mm, y - 2 * mm)
    cx = xf + 92 * mm
    c.setFillColor(HexColor('#3A322E'))
    p = c.beginPath(); p.moveTo(cx - 25 * mm, mare); p.lineTo(cx + 26 * mm, mare)
    p.lineTo(cx + 16 * mm, mare + 7 * mm); p.lineTo(cx - 15 * mm, mare + 8 * mm); p.close()
    c.drawPath(p, stroke=0, fill=1)
    c.setFillColor(pergamena)
    p = c.beginPath(); p.moveTo(cx - 6 * mm, mare + 7 * mm); p.lineTo(cx + 6 * mm, mare + 7 * mm)
    p.lineTo(cx + 4 * mm, mare + 52 * mm); p.lineTo(cx - 4 * mm, mare + 52 * mm); p.close()
    c.drawPath(p, stroke=0, fill=1)
    c.setFillColor(rosso)
    for k in range(3):
        y0 = mare + 15 * mm + k * 11 * mm
        c.rect(cx - 5.4 * mm + k * 0.35 * mm, y0, 10.8 * mm - k * 0.7 * mm, 4 * mm, stroke=0, fill=1)
    c.setFillColor(HexColor('#FFE7A0')); c.rect(cx - 4 * mm, mare + 52 * mm, 8 * mm, 6 * mm, stroke=0, fill=1)
    c.setFillColor(HexColor('#3A322E'))
    p = c.beginPath(); p.moveTo(cx - 5 * mm, mare + 58 * mm); p.lineTo(cx + 5 * mm, mare + 58 * mm)
    p.lineTo(cx, mare + 63 * mm); p.close(); c.drawPath(p, stroke=0, fill=1)
    c.setFillColor(HexColor('#FFE7A0'), alpha=0.18)           # fascio di luce
    p = c.beginPath(); p.moveTo(cx, mare + 55 * mm); p.lineTo(xf - A, mare + 75 * mm)
    p.lineTo(xf - A, mare + 40 * mm); p.close(); c.drawPath(p, stroke=0, fill=1)
    c.setFillAlpha(1)
    # testi del fronte
    c.setFillColor(pergamena)
    c.setFont('Times-Roman', 13)
    c.drawCentredString(xf + W / 2, A + H - 28 * mm, AUTRICE.upper(), charSpace=2.5)
    c.setFont('Times-Bold', 34)
    c.drawCentredString(xf + W / 2, A + H - 52 * mm, 'Il custode')
    c.drawCentredString(xf + W / 2, A + H - 65 * mm, 'delle maree')
    c.setFont('Times-Italic', 13)
    c.drawCentredString(xf + W / 2, A + H - 77 * mm, SOTTOTITOLO)
    c.setFont('Helvetica', 8.5)
    c.drawCentredString(xf + W / 2, A + 12 * mm, EDITORE.upper())

    # ---- dorso
    c.setFillColor(HexColor('#18293A')); c.rect(xd, 0, D, TH, stroke=0, fill=1)
    c.saveState()
    c.translate(xd + D / 2, A + H / 2); c.rotate(-90)        # dall'alto verso il basso
    c.setFillColor(pergamena)
    c.setFont('Times-Bold', 11); c.drawCentredString(-12 * mm, -1.4 * mm, TITOLO)
    c.setFont('Times-Roman', 9); c.drawCentredString(48 * mm, -1.2 * mm, AUTRICE)
    c.restoreState()
    c.setFillColor(blu); c.circle(xd + D / 2, A + 10 * mm, 2.2 * mm, stroke=0, fill=1)

    # ---- quarta: testo, autrice, prezzo, spazio del codice a barre
    c.setFillColor(pergamena)
    c.setFont('Times-Italic', 12)
    righe = ['A Porto Fiorito il faro di Punta Sbarra non compare',
             'su nessuna carta nautica. Eppure ogni sera, alle sei,',
             'Giobatta sale i suoi centoventi gradini. Finché una',
             'notte la lanterna non si accende più, e la nipote Nina',
             'scopre che i gradini, a volte, sono centoventuno.']
    y = A + H - 35 * mm
    for r in righe:
        c.drawString(xq + 16 * mm, y, r); y -= 6.2 * mm
    c.setFont('Times-Roman', 9.5)
    y -= 6 * mm
    for r in ['Livia Arcangeli è un personaggio inventato: esiste solo',
              'per mettere alla prova gli strumenti di Pecia.']:
        c.drawString(xq + 16 * mm, y, r); y -= 4.6 * mm
    c.setFillColor(HexColor('#FFFFFF'))
    c.rect(xq + W - 16 * mm - 45 * mm, A + 12 * mm, 45 * mm, 26 * mm, stroke=0, fill=1)
    c.setFillColor(HexColor('#000000')); c.setFont('Helvetica', 7)
    c.drawCentredString(xq + W - 16 * mm - 22.5 * mm, A + 26 * mm, 'spazio per il codice a barre')
    c.drawCentredString(xq + W - 16 * mm - 22.5 * mm, A + 20 * mm, 'ISBN ' + isbn13(ISBN))
    c.setFillColor(pergamena); c.setFont('Helvetica', 9)
    c.drawString(xq + 16 * mm, A + 14 * mm, '€ 14,00')
    c.showPage()
    c.save()


# ============================================================ libro impaginato

def _pulito(t):
    """il testo come esce da Pulisci e dalla correzione di bozze: virgolette, lineette, spazi, refusi"""
    import re
    t = re.sub(r'\[N\d\]', '', t).replace('\t', '')
    for a, b in (('perchè', 'perché'), ('un pò', 'un po’'), ('terrra', 'terra'), ('bamini', 'bambini'),
                 ('inun', 'in un'), ('E\' ', 'È '), ('ripetè', 'ripeté'), ('Gio Batta', 'Giobatta'),
                 ('una estate', 'un’estate'), ('...', '…')):
        t = t.replace(a, b)
    t = re.sub(r' {2,}', ' ', t)
    t = re.sub(r'(^| )- ', r'\1– ', t).replace(' -', ' –')
    t = re.sub(r'"([^"]*)"', r'«\1»', t)
    return t.replace("'", '’')


def libro(percorso):
    from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, PageBreak, Image as RLImage
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
    W, H = 140 * mm, 210 * mm
    corpo = ParagraphStyle('corpo', fontName='Times-Roman', fontSize=11, leading=14.5, alignment=TA_JUSTIFY,
                           firstLineIndent=4 * mm)
    primo = ParagraphStyle('primo', parent=corpo, firstLineIndent=0)
    cit = ParagraphStyle('cit', parent=primo, fontSize=10, leading=13, leftIndent=8 * mm, rightIndent=8 * mm,
                         spaceBefore=5, spaceAfter=5)
    tit = ParagraphStyle('tit', fontName='Times-Roman', fontSize=16, leading=20, alignment=TA_CENTER,
                         spaceBefore=40 * mm, spaceAfter=3 * mm)
    sott = ParagraphStyle('sott', fontName='Times-Italic', fontSize=12, leading=15, alignment=TA_CENTER,
                          spaceAfter=12 * mm)
    centro = ParagraphStyle('centro', fontName='Times-Roman', fontSize=11, leading=14, alignment=TA_CENTER)
    destra = ParagraphStyle('destra', fontName='Times-Italic', fontSize=10, leading=13, alignment=TA_RIGHT)
    did = ParagraphStyle('did', fontName='Times-Italic', fontSize=9, leading=11, alignment=TA_CENTER, spaceAfter=8)
    nota = ParagraphStyle('nota', fontName='Times-Roman', fontSize=8.5, leading=10.5)
    piccolo = ParagraphStyle('piccolo', fontName='Times-Roman', fontSize=8.5, leading=11)

    def numero(c, d):
        n = d.page
        if n > 4:          # niente numero su frontespizio, colophon, dedica e pagina bianca
            c.setFont('Times-Roman', 9)
            c.drawCentredString(W / 2, 12 * mm, str(n))
    margini = dict(leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc = BaseDocTemplate(percorso, pagesize=(W, H), title=TITOLO, author=AUTRICE,
                          subject='Libro d’esempio di Pecia: tutto inventato', creator='Pecia · esempi/genera_esempi.py')
    doc.addPageTemplates([PageTemplate('pag', [Frame(18 * mm, 22 * mm, W - 36 * mm, H - 40 * mm, **margini)],
                                       onPage=numero)])
    S = []
    # 1 frontespizio · 2 colophon · 3 dedica · 4 bianca
    S += [Spacer(1, 30 * mm), Paragraph(AUTRICE.upper(), centro), Spacer(1, 10 * mm),
          Paragraph('<font size=22>%s</font>' % TITOLO, ParagraphStyle('t', parent=centro, leading=26)),
          Spacer(1, 4 * mm), Paragraph('<i>%s</i>' % SOTTOTITOLO, centro), Spacer(1, 70 * mm),
          Paragraph(EDITORE, centro), PageBreak()]
    S += [Spacer(1, 120 * mm)] + [Paragraph(t, piccolo) for t in (
          '© 2026 %s · %s' % (AUTRICE, EDITORE), 'Prima edizione: novembre 2026', 'ISBN ' + isbn13(ISBN),
          'Tutti i nomi, i luoghi e i fatti di questo libro sono inventati.',
          'Questo libro esiste solo per mettere alla prova gli strumenti di Pecia.')] + [PageBreak()]
    S += [Spacer(1, 50 * mm), Paragraph('<i>A chi conta i gradini anche quando nessuno guarda</i>', destra),
          Spacer(1, 6 * mm), Paragraph('<i>Il mare non ha paese nemmeno lui.</i>', destra),
          Paragraph('(proverbio inventato)', ParagraphStyle('p', parent=destra, fontName='Times-Roman', fontSize=8.5)),
          PageBreak(), Spacer(1, 1), PageBreak()]
    S += [Paragraph('Prefazione', tit), Spacer(1, 6 * mm)]
    for i, t in enumerate(PREFAZIONE):
        S.append(Paragraph(_pulito(t) + ('<super>1</super>' if '[N1]' in t else ''), primo if i == 0 else corpo))
    S += [Spacer(1, 8 * mm), Paragraph('<super>1</super> ' + _pulito(NOTE['N1']), nota), PageBreak()]
    n_nota = 1
    for num, nome, pars in CAPITOLI:
        S += [Paragraph(num, tit), Paragraph(nome, sott)]
        note_cap, primo_par, dopo_img = [], True, False
        for t in pars:
            if not t:
                continue
            if t.startswith('[IMMAGINE'):
                grande = 'grande' in t
                img = immagine_faro(1500, 1000) if grande else immagine_faro(600, 400).resize((150, 100))
                S.append(RLImage(png(img, 300 if grande else 72), width=(90 if grande else 60) * mm,
                                 height=(60 if grande else 40) * mm))
                dopo_img = True
                continue
            if dopo_img:
                S.append(Paragraph(_pulito(t), did))
                dopo_img = False
                continue
            testo = _pulito(t)
            for k in ('N2', 'N3'):
                if '[%s]' % k in t:
                    n_nota += 1
                    testo += '<super>%d</super>' % n_nota
                    note_cap.append((n_nota, _pulito(NOTE[k])))
            if t.startswith('«'):
                S.append(Paragraph(testo, cit))
            elif t.startswith('Apparso su'):
                S.append(Paragraph('<i>%s</i>' % testo, destra))
            else:
                S.append(Paragraph(testo, primo if primo_par else corpo))
            primo_par = False
        # il capitolo continua con qualche paragrafo in più, per riempire le pagine come un libro vero
        for k in range(5):
            S.append(Paragraph(_pulito(pars[0 if k % 2 == 0 else 2] if pars[2] else pars[0]), corpo))
        if note_cap:
            S.append(Spacer(1, 6 * mm))
            S += [Paragraph('<super>%d</super> %s' % (n, t), nota) for n, t in note_cap]
        S.append(PageBreak())
    S += [Paragraph('Ringraziamenti', tit), Spacer(1, 6 * mm)] + [Paragraph(_pulito(t), primo) for t in RINGRAZIAMENTI]
    S += [Spacer(1, 14 * mm), Paragraph('Bibliografia', ParagraphStyle('b', parent=centro, fontSize=12)), Spacer(1, 4 * mm)]
    for t in BIBLIOGRAFIA:
        a, i, o, r = t.split(', ', 3)
        S.append(Paragraph('%s, %s, <i>%s</i>, %s' % (a, i, o, r), ParagraphStyle('bib', parent=primo, fontSize=10,
                                                                                  leading=13, spaceAfter=3)))
    S += [PageBreak(), Spacer(1, 140 * mm), Paragraph('Finito di stampare nel mese di novembre 2026', centro),
          Paragraph('(da nessuna tipografia: è un libro d’esempio)', ParagraphStyle('f', parent=centro, fontSize=8.5))]
    doc.build(S)
    # pagine in multiplo di 4 (segnature): si aggiungono pagine bianche in fondo, come in tipografia
    from pypdf import PdfReader, PdfWriter
    r = PdfReader(percorso)
    w = PdfWriter(clone_from=r)
    while len(w.pages) % 4:
        w.add_blank_page(W, H)
    w.write(percorso)


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['libro']:
        b = os.path.join(QUI, 'libro_esempio.pdf')
        libro(b)
        print(b)
        sys.exit(0)
    m = os.path.join(QUI, 'manoscritto_esempio.docx')
    p = os.path.join(QUI, 'copertina_esempio.pdf')
    b = os.path.join(QUI, 'libro_esempio.pdf')
    manoscritto(m)
    copertina(p)
    libro(b)
    print(m)
    print(p)
    print(b)
