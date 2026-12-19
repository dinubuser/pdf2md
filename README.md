# pdf2md

Macht aus PDFs Markdown-Dateien. Läuft komplett auf deinem Rechner: keine KI-Dienste, keine Tokens, kein Upload deiner Dateien.

**Version 2: nicht nur PDFs.** Auch Word (`.docx`), PowerPoint (`.pptx`), Excel (`.xlsx`, `.xls`), Bilder (`.png`, `.jpg`, `.tif` und mehr, mit Texterkennung), Webseiten (`.html`), `.csv`, `.json`, `.xml`, EPub und ZIP. PDFs und Bilder laufen über die eigene Engine mit Tesseract, die übrigen Formate über [MarkItDown](https://github.com/microsoft/markitdown) von Microsoft (MIT-Lizenz), ohne dessen Cloud-Dienste. Der KI-Server heisst jetzt `datei_zu_markdown`.

## Installation (macOS)

Die einfache Installation mit Anleitung gibt es auf [buser-digital.ch/pdf-zu-markdown](https://buser-digital.ch/pdf-zu-markdown/). Für Entwickler von Hand:

```bash
brew install uv tesseract      # tesseract nur für eingescannte PDFs
git clone https://github.com/dinubuser/pdf2md.git
cd pdf2md
./install.sh
```

Danach liegt auf dem Schreibtisch die App **PDF zu Markdown**. Doppelklick öffnet das Fenster, Dateien darauf ziehen wandelt sie um. Verschiebst du den Ordner, starte `install.sh` nochmals.

Beim ersten Mal lädt das Tool die Bibliothek und die Sprachdaten aus dem Internet, danach läuft es offline.

## Mit KI-Apps benutzen

```bash
python3 einrichten.py
```

Trägt pdf2md als lokalen MCP-Server in alle gefundenen Apps ein. Danach die Apps neu starten und zum Beispiel schreiben: «Wandle /Users/ich/Downloads/bericht.pdf in Markdown um.»

| App | Läuft |
|---|---|
| Claude Code | ja |
| Claude Desktop-App | ja |
| ChatGPT Desktop-App, Codex CLI | ja |
| Google Antigravity (Gemini), Gemini CLI | ja |
| ChatGPT, Claude und Gemini im Browser oder auf dem Handy | nein, sie können keine Programme auf deinem Rechner starten |

Du gibst den **Pfad** zur Datei an. Ein in den Chat hochgeladenes PDF erreicht das Tool nicht.

Das Umwandeln selbst kostet keine Tokens. Nur deine Nachricht und die kurze Antwort mit den Dateipfaden zählen. Lässt du die KI danach die `.md`-Datei lesen, kostet das Tokens wie jeder andere Text.

Ohne Skript: Server von Hand eintragen mit dem Befehl `uv run --quiet /pfad/zu/pdf2md/mcp_server.py`.

Entfernen: Den Eintrag `pdf2md` in den MCP-Einstellungen der jeweiligen App löschen.

## Mit Fenster (Mac und Windows)

Links wählst du die PDFs, rechts den Ablageort (Standard: neben dem PDF). Mehrere PDFs ergeben auf Wunsch eine einzige `.md` (Haken «zusammenführen»), sonst je PDF eine. Beide Seiten zeigen einen Ordnerbaum, dazu gibt es Knöpfe für den normalen Dateidialog. Alles läuft auf deinem Rechner, es wird keine KI benutzt und es werden keine Tokens verbraucht.

- **Mac:** `uv run pdf2md_gui.py`
- **Windows:** Die Datei `pdf2md.exe` von der Seite «Releases» laden und doppelklicken. Windows warnt beim ersten Start, weil das Programm nicht signiert ist: «Weitere Informationen» und dann «Trotzdem ausführen». Windows 10 braucht die Microsoft-Komponente WebView2, Windows 11 hat sie schon.

**In die Zwischenablage:** Nach der Umwandlung kopiert «Markdown kopieren» den Text auf Mac und Windows in die Zwischenablage (mehrere PDFs: je ein Abschnitt). Mit dem Haken «Danach in die Zwischenablage kopieren» geschieht das automatisch. Die Dateien werden weiterhin gespeichert.

**Mit der eigenen KI verbinden:** Oben rechts im Fenster steht «Mit meiner KI verbinden…». Das Fenster zeigt die gefundenen KI-Apps (Claude Code, Claude-App, ChatGPT-Desktop und Codex, Antigravity, Gemini CLI). Ein Klick auf «Verbinden» trägt das Programm dort ein, danach wandelt die KI PDFs selbst um. Es wird nur der Eintrag `pdf2md` ergänzt, vorher entsteht eine Sicherung der Einstellungsdatei (`.vor-pdf2md`). Die App muss dafür an ihrem endgültigen Ort liegen (Mac: Ordner «Programme»). Wird sie verschoben, im Fenster «Neu verbinden» klicken. Intern startet die KI-App das Programm mit `--mcp`.

Für gescannte PDFs muss zusätzlich Tesseract installiert sein. Ohne Tesseract wandelt das Programm PDFs mit echtem Text um und meldet bei Scans, dass kein Text erkannt wurde.

## Im Terminal (auch Linux und Windows)

```bash
uv run pdf2md.py rechnung.pdf
uv run pdf2md.py ~/Documents/Berichte      # ganzer Ordner mit Unterordnern
uv run pdf2md.py --force datei.pdf         # vorhandene .md überschreiben
uv run pdf2md.py --ziel ~/Notizen datei.pdf  # .md in diesen Ordner legen
uv run pdf2md.py --zusammen buch a.pdf b.pdf   # alle PDFs in eine einzige buch.md
```

Ohne `--force` wird nichts überschrieben, stattdessen entsteht `datei 2.md`.

## Ton (optional)

Aufnahmen (`.mp3`, `.wav`, `.m4a`, `.aac`, `.flac`, `.ogg`, `.opus`, `.aiff`) werden lokal in Text umgewandelt, mit [whisper.cpp](https://github.com/ggml-org/whisper.cpp). Nichts verlässt deinen Rechner. Dafür brauchst du einmalig:

```bash
brew install whisper-cpp ffmpeg
mkdir -p ~/.local/share/pdf2md/whisper
curl -L -o ~/.local/share/pdf2md/whisper/ggml-small.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin
```

`small` ist rund 470 MB gross und für Deutsch ordentlich. Genauer, aber langsamer sind `medium` und `large-v3-turbo` (bis 1,6 GB): Datei mit dem Namen `ggml-medium.bin` bzw. `ggml-large-v3-turbo.bin` in denselben Ordner legen, das grösste Modell wird genommen. Die Sprache wird erkannt. Fehlt etwas, sagt das Programm, was.

## Grenzen

- Mehrspaltige Layouts, komplexe Tabellen und Formulare können durcheinandergeraten.
- Bilder und Diagramme werden nicht beschrieben, nur Text darin wird erkannt.
- Texterkennung bei Scans ist nicht fehlerfrei. Wichtige Zahlen am Original prüfen.

## Lizenz

[AGPL-3.0](LICENSE). Das Tool nutzt [PyMuPDF4LLM](https://github.com/pymupdf/pymupdf4llm) und PyMuPDF, die unter AGPL-3.0 oder einer kommerziellen Lizenz stehen.
