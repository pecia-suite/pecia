"""Prova del selettore colore: le tabelle del profilo (strumenti/colore_lut.py), interpolate come fa l'interfaccia
(app/src/lib/colore.ts), devono dare gli stessi CMYK e gli stessi colori di LittleCMS. Prepara i dati veri e li
passa a prove/prova_colore.mts (Node). Uso: prove/prova_colore.sh"""
import sys, os, json, tempfile, subprocess
from PIL import Image, ImageCms

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'strumenti'))
import colore_lut  # noqa: E402

srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB'))
fl, it = ImageCms.Flags.BLACKPOINTCOMPENSATION, ImageCms.Intent.RELATIVE_COLORIMETRIC
COLORI = [(31, 42, 68), (176, 36, 42), (200, 180, 120), (64, 90, 255), (240, 235, 220), (20, 120, 60), (0, 0, 0),
          (255, 255, 255), (128, 128, 128), (250, 200, 40)]
dati = {}
for chiave, (nome, _) in colore_lut.PROFILI.items():
    cm = ImageCms.ImageCmsProfile(os.path.join(R, 'strumenti', 'colore', nome))
    t1 = ImageCms.buildTransform(srgb, cm, 'RGB', 'CMYK', it, flags=fl)
    t2 = ImageCms.buildTransform(cm, srgb, 'CMYK', 'RGB', it, flags=fl)
    veri = []
    for c in COLORI:
        a = [round(v / 2.55) for v in ImageCms.applyTransform(Image.new('RGB', (1, 1), c), t1).getpixel((0, 0))]
        b = ImageCms.applyTransform(Image.new('CMYK', (1, 1), tuple(round(v * 2.55) for v in a)), t2).getpixel((0, 0))
        veri.append({'rgb': c, 'cmyk': a, 'ritorno': list(b)})
    dati[chiave] = {'lut': colore_lut.tabelle(chiave), 'veri': veri}
f = os.path.join(tempfile.mkdtemp(prefix='pecia-colore-'), 'dati.json')
json.dump(dati, open(f, 'w'))
r = subprocess.run(['node', os.path.join(R, 'prove', 'prova_colore.mts'), f])
sys.exit(r.returncode)
