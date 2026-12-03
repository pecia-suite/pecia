//! I file della libreria: cartelle, ruoli, importare una cartella.

use crate::*;

/// Il nome di una cartella della libreria ripulito: parti separate da «/», senza spazi in più né parti vuote.
pub(crate) fn nome_cartella(c: &str) -> String {
    c.split('/').map(str::trim).filter(|x| !x.is_empty()).collect::<Vec<_>>().join("/")
}

/// Le cartelle della libreria e la cartella di ogni file, ripulite: ogni cartella usata c'è con tutte quelle
/// che la contengono, in ordine alfabetico; i file che non sono in libreria si dimenticano.
pub(crate) fn pulisci_cartelle(st: &serde_json::Value, libreria: &[String]) -> (Vec<String>, serde_json::Map<String, serde_json::Value>) {
    let mut di = serde_json::Map::new();
    for p in libreria {
        let c = nome_cartella(st["cartella_di"][p].as_str().unwrap_or_default());
        if !c.is_empty() {
            di.insert(p.clone(), serde_json::json!(c));
        }
    }
    let mut cartelle: Vec<String> = Vec::new();
    let dichiarate = st["cartelle"].as_array().into_iter().flatten().filter_map(|v| v.as_str()).map(nome_cartella);
    let usate = di.values().filter_map(|v| v.as_str()).map(str::to_string);
    for c in dichiarate.chain(usate).filter(|c| !c.is_empty()) {
        // anche le cartelle che la contengono: «A/B» porta con sé «A»
        let parti: Vec<&str> = c.split('/').collect();
        for i in 1..=parti.len() {
            let x = parti[..i].join("/");
            if !cartelle.contains(&x) {
                cartelle.push(x);
            }
        }
    }
    cartelle.sort_by_key(|c| c.to_lowercase());
    (cartelle, di)
}

// ---- le fonti hanno un ruolo (struttura del progetto, passo 2): manoscritto, interno impaginato, copertina,
// immagini, materiali, altri file. Pecia lo propone quando un file entra; se non è sicuro lo segna «da confermare»
// e l'interfaccia lo chiede con un menu, mai con un errore.

pub(crate) const RUOLI: &[&str] = &["manoscritto", "interno", "copertina", "immagini", "materiali", "altri"];

/// Il ruolo di ogni file della libreria (solo ruoli noti) e i file con il ruolo ancora da confermare.
/// Un file senza ruolo resta senza: l'interfaccia lo fa riconoscere.
pub(crate) fn pulisci_ruoli(st: &serde_json::Value, libreria: &[String]) -> (serde_json::Map<String, serde_json::Value>, Vec<String>) {
    let mut di = serde_json::Map::new();
    for p in libreria {
        if let Some(r) = st["ruolo_di"][p].as_str().filter(|r| RUOLI.contains(r)) {
            di.insert(p.clone(), serde_json::json!(r));
        }
    }
    let da_confermare = st["da_confermare"]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(|v| v.as_str())
        .filter(|p| di.contains_key(*p))
        .map(str::to_string)
        .fold(Vec::new(), |mut v, p| {
            if !v.contains(&p) {
                v.push(p);
            }
            v
        });
    (di, da_confermare)
}

#[derive(serde::Serialize, Debug, PartialEq)]
pub(crate) struct Riconosciuto {
    pub(crate) percorso: String,
    pub(crate) ruolo: String,
    /// Pecia non è sicura: chiede di confermare
    pub(crate) incerto: bool,
    /// le pagine, per i PDF (0 = non è un PDF o non si legge)
    pub(crate) pagine: u32,
}

/// Il ruolo che si capisce dal file senza aprirlo (tutti tranne i PDF): (ruolo, incerto).
pub(crate) fn ruolo_senza_aprire(p: &Path) -> (&'static str, bool) {
    let est = p.extension().map(|e| e.to_string_lossy().to_lowercase()).unwrap_or_default();
    let nome = p.file_stem().map(|n| n.to_string_lossy().to_lowercase()).unwrap_or_default();
    let tipo_pecia = |f: &Path| -> String {
        std::fs::read(f)
            .ok()
            .and_then(|b| serde_json::from_slice::<serde_json::Value>(&b).ok())
            .and_then(|v| v["tipo"].as_str().map(str::to_string))
            .unwrap_or_default()
    };
    match est.as_str() {
        "docx" | "doc" | "odt" | "rtf" | "txt" | "md" => ("manoscritto", false),
        "jpg" | "jpeg" | "png" | "tif" | "tiff" | "psd" => ("immagini", false),
        // un IDML è una copertina se accanto ha le scelte di una copertina di Pecia o se si chiama così
        "idml" => {
            if tipo_pecia(&p.with_extension("pecia")) == "copertina" || ["copertin", "cover"].iter().any(|x| nome.contains(x)) {
                ("copertina", false)
            } else {
                ("interno", false)
            }
        }
        "pecia" if tipo_pecia(p) == "copertina" => ("copertina", false),
        _ => ("altri", false),
    }
}

