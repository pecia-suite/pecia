// Gli strumenti: l'elenco per moduli, quello aperto nel pannello destro con le sue opzioni,
// le scelte ricordate e la scheda del libro.
import { tick, untrack } from 'svelte';
import { invoke } from '@tauri-apps/api/core';
import type { Spec } from '../Opzioni.svelte';
import { pulita } from '../comune';
import { componenti } from '../componenti.svelte';
import { impostazioni } from './impostazioni.svelte';
import { progetto } from './progetto.svelte';

// Strumenti per modulo, con i profili per cui stanno in primo piano (tabella di docs/04_STRUMENTI.md).
// Gli altri moduli arrivano nelle tappe successive.
// componente: lo strumento ha bisogno di un componente facoltativo (Impostazioni › Componenti)
export type VoceStrumento = { id: string; nome: string; aiuto: string; per: string[]; componente?: string };
const tutti = ['autore', 'editore', 'grafico'];

// per ogni strumento: la sua opzione → il campo della scheda
const uguali = (...k: string[]) => Object.fromEntries(k.map((x) => [x, x]));
const STAMPA = ['stampa', 'legatura', 'aletta', 'formato', 'formato_altro', 'pagine', 'carta', 'spessore'];
const CAMPI_DI: Record<string, Record<string, string>> = {
  copertina: uguali('titolo', 'sottotitolo', 'autore', 'curatori', 'editore', 'collana', 'numero', 'isbn', 'prezzo', ...STAMPA),
  gabarit: uguali(...STAMPA),
  ebook: { ...uguali('titolo', 'sottotitolo', 'autore', 'editore', 'lingua'), isbn: 'isbn_ebook' },
};

const chiaveDi = (id: string, sp: Spec, file: string | null) => id + '\n' + (sp.dipende_dal_file ? (file ?? '') : '');

class Strumenti {
  moduli = $derived.by<{ titolo: string; strumenti: VoceStrumento[] }[]>(() => {
    const t = impostazioni.t;
    return [
      {
        titolo: t.modulo_libro,
        strumenti: [{ id: 'scheda', nome: t.s_scheda, aiuto: t.s_scheda_aiuto, per: tutti }],
      },
      {
        titolo: t.modulo_testo,
        strumenti: [
          { id: 'pulisci', nome: t.s_pulisci, aiuto: t.s_pulisci_aiuto, per: tutti },
          { id: 'conta_parole', nome: t.s_conta, aiuto: t.s_conta_aiuto, per: tutti },
          { id: 'confronta', nome: t.s_confronta, aiuto: t.s_confronta_aiuto, per: ['editore'] },
          { id: 'correzioni', nome: t.s_correzioni, aiuto: t.s_correzioni_aiuto, per: ['editore', 'grafico'] },
          { id: 'indice', nome: t.s_indice, aiuto: t.s_indice_aiuto, per: ['editore', 'grafico'] },
        ],
      },
      {
        titolo: t.modulo_stampa,
        strumenti: [
          { id: 'controlla_pdf', nome: t.s_controlla, aiuto: t.s_controlla_aiuto, per: ['editore', 'grafico'] },
          { id: 'gabarit', nome: t.s_gabarit, aiuto: t.s_gabarit_aiuto, per: tutti },
          { id: 'ebook', nome: t.s_ebook, aiuto: t.s_ebook_aiuto, per: tutti },
        ],
      },
      {
        titolo: t.modulo_copertina,
        strumenti: [
          { id: 'copertina', nome: t.s_copertina, aiuto: t.s_copertina_aiuto, per: tutti },
          { id: 'modifica_copertina', nome: t.s_modifica_copertina, aiuto: t.s_modifica_copertina_aiuto, per: tutti },
          { id: 'miniatura', nome: t.s_miniatura, aiuto: t.s_miniatura_aiuto, per: tutti },
          { id: 'palette', nome: t.s_palette, aiuto: t.s_palette_aiuto, per: ['editore', 'grafico'] },
        ],
      },
      {
        titolo: t.modulo_immagini,
        strumenti: [
          { id: 'prepara_immagini', nome: t.s_immagini, aiuto: t.s_immagini_aiuto, per: tutti },
          { id: 'esporta_social', nome: t.s_social, aiuto: t.s_social_aiuto, per: tutti },
        ],
      },
      {
        titolo: t.modulo_mockup,
        strumenti: [
          { id: 'mockup', nome: t.s_mockup2d, aiuto: t.s_mockup2d_aiuto, per: tutti },
          { id: 'copertina_3d', nome: t.s_copertina3d, aiuto: t.s_copertina3d_aiuto, per: tutti, componente: 'blender' },
        ],
      },
    ];
  });
  elenco = $derived(this.moduli.flatMap((m) => m.strumenti));
  nomeDi = (id: string) => this.elenco.find((x) => x.id === id)?.nome ?? id;
  /** il nome nella lingua di adesso; `riserva` se lo strumento non è nell'elenco (per esempio un nome salvato) */
  nomeOra = (id: string, riserva: string) => this.elenco.find((x) => x.id === id)?.nome ?? riserva;

