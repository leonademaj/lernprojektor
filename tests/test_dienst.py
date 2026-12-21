"""Schnittstellen des Pi-Dienstes und Sprachlogik. Aufruf: python3 -m unittest discover tests"""
import json
import queue
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pn532  # noqa: E402
import server  # noqa: E402
import sprache  # noqa: E402
import tasten  # noqa: E402

STUMM = [sys.executable, "-c",
         "import sys,time\nwhile True:\n sys.stdout.buffer.write(bytes(4000)); sys.stdout.flush(); time.sleep(0.05)"]


class Leise(server.Handler):
    def log_message(self, *args):
        pass


class Dienst(unittest.TestCase):
    def setUp(self):
        ordner = tempfile.TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        server.DATEN = Path(ordner.name)
        self.state = server.State()
        http = ThreadingHTTPServer(("127.0.0.1", 0), partial(Leise, state=self.state))
        self.host = f"127.0.0.1:{http.server_port}"
        alt = server.LOCAL_HOSTS
        server.LOCAL_HOSTS = {self.host}
        self.addCleanup(setattr, server, "LOCAL_HOSTS", alt)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)

    def sende(self, pfad, daten, origin=None):
        anfrage = Request(f"http://{self.host}{pfad}", json.dumps(daten).encode(),
                          {"Content-Type": "application/json", "Origin": origin or f"http://{self.host}"})
        try:
            with urlopen(anfrage) as antwort:
                return antwort.status
        except HTTPError as fehler:
            return fehler.code

    def hole(self, pfad):
        with urlopen(f"http://{self.host}{pfad}") as antwort:
            return json.load(antwort)

    def test_protokoll(self):
        eintrag = {"modul": "mika", "runde": "abc", "ereignis": "antwort", "richtig": True}
        self.assertEqual(self.sende("/api/protokoll", eintrag), 200)
        self.assertEqual(self.sende("/api/protokoll", {**eintrag, "name": "Kind"}), 400)
        self.assertEqual(self.sende("/api/protokoll", {**eintrag, "modul": "x"}), 400)
        self.assertEqual(self.sende("/api/protokoll", eintrag, origin="http://fremd.example"), 400)
        gelesen = self.hole("/api/protokoll")
        self.assertEqual(len(gelesen), 1)
        self.assertIn("zeit", gelesen[0])
        with (server.DATEN / "protokoll.jsonl").open("a") as datei:
            datei.write('{"halb')
        self.assertEqual(len(self.hole("/api/protokoll")), 1)
        self.assertEqual(self.sende("/api/protokoll", {"loeschen": True}), 200)
        self.assertEqual(self.hole("/api/protokoll"), [])

    def test_sonderrunde_dritter_stern(self):
        # Modell 2: Durchspielen gibt zwei Sterne, erst die Sonderrunde den dritten
        modul = "leuchtturm-s1-f1"
        self.assertEqual(self.sende("/api/sterne", {"modul": modul, "sterne": 1, "von": 6, "modell": 2}), 200)
        self.assertEqual(server.stufe_von(self.hole("/api/sterne")[modul]), 2)
        self.assertEqual(self.sende("/api/sterne", {"modul": modul, "sonder": True}), 200)
        self.assertEqual(server.stufe_von(self.hole("/api/sterne")[modul]), 3)
        # erneutes Durchspielen nimmt den dritten Stern nicht weg
        self.assertEqual(self.sende("/api/sterne", {"modul": modul, "sterne": 6, "von": 6, "modell": 2}), 200)
        self.assertEqual(server.stufe_von(self.hole("/api/sterne")[modul]), 3)
        self.assertEqual(self.sende("/api/sterne", {"modul": modul, "sonder": True, "sterne": 1}), 400)
        self.assertEqual(self.sende("/api/sterne", {"modul": modul, "sterne": 1, "von": 6, "modell": 3}), 400)
        # altes Modell (Fino): nach Genauigkeit
        self.assertEqual(server.stufe_von({"beste": 9, "von": 10}), 3)
        self.assertEqual(server.stufe_von({"beste": 3, "von": 10}), 1)

    def test_sternenbuch(self):
        self.assertEqual(self.sende("/api/sterne", {"modul": "fino", "sterne": 5, "von": 10}), 200)
        self.assertEqual(self.sende("/api/sterne", {"modul": "fino", "sterne": 3, "von": 10}), 200)  # schlechter: bleibt bei 5
        e = self.hole("/api/sterne")["fino"]
        self.assertEqual((e["beste"], e["von"], e["mal"]), (5, 10, 2))
        self.assertEqual(self.sende("/api/sterne", {"modul": "fino", "sterne": 11, "von": 10}), 400)
        self.assertEqual(self.sende("/api/sterne", {"modul": "../x", "sterne": 1, "von": 2}), 400)
        self.assertEqual(self.sende("/api/sterne", {"modul": "fino", "sterne": 1, "von": 2, "name": "x"}), 400)

    def test_spielstand(self):
        self.assertEqual(self.sende("/api/stand", {"modul": "fino", "stand": {"nr": 2}}), 200)
        self.assertEqual(self.hole("/api/stand"), {"fino": {"nr": 2}})
        self.assertEqual(self.sende("/api/stand", {"modul": "../x", "stand": {}}), 400)
        self.assertEqual(self.sende("/api/stand", {"modul": "fino", "stand": None}), 200)
        self.assertEqual(self.hole("/api/stand"), {})

    def test_eingaben(self):
        self.assertEqual(self.sende("/api/input", {"command": "answer:14"}), 200)
        self.assertEqual(self.sende("/api/input", {"command": "sprache:14"}), 400)
        self.assertEqual(self.sende("/api/hoeren", {"zahlen": [1, 2, 3, 4]}), 200)
        self.assertEqual(self.sende("/api/hoeren", {"zahlen": [101]}), 400)
        self.assertEqual(self.sende("/api/hoeren", {"zahlen": ["1"]}), 400)
        self.assertFalse(self.hole("/api/status")["sprache"])


    def test_karte_zuordnen(self):
        alt = server.CONFIG
        server.CONFIG = server.DATEN / "vorgabe.json"
        self.addCleanup(setattr, server, "CONFIG", alt)
        server.CONFIG.write_text(json.dumps({"AAAAAAA1": "mika"}))
        self.assertEqual(self.sende("/api/karte", {"uid": "AAAAAAA1", "modul": "fino"}), 400)  # liegt nicht auf
        self.state.scan("ready", "AAAAAAA1")
        self.assertEqual(self.sende("/api/karte", {"uid": "BBBBBBBB", "modul": "fino"}), 400)
        self.assertEqual(self.sende("/api/karte", {"uid": "AAAAAAA1", "modul": "x"}), 400)
        self.assertEqual(self.sende("/api/karte", {"uid": "AAAAAAA1", "modul": ["fino"]}), 400)
        self.assertEqual(self.sende("/api/karte", {"uid": "AAAAAAA1", "modul": "mathe2"}), 200)
        self.assertEqual(self.hole("/api/karten"), {"AAAAAAA1": "mathe2"})  # alte Zuordnungen führen jetzt ins Mathe-Menü
        # Wirkt beim nächsten Auflegen, die liegende Karte startet nichts.
        self.assertEqual(self.state.card["url"], "/mathe/")  # Mathe-Menü, auch für alte Zuordnungen
        self.state.scan("ready")
        self.state.scan("ready", "AAAAAAA1")
        self.assertEqual(self.state.card["url"], "/mathe/")
        self.assertEqual(self.sende("/api/karte", {"uid": "AAAAAAA1", "modul": None}), 200)
        self.assertEqual(self.hole("/api/karten"), {})

    def test_zwei_leser(self):
        alt = server.CONFIG
        server.CONFIG = server.DATEN / "vorgabe.json"
        self.addCleanup(setattr, server, "CONFIG", alt)
        server.CONFIG.write_text("{}")
        # Themen-Figur allein (Leser 1)
        self.state.scan("ready", "THEMA001", 1)
        self.state.scan("ready", None, 2)
        self.assertEqual([o["platz"] for o in self.state.card["offen"]], [1])
        self.assertEqual(self.sende("/api/karte", {"uid": "THEMA001", "modul": "thema:plusminus"}), 200)
        self.assertEqual(self.sende("/api/karte", {"uid": "THEMA001", "modul": "thema:gibtsnicht"}), 400)
        self.state.scan("ready", None, 1)
        self.state.scan("ready", "THEMA001", 1)
        self.assertEqual(self.state.card["url"], "/mathe/?thema=plusminus")
        self.assertEqual(self.state.card["offen"], [])
        # Story-Figur (Leser 2) = Mathe 2. Klasse
        self.state.scan("ready", "STORY001", 2)
        self.assertEqual(self.state.card["uids"], ["THEMA001", "STORY001"])
        self.assertEqual([o["uid"] for o in self.state.card["offen"]], ["STORY001"])
        self.assertEqual(self.sende("/api/karte", {"uid": "STORY001", "modul": "programm:mathe2", "platz": 2}), 200)
        self.assertEqual(self.sende("/api/karte", {"uid": "STORY001", "modul": "programm:nix", "platz": 2}), 400)
        self.state.scan("ready", None, 2)
        self.state.scan("ready", "STORY001", 2)
        # Beide: Themengebiet im Programm
        self.assertEqual(self.state.card["url"], "/mathe/?programm=mathe2&thema=plusminus")
        # Story-Figur allein: Themengebiete von Mathe 2. Klasse
        self.state.scan("ready", None, 1)
        self.assertEqual(self.state.card["url"], "/mathe/?programm=mathe2&thema=")
        # Anderes Themengebiet
        self.state.scan("ready", "THEMA001", 1)
        self.assertEqual(self.sende("/api/karte", {"uid": "THEMA001", "modul": "thema:einmaleins"}), 200)
        self.state.scan("ready", None, 1)
        self.state.scan("ready", "THEMA001", 1)
        self.assertEqual(self.state.card["url"], "/mathe/?programm=mathe2&thema=einmaleins")
        # Deutsch: Themen-Figur Sprache untersuchen allein, mit Pip und mit Fino
        self.state.scan("ready", None, 1)
        self.state.scan("ready", "LOTTI001", 1)
        self.assertEqual(self.sende("/api/karte", {"uid": "LOTTI001", "modul": "thema:sprache"}), 200)
        self.state.scan("ready", None, 1)
        self.state.scan("ready", None, 2)
        self.state.scan("ready", "LOTTI001", 1)
        self.assertEqual(self.state.card["url"], "/mathe/?programm=deutsch2&thema=sprache")   # allein
        self.state.scan("ready", "PIP00001", 2)
        self.assertEqual(self.sende("/api/karte", {"uid": "PIP00001", "modul": "programm:deutsch2", "platz": 2}), 200)
        self.state.scan("ready", None, 2)
        self.state.scan("ready", "PIP00001", 2)
        self.assertEqual(self.state.card["url"], "/mathe/?programm=deutsch2&thema=sprache")   # mit Pip
        self.state.scan("ready", None, 2)
        self.state.scan("ready", "STORY001", 2)
        self.assertEqual(self.state.card["url"], "/mathe/?programm=mathe2&thema=")   # Fino + Sprache: Themengebiete von Mathe
        # Dieselbe Figur (Pip) an beiden Lesern: Leser 1 = Einmaleins, Leser 2 = Deutsch
        self.state.scan("ready", None, 1)
        self.state.scan("ready", None, 2)
        self.state.scan("ready", "PIPPIP01", 1)
        self.assertEqual([o["platz"] for o in self.state.card["offen"]], [1])
        self.assertEqual(self.sende("/api/karte", {"uid": "PIPPIP01", "modul": "thema:einmaleins", "platz": 1}), 200)
        self.assertEqual(self.sende("/api/karte", {"uid": "PIPPIP01", "modul": "thema:einmaleins", "platz": 2}), 400)  # liegt dort nicht
        self.state.scan("ready", None, 1)
        self.state.scan("ready", "PIPPIP01", 2)
        self.assertEqual([o["platz"] for o in self.state.card["offen"]], [2])   # an Leser 2 noch offen
        self.assertEqual(self.sende("/api/karte", {"uid": "PIPPIP01", "modul": "programm:deutsch2", "platz": 2}), 200)
        self.state.scan("ready", None, 2)
        self.state.scan("ready", "PIPPIP01", 1)
        self.assertEqual(self.state.card["url"], "/mathe/?thema=einmaleins")
        self.state.scan("ready", None, 1)
        self.state.scan("ready", "PIPPIP01", 2)
        self.assertEqual(self.state.card["url"], "/mathe/?programm=deutsch2&thema=")
        # Beide abgenommen: keine Karte
        self.state.scan("ready", None, 1)
        self.state.scan("ready", None, 2)
        self.assertIsNone(self.state.card)
        self.assertEqual(self.state.status()["reader2"], "ready")

    def test_zweiter_bus(self):
        namen = {"i2c-1": "bcm2835 (i2c@7e804000)", "i2c-13": "107d508200.i2c", "i2c-3": "i2c3",
                 "i2c-14": "107d508280.i2c hdmi ddc"}
        pfade = [f"/sys/class/i2c-dev/{n}" for n in namen]
        def lesen(pfad, *a, **k):
            return mock.mock_open(read_data=namen[pfad.split("/")[-2]])()
        with mock.patch("glob.glob", return_value=pfade), mock.patch("builtins.open", side_effect=lesen):
            self.assertEqual(pn532.weitere_geraete(), ["/dev/i2c-3", "/dev/i2c-13"])

    def test_lautstaerke(self):
        self.assertEqual(self.hole("/api/status")["lautstaerke"], 100)
        self.assertEqual(self.sende("/api/einstellungen", {"lautstaerke": 60}), 200)
        self.assertEqual(self.hole("/api/status")["lautstaerke"], 60)
        for falsch in (0, 101, "60", True):
            self.assertEqual(self.sende("/api/einstellungen", {"lautstaerke": falsch}), 400)

    def test_zuhoeren_am_start(self):
        self.assertEqual(self.sende("/api/hoeren", {"start": True}), 200)
        self.assertEqual(sprache.START["fino"], "mathe")
        self.assertEqual(sprache.aufgabe([14])["hauptmenü"], "home")
        self.assertEqual(sprache.aufgabe([]), {})
        # Alle Zahlen werden gehört, nicht nur die angebotenen Antworten.
        offen = sprache.aufgabe([14, 20])
        self.assertEqual(offen["siebenundachtzig"], "sprache:87")
        self.assertEqual(offen["null"], "sprache:0")
        self.assertEqual(offen["hundert"], "sprache:100")
        self.assertEqual(offen["einhundert"], "sprache:100")
        self.assertEqual(len([b for b in offen.values() if b.startswith("sprache:")]), 102)


