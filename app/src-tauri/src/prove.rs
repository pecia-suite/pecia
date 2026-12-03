//! Le prove del nucleo, sui file di /esempi.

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
    let r = esegui_in(&m(), "pulisci", &file, &scelte_base(), &documenti, None, Some(&uscite), &|_| {}, &Fermabile::default()).unwrap();
    assert!(r.uscita.starts_with(uscite.join("manoscritto_esempio \u{2013} Pulisci").to_str().unwrap()), "{}", r.uscita);
    assert!(Path::new(&r.uscita).is_file());
    // accanto al manoscritto non nasce niente: c'è solo lui
    let accanto: Vec<_> = std::fs::read_dir(&fonti).unwrap().flatten().collect();
    assert_eq!(accanto.len(), 1);
    // anche gli script che scelgono da soli dove scrivere: Conta parole e Prepara immagini
    let r = esegui_in(&m(), "conta_parole", &file, &HashMap::new(), &documenti, None, Some(&uscite), &|_| {}, &Fermabile::default()).unwrap();
    assert_eq!(Path::new(&r.uscita), uscite.join("manoscritto_esempio_preventivo.txt"));
    let img = fonti.join("fronte.png");
    let crea = format!("from PIL import Image; Image.new('RGB', (600, 900), (200, 80, 40)).save(r'{}')", img.display());
    assert!(Command::new(&m().python).args(["-c", &crea]).status().map(|s| s.success()).unwrap_or(false));
    let r = esegui_in(&m(), "prepara_immagini", img.to_str().unwrap(), &scelte(&[("uscita", "web")]), &documenti, None, Some(&uscite), &|_| {}, &Fermabile::default()).unwrap();
    assert!(r.uscita.starts_with(uscite.join("fronte \u{2013} web").to_str().unwrap()), "{}", r.uscita);
    let accanto: Vec<_> = std::fs::read_dir(&fonti).unwrap().flatten().collect();
    assert_eq!(accanto.len(), 2, "accanto ai file non nasce niente");
    // senza file (Gabarit): anche lui nella cartella del progetto, non in Documenti
    let sc = scelte(&[("stampa", "kdp"), ("legatura", "brossura"), ("formato", "6x9"), ("pagine", "240")]);
    let r = esegui_in(&m(), "gabarit", "", &sc, &documenti, None, Some(&uscite), &|_| {}, &Fermabile::default()).unwrap();
    assert!(r.uscita.starts_with(uscite.to_str().unwrap()), "{}", r.uscita);
    assert!(!documenti.exists());
    // le date dei file: quelli che ci sono, in millisecondi; gli altri no
    let date = date_dei_file(vec![file.clone(), "/non/esiste.docx".into()]);
    assert_eq!(date.len(), 1);
    assert!(date[&file] > 1.6e12);
    // peso e data di un file, per il centro senza anteprima
    let (byte, quando) = info_file(file.clone()).unwrap();
    assert!(byte > 1000.0 && quando > 1.6e12);
    assert!(info_file("/non/esiste.docx".into()).is_none());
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
    // un PDF rovinato: niente nomi di librerie, si dice cosa fare
    let pdf = dir.join("rotto.pdf");
    std::fs::write(&pdf, b"%PDF-1.4\nrotto\n").unwrap();
    for s in ["controlla_pdf", "ebook", "mockup"] {
        let e = esegui_prova(&m(), s, &pdf.to_string_lossy(), &HashMap::new()).unwrap_err();
        assert!(e.contains("danneggiato") && !e.contains("pypdf") && !e.contains("Root"), "{s}: {e}");
    }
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
    let u = avvia_e_ascolta(&mut script_che_avanza(), &|p| arrivati.lock().unwrap().push((p, std::time::Instant::now())), &Fermabile::default()).unwrap();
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

// ---- «Ferma» per un solo lavoro

#[cfg(unix)]
#[test]
fn ferma_interrompe_lo_script_e_i_processi_che_ha_avviato() {
    let d = cartella_nuova("ferma");
    let pid_figlio = d.join("figlio.pid");
    let f = d.join("lento.py");
    std::fs::write(
        &f,
        format!(
            "import subprocess, sys, time\np = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n\
             open({:?}, 'w').write(str(p.pid))\ntime.sleep(60)\nprint('mai')\n",
            pid_figlio.to_string_lossy()
        ),
    )
    .unwrap();
    let mut c = Command::new(&m().python);
    c.args(["-B", "-E", "-s", "-X", "utf8"]).arg(&f).current_dir(&d);
    let ferma = std::sync::Arc::new(Fermabile::default());
    let f2 = ferma.clone();
    let pid2 = pid_figlio.clone();
    std::thread::spawn(move || {
        // aspetta che lo script abbia avviato il suo processo, poi «Ferma»
        for _ in 0..100 {
            if std::fs::read_to_string(&pid2).is_ok_and(|t| !t.is_empty()) {
                break;
            }
            std::thread::sleep(std::time::Duration::from_millis(50));
        }
        f2.ferma();
    });
    let inizio = std::time::Instant::now();
    let u = avvia_e_ascolta(&mut c, &|_| {}, &ferma).unwrap();
    assert!(inizio.elapsed() < std::time::Duration::from_secs(10), "lo script si ferma subito");
    assert!(!u.status.success());
    assert!(ferma.fermato());
    // anche il processo avviato dallo script non c'è più (al più dopo la spinta finale)
    let pid: i32 = std::fs::read_to_string(&pid_figlio).unwrap().trim().parse().unwrap();
    let mut vivo = true;
    for _ in 0..40 {
        // SAFETY: il segnale 0 controlla solo se il processo esiste
        vivo = unsafe { libc::kill(pid, 0) } == 0;
        if !vivo {
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(100));
    }
    assert!(!vivo, "il processo figlio è ancora acceso");
}

