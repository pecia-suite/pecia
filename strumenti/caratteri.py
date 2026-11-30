#!/usr/bin/env python3
"""I caratteri installati sul Mac, per le tendine di Pecia.

Uso:  caratteri.py
Stampa un JSON {"Famiglia": ["Light", "Regular", "Bold", …], …}, con gli stili dal più leggero al più nero.
Usa l'elenco di Crea copertina (lo stesso che sceglie i file dei caratteri), così quello che si sceglie
nella tendina è proprio quello che lo script trova. Non scrive nulla oltre alla cache di quell'elenco.
"""
import sys, os, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import copertina

if __name__ == '__main__':
    famiglie = {}
    for stili in copertina.font_index().values():
        nome = next(iter(stili.values()))[2]
        famiglie[nome] = copertina.font_styles(nome)
    print(json.dumps(dict(sorted(famiglie.items(), key=lambda kv: kv[0].lower())), ensure_ascii=False))
