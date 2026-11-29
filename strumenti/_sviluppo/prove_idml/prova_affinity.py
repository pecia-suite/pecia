"""File IDML di prova per Affinity: verso della rotazione, stili «basati su», pesi dei caratteri.
Uso: python3 prova_affinity.py USCITA.idml"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import idml

d = idml.Doc(210, 150, 0, 'Prova rotazione e stili')
Lg, Lt = d.layer('Riquadri grigi'), d.layer('Testi')
d.color('Testo', cmyk=(0, 0, 0, 100))
d.color('Grigio', cmyk=(0, 0, 0, 15))
d.color('Rosso', cmyk=(0, 90, 85, 10))
d.pstyle('Base prova', font='EB Garamond', style='Regular', size=11, leading=13.5, align='LeftAlign',
         color='Testo', tracking=0, caps=False, hyphenate=False, language='it', kerning='optical', ligatures=True)
d.pstyle('Figlio 24', based='Base prova', size=24, leading=26)
d.pstyle('Nipote corsivo', based='Figlio 24', style='Italic')
d.pstyle('Verticale', based='Base prova', size=14, leading=16, align='CenterAlign')
for n, fam, st in (('Helvetica Neue Light', 'Helvetica Neue', 'Light'),
                   ('Helvetica Neue UltraLight', 'Helvetica Neue', 'UltraLight'),
                   ('Avenir Next Demi Bold', 'Avenir Next', 'Demi Bold'),
                   ('Avenir Next Ultra Light Italic', 'Avenir Next', 'Ultra Light Italic'),
                   ('Baskerville SemiBold Italic', 'Baskerville', 'SemiBold Italic'),
                   ('EB Garamond Medium', 'EB Garamond', 'Medium'),
                   ('EB Garamond ExtraBold', 'EB Garamond', 'ExtraBold')):
    d.pstyle('Peso – ' + n, based='Base prova', font=fam, style=st, size=13, leading=15)
d.cstyle('Maiuscoletto prova', caps='small', tracking=60)
d.cstyle('Maiuscoletto rosso', based='Maiuscoletto prova', color='Rosso')

d.text(Lt, 10, 8, 190, 10, [('Figlio 24', 'Prova per Crea copertina')], name='Titolo')
# due testi verticali con le due matrici: il riquadro grigio è dove dovrebbe stare la cornice
for i, (lab, m) in enumerate((('A', idml.ROT_GIU), ('B', idml.ROT_SU))):
    x = 18 + i * 26
    d.rect(Lg, x, 32, 12, 100, fill='Color/Grigio', name='Posto della cornice %s' % lab)
    d.text(Lt, x - 4, 24, 20, 7, [('Verticale', lab)], name='Etichetta %s' % lab)
    d.text(Lt, x, 32, 12, 100, [('Verticale', '%s: INIZIO del testo → fine' % lab)], name='Verticale %s' % lab,
           matrix=m, valign='CenterAlign')
paras = [('Base prova', 'Base prova: EB Garamond Regular 11 pt, italiano, crenatura ottica.'),
         ('Figlio 24', 'Figlio 24 (basato su Base)'),
         ('Nipote corsivo', 'Nipote corsivo (basato su Figlio)'),
         ('Base prova', [(None, 'Stile di carattere: '), ('Maiuscoletto prova', 'Maiuscoletto'), (None, ' e '),
                         ('Maiuscoletto rosso', 'Maiuscoletto rosso')])]
paras += [(n, n.replace('Peso – ', '') + ' – Aa Gg 123') for n in d.pstyles if n.startswith('Peso – ')]
d.text(Lt, 80, 26, 122, 115, paras, name='Stili')
d.save(sys.argv[1])
print(sys.argv[1])
