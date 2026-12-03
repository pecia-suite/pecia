//! Gli strumenti che esistono, il Python incluso che li avvia, l’avanzamento e il motore sempre acceso.

use crate::*;

/// Come si avvia uno strumento e dove mette i risultati.
pub(crate) struct Strumento {
    pub(crate) script: &'static str,
    /// true: lo script ha `--spec` e `--scelte`; false: prende i file come argomenti (opzioni in `con_argomenti`)
    pub(crate) con_scelte: bool,
    /// Some(nome): lavora su copie in una cartella nuova «<file> – <nome>» accanto al file;
    /// None: lo script sceglie da sé dove scrivere (Pulisci crea già la sua cartella)
    pub(crate) cartella: Option<&'static str>,
    /// i tipi di file su cui lavora (vuoto = lo controlla lo script)
    pub(crate) estensioni: &'static [&'static str],
    /// si può usare anche senza un file della libreria (per esempio il calcolo del dorso)
    pub(crate) senza_file: bool,
    /// come finisce il nome del file con il rapporto da mostrare nell'anteprima
    pub(crate) rapporto: &'static [&'static str],
    /// cosa dire se il file scelto è del tipo sbagliato
    pub(crate) tipo_sbagliato: &'static str,
    /// come finisce il nome del file da mostrare come anteprima del risultato (per esempio il PDF della copertina)
    pub(crate) anteprima: &'static str,
    /// le opzioni dipendono dal file scelto (titolo, formato, immagini già proposti): si rileggono se cambia
    pub(crate) spec_col_file: bool,
}

