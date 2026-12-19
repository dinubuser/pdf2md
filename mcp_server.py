# SPDX-License-Identifier: AGPL-3.0-or-later
# /// script
# requires-python = ">=3.11,<3.15"   # für 3.15 fehlt noch onnxruntime
# dependencies = ["pymupdf4llm>=2.2,<3", "markitdown[docx,pptx,xlsx,xls]>=0.1,<1", "mcp>=2,<3"]
# ///
"""pdf2md als lokaler MCP-Server (stdio) für KI-Apps."""
import contextlib, sys
from pathlib import Path

from mcp.server import MCPServer

from pdf2md import pdfs_in, wandle

mcp = MCPServer("pdf2md")


@mcp.tool()
def datei_zu_markdown(pfad: str) -> str:
    """Wandelt eine Datei oder alle Dateien eines Ordners lokal in Markdown um.

    Geht mit PDF (auch Scans), Word, PowerPoint, Excel, Bildern (Texterkennung), HTML, CSV, JSON, XML, EPub, ZIP und Aufnahmen (nur mit whisper-cli und Sprachmodell).
    pfad: absoluter Pfad auf diesem Computer. Die .md-Datei entsteht neben der Datei,
    nichts wird überschrieben. Zurück kommen nur die Pfade, nicht der Inhalt:
    Die Datei nur öffnen, wenn der Benutzer den Inhalt braucht.
    """
    zeilen = []
    for pdf in pdfs_in([Path(pfad).expanduser()]):
        try:
            # stdout gehört dem MCP-Protokoll, Meldungen der Bibliothek müssen woanders hin
            with contextlib.redirect_stdout(sys.stderr):
                zeilen.append(f"OK: {wandle(pdf)}")
        except Exception as e:
            zeilen.append(f"FEHLER: {pdf}: {e}")
    return "\n".join(zeilen) or "Keine passenden Dateien gefunden."


if __name__ == "__main__":
    mcp.run()
