// Pecia – Componenti facoltativi: Blender (mockup 3D fotorealistici) e LanguageTool con Java (grammatica e stile).
//
// Sono potenziamenti, non requisiti: senza di loro tutto il resto funziona.
// - Cercare sul Mac è automatico e non usa la rete (Spotlight, Applicazioni, Homebrew, Steam, la cartella di Pecia).
// - La rete si usa solo quando l'utente preme un pulsante: ultima versione stabile dai siti ufficiali,
//   con l'impronta (sha256) pubblicata, ripresa se la rete cade, Annulla.
// - Le copie scaricate da Pecia stanno in `Application Support/Pecia/Componenti` e si tolgono nel Cestino;
//   quelle dell'utente (per esempio Blender in Applicazioni) si usano così come sono e non si toccano mai.

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::cmp::Ordering as Ordine;
use std::collections::HashMap;
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

/// Le scene di Pecia usano funzioni di Blender 4.2 (vista «Khronos PBR Neutral», nomi nuovi dei materiali).
pub const BLENDER_MINIMO: &[u32] = &[4, 2];
/// LanguageTool 6 parla l'interfaccia v2 del server e gira con Java 17.
pub const LT_MINIMO: &[u32] = &[6, 0];
pub const JAVA_MINIMO: u32 = 17;

const ID_BLENDER: &str = "org.blenderfoundation.blender";
/// Chi firma Blender per il Mac (Blender Foundation): un Blender preso dal browser deve avere questa firma.
const FIRMA_BLENDER: &str = "68UA947AUU";

const PAGINA_BLENDER: &str = "https://www.blender.org/download/";
const PAGINA_LT: &str = "https://languagetool.org/download/";

pub const ANNULLATO: &str = "annullato";

// ---------------------------------------------------------------- luoghi e preferenze

/// Dove si cerca. Nelle prove `sistema` è falso: si guarda solo nella cartella di Pecia e in quelle indicate.
#[derive(Clone, Debug)]
pub struct Luoghi {
    /// `Application Support/Pecia/Componenti`
    pub radice: PathBuf,
    /// la cartella dell'utente (per Download, ~/Applications, Steam)
    pub casa: PathBuf,
    /// cercare anche nel resto del Mac (Spotlight, Applicazioni, Homebrew, un LanguageTool acceso)
    pub sistema: bool,
    /// la porta di un server LanguageTool già acceso sul Mac
    pub porta_lt: u16,
    /// controllare la firma dei programmi presi dal browser (nelle prove i programmi finti non sono firmati)
    pub firme: bool,
}

impl Luoghi {
    pub fn di(base: &Path) -> Luoghi {
        Luoghi {
            radice: base.join("Componenti"),
            casa: std::env::var_os("HOME").map(PathBuf::from).unwrap_or_else(std::env::temp_dir),
            // per provare l'app come su un Mac senza componenti: PECIA_COMPONENTI_SOLO_PECIA=1
            sistema: std::env::var_os("PECIA_COMPONENTI_SOLO_PECIA").is_none(),
            porta_lt: 8081,
            firme: true,
        }
    }
    fn preferenze_file(&self) -> PathBuf {
        self.radice.join("componenti.json")
    }
    /// ogni componente ha la sua cartella: due scaricamenti insieme non si toccano
    fn scaricamenti(&self, id: &str) -> PathBuf {
        self.radice.join("Scaricamenti").join(id)
    }
}

/// Le scelte dell'utente per un componente, in `Componenti/componenti.json`.
#[derive(Serialize, Deserialize, Default, Clone, Debug, PartialEq)]
pub struct Pref {
    /// la copia da usare quando ce n'è più d'una (vuoto = la più recente adatta)
    #[serde(default)]
    pub scelto: String,
    /// le copie indicate a mano con «Trova…»
    #[serde(default)]
    pub indicati: Vec<String>,
    /// «Preferisco scaricarlo dal browser»
    #[serde(default)]
    pub browser: bool,
}

pub fn leggi_pref(l: &Luoghi) -> HashMap<String, Pref> {
    // un file mancante o rovinato non blocca mai: si riparte da zero
    std::fs::read(l.preferenze_file()).ok().and_then(|b| serde_json::from_slice(&b).ok()).unwrap_or_default()
}

fn scrivi_pref(l: &Luoghi, p: &HashMap<String, Pref>) -> Result<(), String> {
    let errore = || "Le scelte dei componenti non si possono salvare. Controlla che il disco non sia pieno.".to_string();
    std::fs::create_dir_all(&l.radice).map_err(|_| errore())?;
    let testo = serde_json::to_string_pretty(p).map_err(|_| errore())?;
    std::fs::write(l.preferenze_file(), testo).map_err(|_| errore())
}

fn cambia_pref(l: &Luoghi, id: &str, f: impl FnOnce(&mut Pref)) -> Result<(), String> {
    let mut tutte = leggi_pref(l);
    f(tutte.entry(id.to_string()).or_default());
    scrivi_pref(l, &tutte)
}

// ---------------------------------------------------------------- versioni

/// I numeri della prima versione nel testo: «Blender 5.3.0» → [5, 3, 0]; «LanguageTool-6.6» → [6, 6].
pub fn numeri(testo: &str) -> Option<Vec<u32>> {
    let inizio = testo.find(|c: char| c.is_ascii_digit())?;
    let resto = &testo[inizio..];
    let fine = resto.find(|c: char| !(c.is_ascii_digit() || c == '.')).unwrap_or(resto.len());
    let v: Vec<u32> = resto[..fine].split('.').filter(|p| !p.is_empty()).filter_map(|p| p.parse::<u32>().ok()).collect();
    (!v.is_empty()).then_some(v)
}

pub fn confronta(a: &[u32], b: &[u32]) -> Ordine {
    for i in 0..a.len().max(b.len()) {
        let (x, y) = (a.get(i).copied().unwrap_or(0), b.get(i).copied().unwrap_or(0));
        if x != y {
            return x.cmp(&y);
        }
    }
    Ordine::Equal
}

fn confronta_testi(a: &str, b: &str) -> Ordine {
    confronta(&numeri(a).unwrap_or_default(), &numeri(b).unwrap_or_default())
}

fn almeno(versione: &str, minimo: &[u32]) -> bool {
    numeri(versione).is_some_and(|v| confronta(&v, minimo) != Ordine::Less)
}

/// La versione principale di Java: «25.0.5.1» → 25, «1.8.0_392» → 8.
pub fn java_principale(versione: &str) -> u32 {
    let v = numeri(versione).unwrap_or_default();
    match v.as_slice() {
        [1, x, ..] => *x,
        [x, ..] => *x,
        _ => 0,
    }
}

fn testo_minimo(v: &[u32]) -> String {
    v.iter().map(|n| n.to_string()).collect::<Vec<_>>().join(".")
}

/// Il processore di questo computer, nei nomi dei file di Blender e di Adoptium.
fn processore() -> (&'static str, &'static str) {
    if std::env::consts::ARCH == "aarch64" { ("arm64", "aarch64") } else { ("x64", "x64") }
}

// ---------------------------------------------------------------- stato

/// Una copia trovata di un componente.
#[derive(Serialize, Clone, Debug, PartialEq)]
pub struct Copia {
    /// Blender.app, la cartella di LanguageTool, la cartella di Java (o l'indirizzo di un server acceso)
    pub percorso: String,
    pub versione: String,
    /// dove è stata trovata: pecia, applicazioni, spotlight, steam, homebrew, comando, indicato, in_funzione, sistema
    pub dove: String,
    /// scaricata da Pecia (si può togliere)
    pub di_pecia: bool,
    /// abbastanza recente
    pub adatta: bool,
}

/// Lo stato di un componente, per la scheda.
#[derive(Serialize, Clone, Debug)]
pub struct Stato {
    pub id: String,
    /// trovato · mancante · vecchio · manca_java (LanguageTool c'è ma Java no)
    pub stato: String,
    pub in_uso: Option<Copia>,
    pub copie: Vec<Copia>,
    pub minimo: String,
    pub browser: bool,
    /// un file appena scaricato dal browser, pronto da installare
    pub nei_download: Option<String>,
    /// quanto occupano le copie di Pecia (byte); 0 se non ce ne sono
    pub peso_pecia: u64,
    /// per LanguageTool: lo stato di Java
    pub java: Option<Box<Stato>>,
}

pub fn stato(l: &Luoghi, id: &str) -> Result<Stato, String> {
    let pref = leggi_pref(l);
    match id {
        "blender" => Ok(stato_blender(l, pref.get("blender").cloned().unwrap_or_default())),
        "languagetool" => Ok(stato_lt(l, &pref)),
        _ => Err("Componente sconosciuto.".into()),
    }
}

pub fn tutti(l: &Luoghi) -> Vec<Stato> {
    ["blender", "languagetool"].iter().filter_map(|id| stato(l, id).ok()).collect()
}

/// La copia da usare: quella scelta a mano se c'è ancora ed è adatta, altrimenti la più recente adatta;
/// a parità di versione quella dell'utente (il Blender già in Applicazioni si usa così com'è).
fn in_uso(copie: &[Copia], scelto: &str) -> Option<Copia> {
    if let Some(c) = copie.iter().find(|c| !scelto.is_empty() && c.percorso == scelto && c.adatta) {
        return Some(c.clone());
    }
    copie
        .iter()
        .filter(|c| c.adatta)
        .max_by(|a, b| confronta_testi(&a.versione, &b.versione).then(b.di_pecia.cmp(&a.di_pecia)))
        .cloned()
}

fn riassumi(id: &str, copie: Vec<Copia>, pref: &Pref, minimo: String, peso_pecia: u64) -> Stato {
    let uso = in_uso(&copie, &pref.scelto);
    let stato = if uso.is_some() { "trovato" } else if copie.is_empty() { "mancante" } else { "vecchio" };
    Stato {
        id: id.into(),
        stato: stato.into(),
        in_uso: uso,
        copie,
        minimo,
        browser: pref.browser,
        nei_download: None,
        peso_pecia,
        java: None,
    }
}

/// Aggiunge una copia se non c'è già (lo stesso percorso trovato in due modi conta una volta sola).
fn aggiungi(copie: &mut Vec<Copia>, visti: &mut Vec<PathBuf>, percorso: &Path, versione: String, dove: &str, di_pecia: bool, adatta: bool) {
    let vero = percorso.canonicalize().unwrap_or_else(|_| percorso.to_path_buf());
    let testo = vero.to_string_lossy();
    // i dischi aperti (un .dmg montato) e il Cestino non sono installazioni
    if testo.starts_with("/Volumes/") || testo.contains("/.Trash/") || testo.contains("/.in_corso-") {
        return;
    }
    if visti.contains(&vero) {
        return;
    }
    visti.push(vero.clone());
    copie.push(Copia { percorso: vero.to_string_lossy().into_owned(), versione, dove: dove.into(), di_pecia, adatta });
}

fn sottocartelle(dir: &Path) -> Vec<PathBuf> {
    let mut v: Vec<PathBuf> = std::fs::read_dir(dir)
        .map(|r| r.filter_map(|e| e.ok()).map(|e| e.path()).filter(|p| p.is_dir()).collect())
        .unwrap_or_default();
    v.sort();
    v
}

