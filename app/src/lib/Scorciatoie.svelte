<script lang="ts">
  // Impostazioni › Scorciatoie: l'elenco per menu con la ricerca; un clic sulla combinazione, poi si preme
  // quella nuova. Si salvano nelle impostazioni (non nel progetto); gli strumenti partono senza.
  import type { Testi } from './testi';
  import { COMANDI, daTasto, diSistema, effettiva, simboli } from './scorciatoie';

  let {
    t,
    personali,
    strumenti,
    onsalva,
    oncattura,
  }: {
    t: Testi;
    personali: Record<string, string>;
    strumenti: { id: string; nome: string }[];
    onsalva: (nuove: Record<string, string>) => void;
    /** mentre si aspetta il tasto nuovo i menu del Mac devono lasciarlo arrivare qui */
    oncattura: (attiva: boolean) => void;
  } = $props();

  let cerca = $state('');
  let attesa = $state<string | null>(null);
  let avviso = $state<{ id: string; testo: string; combo?: string; altro?: string } | null>(null);

  const nomi = $derived(t.menu as Record<string, string>);
  const voci = $derived([
    ...COMANDI.map((c) => ({ id: c.id, gruppo: nomi['menu_' + c.gruppo], nome: (nomi[c.id] ?? c.id).replace('…', '') })),
    ...strumenti.map((s) => ({ id: 'strumento:' + s.id, gruppo: t.sc_apri_strumento, nome: s.nome })),
  ]);
  const trovate = $derived(voci.filter((v) => (v.nome + ' ' + v.gruppo).toLowerCase().includes(cerca.trim().toLowerCase())));
  const gruppi = $derived([...new Set(trovate.map((v) => v.gruppo))]);
  const nomeDi = (id: string) => voci.find((v) => v.id === id)?.nome ?? id;

  function ascolta(id: string) {
    avviso = null;
    attesa = id;
    oncattura(true);
  }
  function smetti() {
    attesa = null;
    oncattura(false);
  }
  function assegna(id: string, combo: string, togliA?: string) {
    const nuove = { ...personali, [id]: combo };
    if (togliA) nuove[togliA] = '';
    // quella uguale alla predefinita non serve ricordarla
    for (const [k, v] of Object.entries(nuove)) {
      if (v === (COMANDI.find((c) => c.id === k)?.predefinita ?? '')) delete nuove[k];
    }
    avviso = null;
    onsalva(nuove);
  }
  function tasto(e: KeyboardEvent) {
    const id = attesa;
    if (!id) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    const combo = daTasto(e);
    if (!combo) return;
    if (combo === 'Escape') return smetti();
    if (combo === 'Backspace') {
      smetti();
      return assegna(id, '');
    }
    const comando = COMANDI.find((c) => c.id === id);
    const nelMenu = comando ? comando.menu : true;
    if (diSistema(combo)) avviso = { id, testo: t.sc_sistema.replace('{combo}', simboli(combo, t.sc_spazio)) };
    else if (nelMenu && !/(CmdOrCtrl|Ctrl|Alt)\+|^F\d/.test(combo)) avviso = { id, testo: t.sc_serve_modificatore };
    else {
      const altro = voci.find((v) => v.id !== id && effettiva(v.id, personali) === combo);
      if (altro) avviso = { id, combo, altro: altro.id, testo: t.sc_usata.replace('{combo}', simboli(combo, t.sc_spazio)).replace('{nome}', nomeDi(altro.id)) };
      else assegna(id, combo);
    }
    smetti();
  }
</script>

<svelte:window onkeydowncapture={tasto} />

<input class="cerca" type="search" placeholder={t.sc_cerca} aria-label={t.sc_cerca} bind:value={cerca} spellcheck="false" />

{#each gruppi as g (g)}
  <section>
    <h3>{g}</h3>
    {#each trovate.filter((v) => v.gruppo === g) as v (v.id)}
      {@const ora = effettiva(v.id, personali)}
      <div class="riga">
        <span class="nome">{v.nome}</span>
        <button class="combo" class:attesa={attesa === v.id} class:vuota={!ora} onclick={() => (attesa === v.id ? smetti() : ascolta(v.id))}>
          {attesa === v.id ? t.sc_premi : ora ? simboli(ora, t.sc_spazio) : '—'}
        </button>
      </div>
      {#if avviso?.id === v.id}
        <p class="avviso">
          {avviso.testo}
          {#if avviso.combo}
            <button class="secondario" onclick={() => assegna(v.id, avviso!.combo!, avviso!.altro)}>{t.sc_sostituisci}</button>
            <button class="secondario" onclick={() => (avviso = null)}>{t.annulla}</button>
          {/if}
        </p>
      {/if}
    {/each}
  </section>
{/each}

<div class="fondo">
  <p class="nota">{t.sc_nota}</p>
  <button class="secondario" disabled={!Object.keys(personali).length} onclick={() => onsalva({})}>{t.sc_ripristina}</button>
</div>

<style>
  .cerca {
    font: inherit;
    font-size: 13px;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 6px var(--s2);
    -webkit-user-select: text;
    user-select: text;
  }
  h3 {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--testo-2);
    margin-bottom: var(--s1);
  }
  .riga {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--s3);
    padding: 3px 0;
    border-bottom: 1px solid var(--bordo);
  }
  .nome {
    font-size: 13px;
  }
  .combo {
    min-width: 96px;
    font: inherit;
    font-size: 12px;
    font-variant-numeric: tabular-nums;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 3px var(--s2);
    cursor: pointer;
  }
  .combo.vuota {
    color: var(--testo-3);
  }
  .combo.attesa {
    border-color: var(--accento);
    color: var(--testo-2);
  }
  .avviso {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--s2);
    font-size: 12px;
    color: var(--attenzione-testo);
    padding: var(--s1) 0 var(--s2);
  }
  .fondo {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--s3);
  }
  .nota {
    font-size: 12px;
    color: var(--testo-3);
  }
  button:disabled {
    opacity: 0.5;
    cursor: default;
  }
</style>
