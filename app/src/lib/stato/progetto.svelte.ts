// Il progetto («….pecia»): la libreria del libro con i suoi ruoli, la sessione, il salvataggio.
// Senza progetto la finestra è «Senza titolo».
import { invoke } from '@tauri-apps/api/core';
import { getCurrentWindow } from '@tauri-apps/api/window';
import { open as scegliFile, save as scegliDove } from '@tauri-apps/plugin-dialog';
import { conferma } from './conferma.svelte';
import { revealItemInDir } from '@tauri-apps/plugin-opener';
import { type Voce, conGenitori, ordina } from '../Libreria.svelte';
import { VUOTO, type StatoLavoro, chiaveEsito, pulita, firmaDi, cartellaDi } from '../comune';
import { impostazioni } from './impostazioni.svelte';
import { strumenti } from './strumenti.svelte';
import { operazioni } from './operazioni.svelte';
import { menu } from './menu.svelte';

/** «Un file non si trova» o «3 file non si trovano»: la frase giusta per il numero. */
function quanti(n: number, chiave: 'fissati_mancanti' | 'libreria_mancanti' | 'progetto_mancanti' | 'ruoli_incerti') {
  const t = impostazioni.t;
  return n === 1 ? t[`${chiave}_1`] : t[chiave].replace('{n}', String(n));
}

const estensioni = ['docx', 'doc', 'odt', 'rtf', 'pdf', 'png', 'jpg', 'jpeg', 'tif', 'tiff', 'txt', 'idml', 'pecia'];

const voci = (percorsi: string[], cartellaDi: Record<string, string> = {}, ruoloDi: Record<string, string> = {}, daConfermare: string[] = []) =>
  percorsi.map((p) => ({
    percorso: p,
    nome: p.split('/').pop() ?? p,
    cartella: cartellaDi[p] ?? '',
    ruolo: ruoloDi[p] ?? '',
    incerto: daConfermare.includes(p),
  }));

type Risposta = 'salva' | 'non' | 'annulla';

class Progetto {
  // ---- libreria
  libreria = $state<Voce[]>([]);
  // le cartelle della libreria (del progetto, non del disco), anche quelle vuote
  cartelle = $state<string[]>([]);
  // i file «sempre disponibili»: nelle impostazioni, uguali in ogni progetto, non segnano «Modificato»
  fissati = $state<Voce[]>([]);
  private fissatiLetti = false;
  scelto = $state<string | null>(null);
  trascino = $state(false);
  avviso = $state('');
  voceScelta = $derived(this.libreria.find((v) => v.percorso === this.scelto) ?? this.fissati.find((v) => v.percorso === this.scelto));

  // ---- il ruolo di ogni file (manoscritto, interno, copertina…): Pecia lo propone appena il file entra; se non è
  // sicura lo segna «da confermare» e lo chiede con l'icona-menu nella libreria. Legge anche le pagine dei PDF
  // (non si salvano: si rileggono quando il progetto si apre).
  pagineDi = $state<Record<string, number>>({});
  // l'interno impaginato attuale: l'ultimo PDF con quel ruolo di cui si conoscono le pagine
  internoPdf = $derived([...this.libreria].reverse().find((v) => v.ruolo === 'interno' && this.pagineDi[v.percorso]));