/// Avvia un programma e aspetta al massimo `limite`: un programma che non risponde non blocca Pecia.
fn esegui_con_limite(mut c: Command, limite: Duration) -> Option<std::process::Output> {
    c.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped());
    let mut figlio = c.spawn().ok()?;
    let inizio = Instant::now();
    loop {
        match figlio.try_wait() {
            Ok(Some(_)) => return figlio.wait_with_output().ok(),
            Ok(None) if inizio.elapsed() < limite => std::thread::sleep(Duration::from_millis(40)),
            _ => {
                let _ = figlio.kill();
                let _ = figlio.wait();
                return None;
            }
        }
    }
}

fn testo_di(o: &std::process::Output) -> String {
    format!("{}{}", String::from_utf8_lossy(&o.stdout), String::from_utf8_lossy(&o.stderr))
}

/// Peso di una cartella in byte (senza seguire i collegamenti).
pub fn peso(p: &Path) -> u64 {
    let Ok(m) = std::fs::symlink_metadata(p) else { return 0 };
    if m.is_dir() {
        std::fs::read_dir(p).map(|r| r.filter_map(|e| e.ok()).map(|e| peso(&e.path())).sum()).unwrap_or(0)
    } else {
        m.len()
    }
}

// ---------------------------------------------------------------- Blender

/// Legge un valore dell'Info.plist di un'app (testo o binario) con lo strumento del Mac.
fn valore_plist(app: &Path, chiave: &str) -> Option<String> {
    let plist = app.join("Contents/Info.plist");
    if !plist.is_file() {
        return None;
    }
    let mut c = Command::new("/usr/bin/plutil");
    c.args(["-extract", chiave, "raw", "-o", "-"]).arg(&plist);
    let o = esegui_con_limite(c, Duration::from_secs(5))?;
    o.status.success().then(|| String::from_utf8_lossy(&o.stdout).trim().to_string()).filter(|s| !s.is_empty())
}

/// Il programma da avviare dentro una copia di Blender.
pub fn eseguibile_blender(percorso: &Path) -> PathBuf {
    if percorso.extension().is_some_and(|e| e == "app") { percorso.join("Contents/MacOS/Blender") } else { percorso.to_path_buf() }
}

/// La versione di un Blender: dall'Info.plist per un'app (istantaneo), chiedendola a Blender per un comando.
/// None se non è Blender.
pub fn versione_blender(percorso: &Path) -> Option<String> {
    if percorso.extension().is_some_and(|e| e == "app") {
        if !eseguibile_blender(percorso).is_file() || valore_plist(percorso, "CFBundleIdentifier").as_deref() != Some(ID_BLENDER) {
            return None;
        }
        return valore_plist(percorso, "CFBundleShortVersionString").filter(|v| numeri(v).is_some());
    }
    if !percorso.is_file() {
        return None;
    }
    let mut c = Command::new(percorso);
    c.arg("--version");
    let o = esegui_con_limite(c, Duration::from_secs(30))?;
    let t = testo_di(&o);
    let riga = t.lines().find(|r| r.trim_start().starts_with("Blender "))?;
    numeri(riga).map(|v| testo_minimo(&v))
}

/// Da un comando `blender` (anche un collegamento di Homebrew) all'app che lo contiene, se c'è.
fn app_del_comando(comando: &Path) -> PathBuf {
    let vero = comando.canonicalize().unwrap_or_else(|_| comando.to_path_buf());
    let mut p = vero.as_path();
    while let Some(su) = p.parent() {
        if p.extension().is_some_and(|e| e == "app") {
            return p.to_path_buf();
        }
        p = su;
    }
    vero
}

fn nel_path(nome: &str) -> Vec<PathBuf> {
    let mut dirs: Vec<PathBuf> = std::env::var_os("PATH").map(|p| std::env::split_paths(&p).collect()).unwrap_or_default();
    // un'app aperta dal Finder ha un PATH minimo: si aggiungono i posti di Homebrew
    for d in ["/opt/homebrew/bin", "/usr/local/bin"] {
        if !dirs.contains(&PathBuf::from(d)) {
            dirs.push(PathBuf::from(d));
        }
    }
    dirs.into_iter().map(|d| d.join(nome)).filter(|p| p.is_file()).collect()
}

fn spotlight(id_app: &str) -> Vec<PathBuf> {
    let mut c = Command::new("/usr/bin/mdfind");
    c.arg(format!("kMDItemCFBundleIdentifier == '{id_app}'"));
    esegui_con_limite(c, Duration::from_secs(5))
        .map(|o| String::from_utf8_lossy(&o.stdout).lines().filter(|r| !r.trim().is_empty()).map(PathBuf::from).collect())
        .unwrap_or_default()
}

pub fn copie_blender(l: &Luoghi, pref: &Pref) -> Vec<Copia> {
    let mut candidati: Vec<(PathBuf, &str, bool)> = Vec::new();
    for d in sottocartelle(&l.radice.join("Blender")) {
        if d.extension().is_some_and(|e| e == "app") {
            candidati.push((d, "pecia", true));
        }
    }
    for p in &pref.indicati {
        candidati.push((PathBuf::from(p), "indicato", false));
    }
    if l.sistema && cfg!(target_os = "macos") {
        for dir in [PathBuf::from("/Applications"), l.casa.join("Applications")] {
            for d in sottocartelle(&dir) {
                let nome = d.file_name().map(|n| n.to_string_lossy().to_lowercase()).unwrap_or_default();
                if nome.starts_with("blender") && nome.ends_with(".app") {
                    candidati.push((d, "applicazioni", false));
                }
            }
        }
        candidati.push((l.casa.join("Library/Application Support/Steam/steamapps/common/Blender/Blender.app"), "steam", false));
        for p in spotlight(ID_BLENDER) {
            candidati.push((p, "spotlight", false));
        }
        for p in nel_path("blender") {
            let dove = if p.starts_with("/opt/homebrew") || p.starts_with("/usr/local") { "homebrew" } else { "comando" };
            candidati.push((app_del_comando(&p), dove, false));
        }
    } else if l.sistema {
        for p in nel_path("blender") {
            candidati.push((p, "comando", false));
        }
    }
    let mut copie = Vec::new();
    let mut visti = Vec::new();
    for (p, dove, di_pecia) in candidati {
        if !p.exists() {
            continue;
        }
        let vero = p.canonicalize().unwrap_or_else(|_| p.clone());
        if visti.contains(&vero) {
            continue;
        }
        if let Some(v) = versione_blender(&p) {
            let adatta = almeno(&v, BLENDER_MINIMO);
            aggiungi(&mut copie, &mut visti, &p, v, dove, di_pecia, adatta);
        }
    }
    copie
}

fn stato_blender(l: &Luoghi, pref: Pref) -> Stato {
    let copie = copie_blender(l, &pref);
    let pesa = peso(&l.radice.join("Blender"));
    let mut s = riassumi("blender", copie, &pref, testo_minimo(BLENDER_MINIMO), pesa);
    if pref.browser && s.stato != "trovato" {
        s.nei_download = senza_attese(l.casa.join("Downloads"), blender_nei_download);
    }
    s
}

/// Il Blender da usare negli strumenti (il programma dentro l'app), se c'è.
pub fn blender_in_uso(l: &Luoghi) -> Option<PathBuf> {
    let pref = leggi_pref(l).get("blender").cloned().unwrap_or_default();
    in_uso(&copie_blender(l, &pref), &pref.scelto).map(|c| eseguibile_blender(Path::new(&c.percorso)))
}

/// Il .dmg di Blender più recente nei Download, giusto per questo processore.
fn blender_nei_download(download: &Path) -> Option<PathBuf> {
    let (arch, _) = processore();
    let fine = format!("-macos-{arch}.dmg");
    file_in(download)
        .into_iter()
        .filter(|p| {
            let n = nome_di(p).to_lowercase();
            n.starts_with("blender-") && n.ends_with(&fine)
        })
        .max_by(|a, b| confronta_testi(&nome_di(a), &nome_di(b)))
}

/// Cerca nei Download senza mai fermare la scheda. macOS protegge quella cartella: la prima volta chiede
/// il permesso e la lettura resta ferma finché l'utente non risponde. Dopo un attimo si va avanti senza;
/// quando l'utente ha risposto e torna su Pecia, il ricontrollo trova il file.
fn senza_attese(download: PathBuf, cerca: fn(&Path) -> Option<PathBuf>) -> Option<String> {
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(cerca(&download));
    });
    rx.recv_timeout(Duration::from_millis(1500)).ok().flatten().map(|p| p.to_string_lossy().into_owned())
}

fn file_in(dir: &Path) -> Vec<PathBuf> {
    std::fs::read_dir(dir).map(|r| r.filter_map(|e| e.ok()).map(|e| e.path()).collect()).unwrap_or_default()
}

fn nome_di(p: &Path) -> String {
    p.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default()
}

// ---------------------------------------------------------------- Java

/// La versione di un Java dalla sua cartella (il file `release`, senza avviarlo). None se non è un Java.
pub fn versione_java(home: &Path) -> Option<String> {
    let java = home.join("bin").join(if cfg!(windows) { "java.exe" } else { "java" });
    if !java.is_file() {
        return None;
    }
    let testo = std::fs::read_to_string(home.join("release")).ok()?;
    let riga = testo.lines().find(|r| r.starts_with("JAVA_VERSION="))?;
    let v = riga.trim_start_matches("JAVA_VERSION=").trim_matches('"').trim().to_string();
    (java_principale(&v) > 0).then_some(v)
}

/// Le cartelle «Home» di Java dentro una cartella (il formato del Mac `…/Contents/Home` o quello semplice).
fn java_dentro(dir: &Path) -> Vec<PathBuf> {
    let mut v = Vec::new();
    for d in sottocartelle(dir) {
        for home in [d.join("Contents/Home"), d.clone()] {
            if home.join("release").is_file() {
                v.push(home);
                break;
            }
        }
    }
    v
}

pub fn copie_java(l: &Luoghi) -> Vec<Copia> {
    let mut candidati: Vec<(PathBuf, &str, bool)> = Vec::new();
    for h in java_dentro(&l.radice.join("Java")) {
        candidati.push((h, "pecia", true));
    }
    if l.sistema {
        if let Some(h) = std::env::var_os("JAVA_HOME") {
            candidati.push((PathBuf::from(h), "sistema", false));
        }
        for dir in [PathBuf::from("/Library/Java/JavaVirtualMachines"), l.casa.join("Library/Java/JavaVirtualMachines")] {
            for h in java_dentro(&dir) {
                candidati.push((h, "sistema", false));
            }
        }
        // Homebrew tiene Java fuori dal posto dove il Mac lo cerca: il comando «java» dice che non c'è
        for base in ["/opt/homebrew/opt", "/usr/local/opt"] {
            for d in sottocartelle(Path::new(base)) {
                if nome_di(&d).starts_with("openjdk") {
                    candidati.push((d.join("libexec/openjdk.jdk/Contents/Home"), "homebrew", false));
                }
            }
        }
        for p in nel_path("java") {
            let vero = p.canonicalize().unwrap_or(p);
            if let Some(home) = vero.parent().and_then(|b| b.parent()) {
                candidati.push((home.to_path_buf(), "sistema", false));
            }
        }
    }
    let mut copie = Vec::new();
    let mut visti = Vec::new();
    for (p, dove, di_pecia) in candidati {
        if let Some(v) = versione_java(&p) {
            let adatta = java_principale(&v) >= JAVA_MINIMO;
            aggiungi(&mut copie, &mut visti, &p, v, dove, di_pecia, adatta);
        }
    }
    copie
}

