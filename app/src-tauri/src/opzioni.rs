//! Le opzioni di ogni strumento per il pannello, e la scheda del libro.

use crate::*;

/// Chiede a uno strumento la descrizione delle sue opzioni.
/// Errori in italiano semplice, mai tracce tecniche.
#[tauri::command]
pub(crate) async fn leggi_opzioni(app: tauri::AppHandle, strumento: String, file: Option<String>) -> Result<serde_json::Value, String> {
    opzioni_col_file(&Motore::dell_app(&app), &strumento, file.as_deref().unwrap_or(""))
}

/// Le opzioni degli strumenti che si avviano con i file come argomenti (senza `--spec` né `--scelte`).
pub(crate) fn con_argomenti(strumento: &str) -> Option<serde_json::Value> {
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
pub(crate) fn opzioni_di(motore: &Motore, nome: &str) -> Result<serde_json::Value, String> {
    opzioni_col_file(motore, nome, "")
}

pub(crate) fn opzioni_col_file(motore: &Motore, nome: &str, file: &str) -> Result<serde_json::Value, String> {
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
pub(crate) const CAMPI_SCHEDA: &[&str] = &[
    "titolo", "sottotitolo", "autore", "curatori", "editore", "collana", "numero", "isbn", "isbn_ebook", "prezzo", "lingua",
    "stampa", "legatura", "aletta", "formato", "formato_altro", "pagine", "carta", "spessore",
];

/// La scheda ripulita: solo i campi noti, ogni valore convertito in testo e senza spazi ai lati; i vuoti non si tengono.
pub(crate) fn pulisci_scheda(v: &serde_json::Value) -> serde_json::Value {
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
pub(crate) fn righe_di(spec: &serde_json::Value) -> Vec<serde_json::Value> {
    match spec["schede"].as_array() {
        Some(sc) => sc.iter().flat_map(|x| x["righe"].as_array().cloned().unwrap_or_default()).collect(),
        None => spec["righe"].as_array().cloned().unwrap_or_default(),
    }
}

/// Le righe di uno strumento con queste chiavi, senza valore proposto e con «—» come prima voce dei menu:
/// una scheda nuova è vuota, non piena dei valori di partenza degli strumenti.
pub(crate) fn righe_per_la_scheda(spec: &serde_json::Value, chiavi: &[&str]) -> Vec<serde_json::Value> {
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

pub(crate) fn scheda_di(motore: &Motore) -> Result<serde_json::Value, String> {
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
pub(crate) async fn opzioni_scheda(app: tauri::AppHandle) -> Result<serde_json::Value, String> {
    scheda_di(&Motore::dell_app(&app))
}

/// Nell'app i file arrivano dalla libreria, non dal Finder: la copertina si sceglie dalla libreria
/// (anche aperta, con quarta e dorso) oppure non c'è. Lo script resta quello di sempre.
pub(crate) fn adatta_copertina_ebook(spec: &mut serde_json::Value) {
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
pub(crate) fn caratteri_installati(motore: &Motore) -> serde_json::Value {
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
pub(crate) fn adatta_copertina(spec: &mut serde_json::Value, caratteri: serde_json::Value) {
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
                    r["etichetta"] = json!("Nessuna immagine: restano cornici vuote. Si scelgono qui sotto, dalla libreria o dal Mac.");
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
pub(crate) fn prepara_immagini_copertina(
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
            return Err("Un\u{2019}immagine della copertina non si trova più: è stata spostata o cancellata? Rimettila dov\u{2019}era o scegline un\u{2019}altra in «Immagini».".into());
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
