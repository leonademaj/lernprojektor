import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
BAUER = WURZEL / "werkzeug" / "inhalt_bauen.py"
BEISPIEL = WURZEL / "beispiel" / "paket-beispiel"


def lauf(*args):
    return subprocess.run([sys.executable, str(BAUER), *args], capture_output=True, text=True)


class Paket(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.public = self.tmp / "public"
        self.public.mkdir()
        shutil.copy(WURZEL / "public" / "katalog.json", self.public / "katalog.json")
        self.paket = self.tmp / "paket"
        shutil.copytree(BEISPIEL, self.paket)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def aendere(self, f):
        datei = self.paket / "paket.json"
        daten = json.loads(datei.read_text())
        f(daten)
        datei.write_text(json.dumps(daten))

    def test_beispiel_wird_gebaut(self):
        r = lauf(str(self.paket), "--ziel", str(self.public))
        self.assertEqual(r.returncode, 0, r.stderr)
        ziel = self.public / "inhalte" / "beispiel-hafen"
        for name in ("index.html", "aufgaben.json", "geschichte.json", "narration.json", "LEHRPLAN.md"):
            self.assertTrue((ziel / name).is_file(), name)
        aufgaben = json.loads((ziel / "aufgaben.json").read_text())
        self.assertEqual(aufgaben[0]["op"], "+")
        self.assertEqual(aufgaben[0]["weitere_antworten"], [16, 18, 7])
        self.assertEqual(aufgaben[1]["folge"], [10, 20, 30])
        for a in aufgaben:
            self.assertTrue((ziel / a["bild"]).is_file(), a["bild"])
        katalog = json.loads((self.public / "katalog.json").read_text())
        eintrag = next(g for g in katalog["geschichten"] if g["id"] == "beispiel-hafen")
        self.assertEqual((eintrag["thema"], eintrag["aufgaben"], eintrag["pfad"]), ("plusminus", 2, "/inhalte/beispiel-hafen/?start=1"))
        # erneut bauen ersetzt, doppelt wird nichts
        self.assertEqual(lauf(str(self.paket), "--ziel", str(self.public)).returncode, 0)
        katalog = json.loads((self.public / "katalog.json").read_text())
        self.assertEqual(len([g for g in katalog["geschichten"] if g["id"] == "beispiel-hafen"]), 1)
        # entfernen
        self.assertEqual(lauf("--entfernen", "beispiel-hafen", "--ziel", str(self.public)).returncode, 0)
        self.assertFalse(ziel.exists())

    def test_zip_wird_gebaut(self):
        z = shutil.make_archive(str(self.tmp / "p"), "zip", self.paket)
        self.assertEqual(lauf(z, "--ziel", str(self.public)).returncode, 0)

    def test_fehler_werden_benannt_und_nichts_gebaut(self):
        def kaputt(d):
            d["aufgaben"][0]["falsch"] = [17, 18, 18]
            d["aufgaben"][1]["folge"] = [10, 20, 35]
            d["thema"] = "gibtsnicht"
            del d["aufgaben"][0]["lehrplan"]
            d["aufgaben"][0]["bild"] = "bilder/fehlt.png"
        self.aendere(kaputt)
        r = lauf(str(self.paket), "--ziel", str(self.public))
        self.assertEqual(r.returncode, 1)
        for teil in ("thema", "falsche Werte", "Folge", "lehrplan", "nicht gefunden"):
            self.assertIn(teil, r.stderr)
        self.assertFalse((self.public / "inhalte").exists())

    def test_ergebnis_ausserhalb_und_reservierte_id(self):
        def kaputt(d):
            d["id"] = "mika"
            d["aufgaben"][0].update({"a": 90, "b": 20})
        self.aendere(kaputt)
        r = lauf(str(self.paket), "--pruefen", "--ziel", str(self.public))
        self.assertEqual(r.returncode, 1)
        self.assertIn("reserviert", r.stderr)
        self.assertIn("0 und 100", r.stderr)

    def test_zahl_fehlt_im_text_ist_ein_hinweis(self):
        self.aendere(lambda d: d["aufgaben"][0].update({"szene": "Mika legt Lichtsteine in die Lampe."}))
        r = lauf(str(self.paket), "--pruefen", "--ziel", str(self.public))
        self.assertEqual(r.returncode, 0)
        self.assertIn("Hinweis", r.stdout)

    def test_pfad_aus_dem_zip_wird_abgelehnt(self):
        import zipfile
        z = self.tmp / "boese.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("../raus.txt", "x")
            f.writestr("paket.json", "{}")
        r = lauf(str(z), "--ziel", str(self.public))
        self.assertEqual(r.returncode, 1)
        self.assertIn("Unerlaubter Pfad", r.stderr)


class Katalog(unittest.TestCase):
    def test_katalog_ist_stimmig(self):
        k = json.loads((WURZEL / "public" / "katalog.json").read_text())
        themen = {t["id"] for p in k["programme"] for t in p["themengebiete"]}
        ids = [g["id"] for g in k["geschichten"]]
        self.assertEqual(len(ids), len(set(ids)))
        for g in k["geschichten"]:
            self.assertIn(g["thema"], themen)
            self.assertTrue((WURZEL / "public" / g["bild"].lstrip("/")).is_file(), g["bild"])
        pfade = json.loads((WURZEL / "lernpfade.json").read_text())
        self.assertIn("mathe2", pfade)


if __name__ == "__main__":
    unittest.main()


class AddOn(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.public = self.tmp / "public"
        self.public.mkdir()
        shutil.copy(WURZEL / "public" / "katalog.json", self.public / "katalog.json")
        self.add = self.tmp / "addon"
        for name, thema in (("eins-a", "plusminus"), ("zwei-b", "zahlen")):
            ziel = self.add / name
            shutil.copytree(BEISPIEL, ziel)
            daten = json.loads((ziel / "paket.json").read_text())
            daten["id"], daten["thema"] = name, thema
            (ziel / "paket.json").write_text(json.dumps(daten))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_mehrere_geschichten_in_einem_addon(self):
        r = lauf(str(self.add), "--ziel", str(self.public))
        self.assertEqual(r.returncode, 0, r.stderr)
        katalog = json.loads((self.public / "katalog.json").read_text())
        themen = {g["id"]: g["thema"] for g in katalog["geschichten"]}
        self.assertEqual((themen["eins-a"], themen["zwei-b"]), ("plusminus", "zahlen"))
        self.assertIn("fino", themen)  # die Basis bleibt unberührt

    def test_ein_fehler_stoppt_das_ganze_addon(self):
        datei = self.add / "zwei-b" / "paket.json"
        daten = json.loads(datei.read_text())
        daten["thema"] = "gibtsnicht"
        datei.write_text(json.dumps(daten))
        r = lauf(str(self.add), "--ziel", str(self.public))
        self.assertEqual(r.returncode, 1)
        self.assertFalse((self.public / "inhalte" / "eins-a").exists())

    def test_ersetzen_behaelt_erzeugte_sprache(self):
        lauf(str(self.add), "--ziel", str(self.public))
        audio = self.public / "inhalte" / "eins-a" / "audio-piper"
        audio.mkdir()
        (audio / "s-1.mp3").write_bytes(b"x")
        r = lauf(str(self.add), "--ziel", str(self.public))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Ersetzt", r.stdout)
        self.assertTrue((audio / "s-1.mp3").is_file())


class Vertonen(unittest.TestCase):
    def test_schluessel_passen_zur_engine(self):
        sys.path.insert(0, str(WURZEL / "werkzeug"))
        import vertonen
        narration = json.loads((WURZEL / "public" / "mika" / "narration.json").read_text())
        for satz in narration:
            self.assertEqual(vertonen.sprechtext(satz), satz, satz)
        self.assertEqual(vertonen.sprechtext("Im Boot liegen 12 + 2 = 14."), "Im Boot liegen zwölf plus zwei ergibt vierzehn.")
        self.assertEqual(vertonen.sprechtext("Es ist 1 Stein."), "Es ist eins Stein.")
        gesammelt = vertonen.sammle(WURZEL / "public" / "mika")
        self.assertTrue(set(narration) <= set(gesammelt))


class EigeneSprache(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.public = self.tmp / "public"
        self.public.mkdir()
        shutil.copy(WURZEL / "public" / "katalog.json", self.public / "katalog.json")
        self.paket = self.tmp / "paket"
        shutil.copytree(BEISPIEL, self.paket)
        (self.paket / "audio").mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def audio(self, *namen):
        for n in namen:
            (self.paket / "audio" / n).write_bytes(b"ID3")

    def test_fertige_sprache_wird_zugeordnet(self):
        self.audio("start.mp3", "aufgabe-1-szene.mp3", "aufgabe-1-hinweis.wav", "kapitel-1.mp3", "aufgabe-2-szene.mp3")
        r = lauf(str(self.paket), "--ziel", str(self.public))
        self.assertEqual(r.returncode, 0, r.stderr)
        ziel = self.public / "inhalte" / "beispiel-hafen"
        narration = json.loads((ziel / "narration.json").read_text())
        self.assertEqual(narration["Das ist ein Beispielpaket. Es zeigt, wie eine neue Geschichte aufgebaut ist."], "./audio/start.mp3")
        self.assertEqual(narration["In der Lampe liegen zwölf Lichtsteine. Mika legt fünf dazu."], "./audio/aufgabe-1-szene.mp3")
        self.assertIn("Probier’s mal so: Zähl von zwölf aus fünf weiter: dreizehn, vierzehn, fünfzehn, sechzehn, siebzehn.", narration)
        # Szene am Kapitelanfang: Auftakt und Szene laufen nacheinander
        self.assertEqual(narration["Mika bringt Lichtsteine zur Lampe. In der Lampe liegen zwölf Lichtsteine. Mika legt fünf dazu."],
                         ["./audio/kapitel-1.mp3", "./audio/aufgabe-1-szene.mp3"])
        self.assertTrue((ziel / "audio" / "start.mp3").is_file())
        self.assertFalse(json.loads((ziel / "vertonung.json").read_text())["piper"])

    def test_ohne_audio_darf_piper_ergaenzen(self):
        shutil.rmtree(self.paket / "audio")
        lauf(str(self.paket), "--ziel", str(self.public))
        self.assertTrue(json.loads((self.public / "inhalte" / "beispiel-hafen" / "vertonung.json").read_text())["piper"])

    def test_falscher_audio_name(self):
        self.audio("quatsch.mp3", "aufgabe-9-szene.mp3")
        r = lauf(str(self.paket), "--ziel", str(self.public))
        self.assertEqual(r.returncode, 1)
        self.assertIn("quatsch.mp3", r.stderr)
        self.assertIn("Aufgabe 9", r.stderr)


class FinoEpisode(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.public = self.tmp / "public"
        self.public.mkdir()
        shutil.copyfile(WURZEL / "public" / "katalog.json", self.public / "katalog.json")
        self.paket = self.tmp / "fino"
        (self.paket / "bilder").mkdir(parents=True)
        (self.paket / "audio").mkdir()
        shutil.copyfile(next((WURZEL / "public" / "fino" / "bilder").glob("B1.jpg")), self.paket / "bilder" / "ep09_b1.jpg")
        (self.paket / "audio" / "ep09_intro_01.mp3").write_bytes(b"ID3")
        aufgabe = {"faktor": 4, "anzahl": 2, "bonus": 0, "fragen": {"A": "{Anzahl} Körbe.", "B": "{anzahl} Körbe."}, "tipp": "Zähl.",
                   "loesung": "{halb} und {halb} ist {ergebnis}.", "loesungSprecher": "fino", "lob": ["Gut!"], "lobSprecher": "pip", "tier": "fischkorb"}
        self.episode = {"id": "ep09", "titel": "Testbucht", "abschnitte": [
            {"id": "intro", "typ": "story", "name": "Intro", "bild": "ep09_b1", "zeilen": [{"id": "ep09_intro_01", "sprecher": "fino", "text": "Hallo."}]},
            {"id": "h1", "typ": "hindernis", "name": "Hindernis 1 · Körbe", "bild": "ep09_b1", "zeilen": [], "aufgabe": aufgabe}]}
        self.schreibe()

    def schreibe(self):
        (self.paket / "episode_09.json").write_text(json.dumps(self.episode), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_episode_wird_eingespielt(self):
        r = lauf(str(self.tmp), "--ziel", str(self.public))
        self.assertEqual(r.returncode, 0, r.stderr)
        katalog = json.loads((self.public / "katalog.json").read_text())
        eintrag = next(g for g in katalog["geschichten"] if g["id"] == "fino-ep09")
        self.assertEqual((eintrag["pfad"], eintrag["aufgaben"], eintrag["thema"]), ("/fino/?ep=fino-ep09&start=1", 2, "einmaleins"))
        ziel = self.public / "inhalte" / "fino-ep09"
        self.assertTrue((ziel / "bilder" / "ep09_b1.jpg").is_file())
        self.assertTrue((ziel / "audio" / "ep09_intro_01.mp3").is_file())
        # zweite Lieferung ohne Audio lässt vorhandene Aufnahmen liegen
        shutil.rmtree(self.paket / "audio")
        self.assertEqual(lauf(str(self.tmp), "--ziel", str(self.public)).returncode, 0)
        self.assertTrue((ziel / "audio" / "ep09_intro_01.mp3").is_file())

    def test_fehlendes_bild_und_unbekannter_platzhalter_stoppen(self):
        self.episode["abschnitte"][1]["aufgabe"]["tipp"] = "Zähl {quatsch}."
        self.episode["abschnitte"][0]["bild"] = "gibtsnicht"
        self.schreibe()
        r = lauf(str(self.tmp), "--ziel", str(self.public))
        self.assertEqual(r.returncode, 1)
        self.assertIn("quatsch", r.stderr)
        self.assertIn("gibtsnicht", r.stderr)
        self.assertFalse((self.public / "inhalte" / "fino-ep09").exists())


class Modular(unittest.TestCase):
    def test_update_behaelt_vorhandene_sprache(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            alt, neu = tmp / "alt", tmp / "neu"
            for wurzel in (alt, neu):
                (wurzel / "inhalte" / "story").mkdir(parents=True)
            (alt / "inhalte" / "story" / "audio-piper").mkdir()
            (alt / "inhalte" / "story" / "audio-piper" / "s-1.mp3").write_bytes(b"x")
            (alt / "inhalte" / "story" / "narration.json").write_text(json.dumps({"Hallo.": "./audio-piper/s-1.mp3", "Alt.": "./audio-piper/weg.mp3"}))
            (neu / "inhalte" / "story" / "narration.json").write_text(json.dumps({"Neu.": "./audio/n.mp3"}))
            subprocess.run([sys.executable, str(WURZEL / "werkzeug" / "vertonung_uebernehmen.py"), str(alt), str(neu)], check=True, capture_output=True)
            ziel = neu / "inhalte" / "story"
            self.assertTrue((ziel / "audio-piper" / "s-1.mp3").is_file())
            narration = json.loads((ziel / "narration.json").read_text())
            self.assertEqual(narration["Hallo."], "./audio-piper/s-1.mp3")
            self.assertEqual(narration["Neu."], "./audio/n.mp3")
            self.assertNotIn("Alt.", narration)  # Datei fehlt: kein toter Eintrag
        finally:
            shutil.rmtree(tmp)

    def test_liste_zeigt_woher_der_ton_kommt(self):
        r = lauf("--liste", "--ziel", str(WURZEL / "public"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Ton: eigene Aufnahmen (Basis)", r.stdout)
        self.assertIn("Ton: Piper", r.stdout)


class Pi(unittest.TestCase):
    """Ablauf wie auf dem Pi: mehrere Pakete einzeln einspielen, auflisten, löschen, Update."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.public = self.tmp / "pi" / "public"
        shutil.copytree(WURZEL / "public", self.public, ignore=shutil.ignore_patterns("inhalte"))
        shutil.copytree(WURZEL / "public" / "inhalte", self.public / "inhalte")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def paket(self, name, mit_audio):
        ziel = self.tmp / name
        shutil.copytree(BEISPIEL, ziel)
        daten = json.loads((ziel / "paket.json").read_text())
        daten["id"] = name
        (ziel / "paket.json").write_text(json.dumps(daten))
        if mit_audio:
            (ziel / "audio").mkdir()
            (ziel / "audio" / "start.mp3").write_bytes(b"ID3")
        return ziel

    def ids(self):
        return {g["id"] for g in json.loads((self.public / "katalog.json").read_text())["geschichten"]}

    def test_einzeln_einspielen_auflisten_loeschen_update(self):
        mit, ohne = self.paket("mit-ton", True), self.paket("ohne-ton", False)
        r1 = lauf(str(mit), "--ziel", str(self.public))
        r2 = lauf(str(ohne), "--ziel", str(self.public))
        self.assertEqual((r1.returncode, r2.returncode), (0, 0), r1.stderr + r2.stderr)
        self.assertIn("VERTONEN: \n", r1.stdout + "\n")          # mit Ton: nichts zu vertonen
        self.assertIn("VERTONEN: ohne-ton", r2.stdout)           # ohne Ton: genau diese Geschichte
        liste = lauf("--liste", "--ziel", str(self.public)).stdout
        self.assertIn("eigene Aufnahmen (Paket)", next(z for z in liste.splitlines() if z.startswith("mit-ton")))
        self.assertIn("Piper", next(z for z in liste.splitlines() if z.startswith("ohne-ton")))
        basis = self.ids() - {"mit-ton", "ohne-ton"}
        # Update: neue Programmversion mit eigenem Katalog, Importe und Sprache bleiben
        neu = self.tmp / "neu" / "public"
        shutil.copytree(WURZEL / "public", neu)
        (self.public / "inhalte" / "ohne-ton" / "audio-piper").mkdir()
        (self.public / "inhalte" / "ohne-ton" / "audio-piper" / "s-1.mp3").write_bytes(b"x")
        (self.public / "inhalte" / "ohne-ton" / "narration.json").write_text(json.dumps({"Hallo.": "./audio-piper/s-1.mp3"}))
        shutil.copytree(self.public / "inhalte", neu / "inhalte", dirs_exist_ok=True)
        r = lauf("--uebernehmen", str(self.public / "katalog.json"), "--ziel", str(neu))
        self.assertEqual(r.returncode, 0, r.stderr)
        katalog = {g["id"] for g in json.loads((neu / "katalog.json").read_text())["geschichten"]}
        self.assertEqual(katalog, basis | {"mit-ton", "ohne-ton"})
        # Löschen: nur die gewählte Geschichte verschwindet
        self.assertEqual(lauf("--entfernen", "ohne-ton", "--ziel", str(neu)).returncode, 0)
        katalog = {g["id"] for g in json.loads((neu / "katalog.json").read_text())["geschichten"]}
        self.assertEqual(katalog, basis | {"mit-ton"})
        self.assertTrue((neu / "inhalte" / "mit-ton" / "index.html").is_file())
        # Basisgeschichten lassen sich nicht löschen
        self.assertEqual(lauf("--entfernen", "fino", "--ziel", str(neu)).returncode, 1)
