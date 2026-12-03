<script lang="ts">
  import { open as scegliFile } from '@tauri-apps/plugin-dialog';
  import SelettoreColore from './SelettoreColore.svelte';
  import Aiuto from './Aiuto.svelte';
  import type { Snippet } from 'svelte';
  import type { Testi } from './testi';
  // Disegna le opzioni di uno strumento a partire dal JSON di `--spec`.
  // Righe note: sezione, popup, campo, testo_lungo, spunte, info, file, colore, font, peso, immagine.
  // Ogni riga può avere `aiuto` e `mostra_se`. Le opzioni lunghe arrivano divise in `schede`.
  export type Riga = {
    tipo?: string;
    etichetta?: string;
    chiave?: string;
    voci?: [string, string][];
    aiuto?: string;
    /** l'aiuto resta scritto sotto il campo invece di andare nel «?» (per gli avvisi che servono sempre) */
    aiuto_visibile?: boolean;
    suggerimento?: string;
    predefinito?: string;
    estensioni?: string[];
    obbligatorio?: boolean;
    mostra_se?: { chiave: string; valori?: string[]; non?: string[] };
    /** testo_lungo: quante righe */
    altezza?: number;
    /** colore: i colori delle voci, in HEX */
    colori?: Record<string, string>;
    /** campo HEX: la riga colore a cui appartiene */
    chiave_colore_di?: string;
    /** colore con il selettore: dove va l'HEX scelto, come si chiama nel rapporto (per l'anteprima istantanea),
     *  la copertura d'inchiostro massima per ogni stampatore e la chiave dello stampatore */
    chiave_hex?: string;
    nome_rapporto?: string;
    copertura?: Record<string, number>;
    chiave_stampa?: string;
    /** font: i caratteri consigliati, a gruppi */
    consigliati?: [string, string[]][];
    /** peso: la chiave del carattere di cui mostrare gli stili; `auto` = etichetta della scelta automatica */
    di?: string;
    auto?: string;
    /** immagine: il file già scelto (percorso) oppure un posto da riempire (slot, con la chiave del file) */
    percorso?: string;
    slot?: boolean;
    slot_n?: number;
    chiave_file?: string;
    /** popup a due livelli: famiglie [chiave, nome, varianti [valore, nome]] */
    famiglie?: [string, string, [string, string][]][];
    etichetta_famiglia?: string;
    etichetta_variante?: string;
    /** il valore di partenza dipende da un'altra scelta (per esempio lo stampatore) */
    dipende_da?: string;
    predefiniti?: Record<string, string>;
  };
  export type Scheda = { titolo: string; righe: Riga[] };
  export type Spec = {
    titolo: string;
    bottone: string;
    testo?: string;
    righe?: Riga[];
    schede?: Scheda[];
    senza_file?: boolean;
    dipende_dal_file?: boolean;
    dal_vivo?: boolean;
    /** famiglia → stili installati, dal più leggero al più nero */
    caratteri?: Record<string, string[]>;
  };

  /** il legame con l'anteprima al centro, per il selettore colore */
  export type LegameColore = {
    /** i colori com'erano nell'ultima anteprima, per nome del rapporto (Fondo, Titolo…) */
    resi: Record<string, string>;
    /** mentre si trascina: ritocca l'anteprima dal colore di prima a questo (null: smetti) */
    anteprima: (nome: string, hex: string | null) => void;
    /** contagocce: il prossimo clic sull'anteprima dà il colore */
    contagocce: (prendi: (hex: string) => void) => void;
  };

  let { t, spec, scelte = $bindable({}), pulsanteAttivo = false, onavvia, libreria = [], escludi = '', colore, avanzamento, tasti = '' }: {
    t: Testi;
    spec: Spec;
    scelte: Record<string, string>;
    pulsanteAttivo?: boolean;
    onavvia?: () => void;
    /** i file della libreria, da offrire nelle righe «file» e «immagine» */
    libreria?: { percorso: string; nome: string }[];
    /** il file già in uso (non si offre come secondo) */
    escludi?: string;
    colore?: LegameColore;
    /** mentre lo strumento lavora: l'avanzamento al posto del pulsante */
    avanzamento?: Snippet;
    /** la scorciatoia che avvia lo strumento, per il suggerimento del pulsante */
    tasti?: string;
  } = $props();

  // ---- selettore colore: uno aperto alla volta
  let selettoreDi = $state<string | null>(null);
  const coloreAttuale = (r: Riga) => {
    const v = scelte[r.chiave ?? ''];
    if (v === 'hex' && hexValido(scelte[r.chiave_hex ?? ''])) return conCancelletto(scelte[r.chiave_hex!]);
    return r.colori?.[v] ?? (r.nome_rapporto && colore?.resi[r.nome_rapporto]) ?? '#808080';
  };
  function apriSelettore(r: Riga) {
    selettoreDi = selettoreDi === r.chiave ? null : (r.chiave ?? null);
  }
  function sceltaDalSelettore(r: Riga, hex: string, cmyk: string) {
    scelte[r.chiave!] = 'hex';
    scelte[r.chiave_hex!] = hex;
    scelte['cmyk_' + r.chiave_hex] = cmyk;
  }
  function sceltaTinta(r: Riga, valore: string) {
    scelte[r.chiave!] = valore;
    if (r.chiave_hex) scelte['cmyk_' + r.chiave_hex] = '';
    if (selettoreDi === r.chiave) selettoreDi = null;
  }

  const IMMAGINI = ['jpg', 'jpeg', 'png', 'tif', 'tiff'];
  const tutte = $derived<Riga[]>(spec.schede ? spec.schede.flatMap((s) => s.righe) : (spec.righe ?? []));
  let scheda = $state(0);
  $effect(() => {
    void spec;
    scheda = 0;
  });
  const righe = $derived<Riga[]>(spec.schede ? (spec.schede[scheda]?.righe ?? []) : (spec.righe ?? []));
  const caratteri = $derived(spec.caratteri ?? {});

  // Valori iniziali: il predefinito della riga, altrimenti la prima voce del menu.
  $effect(() => {
    for (const r of tutte) {
      if (!r.chiave || r.chiave in scelte) continue;
      if (r.tipo === 'popup' && r.dipende_da && r.predefiniti?.[scelte[r.dipende_da] ?? ''])
        scelte[r.chiave] = r.predefiniti[scelte[r.dipende_da]];
      else if (r.tipo === 'popup' || r.tipo === 'colore' || r.tipo === 'immagine')
        scelte[r.chiave] = String(r.predefinito ?? r.voci?.[0]?.[0] ?? '');
      else if (r.tipo === 'peso') scelte[r.chiave] = String(r.predefinito ?? (r.auto ? 'auto' : 'Regular'));
      else if (r.tipo === 'campo' || r.tipo === 'spunte' || r.tipo === 'testo_lungo' || r.tipo === 'font')
        scelte[r.chiave] = String(r.predefinito ?? '');
    }
  });

  // Scelte che seguono un'altra (codice a barre e prezzo seguono lo stampatore): quando quella cambia,
  // tornano al valore di partenza adatto. Al primo giro si ricorda solo il valore, così le scelte riaperte restano.
  const prima: Record<string, string> = {};
  $effect(() => {
    for (const r of tutte) {
      if (!r.chiave || !r.dipende_da || !r.predefiniti) continue;
      const ora = scelte[r.dipende_da] ?? '';
      if (r.chiave in prima && prima[r.chiave] !== ora && r.predefiniti[ora]) scelte[r.chiave] = r.predefiniti[ora];
      prima[r.chiave] = ora;
    }
  });

  // Famiglia e variante: la scelta vera è la variante; la famiglia si ricava da lei.
  function famigliaDi(r: Riga): string {
    const v = scelte[r.chiave ?? ''];
    return r.famiglie?.find(([, , vs]) => vs.some(([x]) => x === v))?.[0] ?? r.famiglie?.[0]?.[0] ?? '';
  }
  function variantiDi(r: Riga): [string, string][] {
    const f = famigliaDi(r);
    return r.famiglie?.find(([k]) => k === f)?.[2] ?? [];
  }
  function cambiaFamiglia(r: Riga, f: string) {
    const vs = r.famiglie?.find(([k]) => k === f)?.[2] ?? [];
    if (r.chiave && vs.length) scelte[r.chiave] = vs[0][0];
  }

  // Stili: quando cambia il carattere, uno stile che la famiglia non ha diventa il più vicino al normale.
  function stiliDi(r: Riga): string[] {
    return caratteri[scelte[r.di ?? ''] ?? ''] ?? [];
  }
  $effect(() => {
    for (const r of tutte) {
      if (r.tipo !== 'peso' || !r.chiave) continue;
      const stili = stiliDi(r);
      const ora = scelte[r.chiave];
      if (!stili.length || ora === 'auto' || stili.includes(ora)) continue;
      scelte[r.chiave] = r.auto ? 'auto' : (stili.find((s) => /^(regular|book|roman|normal)$/i.test(s)) ?? stili[0]);
    }
  });

  // Il campione del carattere: lo stile scritto a parole diventa peso e corsivo.
  function cssStile(stile: string): string {
    const s = stile.toLowerCase().replace(/\s|-/g, '');
    const pesi: [string, number][] = [
      ['extralight', 200], ['ultralight', 200], ['thin', 100], ['hairline', 100], ['light', 300],
      ['semibold', 600], ['demibold', 600], ['demi', 600], ['extrabold', 800], ['ultrabold', 800],
      ['bold', 700], ['medium', 500], ['heavy', 850], ['black', 900],
    ];
    const peso = pesi.find(([k]) => s.includes(k))?.[1] ?? 400;
    return `font-weight:${peso};font-style:${/italic|oblique/.test(s) ? 'italic' : 'normal'}`;
  }
  function campione(r: Riga): string {
    const fam = scelte[r.chiave ?? ''] ?? '';
    const peso = tutte.find((x) => x.tipo === 'peso' && x.di === r.chiave);
    const stile = peso?.chiave ? (scelte[peso.chiave] ?? '') : '';
    return `font-family:"${fam.replace(/"/g, '')}";${stile && stile !== 'auto' ? cssStile(stile) : ''}`;
  }
  const installato = (fam: string) => fam in caratteri;

  // Le voci dei menu più lunghe del pannello si vedrebbero tagliate («…il resto come revi»): quando la voce
  // scelta non ci sta, il suo testo intero compare in grigio sotto il menu, come un aiuto. Si misura davvero
  // (carattere e larghezza del menu), così vale per ogni strumento e per ogni lingua senza toccare gli script.
  let tagliate = $state<Record<string, string>>({});
  const righello = typeof document !== 'undefined' ? document.createElement('canvas').getContext('2d') : null;
  function voceIntera(menu: HTMLSelectElement, arg: [string, unknown]) {
    let chiave = arg[0];
    const misura = () => {
      const testo = menu.selectedOptions[0]?.text ?? '';
      let taglia = false;
      if (righello && menu.clientWidth > 0) {
        const st = getComputedStyle(menu);
        righello.font = `${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
        // il posto per il testo: la larghezza meno i margini interni e la freccia del menu
        const posto = menu.clientWidth - Number.parseFloat(st.paddingLeft) - Number.parseFloat(st.paddingRight) - 22;
        taglia = righello.measureText(testo).width > posto;
      }
      const v = taglia ? testo : '';
      if ((tagliate[chiave] ?? '') !== v) tagliate[chiave] = v;
    };
    const dopo = () => requestAnimationFrame(misura);
    const osserva = new ResizeObserver(dopo);
    osserva.observe(menu);
    menu.addEventListener('change', dopo);
    dopo();
    return {
      update(nuovo: [string, unknown]) {
        if (nuovo[0] !== chiave) delete tagliate[chiave];
        chiave = nuovo[0];
        dopo();
      },
      destroy() {
        osserva.disconnect();
        menu.removeEventListener('change', dopo);
        delete tagliate[chiave];
      },
    };
  }

  // Una riga «file» (o il file di un posto immagine): dalla libreria o dal Mac.
  async function scegliAltroFile(chiave: string, estensioni: string[] | undefined, nome: string) {
    const f = await scegliFile({
      multiple: false,
      filters: estensioni?.length ? [{ name: nome, extensions: estensioni }] : undefined,
    });
    if (typeof f === 'string') scelte[chiave] = f;
  }
  function delTipo(estensioni: string[] | undefined) {
    const est = estensioni ?? [];
    return libreria.filter(
      (v) => v.percorso !== escludi && (!est.length || est.includes(v.nome.split('.').pop()?.toLowerCase() ?? '')),
    );
  }
  async function cambiaFile(chiave: string, estensioni: string[] | undefined, nome: string, menu: HTMLSelectElement) {
    if (menu.value === '__altro') {
      await scegliAltroFile(chiave, estensioni, nome);
      menu.value = scelte[chiave] ?? ''; // se si annulla, il menu torna com'era
    } else scelte[chiave] = menu.value;
  }
  const nomeFile = (p: string) => p.split('/').pop() ?? p;
  // Il pulsante resta spento finché manca un file obbligatorio.
  const completo = $derived(
    tutte.every((r) => !(r.tipo === 'file' && r.obbligatorio && r.chiave && visibile(r)) || !!scelte[r.chiave]),
  );

  function visibile(r: Riga): boolean {
    // i posti per le immagini compaiono uno alla volta: il secondo quando il primo è pieno
    if (r.slot && (r.slot_n ?? 1) > 1 && !scelte[`extra${(r.slot_n ?? 1) - 1}`]) return false;
    const m = r.mostra_se;
    if (!m) return true;
    const v = String(scelte[m.chiave] ?? '');
    if (m.valori) return m.valori.includes(v);
    if (m.non) return !m.non.includes(v);
    return true;
  }
  const schedaPiena = (s: Scheda) => s.righe.some((r) => r.chiave && visibile(r));

  function spuntata(chiave: string, voce: string): boolean {
    return String(scelte[chiave] ?? '').split(',').filter(Boolean).includes(voce);
  }
  function alterna(chiave: string, voce: string) {
    const ora = String(scelte[chiave] ?? '').split(',').filter(Boolean);
    scelte[chiave] = (ora.includes(voce) ? ora.filter((x) => x !== voce) : [...ora, voce]).join(',');
  }
  const hexValido = (h: string | undefined) => /^#?[0-9a-f]{6}$/i.test((h ?? '').trim());
  const conCancelletto = (h: string) => (h.trim().startsWith('#') ? h.trim() : '#' + h.trim());
</script>

{#snippet sceltaFile(chiave: string, estensioni: string[] | undefined, obbligatorio: boolean, nome: string)}
  <select id={'o-' + chiave} value={scelte[chiave] ?? ''} onchange={(e) => cambiaFile(chiave, estensioni, nome, e.currentTarget)}>
    <option value="">{obbligatorio ? t.opz_scegli : t.opz_nessuno}</option>
    {#each delTipo(estensioni) as v (v.percorso)}<option value={v.percorso}>{v.nome}</option>{/each}
    {#if scelte[chiave] && !delTipo(estensioni).some((v) => v.percorso === scelte[chiave])}
      <option value={scelte[chiave]}>{nomeFile(scelte[chiave] ?? '')}</option>
    {/if}
    <option value="__altro">{t.opz_altro_file}</option>
  </select>
{/snippet}

{#snippet etichettaDi(r: Riga, perCampo: boolean, testo: string | undefined)}
  <span class="testa">
    {#if perCampo}<label class="etichetta" for={'o-' + r.chiave}>{testo}</label>{:else}<span class="etichetta">{testo}</span>{/if}
    {#if r.aiuto && !r.chiave_colore_di && !r.aiuto_visibile}<Aiuto testo={r.aiuto} etichetta={`${t.aiuto}: ${testo ?? ''}`} />{/if}
  </span>
{/snippet}

<div class="opzioni">

  {#if spec.schede}
    <div class="schede" role="tablist">
      {#each spec.schede as s, i (s.titolo)}
        {#if schedaPiena(s)}
          <button role="tab" aria-selected={i === scheda} class:attiva={i === scheda} onclick={() => (scheda = i)}>{s.titolo}</button>
        {/if}
      {/each}
    </div>
  {/if}

  {#each righe as r, i (i)}
    {#if visibile(r)}
      {#if r.tipo === 'sezione'}
        <h4 class="sezione">{r.etichetta}</h4>
      {:else if r.tipo === 'info'}
        <p class="aiuto">{r.etichetta}</p>
      {:else if r.chiave}
        <div class="riga">
          {#if r.tipo === 'spunte'}
            {@render etichettaDi(r, false, r.etichetta)}
            {#each r.voci ?? [] as [valore, nome] (valore)}
              <label class="spunta">
                <input type="checkbox" checked={spuntata(r.chiave, valore)} onchange={() => alterna(r.chiave!, valore)} />
                {nome}
              </label>
            {/each}
          {:else if r.tipo === 'file'}
            {@render etichettaDi(r, false, r.etichetta)}
            {@render sceltaFile(r.chiave, r.estensioni, !!r.obbligatorio, r.etichetta ?? t.opz_file)}
          {:else if r.tipo === 'immagine'}
            {#if r.slot && r.chiave_file}
              {@render etichettaDi(r, false, r.etichetta)}
              {@render sceltaFile(r.chiave_file, IMMAGINI, false, t.opz_immagini)}
              {#if scelte[r.chiave_file]}
                <select aria-label={t.opz_uso_di.replace('{nome}', r.etichetta ?? '')} bind:value={scelte[r.chiave]} use:voceIntera={[r.chiave ?? '', scelte[r.chiave ?? '']]}>
                  {#each r.voci ?? [] as [valore, nome] (valore)}<option value={valore}>{nome}</option>{/each}
                </select>
                {#if tagliate[r.chiave ?? '']}<span class="aiuto">{tagliate[r.chiave ?? '']}</span>{/if}
              {/if}
            {:else}
              {@render etichettaDi(r, true, r.etichetta ?? nomeFile(r.percorso ?? ''))}
              <select id={'o-' + r.chiave} bind:value={scelte[r.chiave]} use:voceIntera={[r.chiave ?? '', scelte[r.chiave ?? '']]}>
                {#each r.voci ?? [] as [valore, nome] (valore)}<option value={valore}>{nome}</option>{/each}
              </select>
              {#if tagliate[r.chiave ?? '']}<span class="aiuto">{tagliate[r.chiave ?? '']}</span>{/if}
            {/if}
          {:else if r.tipo === 'colore'}
            {@render etichettaDi(r, false, r.etichetta)}
            <div class="tinte" role="radiogroup" aria-label={r.etichetta}>
              {#each (r.voci ?? []).filter(([v]) => r.colori?.[v]) as [valore, nome] (valore)}
                <button
                  class="tinta"
                  role="radio"
                  aria-checked={scelte[r.chiave] === valore}
                  class:scelta={scelte[r.chiave] === valore}
                  style:background={r.colori?.[valore]}
                  title={nome}
                  aria-label={nome}
                  onclick={() => sceltaTinta(r, valore)}
                ></button>
              {/each}
              {#if r.chiave_hex}
                <button
                  class="tinta personale"
                  class:scelta={scelte[r.chiave] === 'hex'}
                  class:vuota={scelte[r.chiave] !== 'hex'}
                  style:background={scelte[r.chiave] === 'hex' ? coloreAttuale(r) : undefined}
                  title={t.opz_scegli_colore_aiuto}
                  aria-label={t.opz_scegli_colore}
                  aria-expanded={selettoreDi === r.chiave}
                  onclick={() => apriSelettore(r)}
                >{scelte[r.chiave] === 'hex' ? '' : '+'}</button>
              {/if}
            </div>
            <div class="gettoni">
              {#each (r.voci ?? []).filter(([v]) => !r.colori?.[v] && !(r.chiave_hex && v === 'hex')) as [valore, nome] (valore)}
                <button class="gettone" class:scelta={scelte[r.chiave] === valore} onclick={() => sceltaTinta(r, valore)}>
                  {nome.replace(/\s*\(.*\)$/, '')}
                </button>
              {/each}
            </div>
            {#if selettoreDi === r.chiave && r.chiave_hex}
              {#key r.chiave}
                <SelettoreColore
                  {t}
                  valore={coloreAttuale(r)}
                  cmyk={scelte[r.chiave] === 'hex' ? (scelte['cmyk_' + r.chiave_hex] ?? '') : ''}
                  profilo={scelte.profilo_cmyk || 'patinata'}
                  massimo={r.copertura?.[scelte[r.chiave_stampa ?? 'stampa'] ?? ''] ?? 300}
                  onscelta={(h, c) => {
                    sceltaDalSelettore(r, h, c);
                    if (r.nome_rapporto) colore?.anteprima(r.nome_rapporto, h);
                  }}
                  onanteprima={r.nome_rapporto && colore ? (h) => colore.anteprima(r.nome_rapporto!, h) : undefined}
                  oncontagocce={colore?.contagocce}
                  onprofilo={(p) => (scelte.profilo_cmyk = p)}
                />
              {/key}
            {:else if r.colori?.[scelte[r.chiave]]}
              <span class="aiuto">{(r.voci ?? []).find(([v]) => v === scelte[r.chiave!])?.[1]} · {r.colori[scelte[r.chiave]]}</span>
            {:else if scelte[r.chiave] === 'hex' && r.chiave_hex}
              <span class="aiuto">{t.opz_personalizzato} · {coloreAttuale(r)}{scelte['cmyk_' + r.chiave_hex] ? ' · CMYK ' + scelte['cmyk_' + r.chiave_hex].replaceAll(',', '/') : ''}</span>
            {/if}
          {:else if r.tipo === 'font'}
            {@render etichettaDi(r, true, r.etichetta)}
            <select id={'o-' + r.chiave} bind:value={scelte[r.chiave]}>
              {#if scelte[r.chiave] && !installato(scelte[r.chiave])}
                <option value={scelte[r.chiave]}>{t.opz_non_installato.replace('{nome}', scelte[r.chiave])}</option>
              {/if}
              {#each r.consigliati ?? [] as [gruppo, famiglie] (gruppo)}
                {@const presenti = famiglie.filter(installato)}
                {#if presenti.length}
                  <optgroup label={gruppo}>
                    {#each presenti as f (f)}<option value={f}>{f}</option>{/each}
                  </optgroup>
                {/if}
              {/each}
              <optgroup label={t.opz_tutti_caratteri}>
                {#each Object.keys(caratteri) as f (f)}<option value={f}>{f}</option>{/each}
              </optgroup>
            </select>
            <p class="campione" style={campione(r)}>{scelte.titolo?.trim() || t.opz_campione}</p>
            {#if scelte[r.chiave] && !installato(scelte[r.chiave])}
              <span class="aiuto">{t.opz_carattere_manca}</span>
            {/if}
          {:else if r.tipo === 'peso'}
            {@render etichettaDi(r, true, r.etichetta)}
            <select id={'o-' + r.chiave} bind:value={scelte[r.chiave]}>
              {#if r.auto}<option value="auto">{r.auto}</option>{/if}
              {#each stiliDi(r) as s (s)}<option value={s}>{s}</option>{/each}
              {#if !stiliDi(r).length && scelte[r.chiave] !== 'auto'}<option value={scelte[r.chiave]}>{scelte[r.chiave]}</option>{/if}
            </select>
          {:else if r.tipo === 'testo_lungo'}
            {@render etichettaDi(r, true, r.etichetta)}
            <textarea id={'o-' + r.chiave} rows={Math.max(2, r.altezza ?? 3)} placeholder={r.suggerimento ?? ''} bind:value={scelte[r.chiave]}></textarea>
          {:else}
            {@render etichettaDi(r, true, r.etichetta)}
            {#if r.tipo === 'popup' && r.famiglie}
              <select id={'o-' + r.chiave} aria-label={r.etichetta_famiglia ?? t.opz_famiglia} value={famigliaDi(r)}
                onchange={(e) => cambiaFamiglia(r, e.currentTarget.value)}>
                {#each r.famiglie as [k, nome] (k)}<option value={k}>{nome}</option>{/each}
              </select>
              {#if variantiDi(r).length > 1}
                <select aria-label={r.etichetta_variante ?? t.opz_variante} bind:value={scelte[r.chiave]} use:voceIntera={[r.chiave ?? '', scelte[r.chiave ?? '']]}>
                  {#each variantiDi(r) as [valore, nome] (valore)}<option value={valore}>{nome}</option>{/each}
                </select>
                {#if tagliate[r.chiave ?? '']}<span class="aiuto">{tagliate[r.chiave ?? '']}</span>{/if}
              {:else if variantiDi(r)[0]}
                <span class="aiuto">{variantiDi(r)[0][1]}</span>
              {/if}
            {:else if r.tipo === 'popup'}
              <select id={'o-' + r.chiave} bind:value={scelte[r.chiave]} use:voceIntera={[r.chiave ?? '', scelte[r.chiave ?? '']]}>
                {#each r.voci ?? [] as [valore, nome] (valore)}
                  <option value={valore}>{nome}</option>
                {/each}
              </select>
              {#if tagliate[r.chiave ?? '']}<span class="aiuto">{tagliate[r.chiave ?? '']}</span>{/if}
            {:else}
              <div class="con-tinta">
                <input id={'o-' + r.chiave} type="text" placeholder={r.suggerimento ?? ''} bind:value={scelte[r.chiave]} />
                {#if r.chiave_colore_di && hexValido(scelte[r.chiave])}
                  <span class="tinta piccola" style:background={conCancelletto(scelte[r.chiave])}></span>
                {/if}
              </div>
            {/if}
          {/if}
          {#if r.aiuto && !r.chiave_colore_di && r.aiuto_visibile}<span class="aiuto">{r.aiuto}</span>{/if}
        </div>
      {/if}
    {/if}
  {/each}

  {#if avanzamento}{@render avanzamento()}{:else if spec.bottone}
  <button class="avvia" title={`${spec.bottone} ${tasti}`.trim()} disabled={!pulsanteAttivo || !completo} onclick={() => onavvia?.()}>{spec.bottone}</button>
  {/if}
</div>

<style>
  .opzioni {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .schede {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    margin-bottom: 2px;
  }
  .schede button {
    font: inherit;
    font-size: 12px;
    padding: 3px 9px;
    border-radius: 999px;
    border: 1px solid var(--bordo);
    background: transparent;
    color: var(--testo-2);
    cursor: pointer;
  }
  .schede button:hover {
    color: var(--testo);
  }
  .schede button.attiva {
    background: var(--rilievo);
    border-color: var(--testo-3);
    color: var(--testo);
  }
  .sezione {
    margin: 8px 0 0;
    padding-top: 10px;
    border-top: 1px solid var(--bordo);
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--testo-2);
  }
  .riga {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .etichetta {
    font-size: 12px;
    color: var(--testo-2);
  }
  .testa {
    display: flex;
    align-items: center;
  }
  .aiuto {
    font-size: 12px;
    color: var(--testo-3);
    line-height: 1.4;
  }
  select,
  textarea,
  input[type='text'] {
    width: 100%;
    font: inherit;
    font-size: 13px;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 6px 8px;
  }
  textarea,
  input[type='text'] {
    -webkit-user-select: text;
    user-select: text;
    cursor: text;
  }
  textarea {
    resize: vertical;
    line-height: 1.45;
  }
  select:focus,
  textarea:focus,
  input[type='text']:focus {
    outline: 1px solid var(--accento);
    border-color: var(--accento);
  }
  .spunta {
    display: flex;
    gap: 6px;
    align-items: center;
    font-size: 13px;
  }
  .tinte {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(22px, 1fr));
    gap: 6px;
  }
  .tinta {
    width: 22px;
    height: 22px;
    padding: 0;
    border-radius: 50%;
    border: 1px solid rgba(255, 255, 255, 0.14);
    cursor: pointer;
  }
  .tinta.personale {
    display: grid;
    place-items: center;
    font-size: 15px;
    line-height: 1;
    color: var(--testo);
  }
  .tinta.personale.vuota {
    background: conic-gradient(#f55, #fd5, #5d6, #5cf, #75f, #f5c, #f55);
    color: #fff;
    text-shadow: 0 0 2px rgb(0 0 0 / 0.8);
  }
  .tinta.scelta {
    outline: 2px solid var(--testo);
    outline-offset: 2px;
  }
  .tinta.piccola {
    flex: none;
    width: 18px;
    height: 18px;
    cursor: default;
  }
  .gettoni {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }
  .gettone {
    font: inherit;
    font-size: 12px;
    padding: 3px 8px;
    border-radius: var(--raggio);
    border: 1px solid var(--bordo);
    background: transparent;
    color: var(--testo-2);
    cursor: pointer;
  }
  .gettone.scelta {
    border-color: var(--testo-2);
    color: var(--testo);
    background: var(--rilievo);
  }
  .con-tinta {
    display: flex;
    gap: 8px;
    align-items: center;
  }
  .campione {
    font-size: 22px;
    line-height: 1.2;
    color: var(--testo);
    padding: 4px 2px 2px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-kerning: normal;
    font-feature-settings: 'kern', 'liga';
  }
  .avvia {
    margin-top: 8px;
    font: inherit;
    font-size: 13px;
    font-weight: 600;
    padding: 8px 12px;
    border: 0;
    border-radius: var(--raggio);
    background: var(--accento);
    color: #fff;
    cursor: pointer;
  }
  .avvia:disabled {
    background: var(--rilievo);
    color: var(--testo-3);
    cursor: default;
  }
</style>
