// Le operazioni: i lavori in corso con il loro avanzamento, i risultati (le righe sotto ogni file),
// quando una è «da rifare» e «Aggiorna tutto».
import { tick } from 'svelte';
import { invoke } from '@tauri-apps/api/core';
import { listen } from '@tauri-apps/api/event';
import { getCurrentWindow } from '@tauri-apps/api/window';
import type { Operazione } from '../Libreria.svelte';
import type { Lavoro } from '../lavori';
import { SENZA, type Esito, chiaveEsito, firmaScelte } from '../comune';
import { strumenti } from './strumenti.svelte';
import { progetto } from './progetto.svelte';
import { impostazioni } from './impostazioni.svelte';
import { conferma } from './conferma.svelte';

// La barra resta almeno MINIMO ms e chiude con un breve «Fatto»: anche i lavori veloci non lampeggiano.
const MINIMO = 400;
const FATTO_PER = 900;
// «Fermato» resta un po' di più: è una notizia, non una conferma
const FERMATO_PER = 4000;
let contatore = 0;

class Operazioni {
  // i risultati, uno per file e strumento (le «operazioni» sotto ogni fonte): chiave «file\nstrumento»
  esiti = $state<Record<string, Esito>>({});
  senzaFileDi = $state('');
  // ---- avanzamento: per ogni file al lavoro, a che punto è lo script (evento «strumento» dal nucleo).
  lavori = $state<Record<string, Lavoro>>({});
  lavoroQui = $derived(this.lavori[progetto.scelto ?? SENZA]);
  // un lavoro alla volta per file
  inLavoro = $derived(!!this.lavori[progetto.scelto ?? SENZA] && !this.lavori[progetto.scelto ?? SENZA].finito);
  lavoroNelPannello = $derived(this.lavoroQui && this.lavoroQui.strumento === strumenti.aperto?.id ? this.lavoroQui : undefined);
  percentoDi = (l: Lavoro) => (l.passo && l.passo.totale > 0 ? Math.min(100, Math.floor((l.passo.fatto / l.passo.totale) * 100)) : null);

  // al centro il risultato dello strumento aperto sul file scelto; senza strumento aperto, il file
  esito = $derived(strumenti.aperto ? this.esiti[chiaveEsito(progetto.scelto ?? SENZA, strumenti.aperto.id)] : undefined);

  /** ascolta a che punto sono gli script; restituisce come smettere */
  ascolta() {
    const via = listen<{ strumento: string; file: string; fatto: number; totale: number; testo: string }>('strumento', (e) => {
      const p = e.payload;
      for (const l of Object.values(this.lavori)) {
        if (l.strumento === String(p.strumento) && l.inviato === String(p.file ?? '') && !l.finito) {
          l.passo = { fatto: Number(p.fatto) || 0, totale: Number(p.totale) || 0, testo: String(p.testo ?? '') };
        }
      }
    });
    return () => {
      via.then((f) => f());
    };
  }
  // dalla pillola in alto: torna al file e allo strumento che lavora
  tornaAl = async (file: string, l: Lavoro) => {
    progetto.scelto = file === SENZA ? null : file;
    await tick();
    if (strumenti.aperto?.id !== l.strumento) await strumenti.apri({ id: l.strumento, nome: l.nome });
  };

