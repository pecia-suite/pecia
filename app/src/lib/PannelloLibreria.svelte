<!-- La colonna di sinistra: la libreria del libro, «Aggiorna tutto» e i pulsanti per aggiungere. -->
<script lang="ts">
  import Libreria from './Libreria.svelte';
  import Icona from './Icona.svelte';
  import { impostazioni } from './stato/impostazioni.svelte';
  import { strumenti } from './stato/strumenti.svelte';
  import { progetto } from './stato/progetto.svelte';
  import { operazioni } from './stato/operazioni.svelte';
  import { chiaveEsito } from './comune';

  const t = $derived(impostazioni.t);
  const aggiornando = $derived(operazioni.aggiornando);
  let albero = $state<ReturnType<typeof Libreria> | null>(null);
</script>

  <aside class="pannello libreria" class:trascino={progetto.trascino}>
    <div class="testa-libreria">
      <h2 class="titolo-sezione">{t.libreria_titolo}</h2>
      <button class="nuova-cartella" onclick={() => albero?.nuova()} title={`${t.cartella_nuova} · ${t.cartella_aiuto}`} aria-label={t.cartella_nuova}>
        <Icona nome="cartella-nuova" />
      </button>
    </div>
    {#if aggiornando}
      <button class="aggiorna-tutto" disabled={aggiornando.fermare} onclick={operazioni.aggiornaTutto}>
        <span>{t.op_aggiornamento.replace('{n}', String(aggiornando.n)).replace('{m}', String(aggiornando.m))}</span>
        <span class="ferma">{t.op_ferma}</span>
      </button>
    {:else if operazioni.daAggiornare.length}
      <button class="aggiorna-tutto" title={t.op_aggiorna_quante} onclick={operazioni.aggiornaTutto}>
        <Icona nome="aggiorna" />
        <span>{t.op_aggiorna_tutto}</span>
        <span class="quante">{operazioni.daAggiornare.length}</span>
      </button>
    {/if}
    <Libreria
      bind:this={albero}
      bind:voci={progetto.libreria}
      bind:cartelle={progetto.cartelle}
      bind:fissati={progetto.fissati}
      bind:scelto={progetto.scelto}
      {t}
      ontogli={progetto.togli}
      scorciatoiaRimuovi={impostazioni.segno('rimuovi')}
      operazioni={operazioni.perFile}
      operazioneAperta={strumenti.aperto && !strumenti.inModifica ? strumenti.aperto.id : null}
      onoperazione={operazioni.apri}
      onocchio={operazioni.occhio}
      tasti={{ rimuovi: impostazioni.tasti('rimuovi'), finder: impostazioni.tasti('mostra_finder') }}
      uscitaDi={(file, strumento) => {
        const e = operazioni.esiti[chiaveEsito(file, strumento)];
        return e?.stato === 'ok' ? e.uscita : undefined;
      }}
    />
    {#if progetto.libreria.length === 0 && progetto.cartelle.length === 0}
      <div class="vuoto-libreria">
        <p class="vuoto-titolo">{progetto.trascino ? t.rilascia_qui : t.libreria_vuota_titolo}</p>
        <p class="aiuto">{t.libreria_vuota_aiuto}</p>
        <p class="formati">{t.libreria_formati}</p>
      </div>
    {/if}
    {#if progetto.avviso}<p class="errore">{progetto.avviso}</p>{/if}
    <div class="aggiungi-due">
      <button class="aggiungi" onclick={progetto.scegliDalMac} title={impostazioni.conTasti(t.aggiungi_file, 'aggiungi_file')}><Icona nome="aggiungi-file" />{t.aggiungi_file}</button>
      <button class="aggiungi" onclick={progetto.scegliCartella} title={impostazioni.conTasti(t.aggiungi_cartella, 'aggiungi_cartella')}><Icona nome="aggiungi-cartella" />{t.aggiungi_cartella}</button>
    </div>
  </aside>

<style>
  /* ---- pannelli laterali */
  .pannello {
    background: var(--pannello);
    padding: 16px 16px 20px;
    overflow-y: auto;
  }
  .libreria {
    grid-area: libreria;
    border-right: 1px solid var(--bordo);
    display: flex;
    flex-direction: column;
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
  .vuoto-titolo {
    font-size: 13px;
    font-weight: 500;
    color: var(--testo-2);
    margin-bottom: 4px;
  }
  /* ---- libreria vuota: zona dove trascinare i file */
  .vuoto-libreria {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    padding: 24px 18px;
    border: 1px dashed var(--bordo);
    border-radius: var(--raggio);
  }
  .formati {
    margin-top: 10px;
    font-size: 11px;
    color: var(--testo-3);
    letter-spacing: 0.02em;
  }
  .errore {
    margin-bottom: var(--s2);
  }
  /* ---- libreria con file */
  .libreria.trascino {
    outline: 2px dashed var(--accento);
    outline-offset: -6px;
  }
  .testa-libreria {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
  }
  .nuova-cartella {
    background: none;
    border: 0;
    padding: 0 2px;
    margin: -4px -2px 0 0;
    cursor: pointer;
    color: var(--testo-3);
  }
  .nuova-cartella:hover {
    color: var(--testo);
  }
  .aggiungi-due .aggiungi {
    margin-top: 0;
  }
  .aggiungi-due {
    /* uno sotto l'altro: con l'icona i due nomi interi non stanno affiancati nella libreria */
    display: grid;
    grid-template-columns: 1fr;
    gap: 6px;
    margin-top: 12px;
  }
  .aggiungi {
    margin-top: 12px;
    font: inherit;
    font-size: 12px;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 7px 10px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    white-space: nowrap;
  }
  .aggiungi :global(.icona) {
    color: var(--testo-2);
  }
  .aggiorna-tutto {
    display: flex;
    align-items: center;
    gap: var(--s2);
    flex: none;
    font: inherit;
    font-size: 12px;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 5px var(--s2);
    margin-bottom: var(--s2);
    cursor: pointer;
  }
  .aggiorna-tutto .quante {
    margin-left: auto;
    color: var(--attenzione-testo);
    font-variant-numeric: tabular-nums;
  }
  .aggiorna-tutto .ferma {
    margin-left: auto;
    color: var(--testo-2);
  }
  .aggiorna-tutto:disabled {
    cursor: default;
    opacity: 0.6;
  }
</style>
