// Un lavoro in corso: quale strumento, su quale file, a che punto è lo script.
import type { Passo } from './Avanzamento.svelte';

// id: il nome con cui il nucleo lo conosce (serve a «Ferma»); fermato: interrotto con «Ferma», i file sono com'erano
export type Lavoro = { id: string; strumento: string; nome: string; inviato: string; inizio: number; passo?: Passo; finito?: boolean; fermato?: boolean };
