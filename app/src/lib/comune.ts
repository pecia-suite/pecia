// Tipi e piccole funzioni senza stato, usati da più moduli (progetto, strumenti, operazioni).

export type Precedente = { cartella: string; uscita: string };
export type Esito =
  | {
      stato: 'ok';
      uscita: string;
      cartella: string;
      rapporto: string;
      anteprima: string;
      strumento: string;
      nome: string;
      /** quando è partito il lavoro (ms) e con quali scelte: servono a capire se è «da rifare» */
      quando?: number;
      scelte?: Record<string, string>;
      /** l'occhio chiuso: «Aggiorna tutto» la salta */
      spenta?: boolean;
    }
  // mentre si rifà, o se non riesce, si ricorda dov'era il risultato di prima (va in «Versioni precedenti»)
  | { stato: 'lavoro'; precedente?: Precedente; spenta?: boolean }
  | { stato: 'errore'; messaggio: string; precedente?: Precedente; spenta?: boolean };

/** quello che si salva nel progetto e nella sessione */
export type StatoLavoro = {
  libreria: string[];
  cartelle: string[];
  cartella_di: Record<string, string>;
  ruolo_di?: Record<string, string>;
  da_confermare?: string[];
  scelto: string;
  aperto: string;
  scelte: { strumento: string; file: string; scelte: Record<string, string> }[];
  esiti: {
    file: string;
    strumento: string;
    nome: string;
    uscita: string;
    cartella: string;
    rapporto: string;
    anteprima: string;
    quando?: number;
    scelte?: Record<string, string>;
    spenta?: boolean;
  }[];
  scheda?: Record<string, string>;
};
export const VUOTO: StatoLavoro = { libreria: [], cartelle: [], cartella_di: {}, ruolo_di: {}, da_confermare: [], scelto: '', aperto: '', scelte: [], esiti: [], scheda: {} };

// senza un file scelto (strumenti come Gabarit) il risultato si tiene sotto la chiave vuota
export const SENZA = '';
export const chiaveEsito = (file: string, strumento: string) => file + '\n' + strumento;

/** solo i campi scritti, senza spazi ai lati (come li salva il nucleo) */
export const pulita = (s: Record<string, unknown>) =>
  Object.fromEntries(
    Object.entries(s)
      .map(([k, v]) => [k, String(v ?? '').trim()] as const)
      .filter(([, v]) => v),
  );

export const firmaScelte = (sc?: Record<string, string>) =>
  sc ? JSON.stringify(Object.keys(sc).sort().map((k) => [k, String(sc[k] ?? '')])) : '';

// il file scelto e lo strumento aperto non contano come modifiche, come la selezione in Photoshop
// (in ordine fisso: il nucleo restituisce le chiavi delle scelte in ordine alfabetico)
export const firmaDi = (st: StatoLavoro) =>
  JSON.stringify([
    st.libreria,
    st.cartelle,
    st.libreria.map((p) => st.cartella_di[p] ?? ''),
    st.libreria.map((p) => (st.ruolo_di?.[p] ?? '') + (st.da_confermare?.includes(p) ? '?' : '')),
    st.scelte.map((x) => [x.strumento, x.file, Object.keys(x.scelte).sort().map((k) => [k, x.scelte[k]])]),
    st.esiti.map((e) => [e.file, e.strumento, e.nome, e.uscita, e.cartella, e.rapporto, e.anteprima, e.quando ?? 0, firmaScelte(e.scelte), !!e.spenta]),
    Object.entries(st.scheda ?? {}).sort(),
  ]);

export function cartellaDi(p: string) {
  return p.slice(0, p.lastIndexOf('/'));
}
