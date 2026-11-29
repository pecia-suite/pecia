// Pecia – nucleo in Rust.
// Il ponte: avvia gli script di /strumenti con il Python incluso nell'app
// (`--spec` per le opzioni, poi l'esecuzione con le scelte) e passa i risultati all'interfaccia.

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::Command;
use tauri::Manager;

/// Gli strumenti che l'interfaccia può chiedere (nome → script). Un elenco chiuso:
/// l'interfaccia non può far avviare file a piacere.
fn script_dello_strumento(nome: &str) -> Option<&'static str> {
    match nome {
        "pulisci" => Some("pulisci.py"),
        "conta_parole" => Some("conta_parole.py"),
        _ => None,
    }
}

/// Dove stanno il Python incluso e gli script.
/// Nel pacchetto (e con `tauri dev`) sono nelle risorse dell'app: `python/` e `strumenti/`.
/// Per le prove (`cargo test`) si usano le cartelle del repository.
struct Motore {
    python: PathBuf,
    strumenti: PathBuf,
}

impl Motore {
    fn da_cartella(risorse: &Path) -> Motore {
        Motore { python: risorse.join("python/bin/python3.13"), strumenti: risorse.join("strumenti") }
    }
    fn del_repository() -> Motore {
        let radice = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
        Motore {
            python: radice.join("../python/incluso/bin/python3.13"),
            strumenti: radice.join("../../strumenti"),
        }
    }
    fn dell_app(app: &tauri::AppHandle) -> Motore {
        match app.path().resource_dir() {
            Ok(r) if r.join("python").is_dir() => Motore::da_cartella(&r),
            _ => Motore::del_repository(),
        }
    }

    /// Prepara il comando per uno script. Opzioni di Python:
    /// -B non scrive file .pyc (l'app non deve mai modificare se stessa),
    /// -E -s ignora le impostazioni Python dell'utente, -X utf8 testo sempre in UTF-8.
    fn comando(&self, script: &str) -> Result<Command, String> {
        if !self.python.is_file() {
            return Err("Manca il Python incluso in Pecia: l'app sembra incompleta. Scaricala di nuovo. \
                        (Per chi sviluppa: lancia app/python/prepara.sh.)"
                .into());
        }
        let percorso = self.strumenti.join(script);
        if !percorso.is_file() {
            return Err("Non trovo il file dello strumento: l'app sembra incompleta. Scaricala di nuovo.".into());
        }
        let mut c = Command::new(&self.python);
        c.args(["-B", "-E", "-s", "-X", "utf8"]).arg(percorso);
        Ok(c)
    }
}

/// Chiede a uno strumento la descrizione delle sue opzioni.
/// Errori in italiano semplice, mai tracce tecniche.
#[tauri::command]
async fn leggi_opzioni(app: tauri::AppHandle, strumento: String) -> Result<serde_json::Value, String> {
    opzioni_di(&Motore::dell_app(&app), &strumento)
}

fn opzioni_di(motore: &Motore, strumento: &str) -> Result<serde_json::Value, String> {
    let script = script_dello_strumento(strumento)
        .ok_or_else(|| format!("Lo strumento «{strumento}» non è ancora disponibile."))?;
    let uscita = motore
        .comando(script)?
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
    app: tauri::AppHandle,
    strumento: String,
    file: String,
    scelte: HashMap<String, String>,
) -> Result<Risultato, String> {
    esegui(&Motore::dell_app(&app), &strumento, &file, &scelte)
}

fn esegui(motore: &Motore, strumento: &str, file: &str, scelte: &HashMap<String, String>) -> Result<Risultato, String> {
    let script = script_dello_strumento(strumento)
        .ok_or_else(|| format!("Lo strumento «{strumento}» non è ancora disponibile."))?;
    if !Path::new(file).is_file() {
        return Err("Non trovo più il file: è stato spostato o cancellato?".into());
    }
    // ogni valore va riportato a testo semplice, senza tabulazioni né a capo (lezione di Pulisci 5.6)
    let testo_scelte = scelte
        .iter()
        .map(|(k, v)| format!("{}={}", k.replace(['\t', '\n', '='], " "), v.replace(['\t', '\n'], " ")))
        .collect::<Vec<_>>()
        .join("\t");
    let uscita = motore
        .comando(script)?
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
    /// (una cartella diversa per ogni prova: le prove girano in parallelo)
    fn copia_di_lavoro(nome: &str) -> String {
        static CONTATORE: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
        let n = CONTATORE.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
        let dir = std::env::temp_dir().join(format!("pecia-prova-{}-{n}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let dest = dir.join(nome);
        std::fs::copy(esempio(nome), &dest).unwrap();
        dest.to_string_lossy().into_owned()
    }
    fn m() -> Motore {
        Motore::del_repository()
    }
    fn scelte_base() -> HashMap<String, String> {
        HashMap::from([("profilo".into(), "Italiano".into()), ("convenzione".into(), "leggero".into())])
    }

    #[test]
    fn strumento_sconosciuto_dice_non_disponibile() {
        assert!(opzioni_di(&m(), "inesistente").unwrap_err().contains("non è ancora disponibile"));
        assert!(esegui(&m(), "../../etc/passwd", "x", &HashMap::new()).is_err());
    }

    #[test]
    fn le_opzioni_di_pulisci_sono_lette_come_json() {
        let v = opzioni_di(&m(), "pulisci").unwrap();
        assert_eq!(v["bottone"], "Pulisci");
        assert!(v["righe"].as_array().unwrap().iter().any(|r| r["chiave"] == "convenzione"));
    }

    #[test]
    fn le_opzioni_di_conta_parole_hanno_le_tariffe() {
        let v = opzioni_di(&m(), "conta_parole").unwrap();
        assert!(v["righe"].as_array().unwrap().iter().any(|r| r["chiave"] == "tariffa_parole"));
    }

    #[test]
    fn senza_python_incluso_dice_cosa_fare() {
        let rotto = Motore::da_cartella(Path::new("/non/esiste"));
        let e = opzioni_di(&rotto, "pulisci").unwrap_err();
        assert!(e.contains("Manca il Python incluso"), "{e}");
    }

    #[test]
    fn file_mancante_da_un_messaggio_chiaro() {
        let e = esegui(&m(), "pulisci", "/non/esiste.docx", &scelte_base()).unwrap_err();
        assert!(e.contains("Non trovo più il file"), "{e}");
    }

    #[test]
    fn pulisci_produce_docx_e_rapporto() {
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let r = esegui(&m(), "pulisci", &file, &scelte_base()).unwrap();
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
        assert!(esegui(&m(), "pulisci", &file, &s).is_ok());
    }

    #[test]
    fn conta_parole_scrive_il_preventivo() {
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let r = esegui(&m(), "conta_parole", &file, &scelte_base()).unwrap();
        assert!(r.uscita.ends_with("_preventivo.txt"), "{}", r.uscita);
        assert!(!r.rapporto.trim().is_empty());
    }

    #[test]
    fn un_file_non_leggibile_da_un_errore_senza_traceback() {
        let dir = std::env::temp_dir().join(format!("pecia-prova-rotto-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let rotto = dir.join("rotto.docx");
        std::fs::write(&rotto, b"non sono un docx").unwrap();
        let e = esegui(&m(), "pulisci", &rotto.to_string_lossy(), &scelte_base()).unwrap_err();
        assert!(!e.contains("Traceback") && !e.trim().is_empty(), "{e}");
    }
}
