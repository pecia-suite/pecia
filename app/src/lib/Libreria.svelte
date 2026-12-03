<script lang="ts" module>
  /** Un file della libreria; `cartella` è la cartella della libreria («Interni/Capitoli»), vuota = alla radice. */
  /** ruolo = il ruolo del file nel libro (vuoto finché Pecia non l'ha riconosciuto); incerto = da confermare */
  export type Voce = { percorso: string; nome: string; cartella: string; ruolo?: string; incerto?: boolean };
  export const RUOLI = ['manoscritto', 'interno', 'copertina', 'immagini', 'materiali', 'altri'] as const;
  export type Ruolo = (typeof RUOLI)[number];
  /** Uno strumento usato su un file, come riga sotto il file (struttura del progetto, passo 3).
   *  motivo: perché è da rifare (il file o le scelte sono cambiati dopo il lavoro). */
  export type Operazione = {
    strumento: string;
    nome: string;
    stato: 'aggiornata' | 'da_rifare' | 'lavoro' | 'errore';
    motivo?: '' | 'file' | 'scelte';
    /** l'occhio chiuso: «Aggiorna tutto» la salta */
    spenta?: boolean;
  };

  /** «A/B/C» → ["A", "A/B", "A/B/C"]: una cartella porta con sé quelle che la contengono. */
  export function conGenitori(c: string): string[] {
    const parti = c.split('/').filter(Boolean);
    return parti.map((_, i) => parti.slice(0, i + 1).join('/'));
  }
  export function ordina(cartelle: string[]): string[] {
    return [...new Set(cartelle)].sort((a, b) => a.localeCompare(b, undefined, { sensitivity: 'base' }));
  }
</script>

