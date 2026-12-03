//! Far girare uno strumento: copie, cartelle delle uscite, versioni precedenti, copertine da rifare.

use crate::*;

#[derive(serde::Serialize, Debug)]
pub(crate) struct Risultato {
    /// l'ultimo file prodotto (l'ultima riga stampata dallo script)
    pub(crate) uscita: String,
    /// la cartella dove sono finiti i risultati
    pub(crate) cartella: String,
    /// il testo del rapporto, se c'è
    pub(crate) rapporto: String,
    /// il file da mostrare come anteprima, se lo strumento ne fa uno (vuoto altrimenti)
    pub(crate) anteprima: String,
}

/// Fa girare uno strumento su un file (o senza, se lo strumento lo permette), con le scelte fatte nel pannello.
/// Protocolli degli script: `script FILE --scelte "chiave=valore<TAB>…"` oppure `script FILE [ALTRI FILE]`;
/// l'ultima riga stampata è il risultato.
#[tauri::command]
pub(crate) async fn esegui_strumento(
    app: tauri::AppHandle,
    strumento: String,
    file: Option<String>,
    scelte: HashMap<String, String>,
    progetto: Option<String>,
    precedente: Option<Precedente>,
    lavoro: Option<String>,
) -> Result<Risultato, String> {
    // il lavoro si può fermare con «Ferma» (vedi `ferma_strumento`) finché gira
    let ferma = std::sync::Arc::new(Fermabile::default());
    let id = lavoro.filter(|l| !l.is_empty());
    if let Some(id) = &id {
        in_corso().insert(id.clone(), ferma.clone());
    }
    let r = esegui_fermabile(&app, strumento, file, scelte, progetto, precedente, &ferma).await;
    if let Some(id) = &id {
        in_corso().remove(id);
    }
    r
}

/// I lavori che girano adesso, per nome (lo sceglie l\u{2019}interfaccia): servono a «Ferma».
static IN_CORSO: std::sync::LazyLock<Mutex<HashMap<String, std::sync::Arc<Fermabile>>>> = std::sync::LazyLock::new(Default::default);

fn in_corso() -> std::sync::MutexGuard<'static, HashMap<String, std::sync::Arc<Fermabile>>> {
    IN_CORSO.lock().unwrap_or_else(|e| e.into_inner())
}

/// «Ferma»: interrompe un lavoro. I file di prima tornano com\u{2019}erano e lo strumento risponde `FERMATO`.
#[tauri::command]
pub(crate) fn ferma_strumento(lavoro: String) {
    let f = in_corso().get(&lavoro).cloned();
    if let Some(f) = f {
        f.ferma();
    }
}

/// Pecia si chiude: si fermano gli script ancora accesi, perché non restino a girare da soli.
pub(crate) fn ferma_tutti() {
    let tutti: Vec<_> = in_corso().values().cloned().collect();
    for f in tutti {
        f.ferma();
    }
}

#[allow(clippy::too_many_arguments)]
async fn esegui_fermabile(
    app: &tauri::AppHandle,
    strumento: String,
    file: Option<String>,
    scelte: HashMap<String, String>,
    progetto: Option<String>,
    precedente: Option<Precedente>,
    ferma: &Fermabile,
) -> Result<Risultato, String> {
    let documenti = app.path().document_dir().unwrap_or_else(|_| std::env::temp_dir());
    let mut motore = Motore::dell_app(app);
    if strumento == "copertina_3d" {
        motore.blender = componenti::blender_in_uso(&luoghi(app));
    }
    let file = file.unwrap_or_default();
    // ogni riga di avanzamento dello script diventa subito un evento «strumento» per l\u{2019}interfaccia
    let avanza = |p: Passo| {
        let _ = app.emit(
            "strumento",
            serde_json::json!({"strumento": strumento, "file": file, "fatto": p.fatto, "totale": p.totale, "testo": p.testo}),
        );
    };
    let uscite = progetto.filter(|p| !p.trim().is_empty()).map(|p| uscite_del_progetto(Path::new(&p)));
    // rifare non sovrascrive: il risultato di prima va prima in «Versioni precedenti»
    let copia = precedente.filter(|_| !file.is_empty() && !scelte.contains_key("_rifai_in")).and_then(|p| {
        let radice = uscite.clone().or_else(|| Path::new(&file).parent().map(Path::to_path_buf))?;
        let originali = PathBuf::from(&p.cartella);
        let uscita = PathBuf::from(&p.uscita);
        let copia = conserva_precedente(Path::new(&file), &radice, &originali, &uscita)?;
        let originali = if copia.is_dir() { originali } else { uscita };
        Some((copia, originali))
    });
    // la cartella del risultato c\u{2019}è già ma l\u{2019}interfaccia non la conosce (sessione ripartita, operazione tolta
    // dalla libreria): anche lei va prima in «Versioni precedenti», perché lo script la riscriverebbe
    let copia = copia.or_else(|| {
        if file.is_empty() || scelte.contains_key("_rifai_in") {
            return None;
        }
        let radice = uscite.clone().or_else(|| Path::new(&file).parent().map(Path::to_path_buf))?;
        let c = cartella_attesa(&strumento, Path::new(&file), &radice)?;
        conserva_versione(&c).map(|v| (v, c))
    });
    let r = esegui_in(&motore, &strumento, &file, &scelte, &documenti.join("Pecia"), None, uscite.as_deref(), &avanza, ferma);
    match (&r, &copia) {
        // fermato: il risultato di prima torna al suo posto, com\u{2019}era
        (Err(e), Some((copia, originali))) if e == FERMATO => rimetti_versione(copia, originali),
        (Err(_), Some((copia, originali))) => togli_se_doppione(copia, originali),
        _ => {}
    }
    r
}

