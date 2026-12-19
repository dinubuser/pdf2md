# PDF zu Markdown auf dem Mac: Anleitung in 5 Minuten

Das Tool wandelt PDF, Word, Excel, PowerPoint und Bilder in saubere Markdown-Dateien um. Alles läuft auf deinem Mac. Keine KI, keine Tokens, kein Upload.

## Installieren: ein Befehl

1. Öffne das Programm **Terminal** (Cmd + Leertaste, «Terminal» tippen, Enter).
2. Kopiere diese Zeile hinein und drücke Enter:

```bash
curl -fsSL https://raw.githubusercontent.com/dinubuser/pdf2md/main/Mac-Installer.command | bash
```

3. Warte einige Minuten. Falls dein Mac nach dem Passwort fragt, gib es ein. Das ist die normale Anmeldung deines Macs, sie wird nur für die Installation von Homebrew gebraucht.
4. Fertig. Auf dem Schreibtisch liegt die App **PDF zu Markdown**.

Der Installer richtet alles ein, was fehlt (Homebrew, uv, Tesseract) und lädt das Tool nach `~/pdf2md`. Beim ersten Start lädt das Tool einmalig seine Bibliotheken. Danach läuft es offline.

## Benutzen

- **Doppelklick auf die App:** Das Fenster öffnet sich. Links wählst du Dateien oder ganze Ordner, rechts den Ablageort (neben der Originaldatei oder in einem Ordner deiner Wahl). Mit dem Haken «in eine einzige Datei zusammenführen» landet alles in einer Datei. Dann «Umwandeln».
- **Dateien auf die App ziehen:** PDF, Word, Excel, PowerPoint oder Bilder auf das App-Symbol ziehen. Die `.md`-Datei erscheint neben dem Original.

## Ohne App, im Terminal

### Mit Fenster

```bash
cd ~/pdf2md && uv run pdf2md_gui.py
```

1. Links wählst du die Dateien oder ganze Ordner.
2. Rechts bestimmst du, wo die Markdown-Dateien landen: neben der Originaldatei oder in einem Ordner deiner Wahl.
3. Mit dem Haken «in eine einzige Datei zusammenführen» bekommst du alles in einer Datei.
4. Auf «Umwandeln» klicken. Fertig.

### Ohne Fenster

```bash
cd ~/pdf2md
uv run pdf2md.py ~/Documents/Bericht.pdf        # eine Datei
uv run pdf2md.py ~/Documents/Berichte           # ganzer Ordner
```

Die `.md`-Datei liegt danach neben dem Original.

## Aufnahmen (optional)

Für mp3, m4a oder wav brauchst du zusätzlich einmalig `brew install whisper-cpp ffmpeg` und ein Sprachmodell. Die Schritte stehen in der README auf GitHub unter «Ton».

## Aktualisieren

```bash
cd ~/pdf2md && git pull
```

## Wenn etwas hakt

- Der Installer bricht ab: Zeile nochmals ausführen. Er macht dort weiter, wo er aufgehört hat.
- Gescannte PDFs bleiben leer: `brew install tesseract` fehlt.
- Das Fenster öffnet nicht: im Terminal `cd ~/pdf2md && uv run pdf2md_gui.py` ausführen, die Fehlermeldung kopieren und an Dinu schicken.