  // Strumento aperto nel pannello destro: le sue opzioni vengono lette dallo script (`--spec`).
  aperto = $state<{ id: string; nome: string } | null>(null);
  spec = $state<Spec | null>(null);
  errore = $state('');
  carico = $state(false);
  scelte = $state<Record<string, string>>({});
  // per gli strumenti che propongono le opzioni dal file (titolo, formato, immagini): di quale file sono
  private specDi: string | null = null;

  // ---- la scheda del libro: titolo, autore, formato, carta… in un posto solo, salvata nel progetto.
  // Gli strumenti partono da lì: i valori della scheda diventano i loro valori proposti (vince sul file scelto).
  scheda = $state<Record<string, string>>({});
  private specScheda: Spec | null = null;
  // Cambiando la scheda, le scelte ricordate degli strumenti che avevano il valore di prima prendono quello nuovo;
  // quello che hai cambiato dentro uno strumento resta.
  schedaPrima: Record<string, string> = {};

  // Modifica copertina: lo stesso pannello di Crea copertina, con le scelte salvate accanto alla copertina
  // di prima; il file di partenza è quello della sua cartella, non quello scelto nella libreria
  inModifica = $state<{ file: string | null } | null>(null);
  fileInUso = $derived(this.inModifica ? this.inModifica.file : progetto.scelto);

  // il componente che serve allo strumento aperto (se ne serve uno)
  private componenteDi = (id: string | undefined) => this.elenco.find((x) => x.id === id)?.componente;
  componenteAperto = $derived(this.componenteDi(this.aperto?.id));
  componenteManca = $derived(!!this.componenteAperto && componenti.stati[this.componenteAperto]?.stato !== 'trovato');
  private mancavaPrima = false;

  // ---- le scelte di ogni strumento restano nel progetto: riaprendo lo strumento si ritrovano.
  // Per gli strumenti che propongono le opzioni dal file (Crea copertina) le scelte sono per file.
  // Si ricorda solo quello che è stato cambiato: aprire uno strumento non modifica il progetto.
  memoria = $state<Record<string, Record<string, string>>>({});
  private chiaveAperta: string | null = null;
  private iniziali: string | null = null;
  private cambiate = false;

