<script lang="ts" module>
  export type Passo = { fatto: number; totale: number; testo: string };
</script>

<script lang="ts">
  // L'avanzamento di uno strumento che lavora: barra sottile nel colore d'accento, rotella minima, testo breve
  // («Pagina 3 di 12 · 25%»). Lo stesso linguaggio dei Componenti. Senza un totale la barra scorre
  // (indeterminata): mai uno 0% fermo. Finito: «✓ Fatto», per un attimo, al posto della rotella.
  // Con `onferma`, accanto al testo c'è «Ferma»; interrotto, la barra si svuota e dice «Fermato».
  import type { Testi } from '$lib/testi';

  let {
    t,
    passo,
    finito = false,
    grande = false,
    aiuto = '',
    fermato = false,
    onferma,
  }: { t: Testi; passo?: Passo; finito?: boolean; grande?: boolean; aiuto?: string; fermato?: boolean; onferma?: () => void } = $props();

  let premuto = $state(false);
  const indeterminata = $derived(!finito && !fermato && !(passo && passo.totale > 0));
  const percento = $derived(fermato ? 0 : finito ? 100 : passo && passo.totale > 0 ? Math.min(100, (passo.fatto / passo.totale) * 100) : 0);
  const testo = $derived(fermato ? t.op_fermato : finito ? t.fatto : premuto ? t.op_fermato + '…' : passo?.testo || t.in_corso);
</script>

<div class="avanzamento" class:grande role="status" aria-live="polite">
  <div class="barra" class:indeterminata class:vuota={fermato}>
    <div class="riempimento" style:width={indeterminata ? undefined : `${percento}%`}></div>
  </div>
  <div class="riga">
    {#if fermato}<span class="quadrato" aria-hidden="true"></span>{:else if finito}<span class="spunta" aria-hidden="true">✓</span>{:else}<span class="rotella" aria-hidden="true"></span>{/if}
    <span class="testo"
      >{testo}{#if !finito && !fermato && !indeterminata && !premuto}<span class="percento">&nbsp;· {Math.floor(percento)}%</span>{/if}</span
    >
    {#if onferma && !finito && !fermato}
      <button
        class="secondario ferma"
        title={t.ferma_aiuto}
        disabled={premuto}
        onclick={() => {
          premuto = true;
          onferma();
        }}>{t.op_ferma}</button
      >
    {/if}
  </div>
  {#if fermato}<p class="aiuto">{t.fermato_aiuto}</p>{:else if aiuto && !finito}<p class="aiuto">{aiuto}</p>{/if}
</div>

<style>
  .avanzamento {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 4px 0;
  }
  .grande {
    width: min(360px, 80%);
    gap: 10px;
  }
  .barra {
    position: relative;
    height: 4px;
    border-radius: 999px;
    background: var(--binario);
    overflow: hidden;
  }
  .riempimento {
    height: 100%;
    border-radius: inherit;
    background: var(--accento);
    transition: width 0.3s ease-out;
    box-shadow: 0 0 10px rgba(64, 90, 255, 0.55);
  }
  /* fermato: la barra si svuota, senza il bagliore del colore d'accento */
  .barra.vuota .riempimento {
    visibility: hidden;
  }
  .barra.indeterminata .riempimento {
    position: absolute;
    width: 35%;
    animation: scorre 1.3s cubic-bezier(0.45, 0, 0.55, 1) infinite;
  }
  @keyframes scorre {
    from {
      left: -35%;
    }
    to {
      left: 100%;
    }
  }
  .riga {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
  }
  .testo {
    font-size: 12px;
    color: var(--testo);
    font-variant-numeric: tabular-nums;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .grande .testo {
    font-size: 13px;
  }
  .percento {
    color: var(--testo-2);
  }
  .spunta {
    width: 12px;
    flex-shrink: 0;
    font-size: 11px;
    line-height: 12px;
    color: var(--accento);
    text-align: center;
  }
  .quadrato {
    width: 8px;
    height: 8px;
    margin: 0 2px;
    flex-shrink: 0;
    border-radius: 1px;
    background: var(--testo-2);
  }
  .ferma {
    margin-left: auto;
    flex-shrink: 0;
    font-size: 11px;
    padding: 2px var(--s2);
  }
  .ferma:disabled {
    opacity: 0.5;
    cursor: default;
  }
  .rotella {
    width: 12px;
    height: 12px;
    flex-shrink: 0;
    border-radius: 50%;
    border: 1.5px solid var(--accento-anello);
    border-top-color: var(--accento);
    animation: gira 0.8s linear infinite;
  }
  @keyframes gira {
    to {
      transform: rotate(360deg);
    }
  }
  .aiuto {
    margin: 0;
    font-size: 11px;
    color: var(--testo-3);
  }
  @media (prefers-reduced-motion: reduce) {
    .rotella,
    .barra.indeterminata .riempimento {
      animation-duration: 3s;
    }
  }
</style>