/// Dove era finito il lavoro di prima (lo dice l\u{2019}interfaccia, dal risultato che ha).
#[derive(serde::Deserialize)]
pub(crate) struct Precedente {
    pub(crate) cartella: String,
    pub(crate) uscita: String,
}

/// Le uscite di un progetto salvato (struttura del progetto, passo 3): una cartella sola accanto al `.pecia`,
/// «Libro – Uscite», con dentro una cartella per file e strumento («romanzo – Pulisci»). Le fonti restano dove sono.
pub(crate) fn uscite_del_progetto(progetto: &Path) -> PathBuf {
    let nome = progetto.file_stem().map(|n| n.to_string_lossy().into_owned()).unwrap_or_else(|| "Progetto".into());
    progetto.parent().unwrap_or(Path::new(".")).join(format!("{nome} \u{2013} Uscite"))
}

/// Quando è stato cambiato l\u{2019}ultima volta ogni file (millisecondi dal 1970): serve a capire se
/// un\u{2019}operazione fatta prima è «da rifare». I file che non si leggono non ci sono.
#[tauri::command]
pub(crate) fn date_dei_file(percorsi: Vec<String>) -> HashMap<String, f64> {
    percorsi
        .into_iter()
        .filter_map(|p| {
            let quando = std::fs::metadata(&p).ok()?.modified().ok()?;
            let ms = quando.duration_since(std::time::UNIX_EPOCH).ok()?.as_millis() as f64;
            Some((p, ms))
        })
        .collect()
}

/// Peso (byte) e data dell\u{2019}ultima modifica (millisecondi dal 1970) di un file, per mostrarli al centro quando
/// non c\u{2019}è un\u{2019}anteprima. `None` se il file non si legge.
#[tauri::command]
pub(crate) fn info_file(percorso: String) -> Option<(f64, f64)> {
    let m = std::fs::metadata(&percorso).ok()?;
    let ms = m.modified().ok()?.duration_since(std::time::UNIX_EPOCH).ok()?.as_millis() as f64;
    Some((m.len() as f64, ms))
}

/// Il file delle scelte, accanto all\u{2019}IDML: «<nome>_copertina.idml» → «<nome>_copertina.pecia».
/// Dentro: il file di partenza e le immagini con il solo nome (la cartella si può spostare), e tutte le scelte.
pub(crate) fn salva_scelte_copertina(idml: &Path, primo: Option<&Path>, scelte: &HashMap<String, String>) {
    let Some(cartella) = idml.parent() else { return };
    let relativo = |p: &str| {
        let pp = Path::new(p);
        if pp.parent() == Some(cartella) { pp.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default() } else { p.to_string() }
    };
    let mut sc: serde_json::Map<String, serde_json::Value> = serde_json::Map::new();
    for (k, v) in scelte {
        if k.starts_with('_') {
            continue;
        }
        let v = if k.starts_with("extra") { relativo(v) } else { v.clone() };
        sc.insert(k.clone(), serde_json::Value::String(v));
    }
    let file = primo.map(|p| relativo(&p.to_string_lossy())).unwrap_or_default();
    let dati = serde_json::json!({"pecia": 1, "tipo": "copertina", "file": file, "scelte": sc});
    let _ = std::fs::write(idml.with_extension("pecia"), serde_json::to_string_pretty(&dati).unwrap_or_default());
}

/// Il primo file «….pecia» di una copertina nella cartella, se c\u{2019}è.
pub(crate) fn scelte_salvate_in(cartella: &Path) -> Option<PathBuf> {
    let mut v: Vec<PathBuf> = std::fs::read_dir(cartella)
        .ok()?
        .flatten()
        .map(|e| e.path())
        .filter(|f| f.extension().is_some_and(|e| e == "pecia"))
        .collect();
    v.sort();
    v.into_iter().next()
}

pub(crate) const VERSIONI: &str = "Versioni precedenti";

