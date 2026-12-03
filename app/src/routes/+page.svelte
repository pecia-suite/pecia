<script lang="ts">
  import { onMount, tick, untrack } from 'svelte';
  import { invoke } from '@tauri-apps/api/core';
  import { getCurrentWebview } from '@tauri-apps/api/webview';
  import { getCurrentWindow } from '@tauri-apps/api/window';
  import { listen } from '@tauri-apps/api/event';
  import { open as scegliFile, save as scegliDove, ask as chiedi } from '@tauri-apps/plugin-dialog';
  import { revealItemInDir } from '@tauri-apps/plugin-opener';
  import { linguaDiSistema, testi, type Lingua } from '$lib/testi';
  import Opzioni, { type Spec, type LegameColore } from '$lib/Opzioni.svelte';
  import Libreria, { type Voce, type Operazione, conGenitori, ordina } from '$lib/Libreria.svelte';
  import { aHex, daHex, ritocca } from '$lib/colore';
  import Componente from '$lib/Componente.svelte';
  import Icona, { type NomeIcona } from '$lib/Icona.svelte';
  import Aiuto from '$lib/Aiuto.svelte';
  import Cerca from '$lib/Cerca.svelte';
  import Scorciatoie from '$lib/Scorciatoie.svelte';
  import { COMANDI, daTasto, effettiva, simboli } from '$lib/scorciatoie';
  import Avanzamento, { type Passo } from '$lib/Avanzamento.svelte';
  import { componenti, nomi as nomiComponenti } from '$lib/componenti.svelte';

  // ---- impostazioni (lingua, profilo, cartella personale): salvate dal nucleo fuori dall'app
  type Imp = { lingua: string; profilo: string; cartella: string; autosalvataggio: string; scorciatoie?: Record<string, string>; cartella_in_uso?: string };
  let imp = $state<Imp>({ lingua: '', profilo: '', cartella: '', autosalvataggio: '', scorciatoie: {} });
  let caricate = $state(false);
  let impostazioniAperte = $state(false);
  // la scheda delle Impostazioni: «generali» o «componenti»
  let schedaImp = $state<'generali' | 'scorciatoie' | 'componenti'>('generali');
  function apriComponenti() {
    schedaImp = 'componenti';
    impostazioniAperte = true;
  }
  let mostraTutti = $state(false);
  let avvisoImp = $state('');
  const t = $derived(testi((imp.lingua || linguaDiSistema()) as Lingua));
  const primoAvvio = $derived(caricate && !imp.profilo);

  async function caricaImpostazioni() {
    try {
      imp = await invoke<Imp>('leggi_impostazioni');
    } catch {
      // senza impostazioni si riparte dal primo avvio
    }
    caricate = true;
  }
  async function salvaImp(nuove: Partial<Imp>) {
    const prima = { ...imp };
    imp = { ...imp, ...nuove };
    try {
      await invoke('salva_impostazioni', {
        nuove: { lingua: imp.lingua, profilo: imp.profilo, cartella: imp.cartella, autosalvataggio: imp.autosalvataggio, scorciatoie: imp.scorciatoie ?? {} },
      });
      avvisoImp = '';
      if (nuove.cartella !== undefined) await caricaImpostazioni();
    } catch (e) {
      imp = prima;
      avvisoImp = String(e);
    }
  }
  async function cambiaCartella() {
    const r = await scegliFile({ directory: true, multiple: false });
    if (typeof r === 'string') await salvaImp({ cartella: r });
  }
  async function mostraCartella() {
    try {
      revealItemInDir(await invoke<string>('cartella_personale'));
    } catch (e) {
      avvisoImp = String(e);
    }
  }

  // Strumenti per modulo, con i profili per cui stanno in primo piano (tabella di docs/04_STRUMENTI.md).
  // Gli altri moduli arrivano nelle tappe successive.
  const profili = ['autore', 'editore', 'grafico', 'tutto'] as const;
  // componente: lo strumento ha bisogno di un componente facoltativo (Impostazioni › Componenti)
  type VoceStrumento = { id: string; nome: string; aiuto: string; per: string[]; componente?: string };
  const tutti = ['autore', 'editore', 'grafico'];
  const moduli = $derived<{ titolo: string; strumenti: VoceStrumento[] }[]>([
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
  ]);
  const visibile = (s: VoceStrumento) => mostraTutti || imp.profilo === 'tutto' || !imp.profilo || s.per.includes(imp.profilo);
  const moduliVisibili = $derived(
    moduli.map((m) => ({ ...m, strumenti: m.strumenti.filter(visibile) })).filter((m) => m.strumenti.length),
  );

  // Strumento aperto nel pannello destro: le sue opzioni vengono lette dallo script (`--spec`).
  let aperto = $state<{ id: string; nome: string } | null>(null);
  let spec = $state<Spec | null>(null);
  let errore = $state('');
  let carico = $state(false);
  let scelte = $state<Record<string, string>>({});
  // per gli strumenti che propongono le opzioni dal file (titolo, formato, immagini): di quale file sono
  let specDi: string | null = null;

  // ---- la scheda del libro: titolo, autore, formato, carta… in un posto solo, salvata nel progetto.
  // Gli strumenti partono da lì: i valori della scheda diventano i loro valori proposti (vince sul file scelto).
  let scheda = $state<Record<string, string>>({});
  let specScheda: Spec | null = null;
  /** solo i campi scritti, senza spazi ai lati (come li salva il nucleo) */
  const pulita = (s: Record<string, unknown>) =>
    Object.fromEntries(
      Object.entries(s)
        .map(([k, v]) => [k, String(v ?? '').trim()] as const)
        .filter(([, v]) => v),
    );
  // per ogni strumento: la sua opzione → il campo della scheda
  const uguali = (...k: string[]) => Object.fromEntries(k.map((x) => [x, x]));
  const STAMPA = ['stampa', 'legatura', 'aletta', 'formato', 'formato_altro', 'pagine', 'carta', 'spessore'];
  const CAMPI_DI: Record<string, Record<string, string>> = {
    copertina: uguali('titolo', 'sottotitolo', 'autore', 'curatori', 'editore', 'collana', 'numero', 'isbn', 'prezzo', ...STAMPA),
    gabarit: uguali(...STAMPA),
    ebook: { ...uguali('titolo', 'sottotitolo', 'autore', 'editore', 'lingua'), isbn: 'isbn_ebook' },
  };
  /** Mette i valori della scheda come valori proposti dello strumento (solo quelli validi per i suoi menu). */
  function conScheda(id: string, sp: Spec): Spec {
    const campi = CAMPI_DI[id];
    if (!campi) return sp;
    const s = piena(pulita($state.snapshot(scheda)));
    for (const r of sp.schede ? sp.schede.flatMap((x) => x.righe) : (sp.righe ?? [])) {
      const v = r.chiave && campi[r.chiave] ? s[campi[r.chiave]] : '';
      if (!v) continue;
      if (r.tipo === 'campo' || (r.tipo === 'popup' && r.voci?.some(([k]) => k === v))) r.predefinito = v;
    }
    return sp;
  }
  /** Nella scheda, le pagine lette dall'interno compaiono in grigio nel campo, con da dove vengono. */
  function conPagine(sp: Spec): Spec {
    const i = internoPdf;
    if (!i) return sp;
    const c: Spec = JSON.parse(JSON.stringify(sp));
    for (const r of c.schede ? c.schede.flatMap((x) => x.righe) : (c.righe ?? [])) {
      if (r.chiave !== 'pagine') continue;
      r.suggerimento = String(pagineDi[i.percorso]);
      r.aiuto = t.pagine_dal_pdf.replace('{nome}', i.nome);
      r.aiuto_visibile = true;
    }
    return c;
  }
  async function apriScheda(nome: string) {
    inModifica = null;
    chiaveAperta = null;
    iniziali = null;
    aperto = { id: 'scheda', nome };
    spec = null;
    errore = '';
    scelte = {};
    carico = true;
    try {
      specScheda ??= await invoke<Spec>('opzioni_scheda');
      spec = conPagine(specScheda);
    } catch (e) {
      errore = String(e);
    } finally {
      carico = false;
    }
  }
  // Cambiando la scheda, le scelte ricordate degli strumenti che avevano il valore di prima prendono quello nuovo;
  // quello che hai cambiato dentro uno strumento resta.
  let schedaPrima: Record<string, string> = {};
  $effect(() => {
    const ora = piena(pulita(JSON.parse(JSON.stringify(scheda))));
    untrack(() => {
      const prima = schedaPrima;
      schedaPrima = ora;
      for (const [k, sc] of Object.entries(memoria)) {
        const campi = CAMPI_DI[k.slice(0, k.indexOf('\n'))] ?? {};
        for (const [chiave, campo] of Object.entries(campi)) {
          const vecchio = prima[campo] ?? '';
          if (ora[campo] && ora[campo] !== vecchio && (sc[chiave] ?? '') === vecchio) sc[chiave] = ora[campo];
        }
      }
    });
  });

  // Modifica copertina: lo stesso pannello di Crea copertina, con le scelte salvate accanto alla copertina
  // di prima; il file di partenza è quello della sua cartella, non quello scelto nella libreria
  let inModifica = $state<{ file: string | null } | null>(null);
  async function apriModifica(nome: string) {
    chiaveAperta = null;
    iniziali = null;
    aperto = { id: 'copertina', nome };
    spec = null;
    errore = '';
    scelte = {};
    inModifica = null;
    if (!scelto) {
      errore = t.modifica_scegli;
      return;
    }
    carico = true;
    try {
      const r = await invoke<{ file: string; scelte: Record<string, string> }>('riapri_copertina', { percorso: scelto });
      const f = r.file || null;
      const sp = await invoke<Spec>('leggi_opzioni', { strumento: 'copertina', file: f });
      chiaveAperta = null;
      inModifica = { file: f };
      scelte = r.scelte;
      spec = { ...sp, bottone: t.modifica_bottone };
    } catch (e) {
      errore = String(e);
    } finally {
      carico = false;
    }
  }

  // il componente che serve allo strumento aperto (se ne serve uno)
  const componenteDi = (id: string | undefined) => moduli.flatMap((m) => m.strumenti).find((x) => x.id === id)?.componente;
  const componenteAperto = $derived(componenteDi(aperto?.id));
  const componenteManca = $derived(!!componenteAperto && componenti.stati[componenteAperto]?.stato !== 'trovato');
  // appena il componente è pronto, lo strumento mostra le sue opzioni
  let mancavaPrima = false;
  $effect(() => {
    const manca = componenteManca;
    if (mancavaPrima && !manca && aperto) untrack(() => aperto && !spec && apri(aperto));
    mancavaPrima = manca;
  });

  async function apri(s: { id?: string; nome: string }) {
    if (!s.id) return;
    const comp = componenteDi(s.id);
    if (comp) await componenti.aggiorna(comp);
    if (s.id === 'modifica_copertina') return apriModifica(s.nome);
    if (s.id === 'scheda') return apriScheda(s.nome);
    // passando da uno strumento all'altro (riga della libreria, pillola) le scelte di quello di prima non si
    // ricordano più: altrimenti lo svuotare del pannello qui sotto le cancellerebbe
    chiaveAperta = null;
    iniziali = null;
    inModifica = null;
    aperto = { id: s.id, nome: s.nome };
    spec = null;
    errore = '';
    scelte = {};
    carico = true;
    try {
      const f = scelto;
      const sp = conScheda(s.id, await invoke<Spec>('leggi_opzioni', { strumento: s.id, file: f }));
      specDi = f;
      // il pannello deve essere già sullo schermo quando si leggono i valori di partenza: è lui che mette
      // i predefiniti, e con «Carico…» ancora visibile si ricorderebbero come scelte cambiate (progetto «Modificato»)
      carico = false;
      await mostra(s.id, sp, f, {});
    } catch (e) {
      errore = String(e);
    } finally {
      carico = false;
    }
  }

  // ---- le scelte di ogni strumento restano nel progetto: riaprendo lo strumento si ritrovano.
  // Per gli strumenti che propongono le opzioni dal file (Crea copertina) le scelte sono per file.
  // Si ricorda solo quello che è stato cambiato: aprire uno strumento non modifica il progetto.
  let memoria = $state<Record<string, Record<string, string>>>({});
  let chiaveAperta: string | null = null;
  let iniziali: string | null = null;
  let cambiate = false;
  const chiaveDi = (id: string, sp: Spec, file: string | null) => id + '\n' + (sp.dipende_dal_file ? (file ?? '') : '');
  async function mostra(id: string, sp: Spec, file: string | null, base: Record<string, string>) {
    const k = chiaveDi(id, sp, file);
    chiaveAperta = null;
    const ricordate = untrack(() => memoria[k]);
    scelte = ricordate ? { ...$state.snapshot(ricordate) } : base;
    spec = sp;
    await tick(); // il pannello mette i valori di partenza che mancano
    iniziali = JSON.stringify($state.snapshot(scelte));
    cambiate = false;
    chiaveAperta = k;
  }
  $effect(() => {
    const j = JSON.stringify(scelte);
    const k = chiaveAperta;
    if (!k || inModifica || iniziali === null) return;
    untrack(() => {
      if (j === iniziali && !cambiate) return;
      cambiate = true;
      memoria[k] = JSON.parse(j);
    });
  });

  // ---- libreria
  const estensioni = ['docx', 'doc', 'odt', 'rtf', 'pdf', 'png', 'jpg', 'jpeg', 'tif', 'tiff', 'txt', 'idml', 'pecia'];
  type Precedente = { cartella: string; uscita: string };
  type Esito =
    | {
        stato: 'ok';
        uscita: string;
        cartella: string;
        rapporto: string;
        anteprima: string;
        strumento: string;
        nome: string;
        /** quando è partito il lavoro (ms) e con quali scelte: servono a capire se è «da rifare» */
        quando?: number;
        scelte?: Record<string, string>;
        /** l'occhio chiuso: «Aggiorna tutto» la salta */
        spenta?: boolean;
      }
    // mentre si rifà, o se non riesce, si ricorda dov'era il risultato di prima (va in «Versioni precedenti»)
    | { stato: 'lavoro'; precedente?: Precedente; spenta?: boolean }
    | { stato: 'errore'; messaggio: string; precedente?: Precedente; spenta?: boolean };
  let libreria = $state<Voce[]>([]);
  // le cartelle della libreria (del progetto, non del disco), anche quelle vuote
  let cartelle = $state<string[]>([]);
  // i file «sempre disponibili»: nelle impostazioni, uguali in ogni progetto, non segnano «Modificato»
  let fissati = $state<Voce[]>([]);
  let fissatiLetti = false;
  $effect(() => {
    const f = fissati.map((v) => v.percorso);
    if (fissatiLetti) invoke('salva_fissati', { fissati: f }).catch(() => {});
  });
  async function leggiFissati() {
    try {
      const r = await invoke<{ fissati: string[]; mancanti: string[] }>('leggi_fissati');
      fissati = voci(r.fissati);
      if (r.mancanti.length) avviso = t.fissati_mancanti.replace('{n}', String(r.mancanti.length));
    } catch {
      // senza impostazioni non ci sono fissati
    }
    fissatiLetti = true;
  }
  let albero = $state<ReturnType<typeof Libreria> | null>(null);
  let scelto = $state<string | null>(null);
  const fileInUso = $derived(inModifica ? inModifica.file : scelto);
  // i risultati, uno per file e strumento (le «operazioni» sotto ogni fonte): chiave «file\nstrumento»
  let esiti = $state<Record<string, Esito>>({});
  const chiaveEsito = (file: string, strumento: string) => file + '\n' + strumento;
  let trascino = $state(false);
  let avviso = $state('');

  function mettiInLibreria(p: string, cartella = '') {
    // un file già sempre disponibile non entra anche nel progetto
    if (fissati.some((v) => v.percorso === p)) {
      scelto = p;
      return;
    }
    if (!libreria.some((v) => v.percorso === p)) libreria.push({ percorso: p, nome: p.split('/').pop() ?? p, cartella });
    scelto = p;
  }
  // ---- il ruolo di ogni file (manoscritto, interno, copertina…): Pecia lo propone appena il file entra; se non è
  // sicura lo segna «da confermare» e lo chiede con l'icona-menu nella libreria. Legge anche le pagine dei PDF
  // (non si salvano: si rileggono quando il progetto si apre).
  let pagineDi = $state<Record<string, number>>({});
  async function riconosci() {
    const da = libreria.filter((v) => !v.ruolo || (v.percorso.toLowerCase().endsWith('.pdf') && !(v.percorso in pagineDi)));
    if (!da.length) return;
    // aprire un progetto di prima (senza ruoli) non lo segna «Modificato»: i ruoli proposti sono sempre gli stessi
    const pulito = !modificato;
    type R = { percorso: string; ruolo: string; incerto: boolean; pagine: number };
    const r = await invoke<R[]>('riconosci_file', { percorsi: da.map((v) => v.percorso) }).catch(() => [] as R[]);
    let incerti = 0;
    for (const x of r) {
      if (x.pagine) pagineDi[x.percorso] = x.pagine;
      const v = libreria.find((y) => y.percorso === x.percorso);
      if (v && !v.ruolo) {
        v.ruolo = x.ruolo;
        v.incerto = x.incerto;
        if (x.incerto) incerti++;
      }
    }
    if (pulito) segnaSalvato(JSON.parse(JSON.stringify(statoAttuale)));
    if (incerti) avviso = t.ruoli_incerti.replace('{n}', String(incerti));
  }
  // l'interno impaginato attuale: l'ultimo PDF con quel ruolo di cui si conoscono le pagine
  const internoPdf = $derived([...libreria].reverse().find((v) => v.ruolo === 'interno' && pagineDi[v.percorso]));
  /** la scheda con le pagine lette dall'interno, se non le hai scritte tu */
  function piena(s: Record<string, string>): Record<string, string> {
    const i = internoPdf;
    return !s.pagine && i ? { ...s, pagine: String(pagineDi[i.percorso]) } : s;
  }

  // un percorso che è una cartella entra con tutti i suoi file (anche nelle sottocartelle); nella libreria
  // nascono le cartelle che rispecchiano quelle del disco («esempi», «esempi/capitoli»…)
  async function aggiungi(percorsi: string[]) {
    avviso = '';
    for (const p of percorsi) {
      const cartella = await invoke<{ file: string[]; troncata: boolean } | null>('elenca_cartella', { percorso: p }).catch(() => null);
      if (cartella) {
        if (!cartella.file.length) avviso = t.cartella_vuota;
        else if (cartella.troncata) avviso = t.cartella_grande;
        const radice = p.replace(/\/+$/, '');
        const nomeRadice = radice.split('/').pop() ?? '';
        const nuove: string[] = [];
        for (const f of cartella.file) {
          const parti = f.slice(radice.length + 1).split('/').slice(0, -1);
          const c = [nomeRadice, ...parti].filter(Boolean).join('/');
          if (!libreria.some((v) => v.percorso === f)) nuove.push(...conGenitori(c));
          mettiInLibreria(f, c);
        }
        if (nuove.length) cartelle = ordina([...cartelle, ...nuove]);
        continue;
      }
      const nome = p.split('/').pop() ?? p;
      const est = nome.split('.').pop()?.toLowerCase() ?? '';
      if (!estensioni.includes(est)) {
        avviso = t.formato_non_ammesso;
        continue;
      }
      mettiInLibreria(p);
    }
    await riconosci();
  }
  async function scegliCartella() {
    const r = await scegliFile({ directory: true, multiple: false });
    if (typeof r === 'string') await aggiungi([r]);
  }
  // ---- progetto («….pecia»): la libreria del libro. Senza progetto la finestra è «Senza titolo».
  // Modificato = la libreria non è più quella dell'ultimo salvataggio (per «Senza titolo»: non è vuota).
  let progetto = $state<string | null>(null);
  type StatoLavoro = {
    libreria: string[];
    cartelle: string[];
    cartella_di: Record<string, string>;
    ruolo_di?: Record<string, string>;
    da_confermare?: string[];
    scelto: string;
    aperto: string;
    scelte: { strumento: string; file: string; scelte: Record<string, string> }[];
    esiti: {
      file: string;
      strumento: string;
      nome: string;
      uscita: string;
      cartella: string;
      rapporto: string;
      anteprima: string;
      quando?: number;
      scelte?: Record<string, string>;
      spenta?: boolean;
    }[];
    scheda?: Record<string, string>;
  };
  const VUOTO: StatoLavoro = { libreria: [], cartelle: [], cartella_di: {}, ruolo_di: {}, da_confermare: [], scelto: '', aperto: '', scelte: [], esiti: [], scheda: {} };
  // quello che c'è adesso: libreria, file scelto, strumento aperto, scelte ricordate, risultati
  const statoAttuale = $derived.by<StatoLavoro>(() => ({
    libreria: libreria.map((v) => v.percorso),
    cartelle: [...cartelle],
    cartella_di: Object.fromEntries(libreria.filter((v) => v.cartella).map((v) => [v.percorso, v.cartella])),
    ruolo_di: Object.fromEntries(libreria.filter((v) => v.ruolo).map((v) => [v.percorso, v.ruolo as string])),
    da_confermare: libreria.filter((v) => v.ruolo && v.incerto).map((v) => v.percorso),
    scelto: scelto ?? '',
    aperto: aperto && !inModifica ? aperto.id : '',
    scelte: Object.entries(memoria).map(([k, v]) => {
      const i = k.indexOf('\n');
      return { strumento: k.slice(0, i), file: k.slice(i + 1), scelte: { ...v } };
    }),
    // i risultati dei file sempre disponibili non fanno parte del progetto
    esiti: Object.entries(esiti).flatMap(([k, e]) => {
      const file = k.slice(0, k.indexOf('\n'));
      if (e.stato !== 'ok' || (file && !libreria.some((v) => v.percorso === file))) return [];
      const { stato: _, ...resto } = e;
      return [{ file, ...resto }];
    }),
    scheda: pulita(scheda),
  }));
  // il file scelto e lo strumento aperto non contano come modifiche, come la selezione in Photoshop
  // (in ordine fisso: il nucleo restituisce le chiavi delle scelte in ordine alfabetico)
  const firmaDi = (st: StatoLavoro) =>
    JSON.stringify([
      st.libreria,
      st.cartelle,
      st.libreria.map((p) => st.cartella_di[p] ?? ''),
      st.libreria.map((p) => (st.ruolo_di?.[p] ?? '') + (st.da_confermare?.includes(p) ? '?' : '')),
      st.scelte.map((x) => [x.strumento, x.file, Object.keys(x.scelte).sort().map((k) => [k, x.scelte[k]])]),
      st.esiti.map((e) => [e.file, e.strumento, e.nome, e.uscita, e.cartella, e.rapporto, e.anteprima, e.quando ?? 0, firmaScelte(e.scelte), !!e.spenta]),
      Object.entries(st.scheda ?? {}).sort(),
    ]);
  let salvatoStato: StatoLavoro = VUOTO;
  let salvato = $state(firmaDi(VUOTO));
  const modificato = $derived(firmaDi(statoAttuale) !== salvato);
  function segnaSalvato(st: StatoLavoro) {
    salvatoStato = st;
    salvato = firmaDi(st);
  }
  const nomeProgetto = $derived(progetto ? (progetto.split('/').pop() ?? '').replace(/\.pecia$/i, '') : t.senza_titolo);
  const voci = (percorsi: string[], cartellaDi: Record<string, string> = {}, ruoloDi: Record<string, string> = {}, daConfermare: string[] = []) =>
    percorsi.map((p) => ({
      percorso: p,
      nome: p.split('/').pop() ?? p,
      cartella: cartellaDi[p] ?? '',
      ruolo: ruoloDi[p] ?? '',
      incerto: daConfermare.includes(p),
    }));
  const tuttiGliStrumenti = $derived(moduli.flatMap((m) => m.strumenti));

  /** Rimette il lavoro com'era: libreria, file scelto, scelte, risultati e lo strumento che era aperto. */
  async function applica(st: StatoLavoro) {
    chiudi();
    libreria = voci(st.libreria, st.cartella_di ?? {}, st.ruolo_di ?? {}, st.da_confermare ?? []);
    cartelle = ordina(st.cartelle ?? []);
    scelto = st.scelto || libreria[0]?.percorso || null;
    memoria = Object.fromEntries(st.scelte.map((x) => [x.strumento + '\n' + x.file, { ...x.scelte }]));
    scheda = { ...(st.scheda ?? {}) };
    schedaPrima = pulita(scheda);
    // i progetti di prima hanno un risultato per file: la chiave nuova si fa con il suo strumento
    esiti = Object.fromEntries(st.esiti.map(({ file, ...e }) => [chiaveEsito(file, e.strumento), { stato: 'ok' as const, ...e }]));
    senzaFileDi = st.esiti.find((e) => !e.file)?.nome ?? '';
    const s = tuttiGliStrumenti.find((x) => x.id === st.aperto);
    if (s) await apri(s);
    riconosci();
    aggiornaDate();
  }

  // la sessione (tutto il lavoro e il progetto aperto) si ricorda a ogni cambio, anche se l'app si chiude male:
  // il lavoro non salvato si ritrova, con il segno «Modificato»
  let sessioneLetta = false;
  $effect(() => {
    const stato = statoAttuale;
    const pr = progetto;
    if (sessioneLetta) invoke('salva_sessione', { stato, progetto: pr }).catch(() => {});
  });
  async function leggiSessione() {
    try {
      const l = await invoke<{ stato: StatoLavoro; mancanti: number; progetto: string }>('leggi_sessione');
      if (l.progetto) {
        try {
          const pr = await invoke<{ percorso: string; stato: StatoLavoro }>('apri_progetto', { percorso: l.progetto });
          progetto = pr.percorso;
          segnaSalvato(pr.stato);
        } catch {
          // il progetto non si apre più: si riparte senza titolo, con il lavoro com'era
        }
      }
      await applica(l.stato);
      if (l.mancanti) avviso = t.libreria_mancanti.replace('{n}', String(l.mancanti));
    } catch {
      // senza sessione si parte da vuoto
    }
    sessioneLetta = true;
  }

  // la domanda «Salvare le modifiche?»: risponde true se si può andare avanti
  let domanda = $state<((r: 'salva' | 'non' | 'annulla') => void) | null>(null);
  async function chiediSeSalvare(): Promise<boolean> {
    if (!modificato) return true;
    const r = await new Promise<'salva' | 'non' | 'annulla'>((ok) => (domanda = ok));
    domanda = null;
    if (r === 'salva') return salva(false);
    return r === 'non';
  }
  function rispondi(r: 'salva' | 'non' | 'annulla') {
    domanda?.(r);
  }

  // salvataggio automatico: solo per un progetto già salvato una volta (senza titolo non si sceglie un posto da soli).
  // Parte quando il progetto risulta modificato e scatta dopo l'intervallo delle impostazioni (vuoto = 2 minuti, 0 = mai).
  let autoSalvato = $state('');
  $effect(() => {
    const minuti = imp.autosalvataggio === '' ? 2 : Number(imp.autosalvataggio);
    if (!progetto || !modificato || !(minuti > 0) || domanda) return;
    const timer = setTimeout(async () => {
      if (await salva(false)) {
        autoSalvato = new Date().toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
      }
    }, minuti * 60_000);
    return () => clearTimeout(timer);
  });
  // «Salvato automaticamente alle 10:42» resta finché non cambia qualcosa
  $effect(() => {
    if (modificato) autoSalvato = '';
  });

  // il rapporto (testo a larghezza fissa) riga per riga, con gli spazi iniziali come rientro
  function righeRapporto(testo: string) {
    return testo.replace(/\r\n?/g, '\n').replace(/\n+$/, '').split('\n').map((riga) => {
      const r = riga.replace(/\t/g, '    ');
      const rientro = r.length - r.trimStart().length;
      return { rientro, testo: r.trimStart() || '\u00a0' };
    });
  }
  function cartellaDi(p: string) {
    return p.slice(0, p.lastIndexOf('/'));
  }
  async function salva(conNome: boolean): Promise<boolean> {
    let dove = progetto;
    if (!dove || conNome) {
      // si propone la cartella del progetto, o quella del primo file della libreria
      const base = progetto ? cartellaDi(progetto) : libreria[0] ? cartellaDi(libreria[0].percorso) : '';
      const r = await scegliDove({
        defaultPath: (base ? base + '/' : '') + nomeProgetto + '.pecia',
        filters: [{ name: t.progetto_filtro, extensions: ['pecia'] }],
      });
      if (!r) return false;
      dove = r;
    }
    try {
      const stato = $state.snapshot(statoAttuale) as StatoLavoro;
      progetto = await invoke<string>('salva_progetto', { percorso: dove, stato });
      segnaSalvato(stato);
      aggiornaMenu();
      return true;
    } catch (e) {
      avviso = String(e);
      return false;
    }
  }
  async function nuovo() {
    if (!(await chiediSeSalvare())) return;
    avviso = '';
    progetto = null;
    segnaSalvato(VUOTO);
    await applica(VUOTO);
  }
  async function apriProgetto(percorso?: string) {
    if (!percorso) {
      const r = await scegliFile({ multiple: false, filters: [{ name: t.progetto_filtro, extensions: ['pecia'] }] });
      if (typeof r !== 'string') return;
      percorso = r;
    }
    if (percorso === progetto && !modificato) return;
    if (!(await chiediSeSalvare())) return;
    try {
      const pr = await invoke<{ percorso: string; stato: StatoLavoro; mancanti: string[] }>('apri_progetto', { percorso });
      avviso = '';
      progetto = pr.percorso;
      segnaSalvato(pr.stato);
      await applica(pr.stato);
      if (pr.mancanti.length) avviso = t.progetto_mancanti.replace('{n}', String(pr.mancanti.length));
    } catch (e) {
      avviso = String(e);
    }
    aggiornaMenu();
  }

  // il menu del Mac, nella lingua dell'interfaccia e con i progetti recenti
  // «Raccogli i file…»: serve un progetto salvato (si chiede come sempre), poi una cartella dove mettere la raccolta
  async function raccogli() {
    if (!libreria.length) {
      avviso = t.raccogli_vuoto;
      return;
    }
    if (!progetto ? !(await salva(false)) : !(await chiediSeSalvare())) return;
    if (!progetto) return;
    const dest = await scegliFile({ directory: true, multiple: false, defaultPath: cartellaDi(progetto), title: t.raccogli_titolo });
    if (typeof dest !== 'string') return;
    avviso = t.raccogli_in_corso;
    try {
      const stato = $state.snapshot(statoAttuale) as StatoLavoro;
      const r = await invoke<{ cartella: string; progetto: string; file: number; byte: number }>('raccogli_file', { progetto, stato, destinazione: dest });
      avviso = '';
      const mb = r.byte < 1e6 ? `${Math.max(1, Math.round(r.byte / 1e3))}\u00a0KB` : `${(r.byte / 1e6).toLocaleString(imp.lingua || undefined, { maximumFractionDigits: 1 })}\u00a0MB`;
      const testo = t.raccogli_fatto.replace('{n}', String(r.file)).replace('{mb}', mb).replace('{cartella}', r.cartella.split('/').pop() ?? '');
      if (await chiedi(testo, { title: t.raccogli_titolo, kind: 'info', okLabel: t.raccogli_mostra, cancelLabel: t.chiudi })) revealItemInDir(r.progetto);
    } catch (e) {
      avviso = String(e);
    }
  }
  async function aggiornaMenu() {
    try {
      const recenti = await invoke<string[]>('leggi_recenti');
      const strumenti = tuttiGliStrumenti.map((s) => [s.id, s.nome]);
      // quelle che nei menu non possono stare (rovinerebbero la scrittura) le gestisce l'interfaccia; mentre se ne
      // sta scegliendo una nuova i menu restano senza, così il tasto arriva alle Impostazioni
      const scorciatoie = cattura
        ? {}
        : Object.fromEntries(
            [...COMANDI.filter((c) => c.menu).map((c) => c.id), ...strumenti.map(([id]) => 'strumento:' + id)].map((id) => [id, tasti(id)]),
          );
      await invoke('aggiorna_menu', { voci: t.menu, recenti, scorciatoie, strumenti });
    } catch {
      // senza il menu nuovo resta quello di prima
    }
  }
  $effect(() => {
    void t;
    void JSON.stringify(imp.scorciatoie ?? {});
    void cattura;
    untrack(aggiornaMenu);
  });
  // ---- scorciatoie e comandi
  const tasti = (id: string) => effettiva(id, imp.scorciatoie ?? {});
  const segno = (id: string) => simboli(tasti(id), t.sc_spazio);
  /** «Mostra nel Finder ⌘R», per i suggerimenti dei pulsanti */
  const conTasti = (nome: string, id: string) => [nome, segno(id)].filter(Boolean).join(' ');
  let cattura = $state(false);
  let cercaAperta = $state(false);
  // l'anteprima grande (come la Visualizzazione rapida del Mac) e lo zoom di quella al centro
  let grande = $state('');
  let zoom = $state(1);
  const ZOOM = [0.5, 0.75, 1, 1.25, 1.5, 2, 3, 4];
  function zooma(passo: number) {
    zoom = ZOOM[Math.min(ZOOM.length - 1, Math.max(0, ZOOM.indexOf(zoom) + passo))];
  }
  $effect(() => {
    void scelto;
    void aperto;
    zoom = 1;
  });
  function anteprimaGrande() {
    grande = grande ? '' : ((dalVivo ? vivo?.img : viste[0]?.img) ?? '');
  }
  function mostraNelFinder() {
    const p = esito?.stato === 'ok' ? esito.uscita : scelto;
    if (p) revealItemInDir(p);
  }
  function rimuoviScelto() {
    if (!scelto) return;
    if (fissati.some((v) => v.percorso === scelto)) {
      fissati = fissati.filter((v) => v.percorso !== scelto);
      scelto = libreria[0]?.percorso ?? null;
    } else togli(scelto);
  }
  // ↑/↓: il file prima o dopo, nell'ordine in cui si vedono nella libreria (le cartelle chiuse si saltano)
  function fileAccanto(passo: number) {
    const righe = [...document.querySelectorAll<HTMLButtonElement>('.libreria button.file')];
    if (!righe.length) return;
    const ora = righe.findIndex((b) => b.title === scelto);
    const nuovo = righe[Math.min(righe.length - 1, Math.max(0, ora < 0 ? 0 : ora + passo))];
    scelto = nuovo.title;
    nuovo.scrollIntoView({ block: 'nearest' });
  }
  async function apriPerNome(id: string) {
    cercaAperta = false;
    const s = tuttiGliStrumenti.find((x) => x.id === id);
    if (s) await apri(s);
  }
  function premuto(e: KeyboardEvent) {
    if (e.defaultPrevented || cattura) return;
    const n = e.target as HTMLElement;
    const inCampo = !!n.closest?.('input, textarea, select, [contenteditable="true"]');
    if (e.key === 'Escape') {
      if (domanda) rispondi('annulla');
      else if (prendiColore) prendiColore = null;
      else if (document.querySelector('.didascalia')) return; // la chiude il «?»
      else if (grande) grande = '';
      else if (cercaAperta) cercaAperta = false;
      else if (impostazioniAperte) impostazioniAperte = false;
      else if (inCampo) n.blur();
      else if (aperto) chiudi();
      return;
    }
    if (domanda || impostazioniAperte || cercaAperta || primoAvvio) return;
    const combo = daTasto(e);
    if (inCampo) return;
    if (combo && combo === tasti('rimuovi')) {
      e.preventDefault();
      rimuoviScelto();
    } else if (combo && combo === tasti('anteprima_grande') && (!n.closest?.('button, summary') || n.closest('button.file'))) {
      e.preventDefault();
      anteprimaGrande();
    } else if (!combo && (e.key === 'ArrowUp' || e.key === 'ArrowDown') && !e.metaKey && !e.altKey) {
      e.preventDefault();
      fileAccanto(e.key === 'ArrowUp' ? -1 : 1);
    }
  }
  async function daMenu(voce: string) {
    if (domanda || cattura) return;
    if (voce.startsWith('recente:')) return apriProgetto(voce.slice('recente:'.length));
    if (voce.startsWith('strumento:')) return apriPerNome(voce.slice('strumento:'.length));
    switch (voce) {
      case 'nuovo':
      case 'chiudi_progetto':
        return nuovo();
      case 'apri':
        return apriProgetto();
      case 'salva':
        return salva(false);
      case 'salva_con_nome':
        return salva(true);
      case 'aggiungi_file':
        return scegliDalMac();
      case 'aggiungi_cartella':
        return scegliCartella();
      case 'raccogli':
        return raccogli();
      case 'impostazioni':
        impostazioniAperte = true;
        return;
      case 'scheda':
        return apriPerNome('scheda');
      case 'mostra_finder':
        return mostraNelFinder();
      case 'rimuovi':
        return rimuoviScelto();
      case 'cerca_strumento':
        cercaAperta = !cercaAperta;
        return;
      case 'avvia':
        // lo stesso pulsante del pannello, con le sue condizioni
        document.querySelector<HTMLButtonElement>('.strumenti button.avvia:not(:disabled)')?.click();
        return;
      case 'anteprima_grande':
        return anteprimaGrande();
      case 'zoom_piu':
        return zooma(1);
      case 'zoom_meno':
        return zooma(-1);
      case 'zoom_zero':
        zoom = 1;
        return;
      case 'cancella_recenti':
        await invoke('cancella_recenti').catch(() => {});
        return aggiornaMenu();
      case 'esci':
        return getCurrentWindow().close();
    }
  }
  // il nome del progetto anche nel titolo della finestra (menu Finestra, Mission Control)
  $effect(() => {
    getCurrentWindow()
      .setTitle(`${nomeProgetto}${modificato ? ' — ' + t.modificato : ''} · Pecia`)
      .catch(() => {});
  });
  function togli(p: string) {
    libreria = libreria.filter((v) => v.percorso !== p);
    for (const k of Object.keys(esiti)) if (k.startsWith(p + '\n')) delete esiti[k];
    if (scelto === p) scelto = libreria[0]?.percorso ?? null;
  }
  async function scegliDalMac() {
    const r = await scegliFile({ multiple: true, filters: [{ name: 'Pecia', extensions: estensioni }] });
    if (r) aggiungi(Array.isArray(r) ? r : [r]);
  }
  onMount(() => {
    caricaImpostazioni();
    componenti.avvia();
    leggiFissati().then(leggiSessione);
    let annulla: (() => void) | undefined;
    const via: (() => void)[] = [];
    listen<string>('menu', (e) => daMenu(e.payload)).then((f) => via.push(f));
    // chiudere la finestra o uscire: prima si chiede se salvare
    getCurrentWindow()
      .onCloseRequested(async (e) => {
        if (domanda) return e.preventDefault();
        if (!modificato) return;
        const prima = salvato;
        if (!(await chiediSeSalvare())) return e.preventDefault();
        // «Non salvare»: la prossima volta si riparte dall'ultimo salvataggio
        sessioneLetta = false;
        if (salvato === prima) await invoke('salva_sessione', { stato: salvatoStato, progetto }).catch(() => {});
      })
      .then((f) => via.push(f));
    getCurrentWebview()
      .onDragDropEvent((e) => {
        const ev = e.payload;
        if (ev.type === 'enter' || ev.type === 'over') trascino = true;
        else if (ev.type === 'leave') trascino = false;
        else if (ev.type === 'drop') {
          trascino = false;
          aggiungi(ev.paths);
        }
      })
      .then((f) => (annulla = f));
    return () => {
      annulla?.();
      via.forEach((f) => f());
    };
  });

  // ---- esecuzione
  // senza un file scelto (strumenti come Gabarit) il risultato si tiene sotto la chiave vuota
  const SENZA = '';
  let senzaFileDi = $state('');
  // ---- avanzamento: per ogni file al lavoro, a che punto è lo script (evento «strumento» dal nucleo).
  // La barra resta almeno MINIMO ms e chiude con un breve «Fatto»: anche i lavori veloci non lampeggiano.
  type Lavoro = { strumento: string; nome: string; inviato: string; inizio: number; passo?: Passo; finito?: boolean };
  let lavori = $state<Record<string, Lavoro>>({});
  const MINIMO = 400;
  const FATTO_PER = 900;
  const lavoroQui = $derived(lavori[scelto ?? SENZA]);
  // un lavoro alla volta per file
  const inLavoro = $derived(!!lavori[scelto ?? SENZA] && !lavori[scelto ?? SENZA].finito);
  const lavoroNelPannello = $derived(lavoroQui && lavoroQui.strumento === aperto?.id ? lavoroQui : undefined);
  const percentoDi = (l: Lavoro) => (l.passo && l.passo.totale > 0 ? Math.min(100, Math.floor((l.passo.fatto / l.passo.totale) * 100)) : null);
  onMount(() => {
    const via = listen<{ strumento: string; file: string; fatto: number; totale: number; testo: string }>('strumento', (e) => {
      const p = e.payload;
      for (const l of Object.values(lavori)) {
        if (l.strumento === String(p.strumento) && l.inviato === String(p.file ?? '') && !l.finito) {
          l.passo = { fatto: Number(p.fatto) || 0, totale: Number(p.totale) || 0, testo: String(p.testo ?? '') };
        }
      }
    });
    return () => {
      via.then((f) => f());
    };
  });
  // dalla pillola in alto: torna al file e allo strumento che lavora
  async function tornaAl(file: string, l: Lavoro) {
    scelto = file === SENZA ? null : file;
    await tick();
    if (aperto?.id !== l.strumento) await apri({ id: l.strumento, nome: l.nome });
  }
  async function avvia() {
    if (!aperto || (!fileInUso && !spec?.senza_file)) return;
    const file = scelto ?? SENZA;
    if (!scelto) senzaFileDi = aperto.nome;
    await lavora(aperto, file, fileInUso ?? null, $state.snapshot(scelte) as Record<string, string>, inModifica ? null : progetto, !inModifica);
  }
  // un lavoro: la riga sotto `file`, su `inviato` (il file che va allo script), con le scelte `usate`
  async function lavora(
    quale: { id: string; nome: string },
    file: string,
    inviato: string | null,
    usate: Record<string, string>,
    progettoDelLavoro: string | null,
    conserva: boolean,
  ) {
    const inizio = performance.now();
    const chiave = chiaveEsito(file, quale.id);
    const vecchio = esiti[chiave];
    const spenta = vecchio?.spenta;
    const precedente = vecchio?.stato === 'ok' ? { cartella: vecchio.cartella, uscita: vecchio.uscita } : vecchio?.precedente;
    lavori[file] = { strumento: quale.id, nome: quale.nome, inviato: inviato ?? '', inizio };
    esiti[chiave] = { stato: 'lavoro', precedente, spenta };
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
      });
      nuovo = { stato: 'ok', ...r, strumento: quale.id, nome: quale.nome, quando, scelte: { ...usate }, ...(spenta ? { spenta } : {}) };
    } catch (e) {
      nuovo = { stato: 'errore', messaggio: String(e), precedente, spenta };
    }
    const resta = MINIMO - (performance.now() - inizio);
    if (resta > 0) await new Promise((r) => setTimeout(r, resta));
    esiti[chiave] = nuovo;
    await aggiornaDate();
    const l = lavori[file];
    if (!l || l.inizio !== inizio) return;
    if (nuovo.stato !== 'ok') {
      delete lavori[file];
      return;
    }
    l.finito = true;
    setTimeout(() => {
      if (lavori[file]?.inizio === inizio) delete lavori[file];
    }, FATTO_PER);
  }

  // al centro il risultato dello strumento aperto sul file scelto; senza strumento aperto, il file
  const esito = $derived(aperto ? esiti[chiaveEsito(scelto ?? SENZA, aperto.id)] : undefined);

  // ---- le operazioni sotto le fonti (struttura del progetto, passo 3): ogni strumento usato su un file è una
  // riga sotto il file, con il suo stato. «Da rifare» quando il file è cambiato dopo il lavoro o quando le scelte
  // ricordate non sono più quelle con cui è stato fatto. Le date dei file si rileggono quando il progetto si apre,
  // dopo ogni lavoro e quando si torna su Pecia (il manoscritto magari è stato corretto in Word).
  const firmaScelte = (sc?: Record<string, string>) =>
    sc ? JSON.stringify(Object.keys(sc).sort().map((k) => [k, String(sc[k] ?? '')])) : '';
  let dataDi = $state<Record<string, number>>({});
  async function aggiornaDate() {
    const percorsi = [...new Set(Object.keys(esiti).map((k) => k.slice(0, k.indexOf('\n'))).filter(Boolean))];
    if (!percorsi.length) return;
    const r = await invoke<Record<string, number>>('date_dei_file', { percorsi }).catch(() => ({}) as Record<string, number>);
    dataDi = Object.fromEntries(Object.entries(r).map(([p, ms]) => [p, Number(ms) || 0]));
  }
  onMount(() => {
    const via = getCurrentWindow().onFocusChanged((e) => {
      if (e.payload) aggiornaDate();
    });
    return () => {
      via.then((f) => f());
    };
  });
  /** perché un'operazione è da rifare: 'file', 'scelte', o '' se è aggiornata */
  function perche(file: string, strumento: string, e: Esito): '' | 'file' | 'scelte' {
    if (e.stato !== 'ok') return '';
    if (e.quando && (dataDi[file] ?? 0) > e.quando) return 'file';
    const ricordate = memoria[strumento + '\n' + file] ?? memoria[strumento + '\n'];
    if (ricordate && e.scelte && firmaScelte($state.snapshot(ricordate) as Record<string, string>) !== firmaScelte(e.scelte)) return 'scelte';
    return '';
  }
  const nomeDi = (id: string) => tuttiGliStrumenti.find((x) => x.id === id)?.nome ?? id;
  const operazioni = $derived.by(() => {
    const out: Record<string, Operazione[]> = {};
    for (const [k, e] of Object.entries(esiti)) {
      const i = k.indexOf('\n');
      const file = k.slice(0, i);
      const strumento = k.slice(i + 1);
      if (!file) continue;
      const motivo = perche(file, strumento, e);
      const stato: Operazione['stato'] = e.stato === 'lavoro' ? 'lavoro' : e.stato === 'errore' ? 'errore' : motivo ? 'da_rifare' : 'aggiornata';
      (out[file] ??= []).push({ strumento, nome: e.stato === 'ok' ? e.nome : nomeDi(strumento), stato, motivo, spenta: !!e.spenta });
    }
    for (const v of Object.values(out)) v.sort((a, b) => a.nome.localeCompare(b.nome));
    return out;
  });
  // ---- «Aggiorna tutto»: rifà solo le operazioni accese e da rifare, una alla volta
  const daAggiornare = $derived(
    Object.entries(operazioni).flatMap(([file, ops]) =>
      ops.filter((o) => o.stato === 'da_rifare' && !o.spenta).map((o) => ({ file, strumento: o.strumento })),
    ),
  );
  let aggiornando = $state<{ n: number; m: number; fermare: boolean } | null>(null);
  async function aggiornaTutto() {
    if (aggiornando) {
      aggiornando.fermare = true;
      return;
    }
    const lista = [...daAggiornare];
    const diProgetto = progetto;
    aggiornando = { n: 0, m: lista.length, fermare: false };
    for (const { file, strumento } of lista) {
      // se intanto si è cambiato progetto, ci si ferma
      if (aggiornando.fermare || progetto !== diProgetto) break;
      aggiornando.n++;
      const e = esiti[chiaveEsito(file, strumento)];
      if (!e || e.stato !== 'ok' || (lavori[file] && !lavori[file].finito)) continue;
      // le scelte di adesso (quelle ricordate); senza, quelle con cui era stata fatta
      const ricordate = memoria[strumento + '\n' + file] ?? memoria[strumento + '\n'];
      const usate = { ...(ricordate ? ($state.snapshot(ricordate) as Record<string, string>) : e.scelte) };
      await lavora({ id: strumento, nome: nomeDi(strumento) }, file, file, usate, diProgetto, true);
    }
    aggiornando = null;
  }
  function occhio(file: string, strumento: string) {
    const e = esiti[chiaveEsito(file, strumento)];
    if (e) e.spenta = !e.spenta;
  }
  // un clic sulla riga: il file, lo strumento con le sue scelte e il risultato al centro
  async function apriOperazione(file: string, strumento: string) {
    aggiornaDate();
    scelto = file;
    await tick();
    if (aperto?.id !== strumento || inModifica) await apri({ id: strumento, nome: nomeDi(strumento) });
  }

  // se cambia il file scelto, le opzioni proposte dal file (titolo, formato, immagini) si rileggono;
  // quello che hai già scritto o scelto resta, cambiano solo i valori proposti che non avevi toccato
  async function riapri() {
    if (!aperto || !spec) return;
    const vecchie = spec.schede ? spec.schede.flatMap((x) => x.righe) : (spec.righe ?? []);
    const proposti = new Map(vecchie.filter((r) => r.chiave).map((r) => [r.chiave!, String(r.predefinito ?? '')]));
    const tieni: Record<string, string> = {};
    for (const [k, v] of Object.entries($state.snapshot(scelte))) {
      // i ruoli delle immagini dipendono dal file: si ripropongono sempre
      const ruolo = /^img\d+$/.test(k) && !vecchie.some((r) => r.chiave === k && r.slot);
      if (!ruolo && (!proposti.has(k) || proposti.get(k) !== v)) tieni[k] = v;
    }
    const f = scelto;
    specDi = f;
    try {
      const nuova = conScheda(aperto.id, await invoke<Spec>('leggi_opzioni', { strumento: aperto.id, file: f }));
      if (f !== scelto || !aperto) return;
      await mostra(aperto.id, nuova, f, tieni);
    } catch (e) {
      errore = String(e);
    }
  }
  $effect(() => {
    const f = scelto;
    if (aperto && spec?.dipende_dal_file && !inModifica && f !== specDi && !carico) riapri();
  });

  // ---- anteprima dal vivo (Crea copertina): a ogni cambio, dopo una breve pausa, la copertina si rifà
  // in una cartella provvisoria e al centro si vede com'è venuta. «Crea copertina» la salva davvero.
  const dalVivo = $derived(!!aperto && !!spec?.dal_vivo);
  let vivo = $state<{ img: string; rapporto: string } | null>(null);
  let vivoErrore = $state('');
  let vivoInCorso = $state(false);
  let vivoAncora = false;
  let vivoAttesa: ReturnType<typeof setTimeout> | undefined;
  async function aggiornaVivo() {
    if (!aperto || !spec?.dal_vivo) return;
    if (vivoInCorso) {
      vivoAncora = true;
      return;
    }
    vivoInCorso = true;
    const partenza = performance.now();
    try {
      vivo = await invoke<{ img: string; rapporto: string }>('anteprima_copertina', {
        file: fileInUso ?? null,
        scelte: $state.snapshot(scelte),
      });
      vivoErrore = '';
      // la copertina vera è arrivata: il ritocco istantaneo non serve più (se è stata chiesta dopo l'ultimo movimento)
      if (ritocco && partenza > ritocco.quando) ritocco = null;
    } catch (e) {
      vivoErrore = String(e);
    } finally {
      vivoInCorso = false;
      if (vivoAncora) {
        vivoAncora = false;
        aggiornaVivo();
      }
    }
  }
  $effect(() => {
    if (!dalVivo) {
      vivo = null;
      vivoErrore = '';
      return;
    }
    void JSON.stringify(scelte);
    void scelto;
    clearTimeout(vivoAttesa);
    vivoAttesa = setTimeout(aggiornaVivo, 200);
    return () => clearTimeout(vivoAttesa);
  });

  // ---- selettore colore: anteprima istantanea e contagocce
  // Mentre si trascina uno slider la copertina non si rifà: i pixel del colore di prima (letto dal rapporto
  // dell'ultima anteprima) si spostano verso quello nuovo su una tela, a ogni fotogramma. Quando si lascia,
  // le scelte cambiano e la copertina vera arriva come sempre.
  const resi = $derived.by(() => {
    const out: Record<string, string> = {};
    for (const m of (vivo?.rapporto ?? '').matchAll(/^ {2}(\S[^#\n]*?)\s+(#[0-9A-F]{6})\s/gm)) out[m[1].trim()] = m[2];
    return out;
  });
  let ritocco = $state<{ da: string; a: string; quando: number } | null>(null);
  let tela = $state<HTMLCanvasElement | undefined>();
  let sorgente: { src: string; dati: ImageData } | null = null;
  let uscitaTela: ImageData | null = null;
  async function datiDi(src: string): Promise<ImageData> {
    if (sorgente?.src === src) return sorgente.dati;
    const im = new Image();
    im.src = src;
    await im.decode();
    const c = document.createElement('canvas');
    c.width = im.naturalWidth;
    c.height = im.naturalHeight;
    const x = c.getContext('2d', { willReadFrequently: true })!;
    x.drawImage(im, 0, 0);
    sorgente = { src, dati: x.getImageData(0, 0, c.width, c.height) };
    return sorgente.dati;
  }
  let fotogramma = 0;
  $effect(() => {
    const r = ritocco, v = vivo, c = tela;
    if (!r || !v || !c) return;
    cancelAnimationFrame(fotogramma);
    fotogramma = requestAnimationFrame(async () => {
      const s = await datiDi(v.img);
      const da = daHex(r.da), a = daHex(r.a);
      if (!da || !a) return;
      if (c.width !== s.width || c.height !== s.height) {
        c.width = s.width;
        c.height = s.height;
      }
      const x = c.getContext('2d')!;
      if (!uscitaTela || uscitaTela.width !== s.width || uscitaTela.height !== s.height) uscitaTela = x.createImageData(s.width, s.height);
      ritocca(s, uscitaTela, da, a);
      x.putImageData(uscitaTela, 0, 0);
    });
  });
  let prendiColore = $state<((hex: string) => void) | null>(null);
  const legameColore: LegameColore = {
    get resi() {
      return resi;
    },
    anteprima(nome, hex) {
      const da = resi[nome];
      ritocco = hex && da && vivo ? { da, a: hex, quando: performance.now() } : null;
    },
    contagocce(prendi) {
      prendiColore = prendi;
    },
  };
  async function clicAnteprima(e: MouseEvent) {
    if (!prendiColore || !vivo) return;
    const el = e.currentTarget as HTMLElement;
    const r = el.getBoundingClientRect();
    const s = await datiDi(vivo.img);
    const x = Math.min(s.width - 1, Math.max(0, Math.floor(((e.clientX - r.left) / r.width) * s.width)));
    const y = Math.min(s.height - 1, Math.max(0, Math.floor(((e.clientY - r.top) / r.height) * s.height)));
    const i = (y * s.width + x) * 4;
    const prendi = prendiColore;
    prendiColore = null;
    prendi(aHex([s.data[i], s.data[i + 1], s.data[i + 2]]));
  }

  // ---- anteprima al centro: il file scelto, o quello che lo strumento ha prodotto
  // (un'immagine, la prima pagina di un PDF, le immagini di una cartella). Per il resto non si vede nulla.
  type Vista = { nome: string; img: string };
  let viste = $state<Vista[]>([]);
  // il file scelto non ha un'anteprima (un .docx, un .idml…)
  let senzaVista = $state(false);
  let giro = 0;
  async function carica(percorsi: string[], lato: number) {
    const mio = ++giro;
    viste = [];
    senzaVista = false;
    for (const p of percorsi) {
      try {
        const r = await invoke<Vista[]>('anteprime', { percorso: p, lato });
        if (mio !== giro) return;
        if (r.length) {
          viste = r;
          return;
        }
      } catch {
        // l'anteprima è solo un aiuto: se manca non è un errore
      }
    }
    if (mio === giro) senzaVista = true;
  }
  $effect(() => {
    const e = esito;
    if (e?.stato === 'ok') carica(e.anteprima ? [e.anteprima] : [e.uscita, e.cartella], e.anteprima ? 1200 : 360);
    else if (e?.stato === 'lavoro' || e?.stato === 'errore') viste = [];
    else if (scelto) carica([scelto], 900);
    else viste = [];
  });
  const voceScelta = $derived(libreria.find((v) => v.percorso === scelto) ?? fissati.find((v) => v.percorso === scelto));

  function chiudi() {
    chiaveAperta = null;
    iniziali = null;
    inModifica = null;
    aperto = null;
    spec = null;
    errore = '';
  }

  // i moduli annunciati ma non ancora pronti (nessuno, per ora: Copertina 3D entrerà nel modulo Mockup)
  const moduliFuturi: string[] = [];
</script>

<div class="finestra">
  <!-- barra in alto: si trascina per spostare la finestra; a sinistra lascia posto ai pulsanti del Mac -->
  <header class="barra" data-tauri-drag-region>
    <div class="marchio" data-tauri-drag-region>
      <img src="/pecia-logo.png" alt="" width="18" height="18" />
      <span>Pecia</span>
    </div>
    <div class="titolo-progetto" data-tauri-drag-region>
      <span data-tauri-drag-region>{nomeProgetto}</span>
      {#if modificato}<span class="modificato" data-tauri-drag-region>— {t.modificato}</span>
      {:else if autoSalvato}<span class="modificato" data-tauri-drag-region>— {t.salvato_auto.replace('{ora}', autoSalvato)}</span>{/if}
    </div>
    <div class="scaricamenti" data-tauri-drag-region>
    {#each Object.values(componenti.lavori) as l (l.id)}
      <button class="in-scarico" onclick={apriComponenti} title={nomiComponenti[l.id]}>
        <span class="rotella-mini" aria-hidden="true"></span>
        {t.comp_barra.replace('{nome}', nomiComponenti[l.id] ?? l.id).replace('{p}', String(l.totale ? Math.floor((l.fatti / l.totale) * 100) : 0))}
        <span class="barra-mini"><span style:width="{l.totale ? (l.fatti / l.totale) * 100 : 0}%"></span></span>
      </button>
    {/each}
    {#each Object.entries(lavori).filter(([, l]) => !l.finito) as [file, l] (file)}
      {@const p = percentoDi(l)}
      <button class="in-scarico" onclick={() => tornaAl(file, l)} title={l.passo?.testo || t.in_corso}>
        <span class="rotella-mini" aria-hidden="true"></span>
        {p === null ? l.nome : `${l.nome} · ${p}%`}
        <span class="barra-mini" class:indeterminata={p === null}><span style:width={p === null ? undefined : `${p}%`}></span></span>
      </button>
    {/each}
    </div>
    <span class="versione" data-tauri-drag-region>{t.stato_versione}</span>
    <button class="impostazioni" onclick={() => (impostazioniAperte = true)} title={conTasti(t.impostazioni, 'impostazioni')} aria-label={t.impostazioni}><Icona nome="impostazioni" /></button>
  </header>

  {#if primoAvvio}
    <div class="velo">
      <div class="scheda" role="dialog" aria-label={t.benvenuto_titolo}>
        <img src="/pecia-logo.png" alt="" width="40" height="40" />
        <h2>{t.benvenuto_titolo}</h2>
        <p class="aiuto">{t.benvenuto_aiuto}</p>
        <div class="profili">
          {#each profili as p (p)}
            <button class="profilo" onclick={() => salvaImp({ profilo: p })}>
              <span class="nome">{t[`p_${p}`]}</span>
              <span class="aiuto">{t[`p_${p}_aiuto`]}</span>
            </button>
          {/each}
        </div>
        {#if avvisoImp}<p class="errore">{avvisoImp}</p>{/if}
        <div class="lingue">
          <button class:sel={(imp.lingua || linguaDiSistema()) === 'it'} onclick={() => salvaImp({ lingua: 'it' })}>Italiano</button>
          <button class:sel={(imp.lingua || linguaDiSistema()) === 'en'} onclick={() => salvaImp({ lingua: 'en' })}>English</button>
        </div>
      </div>
    </div>
  {/if}

  {#if domanda}
    <div class="velo">
      <div class="scheda" role="alertdialog" aria-label={t.salvare_titolo.replace('{nome}', nomeProgetto)}>
        <img src="/pecia-logo.png" alt="" width="40" height="40" />
        <h2 class="domanda">{t.salvare_titolo.replace('{nome}', nomeProgetto)}</h2>
        <p class="aiuto">{t.salvare_aiuto}</p>
        <div class="azioni divise">
          <button class="secondario" onclick={() => rispondi('non')}>{t.non_salvare}</button>
          <span class="spazio"></span>
          <button class="secondario" onclick={() => rispondi('annulla')}>{t.annulla}</button>
          <!-- svelte-ignore a11y_autofocus -->
          <button class="primario" autofocus onclick={() => rispondi('salva')}>{t.salva}</button>
        </div>
      </div>
    </div>
  {/if}

  {#if impostazioniAperte}
    <div class="velo" role="presentation" onclick={(e) => e.target === e.currentTarget && (impostazioniAperte = false)}>
      <div class="scheda larga impostazioni-scheda" role="dialog" aria-label={t.impostazioni}>
        <h2>{t.impostazioni}</h2>
        <div class="schede-imp" role="tablist">
          <button role="tab" aria-selected={schedaImp === 'generali'} class:sel={schedaImp === 'generali'} onclick={() => (schedaImp = 'generali')}>{t.imp_generali}</button>
          <button role="tab" aria-selected={schedaImp === 'scorciatoie'} class:sel={schedaImp === 'scorciatoie'} onclick={() => (schedaImp = 'scorciatoie')}>{t.imp_scorciatoie}</button>
          <button role="tab" aria-selected={schedaImp === 'componenti'} class:sel={schedaImp === 'componenti'} onclick={() => (schedaImp = 'componenti')}>
            {t.imp_componenti}
            {#if Object.keys(componenti.lavori).length}<span class="rotella-mini" aria-hidden="true"></span>{/if}
          </button>
        </div>
        <div class="corpo-imp">
        {#if schedaImp === 'scorciatoie'}
          <Scorciatoie
            {t}
            personali={imp.scorciatoie ?? {}}
            strumenti={tuttiGliStrumenti}
            onsalva={(nuove) => salvaImp({ scorciatoie: nuove })}
            oncattura={(attiva) => (cattura = attiva)}
          />
        {:else if schedaImp === 'componenti'}
          <p class="aiuto">{t.comp_intro}</p>
          <Componente id="blender" {t} lingua={imp.lingua || linguaDiSistema()} />
          <Componente id="languagetool" {t} lingua={imp.lingua || linguaDiSistema()} />
        {:else}
        <label class="campo">
          <span class="etichetta">{t.imp_lingua}</span>
          <select value={imp.lingua} onchange={(e) => salvaImp({ lingua: e.currentTarget.value })}>
            <option value="">{t.imp_lingua_sistema}</option>
            <option value="it">Italiano</option>
            <option value="en">English</option>
          </select>
        </label>
        <label class="campo">
          <span class="etichetta">{t.imp_profilo}</span>
          <select value={imp.profilo} onchange={(e) => salvaImp({ profilo: e.currentTarget.value })}>
            {#each profili as p (p)}<option value={p}>{t[`p_${p}`]}</option>{/each}
          </select>
        </label>
        <div class="campo">
          <span class="etichetta">{t.imp_auto}<Aiuto testo={t.imp_auto_aiuto} etichetta={`${t.aiuto}: ${t.imp_auto}`} /></span>
          <select aria-label={t.imp_auto} value={imp.autosalvataggio} onchange={(e) => salvaImp({ autosalvataggio: e.currentTarget.value })}>
            <option value="">{t.imp_auto_ogni.replace('{n}', '2')}</option>
            <option value="1">{t.imp_auto_ogni_1}</option>
            <option value="5">{t.imp_auto_ogni.replace('{n}', '5')}</option>
            <option value="10">{t.imp_auto_ogni.replace('{n}', '10')}</option>
            <option value="0">{t.imp_auto_mai}</option>
          </select>
        </div>
        <div class="campo">
          <span class="etichetta">{t.imp_cartella}<Aiuto testo={t.imp_cartella_aiuto} etichetta={`${t.aiuto}: ${t.imp_cartella}`} /></span>
          <p class="percorso-cartella">{imp.cartella_in_uso}</p>
          <div class="azioni">
            <button class="secondario" onclick={mostraCartella}>{t.imp_cartella_apri}</button>
            <button class="secondario" onclick={cambiaCartella}>{t.imp_cartella_cambia}</button>
          </div>
        </div>
        {/if}
        </div>
        {#if avvisoImp}<p class="errore">{avvisoImp}</p>{/if}
        <div class="azioni fine"><button class="primario" onclick={() => (impostazioniAperte = false)}>{t.chiudi}</button></div>
      </div>
    </div>
  {/if}

  {#if cercaAperta}
    <Cerca {t} strumenti={tuttiGliStrumenti} onscelto={apriPerNome} onchiudi={() => (cercaAperta = false)} />
  {/if}
  {#if grande}
    <div class="velo grande" role="presentation" onclick={() => (grande = '')}>
      <img src={grande} alt={t.menu.anteprima_grande} />
    </div>
  {/if}

  <aside class="pannello libreria" class:trascino>
    <div class="testa-libreria">
      <h2 class="titolo-sezione">{t.libreria_titolo}</h2>
      <button class="nuova-cartella" onclick={() => albero?.nuova()} title={`${t.cartella_nuova} · ${t.cartella_aiuto}`} aria-label={t.cartella_nuova}>
        <Icona nome="cartella-nuova" />
      </button>
    </div>
    {#if aggiornando}
      <button class="aggiorna-tutto" disabled={aggiornando.fermare} onclick={aggiornaTutto}>
        <span>{t.op_aggiornamento.replace('{n}', String(aggiornando.n)).replace('{m}', String(aggiornando.m))}</span>
        <span class="ferma">{t.op_ferma}</span>
      </button>
    {:else if daAggiornare.length}
      <button class="aggiorna-tutto" title={t.op_aggiorna_quante} onclick={aggiornaTutto}>
        <Icona nome="aggiorna" />
        <span>{t.op_aggiorna_tutto}</span>
        <span class="quante">{daAggiornare.length}</span>
      </button>
    {/if}
    <Libreria
      bind:this={albero}
      bind:voci={libreria}
      bind:cartelle
      bind:fissati
      bind:scelto
      {t}
      ontogli={togli}
      scorciatoiaRimuovi={segno('rimuovi')}
      {operazioni}
      operazioneAperta={aperto && !inModifica ? aperto.id : null}
      onoperazione={apriOperazione}
      onocchio={occhio}
    />
    {#if libreria.length === 0 && cartelle.length === 0}
      <div class="vuoto-libreria">
        <p class="vuoto-titolo">{trascino ? t.rilascia_qui : t.libreria_vuota_titolo}</p>
        <p class="aiuto">{t.libreria_vuota_aiuto}</p>
        <p class="formati">{t.libreria_formati}</p>
      </div>
    {/if}
    {#if avviso}<p class="errore">{avviso}</p>{/if}
    <div class="aggiungi-due">
      <button class="aggiungi" onclick={scegliDalMac} title={conTasti(t.aggiungi_file, 'aggiungi_file')}><Icona nome="aggiungi-file" />{t.aggiungi_file}</button>
      <button class="aggiungi" onclick={scegliCartella} title={conTasti(t.aggiungi_cartella, 'aggiungi_cartella')}><Icona nome="aggiungi-cartella" />{t.aggiungi_cartella}</button>
    </div>
  </aside>

  {#snippet pannelloAvanzamento()}
    <Avanzamento {t} passo={lavoroNelPannello?.passo} finito={lavoroNelPannello?.finito} />
  {/snippet}
  {#snippet rapporto(testo: string)}
  <!-- una riga del rapporto che va a capo continua rientrata sotto il proprio testo, così le colonne restano leggibili -->
  <div class="rapporto">
    {#each righeRapporto(testo) as r, i (i)}<div class="riga-rapporto" style:padding-left="{r.rientro + 2}ch">{r.testo}</div>{/each}
  </div>
{/snippet}
<main class="anteprima" style:--zoom={zoom}>
    {#if dalVivo && aperto}
      <div class="risultato vivo">
        <div class="testa-vivo">
          <h2 class="nome-file">{aperto.nome}</h2>
          <span class="aiuto">{vivoInCorso ? t.vivo_aggiorno : t.vivo_aiuto}</span>
        </div>
        <p class="aiuto percorso">{inModifica ? t.modifica_dove : voceScelta ? voceScelta.percorso : t.senza_file_dove}</p>
        {#if esito?.stato === 'lavoro'}
          <div class="lavoro"><Avanzamento {t} passo={lavoroQui?.passo} grande /></div>
        {:else if esito?.stato === 'errore'}
          <p class="errore">{esito.messaggio}</p>
        {:else if esito?.stato === 'ok'}
          <div class="barra-esito">
            <span class="fatto">✓ {t.vivo_salvata}</span>
            <button class="indietro" title={conTasti(t.mostra_nel_finder, 'mostra_finder')} onclick={() => esito.stato === 'ok' && revealItemInDir(esito.uscita)}><Icona nome="finder" />{t.mostra_nel_finder}</button>
          </div>
        {/if}
        {#if vivo}
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <div class="vivo-tela" class:contagocce={!!prendiColore} onclick={clicAnteprima}>
            {#if ritocco}
              <canvas class="copertina-vivo" bind:this={tela} aria-label={t.vivo_alt}></canvas>
            {:else}
              <img class="copertina-vivo" class:sbiadita={vivoInCorso} src={vivo.img} alt={t.vivo_alt} />
            {/if}
          </div>
        {:else if !vivoErrore}
          <div class="lavoro"><span class="rotella"></span><p class="aiuto">{t.vivo_prima}</p></div>
        {/if}
        {#if vivoErrore && /pagine/i.test(vivoErrore)}
          <div class="chiedi">
            <p class="vuoto-titolo">{t.vivo_pagine_titolo}</p>
            <p class="aiuto">{t.vivo_pagine_aiuto}</p>
            <input type="text" inputmode="numeric" placeholder="240" aria-label={t.vivo_pagine_titolo} bind:value={scelte.pagine} />
          </div>
        {:else if vivoErrore}<p class="errore">{vivoErrore}</p>{/if}
        {#if vivo?.rapporto}
          <details class="misure">
            <summary>{t.vivo_misure}</summary>
            {@render rapporto(vivo.rapporto)}
          </details>
        {/if}
      </div>
    {:else if !voceScelta && !esito}
      <div class="vuoto-anteprima">
        <img class="segno" src="/pecia-logo.png" alt="" width="96" height="96" />
        <p class="vuoto-titolo">{t.anteprima_vuota_titolo}</p>
        <p class="aiuto">{t.anteprima_vuota_aiuto}</p>
      </div>
    {:else}
      <div class="risultato">
        {#if voceScelta}
          <h2 class="nome-file">{voceScelta.nome}</h2>
          <p class="aiuto percorso">{voceScelta.percorso}</p>
        {:else}
          <h2 class="nome-file">{senzaFileDi}</h2>
          <p class="aiuto percorso">{t.senza_file_dove}</p>
        {/if}
        {#if !esito && viste.length}
          <div class="viste"><figure><img src={viste[0].img} alt={viste[0].nome} /></figure></div>
        {:else if !esito && senzaVista && voceScelta}
          <div class="senza-vista">
            <Icona nome={`ruolo-${voceScelta.ruolo || 'altri'}` as NomeIcona} size={40} />
            <p class="aiuto">{t.anteprima_assente}</p>
          </div>
        {/if}
        {#if esito?.stato === 'lavoro'}
          <div class="lavoro"><Avanzamento {t} passo={lavoroQui?.passo} grande aiuto={t.in_corso_aiuto} /></div>
        {:else if esito?.stato === 'errore'}
          <p class="vuoto-titolo">{t.errore_titolo}</p>
          <p class="errore">{esito.messaggio}</p>
        {:else if esito?.stato === 'ok'}
          <div class="barra-esito">
            <span class="fatto">✓ {t.fatto}</span>
            <button class="indietro" title={conTasti(t.mostra_nel_finder, 'mostra_finder')} onclick={() => esito.stato === 'ok' && revealItemInDir(esito.uscita)}><Icona nome="finder" />{t.mostra_nel_finder}</button>
          </div>
          {#if viste.length}
            <div class="viste" class:griglia={viste.length > 1}>
              {#each viste as v (v.nome)}
                <figure><img src={v.img} alt={v.nome} /><figcaption>{v.nome}</figcaption></figure>
              {/each}
            </div>
          {/if}
          <h3 class="titolo-sezione">{t.rapporto}</h3>
          {#if esito.rapporto}{@render rapporto(esito.rapporto)}{:else}<p class="aiuto">{t.nessun_rapporto}</p>{/if}
        {/if}
      </div>
    {/if}
  </main>

  <aside class="pannello strumenti">
    {#if aperto}
      <button class="indietro" title={`${t.chiudi_strumento} Esc`} onclick={chiudi}><Icona nome="indietro" />{t.indietro}</button>
      <h2 class="titolo-strumento">{aperto.nome}{#if spec?.testo && !carico}<Aiuto testo={spec.testo} etichetta={`${t.aiuto}: ${aperto.nome}`} />{/if}</h2>
      {#if componenteAperto && componenteManca && !carico}
        <Componente id={componenteAperto} {t} lingua={imp.lingua || linguaDiSistema()} piccola onimpostazioni={apriComponenti} />
      {:else if carico}
        <p class="aiuto">{t.carico_opzioni}</p>
      {:else if errore}
        <p class="errore">{errore}</p>
        <button class="indietro" onclick={() => aperto && apri(aperto)}><Icona nome="riprova" />{t.riprova}</button>
      {:else if spec && aperto.id === 'scheda'}
        <Opzioni {t} {spec} bind:scelte={scheda} />
      {:else if spec}
        <Opzioni {t} {spec} libreria={[...fissati, ...libreria]} escludi={scelto ?? ''} colore={dalVivo ? legameColore : undefined} bind:scelte pulsanteAttivo={(!!scelto || !!spec.senza_file) && !inLavoro} onavvia={avvia} avanzamento={lavoroNelPannello ? pannelloAvanzamento : undefined} tasti={segno('avvia')} />
        {#if !scelto && !spec.senza_file}<p class="aiuto">{t.scegli_un_file}</p>{:else if !scelto}<p class="aiuto">{t.senza_file_aiuto}</p>{/if}
      {/if}
    {:else}
    <h2 class="titolo-sezione">{t.strumenti_titolo}</h2>
    {#if !scelto}<p class="aiuto intro">{t.strumenti_aiuto}</p>{/if}

    {#each moduliVisibili as m (m.titolo)}
      <section class="modulo">
        <h3 class="titolo-modulo">{m.titolo}</h3>
        <ul>
          {#each m.strumenti as s (s.id)}
            <li>
              <button class="strumento" onclick={() => apri(s)}>
                <span class="nome">{s.nome}</span>
                <span class="aiuto">{s.aiuto}</span>
              </button>
            </li>
          {/each}
        </ul>
      </section>
    {/each}

    {#if imp.profilo && imp.profilo !== 'tutto'}
      <button class="indietro filtro" onclick={() => (mostraTutti = !mostraTutti)}>
        {mostraTutti ? t.solo_i_tuoi_strumenti : t.tutti_gli_strumenti}
      </button>
    {/if}

    {#each moduliFuturi as m (m)}
      <section class="modulo futuro">
        <h3 class="titolo-modulo">{m}</h3>
        <span class="presto">{t.presto}</span>
      </section>
    {/each}
    {/if}
  </aside>
</div>

<svelte:window onkeydown={premuto} />

<style>
  .finestra {
    display: grid;
    grid-template-columns: 264px 1fr 320px;
    grid-template-rows: var(--barra) 1fr;
    grid-template-areas:
      'barra barra barra'
      'libreria anteprima strumenti';
    height: 100vh;
  }

  /* ---- barra in alto */
  .barra {
    grid-area: barra;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 14px 0 84px; /* 84 px: spazio per i tre pulsanti della finestra */
    background: var(--pannello);
    border-bottom: 1px solid var(--bordo);
  }
  .marchio {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0.01em;
  }
  .marchio img {
    pointer-events: none;
  }
  .versione {
    font-size: 11px;
    color: var(--testo-3);
  }

  .impostazioni {
    line-height: 0;
    color: var(--testo-3);
    background: none;
    border: 0;
    cursor: pointer;
    padding: 0 4px;
  }
  .impostazioni:hover {
    color: var(--testo);
  }
  .barra {
    gap: 12px;
  }
  .versione {
    margin-left: auto;
  }
  /* il nome del progetto al centro della barra, come nei programmi del Mac */
  .titolo-progetto {
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
    max-width: 40%;
    font-size: 13px;
    font-weight: 500;
    color: var(--testo-2);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .modificato {
    color: var(--testo-3);
    font-weight: 400;
    margin-left: 4px;
  }
  .scheda h2.domanda {
    font-size: 16px;
    line-height: 1.3;
  }
  .azioni.divise {
    margin-top: 12px;
  }
  .spazio {
    flex: 1;
  }
  .filtro {
    margin: 4px 0 0;
  }

  /* ---- componenti: indicatore nella barra in alto durante uno scaricamento */
  .in-scarico {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font: inherit;
    font-size: 11px;
    font-variant-numeric: tabular-nums;
    color: var(--testo-2);
    background: var(--accento-velo);
    border: 1px solid var(--accento-linea);
    border-radius: 999px;
    padding: 2px 10px 2px 8px;
    cursor: pointer;
  }
  /* le pillole degli scaricamenti stanno insieme a destra, prima della versione */
  .scaricamenti {
    margin-left: auto;
    display: flex;
    gap: 6px;
  }
  .scaricamenti:empty {
    display: none;
  }
  .in-scarico:hover {
    color: var(--testo);
  }
  .scaricamenti:not(:empty) + .versione {
    margin-left: 0;
  }
  .barra-mini {
    width: 48px;
    height: 3px;
    border-radius: 999px;
    background: var(--binario);
    overflow: hidden;
  }
  .barra-mini span {
    display: block;
    height: 100%;
    background: var(--accento);
    transition: width 0.3s ease-out;
  }
  .barra-mini.indeterminata {
    position: relative;
  }
  .barra-mini.indeterminata span {
    position: absolute;
    width: 35%;
    animation: scorre-mini 1.3s cubic-bezier(0.45, 0, 0.55, 1) infinite;
  }
  @keyframes scorre-mini {
    from {
      left: -35%;
    }
    to {
      left: 100%;
    }
  }
  .rotella-mini {
    display: inline-block;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    border: 1.5px solid var(--accento-anello);
    border-top-color: var(--accento);
    animation: gira-mini 0.8s linear infinite;
  }
  @keyframes gira-mini {
    to {
      transform: rotate(360deg);
    }
  }
  .scheda.impostazioni-scheda {
    width: 600px;
    max-height: calc(100vh - 80px);
  }
  .corpo-imp {
    display: flex;
    flex-direction: column;
    gap: 16px;
    overflow-y: auto;
    min-height: 0;
    margin: 0 -8px;
    padding: 2px 8px;
  }
  .schede-imp {
    display: flex;
    gap: 2px;
    padding: 3px;
    background: var(--fondo);
    border: 1px solid var(--bordo);
    border-radius: 8px;
    align-self: flex-start;
  }
  .schede-imp button {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font: inherit;
    font-size: 12px;
    color: var(--testo-3);
    background: none;
    border: 0;
    border-radius: 6px;
    padding: 5px 14px;
    cursor: pointer;
  }
  .schede-imp button:hover {
    color: var(--testo);
  }
  .schede-imp button.sel {
    color: var(--testo);
    background: var(--rilievo);
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.4);
  }

  /* ---- primo avvio e impostazioni */
  .velo {
    position: fixed;
    inset: 0;
    z-index: 10;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(10, 10, 10, 0.78);
  }
  .scheda {
    width: 440px;
    max-width: calc(100vw - 48px);
    background: var(--pannello);
    border: 1px solid var(--bordo);
    border-radius: 10px;
    padding: 28px 30px 24px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .scheda.larga {
    width: 480px;
    gap: 16px;
  }
  .scheda h2 {
    font-size: 20px;
    font-weight: 600;
    margin: 4px 0 0;
  }
  .profili {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-top: 8px;
  }
  .profilo {
    text-align: left;
    font: inherit;
    color: inherit;
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 11px 12px;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .profilo:hover {
    border-color: var(--accento);
  }
  .profilo .nome {
    font-size: 13px;
    font-weight: 600;
  }
  .lingue {
    display: flex;
    gap: 14px;
    justify-content: center;
    margin-top: 6px;
  }
  .lingue button {
    font: inherit;
    font-size: 12px;
    color: var(--testo-3);
    background: none;
    border: 0;
    cursor: pointer;
  }
  .lingue button.sel {
    color: var(--testo);
    text-decoration: underline;
  }
  .campo {
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .etichetta {
    font-size: 12px;
    font-weight: 600;
    color: var(--testo-2);
  }
  .campo select {
    font: inherit;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 6px 8px;
  }
  .percorso-cartella {
    font-size: 12px;
    word-break: break-all;
    margin: 0;
  }
  .azioni {
    display: flex;
    gap: 8px;
    margin-top: 4px;
  }
  .azioni.fine {
    justify-content: flex-end;
  }
  /* ---- pannelli laterali */
  .pannello {
    background: var(--pannello);
    padding: 16px 16px 20px;
    overflow-y: auto;
  }
  .libreria {
    grid-area: libreria;
    border-right: 1px solid var(--bordo);
    display: flex;
    flex-direction: column;
  }
  .strumenti {
    grid-area: strumenti;
    border-left: 1px solid var(--bordo);
  }

  .titolo-sezione {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--testo-2);
    margin-bottom: 12px;
  }
  .aiuto {
    font-size: 12px;
    color: var(--testo-3);
    line-height: 1.4;
  }
  .vuoto-titolo {
    font-size: 13px;
    font-weight: 500;
    color: var(--testo-2);
    margin-bottom: 4px;
  }

  /* ---- libreria vuota: zona dove trascinare i file */
  .vuoto-libreria {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    padding: 24px 18px;
    border: 1px dashed var(--bordo);
    border-radius: var(--raggio);
  }
  .formati {
    margin-top: 10px;
    font-size: 11px;
    color: var(--testo-3);
    letter-spacing: 0.02em;
  }

  /* ---- anteprima */
  .anteprima {
    grid-area: anteprima;
    display: flex;
    align-items: center;
    justify-content: center;
    background: var(--fondo);
  }
  .vuoto-anteprima {
    max-width: 320px;
    text-align: center;
  }
  .segno {
    opacity: 0.16;
    margin-bottom: 18px;
    pointer-events: none;
  }

  /* ---- strumenti */
  .intro {
    margin-bottom: 18px;
  }
  .modulo {
    padding: var(--s3) 0 var(--s2);
    border-top: 1px solid var(--bordo);
  }
  .titolo-modulo {
    font-size: 13px;
    font-weight: 600;
    margin-bottom: 8px;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .strumento {
    width: calc(100% + 20px);
    text-align: left;
    font: inherit;
    color: inherit;
    background: none;
    border: 0;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    gap: 1px;
    padding: 5px 10px;
    margin: 0 -10px;
    border-radius: var(--raggio);
  }
  .strumento:disabled {
    cursor: default;
    opacity: 0.55;
  }
  .strumento:not(:disabled):hover {
    background: var(--rilievo);
  }
  .strumento .nome {
    font-size: 13px;
  }
  .titolo-strumento {
    display: flex;
    align-items: center;
    font-size: 15px;
    font-weight: 600;
    margin-bottom: var(--s3);
  }
  .indietro {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font: inherit;
    font-size: 12px;
    color: var(--testo-2);
    background: none;
    border: 0;
    padding: 0;
    margin-bottom: var(--s3);
    cursor: pointer;
  }
  .indietro:hover {
    color: var(--testo);
  }
  .errore {
    margin-bottom: var(--s2);
  }
  .futuro {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
  }
  .futuro .titolo-modulo {
    color: var(--testo-3);
    margin-bottom: 0;
  }
  .presto {
    font-size: 11px;
    color: var(--testo-3);
  }

  /* ---- libreria con file */
  .libreria.trascino {
    outline: 2px dashed var(--accento);
    outline-offset: -6px;
  }
  .testa-libreria {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
  }
  .nuova-cartella {
    background: none;
    border: 0;
    padding: 0 2px;
    margin: -4px -2px 0 0;
    cursor: pointer;
    color: var(--testo-3);
  }
  .nuova-cartella:hover {
    color: var(--testo);
  }
  .aggiungi-due .aggiungi {
    margin-top: 0;
  }
  .aggiungi-due {
    /* uno sotto l'altro: con l'icona i due nomi interi non stanno affiancati nella libreria */
    display: grid;
    grid-template-columns: 1fr;
    gap: 6px;
    margin-top: 12px;
  }
  .aggiungi {
    margin-top: 12px;
    font: inherit;
    font-size: 12px;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 7px 10px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    white-space: nowrap;
  }
  .aggiungi :global(.icona) {
    color: var(--testo-2);
  }

  /* ---- risultato nell'anteprima */
  .anteprima {
    align-items: stretch;
    justify-content: flex-start;
    overflow-y: auto;
  }
  .anteprima:has(.vuoto-anteprima) {
    align-items: center;
    justify-content: center;
  }
  .risultato {
    width: 100%;
    max-width: 760px;
    margin: 0 auto;
    padding: 28px 32px;
  }
  .nome-file {
    font-size: 18px;
    font-weight: 600;
  }
  .percorso {
    margin: 2px 0 18px;
    word-break: break-all;
  }
  /* lo zoom dell'anteprima (⌘+ ⌘− ⌘0) */
  .viste,
  .vivo-tela {
    zoom: var(--zoom, 1);
  }
  .velo.grande {
    z-index: 30;
    padding: var(--s5);
    cursor: zoom-out;
  }
  .velo.grande img {
    max-width: 100%;
    max-height: 100%;
    background: #fff;
    box-shadow: 0 16px 48px rgb(0 0 0 / 0.5);
  }
  .aggiorna-tutto {
    display: flex;
    align-items: center;
    gap: var(--s2);
    flex: none;
    font: inherit;
    font-size: 12px;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 5px var(--s2);
    margin-bottom: var(--s2);
    cursor: pointer;
  }
  .aggiorna-tutto .quante {
    margin-left: auto;
    color: var(--attenzione-testo);
    font-variant-numeric: tabular-nums;
  }
  .aggiorna-tutto .ferma {
    margin-left: auto;
    color: var(--testo-2);
  }
  .aggiorna-tutto:disabled {
    cursor: default;
    opacity: 0.6;
  }
  .senza-vista {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--s3);
    margin-top: 15vh;
    color: var(--testo-3);
    text-align: center;
  }
  .barra-esito {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 18px;
  }
  .barra-esito .indietro {
    margin-bottom: 0;
  }
  .fatto {
    font-size: 13px;
    font-weight: 600;
    color: var(--ok-testo);
  }
  .viste {
    margin: 0 0 20px;
  }
  .viste.griglia {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 12px;
  }
  .viste figure {
    margin: 0;
  }
  .viste img {
    display: block;
    max-width: 100%;
    max-height: 420px;
    margin: 0 auto;
    border: 1px solid var(--bordo);
    border-radius: 3px;
    background: #fff;
  }
  .viste.griglia img {
    max-height: 150px;
  }
  .viste figcaption {
    margin-top: 4px;
    font-size: 11px;
    color: var(--testo-2);
    text-align: center;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .risultato.vivo {
    max-width: none;
  }
  .testa-vivo {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 16px;
  }
  .copertina-vivo {
    display: block;
    max-width: 100%;
    max-height: calc(100vh - 230px);
    margin: 0 auto 18px;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.5), 0 8px 28px rgba(0, 0, 0, 0.35);
    transition: opacity 0.2s;
  }
  .vivo-tela.contagocce .copertina-vivo {
    cursor: crosshair;
    outline: 2px solid var(--accento);
    outline-offset: 3px;
  }
  .copertina-vivo.sbiadita {
    opacity: 0.75;
  }
  .chiedi {
    max-width: 320px;
    margin: 40px auto;
    display: flex;
    flex-direction: column;
    gap: 6px;
    text-align: center;
  }
  .chiedi input {
    font: inherit;
    font-size: 18px;
    text-align: center;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 8px;
    margin-top: 6px;
    -webkit-user-select: text;
    user-select: text;
  }
  .chiedi input:focus {
    outline: 1px solid var(--accento);
    border-color: var(--accento);
  }
  .misure summary {
    font-size: 12px;
    color: var(--testo-2);
    cursor: pointer;
    margin-bottom: 8px;
  }
  .rapporto {
    font-family: ui-monospace, 'SF Mono', Menlo, monospace;
    font-size: 12px;
    line-height: 1.5;
    color: var(--testo-2);
    margin: 0;
    -webkit-user-select: text;
    user-select: text;
  }
  .riga-rapporto {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    text-indent: -2ch;
  }
  .lavoro {
    display: flex;
    gap: 12px;
    align-items: flex-start;
  }
  .rotella {
    width: 16px;
    height: 16px;
    margin-top: 2px;
    border: 2px solid var(--bordo);
    border-top-color: var(--accento);
    border-radius: 50%;
    animation: gira 0.8s linear infinite;
  }
  @keyframes gira {
    to {
      transform: rotate(360deg);
    }
  }
</style>