  // ---- il file di progetto
  percorso = $state<string | null>(null);
  // quello che c'è adesso: libreria, file scelto, strumento aperto, scelte ricordate, risultati
  statoAttuale = $derived.by<StatoLavoro>(() => ({
    libreria: this.libreria.map((v) => v.percorso),
    cartelle: [...this.cartelle],
    cartella_di: Object.fromEntries(this.libreria.filter((v) => v.cartella).map((v) => [v.percorso, v.cartella])),
    ruolo_di: Object.fromEntries(this.libreria.filter((v) => v.ruolo).map((v) => [v.percorso, v.ruolo as string])),
    da_confermare: this.libreria.filter((v) => v.ruolo && v.incerto).map((v) => v.percorso),
    scelto: this.scelto ?? '',
    aperto: strumenti.aperto && !strumenti.inModifica ? strumenti.aperto.id : '',
    scelte: Object.entries(strumenti.memoria).map(([k, v]) => {
      const i = k.indexOf('\n');
      return { strumento: k.slice(0, i), file: k.slice(i + 1), scelte: { ...v } };
    }),
    // i risultati dei file sempre disponibili non fanno parte del progetto
    esiti: Object.entries(operazioni.esiti).flatMap(([k, e]) => {
      const file = k.slice(0, k.indexOf('\n'));
      if (e.stato !== 'ok' || (file && !this.libreria.some((v) => v.percorso === file))) return [];
      const { stato: _, ...resto } = e;
      return [{ file, ...resto }];
    }),
    scheda: pulita(strumenti.scheda),
  }));
  private salvatoStato: StatoLavoro = VUOTO;
  private salvato = $state(firmaDi(VUOTO));
  modificato = $derived(firmaDi(this.statoAttuale) !== this.salvato);
  nome = $derived(this.percorso ? (this.percorso.split('/').pop() ?? '').replace(/\.pecia$/i, '') : impostazioni.t.senza_titolo);

  private sessioneLetta = false;
  // la domanda «Salvare le modifiche?»
  domanda = $state<((r: Risposta) => void) | null>(null);
  autoSalvato = $state('');

  private mettiInLibreria(p: string, cartella = '') {
    // un file già sempre disponibile non entra anche nel progetto
    if (this.fissati.some((v) => v.percorso === p)) {
      this.scelto = p;
      return;
    }
    if (!this.libreria.some((v) => v.percorso === p)) this.libreria.push({ percorso: p, nome: p.split('/').pop() ?? p, cartella });
    this.scelto = p;
  }
  private async riconosci() {
    const da = this.libreria.filter((v) => !v.ruolo || (v.percorso.toLowerCase().endsWith('.pdf') && !(v.percorso in this.pagineDi)));
    if (!da.length) return;
    // aprire un progetto di prima (senza ruoli) non lo segna «Modificato»: i ruoli proposti sono sempre gli stessi
    const pulito = !this.modificato;
    type R = { percorso: string; ruolo: string; incerto: boolean; pagine: number };
    const r = await invoke<R[]>('riconosci_file', { percorsi: da.map((v) => v.percorso) }).catch(() => [] as R[]);
    let incerti = 0;
    for (const x of r) {
      if (x.pagine) this.pagineDi[x.percorso] = x.pagine;
      const v = this.libreria.find((y) => y.percorso === x.percorso);
      if (v && !v.ruolo) {
        v.ruolo = x.ruolo;
        v.incerto = x.incerto;
        if (x.incerto) incerti++;
      }
    }
    if (pulito) this.segnaSalvato(JSON.parse(JSON.stringify(this.statoAttuale)));
    if (incerti) this.avviso = quanti(incerti, 'ruoli_incerti');
  }
  /** la scheda con le pagine lette dall'interno, se non le hai scritte tu */
  piena = (s: Record<string, string>): Record<string, string> => {
    const i = this.internoPdf;
    return !s.pagine && i ? { ...s, pagine: String(this.pagineDi[i.percorso]) } : s;
  };