  /** Mette i valori della scheda come valori proposti dello strumento (solo quelli validi per i suoi menu). */
  private conScheda(id: string, sp: Spec): Spec {
    const campi = CAMPI_DI[id];
    if (!campi) return sp;
    const s = progetto.piena(pulita($state.snapshot(this.scheda)));
    for (const r of sp.schede ? sp.schede.flatMap((x) => x.righe) : (sp.righe ?? [])) {
      const v = r.chiave && campi[r.chiave] ? s[campi[r.chiave]] : '';
      if (!v) continue;
      if (r.tipo === 'campo' || (r.tipo === 'popup' && r.voci?.some(([k]) => k === v))) r.predefinito = v;
    }
    return sp;
  }
  /** Nella scheda, le pagine lette dall'interno compaiono in grigio nel campo, con da dove vengono. */
  private conPagine(sp: Spec): Spec {
    const i = progetto.internoPdf;
    if (!i) return sp;
    const c: Spec = JSON.parse(JSON.stringify(sp));
    for (const r of c.schede ? c.schede.flatMap((x) => x.righe) : (c.righe ?? [])) {
      if (r.chiave !== 'pagine') continue;
      r.suggerimento = String(progetto.pagineDi[i.percorso]);
      r.aiuto = impostazioni.t.pagine_dal_pdf.replace('{nome}', i.nome);
      r.aiuto_visibile = true;
    }
    return c;
  }
  private apriScheda = async (nome: string) => {
    this.inModifica = null;
    this.chiaveAperta = null;
    this.iniziali = null;
    this.aperto = { id: 'scheda', nome };
    this.spec = null;
    this.errore = '';
    this.scelte = {};
    this.carico = true;
    try {
      this.specScheda ??= await invoke<Spec>('opzioni_scheda');
      this.spec = this.conPagine(this.specScheda);
    } catch (e) {
      this.errore = String(e);
    } finally {
      this.carico = false;
    }
  };

  private apriModifica = async (nome: string) => {
    this.chiaveAperta = null;
    this.iniziali = null;
    this.aperto = { id: 'copertina', nome };
    this.spec = null;
    this.errore = '';
    this.scelte = {};
    this.inModifica = null;
    if (!progetto.scelto) {
      this.errore = impostazioni.t.modifica_scegli;
      return;
    }
    this.carico = true;
    try {
      const r = await invoke<{ file: string; scelte: Record<string, string> }>('riapri_copertina', { percorso: progetto.scelto });
      const f = r.file || null;
      const sp = await invoke<Spec>('leggi_opzioni', { strumento: 'copertina', file: f });
      this.chiaveAperta = null;
      this.inModifica = { file: f };
      this.scelte = r.scelte;
      this.spec = { ...sp, bottone: impostazioni.t.modifica_bottone };
    } catch (e) {
      this.errore = String(e);
    } finally {
      this.carico = false;
    }
  };

  apri = async (s: { id?: string; nome: string }) => {
    if (!s.id) return;
    const comp = this.componenteDi(s.id);
    if (comp) await componenti.aggiorna(comp);
    if (s.id === 'modifica_copertina') return this.apriModifica(s.nome);
    if (s.id === 'scheda') return this.apriScheda(s.nome);
    // passando da uno strumento all'altro (riga della libreria, pillola) le scelte di quello di prima non si
    // ricordano più: altrimenti lo svuotare del pannello qui sotto le cancellerebbe
    this.chiaveAperta = null;
    this.iniziali = null;
    this.inModifica = null;
    this.aperto = { id: s.id, nome: s.nome };
    this.spec = null;
    this.errore = '';
    this.scelte = {};
    this.carico = true;
    try {
      const f = progetto.scelto;
      const sp = this.conScheda(s.id, await invoke<Spec>('leggi_opzioni', { strumento: s.id, file: f }));
      this.specDi = f;
      // il pannello deve essere già sullo schermo quando si leggono i valori di partenza: è lui che mette
      // i predefiniti, e con «Carico…» ancora visibile si ricorderebbero come scelte cambiate (progetto «Modificato»)
      this.carico = false;
      await this.mostra(s.id, sp, f, {});
    } catch (e) {
      this.errore = String(e);
    } finally {
      this.carico = false;
    }
  };

  apriPerNome = async (id: string) => {
    const s = this.elenco.find((x) => x.id === id);
    if (s) await this.apri(s);
  };

