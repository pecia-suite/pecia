// Testi dell'interfaccia in italiano e inglese.
// Ogni chiave deve esistere in tutte e due le lingue: TypeScript segnala quelle mancanti.

const it = {
  app_slogan: "A book maker's best friend.",

  libreria_titolo: 'Libreria',
  libreria_vuota_titolo: 'Nessun file',
  libreria_vuota_aiuto: 'Trascina qui un manoscritto, un PDF impaginato o una copertina.',
  libreria_formati: 'DOCX, DOC, ODT, RTF, PDF, immagini',

  anteprima_vuota_titolo: 'Nessun file selezionato',
  anteprima_vuota_aiuto: 'Scegli un file nella libreria: qui vedrai il file e i risultati degli strumenti.',

  strumenti_titolo: 'Strumenti',
  strumenti_aiuto: 'Scegli un file per vedere le opzioni dello strumento.',
  modulo_testo: 'Testo',
  modulo_stampa: 'Stampa',
  modulo_copertina: 'Copertina',
  modulo_immagini: 'Immagini',
  modulo_mockup: 'Mockup',

  s_pulisci: 'Pulisci',
  s_pulisci_aiuto: 'Testo pulito, con gli stili e un rapporto',
  s_conta: 'Conta parole',
  s_conta_aiuto: 'Parole, battute e pagine per il preventivo',
  s_confronta: 'Confronta documenti',
  s_confronta_aiuto: 'Differenze tra due versioni',
  s_correzioni: 'Elenco correzioni',
  s_correzioni_aiuto: 'Dalla bozza annotata alla lista da spuntare',
  s_indice: 'Indice dei nomi',
  s_indice_aiuto: 'Persone e luoghi con le pagine',

  aggiungi_file: 'Aggiungi file…',
  rimuovi: 'Togli dalla libreria',
  rilascia_qui: 'Rilascia i file per aggiungerli',
  formato_non_ammesso: 'Questo tipo di file non si può aprire in Pecia (ancora).',
  in_corso: 'In lavorazione…',
  in_corso_aiuto: 'Può volerci un po\u2019 con i manoscritti lunghi. Il file originale non viene toccato.',
  fatto: 'Fatto',
  mostra_nel_finder: 'Mostra nel Finder',
  rapporto: 'Rapporto',
  nessun_rapporto: 'Lo strumento non ha scritto un rapporto: i risultati sono nella cartella.',
  errore_titolo: 'Non è andata a buon fine',
  scegli_un_file: 'Scegli un file nella libreria per attivare il pulsante.',
  presto: 'Arriva presto',
  indietro: '‹ Strumenti',
  carico_opzioni: 'Carico le opzioni…',
  riprova: 'Riprova',
  scegli_file_per_avviare: 'Per avviare lo strumento scegli prima un file nella libreria.',
  stato_versione: 'Versione di sviluppo',
};

type Testi = typeof it;

const en: Testi = {
  app_slogan: "A book maker's best friend.",

  libreria_titolo: 'Library',
  libreria_vuota_titolo: 'No files',
  libreria_vuota_aiuto: 'Drop a manuscript, a typeset PDF or a cover here.',
  libreria_formati: 'DOCX, DOC, ODT, RTF, PDF, images',

  anteprima_vuota_titolo: 'No file selected',
  anteprima_vuota_aiuto: 'Pick a file in the library: the file and the tool results will show up here.',

  strumenti_titolo: 'Tools',
  strumenti_aiuto: 'Pick a file to see the tool options.',
  modulo_testo: 'Text',
  modulo_stampa: 'Print',
  modulo_copertina: 'Cover',
  modulo_immagini: 'Images',
  modulo_mockup: 'Mockups',

  s_pulisci: 'Clean up',
  s_pulisci_aiuto: 'Clean text with styles, plus a report',
  s_conta: 'Word count',
  s_conta_aiuto: 'Words, characters and pages for a quote',
  s_confronta: 'Compare documents',
  s_confronta_aiuto: 'Differences between two versions',
  s_correzioni: 'Corrections list',
  s_correzioni_aiuto: 'From an annotated proof to a checklist',
  s_indice: 'Index of names',
  s_indice_aiuto: 'People and places with page numbers',

  aggiungi_file: 'Add files…',
  rimuovi: 'Remove from library',
  rilascia_qui: 'Drop files to add them',
  formato_non_ammesso: 'This kind of file can\u2019t be opened in Pecia (yet).',
  in_corso: 'Working…',
  in_corso_aiuto: 'Long manuscripts can take a while. Your original file is never touched.',
  fatto: 'Done',
  mostra_nel_finder: 'Show in Finder',
  rapporto: 'Report',
  nessun_rapporto: 'The tool did not write a report: the results are in the folder.',
  errore_titolo: 'It did not work',
  scegli_un_file: 'Pick a file in the library to enable the button.',
  presto: 'Coming soon',
  indietro: '‹ Tools',
  carico_opzioni: 'Loading options…',
  riprova: 'Try again',
  scegli_file_per_avviare: 'To run the tool, pick a file in the library first.',
  stato_versione: 'Development version',
};

export type Lingua = 'it' | 'en';

/** Lingua del sistema: italiano se il Mac è in italiano, altrimenti inglese. */
export function linguaDiSistema(): Lingua {
  const l = String(navigator.language ?? '').toLowerCase();
  return l.startsWith('it') ? 'it' : 'en';
}

export function testi(lingua: Lingua): Testi {
  return lingua === 'it' ? it : en;
}
