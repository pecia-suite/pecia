<script lang="ts">
  // Il benvenuto: si sceglie per cosa si usa Pecia (e, volendo, la lingua).
  import type { Testi } from './testi';

  let {
    t,
    profili,
    lingua,
    errore,
    onsalva,
  }: {
    t: Testi;
    profili: readonly ('autore' | 'editore' | 'grafico' | 'tutto')[];
    lingua: string;
    errore: string;
    onsalva: (nuove: { profilo?: string; lingua?: string }) => void;
  } = $props();
</script>

<div class="velo">
  <div class="scheda" role="dialog" aria-label={t.benvenuto_titolo}>
    <img src="/pecia-logo.png" alt="" width="40" height="40" />
    <h2>{t.benvenuto_titolo}</h2>
    <p class="aiuto">{t.benvenuto_aiuto}</p>
    <div class="profili">
      {#each profili as p (p)}
        <button class="profilo" onclick={() => onsalva({ profilo: p })}>
          <span class="nome">{t[`p_${p}`]}</span>
          <span class="aiuto">{t[`p_${p}_aiuto`]}</span>
        </button>
      {/each}
    </div>
    {#if errore}<p class="errore">{errore}</p>{/if}
    <div class="lingue">
      <button class:sel={lingua === 'it'} onclick={() => onsalva({ lingua: 'it' })}>Italiano</button>
      <button class:sel={lingua === 'en'} onclick={() => onsalva({ lingua: 'en' })}>English</button>
    </div>
  </div>
</div>

<style>
  .aiuto {
    font-size: 12px;
    color: var(--testo-3);
    line-height: 1.4;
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
</style>