/// Gli strumenti che l'interfaccia può chiedere. Un elenco chiuso:
/// l'interfaccia non può far avviare file a piacere.
pub(crate) fn strumento(nome: &str) -> Option<Strumento> {
    let base = Strumento {
        script: "",
        con_scelte: true,
        cartella: None,
        estensioni: &[],
        senza_file: false,
        rapporto: &[],
        tipo_sbagliato: "",
        anteprima: "",
        spec_col_file: false,
    };
    Some(match nome {
        "pulisci" => Strumento { script: "pulisci.py", rapporto: &["_rapporto.txt"], ..base },
        "conta_parole" => Strumento { script: "conta_parole.py", ..base },
        "confronta" => Strumento {
            script: "confronta.py",
            con_scelte: false,
            cartella: Some("Confronto"),
            estensioni: &["docx"],
            tipo_sbagliato: "Confronta documenti lavora su file .docx: scegli un .docx nella libreria.",
            ..base
        },
        "correzioni" => Strumento {
            script: "correzioni.py",
            con_scelte: false,
            cartella: Some("Correzioni"),
            estensioni: &["pdf"],
            rapporto: &["_correzioni.txt"],
            tipo_sbagliato: "Elenco correzioni legge i commenti di un PDF: scegli un PDF nella libreria.",
            ..base
        },
        "indice" => Strumento {
            script: "indice.py",
            con_scelte: false,
            cartella: Some("Indice dei nomi"),
            estensioni: &["pdf"],
            rapporto: &["_indice_rapporto.txt"],
            tipo_sbagliato: "L\u{2019}indice dei nomi si fa dal PDF impaginato: scegli un PDF nella libreria.",
            ..base
        },
        "controlla_pdf" => Strumento {
            script: "controlla_pdf.py",
            con_scelte: false,
            cartella: Some("Controllo"),
            estensioni: &["pdf"],
            tipo_sbagliato: "Controlla PDF lavora sul PDF impaginato: scegli un PDF nella libreria.",
            ..base
        },
        "gabarit" => Strumento {
            script: "gabarit.py",
            cartella: Some("Gabarit"),
            // un\'immagine del fronte è facoltativa: con un altro file si fa solo il calcolo
            estensioni: &["jpg", "jpeg", "png", "tif", "tiff"],
            senza_file: true,
            rapporto: &["_misure.txt"],
            ..base
        },
        "ebook" => Strumento {
            script: "ebook.py",
            cartella: Some("Ebook"),
            estensioni: &["pdf"],
            rapporto: &["_ebook.txt"],
            tipo_sbagliato: "Crea ebook parte dal PDF finale del libro: scegli un PDF nella libreria.",
            spec_col_file: true,
            ..base
        },
        "prepara_immagini" => Strumento {
            script: "prepara_immagini.py",
            estensioni: &["docx", "doc", "odt", "rtf", "pdf", "jpg", "jpeg", "png", "tif", "tiff"],
            rapporto: &["_rapporto.txt"],
            tipo_sbagliato: "Prepara immagini lavora su un manoscritto, un PDF o un\u{2019}immagine: scegli uno di questi nella libreria.",
            ..base
        },
        "copertina" => Strumento {
            script: "copertina.py",
            cartella: Some("Copertina"),
            // l\u{2019}immagine del fronte, il PDF interno (formato, pagine, titolo) o il .txt con i testi; anche niente
            estensioni: &["jpg", "jpeg", "png", "tif", "tiff", "pdf", "txt"],
            senza_file: true,
            rapporto: &["_copertina_misure.txt"],
            anteprima: "_copertina_anteprima.pdf",
            spec_col_file: true,
            ..base
        },
        "mockup" => Strumento {
            // Mockup 2D: doppie pagine del PDF impaginato viste dall'alto; il PNG grande è l'ultima riga stampata
            script: "mockup.py",
            cartella: Some("Mockup"),
            estensioni: &["pdf"],
            tipo_sbagliato: "Il Mockup 2D parte dal PDF impaginato del libro: scegli un PDF nella libreria.",
            anteprima: ".png",
            ..base
        },
        "copertina_3d" => Strumento {
            // mockup fotorealistici con Blender (componente facoltativo): l'interfaccia mostra la scheda se manca
            script: "copertina_3d.py",
            cartella: Some("Copertina 3D"),
            estensioni: &["pdf", "jpg", "jpeg", "png"],
            tipo_sbagliato: "Copertina 3D parte dalla copertina (PDF o immagine): scegline una nella libreria.",
            anteprima: ".jpg",
            ..base
        },
        "palette" => Strumento {
            script: "palette.py",
            cartella: Some("Palette"),
            estensioni: &["jpg", "jpeg", "png", "tif", "tiff", "webp", "pdf"],
            rapporto: &["_palette.txt"],
            tipo_sbagliato: "Palette dalla copertina lavora su un\u{2019}immagine o un PDF: scegli la copertina nella libreria.",
            anteprima: "_palette.png",
            ..base
        },
        "miniatura" => Strumento {
            // crea da sé la cartella «<nome> – Miniatura»: con una copertina di Pecia legge le misure accanto al file
            script: "miniatura.py",
            estensioni: &["jpg", "jpeg", "png", "tif", "tiff", "webp", "pdf", "idml"],
            rapporto: &["_miniatura.txt"],
            tipo_sbagliato: "Miniatura in negozio lavora su un\u{2019}immagine o un PDF: scegli la copertina nella libreria.",
            anteprima: "_vetrina.png",
            ..base
        },
        "esporta_social" => Strumento {
            // crea da sé la cartella «<nome> – Social»: con una copertina di Pecia legge le misure accanto al file
            script: "esporta_social.py",
            estensioni: &["jpg", "jpeg", "png", "tif", "tiff", "webp", "pdf", "idml"],
            rapporto: &["_social.txt"],
            tipo_sbagliato: "Esporta per social lavora su un\u{2019}immagine o un PDF: scegli l\u{2019}immagine nella libreria.",
            anteprima: "_provino.png",
            ..base
        },
        _ => return None,
    })
}

pub(crate) const IMMAGINI: &[&str] = &["jpg", "jpeg", "png", "tif", "tiff"];

pub(crate) fn non_disponibile(nome: &str) -> String {
    format!("Lo strumento «{nome}» non è ancora disponibile.")
}

/// Dove stanno il Python incluso e gli script.
/// Nel pacchetto (e con `tauri dev`) sono nelle risorse dell'app: `python/` e `strumenti/`.
/// Per le prove (`cargo test`) si usano le cartelle del repository.
pub(crate) struct Motore {
    pub(crate) python: PathBuf,
    pub(crate) strumenti: PathBuf,
    /// cartella con le parole personali dell'utente (`parole.txt`), se c'è
    pub(crate) parole: Option<PathBuf>,
    /// il Blender da usare (componente facoltativo), solo per gli strumenti che lo chiedono
    pub(crate) blender: Option<PathBuf>,
}

