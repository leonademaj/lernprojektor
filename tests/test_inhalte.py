"""Inhaltsprüfung: Antwortauswahl und vorhandene Medien."""
import json
import unittest
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "public"


def lies(pfad):
    return json.loads((PUBLIC / pfad).read_text())


def loesung(aufgabe):
    if aufgabe.get("typ") == "zahl":
        return aufgabe["loesung"]
    if "folge" in aufgabe:
        folge, schritte = aufgabe["folge"], aufgabe["schritte"]
        return folge[-1] + schritte[(len(folge) - 1) % len(schritte)]
    a, b = aufgabe["a"], aufgabe["b"]
    return a + b if aufgabe["op"] == "+" else a - b


FOLGEN = sorted(f"inhalte/{p.name}" for p in (PUBLIC / "inhalte").glob("*-s*-f*") if (p / "geschichte.json").is_file())
MODULE = ("mika", *FOLGEN)


class Inhalte(unittest.TestCase):
    def test_eine_loesung_drei_falsche(self):
        for modul in MODULE:
            for nummer, aufgabe in enumerate(lies(f"{modul}/aufgaben.json"), 1):
                with self.subTest(modul=modul, aufgabe=nummer):
                    if aufgabe.get("typ") == "auswahl":
                        # Wort-Antworten: 2 bis 4 Optionen in fester Reihenfolge, die Lösung ist eine davon
                        self.assertIn(aufgabe["loesung"], aufgabe["optionen"])
                        self.assertTrue(2 <= len(aufgabe["optionen"]) <= 4)
                        self.assertEqual(len(set(aufgabe["optionen"])), len(aufgabe["optionen"]))
                        continue
                    richtig = loesung(aufgabe)
                    falsche = set(aufgabe["weitere_antworten"]) - {richtig}
                    if aufgabe.get("typ") == "zahl":
                        falsche = set(aufgabe["weitere_antworten"])
                        self.assertGreaterEqual(len(falsche), 2)
                        self.assertNotIn(richtig, falsche)
                        continue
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


class FolgeEinspielen(unittest.TestCase):
    """Eine einzelne Staffel-Folge als Zip einspielen: Katalog, Ton bleibt, Fehler stoppen alles."""

    def test_einzelne_folge(self):
        import shutil, subprocess, sys, tempfile
        quelle = PUBLIC / "inhalte" / "leuchtturm-s1-f2"
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            public = tmp / "public"
            shutil.copytree(PUBLIC, public, ignore=shutil.ignore_patterns("*.mp3", "*.wav", "*.ogg", "audio*"))
            paket = tmp / "z" / "inhalte" / "plusminus" / "s1" / "folge2"
            shutil.copytree(quelle, paket, ignore=shutil.ignore_patterns("index.html", "narration.json", "LEHRPLAN.md", "audio*"))
            alt = public / "inhalte" / "leuchtturm-s1-f2"
            (alt / "audio-piper").mkdir(exist_ok=True)
            (alt / "audio-piper" / "a.wav").write_bytes(b"x")
            (alt / "narration.json").write_text('{"k": "audio-piper/a.wav"}', encoding="utf-8")
            bauer = [sys.executable, str(PUBLIC.parent / "werkzeug" / "inhalt_bauen.py"), str(tmp / "z"), "--ziel", str(public)]
            fehlt = next((paket / "bilder").iterdir())
            fehlt.rename(tmp / "weg.webp")
            schlecht = subprocess.run(bauer, capture_output=True, text=True)
            self.assertEqual(schlecht.returncode, 1, schlecht.stdout)
            self.assertIn("Bild fehlt", schlecht.stderr)
            (tmp / "weg.webp").rename(fehlt)
            gut = subprocess.run(bauer, capture_output=True, text=True)
            self.assertEqual(gut.returncode, 0, gut.stderr)
            self.assertIn("VERTONEN: leuchtturm-s1-f2", gut.stdout)
            self.assertTrue((alt / "audio-piper" / "a.wav").is_file())
            self.assertEqual(json.loads((alt / "narration.json").read_text(encoding="utf-8")), {"k": "audio-piper/a.wav"})
            katalog = json.loads((public / "katalog.json").read_text(encoding="utf-8"))["geschichten"]
            eintrag = next(g for g in katalog if g["id"] == "leuchtturm-s1-f2")
            self.assertEqual(eintrag["quelle"], "paket")
            self.assertEqual(json.loads((alt / "geschichte.json").read_text(encoding="utf-8"))["naechste"], "/inhalte/leuchtturm-s1-f3/?start=1")

    def test_folge_fuer_deutsch(self):
        import shutil, subprocess, sys, tempfile
        quelle = PUBLIC / "inhalte" / "leuchtturm-s1-f2"
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            public = tmp / "public"
            shutil.copytree(PUBLIC, public, ignore=shutil.ignore_patterns("*.mp3", "*.wav", "*.ogg", "audio*"))
            paket = tmp / "z" / "inhalte" / "lesen" / "s1" / "folge1"
            shutil.copytree(quelle, paket, ignore=shutil.ignore_patterns("index.html", "narration.json", "LEHRPLAN.md", "audio*"))
            g = json.loads((paket / "geschichte.json").read_text(encoding="utf-8"))
            g.update({"programm": "deutsch2", "kategorie": "lesen", "praefix": "pip", "folge": 1})
            g.pop("naechste", None)
            (paket / "geschichte.json").write_text(json.dumps(g), encoding="utf-8")
            bauer = [sys.executable, str(PUBLIC.parent / "werkzeug" / "inhalt_bauen.py"), str(tmp / "z"), "--ziel", str(public)]
            erg = subprocess.run(bauer, capture_output=True, text=True)
            self.assertEqual(erg.returncode, 0, erg.stderr)
            eintrag = next(x for x in json.loads((public / "katalog.json").read_text(encoding="utf-8"))["geschichten"] if x["id"] == "pip-s1-f1")
            self.assertEqual((eintrag["programm"], eintrag["thema"]), ("deutsch2", "lesen"))
            self.assertIn('data-heim="/mathe/?programm=deutsch2"', (public / "inhalte" / "pip-s1-f1" / "index.html").read_text(encoding="utf-8"))
            g["kategorie"] = "plusminus"
            (paket / "geschichte.json").write_text(json.dumps(g), encoding="utf-8")
            erg = subprocess.run(bauer, capture_output=True, text=True)
            self.assertEqual(erg.returncode, 1)
            self.assertIn("gibt es in deutsch2 nicht", erg.stderr)


