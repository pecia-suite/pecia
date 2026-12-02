"""Prova «prima e dopo»: uno script cambiato deve dare gli stessi file di prima sui file d'esempio.

Uso:  app/python/incluso/bin/python3.13 prove/prova_prima_dopo.py RIF SCRIPT ESEMPIO ["k=v<TAB>k=v"]
  RIF      il commit di partenza (per esempio HEAD): gli strumenti di quel momento si estraggono a parte
  SCRIPT   per esempio mockup.py
  ESEMPIO  un file di /esempi (per esempio libro_esempio.pdf)
  scelte   come le manda Pecia (--scelte); «-» per uno script senza --scelte

Fa girare la versione di RIF e quella di oggi, ognuna su una copia dell'esempio in una cartella sua, poi
confronta tutti i file prodotti: le immagini pixel per pixel (con una tolleranza minima per le rese di Blender),
i testi riga per riga ignorando date, durate e percorsi, gli altri file byte per byte (i PDF senza date e ID).
Controlla anche che la versione di oggi racconti l'avanzamento (righe PECIA_AVANZAMENTO).
Esce con 0 se tutto torna.
"""
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = os.path.join(RADICE, 'app/python/incluso/bin/python3.13')
NON_CONTA = re.compile(r'(\.log|\.json)$')    # registri di Blender e lavori provvisori: cambiano a ogni giro


def strumenti_di(rif, dove):
    dati = subprocess.run(['git', '-C', RADICE, 'archive', rif, 'strumenti'], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(dati)) as t:
        t.extractall(dove, filter='data')
    return os.path.join(dove, 'strumenti')


def esegui(strumenti, script, esempio, scelte, dove):
    os.makedirs(dove)
    copia = os.path.join(dove, os.path.basename(esempio))
    shutil.copy(esempio, copia)
    cmd = [PY, '-B', '-E', '-s', '-X', 'utf8', os.path.join(strumenti, script), copia]
    if scelte != '-':
        cmd += ['--scelte', scelte]
    p = subprocess.run(cmd, cwd=dove, capture_output=True, text=True, env=dict(os.environ))
    if p.returncode:
        sys.exit('%s non ha funzionato in %s:\n%s' % (script, strumenti, p.stderr[-2000:]))
    return p.stderr


def file_di(dove):
    tutti = {}
    for base, _, nomi in os.walk(dove):
        for n in nomi:
            rel = os.path.relpath(os.path.join(base, n), dove)
            if not NON_CONTA.search(n) and not n.startswith('.'):
                tutti[rel] = os.path.join(base, n)
    return tutti


def testo_pulito(t, cartelle):
    for c in cartelle:
        t = t.replace(c, '<cartella>')
    t = re.sub(r'\d{1,2}[:.]\d{2}([:.]\d{2})?', '<ora>', t)
    t = re.sub(r'\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}', '<data>', t)
    t = re.sub(r'\d+[.,]\d+ ?s\b', '<durata>', t)
    return t


def uguali(a, b, cartelle):
    est = os.path.splitext(a)[1].lower()
    if est in ('.png', '.jpg', '.jpeg', '.tif', '.tiff', '.webp'):
        from PIL import Image, ImageChops
        ia, ib = Image.open(a), Image.open(b)
        if ia.size != ib.size or ia.mode != ib.mode:
            return False
        if ia.mode not in ('RGB', 'RGBA', 'L'):
            ia, ib = ia.convert('RGBA'), ib.convert('RGBA')
        if ia.tobytes() == ib.tobytes():
            return True
        # Blender sulla GPU non è identico al bit da un giro all'altro: qualche pixel cambia di pochi livelli.
        # Uguali se la differenza media resta sotto un decimo di livello (su 255), cioè invisibile.
        from PIL import ImageStat
        media = ImageStat.Stat(ImageChops.difference(ia, ib)).mean
        return max(media) < 0.1
    if est in ('.txt', '.md', '.csv', '.html', '.xml'):
        ta = testo_pulito(open(a, encoding='utf-8', errors='replace').read(), cartelle)
        tb = testo_pulito(open(b, encoding='utf-8', errors='replace').read(), cartelle)
        return ta == tb
    if est in ('.docx', '.epub', '.idml', '.zip'):
        with zipfile.ZipFile(a) as za, zipfile.ZipFile(b) as zb:
            if sorted(za.namelist()) != sorted(zb.namelist()):
                return False
            for n in za.namelist():
                da, db = za.read(n), zb.read(n)
                if da != db:
                    sa = testo_pulito(da.decode('utf-8', 'replace'), cartelle)
                    sb = testo_pulito(db.decode('utf-8', 'replace'), cartelle)
                    # identificativi casuali (uuid) e date dentro gli XML
                    pulisci = lambda s: re.sub(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}', '<id>', s)
                    if pulisci(sa) != pulisci(sb):
                        return False
        return True
    da, db = open(a, 'rb').read(), open(b, 'rb').read()
    if da == db:
        return True
    if est == '.pdf':
        pulisci = lambda d: re.sub(rb'/(CreationDate|ModDate) ?\([^)]*\)|/ID ?\[[^\]]*\]|<xmp:\w+Date>[^<]*<', b'', d)
        return pulisci(da) == pulisci(db)
    return False


def main():
    rif, script, esempio = sys.argv[1:4]
    scelte = sys.argv[4] if len(sys.argv) > 4 else '-'
    esempio = os.path.join(RADICE, 'esempi', esempio)
    tmp = tempfile.mkdtemp(prefix='pecia-prima-dopo-')
    prima = os.path.join(tmp, 'prima')
    dopo = os.path.join(tmp, 'dopo')
    esegui(strumenti_di(rif, os.path.join(tmp, 'rif')), script, esempio, scelte, prima)
    err = esegui(os.path.join(RADICE, 'strumenti'), script, esempio, scelte, dopo)
    passi = [r for r in err.splitlines() if r.startswith('PECIA_AVANZAMENTO ')]
    fp, fd = file_di(prima), file_di(dopo)
    ok = True
    if sorted(fp) != sorted(fd):
        print('  file diversi:', sorted(set(fp) ^ set(fd)))
        ok = False
    for rel in sorted(set(fp) & set(fd)):
        if not uguali(fp[rel], fd[rel], [prima, dopo, tmp]):
            print('  DIVERSO', rel)
            ok = False
    print('  %s %s: %d file confrontati, %d righe di avanzamento%s' % (
        'ok ' if ok and passi else 'NO ', script, len(fp), len(passi), '' if passi else ' (nessuna!)'))
    if passi:
        print('     prima: %s\n     ultima: %s' % (passi[0][18:], passi[-1][18:]))
    if ok and passi:
        shutil.rmtree(tmp, ignore_errors=True)
    else:
        print('  (le uscite restano in %s)' % tmp)
    sys.exit(0 if ok and passi else 1)


if __name__ == '__main__':
    main()