/// Copia tutto quello che c'è in una cartella (sottocartelle comprese), saltando le versioni già conservate.
pub(crate) fn copia_tutto(da: &Path, a: &Path) -> std::io::Result<()> {
    std::fs::create_dir_all(a)?;
    for v in std::fs::read_dir(da)?.flatten() {
        let nome = v.file_name();
        if nome == VERSIONI || nome.to_string_lossy().starts_with('.') {
            continue;
        }
        if v.file_type()?.is_dir() {
            copia_tutto(&v.path(), &a.join(&nome))?;
        } else {
            std::fs::copy(v.path(), a.join(&nome))?;
        }
    }
    Ok(())
}

/// Prima di rifare un'operazione, quello che c'era va in «Versioni precedenti/Versione N» dentro la sua cartella
/// (un IDML magari ritoccato a mano compreso). È una copia: i file restano al loro posto, così un lavoro che non
/// riesce non toglie niente. Restituisce la cartella della versione, se ne è nata una.
pub(crate) fn conserva_versione(cartella: &Path) -> Option<PathBuf> {
    let ha_file = std::fs::read_dir(cartella)
        .ok()?
        .flatten()
        .any(|v| v.file_name() != VERSIONI && !v.file_name().to_string_lossy().starts_with('.'));
    if !ha_file {
        return None;
    }
    let dove = cartella.join(VERSIONI);
    let mut n = 1;
    while dove.join(format!("Versione {n}")).exists() {
        n += 1;
    }
    let versione = dove.join(format!("Versione {n}"));
    if copia_tutto(cartella, &versione).is_err() {
        let _ = std::fs::remove_dir_all(&versione);
        return None;
    }
    Some(versione)
}

/// Il risultato di prima di un'operazione che si sta per rifare. Si conserva solo se il lavoro nuovo scriverebbe
/// nello stesso posto: la sua cartella («romanzo – Pulisci»), oppure il solo file (il preventivo di Conta parole,
/// che non ha una cartella sua). `radice`: dove nascono le uscite (accanto al file, o nelle uscite del progetto).
pub(crate) fn conserva_precedente(file: &Path, radice: &Path, cartella: &Path, uscita: &Path) -> Option<PathBuf> {
    let stem = file.file_stem()?.to_string_lossy().into_owned();
    let nome = cartella.file_name()?.to_string_lossy().into_owned();
    // solo cartelle che Pecia ha creato per questo file: mai la cartella dove stanno i file dell'utente
    if cartella.parent() == Some(radice) && nome.starts_with(&format!("{stem} \u{2013} ")) && !nome.ends_with(" \u{2013} Uscite") {
        return conserva_versione(cartella);
    }
    let preventivo = format!("{stem}_preventivo.txt");
    if uscita.parent() == Some(radice) && uscita.file_name().is_some_and(|n| n.to_string_lossy() == preventivo) && uscita.is_file() {
        let dove = radice.join(VERSIONI);
        std::fs::create_dir_all(&dove).ok()?;
        let mut n = 1;
        while dove.join(format!("{stem}_preventivo {n}.txt")).exists() {
            n += 1;
        }
        let copia = dove.join(format!("{stem}_preventivo {n}.txt"));
        std::fs::copy(uscita, &copia).ok()?;
        return Some(copia);
    }
    None
}

/// La cartella dove uno strumento metterà i risultati di `file`, se c\u{2019}è già: «romanzo – Pulisci».
/// Gli strumenti che scelgono da soli dove scrivere usano sempre lo stesso nome (vedi gli script).
pub(crate) fn cartella_attesa(nome: &str, file: &Path, radice: &Path) -> Option<PathBuf> {
    let etichetta = match nome {
        "pulisci" => "Pulisci",
        "miniatura" => "Miniatura",
        "esporta_social" => "Social",
        _ => strumento(nome)?.cartella?,
    };
    let stem = file.file_stem()?.to_string_lossy();
    Some(radice.join(format!("{stem} \u{2013} {etichetta}"))).filter(|c| c.is_dir())
}

/// Dopo «Ferma»: quello che il lavoro interrotto ha scritto se ne va e la versione conservata torna al suo posto
/// (una cartella intera, o il solo file); la copia in «Versioni precedenti» non serve più.
pub(crate) fn rimetti_versione(copia: &Path, originali: &Path) {
    if copia.is_dir() {
        if let Ok(d) = std::fs::read_dir(originali) {
            for v in d.flatten() {
                let nome = v.file_name();
                if nome == VERSIONI || nome.to_string_lossy().starts_with('.') {
                    continue;
                }
                let _ = if v.path().is_dir() { std::fs::remove_dir_all(v.path()) } else { std::fs::remove_file(v.path()) };
            }
        }
        if copia_tutto(copia, originali).is_err() {
            return; // meglio tenere la copia che perderla
        }
        let _ = std::fs::remove_dir_all(copia);
    } else {
        if std::fs::copy(copia, originali).is_err() {
            return;
        }
        let _ = std::fs::remove_file(copia);
    }
    if let Some(p) = copia.parent() {
        let _ = std::fs::remove_dir(p);
    }
}

