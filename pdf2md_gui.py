#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# /// script
# requires-python = ">=3.11,<3.15"   # für 3.15 fehlt noch onnxruntime
# dependencies = ["pymupdf4llm>=2.2,<3", "markitdown[docx,pptx,xlsx,xls]>=0.1,<1", "pywebview>=5", "mcp>=2,<3"]
# ///
"""Fenster für pdf2md (Glas-Oberfläche mit pywebview): links Dateien wählen, rechts den Ablageort. Start: uv run pdf2md_gui.py"""
import json, os, shutil, string, subprocess, sys, threading, time
from pathlib import Path

from formate import ENDUNGEN, unterstuetzt


# ---------------------------------------------------------------- Logik (ohne Fenster testbar)

def wurzeln():
    """Startpunkte der Ordnerbäume: (Anzeigename, Pfad)."""
    heim = Path.home()
    r = [("Schreibtisch", heim / "Desktop"), ("Dokumente", heim / "Documents"),
         ("Downloads", heim / "Downloads"), ("Persönlicher Ordner", heim)]
    r = [(n, p) for n, p in r if p.is_dir()]
    if os.name == "nt":
        r += [(f"Laufwerk {b}:", Path(f"{b}:\\")) for b in string.ascii_uppercase if os.path.isdir(f"{b}:\\")]
    elif sys.platform == "darwin":
        try:
            r += [(p.name, p) for p in sorted(Path("/Volumes").iterdir()) if p.is_dir()]
        except OSError:
            pass
    else:
        r.append(("Dateisystem", Path("/")))
    return r


def liste(ordner: Path):
    """(Unterordner, PDFs) eines Ordners, sortiert, ohne versteckte Einträge. Unlesbar heisst leer."""
    try:
        eintraege = sorted(ordner.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return [], []
    ordner_, pdfs = [], []
    for p in eintraege:
        if p.name.startswith((".", "$")):
            continue
        try:
            if p.is_dir():
                ordner_.append(p)
            elif unterstuetzt(p) and p.is_file():
                pdfs.append(p)
        except OSError:
            pass
    return ordner_, pdfs


def pdfs_unter(ordner: Path):
    """Alle PDFs in einem Ordner samt Unterordnern (wie der Befehl pdf2md)."""
    gefunden = []
    for pfad, unter, dateien in os.walk(ordner):
        unter[:] = sorted(u for u in unter if not u.startswith((".", "$")))
        gefunden += [Path(pfad) / d for d in sorted(dateien) if unterstuetzt(Path(d))]
    return gefunden


def hinweis(fehler: Exception) -> str:
    text = str(fehler)
    if "kein Text erkannt" in text and shutil.which("tesseract") is None:
        text += " (Vermutlich ein Scan. Für Scans muss Tesseract installiert sein, siehe README.)"
    return text


def laufe(pdfs, force, zielordner, melde, zusammen=None, ergebnisse=None):
    """Wandelt nacheinander um. melde(art, wert): 'ok' und 'fehler' mit Text, 'fortschritt' mit Zahl.
    zusammen = Dateiname (ohne .md): dann entsteht aus allen PDFs eine einzige Datei, sonst je PDF eine.
    ergebnisse: Liste, in die die geschriebenen .md-Dateien eingetragen werden."""
    import pdf2md  # erst hier, der Import der Bibliothek dauert
    ok = fehler = 0
    teile = []
    for i, pdf in enumerate(pdfs, 1):
        try:
            if zusammen:
                teile.append((pdf.name, pdf2md.text_von(pdf)))
                melde("ok", f"{pdf.name}  gelesen")
            else:
                ziel = pdf2md.wandle(pdf, force=force, zielordner=zielordner)
                if ergebnisse is not None:
                    ergebnisse.append(ziel)
                melde("ok", f"{pdf.name}  →  {ziel}")
            ok += 1
        except Exception as e:  # ein kaputtes PDF darf den Rest nicht stoppen
            fehler += 1
            melde("fehler", f"{pdf.name}: {hinweis(e)}")
        melde("fortschritt", i)
    if zusammen and teile:
        try:
            ziel = pdf2md.schreibe_zusammen(teile, zielordner or pdfs[0].parent, zusammen, force)
            if ergebnisse is not None:
                ergebnisse.append(ziel)
            melde("ok", f"{len(teile)} Dateien  →  {ziel}")
        except Exception as e:
            ok, fehler = 0, fehler + len(teile)
            melde("fehler", f"Zusammenführen: {e}")
    return ok, fehler


def zwischenablage_text(dateien):
    """Eine Datei: ihr Inhalt. Mehrere: je Datei ein Abschnitt mit Überschrift, getrennt durch eine Linie."""
    texte = [(Path(d).stem, Path(d).read_text(encoding="utf-8")) for d in dateien]
    if len(texte) == 1:
        return texte[0][1]
    return "\n\n---\n\n".join(f"# {name}\n\n{text.strip()}" for name, text in texte)


def kopiere(text):
    """Legt Text in die Zwischenablage (Mac: pbcopy, Windows: Win32-Schnittstelle, ohne Zusatzprogramm)."""
    if sys.platform == "darwin":
        subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True, env={**os.environ, "LC_ALL": "en_US.UTF-8"})
    elif os.name == "nt":
        _kopiere_windows(text)
    else:
        raise RuntimeError("Kopieren wird auf Mac und Windows unterstützt.")


