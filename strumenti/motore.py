"""Motore sempre acceso di Pecia (anteprima dal vivo).

Avviare Python e caricare le librerie (Pillow, ReportLab, numpy, pdfium…) costa più di un decimo di secondo
a ogni cambio. Questo processo le carica una volta sola e poi resta in ascolto: per ogni richiesta si sdoppia
(fork) e la copia esegue lo script come se fosse stato avviato da solo, con i suoi argomenti, la sua cartella
e il suo ambiente. Lo stato che uno script cambia (per esempio REGOLE in copertina.py) muore con la copia:
ogni copertina parte pulita, esattamente come prima. Gli script non cambiano.

Protocollo: una riga JSON per richiesta sullo standard input
    {"script": "/…/copertina.py", "argomenti": [...], "cartella": "/…", "ambiente": {"K": "V"}, "rapido": true}
(«rapido»: solo per le anteprime provvisorie, non comprime i file: un po’ più grandi, fatti in metà tempo)
e una riga JSON per risposta sullo standard output
    {"codice": 0, "uscita": "…", "errori": "…"}
Prima della risposta possono arrivare righe di avanzamento, ognuna subito, appena lo script la scrive:
    {"avanzamento": {"fatto": 3, "totale": 12, "testo": "Pagina 3 di 12"}}
(la copia le scrive direttamente sul canale delle risposte, vedi condivisi/avanzamento.py)
Funziona dove c'è fork (macOS, Linux); altrove il nucleo avvia gli script come sempre.
"""
import sys, os, json, tempfile, traceback, zlib

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)

# le librerie pesanti, caricate una volta sola
import copertina  # noqa: F401  (porta con sé PIL, ReportLab, gabarit, idml)
import numpy  # noqa: F401
import pypdfium2  # noqa: F401
from PIL import Image
Image.init()                       # tutti i formati d'immagine, subito
try:
    copertina.font_index()         # l'elenco dei caratteri installati: la copia lo trova già pronto
except Exception:
    pass

_compilati = {}


def compilato(percorso):
    """Il codice dello script, compilato una volta sola (finché il file non cambia)."""
    st = os.stat(percorso)
    chiave = (percorso, st.st_mtime_ns, st.st_size)
    if chiave not in _compilati:
        with open(percorso, 'rb') as f:
            _compilati[chiave] = compile(f.read(), percorso, 'exec')
    return _compilati[chiave]


def niente_compressione():
    """Anteprima provvisoria: niente compressione (file un po’ più grandi, stesso aspetto, metà del tempo).
    Vale solo dentro la copia, che muore a lavoro finito."""
    comprimi, oggetto = zlib.compress, zlib.compressobj

    def compress(data, level=-1, *a, **k):
        return comprimi(data, 0, *a, **k)

    def compressobj(level=-1, *a, **k):
        return oggetto(0, *a, **k)

    zlib.compress, zlib.compressobj = compress, compressobj


def esegui_copia(richiesta, out_path, err_path):
    """Dentro la copia: prepara tutto come un avvio normale ed esegue lo script. Non ritorna mai."""
    codice = 0
    try:
        # il canale delle risposte resta aperto per l'avanzamento, prima di essere sostituito dal file d'uscita
        os.environ['PECIA_AVANZAMENTO_FD'] = str(os.dup(1))
        nulla = os.open(os.devnull, os.O_RDONLY)
        os.dup2(nulla, 0)
        os.dup2(os.open(out_path, os.O_WRONLY | os.O_TRUNC), 1)
        os.dup2(os.open(err_path, os.O_WRONLY | os.O_TRUNC), 2)
        script = str(richiesta['script'])
        os.environ.update({str(k): str(v) for k, v in (richiesta.get('ambiente') or {}).items()})
        cartella = str(richiesta.get('cartella') or '')
        if cartella:
            os.chdir(cartella)
        if richiesta.get('rapido'):
            niente_compressione()
        sys.argv = [script] + [str(a) for a in richiesta.get('argomenti') or []]
        sys.path[0] = os.path.dirname(script)
        globali = {'__name__': '__main__', '__file__': script, '__builtins__': __builtins__}
        exec(compilato(script), globali)
    except SystemExit as e:
        if e.code is None:
            codice = 0
        elif isinstance(e.code, int):
            codice = e.code
        else:
            print(e.code, file=sys.stderr)
            codice = 1
    except BaseException:
        traceback.print_exc()
        codice = 1
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    finally:
        os._exit(codice)


def leggi(p):
    with open(p, 'rb') as f:
        return f.read().decode('utf-8', 'replace')


def servi():
    risposte = sys.stdout
    for riga in sys.stdin:
        riga = riga.strip()
        if not riga:
            continue
        out_fd, out_path = tempfile.mkstemp(prefix='pecia-out-')
        err_fd, err_path = tempfile.mkstemp(prefix='pecia-err-')
        os.close(out_fd)
        os.close(err_fd)
        try:
            try:
                richiesta = json.loads(riga)
                if not os.path.isfile(str(richiesta.get('script', ''))):
                    raise ValueError('script mancante')
            except Exception:
                risposta = {'codice': 1, 'uscita': '', 'errori': 'Richiesta non valida.'}
            else:
                risposte.flush()
                pid = os.fork()
                if pid == 0:
                    esegui_copia(richiesta, out_path, err_path)
                _, stato = os.waitpid(pid, 0)
                codice = os.waitstatus_to_exitcode(stato)
                risposta = {'codice': codice if codice >= 0 else 1, 'uscita': leggi(out_path), 'errori': leggi(err_path)}
            risposte.write(json.dumps(risposta, ensure_ascii=False) + '\n')
            risposte.flush()
        finally:
            for p in (out_path, err_path):
                try:
                    os.remove(p)
                except OSError:
                    pass


if __name__ == '__main__':
    servi()
