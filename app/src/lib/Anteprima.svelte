<!-- Il centro della finestra: il file scelto, il risultato dello strumento, la copertina dal vivo. -->
<script lang="ts">
  import { invoke } from '@tauri-apps/api/core';
  import { revealItemInDir } from '@tauri-apps/plugin-opener';
  import { ritocca, daHex } from './colore';
  import Icona, { type NomeIcona } from './Icona.svelte';
  import Avanzamento from './Avanzamento.svelte';
  import { impostazioni } from './stato/impostazioni.svelte';
  import { strumenti } from './stato/strumenti.svelte';
  import { progetto } from './stato/progetto.svelte';
  import { SENZA } from './comune';
  import { operazioni } from './stato/operazioni.svelte';
  import { anteprima } from './stato/anteprima.svelte';

  const t = $derived(impostazioni.t);
  const aperto = $derived(strumenti.aperto);
  const esito = $derived(operazioni.esito);
  const voceScelta = $derived(progetto.voceScelta);
  const vivo = $derived(anteprima.vivo);

  // l'operazione dello strumento aperto sul file scelto: se è da rifare, al centro non si dice «Fatto»
  const daRifare = $derived.by(() => {
    const o = (operazioni.perFile[progetto.scelto ?? ''] ?? []).find((x) => x.strumento === aperto?.id);
    return o?.stato === 'da_rifare' ? (o.motivo === 'file' ? t.centro_file_cambiato : t.centro_scelte_cambiate) : '';
  });

  // un file senza anteprima: al centro almeno tipo, peso e data, e la via per aprirlo nel Finder
  let info = $state<{ byte: number; quando: number } | null>(null);
  $effect(() => {
    const p = voceScelta?.percorso;
    info = null;
    if (!p || !anteprima.senzaVista) return;
    invoke<[number, number] | null>('info_file', { percorso: p })
      .then((r) => {
        if (r && progetto.voceScelta?.percorso === p) info = { byte: Number(r[0]), quando: Number(r[1]) };
      })
      .catch(() => {});
  });
  const NBSP = '\u00a0';
  function peso(b: number) {
    const n = (x: number, d: number) => x.toLocaleString(impostazioni.imp.lingua || undefined, { maximumFractionDigits: d });
    if (b < 1024) return `${n(b, 0)}${NBSP}${impostazioni.t.unita_byte}`;
    if (b < 1024 * 1024) return `${n(Math.round(b / 1024), 0)}${NBSP}KB`;
    return `${n(b / 1024 / 1024, 1)}${NBSP}MB`;
  }
  const descrizione = (nome: string, i: { byte: number; quando: number }) =>
    t.anteprima_info
      .replace('{tipo}', (nome.split('.').pop() ?? '').toUpperCase())
      .replace('{peso}', peso(i.byte))
      .replace(
        '{data}',
        new Date(i.quando).toLocaleString(impostazioni.imp.lingua || undefined, { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }),
      );

  // il rapporto (testo a larghezza fissa) riga per riga, con gli spazi iniziali come rientro
  function righeRapporto(testo: string) {
    return testo.replace(/\r\n?/g, '\n').replace(/\n+$/, '').split('\n').map((riga) => {
      const r = riga.replace(/\t/g, '    ');
      const rientro = r.length - r.trimStart().length;
      return { rientro, testo: r.trimStart() || '\u00a0' };
    });
  }

  // il ritocco istantaneo del colore, su una tela sopra la copertina dal vivo
  let tela = $state<HTMLCanvasElement | undefined>();
  let uscitaTela: ImageData | null = null;
  let fotogramma = 0;
  $effect(() => {
    const r = anteprima.ritocco, v = anteprima.vivo, c = tela;
    if (!r || !v || !c) return;
    cancelAnimationFrame(fotogramma);
    fotogramma = requestAnimationFrame(async () => {
      const s = await anteprima.datiDi(v.img);
      const da = daHex(r.da), a = daHex(r.a);
      if (!da || !a) return;
      if (c.width !== s.width || c.height !== s.height) {
        c.width = s.width;
        c.height = s.height;
      }
      const x = c.getContext('2d')!;
      if (!uscitaTela || uscitaTela.width !== s.width || uscitaTela.height !== s.height) uscitaTela = x.createImageData(s.width, s.height);
      ritocca(s, uscitaTela, da, a);
      x.putImageData(uscitaTela, 0, 0);
    });
  });