def _kopiere_windows(text):
    import ctypes
    from ctypes import wintypes
    k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
    u32.OpenClipboard.argtypes, u32.OpenClipboard.restype = [wintypes.HWND], wintypes.BOOL
    u32.SetClipboardData.argtypes, u32.SetClipboardData.restype = [wintypes.UINT, wintypes.HANDLE], wintypes.HANDLE
    k32.GlobalAlloc.argtypes, k32.GlobalAlloc.restype = [wintypes.UINT, ctypes.c_size_t], wintypes.HANDLE
    k32.GlobalLock.argtypes, k32.GlobalLock.restype = [wintypes.HANDLE], wintypes.LPVOID
    k32.GlobalUnlock.argtypes = [wintypes.HANDLE]
    daten = (text.replace("\r\n", "\n").replace("\n", "\r\n") + "\0").encode("utf-16-le")
    speicher = k32.GlobalAlloc(0x0002, len(daten))  # GMEM_MOVEABLE
    if not speicher:
        raise RuntimeError("Kein Speicher für die Zwischenablage.")
    ctypes.memmove(k32.GlobalLock(speicher), daten, len(daten))
    k32.GlobalUnlock(speicher)
    for _ in range(20):  # die Zwischenablage kann kurz von einem anderen Programm belegt sein
        if u32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        raise RuntimeError("Die Zwischenablage ist gerade belegt.")
    try:
        u32.EmptyClipboard()
        if not u32.SetClipboardData(13, speicher):  # CF_UNICODETEXT
            raise RuntimeError("Kopieren fehlgeschlagen.")
    finally:
        u32.CloseClipboard()


def oeffne(ordner: Path):
    if os.name == "nt":
        os.startfile(ordner)  # noqa: S606
    else:
        subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", str(ordner)], check=False)




# ---------------------------------------------------------------- Fenster (Weboberfläche im Glas-Stil)