#[test]
fn ferma_prima_che_parta_non_lascia_niente_accanto_al_file() {
    let file = copia_di_lavoro("manoscritto_esempio.docx");
    let fonti = Path::new(&file).parent().unwrap().to_path_buf();
    std::fs::write(fonti.join("appunti.txt"), "dell'utente").unwrap();
    let fermato = Fermabile::default();
    fermato.ferma();
    // Pulisci (lo script sceglie dove scrivere) e Mockup (cartella con la copia del file): nessuno dei due lascia tracce
    let e = esegui_in(&m(), "pulisci", &file, &scelte_base(), &fonti.join("doc"), None, None, &|_| {}, &fermato).unwrap_err();
    assert_eq!(e, FERMATO);
    let pdf = fonti.join("libro.pdf");
    std::fs::copy(Path::new(env!("CARGO_MANIFEST_DIR")).join("../../esempi/libro_esempio.pdf"), &pdf).unwrap();
    let e = esegui_in(&m(), "mockup", pdf.to_str().unwrap(), &HashMap::new(), &fonti.join("doc"), None, None, &|_| {}, &fermato).unwrap_err();
    assert_eq!(e, FERMATO);
    let mut nomi: Vec<_> = std::fs::read_dir(&fonti).unwrap().flatten().map(|v| v.file_name().to_string_lossy().into_owned()).collect();
    nomi.sort();
    assert_eq!(nomi, ["appunti.txt", "libro.pdf", "manoscritto_esempio.docx"]);
    // con un progetto: la cartella delle uscite nata con il lavoro se ne va, se è rimasta vuota
    let uscite = fonti.join("Libro \u{2013} Uscite");
    let e = esegui_in(&m(), "mockup", pdf.to_str().unwrap(), &HashMap::new(), &fonti.join("doc"), None, Some(&uscite), &|_| {}, &fermato).unwrap_err();
    assert_eq!(e, FERMATO);
    assert!(!uscite.exists());
}

#[test]
fn ferma_rimette_il_risultato_di_prima() {
    let file = copia_di_lavoro("manoscritto_esempio.docx");
    let fonti = Path::new(&file).parent().unwrap().to_path_buf();
    let r = esegui_in(&m(), "pulisci", &file, &scelte_base(), &fonti.join("doc"), None, None, &|_| {}, &Fermabile::default()).unwrap();
    let cartella = PathBuf::from(&r.cartella);
    let leggi = |c: &Path| {
        let mut v: Vec<(String, Vec<u8>)> = std::fs::read_dir(c)
            .unwrap()
            .flatten()
            .filter(|e| e.path().is_file())
            .map(|e| (e.file_name().to_string_lossy().into_owned(), std::fs::read(e.path()).unwrap()))
            .collect();
        v.sort();
        v
    };
    let prima = leggi(&cartella);
    // si rifà: il risultato di prima va in «Versioni precedenti», il lavoro nuovo scrive a metà, poi «Ferma»
    let copia = conserva_precedente(Path::new(&file), &fonti, &cartella, Path::new(&r.uscita)).unwrap();
    std::fs::write(cartella.join(Path::new(&r.uscita).file_name().unwrap()), "a metà").unwrap();
    std::fs::write(cartella.join("nuovo_a_metà.txt"), "x").unwrap();
    rimetti_versione(&copia, &cartella);
    assert_eq!(leggi(&cartella), prima);
    assert!(!cartella.join(VERSIONI).exists(), "la copia non serve più");
}

#[test]
fn una_cartella_dei_risultati_sconosciuta_si_conserva_prima_di_rifare() {
    let file = copia_di_lavoro("manoscritto_esempio.docx");
    let fonti = Path::new(&file).parent().unwrap().to_path_buf();
    assert_eq!(cartella_attesa("pulisci", Path::new(&file), &fonti), None, "non c'è ancora");
    let r = esegui_in(&m(), "pulisci", &file, &scelte_base(), &fonti.join("doc"), None, None, &|_| {}, &Fermabile::default()).unwrap();
    let c = cartella_attesa("pulisci", Path::new(&file), &fonti).unwrap();
    assert_eq!(c, PathBuf::from(&r.cartella));
    assert_eq!(cartella_attesa("mockup", Path::new(&file), &fonti), None);
}
