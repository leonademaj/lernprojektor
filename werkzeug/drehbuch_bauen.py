#!/usr/bin/env python3
"""Baut aus einem Drehbuch (Markdown, Format siehe docs/drehbuch-werkstattfest-s1.md) und den Bildern ein Staffel-Paket
im Ordnerformat des Content-Chats (inhalte/<kategorie>/s<N>/folge<M>/), das staffel_uebernehmen.py ins Spiel übernimmt.

Aufruf: python3 werkzeug/drehbuch_bauen.py <drehbuch.md> <bilder-ordner> <ausgabe-ordner>
Aufgaben sind Zahlenfolgen ("4, 6, 8, ? → 10 (falsch: ...)"). Frage, Tipp und Lösungsweg entstehen aus der Folge selbst.
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sprechskript  # noqa: E402

SPRECHER = {"Erzähler": "erzaehler", "Fino": "fino", "Nora": "nora", "Ben": "ben", "Opa": "opa"}
STAFFEL = {
    "kategorie": "zahlen", "kategorie_titel": "Zählen und Zahlenfolgen", "staffel": 1, "praefix": "werkstattfest",
    "staffel_titel": "Fino und das Rad fürs Werkstattfest", "hauptfigur": "fino", "begleiter": "nora",
    "stimmen": {"erzaehler": "Erzähler", "fino": "Fino (kindlich)", "nora": "Nora"},
    "lob": ["Prima gezählt!", "Das stimmt genau!", "Super, weiter so!", "Richtig, gut gemacht!"],
}
# Stationen je Folge: (erste Aufgabe 0-basiert, Titel)
KAPITEL = {
    1: [(0, "Zur Scheune"), (2, "Auf dem Dachboden"), (4, "Mit dem Aufzug")],
    2: [(0, "In der Werkstatt"), (2, "Weg und Brücke"), (5, "Beim Windrad")],
    3: [(0, "Die Leiter"), (2, "Ganz oben"), (3, "Der Start")],
}
ENDE = {1: "Das Zahnrad ist gefunden!", 2: "Das Zahnrad ist am Windrad!", 3: "Das Windrad dreht sich!"}


def lies(text):
    folgen, f = {}, None
    for zeile in text.splitlines():
        if m := re.match(r"## Folge (\d+) · (.+)", zeile):
            f = folgen[int(m[1])] = {"titel": m[2].strip(), "ablauf": [], "aufgaben": []}
        elif f is None:
            continue
        elif m := re.match(r"\*\*Szene (\d+)\*\* 🖼 `([^`]+)`", zeile):
            f["ablauf"].append({"typ": "szene", "bild": m[2], "zeilen": [], "id": f"szene{m[1]}"})
        elif m := re.match(r"- ([^:]+): (.+)", zeile):
            f["ablauf"][-1]["zeilen"].append({"sprecher": SPRECHER[m[1]], "text": m[2].strip()})
        elif m := re.match(r"▶ \*\*A(\d+)\*\* ([\d, ?]+) → \*\*(\d+)\*\* \(falsch: ([\d, ]+)\) · 🖼 `([^`]+)` · (.+)", zeile):
            zahlen = [int(x) for x in m[2].replace("?", "").split(",") if x.strip()]
            f["aufgaben"].append({"nr": int(m[1]), "folge": zahlen, "antwort": int(m[3]), "falsch": [int(x) for x in m[4].split(",")],
                                  "bild": m[5], "szene": m[6].strip()})
            f["ablauf"].append({"typ": "aufgabe", "nr": int(m[1])})
    return folgen


def aufgabe(a):
    z, ziel = a["folge"], a["antwort"]
    schritt = ziel - z[-1]
    assert all(z[i + 1] - z[i] == schritt for i in range(len(z) - 1)), a
    n, mehr = abs(schritt), schritt > 0
    letzte = z[-1]
    if n <= 2:
        gang = ", ".join(str(letzte + schritt // n * i) for i in range(n + 1)) + "."
        weg = f"{gang} {letzte} {'plus' if mehr else 'minus'} {n} sind {ziel}."
    else:
        weg = f"Zähl in {n}er-Schritten: {letzte}, {ziel}. {letzte} {'plus' if mehr else 'minus'} {n} sind {ziel}."
    return {
        "folge": z, "schritte": [schritt], "szene": a["szene"], "frage": "Welche Zahl kommt als Nächstes?",
        "hinweis": f"Schau auf die Zahlen: Von {z[0]} zu {z[1]} sind es {n} {'mehr' if mehr else 'weniger'}. "
                   f"Zähl von {letzte} noch {n} {'weiter' if mehr else 'zurück'}.",
        "weg": weg, "weitere_antworten": a["falsch"], "ergebnis": f"Die nächste Zahl ist {ziel}.", "bild": f"./bilder/{a['bild']}.webp",
    }


def bild_webp(quelle, ziel):
    with Image.open(quelle) as b:
        b = b.convert("RGB")
        if b.size != (1920, 1080):
            b = b.resize((1920, 1080), Image.LANCZOS)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        b.save(ziel, "WEBP", quality=86, method=4)


def main():
    drehbuch, bilder, ausgabe = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    folgen = lies(drehbuch.read_text(encoding="utf-8"))
    for nr, f in sorted(folgen.items()):
        ordner = ausgabe / "inhalte" / STAFFEL["kategorie"] / f"s{STAFFEL['staffel']}" / f"folge{nr}"
        ordner.mkdir(parents=True, exist_ok=True)
        szenen = [e for e in f["ablauf"] if e["typ"] == "szene"]
        titelbild, endbild = f"z1f{nr}-titel", f"z1f{nr}-ende"
        namen = {e["bild"] for e in f["ablauf"] if e["typ"] == "szene"} | {a["bild"] for a in f["aufgaben"]} | {titelbild, endbild}
        for name in sorted(namen):
            quelle = bilder / f"{name}.png"
            if not quelle.is_file():
                raise SystemExit(f"Bild fehlt: {quelle}")
            bild_webp(quelle, ordner / "bilder" / f"{name}.webp")
        for e in f["ablauf"]:
            if e["typ"] == "szene":
                e["bild"] = f"./bilder/{e['bild']}.webp"
        # Der Bildschirm vor der ersten Aufgabe ist die erste Szene; ohne eigenen Starttext bleibt die Startkarte kurz.
        start = " ".join(z["text"] for z in szenen[0]["zeilen"] if z["sprecher"] == "erzaehler")
        g = {k: v for k, v in STAFFEL.items() if k != "praefix"}
        g.update({
            "folge": nr, "titel": f"Folge {nr} · {f['titel']}", "illustrationen": False, "start": start,
            "bild_intro": f"./bilder/{titelbild}.webp",
            "kapitel": [{"ab": ab, "titel": t, "auftakt": ""} for ab, t in KAPITEL[nr]],
            "ende_titel": ENDE[nr], "ende": "", "finale_bild": f"./bilder/{endbild}.webp", "ablauf": f["ablauf"],
        })
        g["praefix"] = STAFFEL["praefix"]
        (ordner / "geschichte.json").write_text(json.dumps(g, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (ordner / "aufgaben.json").write_text(json.dumps([aufgabe(a) for a in f["aufgaben"]], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        n = sprechskript.schreibe(ordner)
        print(f"Folge {nr}: {len(f['aufgaben'])} Aufgaben, {len(szenen)} Szenen, {len(namen)} Bilder, {n} Sätze")
    # Katalog der Staffel für die Folgenauswahl
    katalog = {"stand": "2026-12-17", "kategorien": [{"id": STAFFEL["kategorie"], "titel": STAFFEL["kategorie_titel"], "begleiter": "nora",
               "staffeln": [{"nr": 1, "titel": STAFFEL["staffel_titel"], "folgen": [
                   {"nr": nr, "titel": f["titel"], "ordner": f"/inhalte/zahlen/s1/folge{nr}/", "bild": f"/inhalte/zahlen/s1/folge{nr}/bilder/z1f{nr}-titel.webp"}
                   for nr, f in sorted(folgen.items())]}]}]}
    (ausgabe / "inhalte" / "katalog.json").write_text(json.dumps(katalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
