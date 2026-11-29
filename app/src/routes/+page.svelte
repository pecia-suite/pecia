<script lang="ts">
  import { linguaDiSistema, testi } from '$lib/testi';

  const t = testi(linguaDiSistema());

  // Strumenti della tappa 0.1 (modulo Testo). Gli altri moduli arrivano nelle tappe successive.
  const strumentiTesto = [
    { nome: t.s_pulisci, aiuto: t.s_pulisci_aiuto },
    { nome: t.s_conta, aiuto: t.s_conta_aiuto },
    { nome: t.s_confronta, aiuto: t.s_confronta_aiuto },
    { nome: t.s_correzioni, aiuto: t.s_correzioni_aiuto },
    { nome: t.s_indice, aiuto: t.s_indice_aiuto },
  ];
  const moduliFuturi = [t.modulo_stampa, t.modulo_copertina, t.modulo_immagini, t.modulo_mockup];
</script>

<div class="finestra">
  <!-- barra in alto: si trascina per spostare la finestra; a sinistra lascia posto ai pulsanti del Mac -->
  <header class="barra" data-tauri-drag-region>
    <div class="marchio" data-tauri-drag-region>
      <img src="/pecia-logo.png" alt="" width="18" height="18" />
      <span>Pecia</span>
    </div>
    <span class="versione" data-tauri-drag-region>{t.stato_versione}</span>
  </header>

  <aside class="pannello libreria">
    <h2 class="titolo-sezione">{t.libreria_titolo}</h2>
    <div class="vuoto-libreria">
      <p class="vuoto-titolo">{t.libreria_vuota_titolo}</p>
      <p class="aiuto">{t.libreria_vuota_aiuto}</p>
      <p class="formati">{t.libreria_formati}</p>
    </div>
  </aside>

  <main class="anteprima">
    <div class="vuoto-anteprima">
      <img class="segno" src="/pecia-logo.png" alt="" width="96" height="96" />
      <p class="vuoto-titolo">{t.anteprima_vuota_titolo}</p>
      <p class="aiuto">{t.anteprima_vuota_aiuto}</p>
    </div>
  </main>

  <aside class="pannello strumenti">
    <h2 class="titolo-sezione">{t.strumenti_titolo}</h2>
    <p class="aiuto intro">{t.strumenti_aiuto}</p>

    <section class="modulo">
      <h3 class="titolo-modulo">{t.modulo_testo}</h3>
      <ul>
        {#each strumentiTesto as s (s.nome)}
          <li class="strumento">
            <span class="nome">{s.nome}</span>
            <span class="aiuto">{s.aiuto}</span>
          </li>
        {/each}
      </ul>
    </section>

    {#each moduliFuturi as m (m)}
      <section class="modulo futuro">
        <h3 class="titolo-modulo">{m}</h3>
        <span class="presto">{t.presto}</span>
      </section>
    {/each}
  </aside>
</div>

<style>
  .finestra {
    display: grid;
    grid-template-columns: 264px 1fr 320px;
    grid-template-rows: var(--barra) 1fr;
    grid-template-areas:
      'barra barra barra'
      'libreria anteprima strumenti';
    height: 100vh;
  }

  /* ---- barra in alto */
  .barra {
    grid-area: barra;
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

  /* ---- anteprima */
  .anteprima {
    grid-area: anteprima;
    display: flex;
    align-items: center;
    justify-content: center;
    background: var(--fondo);
  }
  .vuoto-anteprima {
    max-width: 320px;
    text-align: center;
  }
  .segno {
    opacity: 0.16;
    margin-bottom: 18px;
    pointer-events: none;
  }

  /* ---- strumenti */
  .intro {
    margin-bottom: 18px;
  }
  .modulo {
    padding: 12px 0;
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
    display: flex;
    flex-direction: column;
    gap: 1px;
    padding: 7px 10px;
    margin: 0 -10px;
    border-radius: var(--raggio);
  }
  .strumento:hover {
    background: var(--rilievo);
  }
  .strumento .nome {
    font-size: 13px;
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
