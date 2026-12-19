#!/bin/bash
# PDF zu Markdown: Installer für den Mac. Doppelklick (beim ersten Mal: Rechtsklick, Öffnen).
# Installiert bei Bedarf Homebrew, uv und Tesseract, lädt das Tool nach ~/pdf2md
# und legt die App «PDF zu Markdown» auf den Schreibtisch.
set -e
echo "PDF zu Markdown wird eingerichtet. Das dauert beim ersten Mal einige Minuten."
if ! command -v brew >/dev/null; then
  for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$($b shellenv)"; done
fi
if ! command -v brew >/dev/null; then
  echo "Homebrew fehlt und wird installiert. Dein Mac fragt nach dem Passwort."
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$($b shellenv)"; done
fi
brew install uv tesseract git
if [ -d "$HOME/pdf2md/.git" ]; then git -C "$HOME/pdf2md" pull --ff-only; else git clone https://github.com/dinubuser/pdf2md.git "$HOME/pdf2md"; fi
bash "$HOME/pdf2md/install.sh"
open -R "$HOME/Desktop/PDF zu Markdown.app"
echo "Fertig. Die App liegt auf dem Schreibtisch. Dieses Fenster kannst du schliessen."