/// Quello che c\u{2019}era nella cartella dove nascono le uscite prima di un lavoro: dopo «Ferma» si toglie solo
/// quello che il lavoro ha creato per questo file (le cartelle «romanzo – …», i file «romanzo_…»).
pub(crate) struct Prima {
    radice: PathBuf,
    esisteva: bool,
    nomi: std::collections::HashSet<std::ffi::OsString>,
    /// l\u{2019}inizio dei nomi creati per il file («romanzo»); vuoto se lo strumento gira senza file
    stem: String,
}

impl Prima {
    pub(crate) fn di(radice: &Path, stem: &str) -> Prima {
        let nomi = std::fs::read_dir(radice).map(|d| d.flatten().map(|v| v.file_name()).collect()).unwrap_or_default();
        Prima { radice: radice.to_path_buf(), esisteva: radice.is_dir(), nomi, stem: stem.to_string() }
    }
    /// `anche`: una cartella creata dal lavoro che non comincia con il nome del file (senza file: «Gabarit 2»)
    pub(crate) fn togli_il_nuovo(&self, anche: Option<&Path>) {
        let Ok(d) = std::fs::read_dir(&self.radice) else { return };
        for v in d.flatten() {
            let nome = v.file_name();
            if self.nomi.contains(&nome) {
                continue;
            }
            let n = nome.to_string_lossy();
            let del_file = !self.stem.is_empty()
                && [" \u{2013} ", "_", "."].iter().any(|dopo| n.starts_with(&format!("{}{dopo}", self.stem)));
            if del_file || anche.is_some_and(|a| a == v.path()) {
                let _ = if v.path().is_dir() { std::fs::remove_dir_all(v.path()) } else { std::fs::remove_file(v.path()) };
            }
        }
        // la cartella delle uscite nata con questo lavoro, rimasta vuota
        if !self.esisteva {
            let _ = std::fs::remove_dir(&self.radice);
        }
    }
}

/// Se il lavoro nuovo non è riuscito e non ha toccato niente, la copia appena fatta si toglie (è un doppione).
pub(crate) fn togli_se_doppione(copia: &Path, originali: &Path) {
    fn uguali(a: &Path, b: &Path) -> bool {
        if a.is_dir() {
            std::fs::read_dir(a).is_ok_and(|d| d.flatten().all(|v| uguali(&v.path(), &b.join(v.file_name()))))
        } else {
            std::fs::read(a).ok().is_some_and(|x| std::fs::read(b).ok() == Some(x))
        }
    }
    if !uguali(copia, originali) {
        return;
    }
    let _ = if copia.is_dir() { std::fs::remove_dir_all(copia) } else { std::fs::remove_file(copia) };
    // «Versioni precedenti» rimasta vuota (remove_dir toglie solo le cartelle vuote)
    if let Some(p) = copia.parent() {
        let _ = std::fs::remove_dir(p);
    }
}

#[derive(serde::Serialize, Debug, PartialEq)]
pub(crate) struct Riapertura {
    /// il file di partenza della copertina (dentro la sua cartella), vuoto se era fatta senza file
    pub(crate) file: String,
    /// le scelte di allora, con le immagini già come percorsi completi e la cartella dove rifarla
    pub(crate) scelte: HashMap<String, String>,
}

/// Riapre una copertina fatta con Pecia: dal file «….pecia», dall\u{2019}IDML, dal PDF d\u{2019}anteprima o da un
/// qualsiasi file della sua cartella.
#[tauri::command]
pub(crate) fn riapri_copertina(percorso: String) -> Result<Riapertura, String> {
    riapri(Path::new(&percorso))
}

pub(crate) fn riapri(percorso: &Path) -> Result<Riapertura, String> {
    let non_pecia = || {
        "Questa non è una copertina fatta con Pecia. Scegli nella libreria il suo IDML, il PDF d\u{2019}anteprima o il file «.pecia» della sua cartella."
            .to_string()
    };
    let cartella = if percorso.is_dir() { percorso.to_path_buf() } else { percorso.parent().ok_or_else(non_pecia)?.to_path_buf() };
    let stem = percorso.file_stem().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
    let stem = stem.strip_suffix("_anteprima").unwrap_or(&stem).to_string();
    let vicino = cartella.join(format!("{stem}.pecia"));
    let file_scelte = if vicino.is_file() { vicino } else { scelte_salvate_in(&cartella).ok_or_else(non_pecia)? };
    let dati: serde_json::Value = std::fs::read(&file_scelte)
        .ok()
        .and_then(|b| serde_json::from_slice(&b).ok())
        .filter(|d: &serde_json::Value| d["tipo"] == "copertina")
        .ok_or_else(non_pecia)?;
    let assoluto = |nome: &str| {
        if nome.is_empty() || Path::new(nome).is_absolute() { nome.to_string() } else { cartella.join(nome).to_string_lossy().into_owned() }
    };
    let mut scelte: HashMap<String, String> = HashMap::new();
    if let Some(m) = dati["scelte"].as_object() {
        for (k, v) in m {
            let v = v.as_str().unwrap_or_default();
            scelte.insert(k.clone(), if k.starts_with("extra") { assoluto(v) } else { v.to_string() });
        }
    }
    let file = assoluto(dati["file"].as_str().unwrap_or_default());
    if !file.is_empty() && !Path::new(&file).is_file() {
        return Err("Manca il file di partenza della copertina nella sua cartella: è stato spostato o cancellato?".into());
    }
    scelte.insert("_rifai_in".into(), cartella.to_string_lossy().into_owned());
    Ok(Riapertura { file, scelte })
}

