<script lang="ts" module>
  export type Passo = { fatto: number; totale: number; testo: string };
</script>

<script lang="ts">
  // L'avanzamento di uno strumento che lavora: barra sottile nel colore d'accento, rotella minima, testo breve
  // («Pagina 3 di 12 · 25%»). Lo stesso linguaggio dei Componenti. Senza un totale la barra scorre
  // (indeterminata): mai uno 0% fermo. Finito: «✓ Fatto», per un attimo, al posto della rotella.
  import type { Testi } from '$lib/testi';

  let {
    t,
    passo,
    finito = false,
    grande = false,
    aiuto = '',
  }: { t: Testi; passo?: Passo; finito?: boolean; grande?: boolean; aiuto?: string } = $props();

  const indeterminata = $derived(!finito && !(passo && passo.totale > 0));
  const percento = $derived(finito ? 100 : passo && passo.totale > 0 ? Math.min(100, (passo.fatto / passo.totale) * 100) : 0);
  const testo = $derived(finito ? t.fatto : passo?.testo || t.in_corso);
</script>

<div class="avanzamento" class:grande role="status" aria-live="polite">
  <div class="barra" class:indeterminata>
    <div class="riempimento" style:width={indeterminata ? undefined : `${percento}%`}></div>
  </div>
  <div class="riga">
    {#if finito}<span class="spunta" aria-hidden="true">✓</span>{:else}<span class="rotella" aria-hidden="true"></span>{/if}
    <span class="testo"
      >{testo}{#if !finito && !indeterminata}<span class="percento">&nbsp;· {Math.floor(percento)}%</span>{/if}</span
    >
  </div>
  {#if aiuto && !finito}<p class="aiuto">{aiuto}</p>{/if}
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
    background: rgba(239, 230, 210, 0.08);
    overflow: hidden;
  }
  .riempimento {
    height: 100%;
    border-radius: inherit;
    background: var(--accento);
    transition: width 0.3s ease-out;
    box-shadow: 0 0 10px rgba(64, 90, 255, 0.55);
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
  .rotella {
    width: 12px;
    height: 12px;
    flex-shrink: 0;
    border-radius: 50%;
    border: 1.5px solid rgba(64, 90, 255, 0.25);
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
