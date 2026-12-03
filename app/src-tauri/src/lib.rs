//! Il nucleo di Pecia: i comandi che l’interfaccia può chiedere, divisi per argomento.

pub(crate) use std::collections::HashMap;
pub(crate) use std::path::{Path, PathBuf};
pub(crate) use std::process::{Command, Output, Stdio};
pub(crate) use std::sync::Mutex;
pub(crate) use tauri::{Emitter, Manager};

mod componenti;
mod motore;
mod opzioni;
mod esecuzione;
mod vista;
mod libreria;
mod progetto;
mod menu;
mod impostazioni;
mod comandi_componenti;
#[cfg(test)]
mod prove;

// ogni modulo vede gli altri (e le prove vedono tutto) passando da qui
#[allow(unused_imports)]
mod comuni {
    pub(crate) use crate::{motore::*, opzioni::*, esecuzione::*, vista::*, libreria::*, progetto::*, impostazioni::*, comandi_componenti::*};
}
#[allow(unused_imports)]
pub(crate) use comuni::*;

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
        .invoke_handler(tauri::generate_handler![opzioni::leggi_opzioni, opzioni::opzioni_scheda, esecuzione::esegui_strumento, esecuzione::ferma_strumento, vista::anteprime, vista::tabelle_colore, vista::anteprima_copertina, esecuzione::riapri_copertina, progetto::leggi_sessione, progetto::salva_sessione, libreria::riconosci_file, esecuzione::date_dei_file, esecuzione::info_file, progetto::apri_progetto, progetto::salva_progetto, progetto::leggi_recenti, progetto::cancella_recenti, libreria::elenca_cartella, menu::aggiorna_menu, impostazioni::leggi_impostazioni, impostazioni::salva_impostazioni, impostazioni::cartella_personale, impostazioni::leggi_fissati, impostazioni::salva_fissati, progetto::raccogli_file, comandi_componenti::componenti_stato, comandi_componenti::componente_stato, comandi_componenti::componente_indica, comandi_componenti::componente_scegli, comandi_componenti::componente_browser, comandi_componenti::componente_pagine, comandi_componenti::componente_togli, comandi_componenti::componenti_lavori, comandi_componenti::componente_procura, comandi_componenti::componente_annulla])
        .build(tauri::generate_context!())
        .expect("Pecia non è riuscita ad aprire la finestra")
        .run(|app, evento| {
            // chiudendo Pecia gli scaricamenti si fermano (e riprendono da dove erano la volta dopo)
            if let tauri::RunEvent::Exit = evento {
                // e gli strumenti ancora accesi si fermano, perché non restino a girare da soli
                esecuzione::ferma_tutti();
                if let Ok(attivi) = app.state::<componenti::Lavori>().attivi.lock() {
                    for (l, _) in attivi.values() {
                        l.ferma();
                    }
                }
            }
        });
}
