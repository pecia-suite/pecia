// Impostazioni (lingua, profilo, cartella personale): salvate dal nucleo fuori dall'app.
// Da qui vengono anche i testi nella lingua scelta e le scorciatoie, che servono ovunque.
import { invoke } from '@tauri-apps/api/core';
import { open as scegliFile } from '@tauri-apps/plugin-dialog';
import { revealItemInDir } from '@tauri-apps/plugin-opener';
import { linguaDiSistema, testi, type Lingua } from '../testi';
import { effettiva, simboli } from '../scorciatoie';

type Imp = { lingua: string; profilo: string; cartella: string; autosalvataggio: string; scorciatoie?: Record<string, string>; cartella_in_uso?: string };

class Impostazioni {
  readonly profili = ['autore', 'editore', 'grafico', 'tutto'] as const;
  imp = $state<Imp>({ lingua: '', profilo: '', cartella: '', autosalvataggio: '', scorciatoie: {} });
  caricate = $state(false);
  aperte = $state(false);
  // la scheda delle Impostazioni: «generali» o «componenti»
  scheda = $state<'generali' | 'scorciatoie' | 'componenti'>('generali');
  avviso = $state('');
  t = $derived(testi((this.imp.lingua || linguaDiSistema()) as Lingua));
  primoAvvio = $derived(this.caricate && !this.imp.profilo);

  apriComponenti = () => {
    this.scheda = 'componenti';
    this.aperte = true;
  };
  carica = async () => {
    try {
      this.imp = await invoke<Imp>('leggi_impostazioni');
    } catch {
      // senza impostazioni si riparte dal primo avvio
    }
    this.caricate = true;
  };
  salva = async (nuove: Partial<Imp>) => {
    const prima = { ...this.imp };
    this.imp = { ...this.imp, ...nuove };
    try {
      const i = this.imp;
      await invoke('salva_impostazioni', {
        nuove: { lingua: i.lingua, profilo: i.profilo, cartella: i.cartella, autosalvataggio: i.autosalvataggio, scorciatoie: i.scorciatoie ?? {} },
      });
      this.avviso = '';
      if (nuove.cartella !== undefined) await this.carica();
    } catch (e) {
      this.imp = prima;
      this.avviso = String(e);
    }
  };
  cambiaCartella = async () => {
    const r = await scegliFile({ directory: true, multiple: false });
    if (typeof r === 'string') await this.salva({ cartella: r });
  };
  mostraCartella = async () => {
    try {
      revealItemInDir(await invoke<string>('cartella_personale'));
    } catch (e) {
      this.avviso = String(e);
    }
  };

  // ---- scorciatoie
  tasti = (id: string) => effettiva(id, this.imp.scorciatoie ?? {});
  segno = (id: string) => simboli(this.tasti(id), this.t.sc_spazio);
  /** «Mostra nel Finder ⌘R», per i suggerimenti dei pulsanti */
  conTasti = (nome: string, id: string) => [nome, this.segno(id)].filter(Boolean).join(' ');
}

export const impostazioni = new Impostazioni();
