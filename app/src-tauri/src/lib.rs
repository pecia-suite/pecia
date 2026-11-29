// Pecia – nucleo in Rust.
// Per ora apre solo la finestra; i comandi per avviare gli strumenti arrivano con il ponte (tappa 0.1, passo 2).

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .run(tauri::generate_context!())
        .expect("Pecia non è riuscita ad aprire la finestra");
}