impl Motore {
    pub(crate) fn da_cartella(risorse: &Path) -> Motore {
        Motore { python: risorse.join("python/bin/python3.13"), strumenti: risorse.join("strumenti"), parole: None, blender: None }
    }
    pub(crate) fn del_repository() -> Motore {
        let radice = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
        Motore {
            python: radice.join("../python/incluso/bin/python3.13"),
            strumenti: radice.join("../../strumenti"),
            parole: None,
            blender: None,
        }
    }
    pub(crate) fn dell_app(app: &tauri::AppHandle) -> Motore {
        let mut m = match app.path().resource_dir() {
            Ok(r) if r.join("python").is_dir() => Motore::da_cartella(&r),
            _ => Motore::del_repository(),
        };
        m.parole = cartella_parole(app);
        m
    }

    /// Prepara il comando per uno script. Opzioni di Python:
    /// -B non scrive file .pyc (l'app non deve mai modificare se stessa),
    /// -E -s ignora le impostazioni Python dell'utente, -X utf8 testo sempre in UTF-8.
    pub(crate) fn comando(&self, script: &str) -> Result<Command, String> {
        if !self.python.is_file() {
            return Err("Manca il Python incluso in Pecia: l'app sembra incompleta. Scaricala di nuovo. \
                        (Per chi sviluppa: lancia app/python/prepara.sh.)"
                .into());
        }
        let percorso = self.strumenti.join(script);
        if !percorso.is_file() {
            return Err("Manca il file dello strumento: l'app sembra incompleta. Scaricala di nuovo.".into());
        }
        let mut c = Command::new(&self.python);
        c.args(["-B", "-E", "-s", "-X", "utf8"]).arg(percorso);
        if let Some(p) = &self.parole {
            c.env("PECIA_PAROLE", p);
        }
        if let Some(b) = &self.blender {
            c.env("PECIA_BLENDER", b);
        }
        Ok(c)
    }
}

/// A che punto è uno script: una riga `PECIA_AVANZAMENTO {"fatto": 3, "totale": 12, "testo": "…"}` su stderr
/// (vedi `strumenti/condivisi/avanzamento.py`). `totale` 0: non si sa quanto manca.
#[derive(Clone, Debug, PartialEq, serde::Serialize)]
pub(crate) struct Passo {
    pub(crate) fatto: u64,
    pub(crate) totale: u64,
    pub(crate) testo: String,
}

pub(crate) const PREFISSO_AVANZAMENTO: &str = "PECIA_AVANZAMENTO ";

/// Il JSON di un passo. Ogni valore si converte esplicitamente (un numero può arrivare come testo).
pub(crate) fn passo_da(v: &serde_json::Value) -> Option<Passo> {
    let numero = |x: &serde_json::Value| -> u64 {
        x.as_f64()
            .or_else(|| x.as_str().and_then(|t| t.trim().parse::<f64>().ok()))
            .filter(|n| n.is_finite() && *n > 0.0)
            .map(|n| n as u64)
            .unwrap_or(0)
    };
    let o = v.as_object()?;
    let testo = match &o.get("testo") {
        Some(serde_json::Value::String(t)) => t.trim().to_string(),
        Some(serde_json::Value::Null) | None => String::new(),
        Some(altro) => altro.to_string(),
    };
    Some(Passo { fatto: numero(&v["fatto"]), totale: numero(&v["totale"]), testo })
}

/// Una riga di stderr: Some se è una riga di avanzamento.
pub(crate) fn passo_dalla_riga(riga: &str) -> Option<Passo> {
    let json = riga.trim_end_matches(['\r', '\n']).strip_prefix(PREFISSO_AVANZAMENTO)?;
    passo_da(&serde_json::from_str(json).ok()?)
}

/// La risposta di un lavoro interrotto con «Ferma»: l\u{2019}interfaccia la riconosce e non la mostra come errore.
pub(crate) const FERMATO: &str = "fermato";

/// Un lavoro che si può fermare da un altro filo (il pulsante «Ferma» accanto alla barra).
/// Lo script gira in un gruppo di processi suo: fermarlo ferma anche quello che ha avviato (per esempio Blender).
#[derive(Default)]
pub(crate) struct Fermabile {
    fermato: std::sync::atomic::AtomicBool,
    /// il processo dello script mentre gira
    pid: Mutex<Option<u32>>,
}

