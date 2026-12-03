// Scorciatoie da tastiera e voci di menu: che cosa fa ognuna.
import { invoke } from '@tauri-apps/api/core';
import { getCurrentWindow } from '@tauri-apps/api/window';
import { revealItemInDir } from '@tauri-apps/plugin-opener';
import { daTasto } from '../scorciatoie';
import { impostazioni } from './impostazioni.svelte';
import { strumenti } from './strumenti.svelte';
import { progetto } from './progetto.svelte';
import { operazioni } from './operazioni.svelte';
import { anteprima } from './anteprima.svelte';
import { menu } from './menu.svelte';
import { conferma } from './conferma.svelte';

class Comandi {
  cercaAperta = $state(false);

  apriPerNome = async (id: string) => {
    this.cercaAperta = false;
    await strumenti.apriPerNome(id);
  };

  private mostraNelFinder() {
    const p = operazioni.esito?.stato === 'ok' ? operazioni.esito.uscita : progetto.scelto;
    if (p) revealItemInDir(p);
  }
  // ↑/↓: il file prima o dopo, nell'ordine in cui si vedono nella libreria (le cartelle chiuse si saltano)
  private fileAccanto(passo: number) {
    const righe = [...document.querySelectorAll<HTMLButtonElement>('.libreria button.file')];
    if (!righe.length) return;
    const ora = righe.findIndex((b) => b.title === progetto.scelto);
    const nuovo = righe[Math.min(righe.length - 1, Math.max(0, ora < 0 ? 0 : ora + passo))];
    progetto.scelto = nuovo.title;
    nuovo.scrollIntoView({ block: 'nearest' });
  }

  premuto = (e: KeyboardEvent) => {
    if (e.defaultPrevented || menu.cattura) return;
    const n = e.target as HTMLElement;
    const inCampo = !!n.closest?.('input, textarea, select, [contenteditable="true"]');
    if (e.key === 'Escape') {
      if (conferma.richiesta) conferma.rispondi(false);
      else if (progetto.domanda) progetto.rispondi('annulla');
      else if (anteprima.prendiColore) anteprima.prendiColore = null;
      else if (document.querySelector('.didascalia')) return; // la chiude il «?»
      else if (anteprima.grande) anteprima.grande = '';
      else if (this.cercaAperta) this.cercaAperta = false;
      else if (impostazioni.aperte) impostazioni.aperte = false;
      else if (inCampo) n.blur();
      else if (strumenti.aperto) strumenti.chiudi();
      return;
    }
    if (conferma.richiesta || progetto.domanda || impostazioni.aperte || this.cercaAperta || impostazioni.primoAvvio) return;
    const combo = daTasto(e);
    if (inCampo) return;
    if (combo && combo === impostazioni.tasti('rimuovi')) {
      e.preventDefault();
      progetto.rimuoviScelto();
    } else if (combo && combo === impostazioni.tasti('anteprima_grande') && (!n.closest?.('button, summary') || n.closest('button.file'))) {
      e.preventDefault();
      anteprima.apriGrande();
    } else if (!combo && (e.key === 'ArrowUp' || e.key === 'ArrowDown') && !e.metaKey && !e.altKey) {
      e.preventDefault();
      this.fileAccanto(e.key === 'ArrowUp' ? -1 : 1);
    }
  };

  daMenu = async (voce: string) => {
    if (conferma.richiesta || progetto.domanda || menu.cattura) return;
    if (voce.startsWith('recente:')) return progetto.apri(voce.slice('recente:'.length));
    if (voce.startsWith('strumento:')) return this.apriPerNome(voce.slice('strumento:'.length));
    switch (voce) {
      case 'nuovo':
      case 'chiudi_progetto':
        return progetto.nuovo();
      case 'apri':
        return progetto.apri();
      case 'salva':
        return progetto.salva(false);
      case 'salva_con_nome':
        return progetto.salva(true);
      case 'aggiungi_file':
        return progetto.scegliDalMac();
      case 'aggiungi_cartella':
        return progetto.scegliCartella();
      case 'raccogli':
        return progetto.raccogli();
      case 'impostazioni':
        impostazioni.aperte = true;
        return;
      case 'scheda':
        return this.apriPerNome('scheda');
      case 'mostra_finder':
        return this.mostraNelFinder();
      case 'rimuovi':
        return progetto.rimuoviScelto();
      case 'cerca_strumento':
        this.cercaAperta = !this.cercaAperta;
        return;
      case 'avvia':
        // lo stesso pulsante del pannello, con le sue condizioni
        document.querySelector<HTMLButtonElement>('.strumenti button.avvia:not(:disabled)')?.click();
        return;
      case 'anteprima_grande':
        return anteprima.apriGrande();
      case 'zoom_piu':
        return anteprima.zooma(1);
      case 'zoom_meno':
        return anteprima.zooma(-1);
      case 'zoom_zero':
        anteprima.zoom = 1;
        return;
      case 'cancella_recenti':
        await invoke('cancella_recenti').catch(() => {});
        return menu.aggiorna();
      case 'esci':
        return getCurrentWindow().close();
    }
  };
}

export const comandi = new Comandi();