class Tasten(unittest.TestCase):
    def lerne(self, *folgen):
        druecke = queue.Queue()
        offen = list(folgen)
        # Jede Aufforderung "Drücke jetzt" löst die nächsten simulierten Tastendrücke aus.
        def melde(text):
            if "Drücke jetzt" in text and offen:
                for gpio in offen.pop(0):
                    druecke.put(gpio)
        alt = tasten.melde
        tasten.melde = melde
        self.addCleanup(setattr, tasten, "melde", alt)
        return tasten.lerne(druecke, wartezeit=0.05, ruhe=0)

    def test_lernt_beliebige_pins_und_ignoriert_doppelte(self):
        self.assertEqual(self.lerne([20], [20, 21], [12], [26], [16]),
                         {1: 20, 2: 21, 3: 12, 4: 26, 5: 16})

    def test_fehlende_taste_behaelt_standard(self):
        self.assertEqual(self.lerne([20], [], [13], [26], [16]), {1: 20, 3: 13, 4: 26, 5: 16})
        with tempfile.TemporaryDirectory() as ordner:
            datei = Path(ordner) / "tasten.json"
            datei.write_text(json.dumps({"1": 20, "3": 13, "9": 4, "4": "x"}))
            alt = server.TASTEN
            server.TASTEN = datei
            self.addCleanup(setattr, server, "TASTEN", alt)
            self.assertEqual(server.tasten_pins(), {20: 1, 13: 3, 6: 2, 26: 4, 16: 5})
            datei.unlink()
            self.assertEqual(server.tasten_pins(), server.BUTTON_PINS)


