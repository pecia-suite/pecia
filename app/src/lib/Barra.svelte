<script lang="ts">
  // La barra in alto: il marchio, il nome del progetto, i lavori e gli scaricamenti in corso, le Impostazioni.
  import Icona from './Icona.svelte';
  import { componenti, nomi as nomiComponenti } from './componenti.svelte';
  import type { Lavoro } from './lavori';
  import type { Testi } from './testi';

  let {
    t,
    nomeProgetto,
    modificato,
    autoSalvato,
    lavori,
    percentoDi,
    ontorna,
    oncomponenti,
    onimpostazioni,
    titoloImpostazioni,
  }: {
    t: Testi;
    nomeProgetto: string;
    modificato: boolean;
    /** l'ora dell'ultimo salvataggio automatico, vuota se non c'è stato */
    autoSalvato: string;
    lavori: Record<string, Lavoro>;
    percentoDi: (l: Lavoro) => number | null;
    ontorna: (file: string, l: Lavoro) => void;
    oncomponenti: () => void;
    onimpostazioni: () => void;
    titoloImpostazioni: string;
  } = $props();
</script>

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
    <button class="in-scarico" onclick={oncomponenti} title={nomiComponenti[l.id]}>
      <span class="rotella-mini" aria-hidden="true"></span>
      {t.comp_barra.replace('{nome}', nomiComponenti[l.id] ?? l.id).replace('{p}', String(l.totale ? Math.floor((l.fatti / l.totale) * 100) : 0))}
      <span class="barra-mini"><span style:width="{l.totale ? (l.fatti / l.totale) * 100 : 0}%"></span></span>
    </button>
  {/each}
  {#each Object.entries(lavori).filter(([, l]) => !l.finito) as [file, l] (file)}
    {@const p = percentoDi(l)}
    <button class="in-scarico" onclick={() => ontorna(file, l)} title={l.passo?.testo || t.in_corso}>
      <span class="rotella-mini" aria-hidden="true"></span>
      {p === null ? l.nome : `${l.nome} · ${p}%`}
      <span class="barra-mini" class:indeterminata={p === null}><span style:width={p === null ? undefined : `${p}%`}></span></span>
    </button>
  {/each}
  </div>
  <span class="versione" data-tauri-drag-region>{t.stato_versione}</span>
  <button class="impostazioni" onclick={onimpostazioni} title={titoloImpostazioni} aria-label={t.impostazioni}><Icona nome="impostazioni" /></button>
</header>

<style>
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
</style>
