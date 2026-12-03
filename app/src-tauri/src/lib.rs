// Pecia – nucleo in Rust.
// Il ponte: avvia gli script di /strumenti con il Python incluso nell'app
// (`--spec` per le opzioni, poi l'esecuzione con le scelte) e passa i risultati all'interfaccia.

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};
use std::sync::Mutex;
use tauri::{Emitter, Manager};

mod componenti;

/// Come si avvia uno strumento e dove mette i risultati.
struct Strumento {
    script: &'static str,
    /// true: lo script ha `--spec` e `--scelte`; false: prende i file come argomenti (opzioni in `con_argomenti`)
    con_scelte: bool,
    /// Some(nome): lavora su copie in una cartella nuova «<file> – <nome>» accanto al file;
    /// None: lo script sceglie da sé dove scrivere (Pulisci crea già la sua cartella)
    cartella: Option<&'static str>,
    /// i tipi di file su cui lavora (vuoto = lo controlla lo script)
    estensioni: &'static [&'static str],
    /// si può usare anche senza un file della libreria (per esempio il calcolo del dorso)
    senza_file: bool,
    /// come finisce il nome del file con il rapporto da mostrare nell'anteprima
    rapporto: &'static [&'static str],
    /// cosa dire se il file scelto è del tipo sbagliato
    tipo_sbagliato: &'static str,
    /// come finisce il nome del file da mostrare come anteprima del risultato (per esempio il PDF della copertina)
    anteprima: &'static str,
    /// le opzioni dipendono dal file scelto (titolo, formato, immagini già proposti): si rileggono se cambia
    spec_col_file: bool,
}

