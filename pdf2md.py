#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# /// script
# requires-python = ">=3.11,<3.15"   # für 3.15 fehlt noch onnxruntime
# dependencies = ["pymupdf4llm>=2.2,<3", "markitdown[docx,pptx,xlsx,xls]>=0.1,<1"]
# ///
"""Dateien (PDF, Word, PowerPoint, Excel, Bilder, Webseiten ...) zu Markdown, komplett lokal. Die .md-Datei landet neben der Datei."""
import argparse, os, sys
from pathlib import Path

TESSDATA = Path.home() / ".local/share/pdf2md/tessdata"  # von install.sh angelegt
if (TESSDATA / "deu.traineddata").exists():
    os.environ.setdefault("TESSDATA_PREFIX", str(TESSDATA))
# Aus KI-Apps gestartet fehlt Homebrew oft im PATH, dann fände sich tesseract nicht
os.environ["PATH"] = os.pathsep.join([os.environ.get("PATH", ""), "/opt/homebrew/bin", "/usr/local/bin"])

import pymupdf4llm


def ziel_fuer(pdf: Path, force: bool, zielordner: Path | None = None) -> Path:
    """Bestehende .md-Dateien werden ohne --force nie überschrieben."""
    ordner = zielordner or pdf.parent
    ziel, n = ordner / f"{pdf.stem}.md", 2
    while ziel.exists() and not force:
        ziel, n = ordner / f"{pdf.stem} {n}.md", n + 1
    return ziel


BILDER = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp"}  # lokale Texterkennung (Tesseract)
OFFICE = {".docx", ".pptx", ".xlsx", ".xls", ".html", ".htm", ".csv", ".json", ".xml", ".epub", ".zip"}  # MarkItDown, offline
ENDUNGEN = {".pdf"} | BILDER | OFFICE


def unterstuetzt(f: Path) -> bool:
    # Office legt beim Öffnen Sperrdateien «~$name.docx» an, die nie Inhalt haben
    return f.suffix.lower() in ENDUNGEN and not f.name.startswith(("~$", "."))


def pdfs_in(pfade):
    """Name aus Version 1 behalten: liefert jetzt alle unterstützten Dateien."""
    for p in map(Path, pfade):
        if p.is_dir():
            yield from sorted(f for f in p.rglob("*") if f.is_file() and unterstuetzt(f))
        else:
            yield p


def text_von(pdf: Path, sprache="deu+eng") -> str:
    endung = pdf.suffix.lower()
    if endung in OFFICE:
        from markitdown import MarkItDown  # erst hier: PDFs brauchen die Bibliothek nicht
        # convert_local liest nur diese Datei, nie eine Internetadresse
        text = MarkItDown(enable_plugins=False).convert_local(str(pdf)).markdown
    elif endung in BILDER:
        import pymupdf
        with pymupdf.open(str(pdf)) as bild:  # Bild als einseitiges PDF, dann dieselbe OCR wie bei Scans
            text = pymupdf4llm.to_markdown(pymupdf.open("pdf", bild.convert_to_pdf()), ocr_language=sprache)
    else:
        text = pymupdf4llm.to_markdown(str(pdf), ocr_language=sprache)
    if not text.strip():
        raise ValueError("kein Text erkannt")
    return text


def wandle(pdf: Path, sprache="deu+eng", force=False, zielordner: Path | None = None) -> Path:
    text = text_von(pdf, sprache)
    ziel = ziel_fuer(pdf, force, zielordner)
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(text, encoding="utf-8")
    return ziel


def schreibe_zusammen(teile, ordner: Path, name: str, force=False) -> Path:
    """Eine einzige .md aus mehreren PDFs. teile = [(PDF-Dateiname, Markdown-Text), ...], je Abschnitt mit Überschrift."""
    ziel = ziel_fuer(Path(name + ".pdf"), force, ordner)
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text("\n\n---\n\n".join(f"# {n}\n\n{t.strip()}" for n, t in teile) + "\n", encoding="utf-8")
    return ziel


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pfade", nargs="+", help="Dateien oder Ordner (PDF, Word, PowerPoint, Excel, Bilder, HTML, CSV, EPub, ZIP ...)")
    ap.add_argument("--sprache", default="deu+eng", help="Sprache der Texterkennung (Standard: deu+eng)")
    ap.add_argument("--force", action="store_true", help="bestehende .md-Dateien überschreiben")
    ap.add_argument("--ziel", type=Path, help="Ordner für die .md-Dateien (Standard: neben dem PDF)")
    ap.add_argument("--zusammen", metavar="NAME", help="alle Dateien in eine einzige Datei NAME.md zusammenführen")
    args = ap.parse_args()

    pdfs = list(pdfs_in(args.pfade))
    if not pdfs:
        sys.exit("Keine passenden Dateien gefunden.")
    fehler = 0
    if args.zusammen:
        teile = []
        for pdf in pdfs:
            try:
                teile.append((pdf.name, text_von(pdf, args.sprache)))
            except Exception as e:
                fehler += 1
                print(f"FEHLER  {pdf.name}: {e}", file=sys.stderr)
        if not teile:
            sys.exit(1)
        print(f"OK      {schreibe_zusammen(teile, args.ziel or pdfs[0].parent, args.zusammen, args.force)}")
        sys.exit(1 if fehler else 0)
    for pdf in pdfs:
        try:
            print(f"OK      {wandle(pdf, args.sprache, args.force, args.ziel)}")
        except Exception as e:  # ein kaputtes PDF darf den Rest nicht stoppen
            fehler += 1
            print(f"FEHLER  {pdf.name}: {e}", file=sys.stderr)
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