fn stato_java(l: &Luoghi, pref: &Pref) -> Stato {
    let copie = copie_java(l);
    let mut s = riassumi("java", copie, pref, JAVA_MINIMO.to_string(), peso(&l.radice.join("Java")));
    if pref.browser && s.stato != "trovato" {
        s.nei_download = senza_attese(l.casa.join("Downloads"), java_nei_download);
    }
    s
}

/// Il Java di Adoptium (Temurin) più recente nei Download: l'archivio .tar.gz o il pacchetto .pkg.
fn java_nei_download(download: &Path) -> Option<PathBuf> {
    let (_, arch) = processore();
    file_in(download)
        .into_iter()
        .filter(|p| {
            let n = nome_di(p);
            n.starts_with("OpenJDK")
                && (n.contains(&format!("_{arch}_mac_")))
                && (n.ends_with(".tar.gz") || n.ends_with(".pkg"))
                && java_principale(n.trim_start_matches("OpenJDK")) >= JAVA_MINIMO
        })
        .max_by(|a, b| confronta_testi(&nome_di(a), &nome_di(b)))
}

// ---------------------------------------------------------------- LanguageTool

/// La versione di una cartella di LanguageTool: dal nome («LanguageTool-6.6», «LanguageTool-6.8-SNAPSHOT»),
/// altrimenti dal manifesto del programma. None se non è LanguageTool.
pub fn versione_lt(dir: &Path) -> Option<String> {
    if !dir.join("languagetool-server.jar").is_file() {
        return None;
    }
    let nome = nome_di(dir);
    if nome.to_lowercase().starts_with("languagetool") {
        if let Some(v) = numeri(&nome) {
            return Some(testo_minimo(&v));
        }
    }
    let mut c = Command::new("unzip");
    c.args(["-p"]).arg(dir.join("languagetool-server.jar")).arg("META-INF/MANIFEST.MF");
    let o = esegui_con_limite(c, Duration::from_secs(10))?;
    let t = String::from_utf8_lossy(&o.stdout).into_owned();
    t.lines()
        .find(|r| r.starts_with("Implementation-Version:"))
        .and_then(numeri)
        .map(|v| testo_minimo(&v))
        .or_else(|| Some("?".into()))
}

/// La cartella di LanguageTool dentro una cartella (direttamente o un livello sotto).
fn lt_dentro(dir: &Path) -> Option<PathBuf> {
    if dir.join("languagetool-server.jar").is_file() {
        return Some(dir.to_path_buf());
    }
    sottocartelle(dir).into_iter().find(|d| d.join("languagetool-server.jar").is_file())
}

/// Un server LanguageTool già acceso su questo Mac (solo il Mac stesso, mai la rete): la sua versione.
fn lt_in_funzione(porta: u16) -> Option<String> {
    use std::net::{SocketAddr, TcpStream};
    let indirizzo = SocketAddr::from(([127, 0, 0, 1], porta));
    let mut s = TcpStream::connect_timeout(&indirizzo, Duration::from_millis(250)).ok()?;
    let _ = s.set_read_timeout(Some(Duration::from_secs(3)));
    let corpo = "language=en-US&text=Hi";
    let richiesta = format!(
        "POST /v2/check HTTP/1.0\r\nHost: localhost\r\nContent-Type: application/x-www-form-urlencoded\r\nContent-Length: {}\r\n\r\n{corpo}",
        corpo.len()
    );
    s.write_all(richiesta.as_bytes()).ok()?;
    let mut risposta = String::new();
    let _ = s.take(1 << 20).read_to_string(&mut risposta);
    let json = risposta.split("\r\n\r\n").nth(1)?;
    let v: serde_json::Value = serde_json::from_str(json).ok()?;
    if v["software"]["name"].as_str()? != "LanguageTool" {
        return None;
    }
    Some(v["software"]["version"].as_str().unwrap_or("?").to_string())
}

pub fn copie_lt(l: &Luoghi, pref: &Pref) -> Vec<Copia> {
    let mut copie = Vec::new();
    let mut visti = Vec::new();
    if l.sistema || l.porta_lt != 8081 {
        if let Some(v) = lt_in_funzione(l.porta_lt) {
            let adatta = v == "?" || almeno(&v, LT_MINIMO);
            copie.push(Copia { percorso: format!("http://localhost:{}", l.porta_lt), versione: v, dove: "in_funzione".into(), di_pecia: false, adatta });
        }
    }
    let mut candidati: Vec<(PathBuf, &str, bool)> = Vec::new();
    if let Some(d) = lt_dentro(&l.radice.join("LanguageTool")) {
        candidati.push((d, "pecia", true));
    }
    for p in &pref.indicati {
        candidati.push((PathBuf::from(p), "indicato", false));
    }
    if l.sistema {
        for d in ["/opt/homebrew/opt/languagetool/libexec", "/usr/local/opt/languagetool/libexec"] {
            candidati.push((PathBuf::from(d), "homebrew", false));
        }
    }
    for (p, dove, di_pecia) in candidati {
        if let Some(v) = versione_lt(&p) {
            let adatta = v == "?" || almeno(&v, LT_MINIMO);
            aggiungi(&mut copie, &mut visti, &p, v, dove, di_pecia, adatta);
        }
    }
    copie
}

fn stato_lt(l: &Luoghi, pref: &HashMap<String, Pref>) -> Stato {
    let p = pref.get("languagetool").cloned().unwrap_or_default();
    let copie = copie_lt(l, &p);
    let pesa = peso(&l.radice.join("LanguageTool")) + peso(&l.radice.join("Java"));
    let mut s = riassumi("languagetool", copie, &p, testo_minimo(LT_MINIMO), pesa);
    // la preferenza «dal browser» di LanguageTool vale anche per il suo Java
    let java = stato_java(l, &Pref { browser: p.browser, ..pref.get("java").cloned().unwrap_or_default() });
    let acceso = s.in_uso.as_ref().is_some_and(|c| c.dove == "in_funzione");
    if s.stato == "trovato" && !acceso && java.stato != "trovato" {
        s.stato = "manca_java".into();
    }
    if p.browser && (s.stato == "mancante" || s.stato == "vecchio") {
        s.nei_download = senza_attese(l.casa.join("Downloads"), lt_nei_download);
    }
    s.java = Some(Box::new(java));
    s
}

/// LanguageTool nei Download: lo zip ufficiale o la cartella già aperta dal browser.
fn lt_nei_download(download: &Path) -> Option<PathBuf> {
    file_in(download)
        .into_iter()
        .filter(|p| {
            let n = nome_di(p).to_lowercase();
            (n.starts_with("languagetool-") && n.ends_with(".zip") && !n.contains("oxt"))
                || (p.is_dir() && n.starts_with("languagetool") && lt_dentro(p).is_some())
        })
        .max_by(|a, b| confronta_testi(&nome_di(a), &nome_di(b)))
}

/// Il comando per avviare LanguageTool (per gli strumenti che lo useranno e per la prova dopo l'installazione).
pub fn prova_lt(lt: &Path, java_home: &Path) -> Result<String, String> {
    let mut c = Command::new(java_home.join("bin/java"));
    c.arg("-jar").arg(lt.join("languagetool-commandline.jar")).arg("--version");
    let o = esegui_con_limite(c, Duration::from_secs(90))
        .ok_or("LanguageTool non ha risposto in tempo con questo Java.")?;
    let t = testo_di(&o);
    t.lines()
        .find(|r| r.contains("LanguageTool version"))
        .and_then(|r| numeri(r.split("version").nth(1).unwrap_or("")))
        .map(|v| testo_minimo(&v))
        .ok_or_else(|| "LanguageTool non parte con questo Java: prova «Controlla di nuovo» o scaricalo di nuovo.".into())
}

// ---------------------------------------------------------------- Trova… e scelte

/// L'utente indica a mano una copia (Blender.app o la cartella di LanguageTool): si controlla che sia davvero quella.
pub fn indica(l: &Luoghi, id: &str, percorso: &str) -> Result<Stato, String> {
    let p = PathBuf::from(percorso);
    let scelto = match id {
        "blender" => {
            // anche il programma dentro l'app, o un collegamento al comando
            let app = if p.extension().is_some_and(|e| e == "app") { p.clone() } else { app_del_comando(&p) };
            let v = versione_blender(&app).ok_or(
                "Questo non è Blender. Scegli Blender.app (di solito nella cartella Applicazioni).",
            )?;
            if !almeno(&v, BLENDER_MINIMO) {
                return Err(format!(
                    "Questo Blender è la versione {v}: Pecia ha bisogno almeno della {}. Scarica l'ultima con «Scarica e installa».",
                    testo_minimo(BLENDER_MINIMO)
                ));
            }
            app
        }
        "languagetool" => {
            let dir = if p.is_file() { p.parent().map(Path::to_path_buf).unwrap_or_default() } else { p.clone() };
            let dir = lt_dentro(&dir).ok_or(
                "In questa cartella non c'è LanguageTool: scegli la cartella che contiene «languagetool-server.jar».",
            )?;
            let v = versione_lt(&dir).unwrap_or_default();
            if v != "?" && !almeno(&v, LT_MINIMO) {
                return Err(format!(
                    "Questo LanguageTool è la versione {v}: Pecia ha bisogno almeno della {}.",
                    testo_minimo(LT_MINIMO)
                ));
            }
            dir
        }
        _ => return Err("Componente sconosciuto.".into()),
    };
    let vero = scelto.canonicalize().unwrap_or(scelto).to_string_lossy().into_owned();
    cambia_pref(l, id, |p| {
        if !p.indicati.contains(&vero) {
            p.indicati.push(vero.clone());
        }
        p.scelto = vero.clone();
    })?;
    stato(l, id)
}

/// Sceglie quale copia usare tra quelle trovate.
pub fn scegli(l: &Luoghi, id: &str, percorso: &str) -> Result<Stato, String> {
    let s = stato(l, id)?;
    if !percorso.is_empty() && !s.copie.iter().any(|c| c.percorso == percorso && c.adatta) {
        return Err("Questa copia non c'è più o è troppo vecchia: premi «Controlla di nuovo».".into());
    }
    cambia_pref(l, id, |p| p.scelto = percorso.to_string())?;
    stato(l, id)
}

pub fn browser(l: &Luoghi, id: &str, si: bool) -> Result<Stato, String> {
    cambia_pref(l, id, |p| p.browser = si)?;
    stato(l, id)
}

