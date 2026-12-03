<!-- La colonna di destra: l'elenco degli strumenti, oppure lo strumento aperto con le sue opzioni. -->
<script lang="ts">
  import { linguaDiSistema } from './testi';
  import Opzioni from './Opzioni.svelte';
  import Componente from './Componente.svelte';
  import Icona from './Icona.svelte';
  import Aiuto from './Aiuto.svelte';
  import Avanzamento from './Avanzamento.svelte';
  import { impostazioni } from './stato/impostazioni.svelte';
  import { strumenti, type VoceStrumento } from './stato/strumenti.svelte';
  import { progetto } from './stato/progetto.svelte';
  import { SENZA } from './comune';
  import { operazioni } from './stato/operazioni.svelte';
  import { anteprima } from './stato/anteprima.svelte';

  const t = $derived(impostazioni.t);
  const imp = $derived(impostazioni.imp);
  const aperto = $derived(strumenti.aperto);
  const spec = $derived(strumenti.spec);
  const carico = $derived(strumenti.carico);

  // in primo piano gli strumenti del profilo; «Tutti gli strumenti» li mostra tutti
  let mostraTutti = $state(false);
  const visibile = (s: VoceStrumento) => mostraTutti || imp.profilo === 'tutto' || !imp.profilo || s.per.includes(imp.profilo);
  const moduliVisibili = $derived(
    strumenti.moduli.map((m) => ({ ...m, strumenti: m.strumenti.filter(visibile) })).filter((m) => m.strumenti.length),
  );

  // i moduli annunciati ma non ancora pronti (nessuno, per ora: Copertina 3D entrerà nel modulo Mockup)
  const moduliFuturi: string[] = [];
</script>

{#snippet pannelloAvanzamento()}
  {#key operazioni.lavoroNelPannello?.id}
    <Avanzamento {t} passo={operazioni.lavoroNelPannello?.passo} finito={operazioni.lavoroNelPannello?.finito} fermato={operazioni.lavoroNelPannello?.fermato} onferma={() => operazioni.ferma(progetto.scelto ?? SENZA)} />
  {/key}
{/snippet}

  <aside class="pannello strumenti">
    {#if aperto}
      <button class="indietro" title={`${t.chiudi_strumento} Esc`} onclick={strumenti.chiudi}><Icona nome="indietro" />{t.indietro}</button>
      <h2 class="titolo-strumento">{strumenti.nomeOra(aperto.id, aperto.nome)}{#if spec?.testo && !carico}<Aiuto testo={spec.testo} etichetta={`${t.aiuto}: ${strumenti.nomeOra(aperto.id, aperto.nome)}`} />{/if}</h2>
      {#if strumenti.componenteAperto && strumenti.componenteManca && !carico}
        <Componente id={strumenti.componenteAperto} {t} lingua={imp.lingua || linguaDiSistema()} piccola onimpostazioni={impostazioni.apriComponenti} />
      {:else if carico}
        <p class="aiuto">{t.carico_opzioni}</p>
      {:else if strumenti.errore}
        <p class="errore">{strumenti.errore}</p>
        <button class="indietro" onclick={() => aperto && strumenti.apri(aperto)}><Icona nome="riprova" />{t.riprova}</button>
      {:else if spec && aperto.id === 'scheda'}
        <Opzioni {t} {spec} bind:scelte={strumenti.scheda} />
      {:else if spec}
        <Opzioni {t} {spec} libreria={[...progetto.fissati, ...progetto.libreria]} escludi={progetto.scelto ?? ''} colore={anteprima.dalVivo ? anteprima.legameColore : undefined} bind:scelte={strumenti.scelte} pulsanteAttivo={(!!progetto.scelto || !!spec.senza_file) && !operazioni.inLavoro} onavvia={operazioni.avvia} avanzamento={operazioni.lavoroNelPannello ? pannelloAvanzamento : undefined} tasti={impostazioni.segno('avvia')} />
        {#if !progetto.scelto && !spec.senza_file}<p class="aiuto">{t.scegli_un_file}</p>{:else if !progetto.scelto}<p class="aiuto">{t.senza_file_aiuto}</p>{/if}
      {/if}
    {:else}
    <h2 class="titolo-sezione">{t.strumenti_titolo}</h2>
    {#if !progetto.scelto}<p class="aiuto intro">{t.strumenti_aiuto}</p>{/if}

    {#each moduliVisibili as m (m.titolo)}
      <section class="modulo">
        <h3 class="titolo-modulo">{m.titolo}</h3>
        <ul>
          {#each m.strumenti as s (s.id)}
            <li>
              <button class="strumento" onclick={() => strumenti.apri(s)}>
                <span class="nome">{s.nome}</span>
                <span class="aiuto">{s.aiuto}</span>
              </button>
            </li>
          {/each}
        </ul>
      </section>
    {/each}

    {#if imp.profilo && imp.profilo !== 'tutto'}
      <button class="indietro filtro" onclick={() => (mostraTutti = !mostraTutti)}>
        {mostraTutti ? t.solo_i_tuoi_strumenti : t.tutti_gli_strumenti}
      </button>
    {/if}

    {#each moduliFuturi as m (m)}
      <section class="modulo futuro">
        <h3 class="titolo-modulo">{m}</h3>
        <span class="presto">{t.presto}</span>
      </section>
    {/each}
    {/if}
  </aside>

<style>
  .filtro {
    margin: 4px 0 0;
  }
  /* ---- pannelli laterali */
  .pannello {
    background: var(--pannello);
    padding: 16px 16px 20px;
    overflow-y: auto;
  }
  .strumenti {
    grid-area: strumenti;
    border-left: 1px solid var(--bordo);
  }
  .titolo-sezione {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--testo-2);
    margin-bottom: 12px;
  }
  .aiuto {
    font-size: 12px;
    color: var(--testo-3);
    line-height: 1.4;
  }
  /* ---- strumenti */
  .intro {
    margin-bottom: 18px;
  }
  .modulo {
    padding: var(--s3) 0 var(--s2);
    border-top: 1px solid var(--bordo);
  }
  .titolo-modulo {
    font-size: 13px;
    font-weight: 600;
    margin-bottom: 8px;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .strumento {
    width: calc(100% + 20px);
    text-align: left;
    font: inherit;
    color: inherit;
    background: none;
    border: 0;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    gap: 1px;
    padding: 5px 10px;
    margin: 0 -10px;
    border-radius: var(--raggio);
  }
  .strumento:disabled {
    cursor: default;
    opacity: 0.55;
  }
  .strumento:not(:disabled):hover {
    background: var(--rilievo);
  }
  .strumento .nome {
    font-size: 13px;
  }
  .titolo-strumento {
    display: flex;
    align-items: center;
    font-size: 15px;
    font-weight: 600;
    margin-bottom: var(--s3);
  }
  .indietro {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font: inherit;
    font-size: 12px;
    color: var(--testo-2);
    background: none;
    border: 0;
    padding: 0;
    margin-bottom: var(--s3);
    cursor: pointer;
  }
  .indietro:hover {
    color: var(--testo);
  }
  .errore {
    margin-bottom: var(--s2);
  }
  .futuro {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
  }
  .futuro .titolo-modulo {
    color: var(--testo-3);
    margin-bottom: 0;
  }
  .presto {
    font-size: 11px;
    color: var(--testo-3);
  }
</style>
