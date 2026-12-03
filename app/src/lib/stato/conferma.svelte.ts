// Le domande di conferma («Rimuovere…?», «Disinstallare…?»): una finestrella di Pecia invece di quella del Mac,
// perché quella del Mac riconosce Esc solo se il pulsante si chiama «Cancel» nella lingua del sistema, e Pecia
// può essere in un'altra lingua. Qui Esc risponde sempre «no» e Invio il pulsante principale.
type Richiesta = { titolo: string; testo: string; si: string; no: string; risolvi: (si: boolean) => void };

class Conferma {
  richiesta = $state<Richiesta | null>(null);

  chiedi = (domanda: Omit<Richiesta, 'risolvi'>) =>
    new Promise<boolean>((risolvi) => {
      this.richiesta?.risolvi(false);
      this.richiesta = { ...domanda, risolvi };
    });
  rispondi = (si: boolean) => {
    const r = this.richiesta;
    this.richiesta = null;
    r?.risolvi(si);
  };
}

export const conferma = new Conferma();
