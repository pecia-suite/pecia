// Il menu del Mac, nella lingua dell'interfaccia e con i progetti recenti.
import { untrack } from 'svelte';
import { invoke } from '@tauri-apps/api/core';
import { COMANDI } from '../scorciatoie';
import { impostazioni } from './impostazioni.svelte';
import { strumenti } from './strumenti.svelte';

class Menu {
  // mentre si sceglie una scorciatoia nuova i menu restano senza, così il tasto arriva alle Impostazioni
  cattura = $state(false);

  aggiorna = async () => {
    try {
      const recenti = await invoke<string[]>('leggi_recenti');
      const voci = strumenti.elenco.map((s) => [s.id, s.nome]);
      // quelle che nei menu non possono stare (rovinerebbero la scrittura) le gestisce l'interfaccia
      const scorciatoie = this.cattura
        ? {}
        : Object.fromEntries(
            [...COMANDI.filter((c) => c.menu).map((c) => c.id), ...voci.map(([id]) => 'strumento:' + id)].map((id) => [id, impostazioni.tasti(id)]),
          );
      await invoke('aggiorna_menu', { voci: impostazioni.t.menu, recenti, scorciatoie, strumenti: voci });
    } catch {
      // senza il menu nuovo resta quello di prima
    }
  };

  /** Da chiamare una volta dalla pagina: il menu si rifà quando cambiano lingua o scorciatoie. */
  effetti() {
    $effect(() => {
      void impostazioni.t;
      void JSON.stringify(impostazioni.imp.scorciatoie ?? {});
      void this.cattura;
      untrack(this.aggiorna);
    });
  }
}

export const menu = new Menu();