  avvia = async () => {
    const aperto = strumenti.aperto;
    const fileInUso = strumenti.fileInUso;
    if (!aperto || (!fileInUso && !strumenti.spec?.senza_file)) return;
    const file = progetto.scelto ?? SENZA;
    if (!progetto.scelto) this.senzaFileDi = aperto.nome;
    await this.lavora(aperto, file, fileInUso ?? null, $state.snapshot(strumenti.scelte) as Record<string, string>, strumenti.inModifica ? null : progetto.percorso, !strumenti.inModifica);
  };
  // un lavoro: la riga sotto `file`, su `inviato` (il file che va allo script), con le scelte `usate`
  private async lavora(
    quale: { id: string; nome: string },
    file: string,
    inviato: string | null,
    usate: Record<string, string>,
    progettoDelLavoro: string | null,
    conserva: boolean,
  ) {
    const inizio = performance.now();
    const chiave = chiaveEsito(file, quale.id);
    const vecchio = this.esiti[chiave];
    const spenta = vecchio?.spenta;
    const precedente = vecchio?.stato === 'ok' ? { cartella: vecchio.cartella, uscita: vecchio.uscita } : vecchio?.precedente;
    const id = `${Date.now()}-${++contatore}`;
    this.lavori[file] = { id, strumento: quale.id, nome: quale.nome, inviato: inviato ?? '', inizio };
    this.esiti[chiave] = { stato: 'lavoro', precedente, spenta };
    let nuovo: Esito;
    const quando = Date.now();
    try {
      // con un progetto salvato le uscite vanno nella sua cartella «… – Uscite»; senza, accanto al file
      const r = await invoke<{ uscita: string; cartella: string; rapporto: string; anteprima: string }>('esegui_strumento', {
        strumento: quale.id,
        file: inviato,
        scelte: usate,
        progetto: progettoDelLavoro,
        precedente: conserva ? (precedente ?? null) : null,
        lavoro: id,
      });
      nuovo = { stato: 'ok', ...r, strumento: quale.id, nome: quale.nome, quando, scelte: { ...usate }, ...(spenta ? { spenta } : {}) };
    } catch (e) {
      if (String(e) === 'fermato') return this.fermato(file, chiave, vecchio, inizio);
      nuovo = { stato: 'errore', messaggio: String(e), precedente, spenta };
    }
    const resta = MINIMO - (performance.now() - inizio);
    if (resta > 0) await new Promise((r) => setTimeout(r, resta));
    this.esiti[chiave] = nuovo;
    await this.aggiornaDate();
    const l = this.lavori[file];
    if (!l || l.inizio !== inizio) return;
    if (nuovo.stato !== 'ok') {
      delete this.lavori[file];
      return;
    }
    l.finito = true;
    setTimeout(() => {
      if (this.lavori[file]?.inizio === inizio) delete this.lavori[file];
    }, FATTO_PER);
  }

  // ---- «Ferma» per un solo lavoro: il nucleo interrompe lo script e rimette i file com'erano;
  // qui la riga torna com'era prima del lavoro e, per un po', dice «Fermato»
  ferma = (file: string) => {
    const l = this.lavori[file];
    if (l && !l.finito) invoke('ferma_strumento', { lavoro: l.id }).catch(() => {});
  };
  private fermato(file: string, chiave: string, vecchio: Esito | undefined, inizio: number) {
    if (vecchio && vecchio.stato !== 'lavoro') this.esiti[chiave] = vecchio;
    else delete this.esiti[chiave];
    const l = this.lavori[file];
    if (!l || l.inizio !== inizio) return;
    l.finito = true;
    l.fermato = true;
    setTimeout(() => {
      if (this.lavori[file]?.inizio === inizio) delete this.lavori[file];
    }, FERMATO_PER);
  }
  /** i lavori che girano adesso */
  inCorso = $derived(Object.values(this.lavori).filter((l) => !l.finito));
  /** chiudere Pecia mentre lavora: si chiede, poi si fermano i lavori e si aspetta che i file siano a posto */
  primaDiChiudere = async (): Promise<boolean> => {
    if (!this.inCorso.length) return true;
    const t = impostazioni.t;
    const si = await conferma.chiedi({ titolo: t.chiudi_lavoro_titolo, testo: t.chiudi_lavoro_testo, si: t.chiudi_lavoro_si, no: t.chiudi_lavoro_no });
    if (!si) return false;
    if (this.aggiornando) this.aggiornando.fermare = true;
    for (const [file, l] of Object.entries(this.lavori)) if (!l.finito) this.ferma(file);
    // al più qualche secondo: il nucleo rimette i file e risponde
    for (let i = 0; i < 100 && this.inCorso.length; i++) await new Promise((r) => setTimeout(r, 100));
    return true;
  };