impl Fermabile {
    pub(crate) fn ferma(&self) {
        self.fermato.store(true, std::sync::atomic::Ordering::SeqCst);
        let g = self.pid.lock().unwrap_or_else(|e| e.into_inner());
        if let Some(pid) = *g {
            termina_gruppo(pid);
        }
    }
    pub(crate) fn fermato(&self) -> bool {
        self.fermato.load(std::sync::atomic::Ordering::SeqCst)
    }
    fn partito(&self, pid: u32) {
        let mut g = self.pid.lock().unwrap_or_else(|e| e.into_inner());
        *g = Some(pid);
        // «Ferma» premuto mentre si preparavano le cartelle: si ferma subito
        if self.fermato() {
            termina_gruppo(pid);
        }
    }
    fn finito(&self) {
        *self.pid.lock().unwrap_or_else(|e| e.into_inner()) = None;
    }
}

/// Ferma lo script e i processi che ha avviato: prima con garbo, poco dopo per forza.
#[cfg(unix)]
fn termina_gruppo(pid: u32) {
    let Ok(gruppo) = libc::pid_t::try_from(pid) else { return };
    if gruppo <= 1 {
        return;
    }
    // SAFETY: killpg manda solo un segnale al gruppo dello script (creato apposta all\u{2019}avvio)
    unsafe {
        libc::killpg(gruppo, libc::SIGTERM);
    }
    std::thread::spawn(move || {
        std::thread::sleep(std::time::Duration::from_millis(1500));
        // SAFETY: come sopra; se il gruppo non c\u{2019}è più il segnale non va a nessuno
        unsafe {
            libc::killpg(gruppo, libc::SIGKILL);
        }
    });
}

#[cfg(not(unix))]
fn termina_gruppo(pid: u32) {
    let _ = Command::new("taskkill").args(["/PID", &pid.to_string(), "/T", "/F"]).status();
}

/// Avvia il comando e ne legge lo stderr riga per riga mentre gira: le righe di avanzamento vanno ad `avanza`,
/// subito; le altre restano per i messaggi d\u{2019}errore, come con `Command::output`.
pub(crate) fn avvia_e_ascolta(comando: &mut Command, avanza: &dyn Fn(Passo), ferma: &Fermabile) -> std::io::Result<Output> {
    use std::io::{BufRead, Read};
    comando.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped());
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        comando.process_group(0);
    }
    let mut figlio = comando.spawn()?;
    ferma.partito(figlio.id());
    let mut out = figlio.stdout.take().ok_or_else(|| std::io::Error::other("stdout"))?;
    // l\u{2019}uscita si legge a parte, così uno script che scrive molto non si blocca mai
    let lettore = std::thread::spawn(move || {
        let mut v = Vec::new();
        let _ = out.read_to_end(&mut v);
        v
    });
    let mut resto = Vec::new();
    if let Some(err) = figlio.stderr.take() {
        let mut r = std::io::BufReader::new(err);
        let mut riga = Vec::new();
        loop {
            riga.clear();
            match r.read_until(b'\n', &mut riga) {
                Ok(0) | Err(_) => break,
                Ok(_) => {}
            }
            match passo_dalla_riga(&String::from_utf8_lossy(&riga)) {
                Some(p) => avanza(p),
                None => resto.extend_from_slice(&riga),
            }
        }
    }
    let status = figlio.wait();
    ferma.finito();
    let status = status?;
    let stdout = lettore.join().unwrap_or_default();
    Ok(Output { status, stdout, stderr: resto })
}

/// Avviare Python e caricare le librerie costa a ogni cambio dell\u{2019}anteprima. `strumenti/motore.py` le carica
/// una volta sola e resta acceso: per ogni richiesta si sdoppia e la copia esegue lo script come un avvio
/// normale, poi sparisce (nessuno stato resta tra una copertina e l\u{2019}altra). Se il motore non c\u{2019}è o non
/// risponde, si torna ad avviare lo script come sempre: l\u{2019}anteprima rallenta, ma non si rompe mai.
#[cfg(unix)]
pub(crate) mod acceso {
    use super::Motore;
    use std::io::{BufRead, BufReader, Write};
    use std::os::unix::process::ExitStatusExt;
    use std::path::PathBuf;
    use std::process::{Child, ChildStdin, ChildStdout, Command, Output, Stdio};
    use std::sync::Mutex;

    struct Acceso {
        python: PathBuf,
        figlio: Child,
        scrivi: ChildStdin,
        leggi: BufReader<ChildStdout>,
    }

