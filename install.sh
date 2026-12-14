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
[ -e "$APP" ] && { echo "$APP gibt es schon. Bitte zuerst löschen."; exit 1; }
SRC="$(mktemp -d)/droplet.applescript"
cat > "$SRC" <<APPLESCRIPT
on run
	set auswahl to choose file of type {"com.adobe.pdf"} with multiple selections allowed
	open auswahl
end run

on open dateien
	set cmd to "PATH=" & quoted form of "${BIN}/usr/bin:/bin" & " " & quoted form of "$UV" & " run --quiet " & quoted form of "$REPO/pdf2md.py"
	repeat with d in dateien
		set cmd to cmd & " " & quoted form of POSIX path of d
	end repeat
	try
		do shell script cmd & " 2>&1"
		display notification "Markdown liegt neben dem PDF." with title "PDF zu Markdown"
	on error meldung
		display dialog meldung with title "PDF zu Markdown" buttons {"OK"} default button 1
	end try
end open
APPLESCRIPT
osacompile -o "$APP" "$SRC"
"$UV" run --quiet pdf2md.py --help >/dev/null   # lädt die Bibliothek einmalig herunter
echo "Fertig: $APP"
