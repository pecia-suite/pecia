#!/usr/bin/env python3
"""Tabelle di conversione del colore per il selettore di Pecia (tappa 0.2, passo 8).

Uso:  colore_lut.py PROFILO        PROFILO: patinata | usomano
Stampa un JSON con due tabelle calcolate da LittleCMS sul profilo ICC scelto (strumenti/colore):
  rgb_cmyk  griglia N×N×N di sRGB → CMYK (0..100), colorimetrico relativo con compensazione del punto nero
  cmyk_rgb  griglia M×M×M×M di CMYK → sRGB (0..255), lo stesso intento
L'interfaccia le interpola mentre si trascinano gli slider: nessuna chiamata a Python a ogni movimento.
Non scrive nessun file.
"""
import sys, os, json
from PIL import Image, ImageCms

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILI = {
    'patinata': ('ISOcoated_v2_300_bas.ICC', 'Carta patinata · ISO Coated v2 300% (FOGRA39)'),
    'usomano': ('PSO_Uncoated_ISO12647_bas.ICC', 'Carta uso mano · PSO Uncoated (FOGRA47)'),
}
N, M = 25, 11


def tabelle(chiave):
    nome, descr = PROFILI[chiave]
    cmyk = ImageCms.ImageCmsProfile(os.path.join(HERE, 'colore', nome))
    srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB'))
    fl = ImageCms.Flags.BLACKPOINTCOMPENSATION
    intento = ImageCms.Intent.RELATIVE_COLORIMETRIC
    a_cmyk = ImageCms.buildTransform(srgb, cmyk, 'RGB', 'CMYK', intento, flags=fl)
    a_rgb = ImageCms.buildTransform(cmyk, srgb, 'CMYK', 'RGB', intento, flags=fl)
    passo = lambda n: [round(i * 255 / (n - 1)) for i in range(n)]
    # griglia RGB: indice = (r * N + g) * N + b
    pr = passo(N)
    img = Image.new('RGB', (N ** 3, 1))
    img.putdata([(r, g, b) for r in pr for g in pr for b in pr])
    out = ImageCms.applyTransform(img, a_cmyk)
    rgb_cmyk = [round(v * 100 / 255, 1) for px in getattr(out, 'get_flattened_data', out.getdata)() for v in px]
    # griglia CMYK: indice = ((c * M + m) * M + y) * M + k
    pc = passo(M)
    img = Image.new('CMYK', (M ** 4, 1))
    img.putdata([(c, m, y, k) for c in pc for m in pc for y in pc for k in pc])
    out = ImageCms.applyTransform(img, a_rgb)
    cmyk_rgb = [v for px in getattr(out, 'get_flattened_data', out.getdata)() for v in px]
    return {'profilo': chiave, 'nome': descr, 'n': N, 'm': M, 'rgb_cmyk': rgb_cmyk, 'cmyk_rgb': cmyk_rgb}


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) != 1 or a[0] not in PROFILI:
        sys.exit('Profilo colore sconosciuto: scegli carta patinata o uso mano.')
    print(json.dumps(tabelle(a[0]), separators=(',', ':')))