/// Le pagine ufficiali da aprire nel browser (per LanguageTool anche quella di Java, se manca).
pub fn pagine(l: &Luoghi, id: &str) -> Vec<String> {
    match id {
        "blender" => vec![PAGINA_BLENDER.into()],
        "languagetool" => {
            let mut v = Vec::new();
            let s = stato(l, id).ok();
            if s.as_ref().is_none_or(|s| s.stato != "manca_java") {
                v.push(PAGINA_LT.into());
            }
            if s.as_ref().and_then(|s| s.java.as_ref()).is_none_or(|j| j.stato != "trovato") {
                let (_, arch) = processore();
                v.push(format!("https://adoptium.net/temurin/releases/?os=mac&arch={arch}&package=jre"));
            }
            v
        }
        _ => vec![],
    }
}

/// «Togli»: le copie di Pecia vanno nel Cestino (mai quelle dell'utente).
pub fn togli(l: &Luoghi, id: &str) -> Result<Stato, String> {
    let cartelle: Vec<PathBuf> = match id {
        "blender" => vec![l.radice.join("Blender")],
        "languagetool" => vec![l.radice.join("LanguageTool"), l.radice.join("Java")],
        _ => return Err("Componente sconosciuto.".into()),
    };
    for c in cartelle.iter().filter(|c| c.exists()) {
        nel_cestino(c)?;
    }
    // se era scelta una copia di Pecia, si torna alla scelta automatica
    let radice = l.radice.to_string_lossy().into_owned();
    cambia_pref(l, id, |p| {
        if p.scelto.starts_with(&radice) {
            p.scelto.clear();
        }
    })?;
    stato(l, id)
}

fn nel_cestino(p: &Path) -> Result<(), String> {
    trash::delete(p).map_err(|_| {
        format!("«{}» non si può spostare nel Cestino. Riprova, o trascinala tu nel Cestino dal Finder.", nome_di(p))
    })
}

// ---------------------------------------------------------------- scaricare: la rete solo da qui in giù

/// Un file da scaricare.
#[derive(Clone, Debug, PartialEq)]
pub struct Pezzo {
    /// blender, languagetool, java
    pub cosa: String,
    /// il nome da mostrare («Blender 5.3.0»)
    pub titolo: String,
    pub nome_file: String,
    pub url: String,
    pub sha256: String,
    pub byte: u64,
}

/// A che punto è un lavoro, per la barra.
#[derive(Serialize, Clone, Debug, Default)]
pub struct Avanzamento {
    pub id: String,
    /// cerco · scarico · attesa_rete · controllo · installo · fine · errore · annullato
    pub fase: String,
    pub fatti: u64,
    pub totale: u64,
    /// cosa si sta scaricando («Java 25.0.5»)
    pub cosa: String,
    pub messaggio: String,
}

/// Un lavoro in corso: si può annullare da un altro filo.
#[derive(Default)]
pub struct Lavoro {
    annulla: AtomicBool,
    figlio: Mutex<Option<Child>>,
}

impl Lavoro {
    pub fn annulla(&self) {
        self.annulla.store(true, Ordering::SeqCst);
        if let Some(f) = self.figlio.lock().ok().as_deref_mut().and_then(|f| f.as_mut()) {
            let _ = f.kill();
        }
    }
    /// Pecia si chiude: si ferma lo scaricamento senza cancellare niente, così la prossima volta riprende
    pub fn ferma(&self) {
        if let Some(f) = self.figlio.lock().ok().as_deref_mut().and_then(|f| f.as_mut()) {
            let _ = f.kill();
        }
    }
    fn annullato(&self) -> bool {
        self.annulla.load(Ordering::SeqCst)
    }
    fn controlla(&self) -> Result<(), String> {
        if self.annullato() { Err(ANNULLATO.into()) } else { Ok(()) }
    }
    /// aspetta un po' senza smettere di ascoltare «Annulla»
    fn pausa(&self, d: Duration) -> Result<(), String> {
        let fine = Instant::now() + d;
        while Instant::now() < fine {
            self.controlla()?;
            std::thread::sleep(Duration::from_millis(100));
        }
        Ok(())
    }
}

/// I lavori in corso, uno per componente.
#[derive(Default)]
pub struct Lavori {
    pub attivi: Mutex<HashMap<String, (Arc<Lavoro>, Avanzamento)>>,
}

const SENZA_RETE: &str = "Il sito ufficiale non risponde. Controlla la connessione a Internet e riprova.";

/// Scarica un testo breve (elenchi, impronte) da un sito ufficiale. Solo https.
fn testo_in_rete(url: &str) -> Result<String, String> {
    let mut c = Command::new("curl");
    c.args(["-sSL", "--fail", "--proto", "=https", "--proto-redir", "=https", "--max-time", "40", url]);
    let o = esegui_con_limite(c, Duration::from_secs(45)).ok_or(SENZA_RETE)?;
    if !o.status.success() {
        return Err(SENZA_RETE.into());
    }
    Ok(String::from_utf8_lossy(&o.stdout).into_owned())
}

/// Quanti byte pesa un file in rete (dall'intestazione, senza scaricarlo).
fn byte_in_rete(url: &str) -> u64 {
    let mut c = Command::new("curl");
    c.args(["-sSIL", "--fail", "--proto", "=https", "--proto-redir", "=https", "--max-time", "40", url]);
    esegui_con_limite(c, Duration::from_secs(45))
        .map(|o| {
            String::from_utf8_lossy(&o.stdout)
                .lines()
                .filter_map(|r| {
                    let (k, v) = r.split_once(':')?;
                    (k.trim().eq_ignore_ascii_case("content-length")).then(|| v.trim().parse::<u64>().ok()).flatten()
                })
                .last()
                .unwrap_or(0)
        })
        .unwrap_or(0)
}

/// Tutti i valori di `href="…"` di un elenco di file.
fn collegamenti(html: &str) -> Vec<String> {
    html.split("href=\"").skip(1).filter_map(|p| p.split('"').next()).map(String::from).collect()
}

/// L'ultimo Blender stabile per questo Mac dall'elenco ufficiale: la versione più alta che ha il file
/// per questo processore (Blender 5 non c'è più per i Mac Intel: per quelli si ferma da solo alla 4.5).
pub fn piano_blender(rete: &dyn Fn(&str) -> Result<String, String>) -> Result<Pezzo, String> {
    let base = "https://download.blender.org/release/";
    let (arch, _) = processore();
    let mut serie: Vec<String> = collegamenti(&rete(base)?)
        .into_iter()
        .filter(|h| h.starts_with("Blender") && h.ends_with('/') && numeri(h).is_some_and(|v| v.len() == 2))
        .collect();
    serie.sort_by(|a, b| confronta_testi(b, a));
    for s in serie.iter().take(4) {
        let dir = format!("{base}{s}");
        let fine = format!("-macos-{arch}.dmg");
        let file = collegamenti(&rete(&dir)?)
            .into_iter()
            .filter(|h| h.starts_with("blender-") && h.ends_with(&fine) && !h.contains('/'))
            .max_by(|a, b| confronta_testi(a, b));
        let Some(file) = file else { continue };
        let versione = numeri(&file).map(|v| testo_minimo(&v)).unwrap_or_default();
        let impronte = rete(&format!("{dir}blender-{versione}.sha256"))?;
        let sha = impronta_per(&impronte, &file).ok_or("Blender non pubblica l'impronta di questo file: download annullato.")?;
        return Ok(Pezzo {
            cosa: "blender".into(),
            titolo: format!("Blender {versione}"),
            url: format!("{dir}{file}"),
            nome_file: file,
            sha256: sha,
            byte: 0,
        });
    }
    Err("Sul sito ufficiale non c'è un Blender per questo Mac.".into())
}

/// Da un file di impronte («<sha256>  <nome>» per riga) quella del file.
fn impronta_per(testo: &str, nome: &str) -> Option<String> {
    testo.lines().find_map(|r| {
        let mut parti = r.split_whitespace();
        let h = parti.next()?;
        let n = parti.next()?.trim_start_matches('*');
        (n == nome && h.len() == 64 && h.chars().all(|c| c.is_ascii_hexdigit())).then(|| h.to_lowercase())
    })
}

/// L'ultimo LanguageTool stabile, come lo pubblica il progetto su Maven Central (con l'impronta):
/// il sito offre lo stesso pacchetto ma senza impronta.
pub fn piano_lt(rete: &dyn Fn(&str) -> Result<String, String>) -> Result<Pezzo, String> {
    let base = "https://repo1.maven.org/maven2/org/languagetool/languagetool-standalone/";
    let meta = rete(&format!("{base}maven-metadata.xml"))?;
    let versione = meta
        .split("<release>")
        .nth(1)
        .and_then(|r| r.split("</release>").next())
        .map(str::trim)
        .filter(|v| numeri(v).is_some() && !v.contains("SNAPSHOT"))
        .ok_or("L'ultima versione di LanguageTool non si legge. Riprova più tardi.")?
        .to_string();
    let file = format!("languagetool-standalone-{versione}.zip");
    let url = format!("{base}{versione}/{file}");
    let sha = rete(&format!("{url}.sha256"))?.split_whitespace().next().unwrap_or("").to_lowercase();
    if sha.len() != 64 || !sha.chars().all(|c| c.is_ascii_hexdigit()) {
        return Err("LanguageTool non pubblica l'impronta di questo file: download annullato.".into());
    }
    Ok(Pezzo { cosa: "languagetool".into(), titolo: format!("LanguageTool {versione}"), nome_file: file, url, sha256: sha, byte: 0 })
}

/// L'ultima Java a supporto lungo (LTS) di Eclipse Temurin, solo il necessario per far girare (JRE), dall'API di Adoptium.
pub fn piano_java(rete: &dyn Fn(&str) -> Result<String, String>) -> Result<Pezzo, String> {
    let info: serde_json::Value = serde_json::from_str(&rete("https://api.adoptium.net/v3/info/available_releases")?)
        .map_err(|_| "Le versioni di Java non si leggono. Riprova più tardi.".to_string())?;
    let lts = info["most_recent_lts"].as_u64().filter(|v| *v >= JAVA_MINIMO as u64).unwrap_or(21);
    let (_, arch) = processore();
    let url = format!(
        "https://api.adoptium.net/v3/assets/latest/{lts}/hotspot?architecture={arch}&image_type=jre&os=mac&vendor=eclipse"
    );
    let elenco: serde_json::Value = serde_json::from_str(&rete(&url)?).map_err(|_| "Le versioni di Java non si leggono. Riprova più tardi.".to_string())?;
    let a = elenco.get(0).ok_or("Adoptium non ha Java per questo Mac.")?;
    let pacchetto = &a["binary"]["package"];
    let link = pacchetto["link"].as_str().unwrap_or("").to_string();
    let nome = pacchetto["name"].as_str().unwrap_or("").to_string();
    let sha = pacchetto["checksum"].as_str().unwrap_or("").to_lowercase();
    // solo dai posti ufficiali di Adoptium, solo archivi .tar.gz
    let ufficiale = link.starts_with("https://github.com/adoptium/") || link.starts_with("https://api.adoptium.net/");
    if !ufficiale || !nome.ends_with(".tar.gz") || nome.contains('/') || sha.len() != 64 {
        return Err("Risposta inattesa da Adoptium: Java non è stato scaricato. Riprova più tardi.".into());
    }
    let versione = a["version"]["openjdk_version"].as_str().or(a["version"]["semver"].as_str()).unwrap_or("").to_string();
    let corta = numeri(&versione).map(|v| testo_minimo(&v[..v.len().min(3)])).unwrap_or(lts.to_string());
    Ok(Pezzo {
        cosa: "java".into(),
        titolo: format!("Java {corta}"),
        nome_file: nome,
        url: link,
        sha256: sha,
        byte: pacchetto["size"].as_u64().unwrap_or(0),
    })
}