class Chip:
    """Nachgebildeter PN532 am I2C-Bus: prüft die Befehlsrahmen und antwortet wie im Handbuch."""

    def __init__(self, karten=()):
        self.karten = list(karten)
        self.wartend = []
        self.befehle = []

    def write(self, daten):
        assert daten[:3] == b"\x00\x00\xff" and (daten[3] + daten[4]) & 0xFF == 0
        inhalt = daten[5:5 + daten[3]]
        assert inhalt[0] == 0xD4 and sum(daten[5:6 + daten[3]]) & 0xFF == 0
        code = inhalt[1]
        self.befehle.append(bytes(inhalt[1:]))
        antwort = {0x14: b"", 0x32: b"", 0x02: b"\x32\x01\x06\x07"}.get(code)
        if code == 0x4A:
            uid = self.karten.pop(0) if self.karten else None
            antwort = b"\x00" if uid is None else bytes([1, 1, 0, 4, 8, len(uid) // 2]) + bytes.fromhex(uid)
        self.wartend = [pn532.QUITTUNG, pn532.rahmen([0xD5, code + 1, *antwort])]

    def read(self, anzahl):
        if anzahl == 1:
            return b"\x01"
        return (b"\x01" + self.wartend.pop(0)).ljust(anzahl, b"\x00")[:anzahl]


class Kartenleser(unittest.TestCase):
    def test_rahmen_wie_im_handbuch(self):
        # GetFirmwareVersion aus dem NXP-Handbuch
        self.assertEqual(pn532.rahmen([0xD4, 0x02]), bytes.fromhex("0000ff02fed4022a00"))

    def test_kennung_lesen(self):
        chip = Chip(["04A1B2C3", None, "04112233445566"])
        leser = pn532.PN532(chip)
        self.assertEqual(leser.starte(), "PN532 1.6")
        self.assertEqual([leser.uid(), leser.uid(), leser.uid()], ["04A1B2C3", None, "04112233445566"])
        self.assertEqual(chip.befehle[-1], bytes([0x32, 0x01, 0x00]))

    def test_liegende_karte_startet_einmal(self):
        karte = "04A1B2C3"
        folge = [karte, karte, None, karte, None, None, None, karte]
        gesehen = []

        class Leser:
            def uid(self):
                if not folge:
                    raise OSError("Ende")
                gesehen.append(state.card and state.card["id"])
                return folge.pop(0)

        state = server.State()
        server.lese_pn532(state, Leser(), pause=0)
        # Ein einzelner Aussetzer bleibt dieselbe Karte, erst längeres Fehlen zählt als neu aufgelegt.
        self.assertEqual(gesehen, [None, 1, 1, 1, 1, 1, 1, None])
        self.assertEqual(state.card_id, 2)
        self.assertEqual(state.reader, "error")


class Sprache(unittest.TestCase):
    def test_usb_mikrofon_wird_gefunden(self):
        self.assertEqual(sprache.usb_mikrofon("Karte 2: Device [USB PnP Sound Device], Gerät 0: USB Audio [USB Audio]\n"), "plughw:2,0")
        self.assertEqual(sprache.usb_mikrofon("card 0: vc4 [vc4-hdmi], device 0\ncard 3: Mic [USB Microphone], device 0: USB Audio"), "plughw:3,0")
        self.assertIsNone(sprache.usb_mikrofon(""))

    def ohr(self, text, **optionen):
        befehle = []

        class Erkenner:
            def __init__(self, woerter):
                self.woerter = woerter

            def AcceptWaveform(self, block):
                return bool(text)

            def Result(self):
                return json.dumps({"text": text[0]})

        ohr = sprache.Ohr(befehle.append, Erkenner, aufnahme=STUMM, **optionen)
        self.addCleanup(ohr.stopp)
        return ohr, befehle

    def warte(self, bedingung):
        ende = time.monotonic() + 3
        while not bedingung() and time.monotonic() < ende:
            time.sleep(0.02)
        return bedingung()

    def test_zahlwoerter(self):
        self.assertEqual([sprache.zahlwort(z) for z in (0, 12, 20, 21, 30, 47, 100)],
                         ["null", "zwölf", "zwanzig", "einundzwanzig", "dreißig", "siebenundvierzig", "hundert"])

    def test_erkannte_zahl_einmal(self):
        ohr, befehle = self.ohr(["vierzehn"])
        ohr.hoere(sprache.aufgabe([10, 14]))
        self.assertTrue(self.warte(lambda: befehle))
        time.sleep(0.3)
        self.assertEqual(befehle, ["sprache:14"])
        self.assertEqual(ohr.verstanden[1], "14")
        self.assertFalse(ohr.hoert)

    def test_andere_zahl_wird_gemeldet(self):
        # Auch eine Zahl, die nicht als Antwort angeboten wird, kommt an; die Spielseite wertet sie als falsch.
        ohr, befehle = self.ohr(["fünfzehn"])
        ohr.hoere(sprache.aufgabe([10, 14]))
        self.assertTrue(self.warte(lambda: befehle))
        self.assertEqual(befehle, ["sprache:15"])

    def test_unbekanntes_wort_zaehlt_nicht(self):
        ohr, befehle = self.ohr(["banane"])
        ohr.hoere(sprache.aufgabe([10, 14]))
        time.sleep(0.4)
        self.assertEqual(befehle, [])
        self.assertTrue(ohr.hoert)

    def test_taste_beendet_zuhoeren(self):
        text = []
        ohr, befehle = self.ohr(text)
        state = server.State()
        state.ohr = ohr
        ohr.hoere(sprache.aufgabe([14]))
        state.push("button:1", button=1)
        text.append("vierzehn")
        time.sleep(0.4)
        self.assertEqual(befehle, [])
        self.assertFalse(ohr.hoert)

    def test_weiss_startet_zuhoeren_15_sekunden(self):
        """Mikrofon-Modus mit Weiß: ohne Druck wird nicht gehört, nach Druck 15 Sekunden, nach Antwort Stopp."""
        text = []
        ohr, befehle = self.ohr(text)
        state = server.State()
        state.ohr = ohr
        with tempfile.TemporaryDirectory() as ordner, mock.patch.object(server, "DATEN", Path(ordner)):
            server.schreibe_json("einstellungen.json", {"eingabe": "mikro", "sprechen": "taste"})
            state.hoeren(sprache.aufgabe([14]))
            self.assertFalse(ohr.hoert)                       # nicht gedrückt: kein Zuhören
            state.taste_runter(5)
            self.assertTrue(self.warte(lambda: ohr.hoert))    # gedrückt: hört zu
            self.assertEqual(len(state.commands), 0)  # Weiß öffnet kein Menü
            text.append("vierzehn")
            self.assertTrue(self.warte(lambda: befehle == ["sprache:14"]))
            state.taste_hoch(5)                               # Loslassen ändert nichts
            self.assertTrue(self.warte(lambda: not ohr.hoert))  # Antwort erkannt: Mikrofon aus
            self.assertFalse(state.ptt)
            state.hoeren(sprache.aufgabe([14]))               # Meldung der Seite startet nichts neu
            self.assertFalse(ohr.hoert)
            state.taste_runter(5)                             # neuer Druck: wieder 15 Sekunden
            self.assertTrue(state.ptt)
            self.assertTrue(self.warte(lambda: ohr.hoert))
            with mock.patch.object(server.time, "monotonic", return_value=time.monotonic() + 16):
                self.assertFalse(state.ptt)                   # nach 15 Sekunden vorbei
            server.schreibe_json("einstellungen.json", {"eingabe": "tasten"})
            state.hoeren(sprache.aufgabe([14]))
            self.assertFalse(ohr.hoert)                       # Tasten-Modus: Mikrofon bleibt aus
            state.taste_runter(5)
            self.assertEqual(state.commands[-1][2], "button:5")   # Weiß ist wieder das Menü

    def test_einstellungen_nur_gueltige_werte(self):
        with tempfile.TemporaryDirectory() as ordner, mock.patch.object(server, "DATEN", Path(ordner)):
            self.assertEqual(server.einstellungen(), {"lautstaerke": 100, "eingabe": "tasten", "sprechen": "taste", "untertitel": "aus"})
            server.schreibe_json("einstellungen.json", {"lautstaerke": 7, "eingabe": "mikro", "sprechen": "x"})
            self.assertEqual(server.einstellungen(), {"lautstaerke": 100, "eingabe": "mikro", "sprechen": "taste", "untertitel": "aus"})
            server.schreibe_json("einstellungen.json", {"untertitel": "an"})
            self.assertEqual(server.einstellungen()["untertitel"], "an")

    def test_ohne_meldung_endet_es(self):
        ohr, _ = self.ohr([], dauer=0.3)
        ohr.hoere(sprache.aufgabe([14]))
        for _ in range(5):
            time.sleep(0.15)
            ohr.hoere(sprache.aufgabe([14]))
        self.assertTrue(ohr.hoert)
        self.assertEqual(ohr.durchgang, 1)
        self.assertTrue(self.warte(lambda: not ohr.hoert))

    def test_fehlendes_mikrofon(self):
        ohr = sprache.Ohr(lambda befehl: None, lambda woerter: None, aufnahme=[sys.executable, "-c", ""])
        ohr.hoere(sprache.aufgabe([14]))
        self.assertTrue(self.warte(lambda: ohr.gestoert_bis > 0 and not ohr.hoert))
        ohr.hoere(sprache.aufgabe([14]))
        self.assertFalse(ohr.hoert)


if __name__ == "__main__":
    unittest.main()


class WortAntworten(unittest.TestCase):
    def test_karten_aus_und_befehle(self):
        karten = server.karten_aus([{"nummer": 1, "formen": ["der"]}, {"nummer": 2, "formen": ["die"]}, {"nummer": 3, "formen": ["das"]}])
        befehle = server.sprache.auswahl(karten)
        self.assertEqual((befehle["der"], befehle["die"], befehle["das"]), ("sprache:1", "sprache:2", "sprache:3"))
        self.assertEqual(befehle["dreieck"], "sprache:1")
        self.assertIsNone(server.karten_aus([{"nummer": 1, "formen": ["x;y"]}]))
        self.assertIsNone(server.karten_aus([{"nummer": 9, "formen": ["der"]}]))
        self.assertIsNone(server.karten_aus([]))