  // un percorso che è una cartella entra con tutti i suoi file (anche nelle sottocartelle); nella libreria
  // nascono le cartelle che rispecchiano quelle del disco («esempi», «esempi/capitoli»…)
  aggiungi = async (percorsi: string[]) => {
    const t = impostazioni.t;
    this.avviso = '';
    for (const p of percorsi) {
      const cartella = await invoke<{ file: string[]; troncata: boolean } | null>('elenca_cartella', { percorso: p }).catch(() => null);
      if (cartella) {
        if (!cartella.file.length) this.avviso = t.cartella_vuota;
        else if (cartella.troncata) this.avviso = t.cartella_grande;
        const radice = p.replace(/\/+$/, '');
        const nomeRadice = radice.split('/').pop() ?? '';
        const nuove: string[] = [];
        for (const f of cartella.file) {
          const parti = f.slice(radice.length + 1).split('/').slice(0, -1);
          const c = [nomeRadice, ...parti].filter(Boolean).join('/');
          if (!this.libreria.some((v) => v.percorso === f)) nuove.push(...conGenitori(c));
          this.mettiInLibreria(f, c);
        }
        if (nuove.length) this.cartelle = ordina([...this.cartelle, ...nuove]);
        continue;
      }
      const nome = p.split('/').pop() ?? p;
      const est = nome.split('.').pop()?.toLowerCase() ?? '';
      if (!estensioni.includes(est)) {
        this.avviso = t.formato_non_ammesso;
        continue;
      }
      this.mettiInLibreria(p);
    }
    await this.riconosci();
  };
  scegliDalMac = async () => {
    const r = await scegliFile({ multiple: true, filters: [{ name: 'Pecia', extensions: estensioni }] });
    if (r) this.aggiungi(Array.isArray(r) ? r : [r]);
  };
  scegliCartella = async () => {
    const r = await scegliFile({ directory: true, multiple: false });
    if (typeof r === 'string') await this.aggiungi([r]);
  };
  /** Toglie un file dalla libreria (non dal disco). Se ha operazioni, prima chiede: escono dal progetto e non si
   *  recuperano con ⌘Z. */
  togli = async (p: string) => {
    const n = operazioni.perFile[p]?.length ?? 0;
    if (n) {
      const t = impostazioni.t;
      const nome = p.split('/').pop() ?? p;
      const si = await conferma.chiedi({
        titolo: t.rimuovi_domanda.replace('{nome}', nome),
        testo: t.rimuovi_aiuto.replace('{n}', String(n)),
        si: t.menu.rimuovi,
        no: t.annulla,
      });
      if (!si) return;
    }
    this.libreria = this.libreria.filter((v) => v.percorso !== p);
    for (const k of Object.keys(operazioni.esiti)) if (k.startsWith(p + '\n')) delete operazioni.esiti[k];
    if (this.scelto === p) this.scelto = this.libreria[0]?.percorso ?? null;
  };
  rimuoviScelto = () => {
    if (!this.scelto) return;
    if (this.fissati.some((v) => v.percorso === this.scelto)) {
      this.fissati = this.fissati.filter((v) => v.percorso !== this.scelto);
      this.scelto = this.libreria[0]?.percorso ?? null;
    } else this.togli(this.scelto);
  };

  leggiFissati = async () => {
    try {
      const r = await invoke<{ fissati: string[]; mancanti: string[] }>('leggi_fissati');
      this.fissati = voci(r.fissati);
      if (r.mancanti.length) this.avviso = quanti(r.mancanti.length, 'fissati_mancanti');
    } catch {
      // senza impostazioni non ci sono fissati
    }
    this.fissatiLetti = true;
  };

  private segnaSalvato(st: StatoLavoro) {
    this.salvatoStato = st;
    this.salvato = firmaDi(st);
  }

  /** Rimette il lavoro com'era: libreria, file scelto, scelte, risultati e lo strumento che era aperto. */
  private async applica(st: StatoLavoro) {
    strumenti.chiudi();
    this.libreria = voci(st.libreria, st.cartella_di ?? {}, st.ruolo_di ?? {}, st.da_confermare ?? []);
    this.cartelle = ordina(st.cartelle ?? []);
    this.scelto = st.scelto || this.libreria[0]?.percorso || null;
    strumenti.memoria = Object.fromEntries(st.scelte.map((x) => [x.strumento + '\n' + x.file, { ...x.scelte }]));
    strumenti.scheda = { ...(st.scheda ?? {}) };
    strumenti.schedaPrima = pulita(strumenti.scheda);
    // i progetti di prima hanno un risultato per file: la chiave nuova si fa con il suo strumento
    operazioni.esiti = Object.fromEntries(st.esiti.map(({ file, ...e }) => [chiaveEsito(file, e.strumento), { stato: 'ok' as const, ...e }]));
    operazioni.senzaFileDi = st.esiti.find((e) => !e.file)?.nome ?? '';
    await strumenti.apriPerNome(st.aperto);
    this.riconosci();
    operazioni.aggiornaDate();
  }