/// Il ruolo di un PDF dalle pagine e dalla forma della prima: molte pagine = interno; una o due pagine larghe =
/// copertina aperta; una pagina verticale = probabilmente il fronte della copertina (da confermare).
pub(crate) fn ruolo_di_pdf(info: &serde_json::Value) -> (&'static str, bool, u32) {
    let pagine = info["pagine"].as_u64().unwrap_or(0) as u32;
    let l = info["larghezza_mm"].as_f64().unwrap_or(0.0);
    let a = info["altezza_mm"].as_f64().unwrap_or(0.0);
    match pagine {
        0 => ("altri", true, 0),
        1 | 2 if l > a => ("copertina", false, pagine),
        1 => ("copertina", true, pagine),
        2 | 3 => ("interno", true, pagine),
        _ => ("interno", false, pagine),
    }
}

pub(crate) fn riconosci_di(motore: &Motore, percorsi: &[String]) -> Vec<Riconosciuto> {
    let pdf: Vec<&String> = percorsi.iter().filter(|p| p.to_lowercase().ends_with(".pdf")).collect();
    let mut info: Vec<serde_json::Value> = Vec::new();
    if !pdf.is_empty() {
        if let Ok(mut c) = motore.comando("info_pdf.py") {
            if let Ok(u) = c.args(pdf.iter().map(|p| p.as_str())).output() {
                if u.status.success() {
                    info = serde_json::from_slice(&u.stdout).unwrap_or_default();
                }
            }
        }
    }
    percorsi
        .iter()
        .map(|p| {
            let (ruolo, incerto, pagine) = match pdf.iter().position(|x| *x == p) {
                Some(i) => ruolo_di_pdf(info.get(i).unwrap_or(&serde_json::Value::Null)),
                None => {
                    let (r, i) = ruolo_senza_aprire(Path::new(p));
                    (r, i, 0)
                }
            };
            Riconosciuto { percorso: p.clone(), ruolo: ruolo.into(), incerto, pagine }
        })
        .collect()
}

#[tauri::command]
pub(crate) async fn riconosci_file(app: tauri::AppHandle, percorsi: Vec<String>) -> Vec<Riconosciuto> {
    let motore = Motore::dell_app(&app);
    tauri::async_runtime::spawn_blocking(move || riconosci_di(&motore, &percorsi)).await.unwrap_or_default()
}

/// I tipi di file che la libreria accetta (gli stessi della pagina).
pub(crate) const TIPI_LIBRERIA: &[&str] = &["docx", "doc", "odt", "rtf", "pdf", "png", "jpg", "jpeg", "tif", "tiff", "txt", "idml", "pecia"];
pub(crate) const MASSIMO_CARTELLA: usize = 500;

#[derive(serde::Serialize, Debug, PartialEq)]
pub(crate) struct ContenutoCartella {
    /// i file ammessi, anche nelle sottocartelle, in ordine alfabetico
    pub(crate) file: Vec<String>,
    /// true se la cartella ne aveva più del massimo e ne sono stati presi solo i primi
    pub(crate) troncata: bool,
}

/// Una cartella di uscita di Pecia («libro – Pulisci», «… – Social»), o le versioni precedenti: non si importano.
pub(crate) fn cartella_da_saltare(nome: &str) -> bool {
    nome.starts_with('.') || nome == "Versioni precedenti" || nome.contains(" \u{2013} ")
}

pub(crate) fn elenca_cartella_da(radice: &Path) -> Result<ContenutoCartella, String> {
    if !radice.is_dir() {
        return Err("La cartella non si trova: è stata spostata o cancellata?".into());
    }
    let mut file: Vec<String> = Vec::new();
    let mut da_vedere = vec![radice.to_path_buf()];
    let mut troncata = false;
    while let Some(c) = da_vedere.pop() {
        let Ok(d) = std::fs::read_dir(&c) else { continue };
        for e in d.flatten() {
            let p = e.path();
            let nome = e.file_name().to_string_lossy().into_owned();
            // si guarda il tipo senza seguire i collegamenti: niente giri infiniti
            let Ok(t) = e.file_type() else { continue };
            if t.is_dir() {
                if !cartella_da_saltare(&nome) {
                    da_vedere.push(p);
                }
            } else if t.is_file()
                && !nome.starts_with('.')
                && p.extension().is_some_and(|x| TIPI_LIBRERIA.contains(&x.to_string_lossy().to_lowercase().as_str()))
            {
                file.push(p.to_string_lossy().into_owned());
            }
        }
    }
    file.sort_by_key(|f| f.to_lowercase());
    if file.len() > MASSIMO_CARTELLA {
        file.truncate(MASSIMO_CARTELLA);
        troncata = true;
    }
    Ok(ContenutoCartella { file, troncata })
}

/// I file di una cartella da mettere nella libreria; `None` se il percorso non è una cartella.
#[tauri::command]
pub(crate) fn elenca_cartella(percorso: String) -> Option<ContenutoCartella> {
    let p = Path::new(&percorso);
    if p.is_dir() { elenca_cartella_da(p).ok() } else { None }
}

// ---- Apri recenti: gli ultimi dieci progetti, il più recente in alto
