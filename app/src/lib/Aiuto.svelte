<script lang="ts" module>
  // Una sola didascalia aperta alla volta in tutta l'app.
  const stato = $state({ aperta: 0 });
  let contatore = 0;
</script>

<script lang="ts">
  // Il «?» d'aiuto: un cerchio grigio dopo un'etichetta; un clic apre una piccola didascalia accanto.
  // Si chiude con un clic fuori, con Esc o con un altro clic sul «?». Si raggiunge con Tab, si apre con Spazio.
  import { tick } from 'svelte';

  let { testo, etichetta = 'Aiuto' }: { testo: string; etichetta?: string } = $props();

  const id = ++contatore;
  const idDidascalia = `aiuto-${id}`;
  const aperta = $derived(stato.aperta === id);

  let bottone = $state<HTMLButtonElement | null>(null);
  let didascalia = $state<HTMLDivElement | null>(null);
  // posizione della didascalia (fissa rispetto alla finestra, così non la taglia il pannello) e della freccia
  let pos = $state({ x: 0, y: 0, freccia: 0, sopra: false, pronta: false });

  const MARGINE = 8;

  async function colloca() {
    await tick();
    if (!bottone || !didascalia) return;
    const b = bottone.getBoundingClientRect();
    const larga = didascalia.offsetWidth;
    const centro = b.left + b.width / 2;
    const x = Math.max(MARGINE, Math.min(centro - 18, window.innerWidth - larga - MARGINE));
    const alta = didascalia.offsetHeight;
    // sotto il «?», oppure sopra se sotto non c'è posto
    const sopra = b.bottom + 8 + alta > window.innerHeight - MARGINE && b.top - 8 - alta > MARGINE;
    pos = { x, y: sopra ? b.top - 8 - alta : b.bottom + 8, freccia: centro - x, sopra, pronta: true };
  }

  function alterna(e: MouseEvent) {
    e.stopPropagation();
    if (aperta) stato.aperta = 0;
    else {
      pos = { ...pos, pronta: false };
      stato.aperta = id;
      colloca();
    }
  }

  function clicFuori(e: PointerEvent) {
    if (!aperta) return;
    const n = e.target as Node;
    // un evento sulla radice della pagina non viene da un clic vero (l'interfaccia copre tutta la finestra):
    // lo manda il sistema quando la finestra si attiva o è comandata dal fondo, e chiuderebbe la didascalia da solo
    if (n === document.documentElement) return;
    if (bottone?.contains(n) || didascalia?.contains(n)) return;
    stato.aperta = 0;
  }
  function tasto(e: KeyboardEvent) {
    if (aperta && e.key === 'Escape') {
      e.stopPropagation();
      stato.aperta = 0;
      bottone?.focus();
    }
  }
  // se il pannello scorre o la finestra cambia misura, la didascalia segue il «?»
  // (chiuderla qui la faceva sparire da sola: la finestra manda questi eventi anche senza che l'utente faccia nulla)
  function segui() {
    if (aperta) colloca();
  }
</script>

<svelte:window onpointerdown={clicFuori} onkeydown={tasto} onresize={segui} />
<svelte:document onscrollcapture={segui} />

<button
  bind:this={bottone}
  type="button"
  class="punto"
  class:aperto={aperta}
  aria-label={etichetta}
  aria-expanded={aperta}
  aria-describedby={aperta ? idDidascalia : undefined}
  onclick={alterna}>?</button
>
{#if aperta}
  <div
    bind:this={didascalia}
    id={idDidascalia}
    role="tooltip"
    class="didascalia"
    class:sopra={pos.sopra}
    style:left="{pos.x}px"
    style:top="{pos.y}px"
    style:--freccia="{pos.freccia}px"
    style:visibility={pos.pronta ? undefined : 'hidden'}
  >
    {testo}
  </div>
{/if}

<style>
  .punto {
    flex: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 14px;
    height: 14px;
    padding: 0;
    margin: 0 0 0 4px;
    border: 0;
    border-radius: 50%;
    background: var(--bordo);
    color: var(--testo-3);
    font: inherit;
    font-size: 10px;
    font-weight: 600;
    line-height: 1;
    cursor: pointer;
    vertical-align: 0.05em;
    transition:
      color 0.12s ease,
      background 0.12s ease;
  }
  .punto:hover,
  .punto.aperto {
    color: var(--testo);
    background: var(--bordo-forte);
  }
  .punto:focus-visible {
    outline: 2px solid var(--accento);
    outline-offset: 1px;
  }
  .didascalia {
    position: fixed;
    z-index: 50;
    max-width: min(280px, calc(100vw - 16px));
    width: max-content;
    padding: 8px 10px;
    font-size: 12px;
    font-weight: 400;
    line-height: 1.45;
    letter-spacing: normal;
    text-transform: none;
    color: var(--testo);
    background: var(--alzato);
    border: 1px solid var(--bordo-forte);
    border-radius: var(--raggio);
    box-shadow: 0 6px 20px rgb(0 0 0 / 0.45);
    -webkit-user-select: text;
    user-select: text;
  }
  /* la freccia verso il «?»: un quadratino ruotato con il bordo sui due lati esterni */
  .didascalia::before {
    content: '';
    position: absolute;
    left: calc(var(--freccia) - 5px);
    top: -6px;
    width: 9px;
    height: 9px;
    background: var(--alzato);
    border-left: 1px solid var(--bordo-forte);
    border-top: 1px solid var(--bordo-forte);
    transform: rotate(45deg);
  }
  .didascalia.sopra::before {
    top: auto;
    bottom: -6px;
    transform: rotate(225deg);
  }
</style>