/// Spazio libero sul disco di una cartella, in byte.
fn spazio_libero(dir: &Path) -> Option<u64> {
    let mut c = Command::new("df");
    c.arg("-Pk").arg(dir);
    let o = esegui_con_limite(c, Duration::from_secs(5))?;
    let t = String::from_utf8_lossy(&o.stdout).into_owned();
    let riga = t.lines().nth(1)?;
    riga.split_whitespace().nth(3)?.parse::<u64>().ok().map(|k| k * 1024)
}

/// Quanto spazio serve per scaricare e installare (archivio + programma aperto).
fn spazio_per(p: &Pezzo) -> u64 {
    let volte = match p.cosa.as_str() {
        "blender" => 3.8,
        "java" => 4.0,
        _ => 2.6,
    };
    (p.byte as f64 * volte) as u64
}

pub fn mb(byte: u64) -> String {
    if byte >= 1_000_000_000 { format!("{:.1} GB", byte as f64 / 1e9).replace('.', ",") } else { format!("{} MB", byte / 1_000_000) }
}

/// Scarica un file, riprendendo da dove era se la rete cade (anche dopo aver chiuso Pecia).
/// `avanza(byte di questo file, in attesa della rete)`.
fn scarica_file(p: &Pezzo, dest: &Path, lavoro: &Lavoro, avanza: &dyn Fn(u64, bool)) -> Result<(), String> {
    let dimensione = |f: &Path| std::fs::metadata(f).map(|m| m.len()).unwrap_or(0);
    let mut ultimo_passo = Instant::now();
    let mut errori_sito = 0;
    loop {
        lavoro.controlla()?;
        let prima = dimensione(dest);
        if p.byte > 0 && prima >= p.byte {
            return Ok(());
        }
        let mut c = Command::new("curl");
        c.args([
            "-sS", "-L", "--fail", "--proto", "=https", "--proto-redir", "=https", "--connect-timeout", "15",
            // se per 30 secondi arriva meno di 1 KB al secondo, la rete è caduta: si riprova
            "--speed-limit", "1024", "--speed-time", "30", "-C", "-", "-o",
        ])
        .arg(dest)
        .arg(&p.url)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());
        let figlio = c.spawn().map_err(|_| "Lo scaricamento non parte su questo Mac. Scarica dal browser.".to_string())?;
        *lavoro.figlio.lock().map_err(|_| ANNULLATO.to_string())? = Some(figlio);
        let esito = loop {
            let stato = {
                let mut g = lavoro.figlio.lock().map_err(|_| ANNULLATO.to_string())?;
                match g.as_mut() {
                    Some(f) => f.try_wait().ok().flatten(),
                    None => None,
                }
            };
            if let Some(s) = stato {
                break s;
            }
            if lavoro.annullato() {
                if let Some(mut f) = lavoro.figlio.lock().ok().and_then(|mut g| g.take()) {
                    let _ = f.kill();
                    let _ = f.wait();
                }
                return Err(ANNULLATO.into());
            }
            avanza(dimensione(dest), false);
            std::thread::sleep(Duration::from_millis(250));
        };
        if let Ok(mut g) = lavoro.figlio.lock() {
            *g = None;
        }
        lavoro.controlla()?;
        let dopo = dimensione(dest);
        avanza(dopo, false);
        if esito.success() && (p.byte == 0 || dopo >= p.byte) {
            return Ok(());
        }
        if dopo > prima {
            ultimo_passo = Instant::now();
        }
        // 22: il sito risponde con un errore (file sparito): inutile insistere a lungo
        if esito.code() == Some(22) && dopo == prima {
            errori_sito += 1;
            if errori_sito >= 3 {
                return Err("Il sito ufficiale non dà più questo file. Riprova più tardi o scaricalo dal browser.".into());
            }
        }
        if ultimo_passo.elapsed() > Duration::from_secs(15 * 60) {
            return Err("La rete non risponde da un quarto d'ora: scaricamento fermato. Premi di nuovo «Scarica e installa»: riprende da dove era.".into());
        }
        avanza(dopo, true);
        lavoro.pausa(Duration::from_secs(4))?;
    }
}

/// L'impronta sha256 di un file.
pub fn sha256_di(f: &Path, lavoro: &Lavoro) -> Result<String, String> {
    let mut file = std::fs::File::open(f).map_err(|_| "Il file scaricato non si legge. Scaricalo di nuovo.".to_string())?;
    let mut h = Sha256::new();
    let mut buf = vec![0u8; 1 << 20];
    loop {
        lavoro.controlla()?;
        let n = file.read(&mut buf).map_err(|_| "Il file scaricato non si legge. Scaricalo di nuovo.".to_string())?;
        if n == 0 {
            break;
        }
        h.update(&buf[..n]);
    }
    Ok(h.finalize().iter().map(|b| format!("{b:02x}")).collect())
}

// ---------------------------------------------------------------- installare

/// Una cartella di lavoro nuova dentro Componenti: tutto si prepara qui e si sposta al posto giusto solo alla fine,
/// così un'installazione interrotta non lascia mai un componente a metà.
fn cartella_in_corso(l: &Luoghi, id: &str) -> Result<PathBuf, String> {
    let c = l.radice.join(format!(".in_corso-{id}"));
    if c.exists() {
        staccai_dischi(&c);
        let _ = std::fs::remove_dir_all(&c);
    }
    std::fs::create_dir_all(&c).map_err(|_| "La cartella dei componenti non si può scrivere. Controlla lo spazio sul disco.".to_string())?;
    Ok(c)
}

/// Se un'installazione di prima si è interrotta con un disco ancora aperto, lo chiude.
fn staccai_dischi(c: &Path) {
    let disco = c.join("disco");
    if disco.is_dir() && cfg!(target_os = "macos") {
        let mut d = Command::new("/usr/bin/hdiutil");
        d.args(["detach", "-force"]).arg(&disco);
        let _ = esegui_con_limite(d, Duration::from_secs(30));
    }
}

/// Mette la cartella preparata al posto di quella di prima (che va nel Cestino).
fn sostituisci(pronta: &Path, finale: &Path) -> Result<(), String> {
    if finale.exists() {
        nel_cestino(finale)?;
    }
    std::fs::rename(pronta, finale).map_err(|_| "Il componente non si può installare. Riprova.".to_string())
}

fn comando_ok(mut c: Command, limite: Duration) -> bool {
    c.stdin(Stdio::null());
    esegui_con_limite(c, limite).is_some_and(|o| o.status.success())
}

/// Chi ha firmato un programma del Mac (la «squadra» di Apple): per i file presi dal browser.
fn firma_di(p: &Path) -> Option<String> {
    let mut c = Command::new("/usr/bin/codesign");
    c.arg("-dv").arg(p);
    let o = esegui_con_limite(c, Duration::from_secs(30))?;
    // «not set»: firma fatta in casa, non di uno sviluppatore riconosciuto da Apple
    testo_di(&o)
        .lines()
        .find_map(|r| r.strip_prefix("TeamIdentifier=").map(|s| s.trim().to_string()))
        .filter(|t| !t.is_empty() && t != "not set")
}

/// Blender da un .dmg: si apre senza mostrarlo, si copia Blender.app nella cartella di Pecia, si chiude.
pub fn installa_blender(l: &Luoghi, dmg: &Path, controlla_firma: bool, lavoro: &Lavoro) -> Result<String, String> {
    let tmp = cartella_in_corso(l, "blender")?;
    let disco = tmp.join("disco");
    let pronta = tmp.join("pronta");
    std::fs::create_dir_all(&pronta).map_err(|_| "La cartella dei componenti non si può scrivere. Controlla lo spazio sul disco.".to_string())?;
    let errore_disco = "Il file di Blender (.dmg) non si apre: forse è rovinato. Cancellalo e scaricalo di nuovo.";
    let mut c = Command::new("/usr/bin/hdiutil");
    c.args(["attach", "-nobrowse", "-readonly", "-noautoopen", "-mountpoint"]).arg(&disco).arg(dmg);
    // se il disco chiedesse di accettare una licenza, si risponde sì (Blender è libero, GPL)
    c.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped());
    let mut figlio = c.spawn().map_err(|_| errore_disco.to_string())?;
    if let Some(mut s) = figlio.stdin.take() {
        let _ = s.write_all(b"Y\n");
    }
    let aperto = figlio.wait().is_ok_and(|s| s.success());
    if !aperto {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err(errore_disco.into());
    }
    let esito = (|| {
        lavoro.controlla()?;
        let app = sottocartelle(&disco)
            .into_iter()
            .find(|d| d.extension().is_some_and(|e| e == "app") && versione_blender(d).is_some())
            .ok_or("Dentro questo .dmg non c'è Blender.")?;
        let mut copia = Command::new("/usr/bin/ditto");
        copia.arg(&app).arg(pronta.join("Blender.app"));
        if !comando_ok(copia, Duration::from_secs(900)) {
            return Err("Blender non si può copiare: controlla che ci sia spazio sul disco.".to_string());
        }
        Ok(())
    })();
    let mut stacca = Command::new("/usr/bin/hdiutil");
    stacca.arg("detach").arg(&disco);
    if !comando_ok(stacca, Duration::from_secs(60)) {
        staccai_dischi(&tmp);
    }
    if let Err(e) = esito {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err(e);
    }
    lavoro.controlla()?;
    let app = pronta.join("Blender.app");
    let versione = versione_blender(&app).ok_or("Il Blender copiato non risponde: scaricalo di nuovo.")?;
    if controlla_firma && l.firme && firma_di(&app).as_deref() != Some(FIRMA_BLENDER) {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err("Questo Blender non ha la firma della Blender Foundation: installazione annullata. Scaricalo da blender.org.".into());
    }
    sostituisci(&pronta, &l.radice.join("Blender"))?;
    let _ = std::fs::remove_dir_all(&tmp);
    Ok(versione)
}

