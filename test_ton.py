# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = ["pymupdf4llm>=2.2,<3", "markitdown[docx,pptx,xlsx,xls]>=0.1,<1"]
# ///
"""Start: uv run test_ton.py  (braucht ffmpeg, whisper-cli, ein Sprachmodell und auf dem Mac den Befehl `say`; sonst wird übersprungen)"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

SKRIPT = Path(__file__).with_name("pdf2md.py")
os.environ["PATH"] += os.pathsep + "/opt/homebrew/bin"
modelle = list((Path.home() / ".local/share/pdf2md/whisper").glob("ggml-*.bin"))
if not (shutil.which("ffmpeg") and shutil.which("whisper-cli") and shutil.which("say") and modelle):
    print("Ton-Test übersprungen (ffmpeg, whisper-cli, say oder Modell fehlt).")
    sys.exit(0)

def lauf(*args, env=None):
    return subprocess.run(["uv", "run", "--quiet", str(SKRIPT), *map(str, args)], capture_output=True, text=True, env=env)

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    subprocess.run(["say", "-v", "Anna", "-o", d / "ansage.aiff", "Die Rechnung über fünfhundert Franken ist bezahlt."], check=True)
    r = lauf(d / "ansage.aiff")
    assert r.returncode == 0, r.stderr
    md = (d / "ansage.md").read_text().lower()
    assert "rechnung" in md and "franken" in md, md

    # Ohne Modell: klare Meldung statt Absturz (HOME zeigt auf einen leeren Ordner, uv behält seinen Zwischenspeicher)
    uv_cache = subprocess.run(["uv", "cache", "dir"], capture_output=True, text=True).stdout.strip()
    uv_py = subprocess.run(["uv", "python", "dir"], capture_output=True, text=True).stdout.strip()
    leer = {**os.environ, "HOME": str(d), "UV_CACHE_DIR": uv_cache, "UV_PYTHON_INSTALL_DIR": uv_py}
    leer.pop("PDF2MD_WHISPER_MODELL", None)
    r = lauf(d / "ansage.aiff", "--force", env=leer)
    assert r.returncode == 1 and "Für Ton fehlt" in r.stderr and "Sprachmodell" in r.stderr, (r.returncode, r.stderr[-300:])
print("Ton-Test bestanden.")
