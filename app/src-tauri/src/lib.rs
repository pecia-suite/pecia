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
    opzioni_di(&strumento)
}

fn opzioni_di(strumento: &str) -> Result<serde_json::Value, String> {
    let script = script_dello_strumento(strumento)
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

#[derive(serde::Serialize, Debug)]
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
    esegui(&strumento, &file, &scelte)
}

fn esegui(strumento: &str, file: &str, scelte: &HashMap<String, String>) -> Result<Risultato, String> {
    let script = script_dello_strumento(strumento)
        .ok_or_else(|| format!("Lo strumento «{strumento}» non è ancora disponibile."))?;
    let uv = trova_uv().ok_or_else(|| "Manca il programma «uv», che serve a far girare gli strumenti.".to_string())?;
    if !Path::new(file).is_file() {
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
        .arg(file)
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

#[cfg(test)]
mod prove {
    use super::*;

    fn esempio(nome: &str) -> PathBuf {
        PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../esempi").join(nome)
    }
    /// copia l'esempio in una cartella nuova, così le uscite non sporcano il repository
    fn copia_di_lavoro(nome: &str) -> String {
        let dir = std::env::temp_dir().join(format!("pecia-prova-{}-{}", std::process::id(), nome));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let dest = dir.join(nome);
        std::fs::copy(esempio(nome), &dest).unwrap();
        dest.to_string_lossy().into_owned()
    }
    fn scelte_base() -> HashMap<String, String> {
        HashMap::from([("profilo".into(), "Italiano".into()), ("convenzione".into(), "leggero".into())])
    }

    #[test]
    fn strumento_sconosciuto_dice_non_disponibile() {
        assert!(opzioni_di("inesistente").unwrap_err().contains("non è ancora disponibile"));
        assert!(esegui("../../etc/passwd", "x", &HashMap::new()).is_err());
    }

    #[test]
    fn le_opzioni_di_pulisci_sono_lette_come_json() {
        let v = opzioni_di("pulisci").unwrap();
        assert_eq!(v["bottone"], "Pulisci");
        assert!(v["righe"].as_array().unwrap().iter().any(|r| r["chiave"] == "convenzione"));
    }

    #[test]
    fn le_opzioni_di_conta_parole_hanno_le_tariffe() {
        let v = opzioni_di("conta_parole").unwrap();
        assert!(v["righe"].as_array().unwrap().iter().any(|r| r["chiave"] == "tariffa_parole"));
    }

    #[test]
    fn file_mancante_da_un_messaggio_chiaro() {
        let e = esegui("pulisci", "/non/esiste.docx", &scelte_base()).unwrap_err();
        assert!(e.contains("Non trovo più il file"), "{e}");
    }

    #[test]
    fn pulisci_produce_docx_e_rapporto() {
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let r = esegui("pulisci", &file, &scelte_base()).unwrap();
        assert!(r.uscita.ends_with("_pulito.docx"), "{}", r.uscita);
        assert!(Path::new(&r.uscita).is_file());
        assert!(!r.rapporto.trim().is_empty(), "il rapporto è vuoto");
        // l'originale non va toccato e le uscite stanno in una cartella nuova accanto
        assert!(Path::new(&file).is_file());
        assert!(r.cartella.contains("Pulisci"));
    }

    #[test]
    fn valori_con_tabulazioni_non_rompono_le_scelte() {
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let mut s = scelte_base();
        s.insert("virgolette".into(), "convenzione\tconvenzione=altro\n".into());
        assert!(esegui("pulisci", &file, &s).is_ok());
    }

    #[test]
    fn conta_parole_scrive_il_preventivo() {
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let r = esegui("conta_parole", &file, &scelte_base()).unwrap();
        assert!(r.uscita.ends_with("_preventivo.txt"), "{}", r.uscita);
        assert!(!r.rapporto.trim().is_empty());
    }

    #[test]
    fn un_file_non_leggibile_da_un_errore_senza_traceback() {
        let dir = std::env::temp_dir().join(format!("pecia-prova-rotto-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let rotto = dir.join("rotto.docx");
        std::fs::write(&rotto, b"non sono un docx").unwrap();
        let e = esegui("pulisci", &rotto.to_string_lossy(), &scelte_base()).unwrap_err();
        assert!(!e.contains("Traceback") && !e.trim().is_empty(), "{e}");
    }
}
