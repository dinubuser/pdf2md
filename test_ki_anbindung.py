# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = []
# ///
"""Start: uv run test_ki_anbindung.py  (arbeitet nur in einem Wegwerf-Home-Ordner, fasst echte KI-Apps nicht an)"""
import json, os, stat, sys, tempfile
from pathlib import Path

import ki_anbindung as k


def zustand(id_):
    return next(z["zustand"] for z in k.status() if z["id"] == id_)


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    k.home = lambda: tmp
    os.environ["APPDATA"] = str(tmp / "AppData")
    os.environ["PATH"] = str(tmp / "bin") + os.pathsep + "/bin" + os.pathsep + "/usr/bin"  # Attrappen zuerst
    sys.frozen = True
    sys.executable = str(tmp / "Programme/PDF zu Markdown")

    # Befehl als fertige App
    assert k.befehl() == [sys.executable, "--mcp"], k.befehl()

    # Ort der App
    assert k.ortsproblem() is None
    sys.executable = "/private/var/folders/x/AppTranslocation/y/d/PDF zu Markdown.app/Contents/MacOS/p"
    assert "Programme" in k.ortsproblem()
    sys.executable = str(tmp / "Programme/PDF zu Markdown")

    # JSON-Ziel: bestehende Einträge bleiben, Sicherung entsteht
    app = k._claude_app()
    assert zustand("claude-app") == "fehlt"
    app.parent.mkdir(parents=True)
    app.write_text(json.dumps({"mcpServers": {"anderer": {"command": "x"}}, "theme": "dunkel"}), encoding="utf-8")
    assert zustand("claude-app") == "offen"
    k.verbinde("claude-app")
    daten = json.loads(app.read_text(encoding="utf-8"))
    assert daten["mcpServers"]["pdf2md"] == {"command": sys.executable, "args": ["--mcp"]}, daten
    assert daten["mcpServers"]["anderer"] == {"command": "x"} and daten["theme"] == "dunkel"
    assert (app.parent / (app.name + ".vor-pdf2md")).exists()
    assert zustand("claude-app") == "verbunden"
    k.verbinde("claude-app")  # zweimal ist unschädlich
    assert zustand("claude-app") == "verbunden"

    # App verschoben: Eintrag zeigt auf den alten Ort
    sys.executable = str(tmp / "Neuer Ort/PDF zu Markdown")
    assert zustand("claude-app") == "veraltet"
    k.verbinde("claude-app")
    assert zustand("claude-app") == "verbunden"

    k.trenne("claude-app")
    daten = json.loads(app.read_text(encoding="utf-8"))
    assert "pdf2md" not in daten["mcpServers"] and "anderer" in daten["mcpServers"]
    assert zustand("claude-app") == "offen"
    k.trenne("claude-app")  # nichts mehr da: kein Fehler

    # JSON-Ziel, das erst entsteht
    assert zustand("antigravity") == "fehlt"
    (tmp / ".gemini/config").mkdir(parents=True)
    assert zustand("antigravity") == "offen"
    k.verbinde("antigravity")
    assert zustand("antigravity") == "verbunden"
    assert not (tmp / ".gemini/config/mcp_config.json.vor-pdf2md").exists()  # nichts zu sichern

    # Programm mit Befehlszeile (Attrappe), nur auf Mac und Linux
    if sys.platform != "win32":
        bin_ = tmp / "bin"
        bin_.mkdir()
        speicher = tmp / "claude-eintrag"
        skript = f"""#!/bin/sh
# mcp get|add|remove ...
case "$2" in
  get) [ -f "{speicher}" ] && cat "{speicher}" && exit 0; exit 1;;
  add) shift 2; while [ "$1" != "--" ]; do shift; done; shift; echo "Command: $*" > "{speicher}"; exit 0;;
  remove) rm -f "{speicher}"; exit 0;;
esac
"""
        f = bin_ / "claude"
        f.write_text(skript)
        f.chmod(f.stat().st_mode | stat.S_IEXEC)
        assert zustand("claude-code") == "offen"
        k.verbinde("claude-code")
        assert zustand("claude-code") == "verbunden"
        k.verbinde("claude-code")
        assert zustand("claude-code") == "verbunden"
        sys.executable = str(tmp / "Programme/PDF zu Markdown")
        assert zustand("claude-code") == "veraltet"
        k.trenne("claude-code")
        assert zustand("claude-code") == "offen"

t = k.befehlstext()
assert '"mcpServers"' in t and '"pdf2md"' in t and "--mcp" in t, t
print("KI-Anbindung: Test bestanden.")
