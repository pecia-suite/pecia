//! La sessione, il file di progetto «.pecia», «Raccogli i file» e i recenti.

use crate::*;

#[derive(serde::Serialize, Debug, PartialEq)]
pub(crate) struct Stato {
    /// lo stato con i file che ci sono ancora
    pub(crate) stato: serde_json::Value,
    /// i file della libreria che non si trovano più (tolti)
    pub(crate) mancanti: Vec<String>,
}

/// Toglie dallo stato i file della libreria spariti e i risultati il cui file d'uscita non c'è più.
pub(crate) fn pulisci_stato(mut st: serde_json::Value) -> Stato {
    if !st.is_object() {
        st = serde_json::json!({});
    }
    let mut libreria: Vec<String> = Vec::new();
    let mut mancanti = Vec::new();
    for p in st["libreria"].as_array().into_iter().flatten().filter_map(|v| v.as_str()) {
        if p.is_empty() || libreria.iter().any(|x| x == p) {
            continue;
        }
        if Path::new(p).exists() { libreria.push(p.to_string()) } else { mancanti.push(p.to_string()) }
    }
    let scelto = st["scelto"].as_str().unwrap_or_default().to_string();
    let scelto = if libreria.contains(&scelto) { scelto } else { libreria.first().cloned().unwrap_or_default() };
    let esiti: Vec<serde_json::Value> = st["esiti"]
        .as_array()
        .into_iter()
        .flatten()
        .filter(|e| e["uscita"].as_str().is_some_and(|u| !u.is_empty() && Path::new(u).exists()))
        .filter(|e| e["file"].as_str().is_some_and(|f| f.is_empty() || libreria.iter().any(|x| x == f)))
        .cloned()
        .collect();
    let scelte: Vec<serde_json::Value> = st["scelte"].as_array().into_iter().flatten().filter(|v| v["scelte"].is_object()).cloned().collect();
    let (cartelle, cartella_di) = pulisci_cartelle(&st, &libreria);
    let (ruolo_di, da_confermare) = pulisci_ruoli(&st, &libreria);
    st["ruolo_di"] = serde_json::Value::Object(ruolo_di);
    st["da_confermare"] = serde_json::json!(da_confermare);
    st["libreria"] = serde_json::json!(libreria);
    st["cartelle"] = serde_json::json!(cartelle);
    st["cartella_di"] = serde_json::Value::Object(cartella_di);
    st["scelto"] = serde_json::json!(scelto);
    st["esiti"] = serde_json::json!(esiti);
    st["scelte"] = serde_json::json!(scelte);
    st["scheda"] = pulisci_scheda(&st["scheda"]);
    if !st["aperto"].is_string() {
        st["aperto"] = serde_json::json!("");
    }
    Stato { stato: st, mancanti }
}

#[derive(serde::Serialize, Debug)]
pub(crate) struct Sessione {
    /// lo stato com'era, i file spariti già tolti
    pub(crate) stato: serde_json::Value,
    /// quanti file non si trovano più (spostati o cancellati) e sono stati tolti
    pub(crate) mancanti: usize,
    /// il progetto che era aperto, se c'è ancora; vuoto = senza titolo
    pub(crate) progetto: String,
}

pub(crate) fn leggi_file_sessione(file: &Path) -> Sessione {
    let v: serde_json::Value = std::fs::read(file).ok().and_then(|b| serde_json::from_slice(&b).ok()).unwrap_or_default();
    // prima della 0.3 il file era solo l'elenco della libreria; poi {progetto, percorsi}; ora {progetto, stato}
    let stato = if v.is_array() {
        serde_json::json!({ "libreria": v })
    } else if v["stato"].is_object() {
        v["stato"].clone()
    } else {
        serde_json::json!({ "libreria": v["percorsi"] })
    };
    let p = pulisci_stato(stato);
    let progetto = v["progetto"].as_str().filter(|p| Path::new(p).is_file()).unwrap_or_default().to_string();
    Sessione { stato: p.stato, mancanti: p.mancanti.len(), progetto }
}

#[tauri::command]
pub(crate) fn leggi_sessione(app: tauri::AppHandle) -> Sessione {
    leggi_file_sessione(&cartella_base(&app).join("libreria.json"))
}