/// LanguageTool da uno zip (o da una cartella già aperta dal browser).
pub fn installa_lt(l: &Luoghi, sorgente: &Path, lavoro: &Lavoro) -> Result<PathBuf, String> {
    let tmp = cartella_in_corso(l, "languagetool")?;
    let pronta = tmp.join("pronta");
    std::fs::create_dir_all(&pronta).map_err(|_| "La cartella dei componenti non si può scrivere. Controlla lo spazio sul disco.".to_string())?;
    let mut c = if sorgente.is_dir() {
        let mut c = Command::new(if cfg!(target_os = "macos") { "/usr/bin/ditto" } else { "cp" });
        if !cfg!(target_os = "macos") {
            c.arg("-R");
        }
        c.arg(sorgente).arg(pronta.join(nome_di(sorgente)));
        c
    } else if cfg!(target_os = "macos") {
        let mut c = Command::new("/usr/bin/ditto");
        c.args(["-x", "-k"]).arg(sorgente).arg(&pronta);
        c
    } else {
        let mut c = Command::new("unzip");
        c.arg("-q").arg(sorgente).arg("-d").arg(&pronta);
        c
    };
    c.stdout(Stdio::null());
    if !comando_ok(c, Duration::from_secs(900)) {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err("L'archivio di LanguageTool non si apre: forse è rovinato. Scaricalo di nuovo.".into());
    }
    lavoro.controlla()?;
    let dentro = lt_dentro(&pronta).ok_or("Questo archivio non contiene LanguageTool.")?;
    let nome = nome_di(&dentro);
    if dentro == pronta {
        return Err("Questo archivio non contiene LanguageTool.".into());
    }
    let finale = l.radice.join("LanguageTool");
    sostituisci(&pronta, &finale)?;
    let _ = std::fs::remove_dir_all(&tmp);
    Ok(finale.join(nome))
}

/// Java da un archivio .tar.gz di Adoptium o dal suo pacchetto .pkg (aperto senza installarlo nel sistema).
pub fn installa_java(l: &Luoghi, sorgente: &Path, controlla_firma: bool, lavoro: &Lavoro) -> Result<PathBuf, String> {
    let tmp = cartella_in_corso(l, "java")?;
    let pronta = tmp.join("pronta");
    std::fs::create_dir_all(&pronta).map_err(|_| "La cartella dei componenti non si può scrivere. Controlla lo spazio sul disco.".to_string())?;
    let errore = "Il file di Java non si apre: forse è rovinato. Scaricalo di nuovo.";
    if nome_di(sorgente).ends_with(".pkg") {
        let aperto = tmp.join("pacchetto");
        let mut c = Command::new("/usr/sbin/pkgutil");
        c.arg("--expand-full").arg(sorgente).arg(&aperto);
        if !comando_ok(c, Duration::from_secs(600)) {
            let _ = std::fs::remove_dir_all(&tmp);
            return Err(errore.into());
        }
        // dentro il pacchetto: payload.pkg/Payload/Library/Java/JavaVirtualMachines/<nome>.jre/Contents/Home
        // (otto livelli sotto, nel .pkg di Temurin; si guarda fino a dieci)
        let home = cerca_home_java(&aperto, 10).ok_or("In questo pacchetto non c'è Java.")?;
        let bundle = home.parent().and_then(Path::parent).ok_or(errore)?;
        std::fs::rename(bundle, pronta.join(nome_di(bundle))).map_err(|_| errore.to_string())?;
    } else {
        let mut c = Command::new("tar");
        c.arg("-xzf").arg(sorgente).arg("-C").arg(&pronta);
        if !comando_ok(c, Duration::from_secs(600)) {
            let _ = std::fs::remove_dir_all(&tmp);
            return Err(errore.into());
        }
    }
    lavoro.controlla()?;
    let home = java_dentro(&pronta).into_iter().next().ok_or("In questo archivio non c'è Java.")?;
    let v = versione_java(&home).ok_or("In questo archivio non c'è Java.")?;
    if java_principale(&v) < JAVA_MINIMO {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err(format!("Questo Java è il {}: per LanguageTool serve almeno il {JAVA_MINIMO}.", java_principale(&v)));
    }
    if controlla_firma && l.firme && cfg!(target_os = "macos") && firma_di(&home.join("bin/java")).is_none() {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err("Questo Java non è firmato: non lo installo. Scaricalo da adoptium.net.".into());
    }
    let rel = home.strip_prefix(&pronta).map(Path::to_path_buf).unwrap_or_default();
    let finale = l.radice.join("Java");
    sostituisci(&pronta, &finale)?;
    let _ = std::fs::remove_dir_all(&tmp);
    Ok(finale.join(rel))
}

fn cerca_home_java(dir: &Path, profondita: u32) -> Option<PathBuf> {
    if dir.join("release").is_file() && dir.join("bin/java").is_file() {
        return Some(dir.to_path_buf());
    }
    if profondita == 0 {
        return None;
    }
    sottocartelle(dir).into_iter().find_map(|d| cerca_home_java(&d, profondita - 1))
}

// ---------------------------------------------------------------- il lavoro intero

/// Da dove arriva un componente: dal sito ufficiale (con la rete) o da un file già nei Download.
pub enum Fonte {
    Rete,
    Download,
}

/// Scarica (o prende dai Download) e installa un componente; chiama `avvisa` a ogni passo.
/// Torna lo stato nuovo, o un errore in italiano semplice («annullato» se l'utente ha annullato).
pub fn procura(
    l: &Luoghi,
    id: &str,
    fonte: Fonte,
    lavoro: &Lavoro,
    rete: &dyn Fn(&str) -> Result<String, String>,
    avvisa: &dyn Fn(Avanzamento),
) -> Result<Stato, String> {
    let prima = stato(l, id)?;
    let base = Avanzamento { id: id.into(), ..Default::default() };
    let dillo = |fase: &str, fatti: u64, totale: u64, cosa: &str| {
        avvisa(Avanzamento { fase: fase.into(), fatti, totale, cosa: cosa.into(), ..base.clone() })
    };
    std::fs::create_dir_all(&l.radice).map_err(|_| "La cartella dei componenti non si può creare. Controlla lo spazio sul disco.".to_string())?;
    // cosa serve: per LanguageTool anche Java, se manca (o solo Java, se LanguageTool c'è già)
    let serve_java = id == "languagetool" && prima.java.as_ref().is_some_and(|j| j.stato != "trovato")
        && !prima.in_uso.as_ref().is_some_and(|c| c.dove == "in_funzione");
    let serve_lt = id == "languagetool" && prima.stato != "manca_java";
    match fonte {
        Fonte::Download => {
            dillo("installo", 0, 0, "");
            if id == "blender" {
                let dmg = prima.nei_download.ok_or("Il file non è più nei Download.")?;
                installa_blender(l, Path::new(&dmg), true, lavoro)?;
            } else {
                if serve_java {
                    let j = prima.java.as_ref().and_then(|j| j.nei_download.clone()).ok_or(
                        "Manca Java: scaricalo dalla pagina di Adoptium (si apre con il pulsante) e torna qui.",
                    )?;
                    installa_java(l, Path::new(&j), true, lavoro)?;
                }
                if serve_lt {
                    let z = prima.nei_download.clone().ok_or("LanguageTool non è più nei Download.")?;
                    installa_lt(l, Path::new(&z), lavoro)?;
                }
            }
        }
        Fonte::Rete => {
            dillo("cerco", 0, 0, "");
            let mut pezzi = Vec::new();
            if id == "blender" {
                pezzi.push(piano_blender(rete)?);
            }
            if serve_java {
                pezzi.push(piano_java(rete)?);
            }
            if serve_lt {
                pezzi.push(piano_lt(rete)?);
            }
            for p in pezzi.iter_mut().filter(|p| p.byte == 0) {
                lavoro.controlla()?;
                p.byte = byte_in_rete(&p.url);
            }
            let totale: u64 = pezzi.iter().map(|p| p.byte).sum();
            let serve: u64 = pezzi.iter().map(spazio_per).sum();
            if let Some(libero) = spazio_libero(&l.radice) {
                if serve > 0 && libero < serve {
                    return Err(format!("Sul disco servono circa {} liberi e ce ne sono {}. Libera un po' di spazio e riprova.", mb(serve), mb(libero)));
                }
            }
            let cartella = l.scaricamenti(id);
            std::fs::create_dir_all(&cartella).map_err(|_| "La cartella dei componenti non si può creare. Controlla lo spazio sul disco.".to_string())?;
            // i pezzi di scaricamenti vecchi (un'altra versione) non servono più
            let nomi: Vec<String> = pezzi.iter().map(|p| format!("{}.parziale", p.nome_file)).collect();
            for f in file_in(&cartella) {
                if !nomi.contains(&nome_di(&f)) {
                    let _ = std::fs::remove_file(f);
                }
            }
            let mut fatti_prima = 0u64;
            let mut scaricati = Vec::new();
            for p in &pezzi {
                let parziale = cartella.join(format!("{}.parziale", p.nome_file));
                let fp = fatti_prima;
                scarica_file(p, &parziale, lavoro, &|n, attesa| {
                    dillo(if attesa { "attesa_rete" } else { "scarico" }, fp + n, totale, &p.titolo)
                })?;
                dillo("controllo", fp + p.byte, totale, &p.titolo);
                let h = sha256_di(&parziale, lavoro)?;
                if h != p.sha256 {
                    let _ = std::fs::remove_file(&parziale);
                    return Err(format!(
                        "Il file di {} non corrisponde all'impronta pubblicata dal sito ufficiale: l'ho cancellato. Riprova; se succede ancora, scaricalo dal browser.",
                        p.titolo
                    ));
                }
                let pronto = cartella.join(&p.nome_file);
                std::fs::rename(&parziale, &pronto).map_err(|_| "Il file scaricato non si può preparare. Riprova.".to_string())?;
                scaricati.push((p.clone(), pronto));
                fatti_prima += p.byte;
            }
            for (p, f) in &scaricati {
                lavoro.controlla()?;
                dillo("installo", totale, totale, &p.titolo);
                match p.cosa.as_str() {
                    "blender" => {
                        installa_blender(l, f, false, lavoro)?;
                    }
                    "java" => {
                        installa_java(l, f, false, lavoro)?;
                    }
                    _ => {
                        installa_lt(l, f, lavoro)?;
                    }
                }
                let _ = std::fs::remove_file(f);
            }
            // finito: la cartella degli scaricamenti di questo componente non serve più
            let _ = std::fs::remove_dir(&cartella);
            let _ = std::fs::remove_dir(l.radice.join("Scaricamenti"));
        }
    }
    // la copia nuova di Pecia diventa quella in uso, e si prova che parta
    let dopo = stato(l, id)?;
    if id == "languagetool" {
        if let (Some(lt), Some(java)) = (dopo.in_uso.as_ref(), dopo.java.as_ref().and_then(|j| j.in_uso.as_ref())) {
            if lt.dove != "in_funzione" {
                dillo("installo", 0, 0, "prova");
                prova_lt(Path::new(&lt.percorso), Path::new(&java.percorso))?;
            }
        }
    }
    let radice = l.radice.to_string_lossy().into_owned();
    cambia_pref(l, id, |p| {
        if !p.scelto.is_empty() && !p.scelto.starts_with(&radice) {
            return;
        }
        p.scelto.clear();
    })?;
    Ok(dopo)
}

/// Dopo un Annulla o un errore: niente pezzi a metà nella cartella dei componenti.
pub fn pulisci_dopo(l: &Luoghi, id: &str, annullato: bool) {
    for nome in [id, "java"] {
        let c = l.radice.join(format!(".in_corso-{nome}"));
        if c.exists() {
            staccai_dischi(&c);
            let _ = std::fs::remove_dir_all(&c);
        }
    }
    // dopo Annulla si cancella anche lo scaricato a metà; dopo un errore di rete resta, per riprendere
    if annullato {
        let _ = std::fs::remove_dir_all(l.scaricamenti(id));
        let _ = std::fs::remove_dir(l.radice.join("Scaricamenti"));
    }
}

