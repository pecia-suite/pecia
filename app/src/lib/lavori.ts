// Un lavoro in corso: quale strumento, su quale file, a che punto è lo script.
import type { Passo } from './Avanzamento.svelte';

export type Lavoro = { strumento: string; nome: string; inviato: string; inizio: number; passo?: Passo; finito?: boolean };