HTML = r"""<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PDF zu Markdown</title>
<style>
/*FONTS*/
:root{
  --text:#14161c; --text2:rgba(20,22,28,.62); --akzent:#0a7aff; --ok:#1a7f37; --fehler:#c0271d;
  --glas:rgba(255,255,255,.52); --glas-dicht:rgba(255,255,255,.72); --kante:rgba(255,255,255,.75);
  --linie:rgba(20,22,28,.08); --schatten:0 18px 50px rgba(30,40,80,.16), 0 2px 8px rgba(30,40,80,.08);
  --hover:rgba(20,22,28,.055); --wahl:rgba(10,122,255,.14);
  --bg1:#dfe9ff; --bg2:#f4e6ff; --bg3:#ffe9dc; --blob1:rgba(90,150,255,.55); --blob2:rgba(190,120,255,.42); --blob3:rgba(255,160,110,.40);
}
:root{
  --text:#F3EFE6; --text2:rgba(243,239,230,.60); --akzent:#C7A65D; --ok:#5fd37f; --fehler:#ff7a70;
  --glas:rgba(22,24,28,.55); --glas-dicht:rgba(16,17,20,.78); --kante:rgba(255,255,255,.20);
  --linie:rgba(255,255,255,.09); --schatten:0 18px 50px rgba(0,0,0,.45), 0 2px 8px rgba(0,0,0,.3);
  --hover:rgba(255,255,255,.07); --wahl:rgba(199,166,93,.20);
  --bg1:#101114; --bg2:#1a1c20; --bg3:#0b0c0e; --blob1:rgba(110,120,135,.16); --blob2:rgba(70,82,104,.20); --blob3:rgba(140,140,150,.07);
  --marmor:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='900' height='700'><filter id='m' x='0' y='0' width='100%25' height='100%25'><feTurbulence type='fractalNoise' baseFrequency='0.004 0.009' numOctaves='5' seed='7'/><feColorMatrix values='0 0 0 0 .55  0 0 0 0 .58  0 0 0 0 .64  0 0 0 -9 4.3'/></filter><rect width='100%25' height='100%25' filter='url(%23m)'/></svg>");
}
*{box-sizing:border-box;margin:0}
html,body{height:100%}
body{font:14px/1.45 "IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--text);
  background:#2b2e33;
  overflow:hidden;-webkit-user-select:none;user-select:none}
.seite{height:100%;display:flex;flex-direction:column;gap:14px;padding:18px}
.glas{background:var(--glas);-webkit-backdrop-filter:blur(28px) saturate(180%);backdrop-filter:blur(28px) saturate(180%);
  border:1px solid var(--linie);border-top-color:var(--kante);border-radius:12px;box-shadow:var(--schatten)}
header{display:flex;align-items:center;gap:18px;padding:0 6px}
h1{font:700 20px/1.1 Archivo,"Arial Narrow",system-ui,sans-serif;letter-spacing:.04em;text-transform:uppercase;color:var(--text)}
.logo svg{height:36px;width:auto;display:block}
h2{font-family:Archivo,"Arial Narrow",system-ui,sans-serif;letter-spacing:.02em}
header span{color:var(--text2);font-size:13px}
.spalten{flex:1;min-height:0;display:grid;grid-template-columns:1fr 1fr;gap:14px}
.spalte{display:flex;flex-direction:column;min-height:0;padding:14px 14px 12px}
h2{font-size:15px;font-weight:650;letter-spacing:-.01em;margin-bottom:10px}
.knoepfe{display:flex;gap:8px;margin-bottom:10px;flex-wrap:wrap}
button{font:inherit;color:var(--text);cursor:pointer;border:1px solid var(--linie);border-top-color:var(--kante);
  background:var(--glas-dicht);border-radius:6px;padding:6px 14px;transition:transform 90ms ease-out,background 140ms}
button:hover{background:var(--hover)}
button:active{transform:scale(.96);transition-duration:0ms}
button:disabled{opacity:.45;cursor:default;transform:none}
button.haupt{background:var(--akzent);color:#14100A;border-color:transparent;font-weight:600;padding:9px 26px;box-shadow:0 6px 18px rgba(199,166,93,.28)}
button.haupt:hover{filter:brightness(1.06)}
button.klein{padding:4px 11px;font-size:13px}
button.quiet{background:transparent;border-color:transparent;color:var(--text2)}
.baum{flex:1;min-height:0;overflow:auto;border-radius:8px;background:var(--glas-dicht);border:1px solid var(--linie);padding:6px 4px}
.zeile{display:flex;align-items:center;gap:7px;padding:5px 8px;border-radius:9px;cursor:default;white-space:nowrap}
.zeile:hover{background:var(--hover)}
.zeile.gewaehlt{background:var(--wahl)}
.chev{width:14px;text-align:center;color:var(--text2);transition:transform 160ms;flex:none}
.offen>.zeile>.chev{transform:rotate(90deg)}
.kinder{display:none}.offen>.kinder{display:block}
.ico{width:16px;height:16px;flex:none;color:var(--akzent)}
.pdf .ico{color:#EBCB6A}
.haken{width:16px;height:16px;border-radius:50%;border:1.5px solid var(--text2);flex:none;display:grid;place-items:center;color:transparent;font-size:10px;line-height:1}
.pdf.an .haken{background:var(--akzent);border-color:var(--akzent);color:#14100A}
.name{overflow:hidden;text-overflow:ellipsis}
.leer{color:var(--text2);padding:6px 10px;font-size:13px}
.zaehler{margin:10px 2px 6px;color:var(--text2);font-size:13px}
.auswahl{max-height:92px;overflow:auto;font-size:12.5px;color:var(--text2)}
.auswahl div{display:flex;gap:6px;align-items:center;padding:1px 2px}
.auswahl .pfad{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1;direction:rtl;text-align:left}
.auswahl a{cursor:pointer;color:var(--text2);padding:0 4px}.auswahl a:hover{color:var(--fehler)}
.modus{display:flex;flex-direction:column;gap:7px;margin-bottom:10px}
label.opt{display:flex;align-items:center;gap:9px;cursor:pointer}
input[type=radio],input[type=checkbox]{accent-color:var(--akzent);width:16px;height:16px}
.zielpfad{margin:6px 0 10px;padding:7px 11px;border-radius:11px;background:var(--glas-dicht);border:1px solid var(--linie);
  font-size:12.5px;color:var(--text2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;direction:rtl;text-align:left;min-height:32px}
.unten{padding:12px 16px;display:flex;flex-direction:column;gap:10px}
.leiste{display:flex;align-items:center;gap:12px}
.leiste .platz{flex:1}
.balken{height:6px;border-radius:99px;background:var(--hover);overflow:hidden}
.balken i{display:block;height:100%;width:0;background:var(--akzent);border-radius:99px;transition:width 220ms ease-out}
.log{height:86px;overflow:auto;font:12.5px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;-webkit-user-select:text;user-select:text}
.log .ok{color:var(--ok)}.log .fehler{color:var(--fehler)}.log .info{color:var(--text2)}
.schleier{position:fixed;inset:0;background:rgba(0,0,0,.5);display:none;align-items:center;justify-content:center;padding:24px;z-index:10}
.schleier.an{display:flex}
.dialog{width:min(560px,100%);max-height:100%;overflow:auto;padding:20px 22px;background:var(--glas-dicht)}
.dialog h2{font-size:17px}
.dialog p{color:var(--text2);font-size:13px;margin-bottom:10px}
.ki-zeile{display:flex;align-items:center;gap:12px;padding:9px 4px;border-top:1px solid var(--linie)}
.ki-zeile .ki-name{flex:1}
.ki-zeile .ki-zustand{font-size:12.5px;color:var(--text2)}
.ki-zeile.verbunden .ki-zustand{color:var(--ok)}
.ki-meldung{margin:10px 0 2px;font-size:13px;min-height:18px}
.ki-meldung.fehler{color:var(--fehler)}.ki-meldung.ok{color:var(--ok)}
@media (prefers-reduced-transparency: reduce){
  .glas{background:var(--glas-dicht);-webkit-backdrop-filter:none;backdrop-filter:none}}
@media (prefers-reduced-motion: reduce){*{transition:none!important}}
@media (prefers-contrast: more){:root{--linie:rgba(128,128,128,.7);--glas:var(--glas-dicht)}}
</style></head>
<body><div class="seite">
<header><div class="logo"><!--LOGO--></div><h1>PDF zu Markdown</h1><span>Läuft ganz auf diesem Rechner. Keine KI, keine Tokens.</span>
  <button id="kiOeffnen" class="klein" style="margin-left:auto">Mit meiner KI verbinden…</button></header>
<div class="spalten">
  <section class="glas spalte">
    <h2>1. Dateien wählen</h2>
    <div class="knoepfe">
      <button id="pdfsWaehlen" class="klein">Dateien wählen…</button>
      <button id="ordnerWaehlen" class="klein">Ganzen Ordner…</button>
      <button id="leeren" class="klein quiet">Auswahl leeren</button>
    </div>
    <div class="baum" id="links"></div>
    <div class="zaehler" id="zaehler"></div>
    <div class="auswahl" id="auswahl"></div>
  </section>
  <section class="glas spalte">
    <h2>2. Ablageort</h2>
    <div class="modus">
      <label class="opt"><input type="radio" name="modus" value="neben" checked> Neben der Datei</label>
      <label class="opt"><input type="radio" name="modus" value="ordner"> In diesen Ordner:
        <button id="zielWaehlen" class="klein" style="margin-left:auto">Ordner wählen…</button></label>
    </div>
    <label class="opt" style="margin-bottom:6px"><input type="checkbox" id="zusammen"> Alle Dateien in eine einzige .md zusammenführen</label>
    <div id="zname" style="display:none;margin-bottom:8px"><input type="text" id="zdatei" value="zusammen" aria-label="Dateiname der zusammengeführten Datei" style="width:100%;padding:7px 11px;border-radius:6px;border:1px solid var(--linie);background:var(--glas-dicht);color:var(--text);font:inherit"></div>
    <div class="zielpfad" id="zielpfad">Hier erscheint der gewählte Ordner</div>
    <div class="baum" id="rechts"></div>
  </section>
</div>
<section class="glas unten">
  <div class="leiste">
    <label class="opt"><input type="checkbox" id="force"> Vorhandene .md-Dateien überschreiben</label>
    <label class="opt"><input type="checkbox" id="autokopie"> Danach in die Zwischenablage kopieren</label>
    <span class="platz"></span>
    <button id="kopieren" disabled>Markdown kopieren</button>
    <button id="oeffnen" disabled>Ordner öffnen</button>
    <button id="start" class="haupt">Umwandeln</button>
  </div>
  <div class="balken"><i id="fortschritt"></i></div>
  <div class="log" id="log"></div>
</section>
</div>
<div class="schleier" id="kiSchleier"><section class="glas dialog" role="dialog" aria-labelledby="kiTitel">
  <h2 id="kiTitel">Mit meiner KI verbinden</h2>
  <p>Danach kann deine KI-App PDFs selbst in Markdown umwandeln. Es wird nur ein Eintrag «pdf2md» in der Einstellung der App ergänzt, andere Einträge bleiben. Eine Sicherung der Datei wird vorher angelegt. Nach dem Verbinden die KI-App einmal neu starten.</p>
  <div id="kiListe"></div>
  <div class="ki-meldung" id="kiMeldung"></div>
  <div class="leiste" style="margin-top:12px"><button id="kiBefehl">Andere App: Befehl kopieren</button><span class="platz"></span><button id="kiSchliessen">Schliessen</button></div>
</section></div>
<script>
const $ = s => document.querySelector(s);
const api = () => window.pywebview.api;
const ICO_ORDNER = '<svg class="ico" viewBox="0 0 20 20"><path fill="currentColor" d="M2 5.5A1.5 1.5 0 0 1 3.5 4h4l1.6 1.8H16.5A1.5 1.5 0 0 1 18 7.3v7.2a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 2 14.5z"/></svg>';
const ICO_PDF = '<svg class="ico" viewBox="0 0 20 20"><path fill="currentColor" d="M5 2h6l4 4v10.5A1.5 1.5 0 0 1 13.5 18h-8A1.5 1.5 0 0 1 4 16.5v-13A1.5 1.5 0 0 1 5.5 2zM10.5 2.6V6.5H14z"/></svg>';
let auswahl = [], ziel = '', laeuft = false, letztesZiel = '';

function el(tag, cls, text){ const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }

function knoten(name, pfad, mitPdfs, beiKlick){
  const box = el('div', 'knoten'), zeile = el('div', 'zeile'), kinder = el('div', 'kinder');
  zeile.append(el('span', 'chev', '›'));
  zeile.insertAdjacentHTML('beforeend', ICO_ORDNER);
  zeile.append(el('span', 'name', name));
  let geladen = false;
  async function toggle(){
    if (!geladen){
      geladen = true;
      const r = await api().liste(pfad, mitPdfs);
      for (const o of r.ordner) kinder.append(knoten(o.name, o.pfad, mitPdfs, beiKlick));
      for (const p of r.pdfs) kinder.append(pdfZeile(p.name, p.pfad));
      if (!r.ordner.length && !r.pdfs.length) kinder.append(el('div', 'leer', mitPdfs ? 'Keine Dateien oder Unterordner' : 'Keine Unterordner'));
    }
    box.classList.toggle('offen');
  }
  zeile.addEventListener('click', () => { if (beiKlick) beiKlick(pfad, zeile); toggle(); });
  kinder.style.paddingLeft = '16px';
  box.append(zeile, kinder);
  return box;
}

function pdfZeile(name, pfad){
  const z = el('div', 'zeile pdf');
  z.dataset.pfad = pfad;
  z.append(el('span', 'chev'), el('span', 'haken', '✓'));
  z.insertAdjacentHTML('beforeend', ICO_PDF);
  z.append(el('span', 'name', name));
  z.addEventListener('pointerdown', () => {
    const i = auswahl.indexOf(pfad);
    if (i >= 0) auswahl.splice(i, 1); else auswahl.push(pfad);
    zeichneAuswahl();
  });
  return z;
}

async function baumStart(wurzel, mitPdfs, beiKlick){
  for (const r of await api().wurzeln()) wurzel.append(knoten(r.name, r.pfad, mitPdfs, beiKlick));
}

function zeichneAuswahl(){
  document.querySelectorAll('#links .pdf').forEach(z => z.classList.toggle('an', auswahl.includes(z.dataset.pfad)));
  const n = auswahl.length;
  $('#zaehler').textContent = n ? n + (n === 1 ? ' Datei gewählt' : ' Dateien gewählt') : 'Noch nichts gewählt. Datei im Baum antippen.';
  const box = $('#auswahl'); box.replaceChildren();
  for (const p of auswahl){
    const d = el('div'), x = el('a', '', '×');
    x.title = 'Entfernen';
    x.onclick = () => { auswahl = auswahl.filter(a => a !== p); zeichneAuswahl(); };
    d.append(el('span', 'pfad', p), x);
    box.append(d);
  }
}
function hinzu(liste){ for (const p of liste || []) if (!auswahl.includes(p)) auswahl.push(p); zeichneAuswahl(); }

function setzeZiel(pfad){
  ziel = pfad; $('#zielpfad').textContent = pfad;
  document.querySelector('input[name=modus][value=ordner]').checked = true;
}
function schreibe(art, text){
  const d = el('div', art, text), l = $('#log');
  l.append(d); l.scrollTop = l.scrollHeight;
}

// Rückmeldungen aus Python
window.meldung = (art, wert) => {
  if (art === 'fortschritt'){ $('#fortschritt').style.width = (100 * wert / Math.max(auswahl.length, 1)) + '%'; }
  else if (art === 'fertig'){
    schreibe(wert.fehler ? 'fehler' : 'ok', 'Fertig: ' + wert.ok + ' umgewandelt, ' + wert.fehler + ' Fehler.');
    laeuft = false; $('#start').disabled = false; $('#oeffnen').disabled = false; $('#kopieren').disabled = !wert.ok; letztesZiel = wert.ziel;
  } else schreibe(art, wert);
};

async function start(){
  if (laeuft) return;
  if (!auswahl.length) return schreibe('fehler', 'Bitte zuerst links mindestens eine Datei wählen.');
  const modus = document.querySelector('input[name=modus]:checked').value;
  if (modus === 'ordner' && !ziel) return schreibe('fehler', 'Bitte rechts einen Ordner wählen oder «Neben der Datei» einstellen.');
  laeuft = true; $('#start').disabled = true; $('#oeffnen').disabled = true; $('#kopieren').disabled = true; $('#fortschritt').style.width = '0';
  schreibe('info', 'Start: ' + auswahl.length + ' Datei(en)…');
  const z = $('#zusammen').checked ? ($('#zdatei').value.trim() || 'zusammen') : '';
  const r = await api().starte(auswahl, $('#force').checked, modus === 'ordner' ? ziel : '', z, $('#autokopie').checked);
  if (r && r.fehler){ schreibe('fehler', r.fehler); laeuft = false; $('#start').disabled = false; }
}

window.addEventListener('pywebviewready', async () => {
  await baumStart($('#links'), true, null);
  await baumStart($('#rechts'), false, (pfad, zeile) => {
    document.querySelectorAll('#rechts .gewaehlt').forEach(z => z.classList.remove('gewaehlt'));
    zeile.classList.add('gewaehlt'); setzeZiel(pfad);
  });
  zeichneAuswahl();
  $('#pdfsWaehlen').onclick = async () => hinzu(await api().pdfs_dialog());
  $('#ordnerWaehlen').onclick = async () => {
    const r = await api().ordner_dialog();
    if (r && r.leer) schreibe('info', 'In diesem Ordner liegen keine passenden Dateien.'); else hinzu(r && r.pdfs);
  };
  $('#leeren').onclick = () => { auswahl = []; zeichneAuswahl(); };
  $('#zielWaehlen').onclick = async () => { const d = await api().ziel_dialog(); if (d) setzeZiel(d); };
  $('#oeffnen').onclick = () => api().oeffne(letztesZiel);
  $('#kopieren').onclick = async () => {
    const r = await api().kopiere_letzte();
    schreibe(r.fehler ? 'fehler' : 'ok', r.fehler || ('In die Zwischenablage kopiert (' + r.zeichen + ' Zeichen aus ' + r.dateien + (r.dateien === 1 ? ' Datei' : ' Dateien') + ').'));
  };
  $('#zusammen').onchange = () => { $('#zname').style.display = $('#zusammen').checked ? 'block' : 'none'; };
  $('#start').onclick = start;
  $('#kiOeffnen').onclick = kiOeffnen;
  $('#kiBefehl').onclick = async () => {
    const r = await api().ki_befehl_kopieren();
    kiMeldung(r.fehler ? 'fehler' : 'ok', r.fehler || 'Befehl kopiert. In der anderen App unter MCP oder Tools einfügen.');
  };
  $('#kiSchliessen').onclick = () => $('#kiSchleier').classList.remove('an');
});

// ---- Mit meiner KI verbinden
const KI_TEXT = {fehlt: 'nicht gefunden', offen: 'nicht verbunden', verbunden: 'verbunden', veraltet: 'am alten Ort'};
function kiMeldung(art, text){ const m = $('#kiMeldung'); m.className = 'ki-meldung ' + art; m.textContent = text; }
async function kiZeichne(){
  const r = await api().ki_status(), box = $('#kiListe');
  box.replaceChildren();
  for (const z of r.ziele){
    const zeile = el('div', 'ki-zeile ' + z.zustand);
    const knopf = el('button', 'klein', z.zustand === 'verbunden' ? 'Trennen' : z.zustand === 'veraltet' ? 'Neu verbinden' : 'Verbinden');
    knopf.disabled = z.zustand === 'fehlt' || (z.zustand !== 'verbunden' && !!r.ortsproblem);
    knopf.onclick = async () => {
      knopf.disabled = true; kiMeldung('', '');
      const a = await api().ki_aendere(z.id, z.zustand === 'verbunden' ? 'trennen' : 'verbinden');
      if (a.fehler) kiMeldung('fehler', z.name + ': ' + a.fehler);
      else kiMeldung('ok', z.zustand === 'verbunden' ? z.name + ' getrennt.' : z.name + ' verbunden. Bitte die App einmal neu starten.');
      kiZeichne();
    };
    zeile.append(el('span', 'ki-name', z.name), el('span', 'ki-zustand', KI_TEXT[z.zustand]), knopf);
    box.append(zeile);
  }
  if (r.ortsproblem) kiMeldung('fehler', r.ortsproblem);
  else if (r.fehler) kiMeldung('fehler', r.fehler);
}
async function kiOeffnen(){ $('#kiSchleier').classList.add('an'); kiMeldung('', ''); await kiZeichne(); }
</script></body></html>
"""


