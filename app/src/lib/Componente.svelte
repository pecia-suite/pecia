<script lang="ts">
  // La scheda di un componente facoltativo (Blender, LanguageTool con Java).
  // Grande nelle Impostazioni › Componenti; piccola dentro lo strumento che ne ha bisogno, quando manca.
  import { onDestroy, onMount } from 'svelte';
  import { open as scegliFile, ask as chiedi } from '@tauri-apps/plugin-dialog';
  import type { Testi } from '$lib/testi';
  import { componenti, mb, nomi, type Avanzamento, type StatoComponente } from '$lib/componenti.svelte';

  let {
    id,
    t,
    lingua = 'it',
    piccola = false,
    onimpostazioni,
  }: { id: string; t: Testi; lingua?: string; piccola?: boolean; onimpostazioni?: () => void } = $props();

  const nome = $derived(nomi[id] ?? id);
  const s = $derived<StatoComponente | undefined>(componenti.stati[id]);
  const lavoro = $derived<Avanzamento | undefined>(componenti.lavori[id]);
  const esito = $derived(componenti.esiti[id]);
  const java = $derived(s?.java ?? null);

  onMount(() => {
    componenti.visibili++;
    componenti.aggiorna(id);
  });
  onDestroy(() => componenti.visibili--);

  const dove = (d: string) => (t as unknown as Record<string, string>)[`comp_dove_${d}`] ?? d;
  const per = $derived(id === 'blender' ? t.comp_blender_per : t.comp_lt_per);
  const testo = $derived(id === 'blender' ? t.comp_blender_testo : t.comp_lt_testo);
  const usato = $derived(id === 'blender' ? t.comp_blender_usato : t.comp_lt_usato);
  const pesoStimato = $derived(id === 'blender' ? t.comp_blender_peso : t.comp_lt_peso);
  const serveJava = $derived(id === 'languagetool' && !!java && java.stato !== 'trovato' && s?.in_uso?.dove !== 'in_funzione');

  // lo stato in una parola, con il pallino
  const chip = $derived.by(() => {
    if (lavoro) return { classe: 'lavoro', testo: lavoro.fase === 'installo' ? t.comp_stato_installo : t.comp_stato_scarico };
    if (!s) return { classe: 'spento', testo: '…' };
    if (s.stato === 'trovato') return { classe: 'ok', testo: `${t.comp_stato_trovato} · ${s.in_uso?.versione ?? ''}` };
    if (s.stato === 'vecchio') return { classe: 'attenzione', testo: t.comp_stato_vecchio };
    if (s.stato === 'manca_java') return { classe: 'attenzione', testo: t.comp_stato_manca_java };
    return { classe: 'spento', testo: t.comp_stato_mancante };
  });
  const daInstallare = $derived(!!s && s.stato !== 'trovato');
  const vecchia = $derived(s?.copie.filter((c) => !c.adatta).sort((a, b) => (a.versione < b.versione ? 1 : -1))[0]);

  // ---- la barra: percentuale, MB, tempo che manca
  const percento = $derived(lavoro && lavoro.totale > 0 ? Math.min(100, (lavoro.fatti / lavoro.totale) * 100) : 0);
  const indeterminata = $derived(!lavoro || lavoro.fase === 'cerco' || lavoro.fase === 'installo' || lavoro.totale === 0);
  const riga = $derived.by(() => {
    if (!lavoro) return '';
    const cosa = lavoro.cosa === 'prova' ? '' : lavoro.cosa || nome;
    switch (lavoro.fase) {
      case 'cerco':
        return t.comp_fase_cerco;
      case 'attesa_rete':
        return t.comp_fase_attesa_rete;
      case 'controllo':
        return t.comp_fase_controllo.replace('{cosa}', cosa);
      case 'installo':
        return lavoro.cosa === 'prova' ? t.comp_fase_prova : t.comp_fase_installo.replace('{cosa}', cosa).replace(' …', '…');
      default:
        return t.comp_fase_scarico.replace('{cosa}', cosa);
    }
  });
  const dettaglio = $derived.by(() => {
    if (!lavoro || (lavoro.fase !== 'scarico' && lavoro.fase !== 'attesa_rete') || !lavoro.totale) return '';
    const parti = [t.comp_di.replace('{fatti}', mb(lavoro.fatti, lingua)).replace('{totale}', mb(lavoro.totale, lingua))];
    if (lavoro.fase === 'scarico' && lavoro.velocita && lavoro.velocita > 1000) {
      const sec = (lavoro.totale - lavoro.fatti) / lavoro.velocita;
      const tempo = sec < 60 ? t.comp_secondi.replace('{n}', String(Math.max(1, Math.round(sec / 5) * 5))) : t.comp_minuti.replace('{n}', String(Math.round(sec / 60)));
      parti.push(t.comp_manca.replace('{t}', tempo));
    }
    return parti.join(' · ');
  });

  // ---- azioni
  async function scarica() {
    if (s?.browser) await componenti.apriPagine(id);
    else await componenti.procura(id);
  }
  async function trova() {
    const r = await scegliFile({
      title: id === 'blender' ? t.comp_trova_blender : t.comp_trova_lt,
      directory: id !== 'blender',
      multiple: false,
      defaultPath: id === 'blender' ? '/Applications' : undefined,
      filters: id === 'blender' ? [{ name: 'Blender', extensions: ['app'] }] : undefined,
    });
    if (typeof r === 'string') await componenti.esegui(id, 'componente_indica', { percorso: r });
  }
  async function togli() {
    if (!s) return;
    const si = await chiedi(`${t.comp_togli_domanda.replace('{nome}', nome).replace('{mb}', mb(s.peso_pecia, lingua))}\n\n${t.comp_togli_aiuto}`, {
      title: t.comp_togli,
      kind: 'warning',
      okLabel: t.comp_togli,
      cancelLabel: t.comp_annulla,
    });
    if (si) await componenti.esegui(id, 'componente_togli', {});
  }
  const nomeFile = (p: string | null | undefined) => (p ? p.split('/').pop() : '');
