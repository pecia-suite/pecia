"""Avanzamento: uno script racconta a Pecia a che punto è.

Uso, in uno strumento:
    from condivisi import avanzamento
    avanzamento.passo(3, 12, 'Pagina 3 di 12')   # fatto, totale, testo breve
    avanzamento.passo(0, 0, 'Preparazione della scena')  # totale 0: non si sa quanto manca

Protocollo (docs/10_PROPOSTA_STRUTTURA.md): una riga sullo standard error che comincia con
`PECIA_AVANZAMENTO ` seguita da JSON {"fatto": 3, "totale": 12, "testo": "Pagina 3 di 12"}, scritta e
svuotata subito. Dentro il motore sempre acceso (motore.py) la riga va invece, come JSON a parte, sul
canale indicato da PECIA_AVANZAMENTO_FD, così arriva subito e non solo a lavoro finito.
Uno script che non chiama mai passo() funziona come sempre; fuori da Pecia le righe sono innocue.
"""
import json
import os
import sys

PREFISSO = 'PECIA_AVANZAMENTO '


def _numero(x):
    try:
        return max(0, int(float(x)))
    except (TypeError, ValueError):
        return 0


def passo(fatto=0, totale=0, testo=''):
    """Scrive una riga di avanzamento. Non solleva mai errori: l'avanzamento è solo un aiuto."""
    dati = {'fatto': _numero(fatto), 'totale': _numero(totale), 'testo': str(testo or '')}
    try:
        fd = os.environ.get('PECIA_AVANZAMENTO_FD', '')
        if fd.isdigit():
            riga = json.dumps({'avanzamento': dati}, ensure_ascii=False) + '\n'
            os.write(int(fd), riga.encode('utf-8'))
            return
        sys.stderr.write(PREFISSO + json.dumps(dati, ensure_ascii=False) + '\n')
        sys.stderr.flush()
    except Exception:
        pass
