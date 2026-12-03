<script lang="ts" module>
  import { invoke } from '@tauri-apps/api/core';
  import type { Tabelle } from './colore';
  // le tabelle di ogni profilo si chiedono una volta sola per sessione
  const cache = new Map<string, Promise<Tabelle>>();
  export function tabelle(profilo: string): Promise<Tabelle> {
    if (!cache.has(profilo)) {
      const p = invoke<Tabelle>('tabelle_colore', { profilo });
      p.catch(() => cache.delete(profilo));
      cache.set(profilo, p);
    }
    return cache.get(profilo)!;
  }
</script>

<script lang="ts">
  // Selettore colore come nei programmi di grafica: quadrato colore e tonalità, slider in RGB, HSB, CMYK o Lab,
  // HEX, profilo di stampa, avviso se il colore non si stampa o se c'è troppo inchiostro, contagocce.
  // Mentre si trascina chiama `onanteprima` (l'anteprima si ritocca all'istante); quando si lascia, `onscelta`.
  import { untrack } from 'svelte';
  import type { Testi } from './testi';
  import {
    aCmyk, aHex, aHsb, aLab, daCmyk, daHex, daHsb, daLab, deltaE, limitaInchiostro, tondo,
    type CMYK, type RGB,
  } from './colore';

  let {
    t,
    valore,
    cmyk: cmykIniziale = '',
    profilo = 'patinata',
    massimo = 300,
    onscelta,
    onanteprima,
    oncontagocce,
    onprofilo,
  }: {
    t: Testi;
    valore: string;
    cmyk?: string;
    profilo?: string;
    massimo?: number;
    onscelta: (hex: string, cmyk: string) => void;
    onanteprima?: (hex: string) => void;
    oncontagocce?: (prendi: (hex: string) => void) => void;
    onprofilo?: (p: string) => void;
  } = $props();

  type Modo = 'RGB' | 'HSB' | 'CMYK' | 'Lab';
  let modo = $state<Modo>('RGB');
  // il selettore parte dal colore di quando si apre (poi è lui a decidere: si ricrea a ogni apertura)
  const prima = untrack(() => valore);
  let rgb = $state<RGB>(daHex(prima) ?? [128, 128, 128]);
  let tinta = $state(aHsb(daHex(prima) ?? [128, 128, 128])[0]); // si ricorda la tonalità anche sui grigi
  // il CMYK scritto a mano (o arrivato già scelto) vale così com'è; altrimenti si calcola dal profilo
  let cmykScritto = $state<CMYK | null>(leggiCmyk(untrack(() => cmykIniziale)));
  let tab = $state<Tabelle | null>(null);
  let erroreTab = $state('');
  let contagocceAttivo = $state(false);

  function leggiCmyk(s: string): CMYK | null {
    const v = (s ?? '').split(',').map(Number);
    return v.length === 4 && v.every((x) => Number.isFinite(x)) ? (v as CMYK) : null;
  }

  // cambiando profilo si ricalcola il CMYK (o, se era scritto a mano, il colore che ne viene) e si conferma
  let caricate = 0;
  $effect(() => {
    const p = profilo;
    tab = null;
    erroreTab = '';
    tabelle(p)
      .then((t) => {
        tab = t;
        if (cmykScritto) rgb = daCmyk(t, cmykScritto);
        if (caricate++ > 0) conferma();
      })
      .catch((e) => (erroreTab = String(e)));
  });

  const hsb = $derived.by(() => {
    const [h, s, b] = aHsb(rgb);
    return [s > 0.5 && b > 0.5 ? h : tinta, s, b] as [number, number, number];
  });
  const lab = $derived(aLab(rgb));
  const cmykGrezzo = $derived<CMYK | null>(cmykScritto ?? (tab ? aCmyk(tab, rgb) : null));
  const cmyk = $derived<CMYK | null>(cmykGrezzo && (cmykScritto ? cmykGrezzo : limitaInchiostro(cmykGrezzo, massimo)));
  const inchiostro = $derived(cmykGrezzo ? Math.round(cmykGrezzo.reduce((a, b) => a + b, 0)) : 0);
  const stampato = $derived<RGB | null>(tab && cmyk ? daCmyk(tab, cmyk) : null);
  const scarto = $derived(stampato ? deltaE(rgb, stampato) : 0);
  const hex = $derived(aHex(rgb));
  let campoHex = $state('');
  $effect(() => {
    campoHex = hex;
  });

  // ---- cambi
  function daRgb(c: RGB, trascino: boolean) {
    rgb = c.map((v) => Math.min(255, Math.max(0, v))) as RGB;
    cmykScritto = null;
    const [h, s, b] = aHsb(rgb);
    if (s > 0.5 && b > 0.5) tinta = h;
    avvisa(trascino);
  }
  function daCmykScritto(c: CMYK, trascino: boolean) {
    if (!tab) return;
    cmykScritto = c.map((v) => Math.min(100, Math.max(0, v))) as CMYK;
    rgb = daCmyk(tab, cmykScritto);
    avvisa(trascino);
  }
  function avvisa(trascino: boolean) {
    if (trascino) onanteprima?.(aHex(rgb));
    else conferma();
  }
  function conferma() {
    onscelta(aHex(rgb), cmyk ? tondo(cmyk).join(',') : '');
  }

  // ---- quadrato colore (saturazione → destra, luminosità → su)
  let quadrato: HTMLDivElement | undefined = $state();
  function trascinaQuadrato(e: PointerEvent) {
    if (!quadrato) return;
    const r = quadrato.getBoundingClientRect();
    const s = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)) * 100;
    const b = (1 - Math.min(1, Math.max(0, (e.clientY - r.top) / r.height))) * 100;
    rgb = daHsb(tinta, s, b);
    cmykScritto = null;
    onanteprima?.(aHex(rgb));
  }
  function giuQuadrato(e: PointerEvent) {
    quadrato?.setPointerCapture(e.pointerId);
    trascinaQuadrato(e);
  }
  function suQuadrato(e: PointerEvent) {
    if (quadrato?.hasPointerCapture(e.pointerId)) {
      quadrato.releasePointerCapture(e.pointerId);
      conferma();
    }
  }
  function tastiQuadrato(e: KeyboardEvent) {
    const d = e.shiftKey ? 10 : 1;
    const [, s, b] = hsb;
    const mosse: Record<string, [number, number]> = { ArrowLeft: [-d, 0], ArrowRight: [d, 0], ArrowUp: [0, d], ArrowDown: [0, -d] };
    const m = mosse[e.key];
    if (!m) return;
    e.preventDefault();
    rgb = daHsb(tinta, Math.min(100, Math.max(0, s + m[0])), Math.min(100, Math.max(0, b + m[1])));
    cmykScritto = null;
    conferma();
  }

  // ---- slider: [etichetta, minimo, massimo, valore, unità, colori del binario, imposta]
  type Cursore = { nome: string; min: number; max: number; v: number; unita: string; binario: string; imposta: (v: number, trascino: boolean) => void };
  const sfuma = (colori: RGB[]) => `linear-gradient(to right, ${colori.map((c) => aHex(c)).join(', ')})`;
  const tappe = (f: (t: number) => RGB, n = 7) => sfuma(Array.from({ length: n }, (_, i) => f(i / (n - 1))));
  const cursori = $derived.by<Cursore[]>(() => {
    const [r, g, b] = rgb;
    if (modo === 'RGB')
      return [
        { nome: 'R', min: 0, max: 255, v: r, unita: '', binario: sfuma([[0, g, b], [255, g, b]]), imposta: (v, t) => daRgb([v, g, b], t) },
        { nome: 'G', min: 0, max: 255, v: g, unita: '', binario: sfuma([[r, 0, b], [r, 255, b]]), imposta: (v, t) => daRgb([r, v, b], t) },
        { nome: 'B', min: 0, max: 255, v: b, unita: '', binario: sfuma([[r, g, 0], [r, g, 255]]), imposta: (v, t) => daRgb([r, g, v], t) },
      ];
    if (modo === 'HSB') {
      const [h, s, v] = hsb;
      return [
        { nome: 'H', min: 0, max: 360, v: h, unita: '°', binario: tappe((t) => daHsb(t * 360, 100, 100), 13), imposta: (x, t) => { tinta = x; daRgb(daHsb(x, s, v), t); } },
        { nome: 'S', min: 0, max: 100, v: s, unita: '%', binario: tappe((t) => daHsb(h, t * 100, v), 3), imposta: (x, t) => daRgb(daHsb(h, x, v), t) },
        { nome: 'B', min: 0, max: 100, v: v, unita: '%', binario: tappe((t) => daHsb(h, s, t * 100), 3), imposta: (x, t) => daRgb(daHsb(h, s, x), t) },
      ];
    }
    if (modo === 'Lab') {
      const [L, a, bb] = lab;
      return [
        { nome: 'L', min: 0, max: 100, v: L, unita: '', binario: tappe((t) => daLab(t * 100, a, bb)[0]), imposta: (x, t) => daRgb(daLab(x, a, bb)[0], t) },
        { nome: 'a', min: -128, max: 127, v: a, unita: '', binario: tappe((t) => daLab(L, -128 + t * 255, bb)[0]), imposta: (x, t) => daRgb(daLab(L, x, bb)[0], t) },
        { nome: 'b', min: -128, max: 127, v: bb, unita: '', binario: tappe((t) => daLab(L, a, -128 + t * 255)[0]), imposta: (x, t) => daRgb(daLab(L, a, x)[0], t) },
      ];
    }
    const c = cmyk ?? [0, 0, 0, 0];
    const conTab = (f: (t: number) => CMYK) => (tab ? tappe((t) => daCmyk(tab!, f(t)), 5) : 'var(--rilievo)');
    const k = (i: number) => (v: number, t: boolean) => {
      const n = [...c] as CMYK;
      n[i] = v;
      daCmykScritto(n, t);
    };
    return ['C', 'M', 'Y', 'K'].map((nome, i) => ({
      nome, min: 0, max: 100, v: c[i], unita: '%',
      binario: conTab((t) => { const n = [...c] as CMYK; n[i] = t * 100; return n; }),
      imposta: k(i),
    }));
  });

  function scriviHex() {
    const c = daHex(campoHex);
    if (c) daRgb(c, false);
    else campoHex = hex;
  }
  function usaStampabile() {
    if (stampato && cmyk) daCmykScritto(cmyk, false);
  }
  function prendiColore() {
    if (!oncontagocce) return;
    contagocceAttivo = true;
    oncontagocce((h) => {
      contagocceAttivo = false;
      const c = daHex(h);
      if (c) daRgb(c, false);
    });
  }
