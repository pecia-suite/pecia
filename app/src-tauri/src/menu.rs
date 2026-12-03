//! Il menu del Mac.

use crate::*;

#[tauri::command]
pub(crate) fn aggiorna_menu(
    app: tauri::AppHandle,
    voci: HashMap<String, String>,
    recenti: Vec<String>,
    scorciatoie: HashMap<String, String>,
    strumenti: Vec<(String, String)>,
) -> Result<(), String> {
    costruisci_menu(&app, &voci, &recenti, &scorciatoie, &strumenti).map_err(|_| "Il menu non si può preparare.".to_string())
}

pub(crate) fn costruisci_menu(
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
