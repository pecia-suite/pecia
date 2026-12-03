<!-- La finestra di Pecia: barra in alto, libreria a sinistra, anteprima al centro, strumenti a destra,
     e sopra le finestrelle. Lo stato è nei moduli di $lib (progetto, strumenti, operazioni…): qui si compone
     e si collegano gli eventi della finestra. -->
<script lang="ts">
  import { onMount } from 'svelte';
  import { getCurrentWebview } from '@tauri-apps/api/webview';
  import { getCurrentWindow } from '@tauri-apps/api/window';
  import { listen } from '@tauri-apps/api/event';
  import { linguaDiSistema } from '$lib/testi';
  import Barra from '$lib/Barra.svelte';
  import PrimoAvvio from '$lib/PrimoAvvio.svelte';
  import Domanda from '$lib/Domanda.svelte';
  import Conferma from '$lib/Conferma.svelte';
  import { conferma } from '$lib/stato/conferma.svelte';
  import Impostazioni from '$lib/Impostazioni.svelte';
  import Cerca from '$lib/Cerca.svelte';
  import PannelloLibreria from '$lib/PannelloLibreria.svelte';
  import Anteprima from '$lib/Anteprima.svelte';
  import PannelloStrumenti from '$lib/PannelloStrumenti.svelte';
  import { componenti } from '$lib/componenti.svelte';
  import { impostazioni } from '$lib/stato/impostazioni.svelte';
  import { strumenti } from '$lib/stato/strumenti.svelte';
  import { progetto } from '$lib/stato/progetto.svelte';
  import { operazioni } from '$lib/stato/operazioni.svelte';
  import { anteprima } from '$lib/stato/anteprima.svelte';
  import { menu } from '$lib/stato/menu.svelte';
  import { comandi } from '$lib/stato/comandi.svelte';
  import { senzaMenuWeb } from '$lib/menuContestuale';

  const t = $derived(impostazioni.t);
  const sopra = $derived(!!(conferma.richiesta || impostazioni.primoAvvio || progetto.domanda || impostazioni.aperte || comandi.cercaAperta || anteprima.grande));

  // l'ordine conta: prima la scheda e le scelte, poi ciò che le salva, per ultime le anteprime
  strumenti.effetti();
  progetto.effetti();
  menu.effetti();
  anteprima.effettoZoom();
  strumenti.effettoRiapri();
  anteprima.effetti();

  onMount(() => {
    impostazioni.carica();
    componenti.avvia();
    progetto.leggiFissati().then(progetto.leggiSessione);
    let annulla: (() => void) | undefined;
    const via: (() => void)[] = [operazioni.ascolta(), operazioni.seguiFinestra()];
    listen<string>('menu', (e) => comandi.daMenu(e.payload)).then((f) => via.push(f));
    // chiudere la finestra o uscire: prima si chiede se salvare
    getCurrentWindow()
      .onCloseRequested(async (e) => {
        // un lavoro in corso: si chiede prima se fermarlo
        if (!(await operazioni.primaDiChiudere()) || !(await progetto.primaDiChiudere())) e.preventDefault();
      })
      .then((f) => via.push(f));
    getCurrentWebview()
      .onDragDropEvent((e) => {
        const ev = e.payload;
        if (ev.type === 'enter' || ev.type === 'over') progetto.trascino = true;
        else if (ev.type === 'leave') progetto.trascino = false;
        else if (ev.type === 'drop') {
          progetto.trascino = false;
          progetto.aggiungi(ev.paths);
        }
      })
      .then((f) => (annulla = f));
    return () => {
      annulla?.();
      via.forEach((f) => f());
    };
  });
</script>

<div class="finestra">
  <!-- con una finestrella aperta, quello che sta dietro non si raggiunge con Tab né con VoiceOver -->
  <div class="dietro" inert={sopra}>
  <Barra
    {t}
    nomeProgetto={progetto.nome}
    modificato={progetto.modificato}
    autoSalvato={progetto.autoSalvato}
    lavori={operazioni.lavori}
    percentoDi={operazioni.percentoDi}
    ontorna={operazioni.tornaAl}
    oncomponenti={impostazioni.apriComponenti}
    onimpostazioni={() => (impostazioni.aperte = true)}
    titoloImpostazioni={impostazioni.conTasti(t.impostazioni, 'impostazioni')}
  />
  <PannelloLibreria />
  <Anteprima />
  <PannelloStrumenti />
  </div>

  {#if impostazioni.primoAvvio}
    <PrimoAvvio {t} profili={impostazioni.profili} lingua={impostazioni.imp.lingua || linguaDiSistema()} errore={impostazioni.avviso} onsalva={impostazioni.salva} />
  {/if}

  <Conferma />

  {#if progetto.domanda}
    <Domanda {t} nomeProgetto={progetto.nome} onrispondi={progetto.rispondi} />
  {/if}

  {#if impostazioni.aperte}
    <Impostazioni
      {t}
      imp={impostazioni.imp}
      profili={impostazioni.profili}
      bind:scheda={impostazioni.scheda}
      strumenti={strumenti.elenco}
      errore={impostazioni.avviso}
      onsalva={impostazioni.salva}
      oncambiacartella={impostazioni.cambiaCartella}
      onmostracartella={impostazioni.mostraCartella}
      oncattura={(attiva) => (menu.cattura = attiva)}
      onchiudi={() => (impostazioni.aperte = false)}
    />
  {/if}

  {#if comandi.cercaAperta}
    <Cerca {t} strumenti={strumenti.elenco} onscelto={comandi.apriPerNome} onchiudi={() => (comandi.cercaAperta = false)} />
  {/if}
  {#if anteprima.grande}
    <div class="velo grande" role="presentation" onclick={() => (anteprima.grande = '')}>
      <img src={anteprima.grande} alt={t.menu.anteprima_grande} />
    </div>
  {/if}

</div>

<svelte:window onkeydown={comandi.premuto} oncontextmenu={senzaMenuWeb} />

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
  .dietro {
    display: contents;
  }
  .velo.grande {
    z-index: 30;
    padding: var(--s5);
    cursor: zoom-out;
  }
  .velo.grande img {
    max-width: 100%;
    max-height: 100%;
    background: #fff;
    box-shadow: 0 16px 48px rgb(0 0 0 / 0.5);
  }
</style>
