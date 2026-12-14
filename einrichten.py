#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Trägt pdf2md in alle gefundenen KI-Apps ein. Start: python3 einrichten.py"""
import json, os, shutil, subprocess, sys
from pathlib import Path

HOME = Path.home()
SERVER = str(Path(__file__).resolve().with_name("mcp_server.py"))
UV = shutil.which("uv") or sys.exit("Bitte zuerst uv installieren: https://docs.astral.sh/uv/")
BEFEHL = [UV, "run", "--quiet", SERVER]


def claude_desktop():
    if sys.platform == "darwin":
        return HOME / "Library/Application Support/Claude/claude_desktop_config.json"
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", HOME)) / "Claude/claude_desktop_config.json"
    return HOME / ".config/Claude/claude_desktop_config.json"


def in_json(datei: Path):
    """Ergänzt nur den Eintrag pdf2md, alles andere bleibt. Vorher eine Sicherung."""
    alt = datei.read_text(encoding="utf-8") if datei.exists() else ""
    daten = json.loads(alt) if alt.strip() else {}
    daten.setdefault("mcpServers", {})["pdf2md"] = {"command": BEFEHL[0], "args": BEFEHL[1:]}
    sicherung = datei.with_name(datei.name + ".vor-pdf2md")
    if alt and not sicherung.exists():
        shutil.copy2(datei, sicherung)
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps(daten, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def per_cli(*args):
    r = subprocess.run([*args, "--", *BEFEHL], capture_output=True, text=True)
    if r.returncode and "already exists" not in r.stderr + r.stdout:
        raise RuntimeError(r.stderr.strip() or r.stdout.strip())


ZIELE = [
    ("Claude Code", shutil.which("claude"),
     lambda: per_cli(shutil.which("claude"), "mcp", "add", "--scope", "user", "pdf2md")),
    ("Claude-App", claude_desktop().parent.is_dir(), lambda: in_json(claude_desktop())),
    ("ChatGPT-Desktop-App und Codex", shutil.which("codex") or (HOME / ".codex").is_dir(),
     lambda: per_cli(shutil.which("codex") or "codex", "mcp", "add", "pdf2md")),
    ("Antigravity (Gemini)", (HOME / ".gemini/config").is_dir(),
     lambda: in_json(HOME / ".gemini/config/mcp_config.json")),
    ("Gemini CLI", shutil.which("gemini"), lambda: in_json(HOME / ".gemini/settings.json")),
]

subprocess.run([UV, "run", "--quiet", SERVER], stdin=subprocess.DEVNULL, check=False)  # lädt Bibliotheken
for name, da, eintragen in ZIELE:
    if not da:
        print(f"-       {name}: nicht gefunden")
        continue
    try:
        eintragen()
        print(f"OK      {name}")
    except Exception as e:
        print(f"FEHLER  {name}: {e}")
print("Fertig. Die Apps einmal neu starten.")