/// La funzione vera per andare in rete (nelle prove si usa un finto sito).
pub fn rete_vera(url: &str) -> Result<String, String> {
    testo_in_rete(url)
}

// ---------------------------------------------------------------- prove
#[cfg(test)]
mod prove {
    use super::*;

    /// Una cartella di prova vuota: fa da casa dell'utente, con dentro la cartella dei componenti.
    fn luoghi(nome: &str) -> Luoghi {
        let casa = std::env::temp_dir().join(format!("pecia-prova-componenti-{nome}"));
        let _ = std::fs::remove_dir_all(&casa);
        std::fs::create_dir_all(casa.join("Downloads")).unwrap();
        Luoghi { radice: casa.join("Componenti"), casa, sistema: false, porta_lt: 1, firme: false }
    }

    fn eseguibile(p: &Path, testo: &str) {
        std::fs::create_dir_all(p.parent().unwrap()).unwrap();
        std::fs::write(p, format!("#!/bin/sh\n{testo}\n")).unwrap();
        let _ = Command::new("chmod").arg("+x").arg(p).status();
    }

    /// Un Blender.app finto: Info.plist vero, programma che risponde alla versione.
    fn blender_finto(dove: &Path, versione: &str) -> PathBuf {
        let app = dove.join("Blender.app");
        std::fs::create_dir_all(app.join("Contents/MacOS")).unwrap();
        std::fs::write(
            app.join("Contents/Info.plist"),
            format!(
                r#"<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>{ID_BLENDER}</string>
<key>CFBundleShortVersionString</key><string>{versione}</string>
</dict></plist>"#
            ),
        )
        .unwrap();
        eseguibile(&app.join("Contents/MacOS/Blender"), &format!("echo 'Blender {versione}'"));
        app
    }

    fn lt_finto(dove: &Path, nome: &str) -> PathBuf {
        let d = dove.join(nome);
        std::fs::create_dir_all(&d).unwrap();
        std::fs::write(d.join("languagetool-server.jar"), "").unwrap();
        std::fs::write(d.join("languagetool-commandline.jar"), "").unwrap();
        d
    }

    /// Un Java finto: il file `release` e un programma che fa finta di avviare LanguageTool.
    fn java_finto(dove: &Path, versione: &str) -> PathBuf {
        let home = dove.join(format!("jdk-{versione}-jre/Contents/Home"));
        std::fs::create_dir_all(&home).unwrap();
        std::fs::write(home.join("release"), format!("IMPLEMENTOR=\"Eclipse Adoptium\"\nJAVA_VERSION=\"{versione}\"\n")).unwrap();
        eseguibile(&home.join("bin/java"), "echo 'LanguageTool version 6.6 (2025-03-27)'");
        home
    }

    #[test]
    fn le_versioni_si_leggono_e_si_confrontano() {
        assert_eq!(numeri("Blender 5.3.0"), Some(vec![5, 3, 0]));
        assert_eq!(numeri("LanguageTool-6.6"), Some(vec![6, 6]));
        assert_eq!(numeri("blender-4.5.9-macos-arm64.dmg"), Some(vec![4, 5, 9]));
        assert_eq!(numeri("niente"), None);
        assert_eq!(confronta(&[5, 3], &[5, 3, 0]), Ordine::Equal);
        assert_eq!(confronta(&[4, 10], &[4, 9, 9]), Ordine::Greater);
        assert!(almeno("4.2.0", BLENDER_MINIMO) && !almeno("4.1.1", BLENDER_MINIMO));
        assert_eq!(java_principale("25.0.5.1"), 25);
        assert_eq!(java_principale("1.8.0_392"), 8);
        assert_eq!(mb(359_893_873), "359 MB");
        assert_eq!(mb(1_250_000_000), "1,2 GB");
    }

    #[test]
    fn senza_niente_i_componenti_mancano_e_nulla_si_blocca() {
        let l = luoghi("vuoto");
        let t = tutti(&l);
        assert_eq!(t.len(), 2);
        assert!(t.iter().all(|s| s.stato == "mancante" && s.in_uso.is_none() && s.peso_pecia == 0));
        assert_eq!(t[1].java.as_ref().unwrap().stato, "mancante");
        assert!(blender_in_uso(&l).is_none());
        // un file delle scelte rovinato non blocca
        std::fs::create_dir_all(&l.radice).unwrap();
        std::fs::write(l.radice.join("componenti.json"), "{rotto").unwrap();
        assert_eq!(stato(&l, "blender").unwrap().stato, "mancante");
        assert!(stato(&l, "photoshop").is_err());
    }

    #[test]
    fn blender_di_pecia_e_quello_indicato_a_mano() {
        let l = luoghi("blender");
        blender_finto(&l.radice.join("Blender"), "5.3.0");
        let s = stato(&l, "blender").unwrap();
        assert_eq!(s.stato, "trovato");
        let uso = s.in_uso.unwrap();
        assert_eq!((uso.versione.as_str(), uso.dove.as_str(), uso.di_pecia), ("5.3.0", "pecia", true));
        assert!(s.peso_pecia > 0);
        assert!(blender_in_uso(&l).unwrap().ends_with("Contents/MacOS/Blender"));

        // un altro Blender della stessa versione, indicato con Trova…: diventa quello in uso
        let altro = blender_finto(&l.casa.join("Programmi"), "5.3.0");
        let s = indica(&l, "blender", altro.to_str().unwrap()).unwrap();
        assert_eq!(s.copie.len(), 2);
        assert_eq!(s.in_uso.as_ref().unwrap().dove, "indicato");
        // si torna alla scelta automatica: a parità di versione vince quello dell'utente, non la copia di Pecia
        let s = scegli(&l, "blender", "").unwrap();
        assert!(!s.in_uso.unwrap().di_pecia);
        // si può scegliere la copia di Pecia
        let pecia = s.copie.iter().find(|c| c.di_pecia).unwrap().percorso.clone();
        assert!(scegli(&l, "blender", &pecia).unwrap().in_uso.unwrap().di_pecia);
        assert!(scegli(&l, "blender", "/non/esiste.app").is_err());
    }

    #[test]
    fn trova_dice_perche_in_italiano() {
        let l = luoghi("trova");
        let vecchio = blender_finto(&l.casa.join("Vecchio"), "3.6.2");
        let e = indica(&l, "blender", vecchio.to_str().unwrap()).unwrap_err();
        assert!(e.contains("3.6.2") && e.contains("4.2"), "{e}");
        let e = indica(&l, "blender", l.casa.to_str().unwrap()).unwrap_err();
        assert!(e.contains("non è Blender"), "{e}");
        let e = indica(&l, "languagetool", l.casa.to_str().unwrap()).unwrap_err();
        assert!(e.contains("languagetool-server.jar"), "{e}");
        // il Blender vecchio indicato non diventa «in uso»: lo stato dice troppo vecchio
        cambia_pref(&l, "blender", |p| p.indicati.push(vecchio.to_string_lossy().into())).unwrap();
        let s = stato(&l, "blender").unwrap();
        assert_eq!(s.stato, "vecchio");
        assert!(s.in_uso.is_none());
        // LanguageTool indicato scegliendo il file dentro la cartella
        let lt = lt_finto(&l.casa.join("Programmi"), "LanguageTool-6.6");
        let s = indica(&l, "languagetool", lt.join("languagetool-server.jar").to_str().unwrap()).unwrap();
        assert_eq!(s.in_uso.unwrap().versione, "6.6");
        assert_eq!(s.stato, "manca_java");
    }

    #[test]
    fn languagetool_ha_bisogno_di_java_17() {
        let l = luoghi("java");
        lt_finto(&l.radice.join("LanguageTool"), "LanguageTool-6.8");
        java_finto(&l.radice.join("Java"), "11.0.25");
        let s = stato(&l, "languagetool").unwrap();
        assert_eq!(s.stato, "manca_java");
        assert_eq!(s.java.as_ref().unwrap().stato, "vecchio");
        java_finto(&l.radice.join("Java"), "25.0.5.1");
        let s = stato(&l, "languagetool").unwrap();
        assert_eq!(s.stato, "trovato");
        assert_eq!(s.java.as_ref().unwrap().in_uso.as_ref().unwrap().versione, "25.0.5.1");
        let lt = s.in_uso.unwrap();
        let java = s.java.unwrap().in_uso.unwrap();
        assert_eq!(prova_lt(Path::new(&lt.percorso), Path::new(&java.percorso)).unwrap(), "6.6");
    }

    #[test]
    fn un_languagetool_acceso_sul_mac_si_usa_senza_java() {
        use std::net::TcpListener;
        let server = TcpListener::bind("127.0.0.1:0").unwrap();
        let porta = server.local_addr().unwrap().port();
        std::thread::spawn(move || {
            if let Ok((mut s, _)) = server.accept() {
                let mut buf = [0u8; 2048];
                let _ = s.read(&mut buf);
                let corpo = r#"{"software":{"name":"LanguageTool","version":"6.7"},"matches":[]}"#;
                let _ = write!(s, "HTTP/1.0 200 OK\r\nContent-Type: application/json\r\n\r\n{corpo}");
            }
        });
        let mut l = luoghi("acceso");
        l.porta_lt = porta;
        let s = stato(&l, "languagetool").unwrap();
        assert_eq!(s.stato, "trovato");
        let c = s.in_uso.unwrap();
        assert_eq!((c.dove.as_str(), c.versione.as_str()), ("in_funzione", "6.7"));
    }

    #[test]
    fn i_file_presi_dal_browser_si_trovano_nei_download_solo_con_la_spunta() {
        let l = luoghi("download");
        let (arch, jarch) = processore();
        let d = l.casa.join("Downloads");
        for f in [
            format!("blender-5.2.1-macos-{arch}.dmg"),
            format!("blender-5.3.0-macos-{arch}.dmg"),
            "blender-5.3.0-windows-x64.zip".to_string(),
            "LanguageTool-6.6.zip".into(),
            "LanguageTool-stable.oxt".into(),
            format!("OpenJDK25U-jre_{jarch}_mac_hotspot_25.0.5.1_2.pkg"),
            format!("OpenJDK11U-jre_{jarch}_mac_hotspot_11.0.25_9.tar.gz"),
        ] {
            std::fs::write(d.join(f), "").unwrap();
        }
        assert!(stato(&l, "blender").unwrap().nei_download.is_none());
        let s = browser(&l, "blender", true).unwrap();
        assert!(s.browser);
        assert!(s.nei_download.unwrap().ends_with(&format!("blender-5.3.0-macos-{arch}.dmg")));
        let s = browser(&l, "languagetool", true).unwrap();
        assert!(s.nei_download.unwrap().ends_with("LanguageTool-6.6.zip"));
        assert!(s.java.unwrap().nei_download.unwrap().ends_with(".pkg"));
        assert_eq!(pagine(&l, "languagetool").len(), 2);
        assert_eq!(pagine(&l, "blender"), vec![PAGINA_BLENDER.to_string()]);
    }