    impl Drop for Acceso {
        fn drop(&mut self) {
            let _ = self.figlio.kill();
            let _ = self.figlio.wait();
        }
    }

    static MOTORE: Mutex<Option<Acceso>> = Mutex::new(None);

    fn avvia(motore: &Motore) -> Option<Acceso> {
        let script = motore.strumenti.join("motore.py");
        if !script.is_file() || !motore.python.is_file() {
            return None;
        }
        let mut figlio = Command::new(&motore.python)
            .args(["-B", "-E", "-s", "-X", "utf8"])
            .arg(script)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()
            .ok()?;
        let scrivi = figlio.stdin.take()?;
        let leggi = BufReader::new(figlio.stdout.take()?);
        Some(Acceso { python: motore.python.clone(), figlio, scrivi, leggi })
    }

    /// Accende il motore in anticipo (all\u{2019}apertura dell\u{2019}app), così il primo cambio è già veloce.
    pub fn prepara(motore: &Motore) {
        let mut g = MOTORE.lock().unwrap_or_else(|e| e.into_inner());
        if g.is_none() {
            *g = avvia(motore);
        }
    }

    /// Esegue con il motore acceso il comando preparato da `Motore::comando`.
    /// None: il motore non c\u{2019}è o non risponde, e il comando va avviato come sempre.
    /// Le righe di avanzamento arrivano prima della risposta, una per riga, e vanno subito ad `avanza`.
    pub fn esegui(motore: &Motore, comando: &Command, avanza: &dyn Fn(super::Passo)) -> Option<Output> {
        let mut argomenti = comando.get_args().map(|a| a.to_string_lossy().into_owned());
        // prima le opzioni di Python messe da `Motore::comando`, poi lo script e i suoi argomenti
        let opzioni: Vec<String> = argomenti.by_ref().take(5).collect();
        if opzioni != ["-B", "-E", "-s", "-X", "utf8"] {
            return None;
        }
        let script = argomenti.next()?;
        let ambiente: serde_json::Map<String, serde_json::Value> = comando
            .get_envs()
            .filter_map(|(k, v)| Some((k.to_string_lossy().into_owned(), v?.to_string_lossy().into_owned().into())))
            .collect();
        let richiesta = serde_json::json!({
            "script": script,
            "argomenti": argomenti.collect::<Vec<_>>(),
            "cartella": comando.get_current_dir().map(|c| c.to_string_lossy().into_owned()).unwrap_or_default(),
            "ambiente": ambiente,
            "rapido": true,
        });
        let mut g = MOTORE.lock().unwrap_or_else(|e| e.into_inner());
        // acceso con un altro Python, o spento nel frattempo: si riaccende
        let vivo = g.as_mut().is_some_and(|a| a.python == motore.python && matches!(a.figlio.try_wait(), Ok(None)));
        if !vivo {
            *g = avvia(motore);
        }
        let a = g.as_mut()?;
        let mut risposta = None;
        if writeln!(a.scrivi, "{richiesta}").is_ok() && a.scrivi.flush().is_ok() {
            loop {
                let mut riga = String::new();
                if !a.leggi.read_line(&mut riga).is_ok_and(|n| n > 0) {
                    break;
                }
                let Ok(r) = serde_json::from_str::<serde_json::Value>(&riga) else { break };
                match r.get("avanzamento") {
                    Some(p) => {
                        if let Some(p) = super::passo_da(p) {
                            avanza(p);
                        }
                    }
                    None => {
                        risposta = Some(r);
                        break;
                    }
                }
            }
        }
        let Some(r) = risposta else {
            *g = None; // la prossima volta si riaccende
            return None;
        };
        let codice = r["codice"].as_i64().unwrap_or(1) as i32;
        Some(Output {
            status: std::process::ExitStatus::from_raw((codice & 0xff) << 8),
            stdout: r["uscita"].as_str().unwrap_or("").as_bytes().to_vec(),
            stderr: r["errori"].as_str().unwrap_or("").as_bytes().to_vec(),
        })
    }
}

#[cfg(not(unix))]
pub(crate) mod acceso {
    use super::Motore;
    pub fn prepara(_: &Motore) {}
    pub fn esegui(_: &Motore, _: &std::process::Command, _: &dyn Fn(super::Passo)) -> Option<std::process::Output> {
        None
    }
}