</script>

  {#snippet rapporto(testo: string)}
  <!-- una riga del rapporto che va a capo continua rientrata sotto il proprio testo, così le colonne restano leggibili -->
  <div class="rapporto">
    {#each righeRapporto(testo) as r, i (i)}<div class="riga-rapporto" style:padding-left="{r.rientro + 2}ch">{r.testo}</div>{/each}
  </div>
{/snippet}
<main class="anteprima" style:--zoom={anteprima.zoom}>
    {#if anteprima.dalVivo && aperto}
      <div class="risultato vivo">
        <div class="testa-vivo">
          <h2 class="nome-file">{strumenti.nomeOra(aperto.id, aperto.nome)}</h2>
          <span class="aiuto">{anteprima.vivoInCorso ? t.vivo_aggiorno : t.vivo_aiuto}</span>
        </div>
        <p class="aiuto percorso">{strumenti.inModifica ? t.modifica_dove : voceScelta ? voceScelta.percorso : t.senza_file_dove}</p>
        {#if esito?.stato === 'lavoro'}
          <div class="lavoro">{#key operazioni.lavoroQui?.id}<Avanzamento {t} passo={operazioni.lavoroQui?.passo} grande onferma={() => operazioni.ferma(progetto.scelto ?? SENZA)} />{/key}</div>
        {:else if esito?.stato === 'errore'}
          <p class="errore">{esito.messaggio}</p>
        {:else if esito?.stato === 'ok'}
          <div class="barra-esito">
            {#if daRifare}<span class="da-rifare">○ {daRifare}</span>{:else}<span class="fatto">✓ {t.vivo_salvata}</span>{/if}
            <button class="indietro" title={impostazioni.conTasti(t.mostra_nel_finder, 'mostra_finder')} onclick={() => esito.stato === 'ok' && revealItemInDir(esito.uscita)}><Icona nome="finder" />{t.mostra_nel_finder}</button>
          </div>
        {/if}
        {#if vivo}
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <div class="vivo-tela" class:contagocce={!!anteprima.prendiColore} onclick={anteprima.clic}>
            {#if anteprima.ritocco}
              <canvas class="copertina-vivo" bind:this={tela} aria-label={t.vivo_alt}></canvas>
            {:else}
              <img class="copertina-vivo" class:sbiadita={anteprima.vivoInCorso} src={vivo.img} alt={t.vivo_alt} />
            {/if}
          </div>
        {:else if !anteprima.vivoErrore}
          <div class="lavoro"><span class="rotella"></span><p class="aiuto">{t.vivo_prima}</p></div>
        {/if}
        {#if anteprima.vivoErrore && /pagine/i.test(anteprima.vivoErrore)}
          <div class="chiedi">
            <p class="vuoto-titolo">{t.vivo_pagine_titolo}</p>
            <p class="aiuto">{t.vivo_pagine_aiuto}</p>
            <input type="text" inputmode="numeric" placeholder="240" aria-label={t.vivo_pagine_titolo} bind:value={strumenti.scelte.pagine} />
          </div>
        {:else if anteprima.vivoErrore}<p class="errore">{anteprima.vivoErrore}</p>{/if}
        {#if vivo?.rapporto}
          <details class="misure">
            <summary>{t.vivo_misure}</summary>
            {@render rapporto(vivo.rapporto)}
          </details>
        {/if}
      </div>
    {:else if !voceScelta && !esito}
      <div class="vuoto-anteprima">
        <img class="segno" src="/pecia-logo.png" alt="" width="96" height="96" />
        <p class="vuoto-titolo">{t.anteprima_vuota_titolo}</p>
        <p class="aiuto">{t.anteprima_vuota_aiuto}</p>
      </div>
    {:else}
      <div class="risultato">
        {#if voceScelta}
          <h2 class="nome-file">{voceScelta.nome}</h2>
          <p class="aiuto percorso">{voceScelta.percorso}</p>
        {:else}
          <h2 class="nome-file">{operazioni.senzaFileDi}</h2>
          <p class="aiuto percorso">{t.senza_file_dove}</p>
        {/if}
        {#if !esito && anteprima.viste.length}
          <div class="viste"><figure><img src={anteprima.viste[0].img} alt={anteprima.viste[0].nome} /></figure></div>
        {:else if !esito && anteprima.senzaVista && voceScelta}
          <div class="senza-vista">
            <Icona nome={`ruolo-${voceScelta.ruolo || 'altri'}` as NomeIcona} size={40} />
            <p class="aiuto">{t.anteprima_assente}</p>
            {#if info}<p class="aiuto">{descrizione(voceScelta.nome, info)}</p>{/if}
            <button class="indietro" title={impostazioni.conTasti(t.mostra_nel_finder, 'mostra_finder')} onclick={() => voceScelta && revealItemInDir(voceScelta.percorso)}><Icona nome="finder" />{t.mostra_nel_finder}</button>
          </div>
        {/if}
        {#if esito?.stato === 'lavoro'}
          <div class="lavoro">{#key operazioni.lavoroQui?.id}<Avanzamento {t} passo={operazioni.lavoroQui?.passo} grande aiuto={t.in_corso_aiuto} onferma={() => operazioni.ferma(progetto.scelto ?? SENZA)} />{/key}</div>
        {:else if esito?.stato === 'errore'}
          <p class="vuoto-titolo">{t.errore_titolo}</p>
          <p class="errore">{esito.messaggio}</p>
        {:else if esito?.stato === 'ok'}
          <div class="barra-esito">
            {#if daRifare}<span class="da-rifare">○ {daRifare}</span>{:else}<span class="fatto">✓ {t.fatto}</span>{/if}
            <button class="indietro" title={impostazioni.conTasti(t.mostra_nel_finder, 'mostra_finder')} onclick={() => esito.stato === 'ok' && revealItemInDir(esito.uscita)}><Icona nome="finder" />{t.mostra_nel_finder}</button>
          </div>
          {#if anteprima.viste.length}
            <div class="viste" class:griglia={anteprima.viste.length > 1}>
              {#each anteprima.viste as v (v.nome)}
                <figure><img src={v.img} alt={v.nome} /><figcaption>{v.nome}</figcaption></figure>
              {/each}
            </div>
          {/if}
          <h3 class="titolo-sezione">{t.rapporto}</h3>
          {#if esito.rapporto}{@render rapporto(esito.rapporto)}{:else}<p class="aiuto">{t.nessun_rapporto}</p>{/if}
        {/if}
      </div>
    {/if}
  </main>

<style>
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
  .titolo-sezione {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--testo-2);
    margin-bottom: 12px;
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
  /* lo zoom dell'anteprima (⌘+ ⌘− ⌘0) */
  .viste,
  .vivo-tela {
    zoom: var(--zoom, 1);
  }
  .senza-vista {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--s3);
    margin-top: 15vh;
    color: var(--testo-3);
    text-align: center;
  }
  .barra-esito {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 18px;
  }
  .barra-esito {
    gap: var(--s3);
  }
  .barra-esito .indietro {
    margin-bottom: 0;
    flex: none;
    white-space: nowrap;
  }
  .da-rifare {
    font-size: 13px;
    font-weight: 600;
    color: var(--attenzione-testo);
  }
  .senza-vista .aiuto {
    margin: 0;
  }
  .fatto {
    font-size: 13px;
    font-weight: 600;
    color: var(--ok-testo);
  }
  .viste {
    margin: 0 0 20px;
  }
  .viste.griglia {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 12px;
  }
  .viste figure {
    margin: 0;
  }
  .viste img {
    display: block;
    max-width: 100%;
    max-height: 420px;
    margin: 0 auto;
    border: 1px solid var(--bordo);
    border-radius: 3px;
    background: #fff;
  }
  .viste.griglia img {
    max-height: 150px;
  }
  .viste figcaption {
    margin-top: 4px;
    font-size: 11px;
    color: var(--testo-2);
    text-align: center;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .risultato.vivo {
    max-width: none;
  }
  .testa-vivo {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 16px;
  }
  .copertina-vivo {
    display: block;
    max-width: 100%;
    max-height: calc(100vh - 230px);
    margin: 0 auto 18px;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.5), 0 8px 28px rgba(0, 0, 0, 0.35);
    transition: opacity 0.2s;
  }
  .vivo-tela.contagocce .copertina-vivo {
    cursor: crosshair;
    outline: 2px solid var(--accento);
    outline-offset: 3px;
  }
  .copertina-vivo.sbiadita {
    opacity: 0.75;
  }
  .chiedi {
    max-width: 320px;
    margin: 40px auto;
    display: flex;
    flex-direction: column;
    gap: 6px;
    text-align: center;
  }
  .chiedi input {
    font: inherit;
    font-size: 18px;
    text-align: center;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 8px;
    margin-top: 6px;
    -webkit-user-select: text;
    user-select: text;
  }
  .chiedi input:focus {
    outline: 1px solid var(--accento);
    border-color: var(--accento);
  }
  .misure summary {
    font-size: 12px;
    color: var(--testo-2);
    cursor: pointer;
    margin-bottom: 8px;
  }
  .rapporto {
    font-family: ui-monospace, 'SF Mono', Menlo, monospace;
    font-size: 12px;
    line-height: 1.5;
    color: var(--testo-2);
    margin: 0;
    -webkit-user-select: text;
    user-select: text;
  }
  .riga-rapporto {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    text-indent: -2ch;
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
