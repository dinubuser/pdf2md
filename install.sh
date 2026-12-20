#!/bin/bash
# Legt auf dem Schreibtisch die App "PDF zu Markdown" an (nur macOS).
set -euo pipefail
cd "$(dirname "$0")"
REPO="$PWD"
UV="$(command -v uv)" || { echo "Bitte zuerst uv installieren: brew install uv"; exit 1; }

BIN=""
if TESS="$(command -v tesseract)"; then
  BIN="$(dirname "$TESS"):"
  DATA="$HOME/.local/share/pdf2md/tessdata"
  mkdir -p "$DATA"
  for l in deu eng osd; do
    [ -s "$DATA/$l.traineddata" ] || curl -fsSL -o "$DATA/$l.traineddata" \
      "https://github.com/tesseract-ocr/tessdata_fast/raw/main/$l.traineddata"
  done
else
  echo "Hinweis: Für eingescannte PDFs: brew install tesseract, dann install.sh nochmals starten."
fi

APP="$HOME/Desktop/PDF zu Markdown.app"
[ -e "$APP" ] && mv "$APP" "$HOME/.Trash/PDF zu Markdown (alt $(date +%H%M%S)).app"
SRC="$(mktemp -d)/droplet.applescript"
cat > "$SRC" <<APPLESCRIPT
on run
	do shell script "PATH=" & quoted form of "${BIN}/usr/bin:/bin" & " " & quoted form of "$UV" & " run --quiet " & quoted form of "$REPO/pdf2md_gui.py" & " >/dev/null 2>&1 &"
end run

on open dateien
	set cmd to "PATH=" & quoted form of "${BIN}/usr/bin:/bin" & " " & quoted form of "$UV" & " run --quiet " & quoted form of "$REPO/pdf2md.py"
	repeat with d in dateien
		set cmd to cmd & " " & quoted form of POSIX path of d
	end repeat
	try
		do shell script cmd & " 2>&1"
		display notification "Markdown liegt neben der Datei." with title "PDF zu Markdown"
	on error meldung
		display dialog meldung with title "PDF zu Markdown" buttons {"OK"} default button 1
	end try
end open
APPLESCRIPT
osacompile -o "$APP" "$SRC"
"$UV" run --quiet pdf2md_gui.py --help >/dev/null 2>&1 || true
"$UV" run --quiet pdf2md.py --help >/dev/null   # lädt die Bibliothek einmalig herunter
echo "Fertig: $APP"
