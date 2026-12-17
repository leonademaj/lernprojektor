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
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
LEHRPLAN = "1 Zahlen und Operationen"


def lehrplan_zeile(aufgabe):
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
    s = vorlage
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paket")
    ap.add_argument("--ziel", default=str(WURZEL / "public"))
    a = ap.parse_args()
    public = Path(a.ziel)
    vorlage = (public / "mika" / "index.html").read_text(encoding="utf-8")
    katalog_datei = public / "katalog.json"
    katalog = json.loads(katalog_datei.read_text(encoding="utf-8"))
    neu = []
    dateien = sorted(Path(a.paket).glob("inhalte/*/s*/folge*/geschichte.json"))

    def kennung(g):
        return f"{g.get('praefix', 'leuchtturm')}-s{g['staffel']}-f{g['folge']}"
    alle = {(g["kategorie"], g["staffel"], g["folge"]): kennung(g)
            for g in (json.loads(d.read_text(encoding="utf-8")) for d in dateien)}
    for geschichte_datei in dateien:
        quelle = geschichte_datei.parent
        g = json.loads(geschichte_datei.read_text(encoding="utf-8"))
        aufgaben = json.loads((quelle / "aufgaben.json").read_text(encoding="utf-8"))
        gid = kennung(g)
        ziel = public / "inhalte" / gid
        shutil.rmtree(ziel, ignore_errors=True)
        shutil.copytree(quelle, ziel)
        # Am Folgenende bietet Grün die nächste Folge derselben Staffel an.
        folge_weiter = alle.get((g["kategorie"], g["staffel"], g["folge"] + 1))
        g.pop("naechste", None)
        if folge_weiter:
            g["naechste"] = f"/inhalte/{folge_weiter}/?start=1"
        (ziel / "geschichte.json").write_text(json.dumps(g, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (ziel / "narration.json").write_text("{}\n", encoding="utf-8")
        (ziel / "index.html").write_text(seite(vorlage, g, g["bild_intro"]), encoding="utf-8")
        zeilen = "".join(f"| {i} | {lehrplan_zeile(t)} |\n" for i, t in enumerate(aufgaben, 1))
        (ziel / "LEHRPLAN.md").write_text(
            f"# {g['titel']}\n\nThemengebiet: {g['kategorie_titel']}. Der Bezug ist aus Rechenart und Zahlenraum abgeleitet "
            f"und vom Content-Chat noch zu bestätigen.\n\n| Aufgabe | Bezug zum LehrplanPLUS |\n| --- | --- |\n{zeilen}", encoding="utf-8")
        kurz = g["titel"].split("·", 1)[-1].strip()
        neu.append({"id": gid, "programm": "mathe2", "thema": g["kategorie"], "titel": kurz,
                    "untertitel": f"{g['staffel_titel']} · Folge {g['folge']}", "figur": g["hauptfigur"].capitalize(),
                    "pfad": f"/inhalte/{gid}/?start=1", "bild": f"/inhalte/{gid}/{g['bild_intro'][2:]}", "aufgaben": len(aufgaben), "quelle": "basis"})
        print("übernommen:", gid, len(aufgaben), "Aufgaben")
    ids = {n["id"] for n in neu}
    katalog["geschichten"] = [x for x in katalog["geschichten"] if x["id"] not in ids and x["id"] != "mika"] + neu
    katalog_datei.write_text(json.dumps(katalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
