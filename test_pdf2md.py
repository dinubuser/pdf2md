# /// script
# requires-python = ">=3.11,<3.15"   # für 3.15 fehlt noch onnxruntime
# dependencies = ["pymupdf4llm>=2.2,<3"]
# ///
"""Start: uv run test_pdf2md.py"""
import subprocess, tempfile
from pathlib import Path
import pymupdf

SKRIPT = Path(__file__).with_name("pdf2md.py")

def lauf(*args):
    return subprocess.run(["uv", "run", "--quiet", str(SKRIPT), *map(str, args)], capture_output=True, text=True)

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    doc = pymupdf.open()
    seite = doc.new_page()
    seite.insert_text((72, 80), "Grosser Titel", fontsize=24)
    seite.insert_text((72, 130), "Ein Absatz mit Umlauten: äöü.", fontsize=11)
    doc.save(d / "Test Datei.pdf")

    # Scan: dieselbe Seite nur als Bild
    scan = pymupdf.open()
    scan.new_page().insert_image(scan[0].rect, pixmap=seite.get_pixmap(dpi=200))
    scan.save(d / "Scan.PDF")

    r = lauf(d)
    assert r.returncode == 0, r.stderr
    md = (d / "Test Datei.md").read_text()
    assert "Grosser Titel" in md and "äöü" in md, md
    scan_md = (d / "Scan.md").read_text()
    assert "Titel" in scan_md and "Umlauten" in scan_md, scan_md

    (d / "Test Datei.md").write_text("meine Notiz")
    assert lauf(d / "Test Datei.pdf").returncode == 0
    assert (d / "Test Datei.md").read_text() == "meine Notiz", "bestehende Datei wurde überschrieben"
    assert (d / "Test Datei 2.md").exists()

    # Zielordner: .md landet dort statt neben dem PDF, Ordner wird bei Bedarf angelegt
    ziel = d / "ausgabe" / "unter"
    assert lauf("--ziel", ziel, d / "Test Datei.pdf").returncode == 0
    assert "Grosser Titel" in (ziel / "Test Datei.md").read_text()
    assert lauf("--ziel", ziel, d / "Test Datei.pdf").returncode == 0
    assert (ziel / "Test Datei 2.md").exists(), "bestehende Datei im Zielordner wurde überschrieben"

    (d / "kaputt.pdf").write_text("kein pdf")
    assert lauf(d / "kaputt.pdf").returncode == 1
print("Alle Tests bestanden.")