  // ---- le operazioni sotto le fonti (struttura del progetto, passo 3): ogni strumento usato su un file è una
  // riga sotto il file, con il suo stato. «Da rifare» quando il file è cambiato dopo il lavoro o quando le scelte
  // ricordate non sono più quelle con cui è stato fatto. Le date dei file si rileggono quando il progetto si apre,
  // dopo ogni lavoro e quando si torna su Pecia (il manoscritto magari è stato corretto in Word).
  private dataDi = $state<Record<string, number>>({});
  aggiornaDate = async () => {
    const percorsi = [...new Set(Object.keys(this.esiti).map((k) => k.slice(0, k.indexOf('\n'))).filter(Boolean))];
    if (!percorsi.length) return;
    const r = await invoke<Record<string, number>>('date_dei_file', { percorsi }).catch(() => ({}) as Record<string, number>);
    this.dataDi = Object.fromEntries(Object.entries(r).map(([p, ms]) => [p, Number(ms) || 0]));
  };
  /** rilegge le date quando si torna su Pecia; restituisce come smettere */
  seguiFinestra() {
    const via = getCurrentWindow().onFocusChanged((e) => {
      if (e.payload) this.aggiornaDate();
    });
    return () => {
      via.then((f) => f());
    };
  }
  /** perché un'operazione è da rifare: 'file', 'scelte', o '' se è aggiornata */
  private perche(file: string, strumento: string, e: Esito): '' | 'file' | 'scelte' {
    if (e.stato !== 'ok') return '';
    if (e.quando && (this.dataDi[file] ?? 0) > e.quando) return 'file';
    const ricordate = strumenti.memoria[strumento + '\n' + file] ?? strumenti.memoria[strumento + '\n'];
    if (ricordate && e.scelte && firmaScelte($state.snapshot(ricordate) as Record<string, string>) !== firmaScelte(e.scelte)) return 'scelte';
    return '';
  }
  /** le righe sotto ogni file della libreria */
  perFile = $derived.by(() => {
    const out: Record<string, Operazione[]> = {};
    for (const [k, e] of Object.entries(this.esiti)) {
      const i = k.indexOf('\n');
      const file = k.slice(0, i);
      const strumento = k.slice(i + 1);
      if (!file) continue;
      const motivo = this.perche(file, strumento, e);
      const stato: Operazione['stato'] = e.stato === 'lavoro' ? 'lavoro' : e.stato === 'errore' ? 'errore' : motivo ? 'da_rifare' : 'aggiornata';
      const l = this.lavori[file];
      const fermata = !!l?.fermato && l.strumento === strumento;
      (out[file] ??= []).push({ strumento, nome: strumenti.nomeOra(strumento, e.stato === 'ok' ? e.nome : strumento), stato, motivo, spenta: !!e.spenta, fermata });
    }
    for (const v of Object.values(out)) v.sort((a, b) => a.nome.localeCompare(b.nome));
    return out;
  });
  // ---- «Aggiorna tutto»: rifà solo le operazioni accese e da rifare, una alla volta
  daAggiornare = $derived(
    Object.entries(this.perFile).flatMap(([file, ops]) =>
      ops.filter((o) => o.stato === 'da_rifare' && !o.spenta).map((o) => ({ file, strumento: o.strumento })),
    ),
  );
  aggiornando = $state<{ n: number; m: number; fermare: boolean } | null>(null);
  aggiornaTutto = async () => {
    if (this.aggiornando) {
      this.aggiornando.fermare = true;
      return;
    }
    const lista = [...this.daAggiornare];
    const diProgetto = progetto.percorso;
    this.aggiornando = { n: 0, m: lista.length, fermare: false };
    for (const { file, strumento } of lista) {
      // se intanto si è cambiato progetto, ci si ferma
      if (this.aggiornando.fermare || progetto.percorso !== diProgetto) break;
      this.aggiornando.n++;
      const e = this.esiti[chiaveEsito(file, strumento)];
      if (!e || e.stato !== 'ok' || (this.lavori[file] && !this.lavori[file].finito)) continue;
      // le scelte di adesso (quelle ricordate); senza, quelle con cui era stata fatta
      const ricordate = strumenti.memoria[strumento + '\n' + file] ?? strumenti.memoria[strumento + '\n'];
      const usate = { ...(ricordate ? ($state.snapshot(ricordate) as Record<string, string>) : e.scelte) };
      await this.lavora({ id: strumento, nome: strumenti.nomeDi(strumento) }, file, file, usate, diProgetto, true);
    }
    this.aggiornando = null;
  };
  occhio = (file: string, strumento: string) => {
    const e = this.esiti[chiaveEsito(file, strumento)];
    if (e) e.spenta = !e.spenta;
  };
  // un clic sulla riga: il file, lo strumento con le sue scelte e il risultato al centro
  apri = async (file: string, strumento: string) => {
    this.aggiornaDate();
    progetto.scelto = file;
    await tick();
    if (strumenti.aperto?.id !== strumento || strumenti.inModifica) await strumenti.apri({ id: strumento, nome: strumenti.nomeDi(strumento) });
  };
}

export const operazioni = new Operazioni();
