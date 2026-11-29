# app

L'app Pecia: Tauri 2 (nucleo in Rust, `src-tauri/`) con l'interfaccia in Svelte e TypeScript (`src/`).

- `src/routes/+page.svelte` — la finestra: libreria (sinistra), anteprima (centro), strumenti (destra)
- `src/lib/testi.ts` — tutti i testi dell'interfaccia, in italiano e inglese
- `src/app.css` — palette e tipografia di base
- `src-tauri/src/lib.rs` — il nucleo in Rust (per ora apre solo la finestra)
- `python/` — il Python incluso nell'app: `prepara.sh` lo crea in `python/incluso/` (escluso da git) con le librerie fissate in `librerie.txt`
- `src-tauri/icons/` — icone dell'app, generate dal logo (`npx tauri icon ../risorse/logo/pecia-logo-antracite.png`)

Per provarla (serve Rust e Node, vedi STATO.md; `uv` serve solo a `prepara.sh`):

```
cd app
python/prepara.sh       # una volta sola, o quando cambia librerie.txt (scarica Python, ~25 MB)
npm install
npm run tauri dev        # apre l'app e si aggiorna a ogni modifica
npm run tauri build -- --debug --bundles app   # crea Pecia.app in src-tauri/target/debug/bundle/macos
```
