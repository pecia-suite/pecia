<script lang="ts">
  import { onMount } from 'svelte';
  import { invoke } from '@tauri-apps/api/core';
  import { getCurrentWebview } from '@tauri-apps/api/webview';
  import { open as scegliFile } from '@tauri-apps/plugin-dialog';
  import { revealItemInDir } from '@tauri-apps/plugin-opener';
  import { linguaDiSistema, testi } from '$lib/testi';
  import Opzioni, { type Spec } from '$lib/Opzioni.svelte';

  const t = testi(linguaDiSistema());

  // Strumenti della tappa 0.1 (modulo Testo). Gli altri moduli arrivano nelle tappe successive.
  const strumentiTesto = [
    { id: 'pulisci', nome: t.s_pulisci, aiuto: t.s_pulisci_aiuto },
    { id: 'conta_parole', nome: t.s_conta, aiuto: t.s_conta_aiuto },
    { nome: t.s_confronta, aiuto: t.s_confronta_aiuto },
    { nome: t.s_correzioni, aiuto: t.s_correzioni_aiuto },
    { nome: t.s_indice, aiuto: t.s_indice_aiuto },
  ];

  // Strumento aperto nel pannello destro: le sue opzioni vengono lette dallo script (`--spec`).
  let aperto = $state<{ id: string; nome: string } | null>(null);
  let spec = $state<Spec | null>(null);
  let errore = $state('');
  let carico = $state(false);
  let scelte = $state<Record<string, string>>({});

  async function apri(s: { id?: string; nome: string }) {
    if (!s.id) return;
    aperto = { id: s.id, nome: s.nome };
    spec = null;
    errore = '';
    scelte = {};
    carico = true;
    try {
      spec = await invoke<Spec>('leggi_opzioni', { strumento: s.id });
    } catch (e) {
      errore = String(e);
    } finally {
      carico = false;
    }
  }

  // ---- libreria
  const estensioni = ['docx', 'doc', 'odt', 'rtf', 'pdf', 'png', 'jpg', 'jpeg', 'tif', 'tiff'];
  type Voce = { percorso: string; nome: string };
  type Esito = { stato: 'lavoro' } | { stato: 'ok'; uscita: string; cartella: string; rapporto: string } | { stato: 'errore'; messaggio: string };
  let libreria = $state<Voce[]>([]);
  let scelto = $state<string | null>(null);
  let esiti = $state<Record<string, Esito>>({});
  let trascino = $state(false);
  let avviso = $state('');

  function aggiungi(percorsi: string[]) {
    avviso = '';
    for (const p of percorsi) {
      const nome = p.split('/').pop() ?? p;
      const est = nome.split('.').pop()?.toLowerCase() ?? '';
      if (!estensioni.includes(est)) {
        avviso = t.formato_non_ammesso;
        continue;
      }
      if (!libreria.some((v) => v.percorso === p)) libreria.push({ percorso: p, nome });
      scelto = p;
    }
  }
  function togli(p: string) {
    libreria = libreria.filter((v) => v.percorso !== p);
    delete esiti[p];
    if (scelto === p) scelto = libreria[0]?.percorso ?? null;
  }
  async function scegliDalMac() {
    const r = await scegliFile({ multiple: true, filters: [{ name: 'Pecia', extensions: estensioni }] });
    if (r) aggiungi(Array.isArray(r) ? r : [r]);
  }
  onMount(() => {
    let annulla: (() => void) | undefined;
    getCurrentWebview()
      .onDragDropEvent((e) => {
        const ev = e.payload;
        if (ev.type === 'enter' || ev.type === 'over') trascino = true;
        else if (ev.type === 'leave') trascino = false;
        else if (ev.type === 'drop') {
          trascino = false;
          aggiungi(ev.paths);
        }
      })
      .then((f) => (annulla = f));
    return () => annulla?.();
  });

  // ---- esecuzione
  const inLavoro = $derived(!!scelto && esiti[scelto]?.stato === 'lavoro');
  async function avvia() {
    if (!aperto || !scelto) return;
    const file = scelto;
    esiti[file] = { stato: 'lavoro' };
    try {
      const r = await invoke<{ uscita: string; cartella: string; rapporto: string }>('esegui_strumento', {
        strumento: aperto.id,
        file,
        scelte: $state.snapshot(scelte),
      });
      esiti[file] = { stato: 'ok', ...r };
    } catch (e) {
      esiti[file] = { stato: 'errore', messaggio: String(e) };
    }
  }
  const esito = $derived(scelto ? esiti[scelto] : undefined);
  const voceScelta = $derived(libreria.find((v) => v.percorso === scelto));

  function chiudi() {
    aperto = null;
    spec = null;
    errore = '';
  }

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

  <aside class="pannello libreria" class:trascino>
    <h2 class="titolo-sezione">{t.libreria_titolo}</h2>
    {#if libreria.length === 0}
      <div class="vuoto-libreria">
        <p class="vuoto-titolo">{trascino ? t.rilascia_qui : t.libreria_vuota_titolo}</p>
        <p class="aiuto">{t.libreria_vuota_aiuto}</p>
        <p class="formati">{t.libreria_formati}</p>
      </div>
    {:else}
      <ul class="elenco-file">
        {#each libreria as v (v.percorso)}
          <li class:attivo={v.percorso === scelto}>
            <button class="file" onclick={() => (scelto = v.percorso)} title={v.percorso}>{v.nome}</button>
            <button class="togli" onclick={() => togli(v.percorso)} title={t.rimuovi} aria-label={t.rimuovi}>×</button>
          </li>
        {/each}
      </ul>
    {/if}
    {#if avviso}<p class="errore">{avviso}</p>{/if}
    <button class="aggiungi" onclick={scegliDalMac}>{t.aggiungi_file}</button>
  </aside>

  <main class="anteprima">
    {#if !voceScelta}
      <div class="vuoto-anteprima">
        <img class="segno" src="/pecia-logo.png" alt="" width="96" height="96" />
        <p class="vuoto-titolo">{t.anteprima_vuota_titolo}</p>
        <p class="aiuto">{t.anteprima_vuota_aiuto}</p>
      </div>
    {:else}
      <div class="risultato">
        <h2 class="nome-file">{voceScelta.nome}</h2>
        <p class="aiuto percorso">{voceScelta.percorso}</p>
        {#if esito?.stato === 'lavoro'}
          <div class="lavoro"><span class="rotella"></span><div><p class="vuoto-titolo">{t.in_corso}</p><p class="aiuto">{t.in_corso_aiuto}</p></div></div>
        {:else if esito?.stato === 'errore'}
          <p class="vuoto-titolo">{t.errore_titolo}</p>
          <p class="errore">{esito.messaggio}</p>
        {:else if esito?.stato === 'ok'}
          <div class="barra-esito">
            <span class="fatto">✓ {t.fatto}</span>
            <button class="indietro" onclick={() => esito.stato === 'ok' && revealItemInDir(esito.uscita)}>{t.mostra_nel_finder}</button>
          </div>
          <h3 class="titolo-sezione">{t.rapporto}</h3>
          {#if esito.rapporto}<pre class="rapporto">{esito.rapporto}</pre>{:else}<p class="aiuto">{t.nessun_rapporto}</p>{/if}
        {/if}
      </div>
    {/if}
  </main>

  <aside class="pannello strumenti">
    {#if aperto}
      <button class="indietro" onclick={chiudi}>{t.indietro}</button>
      <h2 class="titolo-sezione">{aperto.nome}</h2>
      {#if carico}
        <p class="aiuto">{t.carico_opzioni}</p>
      {:else if errore}
        <p class="errore">{errore}</p>
        <button class="indietro" onclick={() => aperto && apri(aperto)}>{t.riprova}</button>
      {:else if spec}
        <Opzioni {spec} bind:scelte pulsanteAttivo={!!scelto && !inLavoro} onavvia={avvia} />
        {#if !scelto}<p class="aiuto">{t.scegli_un_file}</p>{/if}
      {/if}
    {:else}
    <h2 class="titolo-sezione">{t.strumenti_titolo}</h2>
    <p class="aiuto intro">{t.strumenti_aiuto}</p>

    <section class="modulo">
      <h3 class="titolo-modulo">{t.modulo_testo}</h3>
      <ul>
        {#each strumentiTesto as s (s.nome)}
          <li>
            <button class="strumento" disabled={!s.id} onclick={() => apri(s)}>
              <span class="nome">{s.nome}</span>
              <span class="aiuto">{s.aiuto}</span>
            </button>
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
    {/if}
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
    padding: 7px 10px;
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
  .indietro {
    font: inherit;
    font-size: 12px;
    color: var(--accento);
    background: none;
    border: 0;
    padding: 0;
    margin-bottom: 12px;
    cursor: pointer;
  }
  .errore {
    font-size: 13px;
    color: #e8a07a;
    line-height: 1.4;
    margin-bottom: 10px;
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

  /* ---- libreria con file */
  .libreria.trascino {
    outline: 2px dashed var(--accento);
    outline-offset: -6px;
  }
  .elenco-file {
    flex: 1;
  }
  .elenco-file li {
    display: flex;
    align-items: center;
    border-radius: var(--raggio);
  }
  .elenco-file li.attivo {
    background: var(--rilievo);
  }
  .file {
    flex: 1;
    min-width: 0;
    text-align: left;
    font: inherit;
    font-size: 13px;
    color: inherit;
    background: none;
    border: 0;
    padding: 7px 8px;
    cursor: pointer;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .togli {
    font: inherit;
    color: var(--testo-3);
    background: none;
    border: 0;
    padding: 4px 8px;
    cursor: pointer;
  }
  .togli:hover {
    color: var(--testo);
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
  }

  /* ---- risultato nell'anteprima */
  .anteprima {
    align-items: stretch;
    justify-content: flex-start;
    overflow-y: auto;
  }
  .anteprima:has(.vuoto-anteprima) {
    align-items: center;
    justify-content: center;
  }
  .risultato {
    width: 100%;
    max-width: 760px;
    margin: 0 auto;
    padding: 28px 32px;
  }
  .nome-file {
    font-size: 18px;
    font-weight: 600;
  }
  .percorso {
    margin: 2px 0 18px;
    word-break: break-all;
  }
  .barra-esito {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    margin-bottom: 18px;
  }
  .barra-esito .indietro {
    margin-bottom: 0;
  }
  .fatto {
    font-size: 13px;
    font-weight: 600;
    color: var(--accento);
  }
  .rapporto {
    font-family: ui-monospace, 'SF Mono', Menlo, monospace;
    font-size: 12px;
    line-height: 1.5;
    white-space: pre-wrap;
    color: var(--testo-2);
    margin: 0;
  }
  .lavoro {
    display: flex;
    gap: 12px;
    align-items: flex-start;
  }
  .rotella {
    width: 16px;
    height: 16px;
    margin-top: 2px;
    border: 2px solid var(--bordo);
    border-top-color: var(--accento);
    border-radius: 50%;
    animation: gira 0.8s linear infinite;
  }
  @keyframes gira {
    to {
      transform: rotate(360deg);
    }
  }
</style>
