//! Le anteprime al centro (anche dal vivo) e le tabelle del colore.

use crate::*;

#[derive(serde::Serialize, serde::Deserialize, Debug, Clone)]
pub(crate) struct Anteprima {
    pub(crate) nome: String,
    /// l'immagine come «data:image/jpeg;base64,…», pronta per l'interfaccia
    pub(crate) img: String,
}

/// Le anteprime da mostrare al centro: un\u{2019}immagine, la prima pagina di un PDF o le immagini di una cartella.
/// Per tutto il resto (un .docx, un .epub…) l\u{2019}elenco è vuoto: l\u{2019}anteprima è solo un aiuto, mai un errore.
#[tauri::command]
pub(crate) async fn anteprime(app: tauri::AppHandle, percorso: String, lato: u32) -> Vec<Anteprima> {
    anteprime_di(&Motore::dell_app(&app), &percorso, lato)
}

/// Le tabelle di conversione del colore di un profilo di stampa, per il selettore colore (sRGB ↔ CMYK).
/// Si calcolano una volta: poi l\u{2019}interfaccia le interpola mentre si trascinano gli slider.
#[tauri::command]
pub(crate) async fn tabelle_colore(app: tauri::AppHandle, profilo: String) -> Result<serde_json::Value, String> {
    tabelle_colore_di(&Motore::dell_app(&app), &profilo)
}

pub(crate) fn tabelle_colore_di(motore: &Motore, profilo: &str) -> Result<serde_json::Value, String> {
    if !["patinata", "usomano"].contains(&profilo) {
        return Err("Profilo colore sconosciuto.".into());
    }
    let uscita = motore
        .comando("colore_lut.py")?
        .arg(profilo)
        .output()
        .map_err(|_| "I colori di stampa non si possono preparare. Riprova.".to_string())?;
    if !uscita.status.success() {
        return Err("Il profilo colore non si legge: l\u{2019}app sembra incompleta. Scaricala di nuovo.".into());
    }
    serde_json::from_slice(&uscita.stdout).map_err(|_| "Il profilo colore non si legge. Riprova.".to_string())
}

/// Le ultime anteprime fatte: tornando su un file non si ricalcolano. Un file cambiato (data o peso) si rifà.
pub(crate) const ANTEPRIME_RICORDATE: usize = 24;
pub(crate) type ChiaveAnteprima = (String, u32, std::time::SystemTime, u64);

pub(crate) fn anteprime_di(motore: &Motore, percorso: &str, lato: u32) -> Vec<Anteprima> {
    static RICORDATE: Mutex<Vec<(ChiaveAnteprima, Vec<Anteprima>)>> = Mutex::new(Vec::new());
    // solo i file: una cartella non cambia data quando un file dentro viene riscritto
    let chiave = std::fs::metadata(percorso)
        .ok()
        .filter(|m| m.is_file())
        .and_then(|m| Some((percorso.to_string(), lato, m.modified().ok()?, m.len())));
    let prendi = || RICORDATE.lock().unwrap_or_else(|e| e.into_inner());
    if let Some(k) = &chiave {
        if let Some((_, v)) = prendi().iter().find(|(c, _)| c == k) {
            return v.clone();
        }
    }
    let nuove = anteprime_nuove(motore, percorso, lato);
    if let (Some(k), false) = (chiave, nuove.is_empty()) {
        let mut r = prendi();
        r.retain(|(c, _)| (&c.0, c.1) != (&k.0, k.1));
        if r.len() >= ANTEPRIME_RICORDATE {
            r.remove(0);
        }
        r.push((k, nuove.clone()));
    }
    nuove
}

pub(crate) fn anteprime_nuove(motore: &Motore, percorso: &str, lato: u32) -> Vec<Anteprima> {
    let Ok(mut c) = motore.comando("anteprima.py") else { return vec![] };
    let Ok(uscita) = c.arg(percorso).arg(lato.clamp(100, 2000).to_string()).output() else { return vec![] };
    if !uscita.status.success() {
        return vec![];
    }
    serde_json::from_slice(&uscita.stdout).unwrap_or_default()
}

// ---- Modifica copertina: le scelte salvate accanto alla copertina

#[derive(serde::Serialize, Debug)]
pub(crate) struct DalVivo {
    /// la copertina com\u{2019}è venuta, come immagine pronta per l\u{2019}interfaccia
    pub(crate) img: String,
    /// le misure e i controlli (dorso, colori, immagini piccole…)
    pub(crate) rapporto: String,
}

/// L\u{2019}anteprima dal vivo di Crea copertina: rifà la copertina con le scelte del momento in una cartella
/// provvisoria (mai accanto ai file dell\u{2019}utente) e restituisce la prima pagina dell\u{2019}anteprima.
#[tauri::command]
pub(crate) async fn anteprima_copertina(
    app: tauri::AppHandle,
    file: Option<String>,
    scelte: HashMap<String, String>,
) -> Result<DalVivo, String> {
    let dir = std::env::temp_dir().join("pecia-dal-vivo");
    dal_vivo(&Motore::dell_app(&app), file.as_deref().unwrap_or(""), &scelte, &dir)
}

pub(crate) fn dal_vivo(motore: &Motore, file: &str, scelte: &HashMap<String, String>, dir: &Path) -> Result<DalVivo, String> {
    let mut scelte = scelte.clone();
    scelte.insert("_vivo".into(), "1".into());
    let r = esegui_in(motore, "copertina", file, &scelte, dir, Some(dir), None, &|_| {}, &Fermabile::default())?;
    // l\u{2019}immagine la fa già Crea copertina (un processo solo); se manca, come prima
    let pronta = std::fs::read_dir(dir).ok().and_then(|d| {
        d.flatten().map(|e| e.path()).find(|p| p.to_string_lossy().ends_with("_anteprima_vivo.txt"))
    });
    let img = pronta
        .and_then(|p| std::fs::read_to_string(p).ok())
        .filter(|t| t.starts_with("data:image/"))
        .unwrap_or_else(|| anteprime_di(motore, &r.anteprima, 1400).into_iter().next().map(|a| a.img).unwrap_or_default());
    if img.is_empty() {
        return Err("La copertina è pronta, ma l\u{2019}anteprima non si può mostrare.".into());
    }
    Ok(DalVivo { img, rapporto: r.rapporto })
}

// ---- il motore sempre acceso (anteprima dal vivo)
