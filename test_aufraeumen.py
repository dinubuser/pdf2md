# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = ["pymupdf4llm>=2.2,<3", "markitdown[docx,pptx,xlsx,xls]>=0.1,<1"]
# ///
"""Start: uv run test_aufraeumen.py  (Nachbearbeitung der PDF-Umwandlung)"""
from pdf2md import aufraeumen

# zerbrochener Tabellenkopf wird zusammengesetzt
roh = "||**Pancuro-**|**Cis-Atra-**|**Mivacuri-**|\n|---|---|---|---|\n||**nium**|**curium**|**um**|\n|ED95|0,07|0,05|0,07|"
assert aufraeumen(roh) == "||**Pancuronium**|**Cis-Atracurium**|**Mivacurium**|\n|---|---|---|---|\n|ED95|0,07|0,05|0,07|", aufraeumen(roh)

# Normale Tabelle mit fetter Zeile darunter bleibt unverändert (kein Trennstrich am Kopfende)
normal = "|**Name**|**Preis**|\n|---|---|\n|**Summe**|**100**|\n|x|1|"
assert aufraeumen(normal) == normal

# mark-Tags verschwinden, Text bleibt
assert aufraeumen("**<mark>Tab. 3</mark>** text <mark>a</mark>") == "**Tab. 3** text a"

# Text ohne Tabelle bleibt gleich
assert aufraeumen("# Titel\n\nAbsatz | mit Strich\n") == "# Titel\n\nAbsatz | mit Strich\n"
print("Aufräum-Test bestanden.")
