<script lang="ts">
  // «Apri uno strumento per nome» (⌘K): un campo e l'elenco che si restringe; ↑/↓, Invio, Esc.
  import { onMount } from 'svelte';
  import type { Testi } from './testi';

  let {
    t,
    strumenti,
    onscelto,
    onchiudi,
  }: {
    t: Testi;
    strumenti: { id: string; nome: string; aiuto: string }[];
    onscelto: (id: string) => void;
    onchiudi: () => void;
  } = $props();

  let testo = $state('');
  let indice = $state(0);
  let campo = $state<HTMLInputElement | null>(null);
  // senza accenti e maiuscole; prima i nomi che cominciano così
  const piano = (s: string) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  const trovati = $derived.by(() => {
    const q = piano(testo.trim());
    const peso = (s: { nome: string; aiuto: string }) => (piano(s.nome).startsWith(q) ? 0 : piano(s.nome).includes(q) ? 1 : piano(s.aiuto).includes(q) ? 2 : 3);
    return strumenti.filter((s) => peso(s) < 3).sort((a, b) => peso(a) - peso(b));
  });
  onMount(() => campo?.focus());

  function tasto(e: KeyboardEvent) {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      const n = trovati.length;
      if (n) indice = (indice + (e.key === 'ArrowDown' ? 1 : n - 1)) % n;
    } else if (e.key === 'Enter') {
      e.preventDefault();
      const s = trovati[indice];
      if (s) onscelto(s.id);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      onchiudi();
    }
  }
</script>

<div class="velo" role="presentation" onclick={(e) => e.target === e.currentTarget && onchiudi()}>
  <div class="cerca" role="dialog" aria-label={t.menu.cerca_strumento}>
    <input
      bind:this={campo}
      bind:value={testo}
      oninput={() => (indice = 0)}
      onkeydown={tasto}
      placeholder={t.cerca_segnaposto}
      aria-label={t.cerca_segnaposto}
      spellcheck="false"
      autocomplete="off"
    />
    <ul role="listbox">
      {#each trovati as s, i (s.id)}
        <li role="option" aria-selected={i === indice}>
          <button class:sel={i === indice} onclick={() => onscelto(s.id)} onpointermove={() => (indice = i)}>
            <span class="nome">{s.nome}</span>
            <span class="aiuto">{s.aiuto}</span>
          </button>
        </li>
      {:else}
        <li class="niente">{t.cerca_vuoto}</li>
      {/each}
    </ul>
  </div>
</div>

<style>
  .velo {
    position: fixed;
    inset: 0;
    z-index: 20;
    display: flex;
    justify-content: center;
    align-items: flex-start;
    padding-top: 14vh;
    background: rgba(10, 10, 10, 0.5);
  }
  .cerca {
    width: 460px;
    max-width: calc(100vw - 48px);
    background: var(--pannello);
    border: 1px solid var(--bordo-forte);
    border-radius: 10px;
    box-shadow: 0 16px 48px rgb(0 0 0 / 0.5);
    overflow: hidden;
  }
  input {
    width: 100%;
    font: inherit;
    font-size: 15px;
    color: var(--testo);
    background: none;
    border: 0;
    border-bottom: 1px solid var(--bordo);
    padding: var(--s3) var(--s4);
    outline: none;
    -webkit-user-select: text;
    user-select: text;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: var(--s1);
    max-height: 50vh;
    overflow-y: auto;
  }
  button {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--s3);
    width: 100%;
    font: inherit;
    color: inherit;
    text-align: left;
    background: none;
    border: 0;
    border-radius: var(--raggio);
    padding: 6px var(--s3);
    cursor: pointer;
  }
  button.sel {
    background: var(--rilievo);
  }
  .aiuto {
    font-size: 12px;
    color: var(--testo-3);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .niente {
    font-size: 12px;
    color: var(--testo-3);
    padding: var(--s2) var(--s3);
  }
</style>
