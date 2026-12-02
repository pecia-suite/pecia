<script lang="ts" module>
  /** Un file della libreria; `cartella` è la cartella della libreria («Interni/Capitoli»), vuota = alla radice. */
  export type Voce = { percorso: string; nome: string; cartella: string };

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

  let {
    voci = $bindable([]),
    cartelle = $bindable([]),
    scelto = $bindable(null),
    t,
    ontogli,
  }: {
    voci: Voce[];
    cartelle: string[];
    scelto: string | null;
    t: Testi;
    ontogli: (percorso: string) => void;
  } = $props();

  const chiuse = new SvelteSet<string>();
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

  // il menu «⋯» è un <select> nativo invisibile sopra il pulsante: si apre il menu del Mac
  function azioneCartella(c: string, e: Event) {
    const s = e.currentTarget as HTMLSelectElement;
    const a = s.value;
    s.value = '';
    if (a === 'nuova') nuova(c);
    else if (a === 'rinomina') modificaNome(c);
    else if (a === 'togli') togliCartella(c);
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
            ⋯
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
      <button class="file" onclick={() => (scelto = v.percorso)} title={v.percorso}>{v.nome}</button>
      {#if cartelle.length}
        <span class="menu" title={t.sposta_in}>
          ⋯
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
      <button class="togli" onclick={() => ontogli(v.percorso)} title={t.rimuovi} aria-label={t.rimuovi}>×</button>
    </li>
  {/each}
{/snippet}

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
    /* il nome del file allineato a quello della cartella che lo contiene */
    padding: 6px 8px 6px calc(8px + var(--rientro));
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
  /* «⋯» e «×» si vedono passando sopra la riga, o sul file scelto */
  .menu,
  .togli {
    color: var(--testo-3);
    visibility: hidden;
  }
  .voce:hover .menu,
  .voce:hover .togli,
  .voce.attivo .menu,
  .voce.attivo .togli,
  .riga:hover .menu {
    visibility: visible;
  }
  .menu {
    position: relative;
    padding: 2px 6px;
    font-size: 13px;
    line-height: 1;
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
    font: inherit;
    background: none;
    border: 0;
    padding: 4px 8px 4px 2px;
    cursor: pointer;
  }
  .errore {
    font-size: 12px;
    color: #e8a07a;
    line-height: 1.4;
    margin: 6px 0 0;
  }
</style>