#[tauri::command]
pub(crate) fn salva_sessione(app: tauri::AppHandle, stato: serde_json::Value, progetto: Option<String>) -> Result<(), String> {
    let dati = serde_json::json!({ "progetto": progetto.unwrap_or_default(), "stato": stato });
    scrivi_json(&cartella_base(&app).join("libreria.json"), &dati).map_err(|_| "Il lavoro non si può ricordare per il prossimo avvio. Salva il progetto.".to_string())
}

/// Scrive prima in un file accanto e poi lo mette al posto giusto: un file a metà non resta mai.
pub(crate) fn scrivi_json(file: &Path, dati: &serde_json::Value) -> std::io::Result<()> {
    if let Some(d) = file.parent() {
        std::fs::create_dir_all(d)?;
    }
    let testo = serde_json::to_string_pretty(dati).map_err(std::io::Error::other)?;
    let nome = file.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
    let provvisorio = file.with_file_name(format!(".{nome}.salvo"));
    std::fs::write(&provvisorio, testo)?;
    std::fs::rename(&provvisorio, file)
}

// ---- il file di progetto «….pecia» (tipo «progetto»): lo stato del lavoro.
// Ogni percorso dentro la cartella del progetto (anche in sottocartelle) è scritto «./relativo», così la cartella
// si può spostare o passare a qualcuno; gli altri restano completi.

pub(crate) const QUI: &str = "./";

pub(crate) fn relativi(v: &serde_json::Value, cartella: &Path) -> serde_json::Value {
    use serde_json::Value as V;
    match v {
        V::String(s) if s.starts_with('/') => match Path::new(s).strip_prefix(cartella) {
            Ok(r) if !r.as_os_str().is_empty() => V::String(format!("{QUI}{}", r.to_string_lossy())),
            _ => v.clone(),
        },
        V::Array(a) => V::Array(a.iter().map(|x| relativi(x, cartella)).collect()),
        V::Object(o) => V::Object(o.iter().map(|(k, x)| (k.clone(), relativi(x, cartella))).collect()),
        _ => v.clone(),
    }
}

pub(crate) fn completi(v: &serde_json::Value, cartella: &Path) -> serde_json::Value {
    use serde_json::Value as V;
    match v {
        V::String(s) if s.starts_with(QUI) => V::String(cartella.join(&s[QUI.len()..]).to_string_lossy().into_owned()),
        V::Array(a) => V::Array(a.iter().map(|x| completi(x, cartella)).collect()),
        V::Object(o) => V::Object(o.iter().map(|(k, x)| (k.clone(), completi(x, cartella))).collect()),
        _ => v.clone(),
    }
}

pub(crate) fn con_estensione_pecia(percorso: &str) -> PathBuf {
    let p = PathBuf::from(percorso);
    if p.extension().is_some_and(|e| e.eq_ignore_ascii_case("pecia")) { p } else { PathBuf::from(format!("{percorso}.pecia")) }
}

pub(crate) fn scrivi_progetto(file: &Path, stato: &serde_json::Value) -> Result<(), String> {
    let cartella = file.parent().unwrap_or(Path::new(""));
    // ogni voce della libreria con la sua cartella e il suo ruolo (se li ha); prima di rendere relativi i percorsi,
    // perché si cercano col percorso completo
    let tutti: Vec<String> = stato["libreria"].as_array().into_iter().flatten().filter_map(|v| v.as_str()).map(str::to_string).collect();
    let (ruoli, da_confermare) = pulisci_ruoli(stato, &tutti);
    let libreria: Vec<serde_json::Value> = stato["libreria"]
        .as_array()
        .into_iter()
        .flatten()
        .map(|p| {
            let s = p.as_str().unwrap_or_default();
            let c = nome_cartella(stato["cartella_di"][s].as_str().unwrap_or_default());
            let mut voce = serde_json::json!({ "percorso": relativi(p, cartella) });
            if !c.is_empty() {
                voce["cartella"] = serde_json::json!(c);
            }
            if let Some(r) = ruoli.get(s) {
                voce["ruolo"] = r.clone();
                if da_confermare.iter().any(|x| x == s) {
                    voce["da_confermare"] = serde_json::json!(true);
                }
            }
            voce
        })
        .collect();
    let (cartelle, _) = pulisci_cartelle(stato, &tutti);
    let st = relativi(stato, cartella);
    let dati = serde_json::json!({
        // versione 2: ogni voce della libreria ha il suo ruolo
        "pecia": 2,
        "tipo": "progetto",
        "versione_app": env!("CARGO_PKG_VERSION"),
        "libreria": libreria,
        "cartelle": cartelle,
        "scheda": pulisci_scheda(&stato["scheda"]),
        "scelto": st["scelto"],
        "aperto": st["aperto"],
        "scelte": st["scelte"],
        "esiti": st["esiti"],
    });
    scrivi_json(file, &dati).map_err(|_| {
        "Il progetto non si può salvare qui. Controlla che il disco non sia pieno o protetto, oppure scegli «Salva con nome…» e un\u{2019}altra cartella.".to_string()
    })
}