  leggiSessione = async () => {
    try {
      const l = await invoke<{ stato: StatoLavoro; mancanti: number; progetto: string }>('leggi_sessione');
      if (l.progetto) {
        try {
          const pr = await invoke<{ percorso: string; stato: StatoLavoro }>('apri_progetto', { percorso: l.progetto });
          this.percorso = pr.percorso;
          this.segnaSalvato(pr.stato);
        } catch {
          // il progetto non si apre più: si riparte senza titolo, con il lavoro com'era
        }
      }
      await this.applica(l.stato);
      if (l.mancanti) this.avviso = quanti(Number(l.mancanti), 'libreria_mancanti');
    } catch {
      // senza sessione si parte da vuoto
    }
    this.sessioneLetta = true;
  };

  // la domanda «Salvare le modifiche?»: risponde true se si può andare avanti
  private async chiediSeSalvare(): Promise<boolean> {
    if (!this.modificato) return true;
    const r = await new Promise<Risposta>((ok) => (this.domanda = ok));
    this.domanda = null;
    if (r === 'salva') return this.salva(false);
    return r === 'non';
  }
  rispondi = (r: Risposta) => {
    this.domanda?.(r);
  };

  /** chiudere la finestra o uscire: prima si chiede se salvare. false = si resta */
  primaDiChiudere = async (): Promise<boolean> => {
    if (this.domanda) return false;
    if (!this.modificato) return true;
    const prima = this.salvato;
    if (!(await this.chiediSeSalvare())) return false;
    // «Non salvare»: la prossima volta si riparte dall'ultimo salvataggio
    this.sessioneLetta = false;
    if (this.salvato === prima) await invoke('salva_sessione', { stato: this.salvatoStato, progetto: this.percorso }).catch(() => {});
    return true;
  };

  salva = async (conNome: boolean): Promise<boolean> => {
    let dove = this.percorso;
    if (!dove || conNome) {
      // si propone la cartella del progetto, o quella del primo file della libreria
      const base = this.percorso ? cartellaDi(this.percorso) : this.libreria[0] ? cartellaDi(this.libreria[0].percorso) : '';
      const r = await scegliDove({
        defaultPath: (base ? base + '/' : '') + this.nome + '.pecia',
        filters: [{ name: impostazioni.t.progetto_filtro, extensions: ['pecia'] }],
      });
      if (!r) return false;
      dove = r;
    }
    try {
      const stato = $state.snapshot(this.statoAttuale) as StatoLavoro;
      this.percorso = await invoke<string>('salva_progetto', { percorso: dove, stato });
      this.segnaSalvato(stato);
      menu.aggiorna();
      return true;
    } catch (e) {
      this.avviso = String(e);
      return false;
    }
  };
  nuovo = async () => {
    if (!(await this.chiediSeSalvare())) return;
    this.avviso = '';
    this.percorso = null;
    this.segnaSalvato(VUOTO);
    await this.applica(VUOTO);
  };
  apri = async (percorso?: string) => {
    if (!percorso) {
      const r = await scegliFile({ multiple: false, filters: [{ name: impostazioni.t.progetto_filtro, extensions: ['pecia'] }] });
      if (typeof r !== 'string') return;
      percorso = r;
    }
    if (percorso === this.percorso && !this.modificato) return;
    if (!(await this.chiediSeSalvare())) return;
    try {
      const pr = await invoke<{ percorso: string; stato: StatoLavoro; mancanti: string[] }>('apri_progetto', { percorso });
      this.avviso = '';
      this.percorso = pr.percorso;
      this.segnaSalvato(pr.stato);
      await this.applica(pr.stato);
      if (pr.mancanti.length) this.avviso = quanti(pr.mancanti.length, 'progetto_mancanti');
    } catch (e) {
      this.avviso = String(e);
    }
    menu.aggiorna();
  };

