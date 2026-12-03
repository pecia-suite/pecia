// Stato dei componenti facoltativi (Blender, LanguageTool con Java), condiviso tra le Impostazioni,
// gli strumenti che li usano e la barra in alto. La ricerca sul Mac è locale; la rete solo dai pulsanti.
import { invoke } from '@tauri-apps/api/core';
import { listen } from '@tauri-apps/api/event';
import { getCurrentWindow } from '@tauri-apps/api/window';
import { openUrl } from '@tauri-apps/plugin-opener';

export type Copia = { percorso: string; versione: string; dove: string; di_pecia: boolean; adatta: boolean };
export type StatoComponente = {
  id: string;
  stato: 'trovato' | 'mancante' | 'vecchio' | 'manca_java';
  in_uso: Copia | null;
  copie: Copia[];
  minimo: string;
  browser: boolean;
  nei_download: string | null;
  peso_pecia: number;
  java: StatoComponente | null;
};
export type Avanzamento = {
  id: string;
  fase: 'cerco' | 'scarico' | 'attesa_rete' | 'controllo' | 'installo' | 'fine' | 'errore' | 'annullato';
  fatti: number;
  totale: number;
  cosa: string;
  messaggio: string;
  /** byte al secondo, media mobile (calcolata qui) */
  velocita?: number;
};

export const nomi: Record<string, string> = { blender: 'Blender', languagetool: 'LanguageTool' };

class Componenti {
  stati = $state<Record<string, StatoComponente>>({});
  lavori = $state<Record<string, Avanzamento>>({});
  /** l'ultimo esito (errore, annullato, fatto) da mostrare nella scheda */
  esiti = $state<Record<string, { tipo: 'errore' | 'annullato' | 'fine'; messaggio: string }>>({});
  /** la pagina ufficiale è stata aperta: al ritorno su Pecia si ricontrolla e si avvisa */
  inAttesaBrowser = $state<Record<string, boolean>>({});
  /** quante schede sono sullo schermo: solo allora si ricontrolla quando si torna su Pecia */
  visibili = 0;
  private avviato = false;
  private ultimo: Record<string, { t: number; fatti: number }> = {};

  avvia() {
    if (this.avviato) return;
    this.avviato = true;
    listen<Avanzamento>('componente', (e) => this.ricevi(e.payload));
    getCurrentWindow().onFocusChanged(({ payload }) => {
      if (payload && this.visibili > 0) this.aggiorna();
    });
    invoke<Avanzamento[]>('componenti_lavori')
      .then((v) => v.forEach((a) => (this.lavori[a.id] = a)))
      .catch(() => {});
  }

  private ricevi(a: Avanzamento) {
    if (a.fase === 'fine' || a.fase === 'errore' || a.fase === 'annullato') {
      delete this.lavori[a.id];
      delete this.ultimo[a.id];
      this.esiti[a.id] = { tipo: a.fase, messaggio: a.messaggio };
      this.aggiorna(a.id);
      return;
    }
    // velocità: media mobile sugli ultimi secondi, per il tempo che manca
    const ora = performance.now();
    const prima = this.ultimo[a.id];
    let velocita = this.lavori[a.id]?.velocita;
    if (a.fase === 'scarico' && prima && ora - prima.t > 400) {
      const v = ((a.fatti - prima.fatti) * 1000) / (ora - prima.t);
      if (v >= 0) velocita = velocita === undefined ? v : velocita * 0.8 + v * 0.2;
      this.ultimo[a.id] = { t: ora, fatti: a.fatti };
    } else if (!prima || a.fase !== 'scarico') {
      this.ultimo[a.id] = { t: ora, fatti: a.fatti };
    }
    this.lavori[a.id] = { ...a, velocita };
  }

  async aggiorna(id?: string) {
    try {
      if (id) this.stati[id] = await invoke<StatoComponente>('componente_stato', { id });
      else for (const s of await invoke<StatoComponente[]>('componenti_stato')) this.stati[s.id] = s;
    } catch {
      // la ricerca non deve mai bloccare l'interfaccia
    }
  }

  async procura(id: string, daiDownload = false) {
    delete this.esiti[id];
    delete this.inAttesaBrowser[id];
    this.lavori[id] = { id, fase: daiDownload ? 'installo' : 'cerco', fatti: 0, totale: 0, cosa: '', messaggio: '' };
    try {
      await invoke('componente_procura', { id, daiDownload });
    } catch (e) {
      delete this.lavori[id];
      this.esiti[id] = { tipo: 'errore', messaggio: String(e) };
    }
  }

  annulla(id: string) {
    invoke('componente_annulla', { id });
  }

  async apriPagine(id: string) {
    delete this.esiti[id];
    const pagine = await invoke<string[]>('componente_pagine', { id });
    for (const p of pagine) await openUrl(p);
    this.inAttesaBrowser[id] = true;
  }

  /** chiama il nucleo e aggiorna lo stato; gli errori finiscono nella scheda */
  async esegui(id: string, comando: string, argomenti: Record<string, unknown>) {
    delete this.esiti[id];
    try {
      this.stati[id] = await invoke<StatoComponente>(comando, { id, ...argomenti });
      return true;
    } catch (e) {
      this.esiti[id] = { tipo: 'errore', messaggio: String(e) };
      return false;
    }
  }
}

export const componenti = new Componenti();

/** «359 MB», «1,2 GB» */
export function mb(byte: number, lingua: string): string {
  if (byte >= 1e9) return (byte / 1e9).toLocaleString(lingua, { maximumFractionDigits: 1 }) + '\u00a0GB';
  return Math.max(0, Math.round(byte / 1e6)).toLocaleString(lingua) + '\u00a0MB';
}