#[derive(serde::Serialize, Debug, PartialEq)]
pub(crate) struct Progetto {
    /// il file del progetto, percorso completo
    pub(crate) percorso: String,
    pub(crate) stato: serde_json::Value,
    /// i file del progetto che non si trovano più
    pub(crate) mancanti: Vec<String>,
}

pub(crate) fn leggi_progetto_da(file: &Path) -> Result<Progetto, String> {
    let dati: serde_json::Value = std::fs::read(file)
        .map_err(|_| "Il progetto non si trova: è stato spostato o cancellato?".to_string())
        .and_then(|b| serde_json::from_slice(&b).map_err(|_| "Questo file non è un progetto di Pecia, oppure è rovinato.".to_string()))?;
    match dati["tipo"].as_str() {
        Some("progetto") => {}
        Some("copertina") => {
            return Err("Questo file contiene le scelte di una copertina, non un progetto: mettilo nella libreria e usa Copertina › Modifica copertina.".into());
        }
        _ => return Err("Questo file non è un progetto di Pecia, oppure è rovinato.".into()),
    }
    // versione 1: senza ruoli (li propone l'interfaccia quando il progetto si apre); versione 2: con i ruoli
    if dati["pecia"].as_u64().unwrap_or(0) > 2 {
        return Err("Questo progetto è stato salvato con una versione più nuova di Pecia: aggiorna l\u{2019}app per aprirlo.".into());
    }
    let cartella = file.parent().unwrap_or(Path::new(""));
    let d = completi(&dati, cartella);
    // nella libreria si accetta anche un percorso relativo senza «./»
    // (i progetti salvati prima del passo 6b non hanno cartelle: tutto sta alla radice)
    let mut libreria: Vec<String> = Vec::new();
    let mut cartella_di = serde_json::Map::new();
    let mut ruolo_di = serde_json::Map::new();
    let mut da_confermare: Vec<String> = Vec::new();
    for v in d["libreria"].as_array().into_iter().flatten() {
        let Some(p) = v["percorso"].as_str() else { continue };
        let p = if p.is_empty() || Path::new(p).is_absolute() { p.to_string() } else { cartella.join(p).to_string_lossy().into_owned() };
        if let Some(c) = v["cartella"].as_str() {
            cartella_di.insert(p.clone(), serde_json::json!(c));
        }
        if let Some(r) = v["ruolo"].as_str() {
            ruolo_di.insert(p.clone(), serde_json::json!(r));
            if v["da_confermare"].as_bool() == Some(true) {
                da_confermare.push(p.clone());
            }
        }
        libreria.push(p);
    }
    let st = serde_json::json!({
        "libreria": libreria, "cartelle": d["cartelle"], "cartella_di": cartella_di,
        "ruolo_di": ruolo_di, "da_confermare": da_confermare,
        "scelto": d["scelto"], "aperto": d["aperto"], "scelte": d["scelte"], "esiti": d["esiti"],
        "scheda": dati["scheda"]
    });
    let p = pulisci_stato(st);
    Ok(Progetto { percorso: file.to_string_lossy().into_owned(), stato: p.stato, mancanti: p.mancanti })
}

#[tauri::command]
pub(crate) fn apri_progetto(app: tauri::AppHandle, percorso: String) -> Result<Progetto, String> {
    let p = leggi_progetto_da(Path::new(&percorso))?;
    ricorda_recente(&app, &p.percorso);
    Ok(p)
}

