<script lang="ts" module>
  // Le icone dell'interfaccia: solo quelle usate, copiate da Lucide (lucide.dev, licenza ISC, v1.86.0).
  // Per cambiare set basta cambiare questo file: i nomi a sinistra restano, i disegni a destra cambiano.
  // Per aggiungerne una: copia il contenuto del file app/node_modules/lucide-static/icons/<nome>.svg.
  const ICONE = {
    // lucide: folder-plus
    'cartella-nuova': '<path d="M12 10v6" /> <path d="M9 13h6" /> <path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z" />',
    // lucide: x
    'rimuovi': '<path d="M18 6 6 18" /> <path d="m6 6 12 12" />',
    // lucide: pin
    'puntina': '<path d="M12 17v5" /> <path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z" />',
    // lucide: ellipsis
    'azioni': '<circle cx="12" cy="12" r="1" /> <circle cx="19" cy="12" r="1" /> <circle cx="5" cy="12" r="1" />',
    // lucide: file-plus
    'aggiungi-file': '<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z" /> <path d="M14 2v5a1 1 0 0 0 1 1h5" /> <path d="M9 15h6" /> <path d="M12 18v-6" />',
    // lucide: folder-input
    'aggiungi-cartella': '<path d="M2 13h8" /> <path d="M2 9V5a2 2 0 012-2h3.9a2 2 0 011.69.9l.81 1.2a2 2 0 001.67.9H20a2 2 0 012 2v10a2 2 0 01-2 2H4a2 2 0 01-2-2v-1" /> <path d="m7 16 3-3-3-3" />',
    // lucide: chevron-left
    'indietro': '<path d="m15 18-6-6 6-6" />',
    // lucide: rotate-ccw
    'riprova': '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" /> <path d="M3 3v5h5" />',
    // lucide: folder-open
    'finder': '<path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2" />',
    // lucide: settings
    'impostazioni': '<path d="M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915" /> <circle cx="12" cy="12" r="3" />',
  } as const;
  export type NomeIcona = keyof typeof ICONE;
</script>

<script lang="ts">
  // <Icona nome="…" />: SVG quadrato, tratto 1,5 px, colore del testo intorno. Decorativa: il nome lo porta il pulsante.
  let { nome, size = 16 }: { nome: NomeIcona; size?: number } = $props();
</script>

<svg
  class="icona"
  width={size}
  height={size}
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width={(1.5 * 24) / size}
  stroke-linecap="round"
  stroke-linejoin="round"
  aria-hidden="true"
  focusable="false"
>{@html ICONE[nome]}</svg>

<style>
  .icona {
    flex: none;
    display: block;
  }
</style>
