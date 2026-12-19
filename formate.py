# SPDX-License-Identifier: AGPL-3.0-or-later
"""Welche Dateiendungen pdf2md umwandelt. Bewusst ohne schwere Importe, damit das Fenster schnell startet."""
from pathlib import Path

BILDER = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp"}  # lokale Texterkennung (Tesseract)
OFFICE = {".docx", ".pptx", ".xlsx", ".xls", ".html", ".htm", ".csv", ".json", ".xml", ".epub", ".zip"}  # MarkItDown, offline
TON = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".aiff"}  # lokale Sprache-zu-Text mit whisper.cpp, braucht Zusatzprogramme
ENDUNGEN = {".pdf"} | BILDER | OFFICE | TON


def unterstuetzt(f: Path) -> bool:
    # Office legt beim Öffnen Sperrdateien «~$name.docx» an, die nie Inhalt haben
    return f.suffix.lower() in ENDUNGEN and not f.name.startswith(("~$", "."))