/// Salva il progetto e restituisce dove l\u{2019}ha salvato (con l\u{2019}estensione «.pecia» aggiunta se mancava).
#[tauri::command]
pub(crate) fn salva_progetto(app: tauri::AppHandle, percorso: String, stato: serde_json::Value) -> Result<String, String> {
    let file = con_estensione_pecia(&percorso);
    scrivi_progetto(&file, &stato)?;
    let f = file.to_string_lossy().into_owned();
    ricorda_recente(&app, &f);
    Ok(f)
}

// ---- «Raccogli i file»: una cartella nuova con dentro tutti i file del progetto e un progetto che li usa,
// da dare a un collega così com'è (come il pacchetto di InDesign). Gli originali non si toccano.

/// La sottocartella della raccolta per i file usati dagli strumenti (un'immagine della copertina…) che non sono
/// nella libreria: come la cartella «Links» del pacchetto di InDesign.
pub(crate) const COLLEGATI: &str = "File collegati";

#[derive(serde::Serialize, Debug)]
pub(crate) struct Raccolta {
    /// la cartella creata
    pub(crate) cartella: String,
    /// il progetto dentro la raccolta
    pub(crate) progetto: String,
    /// quanti file copiati (libreria e file collegati)
    pub(crate) file: usize,
    /// quanti byte copiati
    pub(crate) byte: u64,
}

/// Un nome libero in `dir`: «nome.ext», poi «nome 2.ext», «nome 3.ext»…
pub(crate) fn nome_libero(dir: &Path, nome: &str, presi: &mut std::collections::HashSet<PathBuf>) -> PathBuf {
    let (base, est) = match nome.rfind('.') {
        Some(i) if i > 0 => (&nome[..i], &nome[i..]),
        _ => (nome, ""),
    };
    let mut c = dir.join(nome);
    let mut n = 2;
    while presi.contains(&c) || c.exists() {
        c = dir.join(format!("{base} {n}{est}"));
        n += 1;
    }
    presi.insert(c.clone());
    c
}

/// Sostituisce i percorsi secondo la mappa, nei valori e nelle chiavi (la cartella di ogni file è per chiave).
pub(crate) fn sostituisci(v: &serde_json::Value, mappa: &HashMap<String, String>) -> serde_json::Value {
    use serde_json::Value as V;
    match v {
        V::String(s) => mappa.get(s).map(|n| V::String(n.clone())).unwrap_or_else(|| v.clone()),
        V::Array(a) => V::Array(a.iter().map(|x| sostituisci(x, mappa)).collect()),
        V::Object(o) => V::Object(o.iter().map(|(k, x)| (mappa.get(k).cloned().unwrap_or_else(|| k.clone()), sostituisci(x, mappa))).collect()),
        _ => v.clone(),
    }
}

/// I percorsi completi di file esistenti nelle scelte degli strumenti (immagini della copertina…).
pub(crate) fn file_nelle_scelte(v: &serde_json::Value, trovati: &mut Vec<String>) {
    use serde_json::Value as V;
    match v {
        V::String(s) if s.starts_with('/') && Path::new(s).is_file() && !trovati.contains(s) => trovati.push(s.clone()),
        V::Array(a) => a.iter().for_each(|x| file_nelle_scelte(x, trovati)),
        V::Object(o) => o.values().for_each(|x| file_nelle_scelte(x, trovati)),
        _ => {}
    }
}

pub(crate) fn raccogli_in(progetto: &Path, stato: &serde_json::Value, destinazione: &Path) -> Result<Raccolta, String> {
    if !destinazione.is_dir() {
        return Err("La cartella per la raccolta non c\u{2019}è: scegline un\u{2019}altra.".into());
    }
    let nome = progetto.file_stem().map(|n| n.to_string_lossy().into_owned()).unwrap_or_else(|| "Progetto".into());
    // sempre una cartella nuova, mai una che c'è già
    let cartella = cartella_libera(destinazione, &format!("{nome} \u{2013} raccolta"));
    std::fs::create_dir_all(&cartella).map_err(|_| "La cartella della raccolta non si può creare qui. Controlla che il disco non sia pieno o protetto, oppure scegli un\u{2019}altra cartella.".to_string())?;
    let r = raccogli_dentro(&cartella, &nome, stato);
    if r.is_err() {
        // la cartella l'abbiamo appena creata noi: se la raccolta non riesce non resta a metà
        let _ = std::fs::remove_dir_all(&cartella);
    }
    r
}

