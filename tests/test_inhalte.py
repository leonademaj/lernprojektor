"""Inhaltsprüfung: Antwortauswahl und vorhandene Medien."""
import json
import unittest
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "public"


def lies(pfad):
    return json.loads((PUBLIC / pfad).read_text())


def loesung(aufgabe):
    if "folge" in aufgabe:
        folge, schritte = aufgabe["folge"], aufgabe["schritte"]
        return folge[-1] + schritte[(len(folge) - 1) % len(schritte)]
    a, b = aufgabe["a"], aufgabe["b"]
    return a + b if aufgabe["op"] == "+" else a - b


FOLGEN = sorted(f"inhalte/{p.name}" for p in (PUBLIC / "inhalte").glob("*-s*-f*") if (p / "geschichte.json").is_file())
MODULE = ("mika", "muster", *FOLGEN)


class Inhalte(unittest.TestCase):
    def test_eine_loesung_drei_falsche(self):
        for modul in MODULE:
            for nummer, aufgabe in enumerate(lies(f"{modul}/aufgaben.json"), 1):
                with self.subTest(modul=modul, aufgabe=nummer):
                    richtig = loesung(aufgabe)
                    falsche = set(aufgabe["weitere_antworten"]) - {richtig}
                    self.assertEqual(len(falsche), 3)
                    self.assertTrue(all(0 <= wert <= 100 for wert in falsche | {richtig}))
                    for feld in ("szene", "frage", "hinweis", "weg", "ergebnis"):
                        self.assertTrue(aufgabe[feld].strip(), feld)

    def test_alle_dateien_vorhanden(self):
        def pfade(wert):
            if isinstance(wert, dict):
                for teil in wert.values():
                    yield from pfade(teil)
            elif isinstance(wert, list):
                for teil in wert:
                    yield from pfade(teil)
            elif isinstance(wert, str) and wert.endswith((".mp3", ".webp", ".png", ".jpg", ".mp4", ".webm", ".svg")):
                yield wert

        for modul in MODULE:
            for datei in ("aufgaben.json", "geschichte.json", "narration.json"):
                for pfad in pfade(lies(f"{modul}/{datei}")):
                    with self.subTest(modul=modul, datei=datei, pfad=pfad):
                        ziel = PUBLIC / pfad.lstrip("/") if pfad.startswith("/") else PUBLIC / modul / pfad
                        self.assertTrue(ziel.is_file())


class Ablauf(unittest.TestCase):
    """Erzählszenen: jede Aufgabe kommt genau einmal vor, Bilder und Sprecher stimmen, die nächste Folge ist verlinkt."""

    def test_ablauf(self):
        self.assertGreaterEqual(len(FOLGEN), 6)
        for modul in FOLGEN:
            with self.subTest(modul=modul):
                g, aufgaben = lies(f"{modul}/geschichte.json"), lies(f"{modul}/aufgaben.json")
                ablauf = g["ablauf"]
                self.assertEqual([e["nr"] for e in ablauf if e["typ"] == "aufgabe"], list(range(1, len(aufgaben) + 1)))
                self.assertEqual(ablauf[-1]["typ"], "szene")  # jede Folge endet mit einer Szene
                for e in ablauf:
                    if e["typ"] != "szene":
                        continue
                    self.assertTrue((PUBLIC / modul / e["bild"]).is_file(), e["bild"])
                    self.assertTrue(e["zeilen"])
                    for zeile in e["zeilen"]:
                        self.assertIn(zeile["sprecher"], g["stimmen"])
                        self.assertTrue(zeile["text"].rstrip().endswith((".", "!", "?")), zeile["text"])
                self.assertTrue((PUBLIC / modul / g["bild_intro"]).is_file())
                self.assertTrue((PUBLIC / modul / g["finale_bild"]).is_file())

    def test_naechste_folge(self):
        for modul in FOLGEN:
            g = lies(f"{modul}/geschichte.json")
            vorhanden = f"inhalte/{modul.split('/')[1].rsplit('-f', 1)[0]}-f{g['folge'] + 1}"
            with self.subTest(modul=modul):
                if vorhanden in FOLGEN:
                    self.assertEqual(g["naechste"], f"/{vorhanden}/?start=1")
                else:
                    self.assertNotIn("naechste", g)

    def test_sprechskript_deckt_alle_zeilen(self):
        import csv, sys
        sys.path.insert(0, str(PUBLIC.parent / "werkzeug"))
        from vertonen import sprechtext
        for modul in FOLGEN:
            skript = {zeile["text"] for zeile in csv.DictReader((PUBLIC / modul / "sprechskript.csv").open(encoding="utf-8"), delimiter=";")}
            for e in lies(f"{modul}/geschichte.json")["ablauf"]:
                for zeile in e.get("zeilen", []):
                    with self.subTest(modul=modul, text=zeile["text"][:30]):
                        self.assertIn(sprechtext(zeile["text"]), skript)


if __name__ == "__main__":
    unittest.main()
