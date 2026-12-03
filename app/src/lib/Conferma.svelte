<script lang="ts">
  // La finestrella di conferma (vedi stato/conferma.svelte.ts): Esc = no, Invio = il pulsante principale.
  import { conferma } from './stato/conferma.svelte';

  const r = $derived(conferma.richiesta);
</script>

{#if r}
  <div class="velo">
    <div class="scheda" role="alertdialog" aria-modal="true" aria-labelledby="conferma-titolo" aria-describedby="conferma-testo">
      <h2 id="conferma-titolo" class="domanda">{r.titolo}</h2>
      <p id="conferma-testo" class="aiuto">{r.testo}</p>
      <div class="azioni">
        <span class="spazio"></span>
        <button class="secondario" onclick={() => conferma.rispondi(false)}>{r.no}</button>
        <!-- svelte-ignore a11y_autofocus -->
        <button class="primario" autofocus onclick={() => conferma.rispondi(true)}>{r.si}</button>
      </div>
    </div>
  </div>
{/if}

<style>
  .aiuto {
    font-size: 12px;
    color: var(--testo-3);
    line-height: 1.45;
    white-space: pre-line;
  }
  .scheda h2.domanda {
    font-size: 15px;
    line-height: 1.35;
    margin-bottom: var(--s2);
  }
  .azioni {
    margin-top: var(--s4);
  }
  .spazio {
    flex: 1;
  }
</style>
