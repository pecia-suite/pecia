// Pecia – nucleo in Rust.
// Il ponte (tappa 0.1, passo 2): avvia gli script di /strumenti con `uv run <script> --spec`
// e restituisce all'interfaccia la descrizione delle opzioni, già letta come JSON.

use std::path::PathBuf;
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

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .invoke_handler(tauri::generate_handler![leggi_opzioni])
        .run(tauri::generate_context!())
        .expect("Pecia non è riuscita ad aprire la finestra");
}