<script lang="ts">
  // La libreria come albero: cartelle del progetto (come i contenitori di Premiere), indipendenti dal disco.
  // Le cartelle aperte o chiuse si ricordano solo finché l'app resta aperta.
  import { SvelteSet } from 'svelte/reactivity';
  import { tick } from 'svelte';
  import type { Testi } from './testi';
  import Icona, { type NomeIcona } from './Icona.svelte';

  let {
    voci = $bindable([]),
    cartelle = $bindable([]),
    fissati = $bindable([]),
    scelto = $bindable(null),
    t,
    ontogli,
    scorciatoiaRimuovi = '',
    operazioni = {},
    operazioneAperta = null,
    onoperazione = () => {},
    onocchio = () => {},
  }: {
    voci: Voce[];
    cartelle: string[];
    /** i file «sempre disponibili» in tutti i progetti (stanno nelle impostazioni, non nel progetto) */
    fissati: Voce[];
    scelto: string | null;
    t: Testi;
    ontogli: (percorso: string) => void;
    /** la scorciatoia di «Rimuovi dalla libreria», per il suggerimento */
    scorciatoiaRimuovi?: string;
    /** le operazioni di ogni file, per percorso */
    operazioni?: Record<string, Operazione[]>;
    /** lo strumento aperto a destra (la sua riga sotto il file scelto si vede accesa) */
    operazioneAperta?: string | null;
    onoperazione?: (percorso: string, strumento: string) => void;
    onocchio?: (percorso: string, strumento: string) => void;
  } = $props();

  const titoloOperazione = (o: Operazione) =>
    o.stato === 'da_rifare'
      ? o.motivo === 'file'
        ? t.op_file_cambiato
        : t.op_scelte_cambiate
      : t.op_apri.replace('{nome}', o.nome);
  const scrittaStato = (o: Operazione) =>
    o.stato === 'lavoro' ? t.op_in_corso : o.spenta ? t.op_spenta : o.stato === 'da_rifare' ? t.op_da_rifare : o.stato === 'errore' ? t.op_errore : '';

  const chiuse = new SvelteSet<string>();
  // i file con le operazioni chiuse (il triangolino compare quando sono più di tre)
  const opChiuse = new SvelteSet<string>();
  const MOLTE = 3;
  // chiuse, si vede lo stato che chiede più attenzione
  const peggiore = (ops: Operazione[]) =>
    (['lavoro', 'errore', 'da_rifare', 'aggiornata'] as const).find((s) => ops.some((o) => o.stato === s && (!o.spenta || s === 'lavoro'))) ??
    'aggiornata';
  // la cartella col nome in modifica (rinomina, o appena creata)
  let inModifica = $state<string | null>(null);
  let nomeNuovo = $state('');
  let errore = $state('');
  let campo = $state<HTMLInputElement | null>(null);

  const genitore = (c: string) => (c.includes('/') ? c.slice(0, c.lastIndexOf('/')) : '');
  const ultimo = (c: string) => c.slice(c.lastIndexOf('/') + 1);
  const figlie = (g: string) => cartelle.filter((c) => genitore(c) === g);
  const fileIn = (g: string) => voci.filter((v) => (v.cartella || '') === g);
  const dentro = (c: string, x: string) => x === c || x.startsWith(c + '/');
  const quanti = (c: string) => voci.filter((v) => v.cartella && dentro(c, v.cartella)).length;

  async function modificaNome(c: string) {
    errore = '';
    inModifica = c;
    nomeNuovo = ultimo(c);
    await tick();
    campo?.focus();
    campo?.select();
  }

  /** Una cartella nuova dentro `g` (vuoto = alla radice), con il nome subito da scrivere, come nel Finder. */
  export async function nuova(g = '') {
    let nome = t.cartella_nuova;
    for (let i = 2; cartelle.includes(g ? `${g}/${nome}` : nome); i++) nome = `${t.cartella_nuova} ${i}`;
    const c = g ? `${g}/${nome}` : nome;
    cartelle = ordina([...cartelle, ...conGenitori(c)]);
    if (g) chiuse.delete(g);
    await modificaNome(c);
  }

  function confermaNome() {
    const vecchia = inModifica;
    if (vecchia === null) return;
    const nome = nomeNuovo.trim();
    if (!nome || nome === ultimo(vecchia)) {
      inModifica = null;
      return;
    }
    if (nome.includes('/')) {
      errore = t.cartella_nome_barra;
      return;
    }
    const g = genitore(vecchia);
    const nuovaC = g ? `${g}/${nome}` : nome;
    if (cartelle.includes(nuovaC)) {
      errore = t.cartella_nome_doppio;
      return;
    }
    // la cartella e tutto quello che contiene cambiano nome
    const rinomina = (x: string) => (dentro(vecchia, x) ? nuovaC + x.slice(vecchia.length) : x);
    cartelle = ordina(cartelle.map(rinomina));
    voci = voci.map((v) => (v.cartella ? { ...v, cartella: rinomina(v.cartella) } : v));
    if (chiuse.has(vecchia)) {
      chiuse.delete(vecchia);
      chiuse.add(nuovaC);
    }
    errore = '';
    inModifica = null;
  }
  function tasto(e: KeyboardEvent) {
    if (e.key === 'Enter') confermaNome();
    else if (e.key === 'Escape') {
      errore = '';
      inModifica = null;
    }
  }

  /** Toglie la cartella e quelle che contiene; i loro file tornano alla radice della libreria (non si cancellano). */
  function togliCartella(c: string) {
    cartelle = cartelle.filter((x) => !dentro(c, x));
    voci = voci.map((v) => (v.cartella && dentro(c, v.cartella) ? { ...v, cartella: '' } : v));
  }

  function sposta(percorso: string, cartella: string) {
    voci = voci.map((v) => (v.percorso === percorso ? { ...v, cartella } : v));
    if (cartella) chiuse.delete(cartella);
  }

  // la puntina: un file del progetto diventa sempre disponibile, e viceversa torna alla radice del progetto
  function fissa(p: string) {
    const v = voci.find((x) => x.percorso === p);
    if (!v) return;
    voci = voci.filter((x) => x.percorso !== p);
    if (!fissati.some((x) => x.percorso === p)) fissati = [...fissati, { ...v, cartella: '' }];
  }
  function sfissa(p: string) {
    const v = fissati.find((x) => x.percorso === p);
    if (!v) return;
    fissati = fissati.filter((x) => x.percorso !== p);
    if (!voci.some((x) => x.percorso === p)) voci = [...voci, { ...v, cartella: '' }];
  }
  function togliFissato(p: string) {
    fissati = fissati.filter((x) => x.percorso !== p);
    if (scelto === p) scelto = voci[0]?.percorso ?? null;
  }

  // il menu «⋯» è un <select> nativo invisibile sopra il pulsante: si apre il menu del Mac
  function azioneCartella(c: string, e: Event) {
    const s = e.currentTarget as HTMLSelectElement;
    const a = s.value;
    s.value = '';
    if (a === 'nuova') nuova(c);
    else if (a === 'rinomina') modificaNome(c);
    else if (a === 'togli') togliCartella(c);
  }
  // il ruolo: l'icona a sinistra del file è un menu; scegliere (anche lo stesso ruolo) lo conferma
  const nomeRuolo = (r: string) => (t as unknown as Record<string, string>)['ruolo_' + r] ?? r;
  const iconaRuolo = (r: string | undefined) => ('ruolo-' + (r && (RUOLI as readonly string[]).includes(r) ? r : 'altri')) as NomeIcona;
  const titoloRuolo = (v: Voce) =>
    v.incerto ? t.ruolo_da_confermare.replace('{ruolo}', nomeRuolo(v.ruolo ?? '')) : `${t.ruolo}: ${nomeRuolo(v.ruolo ?? 'altri')}`;
  function scegliRuolo(p: string, e: Event) {
    const s = e.currentTarget as HTMLSelectElement;
    const r = s.value;
    s.value = '';
    if (r) voci = voci.map((v) => (v.percorso === p ? { ...v, ruolo: r, incerto: false } : v));
  }
  function azioneFile(p: string, e: Event) {
    const s = e.currentTarget as HTMLSelectElement;
    const a = s.value;
    s.value = '';
    if (a.startsWith('in:')) sposta(p, a.slice(3));
  }
