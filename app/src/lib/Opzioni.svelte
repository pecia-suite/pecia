<script lang="ts">
  import { open as scegliFile } from '@tauri-apps/plugin-dialog';
  // Disegna le opzioni di uno strumento a partire dal JSON di `--spec`.
  // Righe note: sezione, popup, campo, spunte, info. Ogni riga può avere `aiuto` e `mostra_se`.
  export type Riga = {
    tipo?: string;
    etichetta?: string;
    chiave?: string;
    voci?: [string, string][];
    aiuto?: string;
    suggerimento?: string;
    predefinito?: string;
    estensioni?: string[];
    obbligatorio?: boolean;
    mostra_se?: { chiave: string; valori?: string[]; non?: string[] };
  };
  export type Spec = { titolo: string; bottone: string; testo?: string; righe: Riga[] };

  let { spec, scelte = $bindable({}), pulsanteAttivo = false, onavvia }: {
    spec: Spec;
    scelte: Record<string, string>;
    pulsanteAttivo?: boolean;
    onavvia?: () => void;
  } = $props();

  // Valori iniziali: il predefinito della riga, altrimenti la prima voce del popup.
  $effect(() => {
    for (const r of spec.righe) {
      if (!r.chiave || r.chiave in scelte) continue;
      if (r.tipo === 'popup') scelte[r.chiave] = String(r.predefinito ?? r.voci?.[0]?.[0] ?? '');
      else if (r.tipo === 'campo' || r.tipo === 'spunte') scelte[r.chiave] = String(r.predefinito ?? '');
    }
  });

  // Una riga «file»: l'utente sceglie un altro file dal Mac (il secondo documento, l'elenco delle voci…).
  async function scegliAltroFile(r: Riga) {
    const f = await scegliFile({
      multiple: false,
      filters: r.estensioni?.length ? [{ name: r.etichetta ?? 'File', extensions: r.estensioni }] : undefined,
    });
    if (typeof f === 'string' && r.chiave) scelte[r.chiave] = f;
  }
  const nomeFile = (p: string) => p.split('/').pop() ?? p;
  // Il pulsante resta spento finché manca un file obbligatorio.
  const completo = $derived(spec.righe.every((r) => !(r.tipo === 'file' && r.obbligatorio && r.chiave) || !!scelte[r.chiave]));

  function visibile(r: Riga): boolean {
    const m = r.mostra_se;
    if (!m) return true;
    const v = String(scelte[m.chiave] ?? '');
    if (m.valori) return m.valori.includes(v);
    if (m.non) return !m.non.includes(v);
    return true;
  }

  function spuntata(chiave: string, voce: string): boolean {
    return String(scelte[chiave] ?? '').split(',').filter(Boolean).includes(voce);
  }
  function alterna(chiave: string, voce: string) {
    const ora = String(scelte[chiave] ?? '').split(',').filter(Boolean);
    scelte[chiave] = (ora.includes(voce) ? ora.filter((x) => x !== voce) : [...ora, voce]).join(',');
  }
</script>

<div class="opzioni">
  {#if spec.testo}<p class="aiuto">{spec.testo}</p>{/if}

  {#each spec.righe as r, i (i)}
    {#if visibile(r)}
      {#if r.tipo === 'sezione'}
        <h4 class="sezione">{r.etichetta}</h4>
      {:else if r.tipo === 'info'}
        <p class="aiuto">{r.etichetta}</p>
      {:else if r.chiave}
        <div class="riga">
          {#if r.tipo === 'spunte'}
            <span class="etichetta">{r.etichetta}</span>
            {#each r.voci ?? [] as [valore, nome] (valore)}
              <label class="spunta">
                <input type="checkbox" checked={spuntata(r.chiave, valore)} onchange={() => alterna(r.chiave!, valore)} />
                {nome}
              </label>
            {/each}
          {:else if r.tipo === 'file'}
            <span class="etichetta">{r.etichetta}</span>
            <div class="scelta-file">
              <button type="button" class="altro" onclick={() => scegliAltroFile(r)}>{scelte[r.chiave] ? nomeFile(scelte[r.chiave]) : 'Scegli…'}</button>
              {#if scelte[r.chiave]}<button type="button" class="togli" aria-label="Togli" onclick={() => (scelte[r.chiave!] = '')}>×</button>{/if}
            </div>
          {:else}
            <label class="etichetta" for={'o-' + r.chiave}>{r.etichetta}</label>
            {#if r.tipo === 'popup'}
              <select id={'o-' + r.chiave} bind:value={scelte[r.chiave]}>
                {#each r.voci ?? [] as [valore, nome] (valore)}
                  <option value={valore}>{nome}</option>
                {/each}
              </select>
            {:else}
              <input id={'o-' + r.chiave} type="text" placeholder={r.suggerimento ?? ''} bind:value={scelte[r.chiave]} />
            {/if}
          {/if}
          {#if r.aiuto}<span class="aiuto">{r.aiuto}</span>{/if}
        </div>
      {/if}
    {/if}
  {/each}

  <button class="avvia" disabled={!pulsanteAttivo || !completo} onclick={() => onavvia?.()}>{spec.bottone}</button>
</div>

<style>
  .opzioni {
    display: flex;
    flex-direction: column;
    gap: 10px;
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
  .aiuto {
    font-size: 12px;
    color: var(--testo-3);
    line-height: 1.4;
  }
  select,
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
  select:focus,
  input[type='text']:focus {
    outline: 1px solid var(--accento);
    border-color: var(--accento);
  }
  .scelta-file {
    display: flex;
    gap: 6px;
  }
  .altro {
    flex: 1;
    min-width: 0;
    text-align: left;
    font: inherit;
    font-size: 13px;
    color: var(--testo);
    background: var(--rilievo);
    border: 1px solid var(--bordo);
    border-radius: var(--raggio);
    padding: 6px 8px;
    cursor: pointer;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .togli {
    font: inherit;
    color: var(--testo-3);
    background: none;
    border: 0;
    cursor: pointer;
  }
  .spunta {
    display: flex;
    gap: 6px;
    align-items: center;
    font-size: 13px;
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