def seite():
    """Die Oberfläche mit eingebetteten Schriften und Logo von buser-digital.ch."""
    import pdf2md_assets as a
    return HTML.replace("/*FONTS*/", a.FONTS_CSS).replace("<!--LOGO-->", a.LOGO_SVG)


class Api:
    """Von der Oberfläche aufgerufen (window.pywebview.api). Dünn: die Arbeit liegt in den Funktionen oben."""

    def __init__(self):
        self._fenster = None
        self._laeuft = False
        self._letzte = []

    def wurzeln(self):
        return [{"name": n, "pfad": str(p)} for n, p in wurzeln()]

    def liste(self, pfad, mit_pdfs):
        ordner, pdfs = liste(Path(pfad))
        return {"ordner": [{"name": o.name, "pfad": str(o)} for o in ordner],
                "pdfs": [{"name": p.name, "pfad": str(p)} for p in pdfs] if mit_pdfs else []}

    def pdfs_dialog(self):
        import webview
        r = self._fenster.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True,
                                             file_types=("Dokumente (" + ";".join("*" + e for e in sorted(ENDUNGEN)) + ")",))
        return [str(p) for p in r or []]

    def ordner_dialog(self):
        import webview
        r = self._fenster.create_file_dialog(webview.FileDialog.FOLDER)
        if not r:
            return None
        gefunden = pdfs_unter(Path(r[0]))
        return {"leer": not gefunden, "pdfs": [str(p) for p in gefunden]}

    def ziel_dialog(self):
        import webview
        r = self._fenster.create_file_dialog(webview.FileDialog.FOLDER)
        return str(r[0]) if r else None

    def oeffne(self, pfad):
        if pfad:
            oeffne(Path(pfad))

    def ki_status(self):
        import ki_anbindung
        try:
            return {"ziele": ki_anbindung.status(), "ortsproblem": ki_anbindung.ortsproblem()}
        except Exception as e:
            return {"ziele": [], "fehler": str(e)}

    def ki_aendere(self, id_, aktion):
        import ki_anbindung
        try:
            (ki_anbindung.verbinde if aktion == "verbinden" else ki_anbindung.trenne)(id_)
            return {}
        except Exception as e:
            return {"fehler": str(e)}

    def ki_befehl_kopieren(self):
        import ki_anbindung
        try:
            kopiere(ki_anbindung.befehlstext())
            return {}
        except Exception as e:
            return {"fehler": str(e)}

    def kopiere_letzte(self):
        """Der Knopf «Markdown kopieren»: Ergebnis der letzten Umwandlung in die Zwischenablage."""
        if not self._letzte:
            return {"fehler": "Es gibt noch kein Ergebnis zum Kopieren."}
        try:
            text = zwischenablage_text(self._letzte)
            kopiere(text)
            return {"zeichen": len(text), "dateien": len(self._letzte)}
        except Exception as e:
            return {"fehler": str(e)}

    def starte(self, pdfs, force, ziel, zusammen='', kopieren=False):
        if self._laeuft:
            return {"fehler": "Es läuft schon eine Umwandlung."}
        self._laeuft = True
        pdfs = [Path(p) for p in pdfs]
        zielordner = Path(ziel) if ziel else None
        zusammen = Path(zusammen.strip()).name.removesuffix('.md') if zusammen and zusammen.strip() else None

        def sende(art, wert):
            self._fenster.evaluate_js(f"window.meldung({json.dumps(art)}, {json.dumps(wert)})")

        def arbeit():
            ok = fehler = 0
            ergebnisse = []
            try:
                ok, fehler = laufe(pdfs, force, zielordner, sende, zusammen, ergebnisse)
            except Exception as e:
                fehler = 1
                sende("fehler", f"Abbruch: {e}")
            self._letzte = ergebnisse
            if kopieren and ergebnisse:
                r = self.kopiere_letzte()
                sende("fehler" if "fehler" in r else "ok",
                      r["fehler"] if "fehler" in r else f"In die Zwischenablage kopiert ({r['zeichen']} Zeichen).")
            self._laeuft = False
            sende("fertig", {"ok": ok, "fehler": fehler, "ziel": str(zielordner or pdfs[0].parent)})

        threading.Thread(target=arbeit, daemon=True).start()
        return {}


