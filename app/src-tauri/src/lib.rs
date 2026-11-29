// Pecia – nucleo in Rust.
// Il ponte (tappa 0.1, passo 2): avvia gli script di /strumenti con `uv run <script> --spec`
// e restituisce all'interfaccia la descrizione delle opzioni, già letta come JSON.

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::Command;

/// Gli strumenti che l'interfaccia può chiedere (nome → script). Un elenco chiuso:
/// l'interfaccia non può far avviare file a piacere.
fn script_dello_strumento(nome: &str) -> Option<&'static str> {
    match nome {
        "pulisci" => Some("pulisci.py"),
        "conta_parole" => Some("conta_parole.py"),
        _ => None,
    }
}

/// Cartella degli script. In sviluppo è `/strumenti` nel repository;
/// dentro il pacchetto dell'app (passo 4) sarà nelle risorse.
fn cartella_strumenti() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../strumenti")
}

/// Trova `uv`. Un'app aperta con doppio clic non vede il PATH del Terminale,
/// quindi si guardano i posti dove di solito sta.
fn trova_uv() -> Option<PathBuf> {
    let mut candidati: Vec<PathBuf> = Vec::new();
    if let Some(casa) = std::env::var_os("HOME") {
        candidati.push(PathBuf::from(&casa).join(".local/bin/uv"));
        candidati.push(PathBuf::from(&casa).join(".cargo/bin/uv"));
    }
    candidati.push(PathBuf::from("/opt/homebrew/bin/uv"));
    candidati.push(PathBuf::from("/usr/local/bin/uv"));
    candidati.into_iter().find(|p| p.is_file())
}

/// Chiede a uno strumento la descrizione delle sue opzioni.
/// Errori in italiano semplice, mai tracce tecniche.
#[tauri::command]
async fn leggi_opzioni(strumento: String) -> Result<serde_json::Value, String> {
    let script = script_dello_strumento(&strumento)
        .ok_or_else(|| format!("Lo strumento «{strumento}» non è ancora disponibile."))?;
    let uv = trova_uv().ok_or_else(|| {
        "Manca il programma «uv», che serve a far girare gli strumenti. \
         Per ora va installato a mano (vedi app/LEGGIMI.md); dal passo 4 sarà incluso in Pecia."
            .to_string()
    })?;
    let percorso = cartella_strumenti().join(script);
    if !percorso.is_file() {
        return Err("Non trovo il file dello strumento: la cartella «strumenti» è al suo posto?".into());
    }
    let uscita = Command::new(uv)
        .arg("run")
        .arg(&percorso)
        .arg("--spec")
        .output()
        .map_err(|_| "Non riesco ad avviare lo strumento. Riprova; se continua, riavvia Pecia.".to_string())?;
    if !uscita.status.success() {
        return Err("Lo strumento non ha risposto come previsto. Riprova tra un momento.".into());
    }
    serde_json::from_slice(&uscita.stdout)
        .map_err(|_| "Le opzioni dello strumento non sono leggibili. Segnala il problema.".to_string())
}

#[derive(serde::Serialize)]
struct Risultato {
    /// l'ultimo file prodotto (l'ultima riga stampata dallo script)
    uscita: String,
    /// la cartella dove sono finiti i risultati
    cartella: String,
    /// il testo del rapporto, se c'è
    rapporto: String,
}

/// Fa girare uno strumento su un file, con le scelte fatte nel pannello.
/// Protocollo degli script: `script FILE --scelte "chiave=valore<TAB>…"`; l'ultima riga stampata è il risultato.
#[tauri::command]
async fn esegui_strumento(
    strumento: String,
    file: String,
    scelte: HashMap<String, String>,
) -> Result<Risultato, String> {
    let script = script_dello_strumento(&strumento)
        .ok_or_else(|| format!("Lo strumento «{strumento}» non è ancora disponibile."))?;
    let uv = trova_uv().ok_or_else(|| "Manca il programma «uv», che serve a far girare gli strumenti.".to_string())?;
    if !Path::new(&file).is_file() {
        return Err("Non trovo più il file: è stato spostato o cancellato?".into());
    }
    // ogni valore va riportato a testo semplice, senza tabulazioni né a capo (lezione di Pulisci 5.6)
    let testo_scelte = scelte
        .iter()
        .map(|(k, v)| format!("{}={}", k.replace(['\t', '\n', '='], " "), v.replace(['\t', '\n'], " ")))
        .collect::<Vec<_>>()
        .join("\t");
    let uscita = Command::new(uv)
        .arg("run")
        .arg(cartella_strumenti().join(script))
        .arg(&file)
        .arg("--scelte")
        .arg(&testo_scelte)
        .output()
        .map_err(|_| "Non riesco ad avviare lo strumento. Riprova; se continua, riavvia Pecia.".to_string())?;
    if !uscita.status.success() {
        let err = String::from_utf8_lossy(&uscita.stderr);
        let ultima = err.lines().rev().find(|l| !l.trim().is_empty()).unwrap_or("").trim();
        // i messaggi degli script sono in italiano semplice; le tracce tecniche non si mostrano mai
        return Err(if ultima.is_empty() || err.contains("Traceback") {
            "Lo strumento si è fermato per un problema imprevisto. Riprova con un altro file; se succede ancora, segnalalo.".into()
        } else {
            ultima.to_string()
        });
    }
    let out = String::from_utf8_lossy(&uscita.stdout);
    let ultima = out.lines().rev().find(|l| !l.trim().is_empty()).unwrap_or("").trim().to_string();
    let p = PathBuf::from(&ultima);
    if ultima.is_empty() || !p.exists() {
        return Err("Lo strumento ha finito ma non ha indicato dove ha messo il risultato.".into());
    }
    let cartella = if p.is_dir() { p.clone() } else { p.parent().map(Path::to_path_buf).unwrap_or_default() };
    // il rapporto: l'ultimo file è già un .txt, oppure c'è un «…_rapporto.txt» nella stessa cartella
    let file_rapporto = if p.extension().is_some_and(|e| e == "txt") {
        Some(p.clone())
    } else {
        std::fs::read_dir(&cartella).ok().and_then(|d| {
            d.flatten().map(|e| e.path()).find(|f| {
                f.file_name().and_then(|n| n.to_str()).is_some_and(|n| n.ends_with("_rapporto.txt"))
            })
        })
    };
    let rapporto = file_rapporto.and_then(|f| std::fs::read_to_string(f).ok()).unwrap_or_default();
    Ok(Risultato { uscita: ultima, cartella: cartella.to_string_lossy().into_owned(), rapporto })
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_dialog::init())
        .invoke_handler(tauri::generate_handler![leggi_opzioni, esegui_strumento])
        .run(tauri::generate_context!())
        .expect("Pecia non è riuscita ad aprire la finestra");
}
