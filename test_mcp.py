# /// script
# requires-python = ">=3.11,<3.15"   # für 3.15 fehlt noch onnxruntime
# dependencies = ["pymupdf4llm>=2.2,<3", "mcp>=2,<3"]
# ///
"""Start: uv run test_mcp.py  (spricht den Server so an wie eine KI-App). Mit Argumenten: eigener Startbefehl."""
import asyncio, shutil, sys, tempfile
from pathlib import Path
import pymupdf
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    if len(sys.argv) > 1:  # eigener Startbefehl, z. B. die fertige App: test_mcp.py "<App>" --mcp
        server = StdioServerParameters(command=sys.argv[1], args=sys.argv[2:])
    else:
        server = StdioServerParameters(command="uv", args=["run", "--quiet", str(Path(__file__).with_name("mcp_server.py"))])
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        doc = pymupdf.open(); doc.new_page().insert_text((72, 80), "Geheimer Inhalt", fontsize=20)
        doc.save(d / "a.pdf")
        scan = pymupdf.open(); scan.new_page().insert_image(scan[0].rect, pixmap=doc[0].get_pixmap(dpi=200))
        scan.save(d / "scan.pdf")
        async with stdio_client(server) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            assert [t.name for t in (await s.list_tools()).tools] == ["datei_zu_markdown"]
            text = (await s.call_tool("datei_zu_markdown", {"pfad": tmp})).content[0].text
        erwartet = 2 if shutil.which("tesseract") else 1  # ohne Tesseract (z. B. Windows-Runner) scheitert nur der Scan
        assert text.count("OK:") == erwartet and "Geheimer" not in text, text
        assert "Inhalt" in (d / "a.md").read_text()
    print("MCP-Test bestanden.")

asyncio.run(main())