/// Gli strumenti che l'interfaccia può chiedere. Un elenco chiuso:
/// l'interfaccia non può far avviare file a piacere.
fn strumento(nome: &str) -> Option<Strumento> {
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

const IMMAGINI: &[&str] = &["jpg", "jpeg", "png", "tif", "tiff"];

fn non_disponibile(nome: &str) -> String {
    format!("Lo strumento «{nome}» non è ancora disponibile.")
}

/// Dove stanno il Python incluso e gli script.
/// Nel pacchetto (e con `tauri dev`) sono nelle risorse dell'app: `python/` e `strumenti/`.
/// Per le prove (`cargo test`) si usano le cartelle del repository.
struct Motore {
    python: PathBuf,
    strumenti: PathBuf,
    /// cartella con le parole personali dell'utente (`parole.txt`), se c'è
    parole: Option<PathBuf>,
    /// il Blender da usare (componente facoltativo), solo per gli strumenti che lo chiedono
    blender: Option<PathBuf>,
}

impl Motore {
    fn da_cartella(risorse: &Path) -> Motore {
        Motore { python: risorse.join("python/bin/python3.13"), strumenti: risorse.join("strumenti"), parole: None, blender: None }
    }
    fn del_repository() -> Motore {
        let radice = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
        Motore {
            python: radice.join("../python/incluso/bin/python3.13"),
            strumenti: radice.join("../../strumenti"),
            parole: None,
            blender: None,
        }
    }
    fn dell_app(app: &tauri::AppHandle) -> Motore {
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
    fn comando(&self, script: &str) -> Result<Command, String> {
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

/// Chiede a uno strumento la descrizione delle sue opzioni.
/// Errori in italiano semplice, mai tracce tecniche.
#[tauri::command]
async fn leggi_opzioni(app: tauri::AppHandle, strumento: String, file: Option<String>) -> Result<serde_json::Value, String> {
    opzioni_col_file(&Motore::dell_app(&app), &strumento, file.as_deref().unwrap_or(""))
}

/// Le opzioni degli strumenti che si avviano con i file come argomenti (senza `--spec` né `--scelte`).
fn con_argomenti(strumento: &str) -> Option<serde_json::Value> {
    use serde_json::json;
    Some(match strumento {
        "confronta" => json!({
            "titolo": "Confronta documenti",
            "bottone": "Confronta",
            "testo": "Confronta il file scelto nella libreria con un secondo documento: elenca le parole e gli stili che cambiano.",
            "righe": [{
                "tipo": "file", "etichetta": "Secondo documento", "chiave": "secondo",
                "estensioni": ["docx"], "obbligatorio": true,
                "aiuto": "Un file .docx, per esempio l'altra versione dello stesso testo."
            }]
        }),
        "correzioni" => json!({
            "titolo": "Elenco correzioni",
            "bottone": "Crea l'elenco",
            "testo": "Legge i commenti messi sul PDF (note, evidenziazioni, testo barrato) e li trasforma in una lista da spuntare.",
            "righe": []
        }),
        "indice" => json!({
            "titolo": "Indice dei nomi",
            "bottone": "Crea l'indice",
            "testo": "Dal PDF impaginato trova i nomi propri e le pagine. Primo giro: solo il PDF, Pecia propone le voci. Secondo giro: aggiungi l'elenco di voci che hai ripulito.",
            "righe": [{
                "tipo": "file", "etichetta": "Elenco delle voci (facoltativo)", "chiave": "voci",
                "estensioni": ["txt"],
                "aiuto": "Il file «…_indice_voci.txt» del primo giro, dopo che l'hai ripulito."
            }]
        }),
        "controlla_pdf" => json!({
            "titolo": "Controlla PDF",
            "bottone": "Controlla",
            "testo": "Controlli sul PDF impaginato prima della stampa: testo perso o spostato, note, virgolette, righe isolate, pagine bianche e segnature, font non incorporati, immagini RGB o a bassa risoluzione, ISBN.",
            "righe": [
                {"tipo": "popup", "etichetta": "Confronta anche con", "chiave": "confronto",
                 "voci": [["nessuno", "Niente"], ["testo", "Il testo di partenza (.docx)"], ["versione", "Una versione precedente del PDF"]],
                 "aiuto": "Facoltativo: trova il testo perso o cambiato durante l’impaginazione, oppure cosa è cambiato tra due bozze."},
                {"tipo": "file", "etichetta": "Testo di partenza", "chiave": "testo", "estensioni": ["docx"],
                 "obbligatorio": true, "mostra_se": {"chiave": "confronto", "valori": ["testo"]},
                 "aiuto": "Il .docx importato nell’impaginato (per esempio quello uscito da Pulisci)."},
                {"tipo": "file", "etichetta": "Versione precedente", "chiave": "precedente", "estensioni": ["pdf"],
                 "obbligatorio": true, "mostra_se": {"chiave": "confronto", "valori": ["versione"]},
                 "aiuto": "La bozza di prima: il rapporto elenca cosa è cambiato nel PDF scelto nella libreria."}
            ]
        }),
        _ => return None,
    })
}

#[cfg(test)]
fn opzioni_di(motore: &Motore, nome: &str) -> Result<serde_json::Value, String> {
    opzioni_col_file(motore, nome, "")
}

fn opzioni_col_file(motore: &Motore, nome: &str, file: &str) -> Result<serde_json::Value, String> {
    let s = strumento(nome).ok_or_else(|| non_disponibile(nome))?;
    // il file scelto conta solo se è del tipo giusto e c\u{2019}è ancora
    let file = file.trim();
    let file = (s.spec_col_file
        && !file.is_empty()
        && Path::new(file).is_file()
        && (s.estensioni.is_empty() || s.estensioni.contains(&estensione(file).as_str())))
    .then_some(file);
    let mut spec = if s.con_scelte {
        let mut c = motore.comando(s.script)?;
        c.arg("--spec");
        if nome == "copertina" {
            c.arg("tutto");
        }
        if let Some(f) = file {
            c.arg(f);
        }
        let uscita = c
            .output()
            .map_err(|_| "Lo strumento non si avvia. Riprova; se continua, riavvia Pecia.".to_string())?;
        if !uscita.status.success() {
            return Err("Lo strumento non ha risposto come previsto. Riprova tra un momento.".into());
        }
        serde_json::from_slice::<serde_json::Value>(&uscita.stdout)
            .map_err(|_| "Le opzioni dello strumento non sono leggibili. Segnala il problema.".to_string())?
    } else {
        con_argomenti(nome).ok_or_else(|| non_disponibile(nome))?
    };
    if nome == "ebook" {
        adatta_copertina_ebook(&mut spec);
    }
    if nome == "copertina" {
        adatta_copertina(&mut spec, caratteri_installati(motore));
    }
    if s.spec_col_file {
        spec["dipende_dal_file"] = serde_json::Value::Bool(true);
    }
    // l'interfaccia deve sapere se il pulsante funziona anche senza un file scelto
    if s.senza_file {
        spec["senza_file"] = serde_json::Value::Bool(true);
    }
    Ok(spec)
}

// ---- la scheda del libro (struttura del progetto, primo passo): titolo, autore, formato, carta… in un posto solo.
// Gli strumenti (Copertina, Gabarit, Ebook) partono da questi valori; l'interfaccia li mette come valori proposti.
// I menu (stampatore, legatura, formato, carta, lingua) sono presi dagli strumenti stessi, così i valori coincidono.

/// I campi della scheda, nell'ordine in cui si salvano.
const CAMPI_SCHEDA: &[&str] = &[
    "titolo", "sottotitolo", "autore", "curatori", "editore", "collana", "numero", "isbn", "isbn_ebook", "prezzo", "lingua",
    "stampa", "legatura", "aletta", "formato", "formato_altro", "pagine", "carta", "spessore",
];

/// La scheda ripulita: solo i campi noti, ogni valore convertito in testo e senza spazi ai lati; i vuoti non si tengono.
fn pulisci_scheda(v: &serde_json::Value) -> serde_json::Value {
    let mut m = serde_json::Map::new();
    for k in CAMPI_SCHEDA {
        let t = match &v[*k] {
            serde_json::Value::String(s) => s.trim().to_string(),
            serde_json::Value::Number(n) => n.to_string(),
            _ => String::new(),
        };
        if !t.is_empty() {
            m.insert(k.to_string(), serde_json::json!(t));
        }
    }
    serde_json::Value::Object(m)
}

/// Le righe di una descrizione delle opzioni, anche quando sono divise in schede.
fn righe_di(spec: &serde_json::Value) -> Vec<serde_json::Value> {
    match spec["schede"].as_array() {
        Some(sc) => sc.iter().flat_map(|x| x["righe"].as_array().cloned().unwrap_or_default()).collect(),
        None => spec["righe"].as_array().cloned().unwrap_or_default(),
    }
}

/// Le righe di uno strumento con queste chiavi, senza valore proposto e con «—» come prima voce dei menu:
/// una scheda nuova è vuota, non piena dei valori di partenza degli strumenti.
fn righe_per_la_scheda(spec: &serde_json::Value, chiavi: &[&str]) -> Vec<serde_json::Value> {
    righe_di(spec)
        .into_iter()
        .filter(|r| r["chiave"].as_str().is_some_and(|k| chiavi.contains(&k)))
        .map(|mut r| {
            if let Some(o) = r.as_object_mut() {
                o.remove("predefinito");
                o.remove("dipende_da");
                o.remove("predefiniti");
            }
            if let Some(voci) = r["voci"].as_array() {
                let mut v = vec![serde_json::json!(["", "\u{2014}"])];
                v.extend(voci.iter().filter(|x| x[0].as_str() != Some("")).cloned());
                r["voci"] = serde_json::json!(v);
            }
            r
        })
        .collect()
}

fn scheda_di(motore: &Motore) -> Result<serde_json::Value, String> {
    use serde_json::json;
    let gabarit = opzioni_col_file(motore, "gabarit", "")?;
    let ebook = opzioni_col_file(motore, "ebook", "")?;
    let campo = |chiave: &str, etichetta: &str, suggerimento: &str, aiuto: &str| {
        let mut r = json!({"tipo": "campo", "chiave": chiave, "etichetta": etichetta});
        if !suggerimento.is_empty() {
            r["suggerimento"] = json!(suggerimento);
        }
        if !aiuto.is_empty() {
            r["aiuto"] = json!(aiuto);
        }
        r
    };
    let sezione = |e: &str| json!({"tipo": "sezione", "etichetta": e});
    let mut righe = vec![
        sezione("Il libro"),
        campo("titolo", "Titolo", "", ""),
        campo("sottotitolo", "Sottotitolo", "", ""),
        campo("autore", "Autore", "", ""),
        campo("curatori", "A cura di", "", ""),
        campo("editore", "Editore", "", ""),
        campo("collana", "Collana", "", ""),
        campo("numero", "Numero nella collana", "", ""),
        sezione("Codici e prezzo"),
        campo("isbn", "ISBN del libro stampato", "978-88-\u{2026}", ""),
        campo("isbn_ebook", "ISBN dell\u{2019}ebook", "facoltativo", "Diverso da quello del libro stampato."),
        campo("prezzo", "Prezzo", "16", "Solo il numero: la copertina lo scrive con la valuta."),
        sezione("Lingua"),
    ];
    let mut lingua = righe_per_la_scheda(&ebook, &["lingua"]);
    if let Some(r) = lingua.first_mut() {
        r["aiuto"] = json!("La lingua del testo.");
    }
    righe.extend(lingua);
    righe.push(sezione("Stampa e formato"));
    righe.extend(righe_per_la_scheda(&gabarit, &["stampa", "legatura", "aletta", "formato", "formato_altro", "pagine", "carta", "spessore"]));
    righe.push(json!({"tipo": "info", "etichetta": "Copertina, Gabarit ed Ebook partono da questi dati. Se ne cambi uno dentro uno strumento, il cambio vale solo l\u{00ec}."}));
    Ok(json!({
        "titolo": "Scheda del libro",
        "bottone": "",
        "testo": "I dati del libro in un posto solo: si scrivono una volta e li usano tutti gli strumenti.",
        "righe": righe,
        "senza_file": true
    }))
}

#[tauri::command]
async fn opzioni_scheda(app: tauri::AppHandle) -> Result<serde_json::Value, String> {
    scheda_di(&Motore::dell_app(&app))
}

/// Nell'app i file arrivano dalla libreria, non dal Finder: la copertina si sceglie dalla libreria
/// (anche aperta, con quarta e dorso) oppure non c'è. Lo script resta quello di sempre.
fn adatta_copertina_ebook(spec: &mut serde_json::Value) {
    use serde_json::json;
    let Some(righe) = spec["righe"].as_array_mut() else { return };
    let Some(i) = righe.iter().position(|r| r["chiave"] == "copertina") else { return };
    righe[i]["voci"] = json!([["no", "Nessuna"], ["scegli", "Un file della libreria"]]);
    righe[i]["aiuto"] = json!("Anche la copertina aperta (quarta, dorso e fronte): il fronte lo ritaglia Pecia.");
    righe.insert(
        i + 1,
        json!({"tipo": "file", "etichetta": "File della copertina", "chiave": "file_copertina",
               "estensioni": ["jpg", "jpeg", "png", "tif", "tiff", "pdf"], "obbligatorio": true,
               "mostra_se": {"chiave": "copertina", "valori": ["scegli"]},
               "aiuto": "Un\u{2019}immagine o un PDF."}),
    );
}

/// I caratteri installati, con i loro stili: per le tendine «Carattere» e «Stile».
/// L'elenco dei caratteri si rilegge solo se è cambiata una delle cartelle dei caratteri.
fn caratteri_installati(motore: &Motore) -> serde_json::Value {
    static VISTI: Mutex<Option<(Vec<Option<std::time::SystemTime>>, serde_json::Value)>> = Mutex::new(None);
    let casa = std::env::var("HOME").unwrap_or_default();
    let quando: Vec<_> = ["/Library/Fonts".to_string(), format!("{casa}/Library/Fonts")]
        .iter()
        .map(|c| std::fs::metadata(c).and_then(|m| m.modified()).ok())
        .collect();
    let mut visti = VISTI.lock().unwrap_or_else(|e| e.into_inner());
    if let Some((_, v)) = visti.as_ref().filter(|(q, _)| *q == quando) {
        return v.clone();
    }
    let elenco: serde_json::Value = motore
        .comando("caratteri.py")
        .ok()
        .and_then(|mut c| c.output().ok())
        .filter(|u| u.status.success())
        .and_then(|u| serde_json::from_slice(&u.stdout).ok())
        .unwrap_or_else(|| serde_json::json!({}));
    // un elenco vuoto (qualcosa non ha funzionato) non si ricorda
    if elenco.as_object().is_none_or(|o| !o.is_empty()) {
        *visti = Some((quando, elenco.clone()));
    }
    elenco
}

/// Crea copertina nell\u{2019}app: le immagini si scelgono dalla libreria (non dal Finder), i testi non citano un
/// programma solo, i caratteri arrivano già con i loro stili e il centro mostra l\u{2019}anteprima dal vivo.
fn adatta_copertina(spec: &mut serde_json::Value, caratteri: serde_json::Value) {
    use serde_json::{Value, json};
    let neutro = |t: &str| {
        t.replace("in Affinity", "nel programma di impaginazione")
            .replace("Affinity", "il programma di impaginazione")
            .replace(" nel Finder", "")
    };
    if let Some(schede) = spec["schede"].as_array_mut() {
        for scheda in schede {
            let Some(righe) = scheda["righe"].as_array_mut() else { continue };
            righe.retain(|r| r["tipo"] != "pulsante");
            for r in righe.iter_mut() {
                for campo in ["etichetta", "aiuto"] {
                    if let Some(t) = r[campo].as_str() {
                        let n = neutro(t);
                        r[campo] = Value::String(n);
                    }
                }
                if r["tipo"] == "info" && r["etichetta"].as_str().is_some_and(|t| t.starts_with("Nessuna immagine")) {
                    r["etichetta"] = json!("Nessuna immagine: la copertina avrà cornici vuote da riempire. Puoi sceglierne qui sotto, dalla libreria o dal Mac.");
                }
                if r["slot"] == true {
                    let n = r["slot_n"].as_u64().unwrap_or(1);
                    r["chiave_file"] = json!(format!("extra{n}"));
                    r["etichetta"] = json!(format!("Immagine {n}"));
                }
            }
        }
    }
    spec["caratteri"] = caratteri;
    spec["dal_vivo"] = Value::Bool(true);
}

/// Le immagini scelte nel pannello di Crea copertina (chiavi `extra1`…`extra4`, ruoli in `img…`): si tolgono i
/// posti vuoti, così lo script le trova in fila; con `copia` vanno nella cartella dei risultati come il file scelto.
fn prepara_immagini_copertina(
    scelte: &mut HashMap<String, String>,
    primo_e_immagine: bool,
    primo: Option<&Path>,
    copia: Option<&Path>,
) -> Result<(), String> {
    let n0 = usize::from(primo_e_immagine);
    let mut scelte_img = vec![];
    for k in 1..=4 {
        let p = scelte.remove(&format!("extra{k}")).unwrap_or_default();
        let ruolo = scelte.remove(&format!("img{}", n0 + k)).unwrap_or_else(|| "quarta".into());
        let p = p.trim().to_string();
        if p.is_empty() || primo.is_some_and(|f| f == Path::new(&p)) || !IMMAGINI.contains(&estensione(&p).as_str()) {
            continue;
        }
        if !Path::new(&p).is_file() {
            return Err("Un\u{2019}immagine della copertina non si trova più: è stata spostata o cancellata?".into());
        }
        scelte_img.push((p, ruolo));
    }
    let evita = primo.and_then(|p| p.file_name()).map(|n| n.to_string_lossy().into_owned());
    for (j, (p, ruolo)) in scelte_img.into_iter().enumerate() {
        let p = match copia {
            Some(c) => copia_in(c, &p, evita.as_deref())?.to_string_lossy().into_owned(),
            None => p,
        };
        scelte.insert(format!("extra{}", j + 1), p);
        scelte.insert(format!("img{}", n0 + j + 1), ruolo);
    }
    Ok(())
}

#[derive(serde::Serialize, Debug)]
struct Risultato {
    /// l'ultimo file prodotto (l'ultima riga stampata dallo script)
    uscita: String,
    /// la cartella dove sono finiti i risultati
    cartella: String,
    /// il testo del rapporto, se c'è
    rapporto: String,
    /// il file da mostrare come anteprima, se lo strumento ne fa uno (vuoto altrimenti)
    anteprima: String,
}

/// Fa girare uno strumento su un file (o senza, se lo strumento lo permette), con le scelte fatte nel pannello.
/// Protocolli degli script: `script FILE --scelte "chiave=valore<TAB>…"` oppure `script FILE [ALTRI FILE]`;
/// l'ultima riga stampata è il risultato.
#[tauri::command]
async fn esegui_strumento(
    app: tauri::AppHandle,
    strumento: String,
    file: Option<String>,
    scelte: HashMap<String, String>,
    progetto: Option<String>,
    precedente: Option<Precedente>,
) -> Result<Risultato, String> {
    let documenti = app.path().document_dir().unwrap_or_else(|_| std::env::temp_dir());
    let mut motore = Motore::dell_app(&app);
    if strumento == "copertina_3d" {
        motore.blender = componenti::blender_in_uso(&luoghi(&app));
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
    let r = esegui_in(&motore, &strumento, &file, &scelte, &documenti.join("Pecia"), None, uscite.as_deref(), &avanza);
    if let (Err(_), Some((copia, originali))) = (&r, &copia) {
        togli_se_doppione(copia, originali);
    }
    r
}

/// Dove era finito il lavoro di prima (lo dice l\u{2019}interfaccia, dal risultato che ha).
#[derive(serde::Deserialize)]
struct Precedente {
    cartella: String,
    uscita: String,
}

/// Le uscite di un progetto salvato (struttura del progetto, passo 3): una cartella sola accanto al `.pecia`,
/// «Libro – Uscite», con dentro una cartella per file e strumento («romanzo – Pulisci»). Le fonti restano dove sono.
fn uscite_del_progetto(progetto: &Path) -> PathBuf {
    let nome = progetto.file_stem().map(|n| n.to_string_lossy().into_owned()).unwrap_or_else(|| "Progetto".into());
    progetto.parent().unwrap_or(Path::new(".")).join(format!("{nome} \u{2013} Uscite"))
}

/// Quando è stato cambiato l\u{2019}ultima volta ogni file (millisecondi dal 1970): serve a capire se
/// un\u{2019}operazione fatta prima è «da rifare». I file che non si leggono non ci sono.
#[tauri::command]
fn date_dei_file(percorsi: Vec<String>) -> HashMap<String, f64> {
    percorsi
        .into_iter()
        .filter_map(|p| {
            let quando = std::fs::metadata(&p).ok()?.modified().ok()?;
            let ms = quando.duration_since(std::time::UNIX_EPOCH).ok()?.as_millis() as f64;
            Some((p, ms))
        })
        .collect()
}

/// A che punto è uno script: una riga `PECIA_AVANZAMENTO {"fatto": 3, "totale": 12, "testo": "…"}` su stderr
/// (vedi `strumenti/condivisi/avanzamento.py`). `totale` 0: non si sa quanto manca.
#[derive(Clone, Debug, PartialEq, serde::Serialize)]
struct Passo {
    fatto: u64,
    totale: u64,
    testo: String,
}

const PREFISSO_AVANZAMENTO: &str = "PECIA_AVANZAMENTO ";

/// Il JSON di un passo. Ogni valore si converte esplicitamente (un numero può arrivare come testo).
fn passo_da(v: &serde_json::Value) -> Option<Passo> {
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
fn passo_dalla_riga(riga: &str) -> Option<Passo> {
    let json = riga.trim_end_matches(['\r', '\n']).strip_prefix(PREFISSO_AVANZAMENTO)?;
    passo_da(&serde_json::from_str(json).ok()?)
}

/// Avvia il comando e ne legge lo stderr riga per riga mentre gira: le righe di avanzamento vanno ad `avanza`,
/// subito; le altre restano per i messaggi d\u{2019}errore, come con `Command::output`.
fn avvia_e_ascolta(comando: &mut Command, avanza: &dyn Fn(Passo)) -> std::io::Result<Output> {
    use std::io::{BufRead, Read};
    comando.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped());
    let mut figlio = comando.spawn()?;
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
    let status = figlio.wait()?;
    let stdout = lettore.join().unwrap_or_default();
    Ok(Output { status, stdout, stderr: resto })
}

#[derive(serde::Serialize, serde::Deserialize, Debug, Clone)]
struct Anteprima {
    nome: String,
    /// l'immagine come «data:image/jpeg;base64,…», pronta per l'interfaccia
    img: String,
}

/// Le anteprime da mostrare al centro: un\u{2019}immagine, la prima pagina di un PDF o le immagini di una cartella.
/// Per tutto il resto (un .docx, un .epub…) l\u{2019}elenco è vuoto: l\u{2019}anteprima è solo un aiuto, mai un errore.
#[tauri::command]
async fn anteprime(app: tauri::AppHandle, percorso: String, lato: u32) -> Vec<Anteprima> {
    anteprime_di(&Motore::dell_app(&app), &percorso, lato)
}

/// Le tabelle di conversione del colore di un profilo di stampa, per il selettore colore (sRGB ↔ CMYK).
/// Si calcolano una volta: poi l\u{2019}interfaccia le interpola mentre si trascinano gli slider.
#[tauri::command]
async fn tabelle_colore(app: tauri::AppHandle, profilo: String) -> Result<serde_json::Value, String> {
    tabelle_colore_di(&Motore::dell_app(&app), &profilo)
}

fn tabelle_colore_di(motore: &Motore, profilo: &str) -> Result<serde_json::Value, String> {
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
const ANTEPRIME_RICORDATE: usize = 24;
type ChiaveAnteprima = (String, u32, std::time::SystemTime, u64);

fn anteprime_di(motore: &Motore, percorso: &str, lato: u32) -> Vec<Anteprima> {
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

fn anteprime_nuove(motore: &Motore, percorso: &str, lato: u32) -> Vec<Anteprima> {
    let Ok(mut c) = motore.comando("anteprima.py") else { return vec![] };
    let Ok(uscita) = c.arg(percorso).arg(lato.clamp(100, 2000).to_string()).output() else { return vec![] };
    if !uscita.status.success() {
        return vec![];
    }
    serde_json::from_slice(&uscita.stdout).unwrap_or_default()
}

// ---- Modifica copertina: le scelte salvate accanto alla copertina

/// Il file delle scelte, accanto all\u{2019}IDML: «<nome>_copertina.idml» → «<nome>_copertina.pecia».
/// Dentro: il file di partenza e le immagini con il solo nome (la cartella si può spostare), e tutte le scelte.
fn salva_scelte_copertina(idml: &Path, primo: Option<&Path>, scelte: &HashMap<String, String>) {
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
fn scelte_salvate_in(cartella: &Path) -> Option<PathBuf> {
    let mut v: Vec<PathBuf> = std::fs::read_dir(cartella)
        .ok()?
        .flatten()
        .map(|e| e.path())
        .filter(|f| f.extension().is_some_and(|e| e == "pecia"))
        .collect();
    v.sort();
    v.into_iter().next()
}

const VERSIONI: &str = "Versioni precedenti";

/// Copia tutto quello che c'è in una cartella (sottocartelle comprese), saltando le versioni già conservate.
fn copia_tutto(da: &Path, a: &Path) -> std::io::Result<()> {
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
fn conserva_versione(cartella: &Path) -> Option<PathBuf> {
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
fn conserva_precedente(file: &Path, radice: &Path, cartella: &Path, uscita: &Path) -> Option<PathBuf> {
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

/// Se il lavoro nuovo non è riuscito e non ha toccato niente, la copia appena fatta si toglie (è un doppione).
fn togli_se_doppione(copia: &Path, originali: &Path) {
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
struct Riapertura {
    /// il file di partenza della copertina (dentro la sua cartella), vuoto se era fatta senza file
    file: String,
    /// le scelte di allora, con le immagini già come percorsi completi e la cartella dove rifarla
    scelte: HashMap<String, String>,
}

/// Riapre una copertina fatta con Pecia: dal file «….pecia», dall\u{2019}IDML, dal PDF d\u{2019}anteprima o da un
/// qualsiasi file della sua cartella.
#[tauri::command]
fn riapri_copertina(percorso: String) -> Result<Riapertura, String> {
    riapri(Path::new(&percorso))
}

fn riapri(percorso: &Path) -> Result<Riapertura, String> {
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

/// Il nome di una cartella della libreria ripulito: parti separate da «/», senza spazi in più né parti vuote.
fn nome_cartella(c: &str) -> String {
    c.split('/').map(str::trim).filter(|x| !x.is_empty()).collect::<Vec<_>>().join("/")
}

/// Le cartelle della libreria e la cartella di ogni file, ripulite: ogni cartella usata c'è con tutte quelle
/// che la contengono, in ordine alfabetico; i file che non sono in libreria si dimenticano.
fn pulisci_cartelle(st: &serde_json::Value, libreria: &[String]) -> (Vec<String>, serde_json::Map<String, serde_json::Value>) {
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

const RUOLI: &[&str] = &["manoscritto", "interno", "copertina", "immagini", "materiali", "altri"];

/// Il ruolo di ogni file della libreria (solo ruoli noti) e i file con il ruolo ancora da confermare.
/// Un file senza ruolo resta senza: l'interfaccia lo fa riconoscere.
fn pulisci_ruoli(st: &serde_json::Value, libreria: &[String]) -> (serde_json::Map<String, serde_json::Value>, Vec<String>) {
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
struct Riconosciuto {
    percorso: String,
    ruolo: String,
    /// Pecia non è sicura: chiede di confermare
    incerto: bool,
    /// le pagine, per i PDF (0 = non è un PDF o non si legge)
    pagine: u32,
}

/// Il ruolo che si capisce dal file senza aprirlo (tutti tranne i PDF): (ruolo, incerto).
fn ruolo_senza_aprire(p: &Path) -> (&'static str, bool) {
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
fn ruolo_di_pdf(info: &serde_json::Value) -> (&'static str, bool, u32) {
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

fn riconosci_di(motore: &Motore, percorsi: &[String]) -> Vec<Riconosciuto> {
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
async fn riconosci_file(app: tauri::AppHandle, percorsi: Vec<String>) -> Vec<Riconosciuto> {
    let motore = Motore::dell_app(&app);
    tauri::async_runtime::spawn_blocking(move || riconosci_di(&motore, &percorsi)).await.unwrap_or_default()
}

#[derive(serde::Serialize, Debug, PartialEq)]
struct Stato {
    /// lo stato con i file che ci sono ancora
    stato: serde_json::Value,
    /// i file della libreria che non si trovano più (tolti)
    mancanti: Vec<String>,
}

/// Toglie dallo stato i file della libreria spariti e i risultati il cui file d'uscita non c'è più.
fn pulisci_stato(mut st: serde_json::Value) -> Stato {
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
struct Sessione {
    /// lo stato com'era, i file spariti già tolti
    stato: serde_json::Value,
    /// quanti file non si trovano più (spostati o cancellati) e sono stati tolti
    mancanti: usize,
    /// il progetto che era aperto, se c'è ancora; vuoto = senza titolo
    progetto: String,
}

fn leggi_file_sessione(file: &Path) -> Sessione {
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
fn leggi_sessione(app: tauri::AppHandle) -> Sessione {
    leggi_file_sessione(&cartella_base(&app).join("libreria.json"))
}

#[tauri::command]
fn salva_sessione(app: tauri::AppHandle, stato: serde_json::Value, progetto: Option<String>) -> Result<(), String> {
    let dati = serde_json::json!({ "progetto": progetto.unwrap_or_default(), "stato": stato });
    scrivi_json(&cartella_base(&app).join("libreria.json"), &dati).map_err(|_| "Il lavoro non si può ricordare per il prossimo avvio. Salva il progetto.".to_string())
}

/// Scrive prima in un file accanto e poi lo mette al posto giusto: un file a metà non resta mai.
fn scrivi_json(file: &Path, dati: &serde_json::Value) -> std::io::Result<()> {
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

const QUI: &str = "./";

fn relativi(v: &serde_json::Value, cartella: &Path) -> serde_json::Value {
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

fn completi(v: &serde_json::Value, cartella: &Path) -> serde_json::Value {
    use serde_json::Value as V;
    match v {
        V::String(s) if s.starts_with(QUI) => V::String(cartella.join(&s[QUI.len()..]).to_string_lossy().into_owned()),
        V::Array(a) => V::Array(a.iter().map(|x| completi(x, cartella)).collect()),
        V::Object(o) => V::Object(o.iter().map(|(k, x)| (k.clone(), completi(x, cartella))).collect()),
        _ => v.clone(),
    }
}

fn con_estensione_pecia(percorso: &str) -> PathBuf {
    let p = PathBuf::from(percorso);
    if p.extension().is_some_and(|e| e.eq_ignore_ascii_case("pecia")) { p } else { PathBuf::from(format!("{percorso}.pecia")) }
}

fn scrivi_progetto(file: &Path, stato: &serde_json::Value) -> Result<(), String> {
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
struct Progetto {
    /// il file del progetto, percorso completo
    percorso: String,
    stato: serde_json::Value,
    /// i file del progetto che non si trovano più
    mancanti: Vec<String>,
}

fn leggi_progetto_da(file: &Path) -> Result<Progetto, String> {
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
fn apri_progetto(app: tauri::AppHandle, percorso: String) -> Result<Progetto, String> {
    let p = leggi_progetto_da(Path::new(&percorso))?;
    ricorda_recente(&app, &p.percorso);
    Ok(p)
}

/// Salva il progetto e restituisce dove l\u{2019}ha salvato (con l\u{2019}estensione «.pecia» aggiunta se mancava).
#[tauri::command]
fn salva_progetto(app: tauri::AppHandle, percorso: String, stato: serde_json::Value) -> Result<String, String> {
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
const COLLEGATI: &str = "File collegati";

#[derive(serde::Serialize, Debug)]
struct Raccolta {
    /// la cartella creata
    cartella: String,
    /// il progetto dentro la raccolta
    progetto: String,
    /// quanti file copiati (libreria e file collegati)
    file: usize,
    /// quanti byte copiati
    byte: u64,
}

/// Un nome libero in `dir`: «nome.ext», poi «nome 2.ext», «nome 3.ext»…
fn nome_libero(dir: &Path, nome: &str, presi: &mut std::collections::HashSet<PathBuf>) -> PathBuf {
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
fn sostituisci(v: &serde_json::Value, mappa: &HashMap<String, String>) -> serde_json::Value {
    use serde_json::Value as V;
    match v {
        V::String(s) => mappa.get(s).map(|n| V::String(n.clone())).unwrap_or_else(|| v.clone()),
        V::Array(a) => V::Array(a.iter().map(|x| sostituisci(x, mappa)).collect()),
        V::Object(o) => V::Object(o.iter().map(|(k, x)| (mappa.get(k).cloned().unwrap_or_else(|| k.clone()), sostituisci(x, mappa))).collect()),
        _ => v.clone(),
    }
}

/// I percorsi completi di file esistenti nelle scelte degli strumenti (immagini della copertina…).
fn file_nelle_scelte(v: &serde_json::Value, trovati: &mut Vec<String>) {
    use serde_json::Value as V;
    match v {
        V::String(s) if s.starts_with('/') && Path::new(s).is_file() && !trovati.contains(s) => trovati.push(s.clone()),
        V::Array(a) => a.iter().for_each(|x| file_nelle_scelte(x, trovati)),
        V::Object(o) => o.values().for_each(|x| file_nelle_scelte(x, trovati)),
        _ => {}
    }
}

fn raccogli_in(progetto: &Path, stato: &serde_json::Value, destinazione: &Path) -> Result<Raccolta, String> {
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

fn raccogli_dentro(cartella: &Path, nome: &str, stato: &serde_json::Value) -> Result<Raccolta, String> {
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
async fn raccogli_file(progetto: String, stato: serde_json::Value, destinazione: String) -> Result<Raccolta, String> {
    tauri::async_runtime::spawn_blocking(move || raccogli_in(Path::new(&progetto), &stato, Path::new(&destinazione)))
        .await
        .map_err(|_| "La raccolta si è interrotta.".to_string())?
}

// ---- importare una cartella intera nella libreria

/// I tipi di file che la libreria accetta (gli stessi della pagina).
const TIPI_LIBRERIA: &[&str] = &["docx", "doc", "odt", "rtf", "pdf", "png", "jpg", "jpeg", "tif", "tiff", "txt", "idml", "pecia"];
const MASSIMO_CARTELLA: usize = 500;

#[derive(serde::Serialize, Debug, PartialEq)]
struct ContenutoCartella {
    /// i file ammessi, anche nelle sottocartelle, in ordine alfabetico
    file: Vec<String>,
    /// true se la cartella ne aveva più del massimo e ne sono stati presi solo i primi
    troncata: bool,
}

/// Una cartella di uscita di Pecia («libro – Pulisci», «… – Social»), o le versioni precedenti: non si importano.
fn cartella_da_saltare(nome: &str) -> bool {
    nome.starts_with('.') || nome == "Versioni precedenti" || nome.contains(" \u{2013} ")
}

fn elenca_cartella_da(radice: &Path) -> Result<ContenutoCartella, String> {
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
fn elenca_cartella(percorso: String) -> Option<ContenutoCartella> {
    let p = Path::new(&percorso);
    if p.is_dir() { elenca_cartella_da(p).ok() } else { None }
}

// ---- Apri recenti: gli ultimi dieci progetti, il più recente in alto

const QUANTI_RECENTI: usize = 10;

fn leggi_recenti_da(file: &Path) -> Vec<String> {
    let v: Vec<String> = std::fs::read(file).ok().and_then(|b| serde_json::from_slice(&b).ok()).unwrap_or_default();
    v.into_iter().filter(|p| Path::new(p).is_file()).take(QUANTI_RECENTI).collect()
}

fn aggiungi_recente(file: &Path, percorso: &str) {
    let mut v = leggi_recenti_da(file);
    v.retain(|p| p != percorso);
    v.insert(0, percorso.to_string());
    v.truncate(QUANTI_RECENTI);
    let _ = scrivi_json(file, &serde_json::json!(v));
}

fn ricorda_recente(app: &tauri::AppHandle, percorso: &str) {
    aggiungi_recente(&cartella_base(app).join("recenti.json"), percorso);
}

#[tauri::command]
fn leggi_recenti(app: tauri::AppHandle) -> Vec<String> {
    leggi_recenti_da(&cartella_base(&app).join("recenti.json"))
}

#[tauri::command]
fn cancella_recenti(app: tauri::AppHandle) {
    let _ = scrivi_json(&cartella_base(&app).join("recenti.json"), &serde_json::json!([]));
}

// ---- il menu del Mac. I nomi delle voci arrivano dall\u{2019}interfaccia (italiano o inglese); quando si sceglie
// una voce, l\u{2019}interfaccia riceve l\u{2019}evento «menu» con il suo nome e fa il resto (anche chiedere se salvare).

#[tauri::command]
fn aggiorna_menu(
    app: tauri::AppHandle,
    voci: HashMap<String, String>,
    recenti: Vec<String>,
    scorciatoie: HashMap<String, String>,
    strumenti: Vec<(String, String)>,
) -> Result<(), String> {
    costruisci_menu(&app, &voci, &recenti, &scorciatoie, &strumenti).map_err(|_| "Il menu non si può preparare.".to_string())
}

fn costruisci_menu(
    app: &tauri::AppHandle,
    voci: &HashMap<String, String>,
    recenti: &[String],
    scorciatoie: &HashMap<String, String>,
    strumenti: &[(String, String)],
) -> tauri::Result<()> {
    use tauri::menu::{Menu, MenuItem, PredefinedMenuItem, Submenu};
    let v = |k: &str| voci.get(k).cloned().unwrap_or_else(|| k.to_string());
    // una combinazione che il sistema non capisce non deve far sparire il menu: la voce resta senza
    let con_nome = |id: &str, nome: String| {
        let combo = scorciatoie.get(id).map(String::as_str).filter(|s| !s.is_empty());
        MenuItem::with_id(app, id, &nome, true, combo).or_else(|_| MenuItem::with_id(app, id, &nome, true, None::<&str>))
    };
    let voce = |id: &str| con_nome(id, v(id));

    let pecia = Submenu::with_items(app, "Pecia", true, &[
        &PredefinedMenuItem::about(app, Some(&v("info")), None)?,
        &PredefinedMenuItem::separator(app)?,
        &voce("impostazioni")?,
        &PredefinedMenuItem::separator(app)?,
        &PredefinedMenuItem::services(app, Some(&v("servizi")))?,
        &PredefinedMenuItem::separator(app)?,
        &PredefinedMenuItem::hide(app, Some(&v("nascondi")))?,
        &PredefinedMenuItem::hide_others(app, Some(&v("nascondi_altre")))?,
        &PredefinedMenuItem::show_all(app, Some(&v("mostra_tutte")))?,
        &PredefinedMenuItem::separator(app)?,
        &MenuItem::with_id(app, "esci", v("esci"), true, Some("CmdOrCtrl+Q"))?,
    ])?;

    let recenti_menu = Submenu::with_id(app, "recenti", v("apri_recenti"), true)?;
    for p in recenti {
        let nome = Path::new(p).file_stem().map(|n| n.to_string_lossy().into_owned()).unwrap_or_else(|| p.clone());
        recenti_menu.append(&MenuItem::with_id(app, format!("recente:{p}"), nome, true, None::<&str>)?)?;
    }
    if !recenti.is_empty() {
        recenti_menu.append(&PredefinedMenuItem::separator(app)?)?;
    }
    recenti_menu.append(&MenuItem::with_id(app, "cancella_recenti", v("cancella_recenti"), !recenti.is_empty(), None::<&str>)?)?;

    let file = Submenu::with_items(app, v("menu_file"), true, &[
        &voce("nuovo")?,
        &voce("apri")?,
        &recenti_menu,
        &PredefinedMenuItem::separator(app)?,
        &voce("chiudi_progetto")?,
        &voce("salva")?,
        &voce("salva_con_nome")?,
        &PredefinedMenuItem::separator(app)?,
        &voce("aggiungi_file")?,
        &voce("aggiungi_cartella")?,
        &voce("raccogli")?,
        &PredefinedMenuItem::separator(app)?,
        &voce("scheda")?,
        &voce("mostra_finder")?,
        &voce("rimuovi")?,
    ])?;

    // senza il menu Modifica, Copia e Incolla smettono di funzionare nei campi di testo
    let modifica = Submenu::with_items(app, v("menu_modifica"), true, &[
        &PredefinedMenuItem::undo(app, Some(&v("annulla")))?,
        &PredefinedMenuItem::redo(app, Some(&v("ripeti")))?,
        &PredefinedMenuItem::separator(app)?,
        &PredefinedMenuItem::cut(app, Some(&v("taglia")))?,
        &PredefinedMenuItem::copy(app, Some(&v("copia")))?,
        &PredefinedMenuItem::paste(app, Some(&v("incolla")))?,
        &PredefinedMenuItem::select_all(app, Some(&v("seleziona_tutto")))?,
    ])?;

    // gli strumenti: la ricerca, l\u{2019}avvio e una voce per ognuno (così ognuno può avere la sua scorciatoia)
    let apri_menu = Submenu::with_id(app, "apri_strumento", v("apri_strumento"), true)?;
    for (id, nome) in strumenti {
        apri_menu.append(&con_nome(&format!("strumento:{id}"), nome.clone())?)?;
    }
    let menu_strumenti = Submenu::with_items(app, v("menu_strumenti"), true, &[
        &voce("cerca_strumento")?,
        &apri_menu,
        &PredefinedMenuItem::separator(app)?,
        &voce("avvia")?,
    ])?;

    let vista = Submenu::with_items(app, v("menu_vista"), true, &[
        &voce("anteprima_grande")?,
        &PredefinedMenuItem::separator(app)?,
        &voce("zoom_piu")?,
        &voce("zoom_meno")?,
        &voce("zoom_zero")?,
    ])?;

    let finestra = Submenu::with_items(app, v("menu_finestra"), true, &[
        &PredefinedMenuItem::minimize(app, Some(&v("contrai")))?,
        &PredefinedMenuItem::maximize(app, Some(&v("ingrandisci")))?,
        &PredefinedMenuItem::separator(app)?,
        &PredefinedMenuItem::fullscreen(app, Some(&v("schermo_intero")))?,
    ])?;

    app.set_menu(Menu::with_items(app, &[&pecia, &file, &modifica, &menu_strumenti, &vista, &finestra])?)?;
    Ok(())
}

#[derive(serde::Serialize, Debug)]
struct DalVivo {
    /// la copertina com\u{2019}è venuta, come immagine pronta per l\u{2019}interfaccia
    img: String,
    /// le misure e i controlli (dorso, colori, immagini piccole…)
    rapporto: String,
}

/// L\u{2019}anteprima dal vivo di Crea copertina: rifà la copertina con le scelte del momento in una cartella
/// provvisoria (mai accanto ai file dell\u{2019}utente) e restituisce la prima pagina dell\u{2019}anteprima.
#[tauri::command]
async fn anteprima_copertina(
    app: tauri::AppHandle,
    file: Option<String>,
    scelte: HashMap<String, String>,
) -> Result<DalVivo, String> {
    let dir = std::env::temp_dir().join("pecia-dal-vivo");
    dal_vivo(&Motore::dell_app(&app), file.as_deref().unwrap_or(""), &scelte, &dir)
}

fn dal_vivo(motore: &Motore, file: &str, scelte: &HashMap<String, String>, dir: &Path) -> Result<DalVivo, String> {
    let mut scelte = scelte.clone();
    scelte.insert("_vivo".into(), "1".into());
    let r = esegui_in(motore, "copertina", file, &scelte, dir, Some(dir), None, &|_| {})?;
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

/// Avviare Python e caricare le librerie costa a ogni cambio dell\u{2019}anteprima. `strumenti/motore.py` le carica
/// una volta sola e resta acceso: per ogni richiesta si sdoppia e la copia esegue lo script come un avvio
/// normale, poi sparisce (nessuno stato resta tra una copertina e l\u{2019}altra). Se il motore non c\u{2019}è o non
/// risponde, si torna ad avviare lo script come sempre: l\u{2019}anteprima rallenta, ma non si rompe mai.
#[cfg(unix)]
mod acceso {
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
mod acceso {
    use super::Motore;
    pub fn prepara(_: &Motore) {}
    pub fn esegui(_: &Motore, _: &std::process::Command, _: &dyn Fn(super::Passo)) -> Option<std::process::Output> {
        None
    }
}

/// Copia un file nella cartella delle uscite (senza mai toccare l'originale).
fn copia_in(cartella: &Path, originale: &str, evita: Option<&str>) -> Result<PathBuf, String> {
    let da = Path::new(originale);
    if !da.is_file() {
        return Err("Il file non si trova più: è stato spostato o cancellato?".into());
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

fn estensione(p: &str) -> String {
    Path::new(p).extension().map(|e| e.to_string_lossy().to_lowercase()).unwrap_or_default()
}

/// Una cartella che non esiste ancora: «base», poi «base 2», «base 3»…
fn cartella_libera(radice: &Path, base: &str) -> PathBuf {
    let mut c = radice.join(base);
    let mut n = 2;
    while c.exists() {
        c = radice.join(format!("{base} {n}"));
        n += 1;
    }
    c
}

/// `senza_file_in`: dove mettere i risultati quando lo strumento gira senza un file (Documenti/Pecia).
fn esegui(
    motore: &Motore,
    nome: &str,
    file: &str,
    scelte: &HashMap<String, String>,
    senza_file_in: &Path,
) -> Result<Risultato, String> {
    esegui_in(motore, nome, file, scelte, senza_file_in, None, None, &|_| {})
}

/// `prova`: una cartella provvisoria dove fare una prova (l\u{2019}anteprima dal vivo della copertina): niente copie,
/// niente cartelle accanto al file, tutto finisce lì dentro.
/// `uscite`: la cartella delle uscite del progetto salvato; senza, le uscite nascono accanto al file (come prima).
#[allow(clippy::too_many_arguments)]
fn esegui_in(
    motore: &Motore,
    nome: &str,
    file: &str,
    scelte: &HashMap<String, String>,
    senza_file_in: &Path,
    prova: Option<&Path>,
    uscite: Option<&Path>,
    avanza: &dyn Fn(Passo),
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
        return Err("Scegli prima un file nella libreria.".into());
    }
    if !file.is_empty() && !Path::new(file).is_file() {
        return Err("Il file non si trova più: è stato spostato o cancellato?".into());
    }
    let errore_cartella = || "La cartella dei risultati non si può creare. Controlla lo spazio sul disco.".to_string();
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
        conserva_versione(c);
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
        let primo = primo.clone().ok_or_else(|| "Scegli prima un file nella libreria.".to_string())?;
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
        None => avvia_e_ascolta(&mut comando, avanza),
    };
    if let Some(c) = &provvisoria {
        let _ = std::fs::remove_dir_all(c);
    }
    let uscita =
        uscita.map_err(|_| "Lo strumento non si avvia. Riprova; se continua, riavvia Pecia.".to_string())?;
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
fn leggi_rapporto(s: &Strumento, p: &Path, cartella: &Path) -> String {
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

/// Salvate in `~/Library/Application Support/Pecia/impostazioni.json`: fuori dall'app,
/// così gli aggiornamenti non le toccano. Valori vuoti = non ancora scelti.
#[derive(serde::Serialize, serde::Deserialize, Debug, Clone, Default, PartialEq)]
struct Impostazioni {
    /// «it» o «en»; vuoto = segue il Mac
    #[serde(default)]
    lingua: String,
    /// «autore», «editore», «grafico», «tutto»; vuoto = primo avvio
    #[serde(default)]
    profilo: String,
    /// cartella personale; vuoto = quella di partenza
    #[serde(default)]
    cartella: String,
    /// ogni quanti minuti si salva da sé un progetto già salvato: «0» = mai; vuoto = ogni 2 minuti
    #[serde(default)]
    autosalvataggio: String,
    /// i file «sempre disponibili» in tutti i progetti (percorsi completi): non fanno parte di nessun progetto
    #[serde(default)]
    fissati: Vec<String>,
    /// le scorciatoie cambiate: comando → combinazione («CmdOrCtrl+R»; vuota = nessuna). Quelle non scritte
    /// sono le predefinite dell\u{2019}interfaccia
    #[serde(default)]
    scorciatoie: std::collections::BTreeMap<String, String>,
}

fn cartella_base(app: &tauri::AppHandle) -> PathBuf {
    app.path().data_dir().unwrap_or_else(|_| std::env::temp_dir()).join("Pecia")
}

fn leggi_file_impostazioni(file: &Path) -> Impostazioni {
    // un file mancante o rovinato non deve mai bloccare l'app: si riparte da zero
    std::fs::read(file).ok().and_then(|b| serde_json::from_slice(&b).ok()).unwrap_or_default()
}

fn scrivi_file_impostazioni(file: &Path, i: &Impostazioni) -> Result<(), String> {
    let errore = || "Le impostazioni non si possono salvare. Controlla che il disco non sia pieno o protetto.".to_string();
    if let Some(dir) = file.parent() {
        std::fs::create_dir_all(dir).map_err(|_| errore())?;
    }
    let testo = serde_json::to_string_pretty(i).map_err(|_| errore())?;
    std::fs::write(file, testo).map_err(|_| errore())
}

fn ammesso(valore: &str, validi: &[&str]) -> bool {
    valore.is_empty() || validi.contains(&valore)
}

/// Prepara la cartella personale con dentro `dizionari/parole.txt`, senza mai sovrascrivere nulla.
fn prepara_cartella(cartella: &Path) -> Result<PathBuf, String> {
    let dizionari = cartella.join("dizionari");
    std::fs::create_dir_all(&dizionari)
        .map_err(|_| "Questa cartella non si può usare. Scegline un\u{2019}altra.".to_string())?;
    let parole = dizionari.join("parole.txt");
    if !parole.exists() {
        let _ = std::fs::write(
            &parole,
            "# Le tue parole: nomi, termini, dialetto che Pecia non deve segnalare come refusi.\n# Una per riga. Le righe che iniziano con # sono note.\n",
        );
    }
    Ok(dizionari)
}

fn cartella_scelta(app: &tauri::AppHandle, i: &Impostazioni) -> PathBuf {
    if i.cartella.is_empty() { cartella_base(app) } else { PathBuf::from(&i.cartella) }
}

fn cartella_parole(app: &tauri::AppHandle) -> Option<PathBuf> {
    let i = leggi_file_impostazioni(&cartella_base(app).join("impostazioni.json"));
    prepara_cartella(&cartella_scelta(app, &i)).ok()
}

#[derive(serde::Serialize)]
struct ImpostazioniInviate {
    #[serde(flatten)]
    impostazioni: Impostazioni,
    /// la cartella personale in uso (anche se non scelta a mano)
    cartella_in_uso: String,
}

#[tauri::command]
fn leggi_impostazioni(app: tauri::AppHandle) -> ImpostazioniInviate {
    let i = leggi_file_impostazioni(&cartella_base(&app).join("impostazioni.json"));
    let in_uso = cartella_scelta(&app, &i).to_string_lossy().into_owned();
    ImpostazioniInviate { impostazioni: i, cartella_in_uso: in_uso }
}

#[tauri::command]
fn salva_impostazioni(app: tauri::AppHandle, nuove: Impostazioni) -> Result<(), String> {
    if !ammesso(&nuove.lingua, &["it", "en"])
        || !ammesso(&nuove.profilo, &["autore", "editore", "grafico", "tutto"])
        || !ammesso(&nuove.autosalvataggio, &["0", "1", "2", "5", "10"])
        || nuove.scorciatoie.iter().any(|(k, v)| k.len() > 60 || v.len() > 40)
    {
        return Err("Impostazione non riconosciuta.".into());
    }
    if !nuove.cartella.is_empty() {
        prepara_cartella(Path::new(&nuove.cartella))?;
    }
    let file = cartella_base(&app).join("impostazioni.json");
    // i fissati hanno i loro comandi: le altre impostazioni non li toccano mai
    let mut nuove = nuove;
    nuove.fissati = leggi_file_impostazioni(&file).fissati;
    scrivi_file_impostazioni(&file, &nuove)
}

// ---- file «sempre disponibili»: nelle impostazioni, non nel progetto

#[derive(serde::Serialize, Debug, PartialEq)]
struct Fissati {
    /// quelli che ci sono ancora
    fissati: Vec<String>,
    /// quelli spariti (spostati o cancellati), tolti dalle impostazioni
    mancanti: Vec<String>,
}

fn leggi_fissati_da(file: &Path) -> Fissati {
    let mut i = leggi_file_impostazioni(file);
    let (fissati, mancanti): (Vec<String>, Vec<String>) = i.fissati.iter().cloned().partition(|p| Path::new(p).is_file());
    if !mancanti.is_empty() {
        i.fissati = fissati.clone();
        let _ = scrivi_file_impostazioni(file, &i);
    }
    Fissati { fissati, mancanti }
}

fn salva_fissati_in(file: &Path, fissati: &[String]) -> Result<(), String> {
    let mut i = leggi_file_impostazioni(file);
    i.fissati = Vec::new();
    for p in fissati {
        if Path::new(p).is_absolute() && !i.fissati.contains(p) {
            i.fissati.push(p.clone());
        }
    }
    scrivi_file_impostazioni(file, &i)
}

#[tauri::command]
fn leggi_fissati(app: tauri::AppHandle) -> Fissati {
    leggi_fissati_da(&cartella_base(&app).join("impostazioni.json"))
}

#[tauri::command]
fn salva_fissati(app: tauri::AppHandle, fissati: Vec<String>) -> Result<(), String> {
    salva_fissati_in(&cartella_base(&app).join("impostazioni.json"), &fissati)
}

/// Apre in Finder la cartella delle parole personali (creandola se serve).
#[tauri::command]
fn cartella_personale(app: tauri::AppHandle) -> Result<String, String> {
    let i = leggi_file_impostazioni(&cartella_base(&app).join("impostazioni.json"));
    let c = cartella_scelta(&app, &i);
    prepara_cartella(&c)?;
    Ok(c.to_string_lossy().into_owned())
}

// ---- componenti facoltativi (Blender, LanguageTool con Java): la logica è in componenti.rs

fn luoghi(app: &tauri::AppHandle) -> componenti::Luoghi {
    componenti::Luoghi::di(&cartella_base(app))
}

/// Cerca i componenti sul Mac: locale e senza rete.
#[tauri::command]
async fn componenti_stato(app: tauri::AppHandle) -> Vec<componenti::Stato> {
    componenti::tutti(&luoghi(&app))
}

#[tauri::command]
async fn componente_stato(app: tauri::AppHandle, id: String) -> Result<componenti::Stato, String> {
    componenti::stato(&luoghi(&app), &id)
}

/// «Trova…»: una copia indicata a mano.
#[tauri::command]
async fn componente_indica(app: tauri::AppHandle, id: String, percorso: String) -> Result<componenti::Stato, String> {
    componenti::indica(&luoghi(&app), &id, &percorso)
}

/// Quale copia usare quando ce n'è più d'una (vuoto = la più recente).
#[tauri::command]
async fn componente_scegli(app: tauri::AppHandle, id: String, percorso: String) -> Result<componenti::Stato, String> {
    componenti::scegli(&luoghi(&app), &id, &percorso)
}

#[tauri::command]
async fn componente_browser(app: tauri::AppHandle, id: String, si: bool) -> Result<componenti::Stato, String> {
    componenti::browser(&luoghi(&app), &id, si)
}

#[tauri::command]
async fn componente_pagine(app: tauri::AppHandle, id: String) -> Vec<String> {
    componenti::pagine(&luoghi(&app), &id)
}

/// «Togli»: solo le copie di Pecia, nel Cestino.
#[tauri::command]
async fn componente_togli(app: tauri::AppHandle, id: String) -> Result<componenti::Stato, String> {
    if app.state::<componenti::Lavori>().attivi.lock().map(|a| a.contains_key(&id)).unwrap_or(false) {
        return Err("Aspetta che finisca lo scaricamento, o annullalo.".into());
    }
    componenti::togli(&luoghi(&app), &id)
}

/// I lavori in corso (per ritrovare la barra riaprendo le Impostazioni).
#[tauri::command]
fn componenti_lavori(app: tauri::AppHandle) -> Vec<componenti::Avanzamento> {
    app.state::<componenti::Lavori>().attivi.lock().map(|a| a.values().map(|(_, av)| av.clone()).collect()).unwrap_or_default()
}

/// «Scarica e installa» (dalla rete) o «Installa» (dal file trovato nei Download): parte in disparte e
/// racconta l'avanzamento con l'evento «componente».
#[tauri::command]
fn componente_procura(app: tauri::AppHandle, id: String, dai_download: bool) -> Result<(), String> {
    if !["blender", "languagetool"].contains(&id.as_str()) {
        return Err("Componente sconosciuto.".into());
    }
    let lavoro = std::sync::Arc::new(componenti::Lavoro::default());
    {
        let stato = app.state::<componenti::Lavori>();
        let mut attivi = stato.attivi.lock().map_err(|_| "Riprova.".to_string())?;
        if attivi.contains_key(&id) {
            return Err("Sta già scaricando.".into());
        }
        let primo = componenti::Avanzamento { id: id.clone(), fase: "cerco".into(), ..Default::default() };
        attivi.insert(id.clone(), (lavoro.clone(), primo));
    }
    std::thread::spawn(move || {
        let l = luoghi(&app);
        let avvisa = |a: componenti::Avanzamento| {
            if let Ok(mut attivi) = app.state::<componenti::Lavori>().attivi.lock() {
                if let Some(v) = attivi.get_mut(&a.id) {
                    v.1 = a.clone();
                }
            }
            let _ = app.emit("componente", a);
        };
        let fonte = if dai_download { componenti::Fonte::Download } else { componenti::Fonte::Rete };
        let esito = componenti::procura(&l, &id, fonte, &lavoro, &componenti::rete_vera, &avvisa);
        let fine = match &esito {
            Ok(_) => componenti::Avanzamento { id: id.clone(), fase: "fine".into(), ..Default::default() },
            Err(e) => {
                let annullato = e == componenti::ANNULLATO;
                componenti::pulisci_dopo(&l, &id, annullato);
                componenti::Avanzamento {
                    id: id.clone(),
                    fase: if annullato { "annullato".into() } else { "errore".into() },
                    messaggio: if annullato { String::new() } else { e.clone() },
                    ..Default::default()
                }
            }
        };
        if let Ok(mut attivi) = app.state::<componenti::Lavori>().attivi.lock() {
            attivi.remove(&id);
        }
        let _ = app.emit("componente", fine);
    });
    Ok(())
}

#[tauri::command]
fn componente_annulla(app: tauri::AppHandle, id: String) {
    if let Ok(attivi) = app.state::<componenti::Lavori>().attivi.lock() {
        if let Some((l, _)) = attivi.get(&id) {
            l.annulla();
        }
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_dialog::init())
        .manage(componenti::Lavori::default())
        .on_menu_event(|app, ev| {
            let _ = app.emit("menu", ev.id().0.clone());
        })
        .setup(|app| {
            // il motore dell\u{2019}anteprima dal vivo si accende subito, in disparte
            let motore = Motore::dell_app(app.handle());
            std::thread::spawn(move || acceso::prepara(&motore));
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![leggi_opzioni, opzioni_scheda, esegui_strumento, anteprime, tabelle_colore, anteprima_copertina, riapri_copertina, leggi_sessione, salva_sessione, riconosci_file, date_dei_file, apri_progetto, salva_progetto, leggi_recenti, cancella_recenti, elenca_cartella, aggiorna_menu, leggi_impostazioni, salva_impostazioni, cartella_personale, leggi_fissati, salva_fissati, raccogli_file, componenti_stato, componente_stato, componente_indica, componente_scegli, componente_browser, componente_pagine, componente_togli, componenti_lavori, componente_procura, componente_annulla])
        .build(tauri::generate_context!())
        .expect("Pecia non è riuscita ad aprire la finestra")
        .run(|app, evento| {
            // chiudendo Pecia gli scaricamenti si fermano (e riprendono da dove erano la volta dopo)
            if let tauri::RunEvent::Exit = evento {
                if let Ok(attivi) = app.state::<componenti::Lavori>().attivi.lock() {
                    for (l, _) in attivi.values() {
                        l.ferma();
                    }
                }
            }
        });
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
    fn esegui_prova(m: &Motore, s: &str, f: &str, sc: &HashMap<String, String>) -> Result<Risultato, String> {
        esegui(m, s, f, sc, &std::env::temp_dir().join(format!("pecia-prova-documenti-{}", std::process::id())))
    }
    fn scelte_base() -> HashMap<String, String> {
        HashMap::from([("profilo".into(), "Italiano".into()), ("convenzione".into(), "leggero".into())])
    }

    /// Prova di chiusura della 0.2: il libro d\u{2019}esempio fa tutto il giro come lo farebbe il curatore dall\u{2019}app,
    /// con i file in una sola cartella: controllo del PDF, gabarit, copertina (con un colore scelto dal selettore),
    /// ebook con quella copertina, immagini per la stampa e per il web, palette, miniatura ed esportazione social.
    #[test]
    fn giro_completo_della_0_2_sul_libro_d_esempio() {
        let d = cartella_nuova("giro-02").canonicalize().unwrap();
        let doc = cartella_nuova("giro-02-doc");
        let libro = d.join("libro_esempio.pdf");
        let ms = d.join("manoscritto_esempio.docx");
        std::fs::copy(esempio("libro_esempio.pdf"), &libro).unwrap();
        std::fs::copy(esempio("manoscritto_esempio.docx"), &ms).unwrap();
        let img = immagine_di_prova(&d, "fronte.jpg");
        let (libro, ms) = (libro.to_string_lossy().into_owned(), ms.to_string_lossy().into_owned());
        let prima = |p: &str| std::fs::read(p).unwrap();
        let (b_libro, b_ms, b_img) = (prima(&libro), prima(&ms), prima(&img));

        // 1. stampa: controllo del PDF e gabarit
        let r = esegui(&m(), "controlla_pdf", &libro, &HashMap::new(), &doc).unwrap();
        assert!(r.cartella.ends_with("libro_esempio \u{2013} Controllo"), "{}", r.cartella);
        let r = esegui(&m(), "gabarit", &img, &scelte(&[("stampa", "kdp"), ("formato", "6x9"), ("pagine", "160")]), &doc).unwrap();
        assert!(r.rapporto.contains("Dorso"), "{}", r.rapporto);
        // 2. copertina dal PDF interno, con l'immagine e un fondo scelto con il selettore colore
        let tab = tabelle_colore_di(&m(), "patinata").unwrap();
        assert!(tab["nome"].as_str().unwrap().contains("FOGRA39"));
        let sc = scelte(&[
            ("stampa", "kdp"), ("formato", "dal-pdf"), ("pagine", "160"), ("titolo", "Il custode delle maree"),
            ("autore", "Livia Arcangeli"), ("extra1", &img), ("img1", "copertina"), ("layout", "riquadro"),
            ("colore", "hex"), ("hex", "#1F2A44"), ("cmyk_hex", "90,75,35,40"), ("profilo_cmyk", "patinata"),
        ]);
        let cop = esegui(&m(), "copertina", &libro, &sc, &doc).unwrap();
        assert!(cop.cartella.ends_with("libro_esempio \u{2013} Copertina"), "{}", cop.cartella);
        assert!(cop.rapporto.contains("scelto con il selettore"), "{}", cop.rapporto);
        let anteprima = cop.anteprima.clone();
        assert!(Path::new(&anteprima).is_file());
        // 3. ebook con quella copertina
        let r = esegui(&m(), "ebook", &libro, &scelte(&[("copertina", "scegli"), ("file_copertina", &anteprima), ("lingua", "it")]), &doc).unwrap();
        assert!(r.uscita.ends_with(".epub") && Path::new(&r.uscita).is_file(), "{}", r.uscita);
        // 4. immagini del manoscritto: stampa in CMYK con le didascalie, poi per il web
        let r = esegui(&m(), "prepara_immagini", &ms, &scelte(&[("colore", "cmyk_patinata")]), &doc).unwrap();
        assert!(Path::new(&r.uscita).join("didascalie.txt").is_file() && r.rapporto.contains("ISO Coated"), "{}", r.rapporto);
        let r = esegui(&m(), "prepara_immagini", &ms, &scelte(&[("uscita", "web")]), &doc).unwrap();
        assert!(r.uscita.ends_with("immagini web"), "{}", r.uscita);
        // 5. dalla copertina: palette, miniatura (fronte esatto) e social
        let r = esegui(&m(), "palette", &anteprima, &HashMap::new(), &doc).unwrap();
        assert!(r.rapporto.contains("#"), "{}", r.rapporto);
        let r = esegui(&m(), "miniatura", &anteprima, &HashMap::new(), &doc).unwrap();
        assert!(r.rapporto.contains("il fronte esatto"), "{}", r.rapporto);
        let r = esegui(&m(), "esporta_social", &anteprima, &HashMap::new(), &doc).unwrap();
        assert!(Path::new(&r.cartella).join("fronte_storia_1080x1920.jpg").is_file(), "{}", r.cartella);
        // i file di partenza non sono stati toccati
        assert!(prima(&libro) == b_libro && prima(&ms) == b_ms && prima(&img) == b_img, "un file di partenza è cambiato");
    }

    #[test]
    fn tabelle_del_colore_per_il_selettore() {
        let t = tabelle_colore_di(&m(), "patinata").unwrap();
        let n = t["n"].as_u64().unwrap() as usize;
        assert_eq!(t["rgb_cmyk"].as_array().unwrap().len(), n * n * n * 4);
        assert!(t["nome"].as_str().unwrap().contains("FOGRA39"));
        assert!(tabelle_colore_di(&m(), "usomano").is_ok());
        assert!(tabelle_colore_di(&m(), "../../qualcosa").is_err());
    }

    #[test]
    fn palette_e_miniatura_dalla_copertina_d_esempio() {
        let f = copia_di_lavoro("copertina_esempio.pdf");
        let r = esegui_prova(&m(), "palette", &f, &HashMap::from([("colori".into(), "5".into())])).unwrap();
        assert!(r.anteprima.ends_with("_palette.png"), "{}", r.anteprima);
        assert!(r.rapporto.contains("PALETTE DALLA COPERTINA"));
        assert!(Path::new(&r.cartella).join("copertina_esempio_palette_cmyk.ase").is_file());
        let r = esegui_prova(&m(), "miniatura", &f, &HashMap::new()).unwrap();
        assert!(r.anteprima.ends_with("_vetrina.png"), "{}", r.anteprima);
        assert!(r.cartella.ends_with("copertina_esempio \u{2013} Miniatura"), "{}", r.cartella);
        assert!(r.rapporto.contains("CONTROLLI"));
        assert!(esegui_prova(&m(), "miniatura", &f.replace(".pdf", ".docx"), &HashMap::new()).is_err());
        let sc = HashMap::from([("formati".into(), "storia,quadrato".into()), ("sfondo".into(), "sfocato".into())]);
        let r = esegui_prova(&m(), "esporta_social", &f, &sc).unwrap();
        assert!(r.anteprima.ends_with("_provino.png"), "{}", r.anteprima);
        assert!(Path::new(&r.cartella).join("copertina_esempio_storia_1080x1920.jpg").is_file());
        assert!(r.rapporto.contains("ESPORTA PER SOCIAL"));
    }

    #[test]
    fn mockup_2d_dal_libro_d_esempio() {
        let f = copia_di_lavoro("libro_esempio.pdf");
        let sc = HashMap::from([("doppie".into(), "2".into()), ("formato".into(), "quadrato".into())]);
        let r = esegui_prova(&m(), "mockup", &f, &sc).unwrap();
        assert!(r.anteprima.ends_with("libro_esempio_mockup_2_quadrato.png") && Path::new(&r.anteprima).is_file(), "{}", r.anteprima);
        assert!(r.cartella.ends_with("libro_esempio \u{2013} Mockup"), "{}", r.cartella);
        assert!(Path::new(&r.cartella).join("libro_esempio_mockup_2_quadrato.jpg").is_file());
        // il PDF di partenza non si tocca e un .docx si rifiuta con un messaggio chiaro
        assert!(Path::new(&f).is_file());
        assert!(esegui_prova(&m(), "mockup", &f.replace(".pdf", ".docx"), &HashMap::new()).unwrap_err().contains("PDF impaginato"));
    }

    #[test]
    fn copertina_3d_usa_il_blender_scelto_da_pecia() {
        // le opzioni non hanno bisogno di Blender
        let spec = opzioni_di(&m(), "copertina_3d").unwrap();
        assert!(spec["schede"].as_array().is_some_and(|s| s.len() >= 3));
        // la resa sì: si fa solo se su questo Mac c'è un Blender (altrimenti l'interfaccia mostra la scheda del componente)
        let base = std::env::var_os("HOME").map(PathBuf::from).unwrap().join("Library/Application Support/Pecia");
        let Some(blender) = componenti::blender_in_uso(&componenti::Luoghi::di(&base)) else {
            eprintln!("(saltata: nessun Blender su questo Mac)");
            return;
        };
        let mut motore = m();
        motore.blender = Some(blender);
        let f = copia_di_lavoro("copertina_esempio.pdf");
        let sc = HashMap::from([("qualita".into(), "lampo".into()), ("scene".into(), "in_piedi".into()), ("set".into(), "scelte".into())]);
        let r = esegui_prova(&motore, "copertina_3d", &f, &sc).unwrap();
        assert!(r.cartella.contains("copertina_esempio \u{2013} Copertina 3D"), "{}", r.cartella);
        assert!(r.anteprima.ends_with(".jpg") && Path::new(&r.anteprima).is_file(), "{}", r.anteprima);
    }

    #[test]
    fn le_impostazioni_si_salvano_e_si_rileggono() {
        let dir = std::env::temp_dir().join(format!("pecia-prova-imp-{}", std::process::id()));
        let file = dir.join("sotto/impostazioni.json");
        assert_eq!(leggi_file_impostazioni(&file), Impostazioni::default());
        let i = Impostazioni { lingua: "en".into(), profilo: "editore".into(), cartella: String::new(), autosalvataggio: "5".into(), scorciatoie: [("salva".to_string(), "CmdOrCtrl+Alt+S".to_string())].into(), ..Default::default() };
        scrivi_file_impostazioni(&file, &i).unwrap();
        assert_eq!(leggi_file_impostazioni(&file), i);
        // un file di prima del passo 5 (senza l'intervallo) si legge ancora
        std::fs::write(&file, r#"{"lingua":"it","profilo":"autore","cartella":""}"#).unwrap();
        assert_eq!(leggi_file_impostazioni(&file).autosalvataggio, "");
    }

    #[test]
    fn i_file_sempre_disponibili_si_ricordano_nelle_impostazioni() {
        let d = cartella_nuova("fissati");
        let file = d.join("impostazioni.json");
        // impostazioni di prima del passo 6c: nessun fissato, il resto si legge
        std::fs::write(&file, r#"{"lingua":"it","profilo":"autore","cartella":"","autosalvataggio":"5"}"#).unwrap();
        assert_eq!(leggi_fissati_da(&file), Fissati { fissati: vec![], mancanti: vec![] });
        let logo = d.join("logo.png");
        std::fs::write(&logo, b"x").unwrap();
        let profilo = d.join("profilo.icc");
        std::fs::write(&profilo, b"x").unwrap();
        let (logo, profilo) = (logo.to_string_lossy().into_owned(), profilo.to_string_lossy().into_owned());
        // doppioni e percorsi non completi non entrano
        salva_fissati_in(&file, &[logo.clone(), profilo.clone(), logo.clone(), "relativo.png".into()]).unwrap();
        assert_eq!(leggi_fissati_da(&file).fissati, vec![logo.clone(), profilo.clone()]);
        // le altre impostazioni restano
        assert_eq!(leggi_file_impostazioni(&file).autosalvataggio, "5");
        // un file sparito si toglie e lo si dice, una volta sola
        std::fs::remove_file(&profilo).unwrap();
        assert_eq!(leggi_fissati_da(&file), Fissati { fissati: vec![logo.clone()], mancanti: vec![profilo.clone()] });
        assert_eq!(leggi_fissati_da(&file), Fissati { fissati: vec![logo.clone()], mancanti: vec![] });
        // non stanno nel progetto
        let pr = d.join("Libro.pecia");
        scrivi_progetto(&pr, &serde_json::json!({"libreria": []})).unwrap();
        assert!(!std::fs::read_to_string(&pr).unwrap().contains("logo.png"));
    }

    #[test]
    fn un_file_di_impostazioni_rovinato_non_blocca() {
        let dir = std::env::temp_dir().join(format!("pecia-prova-imp2-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("impostazioni.json");
        std::fs::write(&file, b"{ rotto").unwrap();
        assert_eq!(leggi_file_impostazioni(&file), Impostazioni::default());
    }

    #[test]
    fn la_cartella_personale_non_sovrascrive_le_parole() {
        let dir = std::env::temp_dir().join(format!("pecia-prova-cart-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let diz = prepara_cartella(&dir).unwrap();
        std::fs::write(diz.join("parole.txt"), "Zorbo\n").unwrap();
        prepara_cartella(&dir).unwrap();
        assert_eq!(std::fs::read_to_string(diz.join("parole.txt")).unwrap(), "Zorbo\n");
    }

    #[test]
    fn le_parole_personali_arrivano_allo_strumento() {
        // una parola inventata, messa solo nella cartella personale, non deve più essere segnalata
        let dir = std::env::temp_dir().join(format!("pecia-prova-parole-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let diz = prepara_cartella(&dir).unwrap();
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let mut con = Motore::del_repository();
        con.parole = Some(diz.clone());
        assert!(esegui_prova(&con, "pulisci", &file, &scelte_base()).is_ok());
    }

    /// un PDF di prova con un po' di testo, costruito al volo con il Python incluso
    fn pdf_di_prova(cartella: &Path, commento: bool) -> String {
        let pdf = cartella.join("libro.pdf");
        let codice = r#"
import sys
from reportlab.pdfgen import canvas
c = canvas.Canvas(sys.argv[1])
for n in range(1, 5):
    c.setFont('Times-Roman', 12)
    c.drawString(72, 700, 'Ieri Mario Rossi incontro Luisa Bianchi al Porto Fiorito, poi Mario Rossi torno a casa.')
    c.drawString(72, 680, 'Luisa Bianchi disse che Porto Fiorito era bellissimo.')
    c.drawString(300, 40, str(n))
    c.showPage()
c.save()
if len(sys.argv) > 2:
    from pypdf import PdfReader, PdfWriter
    from pypdf.annotations import Highlight
    from pypdf.generic import ArrayObject, FloatObject
    r = PdfReader(sys.argv[1]); w = PdfWriter(clone_from=r)
    w.add_annotation(page_number=0, annotation=Highlight(rect=(72, 695, 300, 712),
        quad_points=ArrayObject([FloatObject(x) for x in (72, 712, 300, 712, 72, 695, 300, 695)])))
    w.write(sys.argv[1] + '.tmp')
    import os; os.replace(sys.argv[1] + '.tmp', sys.argv[1])
"#;
        let mut c = Command::new(&m().python);
        c.args(["-B", "-E", "-s", "-c", codice]).arg(&pdf);
        if commento {
            c.arg("con-commento");
        }
        assert!(c.status().unwrap().success());
        pdf.to_string_lossy().into_owned()
    }
    fn cartella_nuova(nome: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("pecia-prova-{nome}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    #[test]
    fn confronta_due_documenti_in_una_cartella_nuova() {
        let primo = copia_di_lavoro("manoscritto_esempio.docx");
        let pulito = esegui_prova(&m(), "pulisci", &primo, &scelte_base()).unwrap().uscita;
        let s = HashMap::from([("secondo".to_string(), pulito)]);
        let r = esegui_prova(&m(), "confronta", &primo, &s).unwrap();
        assert!(r.uscita.ends_with("_differenze.txt"), "{}", r.uscita);
        assert!(r.cartella.contains("Confronto"));
        assert!(!r.rapporto.trim().is_empty());
        assert!(Path::new(&primo).is_file());
        // senza secondo documento: messaggio chiaro
        let e = esegui_prova(&m(), "confronta", &primo, &HashMap::new()).unwrap_err();
        assert!(e.contains("secondo documento"), "{e}");
    }

    #[test]
    fn elenco_correzioni_legge_i_commenti_del_pdf() {
        let d = cartella_nuova("corr");
        let pdf = pdf_di_prova(&d, true);
        let r = esegui_prova(&m(), "correzioni", &pdf, &HashMap::new()).unwrap();
        assert!(r.uscita.ends_with("_correzioni.html"), "{}", r.uscita);
        assert!(r.rapporto.contains("Evidenziato") || r.rapporto.to_lowercase().contains("evidenziat"), "{}", r.rapporto);
        // un PDF senza commenti dice cosa fare
        let d2 = cartella_nuova("corr2");
        let e = esegui_prova(&m(), "correzioni", &pdf_di_prova(&d2, false), &HashMap::new()).unwrap_err();
        assert!(e.contains("non ci sono commenti"), "{e}");
    }

    #[test]
    fn indice_dei_nomi_in_due_giri() {
        let d = cartella_nuova("ind");
        let pdf = pdf_di_prova(&d, false);
        let r = esegui_prova(&m(), "indice", &pdf, &HashMap::new()).unwrap();
        assert!(r.uscita.ends_with("_indice.txt"), "{}", r.uscita);
        assert!(r.rapporto.contains("INDICE DEI NOMI"), "{}", r.rapporto);
        let indice = std::fs::read_to_string(&r.uscita).unwrap();
        assert!(indice.contains("Rossi"), "{indice}");
        // secondo giro con le voci
        let voci = d.join("voci.txt");
        std::fs::write(&voci, "Porto Fiorito\n").unwrap();
        let s = HashMap::from([("voci".to_string(), voci.to_string_lossy().into_owned())]);
        let r2 = esegui_prova(&m(), "indice", &pdf, &s).unwrap();
        let indice2 = std::fs::read_to_string(&r2.uscita).unwrap();
        assert!(indice2.contains("Porto Fiorito") && !indice2.contains("Rossi"), "{indice2}");
    }

    fn scelte(coppie: &[(&str, &str)]) -> HashMap<String, String> {
        coppie.iter().map(|(k, v)| (k.to_string(), v.to_string())).collect()
    }

    #[test]
    fn gabarit_senza_file_calcola_il_dorso_in_documenti() {
        let doc = cartella_nuova("doc").canonicalize().unwrap();
        let sc = scelte(&[("stampa", "kdp"), ("legatura", "brossura"), ("formato", "6x9"), ("pagine", "240")]);
        let r = esegui(&m(), "gabarit", "", &sc, &doc).unwrap();
        assert!(r.uscita.ends_with("_gabarit.pdf"), "{}", r.uscita);
        assert!(r.cartella.starts_with(&*doc.to_string_lossy()) && r.cartella.contains("Gabarit"), "{}", r.cartella);
        assert!(r.rapporto.contains("Dorso:"), "{}", r.rapporto);
        // la seconda volta una cartella nuova, senza sovrascrivere la prima
        let r2 = esegui(&m(), "gabarit", "", &sc, &doc).unwrap();
        assert_ne!(r.cartella, r2.cartella);
        // un file che non è un'immagine (il manoscritto) si ignora: solo il calcolo
        let ms = copia_di_lavoro("manoscritto_esempio.docx");
        assert!(esegui(&m(), "gabarit", &ms, &sc, &doc).is_ok());
        // senza pagine: messaggio dello script, non un traceback
        let e = esegui(&m(), "gabarit", "", &scelte(&[("formato", "6x9")]), &doc).unwrap_err();
        assert!(e.contains("pagine") && !e.contains("Traceback"), "{e}");
    }

    #[test]
    fn controlla_pdf_sul_libro_d_esempio() {
        let libro = copia_di_lavoro("libro_esempio.pdf");
        let r = esegui_prova(&m(), "controlla_pdf", &libro, &HashMap::new()).unwrap();
        assert!(r.uscita.ends_with("_controllo.txt"), "{}", r.uscita);
        assert!(r.cartella.ends_with("libro_esempio – Controllo"), "{}", r.cartella);
        assert!(!r.rapporto.trim().is_empty());
        // con il testo di partenza
        let ms = copia_di_lavoro("manoscritto_esempio.docx");
        let r = esegui_prova(&m(), "controlla_pdf", &libro, &scelte(&[("confronto", "testo"), ("testo", &ms)])).unwrap();
        assert!(!r.rapporto.trim().is_empty());
        // confronto scelto ma file mancante: messaggio chiaro
        let e = esegui_prova(&m(), "controlla_pdf", &libro, &scelte(&[("confronto", "versione")])).unwrap_err();
        assert!(e.contains("versione precedente"), "{e}");
        // con una versione precedente
        let prima = copia_di_lavoro("libro_esempio.pdf");
        let r = esegui_prova(&m(), "controlla_pdf", &libro, &scelte(&[("confronto", "versione"), ("precedente", &prima)]))
            .unwrap();
        assert!(r.uscita.ends_with("_confronto.txt"), "{}", r.uscita);
        // un .docx non è un PDF impaginato
        let e = esegui_prova(&m(), "controlla_pdf", &ms, &HashMap::new()).unwrap_err();
        assert!(e.contains("PDF"), "{e}");
    }

    #[test]
    fn le_opzioni_di_gabarit_dicono_che_basta_il_calcolo() {
        let v = opzioni_di(&m(), "gabarit").unwrap();
        assert_eq!(v["senza_file"], true);
        assert!(opzioni_di(&m(), "controlla_pdf").unwrap()["righe"].as_array().unwrap().len() == 3);
    }

    #[test]
    fn strumento_sconosciuto_dice_non_disponibile() {
        assert!(opzioni_di(&m(), "inesistente").unwrap_err().contains("non è ancora disponibile"));
        assert!(esegui_prova(&m(), "../../etc/passwd", "x", &HashMap::new()).is_err());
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
        let e = esegui_prova(&m(), "pulisci", "/non/esiste.docx", &scelte_base()).unwrap_err();
        assert!(e.contains("non si trova più"), "{e}");
    }

    #[test]
    fn pulisci_produce_docx_e_rapporto() {
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let r = esegui_prova(&m(), "pulisci", &file, &scelte_base()).unwrap();
        assert!(r.uscita.ends_with("_pulito.docx"), "{}", r.uscita);
        assert!(Path::new(&r.uscita).is_file());
        assert!(!r.rapporto.trim().is_empty(), "il rapporto è vuoto");
        // l'originale non va toccato e le uscite stanno in una cartella nuova accanto
        assert!(Path::new(&file).is_file());
        assert!(r.cartella.contains("Pulisci"));
    }

    #[test]
    fn con_un_progetto_le_uscite_vanno_nella_cartella_del_progetto() {
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let fonti = Path::new(&file).parent().unwrap().to_path_buf();
        let altrove = cartella_nuova("uscite-progetto").canonicalize().unwrap();
        let uscite = uscite_del_progetto(&altrove.join("Il mio libro.pecia"));
        assert_eq!(uscite, altrove.join("Il mio libro \u{2013} Uscite"));
        let documenti = altrove.join("documenti");
        let r = esegui_in(&m(), "pulisci", &file, &scelte_base(), &documenti, None, Some(&uscite), &|_| {}).unwrap();
        assert!(r.uscita.starts_with(uscite.join("manoscritto_esempio \u{2013} Pulisci").to_str().unwrap()), "{}", r.uscita);
        assert!(Path::new(&r.uscita).is_file());
        // accanto al manoscritto non nasce niente: c'è solo lui
        let accanto: Vec<_> = std::fs::read_dir(&fonti).unwrap().flatten().collect();
        assert_eq!(accanto.len(), 1);
        // anche gli script che scelgono da soli dove scrivere: Conta parole e Prepara immagini
        let r = esegui_in(&m(), "conta_parole", &file, &HashMap::new(), &documenti, None, Some(&uscite), &|_| {}).unwrap();
        assert_eq!(Path::new(&r.uscita), uscite.join("manoscritto_esempio_preventivo.txt"));
        let img = fonti.join("fronte.png");
        let crea = format!("from PIL import Image; Image.new('RGB', (600, 900), (200, 80, 40)).save(r'{}')", img.display());
        assert!(Command::new(&m().python).args(["-c", &crea]).status().map(|s| s.success()).unwrap_or(false));
        let r = esegui_in(&m(), "prepara_immagini", img.to_str().unwrap(), &scelte(&[("uscita", "web")]), &documenti, None, Some(&uscite), &|_| {}).unwrap();
        assert!(r.uscita.starts_with(uscite.join("fronte \u{2013} web").to_str().unwrap()), "{}", r.uscita);
        let accanto: Vec<_> = std::fs::read_dir(&fonti).unwrap().flatten().collect();
        assert_eq!(accanto.len(), 2, "accanto ai file non nasce niente");
        // senza file (Gabarit): anche lui nella cartella del progetto, non in Documenti
        let sc = scelte(&[("stampa", "kdp"), ("legatura", "brossura"), ("formato", "6x9"), ("pagine", "240")]);
        let r = esegui_in(&m(), "gabarit", "", &sc, &documenti, None, Some(&uscite), &|_| {}).unwrap();
        assert!(r.uscita.starts_with(uscite.to_str().unwrap()), "{}", r.uscita);
        assert!(!documenti.exists());
        // le date dei file: quelli che ci sono, in millisecondi; gli altri no
        let date = date_dei_file(vec![file.clone(), "/non/esiste.docx".into()]);
        assert_eq!(date.len(), 1);
        assert!(date[&file] > 1.6e12);
    }

    #[test]
    fn rifare_conserva_le_versioni_precedenti() {
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let fonte = PathBuf::from(&file);
        let accanto = fonte.parent().unwrap();
        let doc = cartella_nuova("versioni-doc");
        let r = esegui(&m(), "pulisci", &file, &scelte_base(), &doc).unwrap();
        let cartella = PathBuf::from(&r.cartella);
        // un file ritoccato a mano nella cartella dei risultati
        std::fs::write(cartella.join("mie note.txt"), "a mano").unwrap();
        let prima = conserva_precedente(&fonte, accanto, &cartella, Path::new(&r.uscita)).unwrap();
        assert_eq!(prima, cartella.join("Versioni precedenti/Versione 1"));
        assert_eq!(std::fs::read_to_string(prima.join("mie note.txt")).unwrap(), "a mano");
        assert!(prima.join(Path::new(&r.uscita).file_name().unwrap()).is_file());
        assert!(Path::new(&r.uscita).is_file(), "è una copia: l\u{2019}originale resta");
        // la seconda volta non ci si porta dietro le versioni di prima
        let seconda = conserva_precedente(&fonte, accanto, &cartella, Path::new(&r.uscita)).unwrap();
        assert_eq!(seconda, cartella.join("Versioni precedenti/Versione 2"));
        assert!(!seconda.join("Versioni precedenti").exists());
        // lavoro non riuscito senza toccare niente: il doppione si toglie
        togli_se_doppione(&seconda, &cartella);
        assert!(!seconda.exists() && prima.exists());
        // mai la cartella dei file dell'utente, né una cartella che non è di questo file, né altrove
        assert!(conserva_precedente(&fonte, accanto.parent().unwrap(), accanto, &fonte).is_none());
        assert!(conserva_precedente(&accanto.join("altro.docx"), accanto, &cartella, Path::new("/non/esiste")).is_none());
        assert!(conserva_precedente(&fonte, &doc, &cartella, Path::new(&r.uscita)).is_none());
        assert!(!accanto.join("Versioni precedenti").exists());
        // il preventivo di Conta parole non ha una cartella sua: si conserva il file
        let r = esegui(&m(), "conta_parole", &file, &HashMap::new(), &doc).unwrap();
        let p = conserva_precedente(&fonte, accanto, Path::new(&r.cartella), Path::new(&r.uscita)).unwrap();
        assert_eq!(p, accanto.join("Versioni precedenti/manoscritto_esempio_preventivo 1.txt"));
        togli_se_doppione(&p, Path::new(&r.uscita));
        assert!(!accanto.join("Versioni precedenti").exists());
    }

    #[test]
    fn valori_con_tabulazioni_non_rompono_le_scelte() {
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let mut s = scelte_base();
        s.insert("virgolette".into(), "convenzione\tconvenzione=altro\n".into());
        assert!(esegui_prova(&m(), "pulisci", &file, &s).is_ok());
    }

    #[test]
    fn conta_parole_scrive_il_preventivo() {
        let file = copia_di_lavoro("manoscritto_esempio.docx");
        let r = esegui_prova(&m(), "conta_parole", &file, &scelte_base()).unwrap();
        assert!(r.uscita.ends_with("_preventivo.txt"), "{}", r.uscita);
        assert!(!r.rapporto.trim().is_empty());
    }

    #[test]
    fn un_file_non_leggibile_da_un_errore_senza_traceback() {
        let dir = std::env::temp_dir().join(format!("pecia-prova-rotto-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let rotto = dir.join("rotto.docx");
        std::fs::write(&rotto, b"non sono un docx").unwrap();
        let e = esegui_prova(&m(), "pulisci", &rotto.to_string_lossy(), &scelte_base()).unwrap_err();
        assert!(!e.contains("Traceback") && !e.trim().is_empty(), "{e}");
    }

    #[test]
    fn crea_ebook_dal_libro_d_esempio_con_e_senza_copertina() {
        let libro = copia_di_lavoro("libro_esempio.pdf");
        let r = esegui_prova(&m(), "ebook", &libro, &scelte(&[("copertina", "no"), ("lingua", "it")])).unwrap();
        assert!(r.uscita.ends_with(".epub") && Path::new(&r.uscita).is_file(), "{}", r.uscita);
        assert!(r.cartella.contains("Ebook") && Path::new(&libro).is_file());
        assert!(r.rapporto.trim().len() > 20, "{}", r.rapporto);
        // con la copertina scelta dalla libreria (anche aperta, in PDF)
        let libro2 = copia_di_lavoro("libro_esempio.pdf");
        let cop = copia_di_lavoro("copertina_esempio.pdf");
        let sc = scelte(&[("copertina", "scegli"), ("file_copertina", &cop), ("lingua", "it")]);
        let r2 = esegui_prova(&m(), "ebook", &libro2, &sc).unwrap();
        assert!(Path::new(&r2.uscita).is_file() && r2.uscita.ends_with(".epub"), "{}", r2.uscita);
        // «Scelgo un file» senza file: messaggio chiaro
        let e = esegui_prova(&m(), "ebook", &libro2, &scelte(&[("copertina", "scegli")])).unwrap_err();
        assert!(e.contains("copertina"), "{e}");
        // un .docx non è il PDF finale
        let ms = copia_di_lavoro("manoscritto_esempio.docx");
        assert!(esegui_prova(&m(), "ebook", &ms, &HashMap::new()).unwrap_err().contains("PDF"));
    }

    #[test]
    fn le_opzioni_dell_ebook_prendono_la_copertina_dalla_libreria() {
        let v = opzioni_di(&m(), "ebook").unwrap();
        let righe = v["righe"].as_array().unwrap();
        let i = righe.iter().position(|r| r["chiave"] == "copertina").unwrap();
        assert_eq!(righe[i + 1]["chiave"], "file_copertina");
        assert_eq!(righe[i]["voci"].as_array().unwrap().len(), 2);
    }

    #[test]
    fn prepara_immagini_da_manoscritto_e_da_immagine_sola() {
        let ms = copia_di_lavoro("manoscritto_esempio.docx");
        let r = esegui_prova(&m(), "prepara_immagini", &ms, &scelte(&[("colore", "grigio")])).unwrap();
        assert!(Path::new(&r.uscita).is_dir() && r.uscita.ends_with("immagini stampa"), "{}", r.uscita);
        assert!(r.rapporto.contains("PREPARA IMMAGINI"), "{}", r.rapporto);
        let foto = std::fs::read_dir(&r.uscita).unwrap().flatten().map(|e| e.path()).find(|p| p.extension().is_some_and(|e| e == "tif"));
        assert!(foto.is_some(), "nessun TIFF in {}", r.uscita);
        // un\u{2019}immagine sola, presa dalla cartella di Pulisci: risultato «<nome> – stampa», nessuna cartella provvisoria
        let dir = cartella_nuova("img");
        let png = dir.join("foto.png");
        let tif = foto.unwrap();
        let prova = format!("from PIL import Image; Image.open(r'{}').convert('RGB').save(r'{}')", tif.display(), png.display());
        let ok = m().comando("anteprima.py").is_ok()
            && Command::new(&m().python).args(["-c", &prova]).status().map(|s| s.success()).unwrap_or(false);
        assert!(ok);
        let r2 = esegui_prova(&m(), "prepara_immagini", &png.to_string_lossy(), &HashMap::new()).unwrap();
        assert!(r2.uscita.ends_with("foto – stampa"), "{}", r2.uscita);
        assert!(!dir.join("foto").exists(), "la cartella provvisoria doveva sparire");
        assert!(png.is_file());
        assert!(esegui_prova(&m(), "prepara_immagini", &dir.join("x.txt").to_string_lossy(), &HashMap::new()).is_err());
    }

    #[test]
    fn le_anteprime_mostrano_pdf_immagini_e_cartelle_e_tacciono_sul_resto() {
        let libro = copia_di_lavoro("libro_esempio.pdf");
        let a = anteprime_di(&m(), &libro, 300);
        assert_eq!(a.len(), 1);
        assert!(a[0].img.starts_with("data:image/jpeg;base64,"));
        let ms = copia_di_lavoro("manoscritto_esempio.docx");
        assert!(anteprime_di(&m(), &ms, 300).is_empty());
        assert!(anteprime_di(&m(), "/non/esiste.png", 300).is_empty());
        // la seconda volta arriva dal ricordo (stessa immagine, senza rifarla); un file cambiato si rifà
        let i = std::time::Instant::now();
        assert_eq!(anteprime_di(&m(), &libro, 300)[0].img, a[0].img);
        assert!(i.elapsed().as_millis() < 20, "{:?}", i.elapsed());
        std::fs::copy(copia_di_lavoro("copertina_esempio.pdf"), &libro).unwrap();
        assert_ne!(anteprime_di(&m(), &libro, 300)[0].img, a[0].img);
    }

    /// un'immagine inventata per le prove della copertina
    fn immagine_di_prova(cartella: &Path, nome: &str) -> String {
        let f = cartella.join(nome);
        let codice = format!(
            "from PIL import Image, ImageDraw\nim = Image.new('RGB', (1800, 2700), (40, 60, 110))\nd = ImageDraw.Draw(im)\nfor i in range(0, 1800, 90): d.ellipse((i, i, i + 500, i + 500), outline=(230, 200, 120), width=14)\nim.save(r'{}', quality=90)",
            f.display()
        );
        assert!(Command::new(&m().python).args(["-c", &codice]).status().unwrap().success());
        f.to_string_lossy().into_owned()
    }

    #[test]
    fn le_opzioni_della_copertina_hanno_schede_caratteri_e_immagini_dalla_libreria() {
        let libro = copia_di_lavoro("libro_esempio.pdf");
        let v = opzioni_col_file(&m(), "copertina", &libro).unwrap();
        let schede = v["schede"].as_array().unwrap();
        assert!(schede.len() >= 6);
        assert!(v["dal_vivo"] == true && v["senza_file"] == true && v["dipende_dal_file"] == true);
        assert!(v["caratteri"].as_object().is_some_and(|c| !c.is_empty()), "nessun carattere installato?");
        let tutte: Vec<&serde_json::Value> = schede.iter().flat_map(|s| s["righe"].as_array().unwrap()).collect();
        assert!(!tutte.iter().any(|r| r["tipo"] == "pulsante"));
        assert!(tutte.iter().any(|r| r["chiave_file"] == "extra1"));
        let testo = serde_json::to_string(&v).unwrap();
        assert!(!testo.contains("Affinity") && !testo.contains("Finder"), "testi non neutri");
        // il formato proposto viene dal PDF interno
        assert!(testo.contains("dal-pdf"));
        // le 9 famiglie e le scelte che seguono lo stampatore (niente più profilo «Italiano»)
        let layout = tutte.iter().find(|r| r["chiave"] == "layout").unwrap();
        assert_eq!(layout["famiglie"].as_array().unwrap().len(), 9);
        let codice = tutte.iter().find(|r| r["chiave"] == "codice_barre").unwrap();
        assert_eq!(codice["dipende_da"], "stampa");
        assert_eq!(codice["predefiniti"]["kdp"], "stampatore");
        assert!(!tutte.iter().any(|r| r["chiave"] == "profilo"));
    }

    #[test]
    fn crea_copertina_senza_file_e_con_il_pdf_e_un_immagine() {
        let doc = cartella_nuova("cop-doc").canonicalize().unwrap();
        let sc = scelte(&[("stampa", "kdp"), ("formato", "6x9"), ("pagine", "200"), ("titolo", "Il porto")]);
        let r = esegui(&m(), "copertina", "", &sc, &doc).unwrap();
        assert!(r.uscita.ends_with("_copertina.idml") && r.cartella.contains("Copertina"), "{}", r.uscita);
        assert!(r.anteprima.ends_with("_copertina_anteprima.pdf"), "{}", r.anteprima);
        assert!(r.rapporto.contains("MISURE"), "{}", r.rapporto);
        // con il PDF interno scelto e un'immagine presa dalla libreria come copertina, testi lunghi a capo
        let d = cartella_nuova("cop-img");
        let img = immagine_di_prova(&d, "fronte.jpg");
        let libro = copia_di_lavoro("libro_esempio.pdf");
        let sc = scelte(&[
            ("stampa", "kdp"), ("formato", "dal-pdf"), ("pagine", "160"), ("titolo", "Il porto"),
            ("extra1", &img), ("img1", "copertina"), ("quarta", "Primo capoverso.\n\nSecondo capoverso."),
        ]);
        let r = esegui(&m(), "copertina", &libro, &sc, &doc).unwrap();
        assert!(r.cartella.ends_with("libro_esempio – Copertina"), "{}", r.cartella);
        assert!(Path::new(&r.cartella).join("fronte.jpg").is_file(), "l'immagine va copiata accanto alla copertina");
        let testi = std::fs::read_to_string(Path::new(&r.cartella).join("fronte_testi_copertina.txt")).unwrap_or_default();
        assert!(testi.contains("Primo capoverso.\n\nSecondo capoverso."), "{testi}");
        assert!(Path::new(&img).is_file());
    }

    #[test]
    fn l_anteprima_dal_vivo_non_scrive_accanto_ai_file() {
        let d = cartella_nuova("vivo");
        let img = immagine_di_prova(&d, "fronte.jpg");
        let tmp = cartella_nuova("vivo-tmp");
        let sc = scelte(&[("stampa", "kdp"), ("formato", "6x9"), ("pagine", "120"), ("img1", "copertina")]);
        let v = dal_vivo(&m(), &img, &sc, &tmp).unwrap();
        assert!(v.img.starts_with("data:image/jpeg;base64,") && v.rapporto.contains("MISURE"));
        let accanto: Vec<_> = std::fs::read_dir(&d).unwrap().flatten().map(|e| e.file_name()).collect();
        assert_eq!(accanto.len(), 1, "accanto al file è comparso qualcosa: {accanto:?}");
        // un'immagine scelta che non c'è più: messaggio chiaro
        let sc2 = scelte(&[("extra1", "/non/esiste.jpg")]);
        let e = dal_vivo(&m(), &img, &sc2, &tmp).unwrap_err();
        assert!(e.contains("spostata"), "{e}");
    }

    /// Uno script finto che racconta tre passi (con una pausa tra l\u{2019}uno e l\u{2019}altro) e scrive anche un
    /// messaggio normale su stderr: il Command pronto per avviarlo, con il Python incluso.
    fn script_che_avanza() -> Command {
        let d = cartella_nuova("avanza");
        let f = d.join("finto.py");
        let strumenti = m().strumenti.to_string_lossy().into_owned();
        std::fs::write(
            &f,
            format!(
                "import sys, time\nsys.path.insert(0, {strumenti:?})\nfrom condivisi import avanzamento\n\
                 for i in range(1, 4):\n    avanzamento.passo(i, 3, f'Pagina {{i}} di 3')\n    time.sleep(0.15)\n\
                 avanzamento.passo('2', None, None)\nprint('un avviso', file=sys.stderr)\nprint('fatto.txt')\n"
            ),
        )
        .unwrap();
        let mut c = Command::new(&m().python);
        c.args(["-B", "-E", "-s", "-X", "utf8"]).arg(&f).current_dir(&d);
        c
    }

    /// I passi arrivano nell\u{2019}ordine e mentre lo script gira (non tutti insieme alla fine).
    fn controlla_passi(arrivati: &[(Passo, std::time::Instant)], fine: std::time::Instant) {
        let testi: Vec<_> = arrivati.iter().map(|(p, _)| (p.fatto, p.totale, p.testo.as_str())).collect();
        assert_eq!(testi, [(1, 3, "Pagina 1 di 3"), (2, 3, "Pagina 2 di 3"), (3, 3, "Pagina 3 di 3"), (2, 0, "")]);
        assert!(fine.duration_since(arrivati[0].1) >= std::time::Duration::from_millis(300), "il primo passo è arrivato solo alla fine");
    }

    #[test]
    fn l_avanzamento_arriva_riga_per_riga_mentre_lo_script_gira() {
        let arrivati = std::sync::Mutex::new(vec![]);
        let u = avvia_e_ascolta(&mut script_che_avanza(), &|p| arrivati.lock().unwrap().push((p, std::time::Instant::now()))).unwrap();
        let fine = std::time::Instant::now();
        assert!(u.status.success());
        assert_eq!(String::from_utf8_lossy(&u.stdout).trim(), "fatto.txt");
        // le righe di avanzamento non finiscono tra i messaggi d\u{2019}errore
        assert_eq!(String::from_utf8_lossy(&u.stderr).trim(), "un avviso");
        controlla_passi(&arrivati.lock().unwrap(), fine);
    }

    #[test]
    #[cfg(unix)]
    fn l_avanzamento_arriva_anche_dal_motore_acceso() {
        let arrivati = std::sync::Mutex::new(vec![]);
        let u = acceso::esegui(&m(), &script_che_avanza(), &|p| arrivati.lock().unwrap().push((p, std::time::Instant::now())))
            .expect("il motore acceso non risponde");
        let fine = std::time::Instant::now();
        assert!(u.status.success());
        assert_eq!(String::from_utf8_lossy(&u.stdout).trim(), "fatto.txt");
        assert_eq!(String::from_utf8_lossy(&u.stderr).trim(), "un avviso");
        controlla_passi(&arrivati.lock().unwrap(), fine);
    }

    #[test]
    fn le_righe_di_avanzamento_si_leggono_con_prudenza() {
        let p = |s: &str| passo_dalla_riga(s);
        assert_eq!(p("PECIA_AVANZAMENTO {\"fatto\": \"3\", \"totale\": 12.0, \"testo\": \" Pagina \"}\n"),
            Some(Passo { fatto: 3, totale: 12, testo: "Pagina".into() }));
        assert_eq!(p("PECIA_AVANZAMENTO {\"fatto\": -1}").map(|x| (x.fatto, x.totale)), Some((0, 0)));
        assert_eq!(p("PECIA_AVANZAMENTO non json"), None);
        assert_eq!(p("Traceback PECIA_AVANZAMENTO {}"), None);
        assert_eq!(p("PECIA_AVANZAMENTO [1, 2]"), None);
    }

    #[test]
    #[cfg(unix)]
    fn il_motore_acceso_risponde_e_non_tiene_lo_stato() {
        // risponde davvero (non è la strada di riserva) e passa gli errori degli script
        let mut c = m().comando("copertina.py").unwrap();
        c.arg("--verifica");
        let u = acceso::esegui(&m(), &c, &|_| {}).expect("il motore acceso non risponde");
        assert!(u.status.success() && String::from_utf8_lossy(&u.stdout).contains("Crea copertina"));
        let mut c = m().comando("copertina.py").unwrap();
        c.args(["--scelte", "stampa=kdp"]);
        let u = acceso::esegui(&m(), &c, &|_| {}).unwrap();
        assert!(!u.status.success() && String::from_utf8_lossy(&u.stderr).contains("formato"));
        // una copertina per la tipografia cambia le regole; quella dopo deve partire pulita
        let d = cartella_nuova("acceso");
        let img = immagine_di_prova(&d, "fronte.jpg");
        let tmp = cartella_nuova("acceso-tmp");
        let kdp = scelte(&[("stampa", "kdp"), ("formato", "6x9"), ("pagine", "120"), ("img1", "copertina")]);
        let mut tip = kdp.clone();
        tip.insert("stampa".into(), "tipografia".into());
        let prima = dal_vivo(&m(), &img, &kdp, &tmp).unwrap().rapporto;
        let t = std::time::Instant::now();
        dal_vivo(&m(), &img, &tip, &tmp).unwrap();
        let dopo = dal_vivo(&m(), &img, &kdp, &tmp).unwrap().rapporto;
        assert_eq!(prima, dopo);
        assert!(dopo.contains("copertura massima 240%"), "{dopo}");
        println!("due anteprime dal vivo con il motore acceso: {:?}", t.elapsed());
    }

    #[test]
    fn modifica_copertina_riapre_le_scelte_e_rifà_nella_stessa_cartella() {
        let d = cartella_nuova("mod");
        let img = immagine_di_prova(&d, "fronte.jpg");
        let doc = cartella_nuova("mod-doc");
        let sc = scelte(&[
            ("stampa", "kdp"), ("formato", "6x9"), ("pagine", "200"), ("titolo", "Il porto"),
            ("img1", "copertina"), ("quarta", "Uno.\n\nDue."),
        ]);
        let r = esegui(&m(), "copertina", &img, &sc, &doc).unwrap();
        let cartella = PathBuf::from(&r.cartella);
        assert!(Path::new(&r.uscita).with_extension("pecia").is_file());
        let misure_prima = r.rapporto.clone();
        // si riapre dal PDF d'anteprima: scelte di allora, file di partenza nella cartella
        let ri = riapri(Path::new(&r.anteprima)).unwrap();
        assert_eq!(ri.scelte.get("pagine").map(String::as_str), Some("200"));
        assert_eq!(ri.scelte.get("titolo").map(String::as_str), Some("Il porto"));
        assert!(ri.file.ends_with("fronte.jpg") && Path::new(&ri.file).parent() == Some(cartella.as_path()));
        // si cambiano le pagine e si rifà: stessa cartella, dorso nuovo, IDML di prima conservato
        let mut nuove = ri.scelte.clone();
        nuove.insert("pagine".into(), "320".into());
        let r2 = esegui(&m(), "copertina", &ri.file, &nuove, &doc).unwrap();
        assert_eq!(r2.cartella, r.cartella);
        assert_ne!(r2.rapporto, misure_prima);
        assert!(r2.rapporto.contains("320 pagine"), "{}", r2.rapporto);
        assert!(cartella.join("Versioni precedenti").read_dir().unwrap().count() >= 1);
        assert!(!cartella.join("fronte – Copertina").exists(), "niente cartelle dentro la cartella");
        assert!(riapri(&d.join("fronte.jpg")).is_err(), "un file qualsiasi non è una copertina di Pecia");
        // anche una copertina fatta senza file si riapre
        let r3 = esegui(&m(), "copertina", "", &scelte(&[("formato", "6x9"), ("pagine", "100")]), &doc).unwrap();
        let ri3 = riapri(Path::new(&r3.uscita)).unwrap();
        assert!(ri3.file.is_empty());
        let r4 = esegui(&m(), "copertina", "", &ri3.scelte, &doc).unwrap();
        assert_eq!(r4.cartella, r3.cartella);
    }

    #[test]
    fn la_sessione_si_ricorda_e_toglie_i_file_spariti() {
        let d = cartella_nuova("lib");
        let c = copia_di_lavoro("libro_esempio.pdf");
        let f = d.join("libreria.json");
        // il formato di prima della 0.3: solo l'elenco
        std::fs::write(&f, serde_json::to_string(&vec![c.clone(), "/non/esiste.pdf".to_string()]).unwrap()).unwrap();
        let l = leggi_file_sessione(&f);
        assert_eq!(l.stato["libreria"], serde_json::json!([c.clone()]));
        assert_eq!(l.mancanti, 1);
        std::fs::write(&f, b"rovinato").unwrap();
        assert_eq!(leggi_file_sessione(&f).stato["libreria"], serde_json::json!([]));
        // quello del passo 3: {progetto, percorsi}
        std::fs::write(&f, serde_json::json!({"progetto": "", "percorsi": [c.clone()]}).to_string()).unwrap();
        assert_eq!(leggi_file_sessione(&f).stato["libreria"], serde_json::json!([c.clone()]));
        // quello di adesso: anche il progetto aperto e lo stato degli strumenti
        let pr = d.join("Libro.pecia");
        scrivi_progetto(&pr, &serde_json::json!({"libreria": [c.clone()]})).unwrap();
        let st = serde_json::json!({"libreria": [c.clone()], "scelto": c, "aperto": "pulisci", "scelte": [{"strumento": "pulisci", "file": "", "scelte": {"profilo": "Italiano"}}], "esiti": []});
        scrivi_json(&f, &serde_json::json!({"progetto": pr.to_string_lossy(), "stato": st})).unwrap();
        let l = leggi_file_sessione(&f);
        assert_eq!(l.progetto, pr.to_string_lossy());
        // la sessione di prima delle cartelle: tutto alla radice
        let mut atteso = st.clone();
        atteso["cartelle"] = serde_json::json!([]);
        atteso["cartella_di"] = serde_json::json!({});
        // e di prima della scheda del libro: scheda vuota
        atteso["scheda"] = serde_json::json!({});
        // e di prima dei ruoli: nessun ruolo (li propone l'interfaccia)
        atteso["ruolo_di"] = serde_json::json!({});
        atteso["da_confermare"] = serde_json::json!([]);
        assert_eq!(l.stato, atteso);
        // con le cartelle: si ricordano anche quelle vuote
        let mut st = atteso;
        st["cartelle"] = serde_json::json!(["Bozze", "Interni", "Interni/Capitoli"]);
        st["cartella_di"] = serde_json::json!({ c.clone(): "Interni/Capitoli" });
        scrivi_json(&f, &serde_json::json!({"progetto": "", "stato": st})).unwrap();
        assert_eq!(leggi_file_sessione(&f).stato, st);
    }

    #[test]
    fn le_cartelle_della_libreria_si_salvano_e_si_ritrovano() {
        let d = cartella_nuova("cartelle");
        std::fs::create_dir_all(d.join("testi")).unwrap();
        let dentro = d.join("testi/manoscritto.docx");
        std::fs::copy(esempio("manoscritto_esempio.docx"), &dentro).unwrap();
        let dentro = dentro.to_string_lossy().into_owned();
        let fuori = copia_di_lavoro("libro_esempio.pdf");
        let terzo = d.join("note.txt");
        std::fs::write(&terzo, "note").unwrap();
        let terzo = terzo.to_string_lossy().into_owned();
        let stato = serde_json::json!({
            "libreria": [dentro, fuori, terzo],
            // nomi da ripulire, una cartella vuota, una sottocartella senza la cartella che la contiene
            "cartelle": ["Vuota", " Interni / Capitoli ", ""],
            "cartella_di": { dentro.clone(): "Interni/Capitoli", fuori.clone(): "Stampa//", "/non/in/libreria.pdf": "X" },
            "scelto": dentro, "aperto": "", "scelte": [], "esiti": []
        });
        let file = d.join("Libro.pecia");
        scrivi_progetto(&file, &stato).unwrap();
        let testo = std::fs::read_to_string(&file).unwrap();
        assert!(testo.contains("\"cartella\": \"Interni/Capitoli\"") && !testo.contains(&d.to_string_lossy().into_owned()));
        let p = leggi_progetto_da(&file).unwrap();
        assert_eq!(p.stato["libreria"], serde_json::json!([dentro, fuori, terzo]));
        assert_eq!(p.stato["cartelle"], serde_json::json!(["Interni", "Interni/Capitoli", "Stampa", "Vuota"]));
        assert_eq!(p.stato["cartella_di"], serde_json::json!({ dentro.clone(): "Interni/Capitoli", fuori.clone(): "Stampa" }));
        // spostato di cartella: i file si ritrovano con le loro cartelle
        let nuova = d.with_file_name(format!("{}-spostata", d.file_name().unwrap().to_string_lossy()));
        let _ = std::fs::remove_dir_all(&nuova);
        std::fs::rename(&d, &nuova).unwrap();
        let p = leggi_progetto_da(&nuova.join("Libro.pecia")).unwrap();
        let nd = nuova.join("testi/manoscritto.docx").to_string_lossy().into_owned();
        assert_eq!(p.stato["cartella_di"][&nd], "Interni/Capitoli");
        assert_eq!(p.stato["cartella_di"][&fuori], "Stampa");
        assert!(p.stato["cartella_di"].get(nuova.join("note.txt").to_string_lossy().as_ref()).is_none());
        // un file sparito porta via la sua cartella dal file, non la cartella dalla libreria
        std::fs::remove_file(&fuori).unwrap();
        let p = leggi_progetto_da(&nuova.join("Libro.pecia")).unwrap();
        assert!(p.stato["cartelle"].as_array().unwrap().contains(&serde_json::json!("Stampa")));
        assert!(p.stato["cartella_di"].get(&fuori).is_none());
    }

    #[test]
    fn il_progetto_si_salva_si_riapre_e_si_sposta() {
        let d = cartella_nuova("progetto");
        std::fs::create_dir_all(d.join("testi")).unwrap();
        let dentro = d.join("testi/manoscritto.docx");
        std::fs::copy(esempio("manoscritto_esempio.docx"), &dentro).unwrap();
        let dentro = dentro.to_string_lossy().into_owned();
        let uscita = d.join("testi/manoscritto_preventivo.txt");
        std::fs::write(&uscita, "Parole: 1000").unwrap();
        let uscita = uscita.to_string_lossy().into_owned();
        let fuori = copia_di_lavoro("libro_esempio.pdf");
        let stato = serde_json::json!({
            "libreria": [dentro, fuori],
            "scelto": fuori,
            "aperto": "conta_parole",
            "scelte": [
                {"strumento": "conta_parole", "file": "", "scelte": {"tariffa": "12"}},
                {"strumento": "copertina", "file": dentro, "scelte": {"titolo": "Il mio libro", "extra1": dentro}}
            ],
            "esiti": [
                {"file": dentro, "strumento": "conta_parole", "nome": "Conta parole", "uscita": uscita, "cartella": d.join("testi").to_string_lossy(), "rapporto": "Parole: 1000", "anteprima": ""},
                {"file": fuori, "strumento": "controlla_pdf", "nome": "Controlla PDF", "uscita": "/non/esiste/più.txt", "cartella": "", "rapporto": "", "anteprima": ""}
            ]
        });
        let file = con_estensione_pecia(&d.join("Il mio libro").to_string_lossy());
        assert!(file.to_string_lossy().ends_with("Il mio libro.pecia"));
        scrivi_progetto(&file, &stato).unwrap();
        // dentro il file: relativo per quello nella cartella (anche nelle scelte e nei risultati), completo per l'altro
        let testo = std::fs::read_to_string(&file).unwrap();
        assert!(testo.contains("\"./testi/manoscritto.docx\"") && testo.contains("\"tipo\": \"progetto\""));
        assert!(testo.contains("\"extra1\": \"./testi/manoscritto.docx\"") && testo.contains("\"uscita\": \"./testi/manoscritto_preventivo.txt\""));
        assert!(!testo.contains(&d.to_string_lossy().into_owned()));
        let p = leggi_progetto_da(&file).unwrap();
        assert_eq!(p.stato["libreria"], serde_json::json!([dentro, fuori]));
        assert_eq!(p.stato["scelto"], serde_json::json!(fuori));
        assert_eq!(p.stato["aperto"], "conta_parole");
        assert_eq!(p.stato["scelte"], stato["scelte"]);
        // il risultato con l'uscita sparita non torna
        assert_eq!(p.stato["esiti"].as_array().unwrap().len(), 1);
        assert_eq!(p.stato["esiti"][0]["rapporto"], "Parole: 1000");
        // la cartella spostata: i file dentro si ritrovano, anche nelle scelte e nei risultati
        let nuova = d.with_file_name(format!("{}-spostata", d.file_name().unwrap().to_string_lossy()));
        let _ = std::fs::remove_dir_all(&nuova);
        std::fs::rename(&d, &nuova).unwrap();
        let p = leggi_progetto_da(&nuova.join("Il mio libro.pecia")).unwrap();
        let nd = nuova.join("testi/manoscritto.docx").to_string_lossy().into_owned();
        assert_eq!(p.stato["libreria"][0], serde_json::json!(nd));
        assert_eq!(p.stato["scelte"][1]["file"], serde_json::json!(nd));
        assert_eq!(p.stato["scelte"][1]["scelte"]["extra1"], serde_json::json!(nd));
        assert_eq!(p.stato["esiti"][0]["file"], serde_json::json!(nd));
        assert!(p.mancanti.is_empty());
        // un file sparito si segnala, il file scelto torna al primo e i suoi risultati spariscono
        std::fs::remove_file(&fuori).unwrap();
        let p = leggi_progetto_da(&nuova.join("Il mio libro.pecia")).unwrap();
        assert_eq!(p.mancanti, vec![fuori]);
        assert_eq!(p.stato["scelto"], serde_json::json!(nd));
        // nessun file provvisorio lasciato in giro
        assert!(!nuova.join(".Il mio libro.pecia.salvo").exists());
    }

    #[test]
    fn la_scheda_del_libro_prende_i_menu_dagli_strumenti() {
        let spec = scheda_di(&m()).unwrap();
        let righe = righe_di(&spec);
        let riga = |k: &str| righe.iter().find(|r| r["chiave"] == k).cloned().unwrap_or_else(|| panic!("manca {k}"));
        for k in CAMPI_SCHEDA {
            riga(k);
        }
        // i menu cominciano vuoti («—») e hanno le voci degli strumenti; nessun valore proposto
        for k in ["stampa", "legatura", "formato", "carta", "lingua"] {
            let r = riga(k);
            assert_eq!(r["voci"][0][0], "", "{k}");
            assert!(r.get("predefinito").is_none(), "{k}");
        }
        assert!(riga("formato")["voci"].as_array().unwrap().iter().any(|v| v[0] == "6x9"));
        assert!(riga("lingua")["voci"].as_array().unwrap().iter().any(|v| v[0] == "it"));
        assert_eq!(riga("formato_altro")["mostra_se"]["chiave"], "formato");
        assert_eq!(spec["bottone"], "");
    }

    #[test]
    fn la_scheda_del_libro_si_salva_nel_progetto() {
        let d = cartella_nuova("scheda");
        let stato = serde_json::json!({
            "libreria": [],
            // un numero arriva come numero: si tiene come testo; i vuoti e i campi sconosciuti non si salvano
            "scheda": {"titolo": "  Il mare  ", "pagine": 240, "autore": "", "colore": "rosso", "formato": "6x9", "isbn": null}
        });
        let file = d.join("Libro.pecia");
        scrivi_progetto(&file, &stato).unwrap();
        let p = leggi_progetto_da(&file).unwrap();
        assert_eq!(p.stato["scheda"], serde_json::json!({"titolo": "Il mare", "pagine": "240", "formato": "6x9"}));
        // un progetto di prima, senza scheda, si apre con la scheda vuota
        std::fs::write(&file, r#"{"pecia":1,"tipo":"progetto","libreria":[]}"#).unwrap();
        assert_eq!(leggi_progetto_da(&file).unwrap().stato["scheda"], serde_json::json!({}));
        // anche la sessione la ricorda
        let sess = d.join("libreria.json");
        std::fs::write(&sess, serde_json::json!({"progetto": "", "stato": {"libreria": [], "scheda": {"titolo": "Il mare"}}}).to_string()).unwrap();
        assert_eq!(leggi_file_sessione(&sess).stato["scheda"]["titolo"], "Il mare");
    }

    #[test]
    fn pecia_propone_il_ruolo_dei_file() {
        let d = cartella_nuova("ruoli");
        let copia = |nome: &str, come: &str| {
            std::fs::copy(esempio(nome), d.join(come)).unwrap();
            d.join(come).to_string_lossy().into_owned()
        };
        let manoscritto = copia("manoscritto_esempio.docx", "romanzo.docx");
        let interno = copia("libro_esempio.pdf", "interno.pdf");
        let distesa = copia("copertina_esempio.pdf", "stampa.pdf");
        let idml = d.join("libro_copertina.idml");
        std::fs::write(&idml, "x").unwrap();
        let idml_interno = d.join("impaginato.idml");
        std::fs::write(&idml_interno, "x").unwrap();
        let foto = d.join("autore.jpg");
        std::fs::write(&foto, "x").unwrap();
        let rotto = d.join("rotto.pdf");
        std::fs::write(&rotto, "non è un pdf").unwrap();
        let s = |p: &Path| p.to_string_lossy().into_owned();
        let tutti = vec![manoscritto, interno, distesa, s(&idml), s(&idml_interno), s(&foto), s(&rotto)];
        let r = riconosci_di(&m(), &tutti);
        let ruoli: Vec<(&str, bool, u32)> = r.iter().map(|x| (x.ruolo.as_str(), x.incerto, x.pagine)).collect();
        assert_eq!(
            ruoli,
            vec![
                ("manoscritto", false, 0),
                ("interno", false, 16),
                ("copertina", false, 1),
                ("copertina", false, 0),
                ("interno", false, 0),
                ("immagini", false, 0),
                // un PDF che non si legge: «altri file», da confermare, mai un errore
                ("altri", true, 0),
            ]
        );
        assert_eq!(r[1].percorso, tutti[1]);
        // una pagina verticale: probabilmente il fronte, ma da confermare; poche pagine: interno da confermare
        let pagina = |p: u64, l: f64, a: f64| serde_json::json!({"pagine": p, "larghezza_mm": l, "altezza_mm": a});
        assert_eq!(ruolo_di_pdf(&pagina(1, 140.0, 210.0)), ("copertina", true, 1));
        assert_eq!(ruolo_di_pdf(&pagina(2, 300.0, 210.0)), ("copertina", false, 2));
        assert_eq!(ruolo_di_pdf(&pagina(3, 140.0, 210.0)), ("interno", true, 3));
        assert_eq!(ruolo_di_pdf(&pagina(4, 140.0, 210.0)), ("interno", false, 4));
    }

    #[test]
    fn i_ruoli_si_salvano_nel_progetto() {
        let d = cartella_nuova("ruoli-progetto");
        std::fs::copy(esempio("libro_esempio.pdf"), d.join("libro.pdf")).unwrap();
        std::fs::copy(esempio("copertina_esempio.pdf"), d.join("cop.pdf")).unwrap();
        let libro = d.join("libro.pdf").to_string_lossy().into_owned();
        let cop = d.join("cop.pdf").to_string_lossy().into_owned();
        let stato = serde_json::json!({
            "libreria": [libro, cop],
            // un ruolo sconosciuto non si tiene (il file torna da riconoscere); «da confermare» solo per chi ha un ruolo
            "ruolo_di": {libro.clone(): "interno", cop.clone(): "fantasia"},
            "da_confermare": [libro.clone(), cop.clone(), libro.clone()],
        });
        let file = d.join("Libro.pecia");
        scrivi_progetto(&file, &stato).unwrap();
        let scritto: serde_json::Value = serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
        assert_eq!(scritto["pecia"], 2);
        assert_eq!(scritto["libreria"][0], serde_json::json!({"percorso": "./libro.pdf", "ruolo": "interno", "da_confermare": true}));
        assert_eq!(scritto["libreria"][1], serde_json::json!({"percorso": "./cop.pdf"}));
        let p = leggi_progetto_da(&file).unwrap();
        assert_eq!(p.stato["ruolo_di"], serde_json::json!({libro.clone(): "interno"}));
        assert_eq!(p.stato["da_confermare"], serde_json::json!([libro.clone()]));
        // un progetto della versione 1 si apre senza ruoli; uno di una versione futura no
        std::fs::write(&file, r#"{"pecia":1,"tipo":"progetto","libreria":[{"percorso":"libro.pdf"}]}"#).unwrap();
        let p = leggi_progetto_da(&file).unwrap();
        assert_eq!(p.stato["ruolo_di"], serde_json::json!({}));
        assert_eq!(p.stato["da_confermare"], serde_json::json!([]));
        std::fs::write(&file, r#"{"pecia":3,"tipo":"progetto","libreria":[]}"#).unwrap();
        assert!(leggi_progetto_da(&file).unwrap_err().contains("più nuova"));
        // la raccolta porta con sé i ruoli, con i percorsi nuovi
        let dest = cartella_nuova("ruoli-raccolta");
        let r = raccogli_in(&d.join("Libro.pecia"), &stato, &dest).unwrap();
        let p = leggi_progetto_da(Path::new(&r.progetto)).unwrap();
        let nuovo = p.stato["libreria"][0].as_str().unwrap().to_string();
        assert!(nuovo.starts_with(&r.cartella));
        assert_eq!(p.stato["ruolo_di"][&nuovo], "interno");
        assert_eq!(p.stato["da_confermare"], serde_json::json!([nuovo]));
    }

    #[test]
    fn un_progetto_del_passo_3_si_apre_ancora() {
        let d = cartella_nuova("passo3");
        std::fs::copy(esempio("libro_esempio.pdf"), d.join("libro.pdf")).unwrap();
        let f = d.join("vecchio.pecia");
        std::fs::write(&f, r#"{"pecia":1,"tipo":"progetto","libreria":[{"percorso":"libro.pdf"}],"scelto":"libro.pdf"}"#).unwrap();
        let p = leggi_progetto_da(&f).unwrap();
        let l = d.join("libro.pdf").to_string_lossy().into_owned();
        assert_eq!(p.stato["libreria"], serde_json::json!([l.clone()]));
        assert_eq!(p.stato["scelto"], serde_json::json!(l));
        assert_eq!(p.stato["aperto"], "");
        // prima del passo 6b non c'erano cartelle: tutto alla radice
        assert_eq!(p.stato["cartelle"], serde_json::json!([]));
        assert_eq!(p.stato["cartella_di"], serde_json::json!({}));
    }

    #[test]
    fn un_file_che_non_e_un_progetto_si_dice_con_parole_chiare() {
        let d = cartella_nuova("non-progetto");
        let cop = d.join("x_copertina.pecia");
        std::fs::write(&cop, r#"{"pecia":1,"tipo":"copertina","file":"","scelte":{}}"#).unwrap();
        assert!(leggi_progetto_da(&cop).unwrap_err().contains("Modifica copertina"));
        let rotto = d.join("rotto.pecia");
        std::fs::write(&rotto, b"{non json").unwrap();
        assert!(leggi_progetto_da(&rotto).unwrap_err().contains("non è un progetto"));
        let futuro = d.join("futuro.pecia");
        std::fs::write(&futuro, r#"{"pecia":3,"tipo":"progetto"}"#).unwrap();
        assert!(leggi_progetto_da(&futuro).unwrap_err().contains("più nuova"));
        assert!(leggi_progetto_da(&d.join("manca.pecia")).unwrap_err().contains("spostato"));
    }

    #[test]
    fn una_cartella_si_importa_con_le_sottocartelle_e_senza_le_uscite() {
        let d = cartella_nuova("importa");
        let scrivi = |p: &str| {
            let f = d.join(p);
            std::fs::create_dir_all(f.parent().unwrap()).unwrap();
            std::fs::write(f, b"x").unwrap();
        };
        for p in ["b.docx", "A.PDF", "capitoli/uno.odt", "capitoli/immagini/foto.JPG", "note.xyz", ".nascosto.docx", ".cache/x.docx",
                  "libro – Pulisci/libro_pulito.docx", "Versioni precedenti/c 1.idml", "capitoli/appunti.txt"] {
            scrivi(p);
        }
        let r = elenca_cartella_da(&d).unwrap();
        let nomi: Vec<String> = r.file.iter().map(|f| f.strip_prefix(&format!("{}/", d.to_string_lossy())).unwrap().to_string()).collect();
        assert_eq!(nomi, vec!["A.PDF", "b.docx", "capitoli/appunti.txt", "capitoli/immagini/foto.JPG", "capitoli/uno.odt"]);
        assert!(!r.troncata);
        // troppi file: si prendono i primi e lo si dice
        for i in 0..MASSIMO_CARTELLA {
            scrivi(&format!("molti/f{i:04}.txt"));
        }
        let r = elenca_cartella_da(&d).unwrap();
        assert_eq!((r.file.len(), r.troncata), (MASSIMO_CARTELLA, true));
        assert!(elenca_cartella_da(&d.join("non-c-e")).is_err());
        assert!(elenca_cartella(d.join("b.docx").to_string_lossy().into_owned()).is_none());
    }

    #[test]
    fn la_cartella_esempi_da_i_file_attesi() {
        let r = elenca_cartella_da(&esempio("")).unwrap();
        let nomi: Vec<String> = r.file.iter().map(|f| Path::new(f).file_name().unwrap().to_string_lossy().into_owned()).collect();
        for atteso in ["libro_esempio.pdf", "manoscritto_esempio.docx", "copertina_esempio.pdf"] {
            assert!(nomi.iter().any(|n| n == atteso), "manca {atteso}: {nomi:?}");
        }
        // le cartelle di uscita degli esempi («manoscritto_esempio – Confronto») non entrano
        assert!(!r.file.iter().any(|f| f.contains(" \u{2013} ")));
    }

    #[test]
    fn raccogli_i_file_fa_una_cartella_che_si_apre_altrove() {
        let d = cartella_nuova("raccogli");
        std::fs::create_dir_all(d.join("testi")).unwrap();
        let dentro = d.join("testi/manoscritto.docx");
        std::fs::copy(esempio("manoscritto_esempio.docx"), &dentro).unwrap();
        let dentro = dentro.to_string_lossy().into_owned();
        // fuori dalla cartella del progetto, con lo stesso nome di un altro file della libreria
        let fuori = copia_di_lavoro("libro_esempio.pdf");
        std::fs::create_dir_all(d.join("altro")).unwrap();
        let doppio = d.join("altro/libro_esempio.pdf");
        std::fs::write(&doppio, b"un altro pdf").unwrap();
        let doppio = doppio.to_string_lossy().into_owned();
        // un'immagine usata dalla copertina ma non nella libreria
        let foto = immagine_di_prova(&d, "foto.png");
        let uscita = d.join("testi/uscita.txt");
        std::fs::write(&uscita, "x").unwrap();
        let stato = serde_json::json!({
            "libreria": [dentro, fuori, doppio],
            "cartelle": ["Interni", "Vuota"],
            "cartella_di": { dentro.clone(): "Interni" },
            "scelto": dentro, "aperto": "copertina",
            "scelte": [{"strumento": "copertina", "file": dentro, "scelte": {"titolo": "Libro", "extra1": foto, "pdf": fuori}}],
            "esiti": [{"file": dentro, "strumento": "conta_parole", "nome": "Conta parole", "uscita": uscita.to_string_lossy(), "cartella": "", "rapporto": "", "anteprima": ""}]
        });
        let pr = d.join("Il libro.pecia");
        scrivi_progetto(&pr, &stato).unwrap();
        let prima = std::fs::read(&pr).unwrap();
        let dest = d.join("consegna");
        std::fs::create_dir_all(&dest).unwrap();
        let r = raccogli_in(&pr, &stato, &dest).unwrap();
        let c = dest.join("Il libro \u{2013} raccolta");
        assert_eq!(Path::new(&r.cartella), c);
        assert_eq!(r.file, 4);
        assert!(r.byte > 1000);
        for f in ["Interni/manoscritto.docx", "libro_esempio.pdf", "libro_esempio 2.pdf", "File collegati/foto.png", "Il libro.pecia"] {
            assert!(c.join(f).is_file(), "manca {f}");
        }
        assert_eq!(std::fs::read(c.join("libro_esempio 2.pdf")).unwrap(), b"un altro pdf");
        // gli originali non si toccano
        assert_eq!(std::fs::read(&pr).unwrap(), prima);
        assert!(Path::new(&dentro).is_file() && Path::new(&fuori).is_file());
        // nel progetto raccolto solo percorsi relativi
        let testo = std::fs::read_to_string(c.join("Il libro.pecia")).unwrap();
        assert!(!testo.contains(&d.to_string_lossy().into_owned()) && !testo.contains(&fuori), "{testo}");
        // la raccolta spostata altrove si apre così com'è
        let altrove = cartella_nuova("raccogli-altrove").join("ricevuta");
        std::fs::rename(&c, &altrove).unwrap();
        let p = leggi_progetto_da(&altrove.join("Il libro.pecia")).unwrap();
        assert!(p.mancanti.is_empty());
        let a = |f: &str| altrove.join(f).to_string_lossy().into_owned();
        assert_eq!(p.stato["libreria"], serde_json::json!([a("Interni/manoscritto.docx"), a("libro_esempio.pdf"), a("libro_esempio 2.pdf")]));
        assert_eq!(p.stato["cartelle"], serde_json::json!(["Interni", "Vuota"]));
        assert_eq!(p.stato["cartella_di"], serde_json::json!({ a("Interni/manoscritto.docx"): "Interni" }));
        assert_eq!(p.stato["scelto"], serde_json::json!(a("Interni/manoscritto.docx")));
        assert_eq!(p.stato["scelte"][0]["file"], serde_json::json!(a("Interni/manoscritto.docx")));
        assert_eq!(p.stato["scelte"][0]["scelte"]["extra1"], serde_json::json!(a("File collegati/foto.png")));
        assert_eq!(p.stato["scelte"][0]["scelte"]["pdf"], serde_json::json!(a("libro_esempio.pdf")));
        assert_eq!(p.stato["esiti"], serde_json::json!([]));
        // una seconda raccolta non va mai su quella che c'è
        raccogli_in(&pr, &stato, &dest).unwrap();
        let r2 = raccogli_in(&pr, &stato, &dest).unwrap();
        assert!(r2.cartella.ends_with("Il libro \u{2013} raccolta 2"), "{}", r2.cartella);
        assert!(raccogli_in(&pr, &stato, &d.join("non-c-e")).is_err());
        // la raccolta non rientra se si importa la cartella che la contiene
        assert!(elenca_cartella_da(&dest).unwrap().file.is_empty());
    }

    /// La prova di chiusura della 0.3: il libro d'esempio fa tutto il giro di un progetto, come farebbe
    /// l'interfaccia (che manda e riceve lo stesso «stato del lavoro»).
    #[test]
    fn giro_completo_della_0_3_sul_libro_d_esempio() {
        // 1. una cartella di lavoro con gli esempi, il manoscritto in una sottocartella
        let base = cartella_nuova("giro-03");
        let libro = base.join("Libro");
        std::fs::create_dir_all(libro.join("testi")).unwrap();
        std::fs::copy(esempio("libro_esempio.pdf"), libro.join("libro_esempio.pdf")).unwrap();
        std::fs::copy(esempio("copertina_esempio.pdf"), libro.join("copertina_esempio.pdf")).unwrap();
        std::fs::copy(esempio("manoscritto_esempio.docx"), libro.join("testi/manoscritto_esempio.docx")).unwrap();
        // 2. importa la cartella: le cartelle della libreria come sul disco («Libro», «Libro/testi»)
        let importati = elenca_cartella_da(&libro).unwrap();
        assert_eq!(importati.file.len(), 3);
        let mut cartella_di = serde_json::Map::new();
        for f in &importati.file {
            let rel = Path::new(f).strip_prefix(&libro).unwrap();
            let sotto = rel.parent().map(|p| p.to_string_lossy().into_owned()).unwrap_or_default();
            let c = if sotto.is_empty() { "Libro".to_string() } else { format!("Libro/{sotto}") };
            cartella_di.insert(f.clone(), serde_json::json!(c));
        }
        let manoscritto = libro.join("testi/manoscritto_esempio.docx").to_string_lossy().into_owned();
        let pdf = libro.join("libro_esempio.pdf").to_string_lossy().into_owned();
        // 3. una cartella nuova e un file spostato dentro
        cartella_di.insert(pdf.clone(), serde_json::json!("Stampa"));
        // 4. un lavoro con uno strumento
        let r = esegui_prova(&m(), "conta_parole", &manoscritto, &scelte(&[("tariffa", "12")])).unwrap();
        assert!(Path::new(&r.uscita).is_file());
        let stato = serde_json::json!({
            "libreria": importati.file,
            "cartelle": ["Libro", "Libro/testi", "Stampa", "Da fare"],
            "cartella_di": cartella_di,
            "scelto": manoscritto, "aperto": "conta_parole",
            "scelte": [{"strumento": "conta_parole", "file": "", "scelte": {"tariffa": "12"}}],
            "esiti": [{"file": manoscritto, "strumento": "conta_parole", "nome": "Conta parole", "uscita": r.uscita, "cartella": r.cartella, "rapporto": r.rapporto, "anteprima": r.anteprima}]
        });
        // 5. salva il progetto nella cartella di lavoro e «chiude»: da qui si rilegge solo dal file
        let file = con_estensione_pecia(&base.join("Il mio libro").to_string_lossy());
        scrivi_progetto(&file, &stato).unwrap();
        drop(stato);
        // 6. il giorno dopo la cartella è stata spostata
        let spostata = cartella_nuova("giro-03-dopo").join("Archivio");
        std::fs::rename(&base, &spostata).unwrap();
        let p = leggi_progetto_da(&spostata.join("Il mio libro.pecia")).unwrap();
        let nuovo = |f: &str| f.replacen(&base.to_string_lossy().into_owned(), &spostata.to_string_lossy(), 1);
        assert!(p.mancanti.is_empty());
        assert_eq!(p.stato["libreria"].as_array().unwrap().len(), 3);
        assert_eq!(p.stato["cartelle"], serde_json::json!(["Da fare", "Libro", "Libro/testi", "Stampa"]));
        assert_eq!(p.stato["cartella_di"][nuovo(&manoscritto)], "Libro/testi");
        assert_eq!(p.stato["cartella_di"][nuovo(&pdf)], "Stampa");
        assert_eq!(p.stato["scelto"], serde_json::json!(nuovo(&manoscritto)));
        assert_eq!(p.stato["aperto"], "conta_parole");
        assert_eq!(p.stato["scelte"][0]["scelte"]["tariffa"], "12");
        let e = &p.stato["esiti"][0];
        assert_eq!(e["uscita"], serde_json::json!(nuovo(&r.uscita)));
        assert!(Path::new(e["uscita"].as_str().unwrap()).is_file());
        assert_eq!(e["rapporto"], serde_json::json!(r.rapporto));
        // 7. raccoglie i file e apre la raccolta da un'altra parte
        let consegna = cartella_nuova("giro-03-consegna");
        let rac = raccogli_in(&spostata.join("Il mio libro.pecia"), &p.stato, &consegna).unwrap();
        assert_eq!(rac.file, 3);
        let collega = cartella_nuova("giro-03-collega").join("Dal collega");
        std::fs::rename(&rac.cartella, &collega).unwrap();
        let q = leggi_progetto_da(&collega.join("Il mio libro.pecia")).unwrap();
        assert!(q.mancanti.is_empty());
        let m_rac = collega.join("Libro/testi/manoscritto_esempio.docx").to_string_lossy().into_owned();
        assert_eq!(q.stato["scelto"], serde_json::json!(m_rac));
        assert_eq!(q.stato["cartella_di"][&m_rac], "Libro/testi");
        assert!(collega.join("Stampa/libro_esempio.pdf").is_file());
        assert_eq!(q.stato["cartelle"], p.stato["cartelle"]);
        assert_eq!(q.stato["scelte"], p.stato["scelte"]);
        // 8. sulla raccolta gli strumenti funzionano
        assert!(esegui_prova(&m(), "conta_parole", &m_rac, &scelte_base()).is_ok());
    }

    #[test]
    fn i_recenti_tengono_dieci_progetti_senza_doppi_ne_spariti() {
        let d = cartella_nuova("recenti");
        let f = d.join("recenti.json");
        let progetti: Vec<String> = (0..12)
            .map(|i| {
                let p = d.join(format!("p{i}.pecia"));
                std::fs::write(&p, b"{}").unwrap();
                p.to_string_lossy().into_owned()
            })
            .collect();
        for p in &progetti {
            aggiungi_recente(&f, p);
        }
        aggiungi_recente(&f, &progetti[5]);
        let r = leggi_recenti_da(&f);
        assert_eq!(r.len(), 10);
        assert_eq!(r[0], progetti[5]);
        assert_eq!(r.iter().filter(|p| **p == progetti[5]).count(), 1);
        std::fs::remove_file(&progetti[11]).unwrap();
        assert!(!leggi_recenti_da(&f).contains(&progetti[11]));
    }
}