  private async mostra(id: string, sp: Spec, file: string | null, base: Record<string, string>) {
    const k = chiaveDi(id, sp, file);
    this.chiaveAperta = null;
    const ricordate = untrack(() => this.memoria[k]);
    this.scelte = ricordate ? { ...$state.snapshot(ricordate) } : base;
    this.spec = sp;
    await tick(); // il pannello mette i valori di partenza che mancano
    this.iniziali = JSON.stringify($state.snapshot(this.scelte));
    this.cambiate = false;
    this.chiaveAperta = k;
  }

  chiudi = () => {
    this.chiaveAperta = null;
    this.iniziali = null;
    this.inModifica = null;
    this.aperto = null;
    this.spec = null;
    this.errore = '';
  };

  // se cambia il file scelto, le opzioni proposte dal file (titolo, formato, immagini) si rileggono;
  // quello che hai già scritto o scelto resta, cambiano solo i valori proposti che non avevi toccato
  private async riapri() {
    if (!this.aperto || !this.spec) return;
    const vecchie = this.spec.schede ? this.spec.schede.flatMap((x) => x.righe) : (this.spec.righe ?? []);
    const proposti = new Map(vecchie.filter((r) => r.chiave).map((r) => [r.chiave!, String(r.predefinito ?? '')]));
    const tieni: Record<string, string> = {};
    for (const [k, v] of Object.entries($state.snapshot(this.scelte))) {
      // i ruoli delle immagini dipendono dal file: si ripropongono sempre
      const ruolo = /^img\d+$/.test(k) && !vecchie.some((r) => r.chiave === k && r.slot);
      if (!ruolo && (!proposti.has(k) || proposti.get(k) !== v)) tieni[k] = v;
    }
    const f = progetto.scelto;
    this.specDi = f;
    // intanto si può passare a un altro strumento (riga della libreria): la risposta allora non serve più
    const strumento = this.aperto;
    try {
      const nuova = this.conScheda(strumento.id, await invoke<Spec>('leggi_opzioni', { strumento: strumento.id, file: f }));
      if (f !== progetto.scelto || this.aperto !== strumento) return;
      await this.mostra(strumento.id, nuova, f, tieni);
    } catch (e) {
      if (this.aperto === strumento) this.errore = String(e);
    }
  }

  /** Da chiamare una volta dalla pagina: la scheda del libro, i componenti e le scelte da ricordare. */
  effetti() {
    $effect(() => {
      const ora = progetto.piena(pulita(JSON.parse(JSON.stringify(this.scheda))));
      untrack(() => {
        const prima = this.schedaPrima;
        this.schedaPrima = ora;
        for (const [k, sc] of Object.entries(this.memoria)) {
          const campi = CAMPI_DI[k.slice(0, k.indexOf('\n'))] ?? {};
          for (const [chiave, campo] of Object.entries(campi)) {
            const vecchio = prima[campo] ?? '';
            if (ora[campo] && ora[campo] !== vecchio && (sc[chiave] ?? '') === vecchio) sc[chiave] = ora[campo];
          }
        }
      });
    });
    // appena il componente è pronto, lo strumento mostra le sue opzioni
    $effect(() => {
      const manca = this.componenteManca;
      if (this.mancavaPrima && !manca && this.aperto) untrack(() => this.aperto && !this.spec && this.apri(this.aperto));
      this.mancavaPrima = manca;
    });
    $effect(() => {
      const j = JSON.stringify(this.scelte);
      const k = this.chiaveAperta;
      if (!k || this.inModifica || this.iniziali === null) return;
      untrack(() => {
        if (j === this.iniziali && !this.cambiate) return;
        this.cambiate = true;
        this.memoria[k] = JSON.parse(j);
      });
    });
  }

  /** Da chiamare dopo gli effetti di progetto: rilegge le opzioni quando cambia il file scelto. */
  effettoRiapri() {
    $effect(() => {
      const f = progetto.scelto;
      if (this.aperto && this.spec?.dipende_dal_file && !this.inModifica && f !== this.specDi && !this.carico) this.riapri();
    });
  }
}

export const strumenti = new Strumenti();
