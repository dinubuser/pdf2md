#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# /// script
# requires-python = ">=3.11,<3.15"   # für 3.15 fehlt noch onnxruntime
# dependencies = ["pymupdf4llm>=2.2,<3"]
# ///
"""PDF zu Markdown, komplett lokal. Die .md-Datei landet neben dem PDF."""
import argparse, os, sys
from pathlib import Path

TESSDATA = Path.home() / ".local/share/pdf2md/tessdata"  # von install.sh angelegt
if (TESSDATA / "deu.traineddata").exists():
    os.environ.setdefault("TESSDATA_PREFIX", str(TESSDATA))
# Aus KI-Apps gestartet fehlt Homebrew oft im PATH, dann fände sich tesseract nicht
os.environ["PATH"] = os.pathsep.join([os.environ.get("PATH", ""), "/opt/homebrew/bin", "/usr/local/bin"])

import pymupdf4llm


def ziel_fuer(pdf: Path, force: bool) -> Path:
    """Bestehende .md-Dateien werden ohne --force nie überschrieben."""
    ziel, n = pdf.with_suffix(".md"), 2
    while ziel.exists() and not force:
        ziel, n = pdf.with_name(f"{pdf.stem} {n}.md"), n + 1
    return ziel


def pdfs_in(pfade):
    for p in map(Path, pfade):
        if p.is_dir():
            yield from sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() == ".pdf")
        else:
            yield p


def wandle(pdf: Path, sprache="deu+eng", force=False) -> Path:
    text = pymupdf4llm.to_markdown(str(pdf), ocr_language=sprache)
    if not text.strip():
        raise ValueError("kein Text erkannt")
    ziel = ziel_fuer(pdf, force)
    ziel.write_text(text, encoding="utf-8")
    return ziel


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pfade", nargs="+", help="PDF-Dateien oder Ordner")
    ap.add_argument("--sprache", default="deu+eng", help="Sprache der Texterkennung (Standard: deu+eng)")
    ap.add_argument("--force", action="store_true", help="bestehende .md-Dateien überschreiben")
    args = ap.parse_args()

    pdfs = list(pdfs_in(args.pfade))
    if not pdfs:
        sys.exit("Keine PDF-Dateien gefunden.")
    fehler = 0
    for pdf in pdfs:
        try:
            print(f"OK      {wandle(pdf, args.sprache, args.force)}")
        except Exception as e:  # ein kaputtes PDF darf den Rest nicht stoppen
            fehler += 1
            print(f"FEHLER  {pdf.name}: {e}", file=sys.stderr)
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
