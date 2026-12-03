// Le scorciatoie da tastiera (docs/11_PIANO_INTERFACCIA.md §5). Una tabella sola: i menu del Mac le ricevono
// da qui (le costruisce il nucleo), l'interfaccia gestisce quelle che nei menu non possono stare.
// Formato di una combinazione: «CmdOrCtrl+Alt+Shift+P» (quello dei menu di Tauri); '' = nessuna.

export type Comando = {
  id: string;
  /** gruppo nelle Impostazioni: i titoli dei menu */
  gruppo: 'file' | 'strumenti' | 'vista';
  predefinita: string;
  /** false: non può stare in un menu (rovinerebbe la scrittura nei campi), la gestisce l'interfaccia */
  menu: boolean;
};

const c = (gruppo: Comando['gruppo'], id: string, predefinita: string, menu = true): Comando => ({ id, gruppo, predefinita, menu });

export const COMANDI: Comando[] = [
  c('file', 'nuovo', 'CmdOrCtrl+N'),
  c('file', 'apri', 'CmdOrCtrl+O'),
  c('file', 'chiudi_progetto', 'CmdOrCtrl+W'),
  c('file', 'salva', 'CmdOrCtrl+S'),
  c('file', 'salva_con_nome', 'CmdOrCtrl+Shift+S'),
  c('file', 'aggiungi_file', 'CmdOrCtrl+Shift+O'),
  c('file', 'aggiungi_cartella', 'CmdOrCtrl+Alt+Shift+O'),
  c('file', 'raccogli', 'CmdOrCtrl+Alt+Shift+P'),
  c('file', 'scheda', 'CmdOrCtrl+I'),
  c('file', 'mostra_finder', 'CmdOrCtrl+R'),
  c('file', 'rimuovi', 'CmdOrCtrl+Backspace', false),
  c('file', 'impostazioni', 'CmdOrCtrl+,'),
  c('strumenti', 'cerca_strumento', 'CmdOrCtrl+K'),
  c('strumenti', 'avvia', 'CmdOrCtrl+Enter'),
  c('vista', 'anteprima_grande', 'Space', false),
  c('vista', 'zoom_piu', 'CmdOrCtrl+='),
  c('vista', 'zoom_meno', 'CmdOrCtrl+-'),
  c('vista', 'zoom_zero', 'CmdOrCtrl+0'),
];

/** Quelle che il Mac usa per sé o per la scrittura: non si possono assegnare. */
const DI_SISTEMA = [
  'CmdOrCtrl+Q', 'CmdOrCtrl+H', 'CmdOrCtrl+Alt+H', 'CmdOrCtrl+M', 'CmdOrCtrl+C', 'CmdOrCtrl+V', 'CmdOrCtrl+X',
  'CmdOrCtrl+A', 'CmdOrCtrl+Z', 'CmdOrCtrl+Shift+Z', 'CmdOrCtrl+Space', 'CmdOrCtrl+Tab', 'CmdOrCtrl+Ctrl+F',
  'CmdOrCtrl+Ctrl+Q', 'CmdOrCtrl+Shift+3', 'CmdOrCtrl+Shift+4', 'CmdOrCtrl+Shift+5', 'Escape', 'Tab', 'Enter',
];
export const diSistema = (combo: string) => DI_SISTEMA.includes(combo);

/** La combinazione in uso: quella scelta dall'utente, altrimenti la predefinita. */
export function effettiva(id: string, personali: Record<string, string>): string {
  return id in personali ? String(personali[id]) : (COMANDI.find((x) => x.id === id)?.predefinita ?? '');
}

/** Dal tasto premuto alla combinazione; null se si sta premendo solo un modificatore. */
export function daTasto(e: KeyboardEvent): string | null {
  const code = e.code;
  let tasto = '';
  if (/^Key[A-Z]$/.test(code)) tasto = code.slice(3);
  else if (/^Digit\d$/.test(code)) tasto = code.slice(5);
  else if (/^F\d{1,2}$/.test(code)) tasto = code;
  else tasto = ({ Enter: 'Enter', NumpadEnter: 'Enter', Backspace: 'Backspace', Space: 'Space', Equal: '=', Minus: '-', Comma: ',', Period: '.', Slash: '/', Escape: 'Escape', Tab: 'Tab' } as Record<string, string>)[code] ?? '';
  if (!tasto) return null;
  const mod = [e.metaKey && 'CmdOrCtrl', e.ctrlKey && 'Ctrl', e.altKey && 'Alt', e.shiftKey && 'Shift'].filter(Boolean);
  return [...mod, tasto].join('+');
}

/** Come si legge sul Mac: «⌥⇧⌘P». */
export function simboli(combo: string, spazio = 'Spazio'): string {
  if (!combo) return '';
  const parti = combo.split('+');
  const tasto = parti.pop() ?? '';
  const mod = ([['Ctrl', '⌃'], ['Alt', '⌥'], ['Shift', '⇧'], ['CmdOrCtrl', '⌘']] as const).filter(([m]) => parti.includes(m)).map(([, s]) => s);
  const nome = ({ Enter: '↩', Backspace: '⌫', Space: spazio, '=': '+', '-': '−' } as Record<string, string>)[tasto] ?? tasto;
  return mod.join('') + nome;
}