// ---- lo stato del lavoro: la libreria, il file scelto, lo strumento aperto, le scelte fatte in ogni strumento
// e i risultati. È lo stesso nella sessione (ricordata a ogni cambio, anche se l'app si chiude male) e nel
// file di progetto; l'interfaccia lo manda e lo riceve così com'è:
//   { libreria: [percorso…], cartelle: ["Interni", "Interni/Capitoli"…], cartella_di: {percorso: "Interni/Capitoli"},
//     scelto, aperto, scelte: [{strumento, file, scelte:{…}}], esiti: [{file, strumento, nome, uscita, cartella, rapporto, anteprima}] }
// Le cartelle della libreria (dalla 0.3, passo 6b) sono del progetto, come i contenitori di Premiere: non
// toccano le cartelle del disco. Un file senza cartella sta alla radice.

/// Copia un file nella cartella delle uscite (senza mai toccare l'originale).
pub(crate) fn copia_in(cartella: &Path, originale: &str, evita: Option<&str>) -> Result<PathBuf, String> {
    let da = Path::new(originale);
    if !da.is_file() {
        return Err("Il file non si trova più: è stato spostato o cancellato? Rimettilo dov\u{2019}era, oppure rimuovilo dalla libreria e aggiungilo di nuovo.".into());
    }
    // già dentro la cartella dei risultati (una copertina che si rifà): niente copia su se stesso
    let stessa = |a: &Path, b: &Path| a.canonicalize().ok().is_some_and(|x| b.canonicalize().ok() == Some(x));
    if da.parent().is_some_and(|p| stessa(p, cartella)) {
        return Ok(da.to_path_buf());
    }
    let mut nome = da.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
    if Some(nome.as_str()) == evita {
        nome = format!("secondo_{nome}");
    }
    let a = cartella.join(nome);
    std::fs::copy(da, &a).map_err(|_| "La cartella dei risultati non si può creare accanto al file. Copia il file in un\u{2019}altra cartella.".to_string())?;
    Ok(a)
}

pub(crate) fn estensione(p: &str) -> String {
    Path::new(p).extension().map(|e| e.to_string_lossy().to_lowercase()).unwrap_or_default()
}

/// Una cartella che non esiste ancora: «base», poi «base 2», «base 3»…
pub(crate) fn cartella_libera(radice: &Path, base: &str) -> PathBuf {
    let mut c = radice.join(base);
    let mut n = 2;
    while c.exists() {
        c = radice.join(format!("{base} {n}"));
        n += 1;
    }
    c
}

/// `senza_file_in`: dove mettere i risultati quando lo strumento gira senza un file (Documenti/Pecia).
#[cfg(test)]
pub(crate) fn esegui(
    motore: &Motore,
    nome: &str,
    file: &str,
    scelte: &HashMap<String, String>,
    senza_file_in: &Path,
) -> Result<Risultato, String> {
    esegui_in(motore, nome, file, scelte, senza_file_in, None, None, &|_| {}, &Fermabile::default())
}

