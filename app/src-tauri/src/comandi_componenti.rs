//! I comandi dei componenti facoltativi (la logica è in componenti.rs).

use crate::*;

pub(crate) fn luoghi(app: &tauri::AppHandle) -> componenti::Luoghi {
    componenti::Luoghi::di(&cartella_base(app))
}

/// Cerca i componenti sul Mac: locale e senza rete.
#[tauri::command]
pub(crate) async fn componenti_stato(app: tauri::AppHandle) -> Vec<componenti::Stato> {
    componenti::tutti(&luoghi(&app))
}

#[tauri::command]
pub(crate) async fn componente_stato(app: tauri::AppHandle, id: String) -> Result<componenti::Stato, String> {
    componenti::stato(&luoghi(&app), &id)
}

/// «Trova…»: una copia indicata a mano.
#[tauri::command]
pub(crate) async fn componente_indica(app: tauri::AppHandle, id: String, percorso: String) -> Result<componenti::Stato, String> {
    componenti::indica(&luoghi(&app), &id, &percorso)
}

/// Quale copia usare quando ce n'è più d'una (vuoto = la più recente).
#[tauri::command]
pub(crate) async fn componente_scegli(app: tauri::AppHandle, id: String, percorso: String) -> Result<componenti::Stato, String> {
    componenti::scegli(&luoghi(&app), &id, &percorso)
}

#[tauri::command]
pub(crate) async fn componente_browser(app: tauri::AppHandle, id: String, si: bool) -> Result<componenti::Stato, String> {
    componenti::browser(&luoghi(&app), &id, si)
}

#[tauri::command]
pub(crate) async fn componente_pagine(app: tauri::AppHandle, id: String) -> Vec<String> {
    componenti::pagine(&luoghi(&app), &id)
}

/// «Togli»: solo le copie di Pecia, nel Cestino.
#[tauri::command]
pub(crate) async fn componente_togli(app: tauri::AppHandle, id: String) -> Result<componenti::Stato, String> {
    if app.state::<componenti::Lavori>().attivi.lock().map(|a| a.contains_key(&id)).unwrap_or(false) {
        return Err("Aspetta che finisca lo scaricamento, o annullalo.".into());
    }
    componenti::togli(&luoghi(&app), &id)
}

/// I lavori in corso (per ritrovare la barra riaprendo le Impostazioni).
#[tauri::command]
pub(crate) fn componenti_lavori(app: tauri::AppHandle) -> Vec<componenti::Avanzamento> {
    app.state::<componenti::Lavori>().attivi.lock().map(|a| a.values().map(|(_, av)| av.clone()).collect()).unwrap_or_default()
}

/// «Scarica e installa» (dalla rete) o «Installa» (dal file trovato nei Download): parte in disparte e
/// racconta l'avanzamento con l'evento «componente».
#[tauri::command]
pub(crate) fn componente_procura(app: tauri::AppHandle, id: String, dai_download: bool) -> Result<(), String> {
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
pub(crate) fn componente_annulla(app: tauri::AppHandle, id: String) {
    if let Ok(attivi) = app.state::<componenti::Lavori>().attivi.lock() {
        if let Some((l, _)) = attivi.get(&id) {
            l.annulla();
        }
    }
}
