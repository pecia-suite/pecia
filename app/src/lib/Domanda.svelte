<script lang="ts">
  // «Salvare le modifiche?», prima di chiudere o di aprire un altro progetto.
  import type { Testi } from './testi';

  let { t, nomeProgetto, onrispondi }: { t: Testi; nomeProgetto: string; onrispondi: (r: 'salva' | 'non' | 'annulla') => void } = $props();
</script>

<div class="velo">
  <div class="scheda" role="alertdialog" aria-label={t.salvare_titolo.replace('{nome}', nomeProgetto)}>
    <img src="/pecia-logo.png" alt="" width="40" height="40" />
    <h2 class="domanda">{t.salvare_titolo.replace('{nome}', nomeProgetto)}</h2>
    <p class="aiuto">{t.salvare_aiuto}</p>
    <div class="azioni divise">
      <button class="secondario" onclick={() => onrispondi('non')}>{t.non_salvare}</button>
      <span class="spazio"></span>
      <button class="secondario" onclick={() => onrispondi('annulla')}>{t.annulla}</button>
      <!-- svelte-ignore a11y_autofocus -->
      <button class="primario" autofocus onclick={() => onrispondi('salva')}>{t.salva}</button>
    </div>
  </div>
</div>

<style>
  .aiuto {
    font-size: 12px;
    color: var(--testo-3);
    line-height: 1.4;
  }
  .scheda h2.domanda {
    font-size: 16px;
    line-height: 1.3;
  }
  .azioni.divise {
    margin-top: 12px;
  }
  .spazio {
    flex: 1;
  }
</style>