    /// Un finto sito ufficiale: risponde con le pagine date, per indirizzo.
    fn sito(pagine: Vec<(&'static str, String)>) -> impl Fn(&str) -> Result<String, String> {
        move |url: &str| pagine.iter().find(|(u, _)| *u == url).map(|(_, t)| t.clone()).ok_or(SENZA_RETE.to_string())
    }

    #[test]
    fn l_ultima_versione_stabile_si_legge_dagli_elenchi_ufficiali() {
        let (arch, jarch) = processore();
        let h = "a".repeat(64);
        let blender = sito(vec![
            ("https://download.blender.org/release/", r#"<a href="Blender4.5/">x</a><a href="Blender5.3/">x</a><a href="Blender5.10/">x</a><a href="BlenderBenchmark2.0/">x</a>"#.into()),
            // la serie più alta non ha ancora il file per questo Mac: si scende alla precedente
            ("https://download.blender.org/release/Blender5.10/", r#"<a href="blender-5.10.0-linux-x64.tar.xz">"#.into()),
            ("https://download.blender.org/release/Blender5.3/", format!(r#"<a href="blender-5.3.0-macos-{arch}.dmg"><a href="blender-5.3.1-macos-{arch}.dmg"><a href="blender-5.3.1.sha256">"#)),
            ("https://download.blender.org/release/Blender5.3/blender-5.3.1.sha256", format!("{h}  blender-5.3.1-macos-{arch}.dmg\n{}  blender-5.3.1-linux-x64.tar.xz\n", "b".repeat(64))),
        ]);
        let p = piano_blender(&blender).unwrap();
        assert_eq!(p.titolo, "Blender 5.3.1");
        assert_eq!(p.url, format!("https://download.blender.org/release/Blender5.3/blender-5.3.1-macos-{arch}.dmg"));
        assert_eq!(p.sha256, h);

        let base = "https://repo1.maven.org/maven2/org/languagetool/languagetool-standalone/";
        let lt = sito(vec![
            (Box::leak(format!("{base}maven-metadata.xml").into_boxed_str()), "<metadata><versioning><release>6.8</release></versioning></metadata>".into()),
            (Box::leak(format!("{base}6.8/languagetool-standalone-6.8.zip.sha256").into_boxed_str()), h.clone()),
        ]);
        let p = piano_lt(&lt).unwrap();
        assert_eq!((p.titolo.as_str(), p.sha256.as_str()), ("LanguageTool 6.8", h.as_str()));

        let api = format!("https://api.adoptium.net/v3/assets/latest/25/hotspot?architecture={jarch}&image_type=jre&os=mac&vendor=eclipse");
        let java = sito(vec![
            ("https://api.adoptium.net/v3/info/available_releases", r#"{"most_recent_lts": 25}"#.into()),
            (Box::leak(api.into_boxed_str()), format!(r#"[{{"binary":{{"package":{{"link":"https://github.com/adoptium/temurin25-binaries/releases/download/x/OpenJDK25U-jre.tar.gz","name":"OpenJDK25U-jre.tar.gz","checksum":"{h}","size":56303568}}}},"version":{{"openjdk_version":"25.0.5.1+2-LTS"}}}}]"#)),
        ]);
        let p = piano_java(&java).unwrap();
        assert_eq!((p.titolo.as_str(), p.byte), ("Java 25.0.5", 56303568));
        // senza rete: un messaggio chiaro, niente di tecnico
        assert_eq!(piano_blender(&sito(vec![])).unwrap_err(), SENZA_RETE);
    }

    #[test]
    fn un_impronta_mancante_o_finta_non_passa() {
        assert_eq!(impronta_per("abc  blender.dmg", "blender.dmg"), None);
        let h = "C".repeat(64);
        assert_eq!(impronta_per(&format!("{h} *blender.dmg"), "blender.dmg"), Some("c".repeat(64)));
        let l = luoghi("impronta");
        let f = l.casa.join("file");
        std::fs::write(&f, "abc").unwrap();
        assert_eq!(
            sha256_di(&f, &Lavoro::default()).unwrap(),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
        let annullato = Lavoro::default();
        annullato.annulla();
        assert_eq!(sha256_di(&f, &annullato).unwrap_err(), ANNULLATO);
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn blender_si_installa_da_un_dmg_vero() {
        let l = luoghi("dmg");
        let sorgente = l.casa.join("contenuto");
        blender_finto(&sorgente, "5.3.0");
        let dmg = l.casa.join("blender-5.3.0-macos-arm64.dmg");
        let ok = Command::new("/usr/bin/hdiutil")
            .args(["create", "-quiet", "-fs", "HFS+", "-volname", "Blender", "-srcfolder"])
            .arg(&sorgente)
            .arg(&dmg)
            .status()
            .unwrap()
            .success();
        assert!(ok);
        assert_eq!(installa_blender(&l, &dmg, false, &Lavoro::default()).unwrap(), "5.3.0");
        assert!(l.radice.join("Blender/Blender.app/Contents/MacOS/Blender").is_file());
        assert!(!l.radice.join(".in_corso-blender").exists());
        // il disco non resta aperto
        let montati = String::from_utf8_lossy(&Command::new("/usr/bin/hdiutil").arg("info").output().unwrap().stdout).into_owned();
        assert!(!montati.contains(".in_corso-blender"));
        // un Blender preso dal browser senza la firma della Blender Foundation non entra
        let con_firme = Luoghi { firme: true, ..l.clone() };
        let e = installa_blender(&con_firme, &dmg, true, &Lavoro::default()).unwrap_err();
        assert!(e.contains("firma"), "{e}");
        assert!(l.radice.join("Blender/Blender.app").is_dir(), "quello di prima resta");
        assert_eq!(stato(&l, "blender").unwrap().stato, "trovato");
    }

    #[test]
    fn languagetool_e_java_dai_download_si_installano_e_si_provano() {
        let l = luoghi("installa");
        let (_, jarch) = processore();
        let d = l.casa.join("Downloads");
        // uno zip di LanguageTool e un archivio di Java, fatti come quelli ufficiali
        let lavoro_lt = l.casa.join("lt");
        lt_finto(&lavoro_lt, "LanguageTool-6.6");
        assert!(Command::new("/usr/bin/ditto").args(["-c", "-k", "--keepParent"]).arg(lavoro_lt.join("LanguageTool-6.6")).arg(d.join("LanguageTool-6.6.zip")).status().unwrap().success());
        let lavoro_j = l.casa.join("j");
        java_finto(&lavoro_j, "25.0.5.1");
        let tgz = d.join(format!("OpenJDK25U-jre_{jarch}_mac_hotspot_25.0.5.1_2.tar.gz"));
        assert!(Command::new("tar").arg("-czf").arg(&tgz).arg("-C").arg(&lavoro_j).arg("jdk-25.0.5.1-jre").status().unwrap().success());
        browser(&l, "languagetool", true).unwrap();
        let fasi = Mutex::new(Vec::new());
        let s = procura(&l, "languagetool", Fonte::Download, &Lavoro::default(), &sito(vec![]), &|a| fasi.lock().unwrap().push(a.fase)).unwrap();
        assert_eq!(s.stato, "trovato", "{s:?}");
        assert!(s.in_uso.as_ref().unwrap().di_pecia);
        assert!(s.peso_pecia > 0);
        assert!(fasi.lock().unwrap().contains(&"installo".to_string()));
        assert!(l.radice.join("LanguageTool/LanguageTool-6.6/languagetool-server.jar").is_file());
        assert!(l.radice.join("Java/jdk-25.0.5.1-jre/Contents/Home/release").is_file());
        // i file nei Download restano dove sono: sono dell'utente
        assert!(d.join("LanguageTool-6.6.zip").is_file() && tgz.is_file());
        // installato, non propone più il file dei Download
        assert!(s.nei_download.is_none());
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn java_si_installa_anche_dal_pacchetto_pkg_di_adoptium() {
        // un .pkg fatto come quello di Temurin: Library/Java/JavaVirtualMachines/temurin-25.jre/Contents/Home
        let l = luoghi("pkg");
        let radice = l.casa.join("radice");
        let jvm = radice.join("Library/Java/JavaVirtualMachines");
        java_finto(&jvm, "25.0.5.1");
        std::fs::rename(jvm.join("jdk-25.0.5.1-jre"), jvm.join("temurin-25.jre")).unwrap();
        let pkg = l.casa.join("Downloads/OpenJDK25U-jre_aarch64_mac_hotspot_25.0.5.1_2.pkg");
        let ok = Command::new("/usr/bin/pkgbuild")
            .args(["--quiet", "--identifier", "net.temurin.prova", "--version", "1", "--root"])
            .arg(&radice)
            .arg(&pkg)
            .status()
            .unwrap()
            .success();
        assert!(ok);
        let home = installa_java(&l, &pkg, false, &Lavoro::default()).unwrap();
        assert!(home.ends_with("temurin-25.jre/Contents/Home"), "{}", home.display());
        assert_eq!(versione_java(&home).unwrap(), "25.0.5.1");
        assert!(!l.radice.join(".in_corso-java").exists());
    }

    #[test]
    fn annullare_uno_scaricamento_non_tocca_quello_di_un_altro_componente() {
        let l = luoghi("due");
        let java = l.scaricamenti("languagetool").join("OpenJDK.tar.gz.parziale");
        std::fs::create_dir_all(java.parent().unwrap()).unwrap();
        std::fs::write(&java, "metà").unwrap();
        std::fs::create_dir_all(l.scaricamenti("blender")).unwrap();
        pulisci_dopo(&l, "blender", true);
        assert!(java.is_file());
        assert!(!l.scaricamenti("blender").exists());
    }

    #[test]
    fn annullare_prima_di_cominciare_non_lascia_niente() {
        let l = luoghi("annulla");
        let lavoro = Lavoro::default();
        lavoro.annulla();
        let rete = sito(vec![("https://download.blender.org/release/", String::new())]);
        let e = procura(&l, "blender", Fonte::Rete, &lavoro, &rete, &|_| {}).unwrap_err();
        // niente Blender nell'elenco: l'errore arriva prima; con Annulla durante lo scaricamento si ferma
        assert!(e == ANNULLATO || e.contains("Blender"), "{e}");
        pulisci_dopo(&l, "blender", true);
        assert!(!l.scaricamenti("blender").exists());
        assert_eq!(stato(&l, "blender").unwrap().stato, "mancante");
    }
}

#[cfg(test)]
mod sul_mac_vero {
    /// `cargo test sul_mac_vero -- --ignored --nocapture`: cosa trova Pecia su questo Mac e in quanto tempo.
    #[test]
    #[ignore]
    fn cosa_trova() {
        let base = std::env::var_os("HOME").map(std::path::PathBuf::from).unwrap().join("Library/Application Support/Pecia");
        let l = super::Luoghi::di(&base);
        let t = std::time::Instant::now();
        let s = super::tutti(&l);
        println!("{:#?}\nin {:?}", s, t.elapsed());
    }
}
