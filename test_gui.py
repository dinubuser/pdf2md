# /// script
# requires-python = ">=3.11,<3.15"   # für 3.15 fehlt noch onnxruntime
# dependencies = ["pymupdf4llm>=2.2,<3", "pywebview>=5"]
# ///
"""Start: uv run test_gui.py   (die Fensterprobe braucht einen Bildschirm, sonst: --ohne-fenster)"""
import subprocess, sys, tempfile
from pathlib import Path
import pymupdf

import pdf2md_gui as g

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    (d / "b ordner").mkdir()
    (d / "a ordner" / "tief").mkdir(parents=True)
    (d / ".versteckt").mkdir()
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 80), "Hallo Fenster", fontsize=20)
    for name in ["z.pdf", "A.PDF", "b ordner/x.pdf", "a ordner/tief/y.pdf", ".versteckt/h.pdf"]:
        doc.save(d / name)
    (d / "notiz.txt").write_text("keine PDF")
    (d / "brief.docx").write_text("x"); (d / "~$brief.docx").write_text("x")  # Sperrdatei darf nie erscheinen

    # liste: Ordner und PDFs getrennt, sortiert, ohne Versteckte
    ordner, pdfs = g.liste(d)
    assert [o.name for o in ordner] == ["a ordner", "b ordner"], ordner
    assert [p.name for p in pdfs] == ["A.PDF", "brief.docx", "z.pdf"], pdfs
    assert g.liste(d / "gibt es nicht") == ([], [])

    # pdfs_unter: auch Unterordner, ohne Versteckte
    assert sorted(p.name for p in g.pdfs_unter(d)) == ["A.PDF", "brief.docx", "x.pdf", "y.pdf", "z.pdf"]

    # wurzeln: mindestens der persönliche Ordner
    assert any(p == Path.home() for _, p in g.wurzeln())

    # laufe: Zielordner, kein Überschreiben, Fehler stoppen den Rest nicht
    (d / "kaputt.pdf").write_text("kein pdf")
    ziel = d / "aus"
    meldungen = []
    ok, fehler = g.laufe([d / "z.pdf", d / "kaputt.pdf", d / "A.PDF"], False, ziel, lambda a, w: meldungen.append((a, w)))
    assert (ok, fehler) == (2, 1), meldungen
    assert (ziel / "z.md").exists() and (ziel / "A.md").exists()
    assert [w for a, w in meldungen if a == "fortschritt"] == [1, 2, 3]
    assert any(a == "fehler" and "kaputt.pdf" in w for a, w in meldungen)
    g.laufe([d / "z.pdf"], False, ziel, lambda a, w: None)
    assert (ziel / "z 2.md").exists(), "bestehende Datei im Zielordner wurde überschrieben"
    g.laufe([d / "z.pdf"], True, ziel, lambda a, w: None)
    assert not (ziel / "z 3.md").exists(), "mit Überschreiben darf keine neue Datei entstehen"

    # zusammen: aus mehreren PDFs eine einzige Datei, defektes PDF wird gemeldet, bestehende Datei bleibt
    zz = d / "gesamt"
    ok, fehler = g.laufe([d / "z.pdf", d / "kaputt.pdf", d / "A.PDF"], False, zz, lambda a, w: None, "alles")
    assert (ok, fehler) == (2, 1)
    inhalt = (zz / "alles.md").read_text(encoding="utf-8")
    assert "# z.pdf" in inhalt and "# A.PDF" in inhalt and "kaputt" not in inhalt and "Hallo Fenster" in inhalt
    g.laufe([d / "z.pdf"], False, zz, lambda a, w: None, "alles")
    assert (zz / "alles 2.md").exists()
    # nur defekte PDFs: keine Datei
    assert g.laufe([d / "kaputt.pdf"], False, d / "leer", lambda a, w: None, "x") == (0, 1)
    assert not (d / "leer" / "x.md").exists()

if "--ohne-fenster" not in sys.argv:
    r = subprocess.run([sys.executable, str(Path(__file__).with_name("pdf2md_gui.py")), "--selbsttest"],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "Fenster ok" in r.stdout, r.stdout + r.stderr
print("GUI-Tests bestanden.")
