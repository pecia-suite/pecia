//! Impostazioni dell’utente, file sempre disponibili, cartella personale.

use crate::*;

/// Salvate in `~/Library/Application Support/Pecia/impostazioni.json`: fuori dall'app,
/// così gli aggiornamenti non le toccano. Valori vuoti = non ancora scelti.
#[derive(serde::Serialize, serde::Deserialize, Debug, Clone, Default, PartialEq)]
pub(crate) struct Impostazioni {
    /// «it» o «en»; vuoto = segue il Mac
    #[serde(default)]
    pub(crate) lingua: String,
    /// «autore», «editore», «grafico», «tutto»; vuoto = primo avvio
    #[serde(default)]
    pub(crate) profilo: String,
    /// cartella personale; vuoto = quella di partenza
    #[serde(default)]
    pub(crate) cartella: String,
    /// ogni quanti minuti si salva da sé un progetto già salvato: «0» = mai; vuoto = ogni 2 minuti
    #[serde(default)]
    pub(crate) autosalvataggio: String,
    /// i file «sempre disponibili» in tutti i progetti (percorsi completi): non fanno parte di nessun progetto
    #[serde(default)]
    pub(crate) fissati: Vec<String>,
    /// le scorciatoie cambiate: comando → combinazione («CmdOrCtrl+R»; vuota = nessuna). Quelle non scritte
    /// sono le predefinite dell\u{2019}interfaccia
    #[serde(default)]
    pub(crate) scorciatoie: std::collections::BTreeMap<String, String>,
}

pub(crate) fn cartella_base(app: &tauri::AppHandle) -> PathBuf {
    app.path().data_dir().unwrap_or_else(|_| std::env::temp_dir()).join("Pecia")
}

pub(crate) fn leggi_file_impostazioni(file: &Path) -> Impostazioni {
    // un file mancante o rovinato non deve mai bloccare l'app: si riparte da zero
    std::fs::read(file).ok().and_then(|b| serde_json::from_slice(&b).ok()).unwrap_or_default()
}

pub(crate) fn scrivi_file_impostazioni(file: &Path, i: &Impostazioni) -> Result<(), String> {
    let errore = || "Le impostazioni non si possono salvare. Controlla che il disco non sia pieno o protetto.".to_string();
    if let Some(dir) = file.parent() {
        std::fs::create_dir_all(dir).map_err(|_| errore())?;
    }
    let testo = serde_json::to_string_pretty(i).map_err(|_| errore())?;
    std::fs::write(file, testo).map_err(|_| errore())
}

pub(crate) fn ammesso(valore: &str, validi: &[&str]) -> bool {
    valore.is_empty() || validi.contains(&valore)
}

/// Prepara la cartella personale con dentro `dizionari/parole.txt`, senza mai sovrascrivere nulla.
pub(crate) fn prepara_cartella(cartella: &Path) -> Result<PathBuf, String> {
    let dizionari = cartella.join("dizionari");
    std::fs::create_dir_all(&dizionari)
        .map_err(|_| "Questa cartella non si può usare. Scegline un\u{2019}altra.".to_string())?;
    let parole = dizionari.join("parole.txt");
    if !parole.exists() {
        let _ = std::fs::write(
            &parole,
            "# Le tue parole: nomi, termini, dialetto che Pecia non deve segnalare come refusi.\n# Una per riga. Le righe che iniziano con # sono note.\n",
        );
    }
    Ok(dizionari)
}

pub(crate) fn cartella_scelta(app: &tauri::AppHandle, i: &Impostazioni) -> PathBuf {
    if i.cartella.is_empty() { cartella_base(app) } else { PathBuf::from(&i.cartella) }
}

pub(crate) fn cartella_parole(app: &tauri::AppHandle) -> Option<PathBuf> {
    let i = leggi_file_impostazioni(&cartella_base(app).join("impostazioni.json"));
    prepara_cartella(&cartella_scelta(app, &i)).ok()
}