pub(crate) fn raccogli_dentro(cartella: &Path, nome: &str, stato: &serde_json::Value) -> Result<Raccolta, String> {
    let st = pulisci_stato(stato.clone()).stato;
    let mut mappa: HashMap<String, String> = HashMap::new();
    let mut presi = std::collections::HashSet::new();
    let (mut quanti, mut byte) = (0usize, 0u64);
    let mut copia = |da: &str, dir: PathBuf, mappa: &mut HashMap<String, String>| -> Result<(), String> {
        let nome_file = Path::new(da).file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
        std::fs::create_dir_all(&dir).map_err(|_| "Le cartelle della raccolta non si possono creare. Controlla lo spazio sul disco.".to_string())?;
        let a = nome_libero(&dir, &nome_file, &mut presi);
        byte += std::fs::copy(da, &a).map_err(|_| format!("«{nome_file}» non si può copiare: controlla che il file si possa leggere e che il disco non sia pieno."))?;
        quanti += 1;
        mappa.insert(da.to_string(), a.to_string_lossy().into_owned());
        Ok(())
    };
    // i file della libreria, nelle sottocartelle che rispecchiano le cartelle della libreria
    for p in st["libreria"].as_array().into_iter().flatten().filter_map(|v| v.as_str()) {
        let c = st["cartella_di"][p].as_str().unwrap_or_default();
        copia(p, cartella.join(c), &mut mappa)?;
    }
    // i file usati nelle scelte che non sono nella libreria
    let mut collegati = Vec::new();
    file_nelle_scelte(&st["scelte"], &mut collegati);
    collegati.retain(|p| !mappa.contains_key(p));
    for p in &collegati {
        copia(p, cartella.join(COLLEGATI), &mut mappa)?;
    }
    let mut nuovo = sostituisci(&st, &mappa);
    // i risultati degli strumenti stanno accanto agli originali e non si copiano: la raccolta riparte pulita
    nuovo["esiti"] = serde_json::json!([]);
    let file = cartella.join(format!("{nome}.pecia"));
    scrivi_progetto(&file, &nuovo)?;
    Ok(Raccolta { cartella: cartella.to_string_lossy().into_owned(), progetto: file.to_string_lossy().into_owned(), file: quanti, byte })
}

#[tauri::command]
pub(crate) async fn raccogli_file(progetto: String, stato: serde_json::Value, destinazione: String) -> Result<Raccolta, String> {
    tauri::async_runtime::spawn_blocking(move || raccogli_in(Path::new(&progetto), &stato, Path::new(&destinazione)))
        .await
        .map_err(|_| "La raccolta si è interrotta.".to_string())?
}

// ---- importare una cartella intera nella libreria

pub(crate) const QUANTI_RECENTI: usize = 10;

pub(crate) fn leggi_recenti_da(file: &Path) -> Vec<String> {
    let v: Vec<String> = std::fs::read(file).ok().and_then(|b| serde_json::from_slice(&b).ok()).unwrap_or_default();
    v.into_iter().filter(|p| Path::new(p).is_file()).take(QUANTI_RECENTI).collect()
}

pub(crate) fn aggiungi_recente(file: &Path, percorso: &str) {
    let mut v = leggi_recenti_da(file);
    v.retain(|p| p != percorso);
    v.insert(0, percorso.to_string());
    v.truncate(QUANTI_RECENTI);
    let _ = scrivi_json(file, &serde_json::json!(v));
}

pub(crate) fn ricorda_recente(app: &tauri::AppHandle, percorso: &str) {
    aggiungi_recente(&cartella_base(app).join("recenti.json"), percorso);
}

#[tauri::command]
pub(crate) fn leggi_recenti(app: tauri::AppHandle) -> Vec<String> {
    leggi_recenti_da(&cartella_base(&app).join("recenti.json"))
}

#[tauri::command]
pub(crate) fn cancella_recenti(app: tauri::AppHandle) {
    let _ = scrivi_json(&cartella_base(&app).join("recenti.json"), &serde_json::json!([]));
}

// ---- il menu del Mac. I nomi delle voci arrivano dall\u{2019}interfaccia (italiano o inglese); quando si sceglie
// una voce, l\u{2019}interfaccia riceve l\u{2019}evento «menu» con il suo nome e fa il resto (anche chiedere se salvare).