if __name__ == "__main__":
    unittest.main()


class Massbild(unittest.TestCase):
    def test_zerlegung_in_muenzen_und_scheine(self):
        import shutil, subprocess
        if not shutil.which("node"):
            self.skipTest("Node fehlt")
        code = ("import {zerlege} from './public/mika/massbild.mjs';"
                "const f=(b,e)=>zerlege(b,e).map(s=>s.wert).join('+');"
                "console.log([f(30,'Euro'),f(9,'Euro'),f(75,'Cent'),f(100,'Cent'),f(16,'Euro')].join(' '))")
        ergebnis = subprocess.run(["node", "--input-type=module", "-e", code], cwd=Path(__file__).resolve().parent.parent,
                                  capture_output=True, text=True)
        self.assertEqual(ergebnis.stdout.strip(), "20+10 5+2+2 50+20+5 1 10+5+1")


class Sonderrunde(unittest.TestCase):
    """Leuchtturm: je Folge zehn Sonderaufgaben (sonder.json) mit stimmenden Lösungen."""

    def test_zehn_aufgaben_je_folge(self):
        import json
        from pathlib import Path
        for f in (1, 2, 3):
            ordner = Path(__file__).resolve().parent.parent / "public" / "inhalte" / f"leuchtturm-s1-f{f}"
            daten = json.loads((ordner / "sonder.json").read_text(encoding="utf-8"))
            self.assertEqual(len(daten["aufgaben"]), 10)
            for t in daten["aufgaben"]:
                ergebnis = t["a"] - t["b"] if t["op"] == "−" else t["a"] + t["b"]
                self.assertNotIn(ergebnis, t["weitere_antworten"])
                self.assertEqual(len(set(t["weitere_antworten"])), 3)
                self.assertTrue(0 <= ergebnis <= 30)
                self.assertTrue((ordner.parent.parent / t["bild"].lstrip("/")).is_file(), t["bild"])


class SonderrundeAlleStaffeln(unittest.TestCase):
    """Werkstattfest, Waldmarkt, Flaschenpost: je Folge zehn Sonderaufgaben mit genau einer richtigen Lösung."""

    def test_zehn_aufgaben_mit_loesung(self):
        for staffel in ("werkstattfest", "waldmarkt", "flaschenpost"):
            for f in (1, 2, 3):
                modul = f"inhalte/{staffel}-s1-f{f}"
                daten = lies(f"{modul}/sonder.json")
                self.assertEqual(len(daten["aufgaben"]), 10, modul)
                for nr, t in enumerate(daten["aufgaben"], 1):
                    wo = f"{modul} Sonderaufgabe {nr}"
                    self.assertEqual(t["szene"], "", wo)
                    self.assertTrue((PUBLIC / t["bild"].lstrip("/")).is_file(), wo)
                    if t.get("typ") == "auswahl":
                        self.assertIn(t["loesung"], t["optionen"], wo)
                        self.assertEqual(len(set(t["optionen"])), len(t["optionen"]), wo)
                    elif t.get("typ") == "zahl":
                        self.assertNotIn(t["loesung"], t["weitere_antworten"], wo)
                    else:
                        richtig = loesung(t)
                        self.assertNotIn(richtig, t["weitere_antworten"], wo)
                        self.assertEqual(len(set(t["weitere_antworten"])), 3, wo)
                        self.assertGreaterEqual(richtig, 0, wo)