def _selbsttest(fenster, rest, ergebnis):
    """Probe für den Build: Seite lädt, Python-Brücke antwortet, optional ein PDF umwandeln (Hintergrund-Thread)."""
    try:
        fenster.events.loaded.wait(40)
        ende = time.time() + 40
        while time.time() < ende:
            try:
                if fenster.evaluate_js("typeof window.pywebview !== 'undefined' && typeof window.pywebview.api.wurzeln") == "function":
                    break
            except Exception:
                pass
            time.sleep(0.3)
        else:
            raise RuntimeError("Fenster hat nicht reagiert")
        if not fenster.evaluate_js("document.querySelector('#start') !== null"):
            raise RuntimeError("Oberfläche unvollständig")
        if rest:
            ok, fehler = laufe([Path(rest[0])], True, None, lambda a, w: None)
            ergebnis["code"] = 1 if fehler or not ok else 0
        else:
            ergebnis["code"] = 0
    except Exception as e:
        print(f"Selbsttest fehlgeschlagen: {e}", file=sys.stderr)
        ergebnis["code"] = 1
    finally:
        fenster.destroy()


def mcp_modus():
    """Die App als MCP-Server für KI-Apps (stdio). So startet eine KI-App sie nach «Mit meiner KI verbinden»."""
    import io
    if sys.stdin is None:  # Fenster-Programm ohne Konsole (Windows): Pipes der KI-App direkt öffnen
        sys.stdin = io.TextIOWrapper(open(0, "rb", closefd=False), encoding="utf-8")
    if sys.stdout is None:
        sys.stdout = io.TextIOWrapper(open(1, "wb", closefd=False), encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    from mcp_server import mcp
    mcp.run()


def main():
    if "--mcp" in sys.argv:
        return mcp_modus()
    # Als Fenster-Programm ohne Konsole (Windows) fehlen stdout und stderr, Bibliotheken würden daran scheitern
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    import webview
    selbst = "--selbsttest" in sys.argv
    api = Api()
    api._fenster = webview.create_window("PDF zu Markdown", html=seite(), js_api=api, width=1060, height=740,
                                         min_size=(860, 580))
    if selbst:
        # Versteckt führt WKWebView kein JavaScript aus: das Fenster bleibt für die Probe kurz sichtbar.
        # Die Sperre beendet die Probe hart, falls die Oberfläche nie antwortet.
        sperre = threading.Timer(90, lambda: os._exit(1))
        sperre.daemon = True
        sperre.start()
        rest = sys.argv[sys.argv.index("--selbsttest") + 1:]
        ergebnis = {"code": 1}
        webview.start(_selbsttest, (api._fenster, rest, ergebnis))
        if not rest and ergebnis["code"] == 0:
            print("Fenster ok")
        ende(ergebnis["code"])
    webview.start()
    ende(0)


def ende(code):
    """Nach dem Schliessen hart beenden: ein interner pywebview-Thread wartet sonst ewig und hält den Prozess am Leben."""
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


if __name__ == "__main__":
    main()