  // «Raccogli i file…»: serve un progetto salvato (si chiede come sempre), poi una cartella dove mettere la raccolta
  raccogli = async () => {
    const t = impostazioni.t;
    if (!this.libreria.length) {
      this.avviso = t.raccogli_vuoto;
      return;
    }
    if (!this.percorso ? !(await this.salva(false)) : !(await this.chiediSeSalvare())) return;
    if (!this.percorso) return;
    const dest = await scegliFile({ directory: true, multiple: false, defaultPath: cartellaDi(this.percorso), title: t.raccogli_titolo });
    if (typeof dest !== 'string') return;
    this.avviso = t.raccogli_in_corso;
    try {
      const stato = $state.snapshot(this.statoAttuale) as StatoLavoro;
      const r = await invoke<{ cartella: string; progetto: string; file: number; byte: number }>('raccogli_file', { progetto: this.percorso, stato, destinazione: dest });
      this.avviso = '';
      const mb = r.byte < 1e6 ? `${Math.max(1, Math.round(r.byte / 1e3))} KB` : `${(r.byte / 1e6).toLocaleString(impostazioni.imp.lingua || undefined, { maximumFractionDigits: 1 })} MB`;
      const testo = t.raccogli_fatto.replace('{n}', String(r.file)).replace('{mb}', mb).replace('{cartella}', r.cartella.split('/').pop() ?? '');
      if (await conferma.chiedi({ titolo: t.raccogli_titolo, testo, si: t.raccogli_mostra, no: t.chiudi })) revealItemInDir(r.progetto);
    } catch (e) {
      this.avviso = String(e);
    }
  };

  /** Da chiamare una volta dalla pagina: fissati, sessione, salvataggio automatico e titolo. */
  effetti() {
    $effect(() => {
      const f = this.fissati.map((v) => v.percorso);
      if (this.fissatiLetti) invoke('salva_fissati', { fissati: f }).catch(() => {});
    });
    // la sessione (tutto il lavoro e il progetto aperto) si ricorda a ogni cambio, anche se l'app si chiude male:
    // il lavoro non salvato si ritrova, con il segno «Modificato»
    $effect(() => {
      const stato = this.statoAttuale;
      const pr = this.percorso;
      if (this.sessioneLetta) invoke('salva_sessione', { stato, progetto: pr }).catch(() => {});
    });
    // salvataggio automatico: solo per un progetto già salvato una volta (senza titolo non si sceglie un posto da soli).
    // Parte quando il progetto risulta modificato e scatta dopo l'intervallo delle impostazioni (vuoto = 2 minuti, 0 = mai).
    $effect(() => {
      const a = impostazioni.imp.autosalvataggio;
      const minuti = a === '' ? 2 : Number(a);
      if (!this.percorso || !this.modificato || !(minuti > 0) || this.domanda) return;
      const timer = setTimeout(async () => {
        if (await this.salva(false)) {
          this.autoSalvato = new Date().toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
        }
      }, minuti * 60_000);
      return () => clearTimeout(timer);
    });
    // «Salvato automaticamente alle 10:42» resta finché non cambia qualcosa
    $effect(() => {
      if (this.modificato) this.autoSalvato = '';
    });
    // il nome del progetto anche nel titolo della finestra (menu Finestra, Mission Control)
    $effect(() => {
      getCurrentWindow()
        .setTitle(`${this.nome}${this.modificato ? ' — ' + impostazioni.t.modificato : ''} · Pecia`)
        .catch(() => {});
    });
  }
}

export const progetto = new Progetto();
