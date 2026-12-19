#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# /// script
# requires-python = ">=3.11,<3.15"   # für 3.15 fehlt noch onnxruntime
# dependencies = ["pymupdf4llm>=2.2,<3", "markitdown[docx,pptx,xlsx,xls]>=0.1,<1"]
# ///
"""Dateien (PDF, Word, PowerPoint, Excel, Bilder, Webseiten ...) zu Markdown, komplett lokal. Die .md-Datei landet neben der Datei."""
import argparse, os, re, sys
from pathlib import Path

TESSDATA = Path.home() / ".local/share/pdf2md/tessdata"  # von install.sh angelegt
if (TESSDATA / "deu.traineddata").exists():
    os.environ.setdefault("TESSDATA_PREFIX", str(TESSDATA))
# Aus KI-Apps gestartet fehlt Homebrew oft im PATH, dann fände sich tesseract nicht
os.environ["PATH"] = os.pathsep.join([os.environ.get("PATH", ""), "/opt/homebrew/bin", "/usr/local/bin"])

import pymupdf4llm

from formate import BILDER, OFFICE, TON, unterstuetzt


def ziel_fuer(pdf: Path, force: bool, zielordner: Path | None = None) -> Path:
    """Bestehende .md-Dateien werden ohne --force nie überschrieben."""
    ordner = zielordner or pdf.parent
    ziel, n = ordner / f"{pdf.stem}.md", 2
    while ziel.exists() and not force:
        ziel, n = ordner / f"{pdf.stem} {n}.md", n + 1
    return ziel


def pdfs_in(pfade):
    """Name aus Version 1 behalten: liefert jetzt alle unterstützten Dateien."""
    for p in map(Path, pfade):
        if p.is_dir():
            yield from sorted(f for f in p.rglob("*") if f.is_file() and unterstuetzt(f))
        else:
            yield p


FETT = re.compile(r"\*\*[^*]+\*\*")


def _zellen(zeile: str):
    return [z.strip() for z in zeile.strip()[1:-1].split("|")] if re.fullmatch(r"\s*\|.*\|\s*", zeile) else None


def aufraeumen(text: str) -> str:
    """Zwei kosmetische Fehler der PDF-Umwandlung beheben: <mark>-Tags und Tabellenköpfe, die über zwei Zeilen zerbrochen sind
    («Pancuro-» und darunter «nium»). Nur sichere Fälle: alle Zellen fett und Kopfzellen enden mit Trennstrich."""
    text = text.replace("<mark>", "").replace("</mark>", "")
    zeilen, i = text.split("\n"), 0
    while i + 2 < len(zeilen):
        kopf, trenn, fort = _zellen(zeilen[i]), zeilen[i + 1], _zellen(zeilen[i + 2])
        if (kopf and fort and len(kopf) == len(fort) and re.fullmatch(r"\s*\|(\s*:?-+:?\s*\|)+\s*", trenn)
                and all(not z or FETT.fullmatch(z) for z in kopf + fort) and any(fort)
                and all(not f or kopf[n].endswith("-**") or not kopf[n] for n, f in enumerate(fort))
                and any(k.endswith("-**") for k in kopf)):
            neu = []
            for k, f in zip(kopf, fort):
                k, f = k.strip("*"), f.strip("*")
                neu.append(f"**{(k[:-1] if k.endswith('-') and f[:1].islower() else k) + f}**" if k or f else "")
            zeilen[i:i + 3] = ["|" + "|".join(neu) + "|", trenn]
        i += 1
    return "\n".join(zeilen)


WHISPER = Path.home() / ".local/share/pdf2md/whisper"  # hier liegt das Sprachmodell (ggml-*.bin)


def ton_zu_text(datei: Path) -> str:
    import shutil, subprocess, tempfile
    modell = os.environ.get("PDF2MD_WHISPER_MODELL") or next(
        (str(m) for n in ("large", "medium", "small", "base", "tiny") for m in sorted(WHISPER.glob(f"ggml-{n}*.bin"))), "")
    fehlt = [n for n in ("ffmpeg", "whisper-cli") if not shutil.which(n)]
    if fehlt or not modell:
        raise ValueError("Für Ton fehlt: " + ", ".join(fehlt + ([] if modell else [f"Sprachmodell in {WHISPER}"]))
                         + ". Anleitung: README, Abschnitt «Ton»")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "ton.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(datei), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)],
                       check=True, capture_output=True)
        subprocess.run(["whisper-cli", "-m", modell, "-f", str(wav), "-l", "auto", "-nt", "-otxt", "-of", str(wav.with_suffix(""))],
                       check=True, capture_output=True)
        return wav.with_suffix(".txt").read_text(encoding="utf-8").strip()


def text_von(pdf: Path, sprache="deu+eng") -> str:
    endung = pdf.suffix.lower()
    if endung in OFFICE:
        from markitdown import MarkItDown  # erst hier: PDFs brauchen die Bibliothek nicht
        # convert_local liest nur diese Datei, nie eine Internetadresse
        text = MarkItDown(enable_plugins=False).convert_local(str(pdf)).markdown
    elif endung in TON:
        text = ton_zu_text(pdf)
    elif endung in BILDER:
        import pymupdf
        with pymupdf.open(str(pdf)) as bild:  # Bild als einseitiges PDF, dann dieselbe OCR wie bei Scans
            text = pymupdf4llm.to_markdown(pymupdf.open("pdf", bild.convert_to_pdf()), ocr_language=sprache)
    else:
        text = pymupdf4llm.to_markdown(str(pdf), ocr_language=sprache)
    if endung == ".pdf" or endung in BILDER:
        text = aufraeumen(text)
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
