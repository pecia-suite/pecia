// L'anteprima al centro: il file o il risultato, la copertina dal vivo, il selettore colore e lo zoom.
import { invoke } from '@tauri-apps/api/core';
import type { LegameColore } from '../Opzioni.svelte';
import { aHex } from '../colore';
import { strumenti } from './strumenti.svelte';
import { progetto } from './progetto.svelte';
import { operazioni } from './operazioni.svelte';

export type Vista = { nome: string; img: string };

const ZOOM = [0.5, 0.75, 1, 1.25, 1.5, 2, 3, 4];

class Anteprima {
  // l'anteprima grande (come la Visualizzazione rapida del Mac) e lo zoom di quella al centro
  grande = $state('');
  zoom = $state(1);

  // ---- anteprima dal vivo (Crea copertina): a ogni cambio, dopo una breve pausa, la copertina si rifà
  // in una cartella provvisoria e al centro si vede com'è venuta. «Crea copertina» la salva davvero.
  dalVivo = $derived(!!strumenti.aperto && !!strumenti.spec?.dal_vivo);
  vivo = $state<{ img: string; rapporto: string } | null>(null);
  vivoErrore = $state('');
  vivoInCorso = $state(false);
  private vivoAncora = false;
  private vivoAttesa: ReturnType<typeof setTimeout> | undefined;

  // ---- selettore colore: anteprima istantanea e contagocce
  // Mentre si trascina uno slider la copertina non si rifà: i pixel del colore di prima (letto dal rapporto
  // dell'ultima anteprima) si spostano verso quello nuovo su una tela, a ogni fotogramma. Quando si lascia,
  // le scelte cambiano e la copertina vera arriva come sempre.
  private resi = $derived.by(() => {
    const out: Record<string, string> = {};
    for (const m of (this.vivo?.rapporto ?? '').matchAll(/^ {2}(\S[^#\n]*?)\s+(#[0-9A-F]{6})\s/gm)) out[m[1].trim()] = m[2];
    return out;
  });
  ritocco = $state<{ da: string; a: string; quando: number } | null>(null);
  private sorgente: { src: string; dati: ImageData } | null = null;
  prendiColore = $state<((hex: string) => void) | null>(null);
  /** quello che il selettore colore, nel pannello degli strumenti, chiede all'anteprima */
  readonly legameColore: LegameColore;

  // ---- il file scelto, o quello che lo strumento ha prodotto
  // (un'immagine, la prima pagina di un PDF, le immagini di una cartella). Per il resto non si vede nulla.
  viste = $state<Vista[]>([]);
  // il file scelto non ha un'anteprima (un .docx, un .idml…)
  senzaVista = $state(false);
  private giro = 0;

  constructor() {
    const questa = this;
    this.legameColore = {
      get resi() {
        return questa.resi;
      },
      anteprima(nome, hex) {
        const da = questa.resi[nome];
        questa.ritocco = hex && da && questa.vivo ? { da, a: hex, quando: performance.now() } : null;
      },
      contagocce(prendi) {
        questa.prendiColore = prendi;
      },
    };
  }

  zooma = (passo: number) => {
    this.zoom = ZOOM[Math.min(ZOOM.length - 1, Math.max(0, ZOOM.indexOf(this.zoom) + passo))];
  };
  apriGrande = () => {
    this.grande = this.grande ? '' : ((this.dalVivo ? this.vivo?.img : this.viste[0]?.img) ?? '');
  };

  private aggiornaVivo = async () => {
    if (!strumenti.aperto || !strumenti.spec?.dal_vivo) return;
    if (this.vivoInCorso) {
      this.vivoAncora = true;
      return;
    }
    this.vivoInCorso = true;
    const partenza = performance.now();
    try {
      this.vivo = await invoke<{ img: string; rapporto: string }>('anteprima_copertina', {
        file: strumenti.fileInUso ?? null,
        scelte: $state.snapshot(strumenti.scelte),
      });
      this.vivoErrore = '';
      // la copertina vera è arrivata: il ritocco istantaneo non serve più (se è stata chiesta dopo l'ultimo movimento)
      if (this.ritocco && partenza > this.ritocco.quando) this.ritocco = null;
    } catch (e) {
      this.vivoErrore = String(e);
    } finally {
      this.vivoInCorso = false;
      if (this.vivoAncora) {
        this.vivoAncora = false;
        this.aggiornaVivo();
      }
    }
  };

  /** i pixel di un'immagine, ricordando l'ultima letta */
  datiDi = async (src: string): Promise<ImageData> => {
    if (this.sorgente?.src === src) return this.sorgente.dati;
    const im = new Image();
    im.src = src;
    await im.decode();
    const c = document.createElement('canvas');
    c.width = im.naturalWidth;
    c.height = im.naturalHeight;
    const x = c.getContext('2d', { willReadFrequently: true })!;
    x.drawImage(im, 0, 0);
    this.sorgente = { src, dati: x.getImageData(0, 0, c.width, c.height) };
    return this.sorgente.dati;
  };
  /** il contagocce: il colore del punto cliccato sulla copertina */
  clic = async (e: MouseEvent) => {
    if (!this.prendiColore || !this.vivo) return;
    const el = e.currentTarget as HTMLElement;
    const r = el.getBoundingClientRect();
    const s = await this.datiDi(this.vivo.img);
    const x = Math.min(s.width - 1, Math.max(0, Math.floor(((e.clientX - r.left) / r.width) * s.width)));
    const y = Math.min(s.height - 1, Math.max(0, Math.floor(((e.clientY - r.top) / r.height) * s.height)));
    const i = (y * s.width + x) * 4;
    const prendi = this.prendiColore;
    this.prendiColore = null;
    prendi(aHex([s.data[i], s.data[i + 1], s.data[i + 2]]));
  };

  private async carica(percorsi: string[], lato: number) {
    const mio = ++this.giro;
    this.viste = [];
    this.senzaVista = false;
    for (const p of percorsi) {
      try {
        const r = await invoke<Vista[]>('anteprime', { percorso: p, lato });
        if (mio !== this.giro) return;
        if (r.length) {
          this.viste = r;
          return;
        }
      } catch {
        // l'anteprima è solo un aiuto: se manca non è un errore
      }
    }
    if (mio === this.giro) this.senzaVista = true;
  }

  /** Da chiamare una volta dalla pagina: lo zoom torna al 100% cambiando file o strumento. */
  effettoZoom() {
    $effect(() => {
      void progetto.scelto;
      void strumenti.aperto;
      this.zoom = 1;
    });
  }

  /** Da chiamare una volta dalla pagina, per ultimo: la copertina dal vivo e le immagini al centro. */
  effetti() {
    $effect(() => {
      if (!this.dalVivo) {
        this.vivo = null;
        this.vivoErrore = '';
        return;
      }
      void JSON.stringify(strumenti.scelte);
      void progetto.scelto;
      clearTimeout(this.vivoAttesa);
      this.vivoAttesa = setTimeout(this.aggiornaVivo, 200);
      return () => clearTimeout(this.vivoAttesa);
    });
    $effect(() => {
      const e = operazioni.esito;
      if (e?.stato === 'ok') this.carica(e.anteprima ? [e.anteprima] : [e.uscita, e.cartella], e.anteprima ? 1200 : 360);
      else if (e?.stato === 'lavoro' || e?.stato === 'errore') this.viste = [];
      else if (progetto.scelto) this.carica([progetto.scelto], 900);
      else this.viste = [];
    });
  }
}

export const anteprima = new Anteprima();
