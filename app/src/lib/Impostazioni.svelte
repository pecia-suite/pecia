<script lang="ts">
  // Le Impostazioni: generali, scorciatoie, componenti facoltativi.
  import Aiuto from './Aiuto.svelte';
  import Componente from './Componente.svelte';
  import Scorciatoie from './Scorciatoie.svelte';
  import { componenti } from './componenti.svelte';
  import { linguaDiSistema, type Testi } from './testi';

  type Imp = { lingua: string; profilo: string; cartella: string; autosalvataggio: string; scorciatoie?: Record<string, string>; cartella_in_uso?: string };
  let {
    t,
    imp,
    profili,
    scheda = $bindable(),
    strumenti,
    errore,
    onsalva,
    oncambiacartella,
    onmostracartella,
    oncattura,
    onchiudi,
  }: {
    t: Testi;
    imp: Imp;
    profili: readonly ('autore' | 'editore' | 'grafico' | 'tutto')[];
    scheda: 'generali' | 'scorciatoie' | 'componenti';
    strumenti: { id: string; nome: string }[];
    errore: string;
    onsalva: (nuove: Partial<Imp>) => void;
    oncambiacartella: () => void;
    onmostracartella: () => void;
    oncattura: (attiva: boolean) => void;
    onchiudi: () => void;
  } = $props();
</script>

<div class="velo" role="presentation" onclick={(e) => e.target === e.currentTarget && onchiudi()}>
  <div class="scheda larga impostazioni-scheda" role="dialog" aria-label={t.impostazioni}>
    <h2>{t.impostazioni}</h2>
    <div class="schede-imp" role="tablist">
      <button role="tab" aria-selected={scheda === 'generali'} class:sel={scheda === 'generali'} onclick={() => (scheda = 'generali')}>{t.imp_generali}</button>
      <button role="tab" aria-selected={scheda === 'scorciatoie'} class:sel={scheda === 'scorciatoie'} onclick={() => (scheda = 'scorciatoie')}>{t.imp_scorciatoie}</button>
      <button role="tab" aria-selected={scheda === 'componenti'} class:sel={scheda === 'componenti'} onclick={() => (scheda = 'componenti')}>
        {t.imp_componenti}
        {#if Object.keys(componenti.lavori).length}<span class="rotella-mini" aria-hidden="true"></span>{/if}
      </button>
    </div>
    <div class="corpo-imp">
    {#if scheda === 'scorciatoie'}
      <Scorciatoie
        {t}
        personali={imp.scorciatoie ?? {}}
        strumenti={strumenti}
        onsalva={(nuove) => onsalva({ scorciatoie: nuove })}
        {oncattura}
      />
    {:else if scheda === 'componenti'}
      <p class="aiuto">{t.comp_intro}</p>
      <Componente id="blender" {t} lingua={imp.lingua || linguaDiSistema()} />
      <Componente id="languagetool" {t} lingua={imp.lingua || linguaDiSistema()} />
    {:else}
    <label class="campo">
      <span class="etichetta">{t.imp_lingua}</span>
      <select value={imp.lingua} onchange={(e) => onsalva({ lingua: e.currentTarget.value })}>
        <option value="">{t.imp_lingua_sistema}</option>
        <option value="it">Italiano</option>
        <option value="en">English</option>
      </select>
    </label>
    <label class="campo">
      <span class="etichetta">{t.imp_profilo}</span>
      <select value={imp.profilo} onchange={(e) => onsalva({ profilo: e.currentTarget.value })}>
        {#each profili as p (p)}<option value={p}>{t[`p_${p}`]}</option>{/each}
      </select>
    </label>
    <div class="campo">
      <span class="etichetta">{t.imp_auto}<Aiuto testo={t.imp_auto_aiuto} etichetta={`${t.aiuto}: ${t.imp_auto}`} /></span>
      <select aria-label={t.imp_auto} value={imp.autosalvataggio} onchange={(e) => onsalva({ autosalvataggio: e.currentTarget.value })}>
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
        <button class="secondario" onclick={onmostracartella}>{t.imp_cartella_apri}</button>
        <button class="secondario" onclick={oncambiacartella}>{t.imp_cartella_cambia}</button>
      </div>
    </div>
    {/if}
    </div>
    {#if errore}<p class="errore">{errore}</p>{/if}
    <div class="azioni fine"><button class="primario" onclick={onchiudi}>{t.chiudi}</button></div>
  </div>
</div>

<style>
  .aiuto {
    font-size: 12px;
    color: var(--testo-3);
    line-height: 1.4;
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
  .scheda.larga {
    width: 480px;
    gap: 16px;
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
  .azioni.fine {
    justify-content: flex-end;
  }
</style>