#[derive(serde::Serialize)]
pub(crate) struct ImpostazioniInviate {
    #[serde(flatten)]
    pub(crate) impostazioni: Impostazioni,
    /// la cartella personale in uso (anche se non scelta a mano)
    pub(crate) cartella_in_uso: String,
}

#[tauri::command]
pub(crate) fn leggi_impostazioni(app: tauri::AppHandle) -> ImpostazioniInviate {
    let i = leggi_file_impostazioni(&cartella_base(&app).join("impostazioni.json"));
    let in_uso = cartella_scelta(&app, &i).to_string_lossy().into_owned();
    ImpostazioniInviate { impostazioni: i, cartella_in_uso: in_uso }
}

#[tauri::command]
pub(crate) fn salva_impostazioni(app: tauri::AppHandle, nuove: Impostazioni) -> Result<(), String> {
    if !ammesso(&nuove.lingua, &["it", "en"])
        || !ammesso(&nuove.profilo, &["autore", "editore", "grafico", "tutto"])
        || !ammesso(&nuove.autosalvataggio, &["0", "1", "2", "5", "10"])
        || nuove.scorciatoie.iter().any(|(k, v)| k.len() > 60 || v.len() > 40)
    {
        return Err("Impostazione non riconosciuta.".into());
    }
    if !nuove.cartella.is_empty() {
        prepara_cartella(Path::new(&nuove.cartella))?;
    }
    let file = cartella_base(&app).join("impostazioni.json");
    // i fissati hanno i loro comandi: le altre impostazioni non li toccano mai
    let mut nuove = nuove;
    nuove.fissati = leggi_file_impostazioni(&file).fissati;
    scrivi_file_impostazioni(&file, &nuove)
}

// ---- file «sempre disponibili»: nelle impostazioni, non nel progetto

#[derive(serde::Serialize, Debug, PartialEq)]
pub(crate) struct Fissati {
    /// quelli che ci sono ancora
    pub(crate) fissati: Vec<String>,
    /// quelli spariti (spostati o cancellati), tolti dalle impostazioni
    pub(crate) mancanti: Vec<String>,
}

pub(crate) fn leggi_fissati_da(file: &Path) -> Fissati {
    let mut i = leggi_file_impostazioni(file);
    let (fissati, mancanti): (Vec<String>, Vec<String>) = i.fissati.iter().cloned().partition(|p| Path::new(p).is_file());
    if !mancanti.is_empty() {
        i.fissati = fissati.clone();
        let _ = scrivi_file_impostazioni(file, &i);
    }
    Fissati { fissati, mancanti }
}

pub(crate) fn salva_fissati_in(file: &Path, fissati: &[String]) -> Result<(), String> {
    let mut i = leggi_file_impostazioni(file);
    i.fissati = Vec::new();
    for p in fissati {
        if Path::new(p).is_absolute() && !i.fissati.contains(p) {
            i.fissati.push(p.clone());
        }
    }
    scrivi_file_impostazioni(file, &i)
}

#[tauri::command]
pub(crate) fn leggi_fissati(app: tauri::AppHandle) -> Fissati {
    leggi_fissati_da(&cartella_base(&app).join("impostazioni.json"))
}

#[tauri::command]
pub(crate) fn salva_fissati(app: tauri::AppHandle, fissati: Vec<String>) -> Result<(), String> {
    salva_fissati_in(&cartella_base(&app).join("impostazioni.json"), &fissati)
}

/// Apre in Finder la cartella delle parole personali (creandola se serve).
#[tauri::command]
pub(crate) fn cartella_personale(app: tauri::AppHandle) -> Result<String, String> {
    let i = leggi_file_impostazioni(&cartella_base(&app).join("impostazioni.json"));
    let c = cartella_scelta(&app, &i);
    prepara_cartella(&c)?;
    Ok(c.to_string_lossy().into_owned())
}

// ---- componenti facoltativi (Blender, LanguageTool con Java): la logica è in componenti.rs
