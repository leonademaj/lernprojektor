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


class Inhalte(unittest.TestCase):
    def test_eine_loesung_drei_falsche(self):
        for modul in ("mika", "muster", "inhalte/leuchtturm-s1-f1", "inhalte/leuchtturm-s1-f2", "inhalte/leuchtturm-s1-f3"):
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

        for modul in ("mika", "muster", "inhalte/leuchtturm-s1-f1", "inhalte/leuchtturm-s1-f2", "inhalte/leuchtturm-s1-f3"):
            for datei in ("aufgaben.json", "geschichte.json", "narration.json"):
                for pfad in pfade(lies(f"{modul}/{datei}")):
                    with self.subTest(modul=modul, datei=datei, pfad=pfad):
                        ziel = PUBLIC / pfad.lstrip("/") if pfad.startswith("/") else PUBLIC / modul / pfad
                        self.assertTrue(ziel.is_file())


if __name__ == "__main__":
    unittest.main()
