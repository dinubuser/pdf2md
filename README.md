# pdf2md

Macht aus PDFs Markdown-Dateien. Läuft komplett auf deinem Rechner: keine KI-Dienste, keine Tokens, kein Upload deiner Dateien.

## Installation (macOS)

```bash
brew install uv tesseract      # tesseract nur für eingescannte PDFs
git clone https://github.com/dinubuser/pdf2md.git
cd pdf2md
./install.sh
```

Danach liegt auf dem Schreibtisch die App **PDF zu Markdown**. PDFs darauf ziehen, die `.md`-Datei erscheint direkt neben dem PDF. Verschiebst du den Ordner, lösche die App und starte `install.sh` nochmals.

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

## Im Terminal (auch Linux und Windows)

```bash
uv run pdf2md.py rechnung.pdf
uv run pdf2md.py ~/Documents/Berichte      # ganzer Ordner mit Unterordnern
uv run pdf2md.py --force datei.pdf         # vorhandene .md überschreiben
```

Ohne `--force` wird nichts überschrieben, stattdessen entsteht `datei 2.md`.

## Grenzen

- Mehrspaltige Layouts, komplexe Tabellen und Formulare können durcheinandergeraten.
- Bilder und Diagramme werden nicht beschrieben.
- Texterkennung bei Scans ist nicht fehlerfrei. Wichtige Zahlen am Original prüfen.

## Lizenz

[AGPL-3.0](LICENSE). Das Tool nutzt [PyMuPDF4LLM](https://github.com/pymupdf/pymupdf4llm) und PyMuPDF, die unter AGPL-3.0 oder einer kommerziellen Lizenz stehen.
