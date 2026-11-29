#!/bin/zsh
# Tutte le prove automatiche di Pecia, una dopo l'altra. Si ferma alla prima che fallisce.
# Uso:  prove/prova_tutto.sh
cd "$(dirname "$0")/.." || exit 1
export PATH="$HOME/.cargo/bin:$PATH"
echo "== 1/4 Strumenti di testo sugli esempi"
prove/prova_testo.sh || exit 1
echo "== 2/4 Il ponte (nucleo in Rust)"
(cd app/src-tauri && cargo test --lib > /tmp/pecia-cargo.log 2>&1); r=$?
grep -E "^test |test result" /tmp/pecia-cargo.log
[ $r = 0 ] || { echo "Il ponte non passa le prove."; exit 1; }
echo "== 3/4 Interfaccia (controllo del codice)"
(cd app && npm run --silent check > /tmp/pecia-check.log 2>&1); r=$?
tail -1 /tmp/pecia-check.log
[ $r = 0 ] || { echo "L'interfaccia ha errori."; exit 1; }
echo "== 4/4 Il pacchetto Pecia.app su un «Mac nuovo»"
if [ -d app/src-tauri/target/debug/bundle/macos/Pecia.app ]; then prove/prova_pacchetto.sh || exit 1
else echo "  (saltata: Pecia.app non è stata costruita)"; fi
echo "Tutte le prove sono passate."