/// `prova`: una cartella provvisoria dove fare una prova (l\u{2019}anteprima dal vivo della copertina): niente copie,
/// niente cartelle accanto al file, tutto finisce lì dentro.
/// `uscite`: la cartella delle uscite del progetto salvato; senza, le uscite nascono accanto al file (come prima).
#[allow(clippy::too_many_arguments)]
pub(crate) fn esegui_in(
    motore: &Motore,
    nome: &str,
    file: &str,
    scelte: &HashMap<String, String>,
    senza_file_in: &Path,
    prova: Option<&Path>,
    uscite: Option<&Path>,
    avanza: &dyn Fn(Passo),
    ferma: &Fermabile,
) -> Result<Risultato, String> {
    let s = strumento(nome).ok_or_else(|| non_disponibile(nome))?;
    let mut scelte = scelte.clone();
    // Modifica copertina: si rifà nella cartella della copertina di prima (quella con il file «….pecia»)
    let rifai_in = scelte
        .remove("_rifai_in")
        .filter(|_| nome == "copertina" && prova.is_none())
        .map(PathBuf::from)
        .filter(|c| c.is_dir());
    if let Some(c) = &rifai_in {
        if scelte_salvate_in(c).is_none() {
            return Err("Questa cartella non contiene una copertina fatta con Pecia.".into());
        }
    }
    // il file scelto vale solo se è del tipo giusto; gli strumenti che ne fanno a meno lo ignorano
    let mut file = file.trim();
    if !file.is_empty() && !s.estensioni.is_empty() && !s.estensioni.contains(&estensione(file).as_str()) {
        if s.senza_file {
            file = "";
        } else {
            return Err(s.tipo_sbagliato.into());
        }
    }
    if file.is_empty() && !s.senza_file {
        return Err("Seleziona prima un file nella libreria.".into());
    }
    if !file.is_empty() && !Path::new(file).is_file() {
        return Err("Il file non si trova più: è stato spostato o cancellato? Rimettilo dov\u{2019}era, oppure rimuovilo dalla libreria e aggiungilo di nuovo.".into());
    }
    let errore_cartella = || "La cartella dei risultati non si può creare. Controlla lo spazio sul disco.".to_string();
    // com\u{2019}era la cartella delle uscite prima del lavoro, per rimetterla così se si preme «Ferma»
    let prima = if prova.is_some() || rifai_in.is_some() {
        None
    } else if file.is_empty() {
        Some(Prima::di(uscite.unwrap_or(senza_file_in), ""))
    } else {
        let radice = uscite.map(Path::to_path_buf).unwrap_or_else(|| Path::new(file).parent().unwrap_or(Path::new(".")).to_path_buf());
        let stem = Path::new(file).file_stem().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
        Some(Prima::di(&radice, &stem))
    };
    let mut versione_rifatta: Option<(PathBuf, PathBuf)> = None;
    // dove lavora: una cartella nuova accanto al file, con le copie; senza file, in Documenti/Pecia
    let mut lavoro: Option<PathBuf> = None;
    let mut primo: Option<PathBuf> = if file.is_empty() { None } else { Some(PathBuf::from(file)) };
    if let Some(c) = prova {
        let _ = std::fs::remove_dir_all(c);
        std::fs::create_dir_all(c).map_err(|_| errore_cartella())?;
        let stem = primo.as_ref().and_then(|p| p.file_stem()).map(|n| n.to_string_lossy().into_owned());
        scelte.insert("_uscita".into(), c.join(stem.unwrap_or_else(|| "copertina".into())).to_string_lossy().into_owned());
        lavoro = Some(c.to_path_buf());
    } else if let Some(c) = &rifai_in {
        versione_rifatta = conserva_versione(c).map(|v| (v, c.clone()));
        lavoro = Some(c.clone());
    } else if let Some(etichetta) = s.cartella {
        if let Some(originale) = primo.clone() {
            let radice = match uscite {
                Some(u) => u.to_path_buf(),
                None => originale.parent().unwrap_or(Path::new(".")).to_path_buf(),
            };
            let stem = originale.file_stem().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
            let c = radice.join(format!("{stem} – {etichetta}"));
            std::fs::create_dir_all(&c).map_err(|_| errore_cartella())?;
            primo = Some(copia_in(&c, file, None)?);
            lavoro = Some(c);
        } else {
            let senza_file_in = uscite.unwrap_or(senza_file_in);
            std::fs::create_dir_all(senza_file_in).map_err(|_| errore_cartella())?;
            let c = cartella_libera(senza_file_in, etichetta);
            std::fs::create_dir_all(&c).map_err(|_| errore_cartella())?;
            lavoro = Some(c);
        }
    }
    // Prepara immagini con un\u{2019}immagine sola: la lavora in una cartella provvisoria con il suo nome, così
    // il risultato si chiama «<nome> – stampa»; la cartella provvisoria si toglie a lavoro finito
    let mut provvisoria: Option<PathBuf> = None;
    if nome == "prepara_immagini" && !["docx", "doc", "odt", "rtf", "pdf"].contains(&estensione(file).as_str()) {
        let originale = PathBuf::from(file);
        let radice = match uscite {
            Some(u) => u.to_path_buf(),
            None => originale.parent().unwrap_or(Path::new(".")).to_path_buf(),
        };
        let stem = originale.file_stem().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
        std::fs::create_dir_all(&radice).map_err(|_| errore_cartella())?;
        let c = cartella_libera(&radice, &stem);
        std::fs::create_dir_all(&c).map_err(|_| errore_cartella())?;
        primo = Some(copia_in(&c, file, None)?);
        provvisoria = Some(c);
    }
    if nome == "copertina" {
        let primo_e_immagine = IMMAGINI.contains(&estensione(file).as_str());
        let copia = if prova.is_some() { None } else { lavoro.clone() };
        prepara_immagini_copertina(&mut scelte, primo_e_immagine, primo.as_deref(), copia.as_deref())?;
    }
    let mut comando = motore.comando(s.script)?;
    if let Some(c) = &lavoro {
        comando.current_dir(c);
    }
    // gli script che scelgono da soli dove scrivere (Pulisci, Conta parole, Prepara immagini, Miniatura, Social)
    // scrivono nella cartella delle uscite del progetto: vedi `strumenti/condivisi/uscite.py`
    if let (Some(u), None) = (uscite, prova) {
        comando.env("PECIA_USCITE", u);
    }
    if s.con_scelte {
        // ogni valore va riportato a testo semplice, senza tabulazioni né a capo (lezione di Pulisci 5.6);
        // Crea copertina vuole gli a capo dei testi lunghi scritti come «\n»
        let a_capo = if nome == "copertina" { "\\n" } else { " " };
        let testo_scelte = scelte
            .iter()
            .map(|(k, v)| {
                let v = v.replace("\r\n", "\n").replace('\r', "\n").replace('\t', " ").replace('\n', a_capo);
                format!("{}={}", k.replace(['\t', '\n', '='], " "), v)
            })
            .collect::<Vec<_>>()
            .join("\t");
        if let Some(p) = &primo {
            comando.arg(p);
        }
        if nome == "ebook" {
            // la copertina scelta dalla libreria si copia accanto al PDF (come ogni altro file)
            let scelta = scelte.get("file_copertina").map(|x| x.trim()).filter(|x| !x.is_empty());
            match (scelte.get("copertina").map(String::as_str), scelta, &lavoro) {
                (Some("scegli"), Some(c), Some(cartella)) => {
                    let nome_primo = primo.as_ref().and_then(|p| p.file_name()).map(|n| n.to_string_lossy().into_owned());
                    comando.arg("--copertina").arg(copia_in(cartella, c, nome_primo.as_deref())?);
                }
                (Some("scegli"), _, _) => return Err("Scegli il file della copertina, oppure «Nessuna».".into()),
                _ => {
                    comando.arg("--copertina").arg("none");
                }
            }
        }
        comando.arg("--scelte").arg(&testo_scelte);
    } else {
        let primo = primo.clone().ok_or_else(|| "Seleziona prima un file nella libreria.".to_string())?;
        let cartella = lavoro.clone().unwrap_or_else(|| primo.parent().unwrap_or(Path::new(".")).to_path_buf());
        let nome_primo = primo.file_name().map(|n| n.to_string_lossy().into_owned());
        // gli altri file scelti nel pannello: solo quelli che servono con le scelte fatte
        let confronto = scelte.get("confronto").map(String::as_str).unwrap_or("");
        let chiavi: &[&str] = match nome {
            "confronta" => &["secondo"],
            "indice" => &["voci"],
            "controlla_pdf" if confronto == "testo" => &["testo"],
            "controlla_pdf" if confronto == "versione" => &["precedente"],
            _ => &[],
        };
        let mut altri = vec![];
        for chiave in chiavi {
            if let Some(altro) = scelte.get(*chiave).filter(|x| !x.trim().is_empty()) {
                altri.push(copia_in(&cartella, altro, nome_primo.as_deref())?);
            }
        }
        if chiavi.len() > altri.len() && (nome == "confronta" || nome == "controlla_pdf") {
            return Err(match *chiavi.first().unwrap_or(&"") {
                "testo" => "Scegli il testo di partenza (.docx) da confrontare con il PDF.",
                "precedente" => "Scegli la versione precedente del PDF.",
                _ => "Scegli il secondo documento da confrontare.",
            }
            .into());
        }
        // Controlla PDF riconosce la versione precedente perché è il file modificato prima
        if chiavi == ["precedente"] {
            if let Some(vecchio) = altri.first() {
                let prima = std::time::SystemTime::now() - std::time::Duration::from_secs(3600);
                let _ = std::fs::File::options().write(true).open(vecchio).and_then(|f| f.set_modified(prima));
            }
        }
        comando.arg(&primo).args(&altri);
    }
    // l\u{2019}anteprima dal vivo passa dal motore sempre acceso; tutto il resto si avvia come sempre
    let veloce = if prova.is_some() { acceso::esegui(motore, &comando, avanza) } else { None };
    let uscita = match veloce {
        Some(u) => Ok(u),
        // «Ferma» premuto mentre si preparavano le copie: lo script non parte nemmeno
        None if ferma.fermato() => Err(std::io::Error::other(FERMATO)),
        None => avvia_e_ascolta(&mut comando, avanza, ferma),
    };
    if let Some(c) = &provvisoria {
        let _ = std::fs::remove_dir_all(c);
    }
    if ferma.fermato() {
        // tutto com\u{2019}era prima: via quello che il lavoro ha creato, e la copertina rifatta torna quella di prima
        let senza_file = if file.is_empty() { lavoro.as_deref() } else { None };
        if let Some(p) = &prima {
            p.togli_il_nuovo(senza_file);
        }
        if let Some((v, c)) = &versione_rifatta {
            rimetti_versione(v, c);
        }
        return Err(FERMATO.into());
    }
    let uscita =
        uscita.map_err(|_| "Lo strumento non si avvia. Riprova; se continua, riavvia Pecia.".to_string())?;
    if !uscita.status.success() {
        let err = String::from_utf8_lossy(&uscita.stderr);
        let ultima = err.lines().rev().find(|l| !l.trim().is_empty()).unwrap_or("").trim();
        // i messaggi degli script sono in italiano semplice; le tracce tecniche non si mostrano mai
        // un PDF che le librerie non riescono a leggere: si dice cosa fare, non il nome della libreria
        let pdf_rotto = ["pypdf.errors.", "PdfiumError", "pdfminer.", "PDFSyntaxError", "fitz.FileDataError"]
            .iter()
            .any(|x| ultima.contains(x));
        return Err(if pdf_rotto {
            "Il PDF non si apre: è danneggiato o protetto da password. Esportalo di nuovo e riprova.".into()
        } else if ultima.is_empty() || err.contains("Traceback") {
            "Lo strumento si è fermato per un problema imprevisto. Riprova con un altro file; se succede ancora, segnalalo.".into()
        } else {
            ultima.to_string()
        });
    }
    let out = String::from_utf8_lossy(&uscita.stdout);
    // la copertina vera si porta dietro le sue scelte, per poterla riaprire e rifare (Modifica copertina)
    let salva_scelte = nome == "copertina" && prova.is_none();
    let ultima = out.lines().rev().find(|l| !l.trim().is_empty()).unwrap_or("").trim().to_string();
    let mut p = PathBuf::from(&ultima);
    if p.is_relative() {
        if let Some(c) = &lavoro {
            p = c.join(&p);
        }
    }
    if ultima.is_empty() || !p.exists() {
        return Err("Lo strumento ha finito ma non ha indicato dove ha messo il risultato.".into());
    }
    let cartella = if p.is_dir() { p.clone() } else { p.parent().map(Path::to_path_buf).unwrap_or_default() };
    let anteprima = if s.anteprima.is_empty() {
        String::new()
    } else {
        p.file_name()
            .and_then(|n| n.to_str())
            .and_then(|n| n.rsplit_once('.'))
            .map(|(stem, _)| {
                // «x_copertina.idml» → «x_copertina_anteprima.pdf»
                let base = stem.strip_suffix("_copertina").unwrap_or(stem);
                cartella.join(format!("{base}{}", s.anteprima))
            })
            .filter(|f| f.is_file())
            .or_else(|| p.to_str().filter(|n| n.ends_with(s.anteprima)).map(PathBuf::from).filter(|f| f.is_file()))
            // lo script ha stampato una cartella (Copertina 3D): la prima immagine da pubblicare che c'è dentro
            .or_else(|| {
                let mut v: Vec<PathBuf> = std::fs::read_dir(&cartella)
                    .ok()?
                    .filter_map(|e| e.ok().map(|e| e.path()))
                    .filter(|f| f.to_string_lossy().ends_with(s.anteprima) && !f.to_string_lossy().contains("_grande"))
                    .collect();
                v.sort();
                v.into_iter().next().filter(|_| p.is_dir())
            })
            .map(|f| f.to_string_lossy().into_owned())
            .unwrap_or_default()
    };
    if salva_scelte {
        salva_scelte_copertina(&p, primo.as_deref(), &scelte);
    }
    Ok(Risultato {
        uscita: p.to_string_lossy().into_owned(),
        rapporto: leggi_rapporto(&s, &p, &cartella),
        cartella: cartella.to_string_lossy().into_owned(),
        anteprima,
    })
}

/// Il rapporto da mostrare nell'anteprima: quello indicato per lo strumento, altrimenti l'ultimo file se è un
/// .txt, altrimenti un «…_rapporto.txt» nella stessa cartella.
pub(crate) fn leggi_rapporto(s: &Strumento, p: &Path, cartella: &Path) -> String {
    let nella_cartella = |fine: &str| {
        std::fs::read_dir(cartella).ok().and_then(|d| {
            let mut v: Vec<PathBuf> = d
                .flatten()
                .map(|e| e.path())
                .filter(|f| f.file_name().and_then(|n| n.to_str()).is_some_and(|n| n.ends_with(fine)))
                .collect();
            v.sort();
            v.into_iter().next()
        })
    };
    let file = s
        .rapporto
        .iter()
        .find_map(|fine| nella_cartella(fine))
        .or_else(|| p.extension().is_some_and(|e| e == "txt").then(|| p.to_path_buf()))
        .or_else(|| nella_cartella("_rapporto.txt"));
    file.and_then(|f| std::fs::read_to_string(f).ok()).unwrap_or_default()
}

// ---- impostazioni dell'utente (lingua, profilo, cartella personale)
