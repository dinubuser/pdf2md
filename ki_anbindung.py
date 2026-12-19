# SPDX-License-Identifier: AGPL-3.0-or-later
"""Trägt pdf2md als MCP-Server in KI-Apps ein (Claude, ChatGPT/Codex, Antigravity, Gemini CLI).

Gebrauch im Fenster (pdf2md_gui.py). Es wird nur der Eintrag «pdf2md» ergänzt oder entfernt.
Vor der ersten Änderung einer JSON-Datei liegt eine Sicherung «<datei>.vor-pdf2md» daneben.
"""
import json, os, shutil, subprocess, sys
from pathlib import Path

NAME = "pdf2md"


def home():
    return Path.home()


def finde(programm):
    """Wie shutil.which, aber auch in Ordnern, die eine per Doppelklick gestartete App nicht im PATH hat."""
    h = home()
    extra = [h / ".local/bin", h / ".claude/local", h / ".npm-global/bin", h / ".bun/bin",
             Path("/opt/homebrew/bin"), Path("/usr/local/bin")]
    if os.environ.get("APPDATA"):
        extra.append(Path(os.environ["APPDATA"]) / "npm")
    pfad = os.pathsep.join([os.environ.get("PATH", "")] + [str(p) for p in extra])
    return shutil.which(programm, path=pfad)


def befehl():
    """So startet eine KI-App den Server. Als fertige App ist das die App selbst mit --mcp."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "--mcp"]
    uv = finde("uv")
    if not uv:
        raise RuntimeError("Bitte zuerst uv installieren: https://docs.astral.sh/uv/")
    return [uv, "run", "--quiet", str(Path(__file__).resolve().with_name("mcp_server.py"))]


def befehlstext():
    """Text zum Einfügen in eine andere KI-App, die MCP-Server kennt (Befehl und JSON-Eintrag)."""
    import json
    cmd = befehl()
    eintrag = json.dumps({"mcpServers": {NAME: {"command": cmd[0], "args": cmd[1:]}}}, indent=2, ensure_ascii=False)
    return (f"MCP-Server «{NAME}» (PDF zu Markdown)\n\n"
            "In den Einstellungen deiner KI-App unter MCP oder Tools einen neuen Server hinzufügen "
            "und diesen Eintrag einfügen. Danach die App neu starten.\n\n" + eintrag + "\n")


def ortsproblem():
    """Eine verschobene oder noch nicht installierte App würde den Eintrag ungültig machen."""
    if not getattr(sys, "frozen", False):
        return None
    p = sys.executable
    if "AppTranslocation" in p or p.startswith("/Volumes/"):
        return ("Die App läuft noch aus dem Downloads-Ordner oder dem Installationsfenster. "
                "Bitte zuerst in den Ordner «Programme» ziehen, dort neu öffnen und dann verbinden.")
    return None


# ---------------------------------------------------------------- Ziele

def _claude_app():
    if sys.platform == "darwin":
        return home() / "Library/Application Support/Claude/claude_desktop_config.json"
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", home())) / "Claude/claude_desktop_config.json"
    return home() / ".config/Claude/claude_desktop_config.json"


def _json_ziel(name, datei, da):
    return {"name": name, "art": "json", "datei": datei, "da": da}


def _cli_ziel(name, programm, add, remove):
    return {"name": name, "art": "cli", "programm": programm, "add": add, "remove": remove}


def ziele():
    """id -> Beschreibung. Als Funktion, damit Tests mit einem anderen Home-Ordner arbeiten können."""
    return {
        "claude-code": _cli_ziel("Claude Code", "claude",
                                 lambda c: ["mcp", "add", "--scope", "user", NAME, "--", *c],
                                 ["mcp", "remove", NAME, "--scope", "user"]),
        "claude-app": _json_ziel("Claude-App", _claude_app(), lambda: _claude_app().parent.is_dir()),
        "codex": _cli_ziel("ChatGPT-Desktop und Codex", "codex",
                           lambda c: ["mcp", "add", NAME, "--", *c], ["mcp", "remove", NAME]),
        "antigravity": _json_ziel("Antigravity (Gemini)", home() / ".gemini/config/mcp_config.json",
                                  lambda: (home() / ".gemini/config").is_dir()),
        "gemini-cli": _json_ziel("Gemini CLI", home() / ".gemini/settings.json", lambda: bool(finde("gemini"))),
    }


# ---------------------------------------------------------------- JSON-Dateien

def _lese(datei):
    text = datei.read_text(encoding="utf-8") if datei.exists() else ""
    return text, (json.loads(text) if text.strip() else {})


def _json_eintrag(datei):
    try:
        return _lese(datei)[1].get("mcpServers", {}).get(NAME)
    except (OSError, ValueError):
        return None


def _json_schreibe(datei, aendere):
    alt, daten = _lese(datei)
    aendere(daten)
    sicherung = datei.with_name(datei.name + ".vor-pdf2md")
    if alt and not sicherung.exists():
        shutil.copy2(datei, sicherung)
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps(daten, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- Programme mit eigener Befehlszeile

def _cli(programm, args):
    return subprocess.run([programm, *args], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)


def _cli_eintrag(programm):
    r = _cli(programm, ["mcp", "get", NAME])
    return (r.stdout + r.stderr) if r.returncode == 0 else None


# ---------------------------------------------------------------- öffentlich

def status():
    """Liste der Ziele mit Zustand: fehlt (App nicht gefunden), offen, verbunden, veraltet (anderer Ort)."""
    try:
        cmd = befehl()
    except RuntimeError:
        cmd = None
    ergebnis = []
    for id_, z in ziele().items():
        if z["art"] == "json":
            da = bool(z["da"]())
            eintrag = _json_eintrag(z["datei"]) if da else None
            aktuell = bool(eintrag) and cmd is not None and [eintrag.get("command"), *eintrag.get("args", [])] == cmd
        else:
            programm = finde(z["programm"])
            da = bool(programm)
            eintrag = _cli_eintrag(programm) if da else None
            aktuell = bool(eintrag) and cmd is not None and cmd[0] in eintrag
        zustand = "fehlt" if not da else "verbunden" if aktuell else "veraltet" if eintrag else "offen"
        ergebnis.append({"id": id_, "name": z["name"], "zustand": zustand})
    return ergebnis


def verbinde(id_):
    z = ziele()[id_]
    cmd = befehl()
    if z["art"] == "json":
        _json_schreibe(z["datei"], lambda d: d.setdefault("mcpServers", {}).__setitem__(
            NAME, {"command": cmd[0], "args": cmd[1:]}))
        return
    programm = finde(z["programm"])
    if not programm:
        raise RuntimeError(f"{z['name']} wurde nicht gefunden.")
    _cli(programm, z["remove"])  # alten Eintrag zuerst weg, sonst meldet die App «existiert schon»
    r = _cli(programm, z["add"](cmd))
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip() or "Eintrag fehlgeschlagen")


def trenne(id_):
    z = ziele()[id_]
    if z["art"] == "json":
        if _json_eintrag(z["datei"]) is not None:
            _json_schreibe(z["datei"], lambda d: d.get("mcpServers", {}).pop(NAME, None))
        return
    programm = finde(z["programm"])
    if programm:
        _cli(programm, z["remove"])
