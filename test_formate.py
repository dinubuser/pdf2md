# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = ["pymupdf4llm>=2.2,<3", "markitdown[docx,pptx,xlsx,xls]>=0.1,<1", "python-docx", "python-pptx", "openpyxl"]
# ///
"""Start: uv run test_formate.py  (je Format eine echte Datei, Ergebnis muss den Inhalt enthalten)"""
import subprocess, tempfile, zipfile
from pathlib import Path
import pymupdf

SKRIPT = Path(__file__).with_name("pdf2md.py")

def lauf(*args):
    return subprocess.run(["uv", "run", "--quiet", str(SKRIPT), *map(str, args)], capture_output=True, text=True)

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    import docx, pptx, openpyxl
    w = docx.Document(); w.add_heading("Wordtitel", 1); w.add_paragraph("Absatz mit äöü."); w.save(d / "brief.docx")
    p = pptx.Presentation(); f = p.slides.add_slide(p.slide_layouts[5]); f.shapes.title.text = "Folientitel"; p.save(d / "folien.pptx")
    x = openpyxl.Workbook(); x.active.append(["Name", "Betrag"]); x.active.append(["Miete", 1500]); x.save(d / "zahlen.xlsx")
    (d / "seite.html").write_text("<html><body><h1>Webtitel</h1><p>Text</p></body></html>")
    (d / "liste.csv").write_text("Spalte,Wert\nAlpha,42\n")
    with zipfile.ZipFile(d / "paket.zip", "w") as z:
        z.writestr("innen.html", "<h1>Im Zip</h1>")
    seite = pymupdf.open().new_page(); seite.insert_text((72, 80), "Bildtext lesbar", fontsize=28)
    seite.get_pixmap(dpi=200).save(d / "foto.png")
    (d / "~$gesperrt.docx").write_text("Sperrdatei")
    (d / "notiz.txt").write_text("nicht unterstützt")

    r = lauf(d)
    assert r.returncode == 0, r.stderr
    erwartet = {"brief": "Wordtitel", "folien": "Folientitel", "zahlen": "Miete", "seite": "Webtitel",
                "liste": "Alpha", "paket": "Im Zip", "foto": "Bildtext"}
    for name, wort in erwartet.items():
        md = (d / f"{name}.md").read_text()
        assert wort in md, (name, md)
    assert "äöü" in (d / "brief.md").read_text()
    assert not (d / "~$gesperrt.md").exists() and not (d / "notiz.md").exists(), "Sperr- oder unbekannte Datei wurde umgewandelt"
    assert (d / "zahlen.xlsx").exists() and (d / "brief.docx").exists(), "Original verändert"
print("Format-Tests bestanden.")