</script>

<article class="componente" class:piccola aria-label={nome}>
  <header>
    <div class="titoli">
      <h3>{nome}</h3>
      {#if !piccola}<p class="per">{t.comp_facoltativo} · {per}</p>{/if}
    </div>
    <span class="chip {chip.classe}">
      {#if lavoro}<span class="rotella" aria-hidden="true"></span>{:else}<span class="pallino" aria-hidden="true"></span>{/if}
      {chip.testo}
    </span>
  </header>

  <p class="testo">{piccola && id === 'blender' ? t.comp_serve_blender : testo}</p>

  {#if !piccola}
    <dl>
      <dt>{t.comp_usato_da}</dt>
      <dd>{usato}</dd>
      {#if s?.in_uso}
        <dt>{t.comp_in_uso}</dt>
        <dd>
          <span class="percorso" title={s.in_uso.percorso}>{s.in_uso.percorso}</span>
          <span class="nota">{dove(s.in_uso.dove)}</span>
        </dd>
      {/if}
      {#if s && s.copie.filter((c) => c.adatta).length > 1}
        <dt>{t.comp_copie}</dt>
        <dd>
          <select
            value={s.in_uso?.percorso ?? ''}
            onchange={(e) => componenti.esegui(id, 'componente_scegli', { percorso: e.currentTarget.value })}
          >
            {#each s.copie.filter((c) => c.adatta) as c (c.percorso)}
              <option value={c.percorso}>{c.versione} · {dove(c.dove)} · {c.percorso}</option>
            {/each}
          </select>
        </dd>
      {/if}
      {#if id === 'languagetool' && java && s?.in_uso?.dove !== 'in_funzione'}
        <dt>{t.comp_java}</dt>
        <dd>
          {#if java.in_uso}
            <span class="percorso" title={java.in_uso.percorso}>{t.comp_java_trovato.replace('{v}', java.in_uso.versione).replace('{dove}', dove(java.in_uso.dove))}</span>
          {:else if java.copie.length}
            {t.comp_java_vecchio.replace('{v}', java.copie[0].versione).replace('{min}', java.minimo)}
          {:else}
            {t.comp_java_manca}
          {/if}
        </dd>
      {/if}
      {#if s && s.peso_pecia > 0}
        <dt></dt>
        <dd class="nota">{t.comp_peso_pecia.replace('{mb}', mb(s.peso_pecia, lingua))}</dd>
      {:else if daInstallare}
        <dt></dt>
        <dd class="nota">{pesoStimato}{#if serveJava}<br />{t.comp_lt_java_peso}{/if}</dd>
      {/if}
    </dl>
  {/if}

  {#if vecchia && s?.stato === 'vecchio'}
    <p class="avviso">{t.comp_vecchio_aiuto.replace('{v}', vecchia.versione).replace('{min}', s.minimo)}</p>
  {/if}

  {#if lavoro}
    <div class="avanzamento" role="status" aria-live="polite">
      <div class="barra" class:indeterminata class:ferma={lavoro.fase === 'attesa_rete'}>
        <div class="riempimento" style:width={indeterminata ? undefined : `${percento}%`}></div>
      </div>
      <div class="riga-avanzamento">
        <span class="rotella" aria-hidden="true"></span>
        <div class="parole">
          <span class="fase">{riga}{#if !indeterminata && lavoro.fase === 'scarico'}<span class="percento">&nbsp;· {Math.floor(percento)}%</span>{/if}</span>
          {#if dettaglio}<span class="nota">{dettaglio}</span>{/if}
          {#if !piccola}<span class="nota">{t.comp_continua}</span>{/if}
        </div>
        <button class="secondario" onclick={() => componenti.annulla(id)}>{t.comp_annulla}</button>
      </div>
    </div>
  {:else}
    {#if s?.nei_download && daInstallare}
      <div class="proposta">
        <p>
          {t.comp_nei_download.replace('{file}', nomeFile(s.nei_download) ?? '')}
          {#if serveJava && java?.nei_download}<br /><span class="nota">{t.comp_nei_download_java.replace('{file}', nomeFile(java.nei_download) ?? '')}</span>{/if}
        </p>
        <button class="primario" onclick={() => componenti.procura(id, true)}>{t.comp_installa}</button>
      </div>
    {:else if componenti.inAttesaBrowser[id] && daInstallare}
      <p class="nota attesa">{t.comp_browser_attesa}</p>
    {/if}

    {#if esito?.tipo === 'errore'}
      <p class="errore">{esito.messaggio}</p>
    {:else if esito?.tipo === 'annullato'}
      <p class="nota">{t.comp_annullato}</p>
    {:else if esito?.tipo === 'fine' && s?.stato === 'trovato'}
      <p class="fatto">✓ {t.comp_fatto.replace('{nome}', nome)}</p>
    {/if}

    <div class="azioni">
      {#if daInstallare}
        <button class="primario" onclick={scarica}>{s?.browser ? t.comp_apri_pagina : t.comp_scarica}</button>
      {/if}
      {#if !piccola || daInstallare}
        <button class="secondario" onclick={trova}>{t.comp_trova}</button>
      {/if}
      {#if !piccola}
        <button class="secondario" onclick={() => componenti.aggiorna(id)}>{t.comp_controlla}</button>
        {#if s && s.peso_pecia > 0}
          <button class="secondario pericolo" onclick={togli}>{t.comp_togli}</button>
        {/if}
      {/if}
    </div>
    {#if daInstallare}
      <label class="spunta">
        <input type="checkbox" checked={s?.browser ?? false} onchange={(e) => componenti.esegui(id, 'componente_browser', { si: e.currentTarget.checked })} />
        <span>{t.comp_browser}</span>
      </label>
      {#if !piccola && s?.browser}<p class="nota rientro">{t.comp_browser_aiuto}</p>{/if}
    {/if}
    {#if piccola && onimpostazioni}
      <button class="collegamento" onclick={onimpostazioni}>{t.comp_altre_scelte}</button>
    {/if}
  {/if}
</article>

<style>
  .componente {
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: 10px;
    padding: 16px 18px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .componente.piccola {
    padding: 14px;
    gap: 9px;
  }
  header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12px;
  }
  h3 {
    font-size: 15px;
    font-weight: 600;
    letter-spacing: -0.005em;
  }
  .piccola h3 {
    font-size: 13px;
  }
  .per {
    font-size: 11px;
    color: var(--testo-3);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-top: 2px;
  }
  .testo {
    font-size: 12px;
    color: var(--testo-2);
    line-height: 1.5;
  }

  /* lo stato: un pallino e una parola, come le etichette dei programmi di oggi */
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    flex-shrink: 0;
    font-size: 11px;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
    padding: 3px 9px 3px 8px;
    border-radius: 999px;
    border: 1px solid var(--bordo);
    color: var(--testo-2);
    white-space: nowrap;
  }
  .pallino {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    border: 1.5px solid var(--testo-3);
  }
  .chip.ok {
    color: #b9d8b0;
    border-color: rgba(120, 190, 110, 0.35);
    background: rgba(120, 190, 110, 0.08);
  }
  .chip.ok .pallino {
    background: #7fc372;
    border-color: #7fc372;
  }
  .chip.attenzione {
    color: #e8c48a;
    border-color: rgba(232, 180, 100, 0.35);
    background: rgba(232, 180, 100, 0.08);
  }
  .chip.attenzione .pallino {
    background: #e0a858;
    border-color: #e0a858;
  }
  .chip.lavoro {
    color: #c9d0ff;
    border-color: rgba(64, 90, 255, 0.45);
    background: rgba(64, 90, 255, 0.12);
  }

  dl {
    display: grid;
    grid-template-columns: max-content 1fr;
    gap: 5px 14px;
    margin: 2px 0 0;
    font-size: 12px;
  }
  dt {
    color: var(--testo-3);
  }
  dd {
    margin: 0;
    min-width: 0;
    color: var(--testo-2);
  }
  .percorso {
    display: block;
    color: var(--testo);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    -webkit-user-select: text;
    user-select: text;
  }
  .nota {
    font-size: 11.5px;
    color: var(--testo-3);
    line-height: 1.45;
  }
  dd select {
    width: 100%;
    font: inherit;
    font-size: 12px;
    color: var(--testo);
    background: var(--pannello);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 4px 6px;
  }
  .avviso {
    font-size: 12px;
    color: #e8c48a;
  }
  .errore {
    font-size: 12px;
    color: #e8a07a;
    line-height: 1.45;
  }
  .fatto {
    font-size: 12px;
    color: #b9d8b0;
  }

  /* ---- avanzamento: barra sottile nel colore d'accento e una rotella minima */
  .avanzamento {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 12px;
    border-radius: 8px;
    background: var(--pannello);
    border: 1px solid var(--bordo);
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
  .barra.ferma .riempimento {
    background: var(--testo-3);
    box-shadow: none;
  }
  @keyframes scorre {
    from {
      left: -35%;
    }
    to {
      left: 100%;
    }
  }
  .riga-avanzamento {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  /* nel pannello dello strumento c'è poco spazio: Annulla va sotto il testo */
  .piccola .riga-avanzamento {
    flex-wrap: wrap;
    align-items: flex-start;
  }
  .piccola .riga-avanzamento .rotella {
    margin-top: 3px;
  }
  .piccola .riga-avanzamento button {
    margin-left: 22px;
  }
  .piccola .parole {
    flex-basis: calc(100% - 22px);
  }
  .parole {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 1px;
  }
  .fase {
    font-size: 12px;
    color: var(--testo);
    font-variant-numeric: tabular-nums;
  }
  .percento {
    color: var(--testo-2);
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
  .chip .rotella {
    width: 9px;
    height: 9px;
  }
  @keyframes gira {
    to {
      transform: rotate(360deg);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .rotella,
    .barra.indeterminata .riempimento {
      animation-duration: 3s;
    }
  }

  .proposta {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 12px;
    border-radius: 8px;
    border: 1px solid rgba(64, 90, 255, 0.4);
    background: rgba(64, 90, 255, 0.08);
    font-size: 12px;
  }
  .proposta p {
    flex: 1;
    min-width: 0;
    word-break: break-word;
  }
  .attesa {
    padding-left: 10px;
    border-left: 2px solid var(--accento);
  }

  .azioni {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .secondario,
  .primario {
    font: inherit;
    font-size: 12px;
    border-radius: var(--raggio);
    padding: 6px 12px;
    cursor: pointer;
    white-space: nowrap;
  }
  .secondario {
    color: var(--testo);
    background: var(--pannello);
    border: 1px solid var(--bordo);
  }
  .secondario:hover {
    border-color: #444;
  }
  .primario {
    color: #fff;
    background: var(--accento);
    border: 1px solid var(--accento);
  }
  .primario:hover {
    filter: brightness(1.08);
  }
  .pericolo:hover {
    color: #e8a07a;
    border-color: rgba(232, 160, 122, 0.5);
  }
  .spunta {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 12px;
    color: var(--testo-2);
    cursor: pointer;
  }
  .spunta input {
    accent-color: var(--accento);
    margin: 0;
  }
  .rientro {
    margin-left: 21px;
    margin-top: -4px;
  }
  .collegamento {
    align-self: flex-start;
    font: inherit;
    font-size: 11.5px;
    color: var(--testo-3);
    background: none;
    border: 0;
    padding: 0;
    cursor: pointer;
    text-decoration: underline;
    text-underline-offset: 2px;
  }
  .collegamento:hover {
    color: var(--testo);
  }
</style>
