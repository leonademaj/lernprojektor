#!/usr/bin/env python3
"""Übernimmt ein Staffel-Paket aus dem Content-Chat (Ordner inhalte/<kategorie>/s<N>/folge<M>/) in public/inhalte/.

Aufruf: python3 werkzeug/staffel_uebernehmen.py <entpacktes-paket> [--ziel public]
Je Folge entsteht public/inhalte/<kategorie-kurz>-s<N>-f<M>/ mit Seite, Daten, Bildern und sprechskript.csv und ein
Eintrag in public/katalog.json (quelle "basis"). narration.json füllt danach vertonen.sh.
"""
import argparse
import html
import json
import re
import shutil
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
LEHRPLAN = "1 Zahlen und Operationen"


def heim_url(programm):
    return "/mathe/" if programm == "mathe2" else f"/mathe/?programm={programm}"


def lehrplan_zeile(aufgabe):
    if aufgabe.get("lehrplan"):
        return aufgabe["lehrplan"]
    if "folge" not in aufgabe and "op" not in aufgabe:
        return "Bezug zum LehrplanPLUS: vom Content-Chat zu ergänzen"
    if aufgabe.get("folge"):
        schritt = abs(aufgabe["schritte"][0])
        richtung = "vorwärts" if aufgabe["schritte"][0] > 0 else "rückwärts"
        raum = "bis 20" if max(aufgabe["folge"]) <= 20 else "bis 100"
        return f"{LEHRPLAN} · Zahlenfolgen in {schritt}er-Schritten {richtung}, Zahlenraum {raum}"
    if aufgabe.get("op") not in ("+", "−"):
        return f"{LEHRPLAN} · Rechnen im Zahlenraum bis 100"
    ergebnis = aufgabe["a"] + aufgabe["b"] if aufgabe["op"] == "+" else aufgabe["a"] - aufgabe["b"]
    art = "Addition" if aufgabe["op"] == "+" else "Subtraktion"
    raum = "bis 20" if max(aufgabe["a"], ergebnis) <= 20 else "bis 100"
    uebergang = ", Zehnerübergang" if (aufgabe["a"] // 10) != (ergebnis // 10) and min(aufgabe["a"], ergebnis) % 10 + aufgabe["b"] % 10 >= 0 and abs(aufgabe["b"]) < 10 else ""
    return f"{LEHRPLAN} · {art} im Zahlenraum {raum}{uebergang}"


def seite(vorlage, g, titelbild):
    ende = g.get('finale_bild', titelbild)
    e = html.escape
    s = re.sub(r'data-heim="[^"]*"', f'data-heim="{heim_url(g.get("programm", "mathe2"))}"', vorlage)
    s = s.replace('href="./style.css"', 'href="/mika/style.css"').replace('src="./app.mjs"', 'src="/mika/app.mjs"')
    s = re.sub(r"<title>.*?</title>", f"<title>{e(g['titel'])}</title>", s, flags=re.S)
    s = re.sub(r'<meta name="description" content=".*?">', f'<meta name="description" content="{e(g["staffel_titel"])} · {e(g["titel"])}">', s)
    s = re.sub(r'(<p class="eyebrow" id="intro-level">).*?(</p>)', rf"\g<1>{e(g['kategorie_titel'])} · Staffel {g['staffel']}\g<2>", s)
    s = re.sub(r'(<h1 id="intro-title">).*?(</h1>)', rf"\g<1>{e(g['titel'])}\g<2>", s, flags=re.S)
    s = re.sub(r'(<p class="intro-text" id="intro-text">).*?(</p>)', rf"\g<1>{e(g['start'])}\g<2>", s, flags=re.S)
    s = re.sub(r'<img src="\./lichtsteine/mika-start\.webp"[^>]*>', f'<img src="{titelbild}" alt="" width="1920" height="1080" fetchpriority="high">', s)
    s = re.sub(r'(<img id="game-fallback-img" src=")[^"]*(")', rf"\g<1>{titelbild}\g<2>", s)
    s = re.sub(r'(<img id="finish-fallback-img" src=")[^"]*(")', rf"\g<1>{ende}\g<2>", s)
    return s


def kennung(g):
    """Stabile Kennung einer Folge. Ohne `praefix` gilt der Titel der Staffel, bei Plus und Minus bleibt es bei „leuchtturm“."""
    praefix = g.get("praefix")
    if not praefix:
        if g.get("programm", "mathe2") == "mathe2" and g.get("kategorie") == "plusminus":
            praefix = "leuchtturm"
        else:
            praefix = re.sub(r"[^a-z0-9]+", "-", re.sub(r"^(pip|fino)\s+und\s+(?:(?:die|das|der)\s+)?", "", g.get("staffel_titel", "staffel").lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss"))).strip("-") or "staffel"
    return f"{praefix}-s{g['staffel']}-f{g['folge']}"


def pruefe_aufgabe(name, nr, t, fehler):
    """Wort-Aufgaben (Deutsch): typ zahl oder auswahl, Anzeige und Textfläche."""
    wo = f"{name}/aufgaben.json Aufgabe {nr}"
    if t.get("typ") not in ("zahl", "auswahl"):
        return
    for feld in ("frage", "hinweis", "weg", "ergebnis", "szene"):
        if not isinstance(t.get(feld), str) or not t[feld].strip():
            fehler.append(f"{wo}: Feld \"{feld}\" fehlt")
    if t["typ"] == "auswahl":
        o = t.get("optionen")
        if not (isinstance(o, list) and 2 <= len(o) <= 4 and all(isinstance(x, str) and x for x in o) and len(set(o)) == len(o)):
            fehler.append(f"{wo}: optionen muss 2 bis 4 verschiedene Texte enthalten")
        elif t.get("loesung") not in o:
            fehler.append(f"{wo}: loesung steht nicht in optionen")
    else:
        if type(t.get("loesung")) is not int or not 0 <= t["loesung"] <= 100:
            fehler.append(f"{wo}: loesung muss eine ganze Zahl von 0 bis 100 sein")
        w = t.get("weitere_antworten")
        if not (isinstance(w, list) and 2 <= len(w) <= 3 and all(type(x) is int and 0 <= x <= 100 for x in w) and t.get("loesung") not in w):
            fehler.append(f"{wo}: weitere_antworten braucht 2 bis 3 falsche Zahlen von 0 bis 100")
    if t.get("anzeige") is not None:
        f = t.get("feld")
        if not (isinstance(t["anzeige"], str) and isinstance(f, list) and len(f) == 4 and all(isinstance(x, (int, float)) for x in f)
                and f[0] >= 0 and f[1] >= 0 and f[2] > 0 and f[3] > 0 and f[0] + f[2] <= 1.001 and f[1] + f[3] <= 1.001):
            fehler.append(f"{wo}: feld muss [x, y, Breite, Höhe] in Bildanteilen sein und im Bild liegen")


def finde(ordner):
    """Alle Folgen-Ordner (mit geschichte.json und aufgaben.json) im Paket, ohne paket.json-Geschichten."""
    return sorted(d.parent for d in Path(ordner).rglob("geschichte.json")
                  if "__MACOSX" not in d.parts and (d.parent / "aufgaben.json").is_file() and not (d.parent / "paket.json").is_file())


def pruefe(ordner, public):
    """Fehlerliste, bevor irgendetwas geschrieben wird."""
    fehler = []
    ordner = Path(ordner)
    vorlage = public / "mika" / "index.html"
    katalog_pruef = json.loads((public / "katalog.json").read_text(encoding="utf-8"))
    if not vorlage.is_file():
        fehler.append("Die Spielseite fehlt auf dem Gerät (public/mika/index.html).")
    for d in finde(ordner):
        name = d.name
        try:
            g = json.loads((d / "geschichte.json").read_text(encoding="utf-8"))
            aufgaben = json.loads((d / "aufgaben.json").read_text(encoding="utf-8"))
        except ValueError as e:
            fehler.append(f"{name}: kein gültiges JSON ({e})")
            continue
        programm = next((x for x in katalog_pruef["programme"] if x["id"] == g.get("programm", "mathe2")), None)
        if not programm:
            fehler.append(f"{name}/geschichte.json: programm {g.get('programm')!r} unbekannt")
        elif g.get("kategorie") not in [t["id"] for t in programm["themengebiete"]]:
            fehler.append(f"{name}/geschichte.json: kategorie {g.get('kategorie')!r} gibt es in {programm['id']} nicht")
        for feld in ("kategorie", "kategorie_titel", "staffel", "staffel_titel", "hauptfigur", "folge", "titel", "start", "bild_intro"):
            if g.get(feld) in (None, ""):
                fehler.append(f"{name}/geschichte.json: Feld \"{feld}\" fehlt")
        if not isinstance(aufgaben, list) or not aufgaben:
            fehler.append(f"{name}/aufgaben.json: keine Aufgaben")
        else:
            for nr, t in enumerate(aufgaben, 1):
                pruefe_aufgabe(name, nr, t, fehler)
        bilder = set(re.findall(r"\./bilder/[^\"]+", json.dumps(g) + json.dumps(aufgaben)))
        for b in sorted(bilder):
            if not (d / b[2:]).is_file():
                fehler.append(f"{name}: Bild fehlt: {b[2:]}")
    if not finde(ordner):
        fehler.append("Keine Folge gefunden (erwartet: Ordner mit geschichte.json und aufgaben.json).")
    return fehler


def uebernimm(paket, public, quelle="basis"):
    """Übernimmt alle Folgen aus dem Paket nach public/. Vorhandener Ton (narration.json, audio-piper) bleibt erhalten."""
    public = Path(public)
    vorlage = (public / "mika" / "index.html").read_text(encoding="utf-8")
    katalog_datei = public / "katalog.json"
    katalog = json.loads(katalog_datei.read_text(encoding="utf-8"))
    vorhanden = {x["id"] for x in katalog["geschichten"]}
    neu = []
    ordner = finde(paket)

    daten = [(d, json.loads((d / "geschichte.json").read_text(encoding="utf-8"))) for d in ordner]
    alle = {(g["kategorie"], g["staffel"], g["folge"]): kennung(g) for _, g in daten}
    for quelle_ordner, g in daten:
        aufgaben = json.loads((quelle_ordner / "aufgaben.json").read_text(encoding="utf-8"))
        gid = kennung(g)
        ziel = public / "inhalte" / gid
        ton = None
        if ziel.is_dir():
            ton = Path(tempfile.mkdtemp())
            for n in ("narration.json", "audio-piper"):
                if (ziel / n).exists():
                    (shutil.copytree if (ziel / n).is_dir() else shutil.copy2)(ziel / n, ton / n)
        shutil.rmtree(ziel, ignore_errors=True)
        shutil.copytree(quelle_ordner, ziel, ignore=shutil.ignore_patterns(".DS_Store"))
        # Am Folgenende bietet Grün die nächste Folge an (auch wenn sie schon früher eingespielt wurde).
        weiter = alle.get((g["kategorie"], g["staffel"], g["folge"] + 1))
        if not weiter:
            kandidat = kennung({**g, "folge": g["folge"] + 1})
            weiter = kandidat if kandidat in vorhanden else None
        g.pop("naechste", None)
        if weiter:
            g["naechste"] = f"/inhalte/{weiter}/?start=1"
        (ziel / "geschichte.json").write_text(json.dumps(g, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        if ton is not None and (ton / "narration.json").is_file():
            shutil.copy2(ton / "narration.json", ziel / "narration.json")
            if (ton / "audio-piper").is_dir():
                shutil.copytree(ton / "audio-piper", ziel / "audio-piper", dirs_exist_ok=True)
            shutil.rmtree(ton, ignore_errors=True)
        else:
            (ziel / "narration.json").write_text("{}\n", encoding="utf-8")
        (ziel / "index.html").write_text(seite(vorlage, g, g["bild_intro"]), encoding="utf-8")
        zeilen = "".join(f"| {i} | {lehrplan_zeile(t)} |\n" for i, t in enumerate(aufgaben, 1))
        (ziel / "LEHRPLAN.md").write_text(
            f"# {g['titel']}\n\nThemengebiet: {g['kategorie_titel']}. Der Bezug ist aus Rechenart und Zahlenraum abgeleitet "
            f"und vom Content-Chat noch zu bestätigen.\n\n| Aufgabe | Bezug zum LehrplanPLUS |\n| --- | --- |\n{zeilen}", encoding="utf-8")
        kurz = g["titel"].split("·", 1)[-1].strip()
        neu.append({"id": gid, "programm": g.get("programm", "mathe2"), "thema": g["kategorie"], "titel": kurz,
                    "untertitel": f"{g['staffel_titel']} · Folge {g['folge']}", "figur": g["hauptfigur"].capitalize(),
                    "pfad": f"/inhalte/{gid}/?start=1", "bild": f"/inhalte/{gid}/{g['bild_intro'][2:]}", "aufgaben": len(aufgaben), "quelle": quelle})
        # Die Folge davor (falls schon eingespielt) bietet jetzt diese als nächste an.
        if g["folge"] > 1:
            davor = public / "inhalte" / kennung({**g, "folge": g["folge"] - 1}) / "geschichte.json"
            if davor.is_file() and kennung({**g, "folge": g["folge"] - 1}) not in {kennung(x) for _, x in daten}:
                d = json.loads(davor.read_text(encoding="utf-8"))
                d["naechste"] = f"/inhalte/{gid}/?start=1"
                davor.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("übernommen:", gid, len(aufgaben), "Aufgaben")
    ids = {n["id"] for n in neu}
    katalog["geschichten"] = [x for x in katalog["geschichten"] if x["id"] not in ids and x["id"] != "mika"] + neu
    katalog_datei.write_text(json.dumps(katalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return [n["id"] for n in neu]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paket")
    ap.add_argument("--ziel", default=str(WURZEL / "public"))
    a = ap.parse_args()
    uebernimm(a.paket, a.ziel)


if __name__ == "__main__":
    main()