</script>

{#snippet ramo(g: string, livello: number)}
  {#each figlie(g) as c (c)}
    <li class="cartella" style:--livello={livello}>
      {#if inModifica === c}
        <div class="riga">
          <span class="freccia aperta" aria-hidden="true"></span>
          <input
            class="nome-cartella"
            bind:this={campo}
            bind:value={nomeNuovo}
            onkeydown={tasto}
            onblur={confermaNome}
            spellcheck="false"
            aria-label={t.cartella_rinomina}
          />
        </div>
      {:else}
        <div class="riga">
          <button class="apri" onclick={() => (chiuse.has(c) ? chiuse.delete(c) : chiuse.add(c))} ondblclick={() => modificaNome(c)} aria-expanded={!chiuse.has(c)}>
            <span class="freccia" class:aperta={!chiuse.has(c)} aria-hidden="true"></span>
            <svg class="icona" viewBox="0 0 16 16" aria-hidden="true"><path d="M1.5 4.5v8a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1v-6.5a1 1 0 0 0-1-1H8L6.5 3h-4a1 1 0 0 0-1 1.5z" /></svg>
            <span class="nome">{ultimo(c)}</span>
            <span class="quanti">{quanti(c) || ''}</span>
          </button>
          <span class="menu" title={t.cartella_azioni}>
            <Icona nome="azioni" />
            <select aria-label={t.cartella_azioni} onchange={(e) => azioneCartella(c, e)}>
              <option value="" disabled selected hidden></option>
              <option value="nuova">{t.cartella_nuova_dentro}</option>
              <option value="rinomina">{t.cartella_rinomina}</option>
              <option value="togli">{t.cartella_togli}</option>
            </select>
          </span>
        </div>
      {/if}
      {#if !chiuse.has(c)}
        <ul>{@render ramo(c, livello + 1)}</ul>
      {/if}
    </li>
  {/each}
  {#each fileIn(g) as v (v.percorso)}
    <li class="voce" class:attivo={v.percorso === scelto} style:--livello={livello}>
      <span class="ruolo" class:incerto={v.incerto} class:attesa={!v.ruolo} title={v.ruolo ? titoloRuolo(v) : ''}>
        <Icona nome={iconaRuolo(v.ruolo)} size={14} />
        {#if v.ruolo}
          <select aria-label={titoloRuolo(v)} onchange={(e) => scegliRuolo(v.percorso, e)}>
            <option value="" disabled selected hidden></option>
            <optgroup label={t.ruolo}>
              {#each RUOLI as r (r)}
                <option value={r}>{r === v.ruolo && !v.incerto ? '✓ ' : '   '}{nomeRuolo(r)}</option>
              {/each}
            </optgroup>
          </select>
        {/if}
      </span>
      <button class="file" onclick={() => (scelto = v.percorso)} title={v.percorso}>{v.nome}</button>
      {#if cartelle.length}
        <span class="menu" title={t.sposta_in}>
          <Icona nome="azioni" />
          <select aria-label={t.sposta_in} onchange={(e) => azioneFile(v.percorso, e)}>
            <option value="" disabled selected hidden></option>
            <optgroup label={t.sposta_in}>
              <option value="in:" disabled={!v.cartella}>{t.sposta_radice}</option>
              {#each cartelle as c (c)}
                <option value={'in:' + c} disabled={v.cartella === c}>{' '.repeat(c.split('/').length - 1)}{ultimo(c)}</option>
              {/each}
            </optgroup>
          </select>
        </span>
      {/if}
      <button class="puntina" onclick={() => fissa(v.percorso)} title={t.fissa} aria-label={t.fissa}><Icona nome="puntina" /></button>
      <button class="togli" onclick={() => ontogli(v.percorso)} title={`${t.rimuovi} ${scorciatoiaRimuovi}`} aria-label={t.rimuovi}><Icona nome="rimuovi" /></button>
    </li>
    {@const ops = operazioni[v.percorso] ?? []}
    {#if ops.length > MOLTE}
      {@const chiusa = opChiuse.has(v.percorso)}
      <li class="operazione gruppo" style:--livello={livello}>
        <button
          aria-expanded={!chiusa}
          title={chiusa ? t.op_mostra : t.op_nascondi}
          onclick={() => (chiusa ? opChiuse.delete(v.percorso) : opChiuse.add(v.percorso))}
        >
          <span class="freccia" class:aperta={!chiusa} aria-hidden="true"></span>
          <span class="nome">{t.op_quante.replace('{n}', String(ops.length))}</span>
          {#if chiusa}<span class="stato {peggiore(ops)}" aria-hidden="true"></span>{/if}
        </button>
      </li>
    {/if}
    {#each ops.length > MOLTE && opChiuse.has(v.percorso) ? [] : ops as o (o.strumento)}
      <li class="operazione riga" class:attiva={v.percorso === scelto && o.strumento === operazioneAperta} class:spenta={o.spenta} style:--livello={livello}>
        <button class="apri" onclick={() => onoperazione(v.percorso, o.strumento)} title={titoloOperazione(o)}>
          <span class="stato {o.stato}" aria-hidden="true"></span>
          <span class="nome">{o.nome}</span>
          {#if scrittaStato(o)}<span class="scritta {o.stato}">{scrittaStato(o)}</span>{/if}
        </button>
        <button
          class="occhio"
          aria-pressed={!!o.spenta}
          title={o.spenta ? t.op_accendi : t.op_spegni}
          aria-label={`${o.spenta ? t.op_accendi : t.op_spegni} · ${o.nome}`}
          onclick={() => onocchio(v.percorso, o.strumento)}
        >
          <Icona nome={o.spenta ? 'occhio-spento' : 'occhio'} />
        </button>
      </li>
    {/each}
  {/each}
{/snippet}

{#if fissati.length}
  <h3 class="sezione">{t.fissati_titolo}</h3>
  <ul class="fissati">
    {#each fissati as v (v.percorso)}
      <li class="voce" class:attivo={v.percorso === scelto}>
        <button class="file" onclick={() => (scelto = v.percorso)} title={v.percorso}>{v.nome}</button>
        <button class="puntina fissata" onclick={() => sfissa(v.percorso)} title={t.sfissa} aria-label={t.sfissa}><Icona nome="puntina" /></button>
        <button class="togli" onclick={() => togliFissato(v.percorso)} title={t.togli_fissato} aria-label={t.togli_fissato}><Icona nome="rimuovi" /></button>
      </li>
    {/each}
  </ul>
  <h3 class="sezione">{t.fissati_progetto}</h3>
{/if}
<ul class="albero">{@render ramo('', 0)}</ul>
{#if errore}<p class="errore">{errore}</p>{/if}

<style>
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .albero {
    flex: 1;
  }
  .albero:empty {
    display: none;
  }
  li {
    --rientro: calc(var(--livello, 0) * 14px);
  }
  .voce,
  .riga {
    display: flex;
    align-items: center;
    border-radius: var(--raggio);
  }
  .voce.attivo {
    background: var(--rilievo);
  }
  .file,
  .apri {
    flex: 1;
    min-width: 0;
    text-align: left;
    font: inherit;
    font-size: 13px;
    color: inherit;
    background: none;
    border: 0;
    cursor: pointer;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .file {
    padding: 6px 8px 6px 4px;
  }
  .fissati .file {
    padding-left: 8px;
  }
  /* l'icona del ruolo, allineata con l'icona della cartella che contiene il file; è anche il menu dei ruoli */
  .ruolo {
    position: relative;
    display: flex;
    align-items: center;
    flex: none;
    margin-left: calc(14px + var(--rientro));
    padding: 2px;
    border-radius: 3px;
    color: var(--testo-3);
  }
  .ruolo:hover {
    color: var(--testo);
  }
  .ruolo.attesa {
    opacity: 0.35;
  }
  /* da confermare: l'icona nel colore d'accento, con un punto */
  .ruolo.incerto {
    color: var(--accento);
  }
  .ruolo.incerto::after {
    content: '';
    position: absolute;
    top: 0;
    right: -1px;
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: var(--accento);
  }
  .ruolo select {
    position: absolute;
    inset: 0;
    width: 100%;
    opacity: 0;
    cursor: pointer;
  }
  .apri {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 6px 8px 6px calc(2px + var(--rientro));
    color: var(--testo-2);
  }
  .apri .nome {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .quanti {
    font-size: 11px;
    color: var(--testo-3);
    font-variant-numeric: tabular-nums;
  }
  /* il triangolo che si apre, come nel Finder */
  .freccia {
    flex: none;
    width: 0;
    height: 0;
    border-style: solid;
    border-width: 4px 0 4px 6px;
    border-color: transparent transparent transparent var(--testo-3);
    transition: transform 0.12s ease;
  }
  .freccia.aperta {
    transform: rotate(90deg);
  }
  .icona {
    flex: none;
    width: 14px;
    height: 14px;
    fill: none;
    stroke: var(--testo-3);
    stroke-width: 1.1;
  }
  .nome-cartella {
    flex: 1;
    min-width: 0;
    margin: 2px 6px 2px calc(12px + var(--rientro));
    font: inherit;
    font-size: 13px;
    color: var(--testo);
    background: var(--fondo);
    border: 1px solid var(--accento);
    border-radius: 4px;
    padding: 3px 6px;
    outline: none;
    -webkit-user-select: text;
    user-select: text;
  }
  .freccia + .nome-cartella {
    margin-left: 6px;
  }
  .riga:has(.nome-cartella) {
    padding-left: calc(2px + var(--rientro));
  }
  .sezione {
    font-size: 11px;
    font-weight: 500;
    color: var(--testo-3);
    margin: 4px 0 4px 8px;
  }
  .fissati {
    margin-bottom: 10px;
  }
  /* «⋯», puntina e «×» si vedono passando sopra la riga, o sul file scelto; la puntina dei fissati sempre */
  .menu,
  .togli,
  .puntina {
    color: var(--testo-3);
  }
  .voce .menu,
  .voce .togli,
  .voce .puntina:not(.fissata),
  .riga .menu {
    display: none;
  }
  .voce:hover .menu,
  .voce:hover .togli,
  .voce:hover .puntina:not(.fissata),
  .voce.attivo .menu,
  .voce.attivo .togli,
  .voce.attivo .puntina:not(.fissata),
  .riga:hover .menu,
  .voce .menu:focus-within,
  .riga .menu:focus-within {
    display: flex;
  }
  .puntina {
    background: none;
    border: 0;
    padding: 2px 4px;
    cursor: pointer;
    line-height: 0;
  }
  .puntina.fissata :global(svg) {
    fill: currentColor;
  }
  .puntina:hover {
    color: var(--testo);
  }
  .menu {
    position: relative;
    display: flex;
    align-items: center;
    padding: 2px 4px;
  }
  .menu:hover,
  .togli:hover {
    color: var(--testo);
  }
  .menu select {
    position: absolute;
    inset: 0;
    width: 100%;
    opacity: 0;
    cursor: pointer;
  }
  .togli {
    background: none;
    border: 0;
    padding: 4px 8px 4px 2px;
    cursor: pointer;
    line-height: 0;
  }
  /* le operazioni sotto il file, rientrate sotto il suo nome, come gli effetti sotto un livello */
  .operazione button {
    display: flex;
    align-items: center;
    gap: 7px;
    width: 100%;
    padding: 3px 8px 3px calc(36px + var(--rientro));
    font: inherit;
    font-size: 12px;
    color: var(--testo-2);
    text-align: left;
    background: none;
    border: 0;
    border-radius: var(--raggio);
    cursor: pointer;
  }
  .operazione.gruppo button {
    padding-left: calc(24px + var(--rientro));
    color: var(--testo-3);
  }
  .operazione.gruppo .nome {
    font-size: 11px;
  }
  .operazione button:hover {
    color: var(--testo);
  }
  .operazione.attiva button {
    color: var(--testo);
    background: var(--rilievo);
  }
  /* l'occhio: si vede passando sulla riga; resta quando l'operazione è spenta */
  .operazione.riga {
    display: flex;
    align-items: center;
    border-radius: var(--raggio);
  }
  .operazione.riga .apri {
    flex: 1;
    min-width: 0;
  }
  .operazione.riga .occhio {
    display: none;
    flex: none;
    width: auto;
    padding: 2px 6px;
  }
  .operazione.riga:hover .occhio,
  .operazione.riga:focus-within .occhio,
  .operazione.riga.spenta .occhio {
    display: flex;
  }
  .operazione.spenta .nome,
  .operazione.spenta .scritta {
    color: var(--testo-3);
  }
  .operazione.spenta .stato {
    opacity: 0.35;
  }
  .operazione .nome {
    flex: 1;
    min-width: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  /* lo stato: un pallino pieno = aggiornata; vuoto e colorato = da rifare; che pulsa = in corso */
  .stato {
    flex: none;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--testo-3);
  }
  .stato.aggiornata {
    background: var(--ok);
  }
  .stato.da_rifare {
    background: none;
    box-shadow: inset 0 0 0 1.5px var(--attenzione);
  }
  .stato.errore {
    background: var(--errore);
  }
  .stato.lavoro {
    background: var(--accento);
    animation: pulsa 1s ease-in-out infinite alternate;
  }
  @keyframes pulsa {
    from {
      opacity: 1;
    }
    to {
      opacity: 0.3;
    }
  }
  .scritta {
    flex: none;
    font-size: 11px;
    color: var(--testo-3);
  }
  .scritta.da_rifare {
    color: var(--attenzione);
  }
  .scritta.errore {
    color: var(--errore);
  }
  .errore {
    margin-top: var(--s2);
  }
</style>