</script>

<svelte:window onkeydown={(e) => e.key === 'Escape' && contagocceAttivo && (contagocceAttivo = false)} />
<div class="selettore">
  <div
    class="quadrato"
    bind:this={quadrato}
    style:background-color={aHex(daHsb(tinta, 100, 100))}
    role="slider"
    tabindex="0"
    aria-label={t.col_sl}
    aria-valuetext={t.col_sl_valore.replace('{s}', String(Math.round(hsb[1]))).replace('{l}', String(Math.round(hsb[2])))}
    aria-valuenow={Math.round(hsb[1])}
    onpointerdown={giuQuadrato}
    onpointermove={(e) => quadrato?.hasPointerCapture(e.pointerId) && trascinaQuadrato(e)}
    onpointerup={suQuadrato}
    onpointercancel={suQuadrato}
    onkeydown={tastiQuadrato}
  >
    <span class="mirino" style:left={`${hsb[1]}%`} style:top={`${100 - hsb[2]}%`} style:background={hex}></span>
  </div>
  <input
    class="binario tonalita"
    type="range" min="0" max="360" step="1"
    aria-label={t.col_tonalita}
    value={tinta}
    oninput={(e) => { tinta = +e.currentTarget.value; daRgb(daHsb(tinta, Math.max(hsb[1], 1), Math.max(hsb[2], 1)), true); }}
    onchange={conferma}
  />

  <div class="confronto">
    <span class="campione" style:background={prima} title={t.col_prima.replace('{hex}', prima)}></span>
    <span class="campione" style:background={hex} title={t.col_ora.replace('{hex}', hex)}></span>
    <input class="hex" type="text" spellcheck="false" aria-label="HEX" bind:value={campoHex}
      onkeydown={(e) => e.key === 'Enter' && scriviHex()} onblur={scriviHex} />
    {#if oncontagocce}
      <button class="contagocce" class:attivo={contagocceAttivo} onclick={prendiColore}
        title={t.col_contagocce_aiuto} aria-label={t.col_contagocce}>
        <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M10.6 1.6a2 2 0 0 1 2.8 2.8l-1.7 1.7.7.7-1.1 1.1-.7-.7-5.2 5.2H3.3v-2.1L8.5 5.1l-.7-.7 1.1-1.1.7.7z" fill="currentColor"/></svg>
      </button>
    {/if}
  </div>
  {#if contagocceAttivo}<p class="aiuto">{t.col_contagocce_clic}</p>{/if}

  <div class="modi" role="tablist" aria-label={t.col_modello}>
    {#each ['RGB', 'HSB', 'CMYK', 'Lab'] as m (m)}
      <button role="tab" aria-selected={modo === m} class:attivo={modo === m} onclick={() => (modo = m as Modo)}>{m}</button>
    {/each}
  </div>

  {#each cursori as c (modo + c.nome)}
    <div class="cursore">
      <span class="sigla">{c.nome}</span>
      <input class="binario" type="range" min={c.min} max={c.max} step="1" value={c.v} style:background={c.binario}
        aria-label={c.nome} disabled={modo === 'CMYK' && !tab}
        oninput={(e) => c.imposta(+e.currentTarget.value, true)}
        onchange={conferma} />
      <input class="numero" type="number" min={c.min} max={c.max} value={Math.round(c.v)} aria-label={t.col_numero.replace('{nome}', c.nome)}
        disabled={modo === 'CMYK' && !tab}
        onchange={(e) => c.imposta(+e.currentTarget.value, false)} />
      <span class="unita">{c.unita}</span>
    </div>
  {/each}

  <label class="etichetta" for="profilo-cmyk">{t.col_profilo}</label>
  <select id="profilo-cmyk" value={profilo} onchange={(e) => onprofilo?.(e.currentTarget.value)}>
    <option value="patinata">{t.col_patinata}</option>
    <option value="usomano">{t.col_usomano}</option>
  </select>
  {#if erroreTab}
    <p class="errore">{erroreTab}</p>
  {:else if cmyk}
    <p class="aiuto">
      {t.col_in_stampa.replace('{cmyk}', `C${Math.round(cmyk[0])} M${Math.round(cmyk[1])} Y${Math.round(cmyk[2])} K${Math.round(cmyk[3])}`)}
      · {!cmykScritto && inchiostro > massimo
        ? t.col_ridotto.replace('{n}', String(inchiostro)).replace('{max}', String(massimo))
        : t.col_inchiostro.replace('{n}', String(Math.round(cmyk.reduce((a, b) => a + b, 0))))}
    </p>
    {#if cmykScritto && inchiostro > massimo}
      <p class="avviso">{t.col_troppo.replace('{n}', String(inchiostro)).replace('{max}', String(massimo))}</p>
    {/if}
    {#if stampato && scarto > 6}
      <div class="fuori">
        <span class="campione" style:background={hex}></span>
        <span class="campione" style:background={aHex(stampato)}></span>
        <span class="aiuto">{t.col_fuori}</span>
        <button class="gettone" onclick={usaStampabile}>{t.col_usa}</button>
      </div>
    {/if}
  {:else}
    <p class="aiuto">{t.col_preparo}</p>
  {/if}
</div>

<style>
  .selettore {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 10px;
    margin-top: 6px;
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
  }
  .quadrato {
    position: relative;
    height: 132px;
    border-radius: 4px;
    background-image: linear-gradient(to top, #000, transparent), linear-gradient(to right, #fff, transparent);
    cursor: crosshair;
    touch-action: none;
  }
  .quadrato:focus-visible {
    outline: 2px solid var(--accento);
    outline-offset: 2px;
  }
  .mirino {
    position: absolute;
    width: 12px;
    height: 12px;
    margin: -6px 0 0 -6px;
    border: 2px solid #fff;
    border-radius: 50%;
    box-shadow: 0 0 0 1px rgb(0 0 0 / 0.6);
    pointer-events: none;
  }
  .binario {
    -webkit-appearance: none;
    appearance: none;
    width: 100%;
    height: 10px;
    border-radius: 5px;
    margin: 0;
    background: var(--bordo);
  }
  .tonalita {
    background: linear-gradient(to right, #f00, #ff0, #0f0, #0ff, #00f, #f0f, #f00);
  }
  .binario::-webkit-slider-thumb {
    -webkit-appearance: none;
    width: 14px;
    height: 14px;
    border-radius: 50%;
    background: #fff;
    border: 1px solid rgb(0 0 0 / 0.5);
    box-shadow: 0 1px 2px rgb(0 0 0 / 0.5);
  }
  .binario:disabled {
    opacity: 0.4;
  }
  .confronto {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .campione {
    width: 22px;
    height: 22px;
    border-radius: 4px;
    border: 1px solid rgb(255 255 255 / 0.15);
    flex: none;
  }
  .confronto .campione + .campione {
    margin-left: -6px;
  }
  .hex {
    flex: 1;
    min-width: 0;
    font-family: ui-monospace, 'SF Mono', Menlo, monospace;
    text-transform: uppercase;
  }
  .contagocce {
    flex: none;
    width: 28px;
    height: 26px;
    display: grid;
    place-items: center;
    border-radius: 4px;
  }
  .contagocce.attivo {
    background: var(--accento);
    color: #fff;
  }
  .modi {
    display: flex;
    gap: 2px;
    background: var(--pannello);
    border-radius: 5px;
    padding: 2px;
  }
  .modi button {
    flex: 1;
    padding: 3px 0;
    font-size: 11px;
    border: 0;
    background: transparent;
    border-radius: 4px;
  }
  .modi button.attivo {
    background: var(--bordo);
    color: var(--testo);
  }
  .cursore {
    display: grid;
    grid-template-columns: 14px 1fr 46px 12px;
    align-items: center;
    gap: 6px;
  }
  .sigla,
  .unita {
    font-size: 11px;
    opacity: 0.7;
  }
  .numero {
    width: 100%;
    padding: 2px 4px;
    font-variant-numeric: tabular-nums;
    text-align: right;
  }
  .fuori {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }
  .fuori .campione + .campione {
    margin-left: -6px;
  }
  .avviso {
    color: #e0a040;
    font-size: 12px;
    margin: 0;
  }
</style>
