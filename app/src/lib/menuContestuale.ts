// Il menu del clic destro: un menu vero del Mac (come nel Finder), con le stesse azioni dei pulsanti della riga.
// Dove non c'è un menu nostro, il clic destro non apre niente (il menu del motore web avrebbe «Ricarica»,
// che toglierebbe il lavoro non salvato); nei campi di testo resta quello del Mac (Taglia, Copia, Incolla).
import { Menu, type MenuOptions } from '@tauri-apps/api/menu';

export type VoceMenu =
  | { testo: string; azione: () => void; attiva?: boolean; tasti?: string }
  | { testo: string; voci: VoceMenu[] }
  | '-';

type Voci = NonNullable<MenuOptions['items']>;

function converti(voci: VoceMenu[]): Voci {
  return voci.map((v) => {
    if (v === '-') return { item: 'Separator' as const };
    if ('voci' in v) return { text: v.testo, items: converti(v.voci) };
    return { text: v.testo, enabled: v.attiva ?? true, accelerator: v.tasti || undefined, action: () => v.azione() };
  }) as Voci;
}

export async function apriMenu(e: MouseEvent, voci: VoceMenu[]) {
  e.preventDefault();
  e.stopPropagation();
  try {
    const m = await Menu.new({ items: converti(voci) });
    await m.popup();
  } catch {
    // senza menu nativo (non dovrebbe succedere) restano i pulsanti della riga
  }
}

/** Per la finestra: il clic destro fuori dai campi di testo e dai menu nostri non apre il menu del motore web. */
export function senzaMenuWeb(e: MouseEvent) {
  const n = e.target as HTMLElement | null;
  if (n?.closest?.('input, textarea, [contenteditable="true"]')) return;
  e.preventDefault();
}
