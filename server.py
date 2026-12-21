#!/usr/bin/env python3
"""Local web server, read-only NFC adapter and SSH control for the projector."""
import argparse
from collections import deque
from datetime import datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import select
import subprocess
import threading
import time
from urllib.parse import urlsplit
from uuid import uuid4

import pn532
import sprache

ROOT = Path(__file__).resolve().parent
PORT = 8765
CONFIG = Path("/etc/lernprojektor/cards.json")
# systemd legt das Verzeichnis an (StateDirectory); lokal liegt es neben dem Dienst.
DATEN = Path(os.environ.get("STATE_DIRECTORY") or ROOT / "daten")
MODELL = ROOT / "modell-de"
FELDER = {"modul", "runde", "ereignis", "aufgabe", "versuch", "richtig", "sekunden", "eingabe"}
MODULE_BASIS = {"mika", "muster", "fino", "einstieg", "mathe2"}
ALTE_KARTEN = {"mika": "mathe2", "fino": "mathe2", "muster": "mathe2", "einstieg": "mathe2", "demo": "mathe2"}


def module():
    """Feste Module plus alle Geschichten aus dem Katalog (auch importierte)."""
    try:
        katalog = json.loads((ROOT / "public" / "katalog.json").read_text(encoding="utf-8"))
        return MODULE_BASIS | {g["id"] for g in katalog.get("geschichten", []) if isinstance(g.get("id"), str)}
    except (OSError, ValueError):
        return MODULE_BASIS
DATEI_LOCK = threading.Lock()
COMMANDS = {*"0123456789", "ok", "delete", "repeat", "demo", "mika", "muster", "einstieg", "home"}
ANSWER = re.compile(r"answer:(?:[0-9]|[1-9][0-9]|100)")
LOCAL_HOSTS = {f"{host}:{port}" for host in ("127.0.0.1", "localhost") for port in (8765, 9876)}
AUDIO_SLOT = threading.BoundedSemaphore()
BUTTON_PINS = {5: 1, 6: 2, 13: 3, 26: 4, 16: 5}  # BCM → Taste, wenn nichts gelernt wurde
TASTEN = Path("/etc/lernprojektor/tasten.json")  # gelernte Verkabelung (install.sh --tasten)
UID_PATTERN = re.compile(r"[0-9A-F]{8,20}")
PATHS = json.loads((ROOT / "lernpfade.json").read_text())


def lese_json(pfad):
    try:
        wert = json.loads(pfad.read_text())
    except (FileNotFoundError, ValueError):
        return {}
    return wert if isinstance(wert, dict) else {}


def schreibe_json(name, wert):
    DATEN.mkdir(parents=True, exist_ok=True)
    temporary = DATEN / (name + ".tmp")
    temporary.write_text(json.dumps(wert))
    temporary.replace(DATEN / name)


def tasten_pins():
    gelernt = {}
    for taste, gpio in lese_json(TASTEN).items():
        if taste in {"1", "2", "3", "4", "5"} and type(gpio) is int and 4 <= gpio <= 27:
            gelernt[gpio] = int(taste)
    # Nicht gelernte Tasten behalten ihren Standardpin, solange er frei ist.
    for gpio, taste in BUTTON_PINS.items():
        if taste not in gelernt.values() and gpio not in gelernt:
            gelernt[gpio] = taste
    return gelernt


def lese_katalog():
    try:
        return json.loads((ROOT / "public" / "katalog.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def reihen():
    """Geschichten-Reihen aus dem Katalog: Fino, Leuchtturm, Werkstattfest … (Folgen und Episoden zählen zur Reihe)."""
    alle = {}
    for g in lese_katalog().get("geschichten", []):
        if isinstance(g.get("id"), str):
            alle.setdefault(re.sub(r"-(?:s\d+-f\d+|ep\d+)$", "", g["id"]), []).append(g)
    return alle


def reihe_geschichte(prefix):
    """Nächste Folge einer Reihe: die erste, die noch keine drei Sterne hat, sonst die erste."""
    folgen = sorted(reihen().get(prefix, []), key=lambda g: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", g["id"])])
    if not folgen:
        return None
    sterne = lese_sterne()
    for g in folgen:
        e = sterne.get(g["id"])
        if stufe_von(e) < 3:
            return g
    return folgen[0]


def karten_aus(roh):
    """Wort-Antworten der Spielseite prüfen: bis 4 Karten mit Nummer 1 bis 4 und kurzen Aussprachen aus Buchstaben."""
    if not isinstance(roh, list) or not 1 <= len(roh) <= 4:
        return None
    karten = []
    for karte in roh:
        if not isinstance(karte, dict) or set(karte) != {"nummer", "formen"}:
            return None
        nummer, formen = karte["nummer"], karte["formen"]
        if type(nummer) is not int or not 1 <= nummer <= 4 or not isinstance(formen, list) or not 1 <= len(formen) <= 3:
            return None
        if not all(isinstance(f, str) and sprache.WORT_MUSTER.match(f) for f in formen):
            return None
        karten.append((nummer, formen))
    return karten


def zuordnung_gueltig(modul):
    if modul is None:
        return True
    if not isinstance(modul, str):
        return False
    if modul in PATHS:
        return True
    art, _, wert = modul.partition(":")
    katalog = lese_katalog()
    if art == "thema":
        return any(t.get("id") == wert for p in katalog.get("programme", []) for t in p.get("themengebiete", []))
    if art == "reihe":
        return wert in reihen()
    if art == "programm":
        return any(p.get("id") == wert for p in katalog.get("programme", []))
    return any(g.get("id") == modul for g in katalog.get("geschichten", []))


def thema_programm(thema):
    """Programm, zu dem ein Themengebiet gehört (Mathe 2. Klasse, Deutsch 2. Klasse …)."""
    for p in lese_katalog().get("programme", []):
        if any(t.get("id") == thema for t in p.get("themengebiete", [])):
            return p.get("id")
    return "mathe2"


def ziel_von(modul):
    """(url, thema, art) für eine Zuordnung. Art: "fach", "story" oder "pfad"."""
    if modul in PATHS:
        return PATHS[modul], None, "pfad"
    art, _, wert = modul.partition(":")
    if art == "thema":
        prog = thema_programm(wert)
        return (f"/mathe/?thema={wert}" if prog == "mathe2" else f"/mathe/?programm={prog}&thema={wert}"), wert, "fach"
    if art == "programm":
        return f"/mathe/?programm={wert}&thema=", wert, "programm"
    g = reihe_geschichte(wert) if art == "reihe" else next((x for x in lese_katalog().get("geschichten", []) if x.get("id") == modul), None)
    if g:
        return g.get("pfad") or f"/inhalte/{g['id']}/?start=1", g.get("thema"), "story"
    return None, None, "pfad"


def karten_schluessel(uid, platz):
    """Dieselbe Figur darf an jedem Leser etwas anderes starten: Leser 1 speichert unter der UID, Leser 2 unter „2:UID“."""
    return f"2:{uid}" if platz == 2 else uid


def karten_ziel(uid_fach, uid_story):
    """Was die aufgestellten Figuren starten: Fach-Figur (Leser 1) wählt das Themengebiet, mit Story-Figur (Leser 2) startet die Story."""
    alle = card_config()
    fach = ziel_von(alle[uid_fach]) if uid_fach in alle else None
    modul2 = alle.get(karten_schluessel(uid_story, 2)) if uid_story else None
    if modul2 is None and uid_story and not str(alle.get(uid_story, "")).startswith("thema:"):
        modul2 = alle.get(uid_story)   # ältere Zuordnung ohne Leser-Angabe
    story = ziel_von(modul2) if modul2 else None
    if story and story[2] == "programm":
        # Story-Figur (Leser 2) = Programm (Mathe 2. Klasse), Themen-Figur (Leser 1) = Themengebiet darin.
        if fach and fach[1]:
            if thema_programm(fach[1]) != story[1]:
                return story[0]   # Themengebiet gehört zu einem anderen Programm: Themengebiete des Programms zeigen
            return f"/mathe/?programm={story[1]}&thema={fach[1]}"
        return story[0] if not fach else fach[0]
    if fach and story and story[2] == "story":
        # Passt die Story nicht zum Fach, bleibt es beim Fach.
        return story[0] if fach[1] in (None, story[1]) else fach[0]
    if fach:
        return fach[0]
    return story[0] if story else None   # Story-Figur allein startet die Story


def card_config():
    # Zuordnungen von der Erwachsenenseite gehen den per Befehl angelegten vor.
    alle = {**lese_json(CONFIG), **lese_json(DATEN / "karten.json")}
    return {uid: ALTE_KARTEN.get(pfad, pfad) for uid, pfad in alle.items() if pfad}


SPRECHZEIT = 15  # Sekunden Zuhören nach Druck auf Weiß
EINSTELLUNGEN = {
    "lautstaerke": (int, range(10, 101), 100),
    "eingabe": (str, ("tasten", "mikro"), "tasten"),    # Wie antwortet das Kind?
    "sprechen": (str, ("taste", "dauer"), "taste"),     # Mikrofon: Weiß halten oder immer offen
    "untertitel": (str, ("aus", "an"), "aus"),          # Erzähl- und Rückmeldetexte im Bild
}


def einstellungen():
    gespeichert = lese_json(DATEN / "einstellungen.json")
    return {name: gespeichert[name] if type(gespeichert.get(name)) is art and gespeichert[name] in erlaubt else standard
            for name, (art, erlaubt, standard) in EINSTELLUNGEN.items()}


def lautstaerke():
    return einstellungen()["lautstaerke"]


class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.boot = uuid4().hex
        self.reader = "waiting"
        self.leser = None  # Art des gefundenen Lesers
        self.card = None
        self.card_id = 0
        self.uids = {1: None, 2: None}   # Leser 1 (Fach-Figur), Leser 2 (Story-Figur)
        self.reader2 = "waiting"
        self.leser2 = None
        self._schluessel = None
        self.gpio = "unavailable"
        self.last_button = None
        self.last_press = float("-inf")
        self.commands = deque(maxlen=32)
        self.command_id = 0
        self.ohr = None
        self.ptt_start, self.ptt_bis = 0.0, 0.0   # Zuhörfenster nach Druck auf Weiß
        self.offen = None        # (Befehle, Zeitpunkt): was gerade gesagt werden dürfte

    def mikro_mit_taste(self):
        e = einstellungen()
        return e["eingabe"] == "mikro" and e["sprechen"] == "taste"

    def taste_runter(self, nummer):
        """Taste gedrückt. Im Mikrofon-Modus startet Weiß bei offener Aufgabe das Zuhören für 15 Sekunden."""
        offen = self.offen
        aufgabe_offen = bool(offen and not offen[2] and time.monotonic() - offen[1] < 8)
        if nummer == 5 and self.mikro_mit_taste() and aufgabe_offen:
            self.ptt_start = time.monotonic()
            self.ptt_bis = self.ptt_start + SPRECHZEIT
            if self.ohr is not None:
                self.ohr.hoere(offen[0], bis=self.ptt_bis)
            return
        self.push(f"button:{nummer}", button=nummer)

    def taste_hoch(self, nummer):
        """Loslassen ändert nichts: das Zuhören läuft 15 Sekunden oder bis zur Antwort."""

    @property
    def ptt(self):
        """Das Zuhören nach Weiß läuft noch (nicht abgelaufen, noch keine Antwort)."""
        if time.monotonic() >= self.ptt_bis:
            return False
        v = self.ohr.verstanden if self.ohr is not None else None
        return not (v and v[2] >= self.ptt_start)

    def hoeren(self, befehle, ruhe=False):
        """Die Spielseite meldet, was gerade gesagt werden dürfte (alle paar Sekunden)."""
        e = einstellungen()
        ruhe = ruhe or befehle is sprache.START   # Start- und Einstellungsseite: Weiß bleibt eine Taste
        self.offen = (befehle, time.monotonic(), ruhe) if befehle else None
        if self.ohr is None:
            return
        if e["eingabe"] != "mikro" or not befehle:
            self.ohr.stopp()
        elif ruhe and e["sprechen"] == "taste":
            self.ohr.stopp()      # Auf dem Startbildschirm ist Weiß eine Taste, nicht die Sprechtaste
        elif e["sprechen"] == "dauer":
            self.ohr.hoere(befehle)
        elif self.ptt:
            self.ohr.hoere(befehle, bis=self.ptt_bis)
        else:
            self.ohr.stopp()

    def scan(self, reader, uid=None, platz=1):
        with self.lock:
            if platz == 2:
                self.reader2 = reader
            else:
                self.reader = reader
            self.uids[platz] = uid
            schluessel = (self.uids[1], self.uids[2])
            if schluessel == self._schluessel:
                return
            if not any(schluessel):
                self._schluessel, self.card = None, None
                return
            self._schluessel = schluessel
            self.card_id += 1
            alle = card_config()
            self.card = {"id": self.card_id, "uid": schluessel[0] or schluessel[1], "uids": list(schluessel),
                         "url": karten_ziel(*schluessel),
                         "offen": [{"platz": p, "uid": u} for p, u in ((1, schluessel[0]), (2, schluessel[1]))
                                   if u and karten_schluessel(u, p) not in alle
                                   and not (p == 2 and u in alle and not str(alle[u]).startswith("thema:"))]}

    def push(self, command, *, button=None):
        # Ein Tastendruck beendet das Zuhören, damit nur einmal gewertet wird.
        if button is not None and self.ohr is not None:
            self.ohr.stopp()
        with self.lock:
            now = time.monotonic()
            if button is not None:
                # Two button edges close together must not use up both tries.
                if now - self.last_press < 0.18:
                    return
                self.last_press = now
                self.last_button = button
            self.command_id += 1
            self.commands.append((now, self.command_id, command))

    def status(self):
        e = einstellungen()
        with self.lock:
            return {
                "boot": self.boot,
                "reader": self.reader,
                "leser": self.leser,
                "reader2": self.reader2,
                "leser2": self.leser2,
                "card": self.card,
                "gpio": self.gpio,
                "lastButton": self.last_button,
                "sprache": self.ohr is not None,
                "hoert": self.ohr is not None and self.ohr.hoert,
                "eingabe": e["eingabe"],
                "sprechen": e["sprechen"],
                "untertitel": e["untertitel"],
                "ptt": self.ptt,
                "sprechbereit": bool(self.offen and not self.offen[2] and time.monotonic() - self.offen[1] < 8),
                "mikrofonFehler": self.ohr is not None and self.ohr.gestoert_bis > 0,
                "verstanden": self.verstanden(),
                "lautstaerke": e["lautstaerke"],
                "commandId": self.command_id,
                "commands": [[seq, cmd] for at, seq, cmd in self.commands
                             if time.monotonic() - at < 4],
            }

    def verstanden(self):
        zuletzt = self.ohr and self.ohr.verstanden
        if zuletzt and time.monotonic() - zuletzt[2] < 3:
            return {"id": zuletzt[0], "text": zuletzt[1]}
        return None


def lese_stand():
    return lese_json(DATEN / "stand.json")


def stufe_von(e):
    """Sterne einer Geschichte: Modell 2 (Sonderrunde): durchgespielt = 2, mit Sonderaufgaben = 3; sonst nach Genauigkeit."""
    if not isinstance(e, dict) or not e.get("von"):
        return 0
    if e.get("modell") == 2:
        return 3 if e.get("sonder") else 2
    anteil = e.get("beste", 0) / e["von"]
    return 3 if anteil >= 0.9 else 2 if anteil >= 0.6 else 1


def lese_sterne():
    return lese_json(DATEN / "sterne.json")


def speichere_sterne(daten):
    """Sternenbuch: pro Geschichte bester Stand und Anzahl Durchläufe. Keine Namen, nur Zahlen.
    {"modul", "sonder": true} meldet die geschaffte Sonderrunde (dritter Stern, Modell 2)."""
    modul = daten.get("modul")
    if modul not in module():
        return False
    if daten.get("sonder") is True:
        if set(daten) != {"modul", "sonder"}:
            return False
        with DATEI_LOCK:
            alle = lese_sterne()
            alt = alle.get(modul) if isinstance(alle.get(modul), dict) else {}
            alle[modul] = {**alt, "modell": 2, "sonder": True, "zeit": int(time.time())}
            alle[modul].setdefault("beste", 0)
            alle[modul].setdefault("von", 1)
            schreibe_json("sterne.json", alle)
        return True
    sterne, von, modell = daten.get("sterne"), daten.get("von"), daten.get("modell")
    if set(daten) - {"modul", "sterne", "von", "modell"} or modell not in (None, 2):
        return False
    if not all(type(x) is int for x in (sterne, von)) or not 1 <= von <= 200 or not 0 <= sterne <= von:
        return False
    with DATEI_LOCK:
        alle = lese_sterne()
        alt = alle.get(modul) if isinstance(alle.get(modul), dict) else {}
        neu = {"beste": max(sterne, alt.get("beste", 0)) if alt.get("von") == von else sterne,
               "von": von, "mal": alt.get("mal", 0) + 1, "zeit": int(time.time())}
        if modell == 2:
            neu["modell"] = 2
            if alt.get("sonder"):
                neu["sonder"] = True
        alle[modul] = neu
        schreibe_json("sterne.json", alle)
    return True


def lese_protokoll():
    eintraege = []
    try:
        for zeile in (DATEN / "protokoll.jsonl").read_text().splitlines():
            try:
                eintraege.append(json.loads(zeile))
            except ValueError:
                pass  # halbe Zeile nach dem Ausschalten
    except FileNotFoundError:
        pass
    return eintraege


def speichere_stand(daten):
    modul, stand = daten.get("modul"), daten.get("stand")
    if modul not in module() or not (stand is None or isinstance(stand, dict)):
        return False
    with DATEI_LOCK:
        alle = lese_stand()
        if stand is None:
            alle.pop(modul, None)
        else:
            alle[modul] = stand
        schreibe_json("stand.json", alle)
    return True


def ordne_karte(uid, modul, platz=1):
    with DATEI_LOCK:
        schreibe_json("karten.json", {**lese_json(DATEN / "karten.json"), karten_schluessel(uid, platz): modul})


def schreibe_protokoll(daten):
    with DATEI_LOCK:
        DATEN.mkdir(parents=True, exist_ok=True)
        if daten == {"loeschen": True}:
            (DATEN / "protokoll.jsonl").unlink(missing_ok=True)
            return True
        if daten.get("modul") not in module() or not set(daten) <= FELDER:
            return False
        eintrag = {"zeit": datetime.now().astimezone().isoformat(timespec="seconds"), **daten}
        with (DATEN / "protokoll.jsonl").open("a") as datei:
            datei.write(json.dumps(eintrag) + "\n")
    return True


def merke_luecke(daten):
    """Ein gesprochener Satz hatte keine Aufnahme. vertonen.py holt sie beim nächsten Lauf nach."""
    text, modul = daten.get("text"), daten.get("modul")
    if (set(daten) != {"text", "modul"} or not isinstance(text, str) or not 3 <= len(text) <= 300
            or modul not in module()):
        return False
    with DATEI_LOCK:
        DATEN.mkdir(parents=True, exist_ok=True)
        datei = DATEN / "fehlt.jsonl"
        if datei.exists() and datei.stat().st_size > 400_000:
            return True
        zeile = json.dumps({"modul": modul, "text": text}, ensure_ascii=False)
        if datei.exists() and zeile in datei.read_text(encoding="utf-8").splitlines():
            return True
        with datei.open("a", encoding="utf-8") as ziel:
            ziel.write(zeile + "\n")
    return True


def open_rp1(lgpio):
    # The RP1 may have different gpiochip numbers depending on the Pi OS kernel.
    for path in sorted(Path("/dev").glob("gpiochip[0-9]*")):
        try:
            handle = lgpio.gpiochip_open(int(path.name.removeprefix("gpiochip")))
        except lgpio.error:
            continue
        try:
            label = lgpio.gpio_get_chip_info(handle)[3]
            if isinstance(label, bytes):
                label = label.decode()
            if label.split("@")[0] == "pinctrl-rp1":
                return handle
        except lgpio.error:
            pass
        lgpio.gpiochip_close(handle)
    raise RuntimeError("RP1-GPIO-Chip nicht verfügbar")


def setup_buttons(state):
    model = Path("/proc/device-tree/model")
    if not model.is_file() or b"Raspberry Pi 5" not in model.read_bytes():
        return None

    handle = None
    callbacks = []
    try:
        import lgpio

        pins = tasten_pins()

        def pressed(_chip, gpio, level, _timestamp):
            number = pins[gpio]
            if level == 0:
                state.taste_runter(number)
            elif level == 1:
                state.taste_hoch(number)

        handle = open_rp1(lgpio)
        for pin in pins:
            lgpio.gpio_claim_alert(handle, pin, lgpio.BOTH_EDGES, lgpio.SET_PULL_UP)
            lgpio.gpio_set_debounce_micros(handle, pin, 50_000)
        for pin in pins:
            callbacks.append(lgpio.callback(handle, pin, lgpio.BOTH_EDGES, pressed))
        state.gpio = "ready"
        belegung = ", ".join(f"{taste}={gpio}" for gpio, taste in sorted(pins.items(), key=lambda p: p[1]))
        print(f"GPIO-Tasten bereit: {belegung} (BCM)", flush=True)
        return handle, callbacks
    except Exception as error:
        for callback in callbacks:
            callback.cancel()
        if handle is not None:
            lgpio.gpiochip_close(handle)
        state.gpio = "error"
        print(f"GPIO-Tasten: {error}", flush=True)
        return None


def lese_pn532(state, leser, pause=0.25, platz=1):
    """PN532 abfragen, bis er mehrmals hintereinander nicht mehr antwortet."""
    if platz == 2:
        state.leser2 = "PN532 (I2C)"
    else:
        state.leser = "PN532 (I2C)"
    fehlt = fehler = 0
    while fehler < 5:
        try:
            uid = leser.uid()
            fehler = 0
        except OSError as error:
            fehler += 1
            print(f"NFC: {error}", flush=True)
            time.sleep(pause)
            continue
        if uid and UID_PATTERN.fullmatch(uid):
            fehlt = 0
            state.scan("ready", uid, platz)
        else:
            fehlt += 1
            # Ein einzelner Aussetzer zählt nicht als "Karte weg".
            if fehlt >= 3 or state.uids[platz] is None:
                state.scan("ready", None, platz)
        time.sleep(pause)
    state.scan("error", None, platz)


def watch_zweiter_leser(state):
    """Zweiter PN532 an einem eigenen I2C-Bus (Story-Figur). Fehlt er, läuft alles mit dem ersten Leser weiter."""
    naechste_suche = 0
    while True:
        if time.monotonic() >= naechste_suche:
            naechste_suche = time.monotonic() + 3
            gefunden = pn532.oeffne_zweiten()
            if gefunden is not None:
                modul, geraet = gefunden
                print(f"NFC: zweiter PN532 an {geraet} bereit", flush=True)
                try:
                    lese_pn532(state, modul, platz=2)
                finally:
                    modul.bus.close()
            state.leser2 = None
            state.scan("waiting", None, 2)
        time.sleep(0.35)


def lese_usb(state, reader_filter):
    """Ein Abfrageschritt für einen USB-Leser (PC/SC)."""
    try:
        from smartcard.System import readers
        from smartcard.Exceptions import CardConnectionException, NoCardException
    except ImportError:
        return False
    connection = None
    try:
        available = [r for r in readers() if reader_filter.lower() in str(r).lower()]
        if not available:
            return False
        state.leser = "USB"
        connection = available[0].createConnection()
        try:
            connection.connect()
            data, sw1, sw2 = connection.transmit([0xFF, 0xCA, 0, 0, 0])
            uid = bytes(data).hex().upper()
            if (sw1, sw2) == (0x90, 0) and UID_PATTERN.fullmatch(uid):
                state.scan("ready", uid)
            else:
                state.scan("unsupported")
        except NoCardException:
            state.scan("ready")
        except CardConnectionException:
            # Some drivers return a connection error while the RF field is empty.
            state.scan("ready")
    except Exception as error:
        if state.status()["reader"] != "error":
            print(f"NFC: {error}", flush=True)
        state.scan("error")
    finally:
        if connection is not None:
            try:
                connection.disconnect()
            except CardConnectionException:
                pass
    return True


def watch_reader(state, reader_filter):
    naechste_suche = 0
    while True:
        if time.monotonic() >= naechste_suche:
            naechste_suche = time.monotonic() + 3
            modul = pn532.oeffne()
            if modul is not None:
                print("NFC: PN532 am I2C-Bus bereit", flush=True)
                try:
                    lese_pn532(state, modul)
                finally:
                    modul.bus.close()
        if not lese_usb(state, reader_filter):
            state.leser = None
            state.scan("waiting")
        time.sleep(0.35)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, state, **kwargs):
        self.state = state
        super().__init__(*args, directory=str(ROOT / "public"), **kwargs)

    def end_headers(self):
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; "
                         "base-uri 'none'; form-action 'none'")
        microphone = "(self)" if urlsplit(self.path).path == "/steuerung.html" else "()"
        self.send_header("Permissions-Policy", f"microphone={microphone}, camera=(), geolocation=()")
        self.send_header("Referrer-Policy", "no-referrer")
        # Nach einem Update darf Chromium keine alten Spieldateien weiterverwenden.
        path = urlsplit(self.path).path
        if not path.startswith("/api/") and path != "/projektor-modus.js":
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def json_reply(self, value):
        data = json.dumps(value).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/projektor-modus.js":
            data = b"window.projektorLokal = true;\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        elif path == "/api/status":
            self.json_reply(self.state.status())
        elif path in ("/api/protokoll", "/api/stand", "/api/sterne"):
            self.json_reply(lese_protokoll() if path == "/api/protokoll" else lese_stand() if path == "/api/stand" else lese_sterne())
        elif path == "/api/karten":
            self.json_reply(card_config())
        elif path == "/api/reihen":
            self.json_reply([{"id": k, "titel": (v[0].get("untertitel") or v[0]["titel"]).split(" · ")[0], "thema": v[0].get("thema")}
                             for k, v in reihen().items()])
        elif path == "/api/audio":
            self.stream_audio()
        else:
            super().do_GET()

    def stream_audio(self):
        if self.headers.get("Host") not in LOCAL_HOSTS or self.headers.get("Sec-Fetch-Site") not in (None, "same-origin"):
            self.send_error(403)
            return
        if not (ROOT / "mac-audio").is_file() or not AUDIO_SLOT.acquire(blocking=False):
            self.send_error(503)
            return
        audio = None
        try:
            pulse = f"unix:/run/user/{os.getuid()}/pulse/native"
            audio = subprocess.Popen(
                ["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "pulse",
                 "-server", pulse, "-i", "lernprojektor.monitor", "-ac", "1",
                 "-codec:a", "libmp3lame", "-b:a", "64k", "-write_xing", "0",
                 "-id3v2_version", "0", "-flush_packets", "1", "-f", "mp3", "pipe:1"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            )
            fd = audio.stdout.fileno()
            first = os.read(fd, 4096) if select.select([fd], [], [], 5)[0] else b""
            if not first:
                self.send_error(503)
                return
            self.connection.settimeout(8)
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(first)
            while select.select([fd], [], [], 8)[0]:
                chunk = os.read(fd, 4096)
                if not chunk:
                    break
                self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass
        except FileNotFoundError:
            self.send_error(503)
        finally:
            if audio is not None:
                audio.kill()
                audio.wait()
                audio.stdout.close()
            AUDIO_SLOT.release()

    def do_POST(self):
        if self.path not in tuple(f"/api/{name}" for name in ("input", "protokoll", "stand", "sterne", "hoeren", "karte", "einstellungen", "fehlt")):
            self.send_error(404)
            return
        origin = self.headers.get("Origin")
        host = self.headers.get("Host")
        size = self.headers.get("Content-Length", "")
        limit = 64 if self.path == "/api/input" else 400
        if (host not in LOCAL_HOSTS or origin != f"http://{host}"
                or self.headers.get("Content-Type") != "application/json"
                or not size.isdecimal() or not 1 <= int(size) <= limit):
            self.send_error(400)
            return
        try:
            daten = json.loads(self.rfile.read(int(size)))
        except ValueError:
            daten = None
        if not isinstance(daten, dict) or not self.verarbeite(daten):
            self.send_error(400)
            return
        self.json_reply({"ok": True})

    def verarbeite(self, daten):
        if self.path == "/api/fehlt":
            return merke_luecke(daten)
        if self.path == "/api/protokoll":
            return schreibe_protokoll(daten)
        if self.path == "/api/stand":
            return speichere_stand(daten)
        if self.path == "/api/sterne":
            return speichere_sterne(daten)
        if self.path == "/api/hoeren":
            zahlen = daten.get("zahlen")
            karten = karten_aus(daten.get("auswahl")) if set(daten) == {"auswahl"} else None
            if daten == {"start": True}:
                befehle = sprache.START
            elif karten:
                befehle = sprache.auswahl(karten)
            elif (isinstance(zahlen, list) and len(zahlen) <= 4
                    and all(type(z) is int and 0 <= z <= 100 for z in zahlen)):
                befehle = sprache.aufgabe(zahlen)
            else:
                return False
            self.state.hoeren(befehle, ruhe=zahlen == [])
            return True
        if self.path == "/api/karte":
            # Nur eine gerade aufliegende Karte lässt sich ändern.
            karte, modul = self.state.status()["card"], daten.get("modul")
            platz = daten.get("platz", 1)
            if set(daten) - {"modul", "uid", "platz"} or not {"modul", "uid"} <= set(daten) or platz not in (1, 2) \
                    or not karte or karte["uids"][platz - 1] != daten["uid"]:
                return False
            if not zuordnung_gueltig(modul):
                return False
            ordne_karte(daten["uid"], modul, platz)
            return True
        if self.path == "/api/einstellungen":
            if not daten or any(name not in EINSTELLUNGEN or type(wert) is not EINSTELLUNGEN[name][0]
                                or wert not in EINSTELLUNGEN[name][1] for name, wert in daten.items()):
                return False
            with DATEI_LOCK:
                schreibe_json("einstellungen.json", {**lese_json(DATEN / "einstellungen.json"), **daten})
            return True
        command = daten.get("command")
        if not isinstance(command, str) or (command not in COMMANDS and not ANSWER.fullmatch(command)):
            return False
        self.state.push(command)
        return True

    def log_message(self, fmt, *args):
        if self.path not in ("/api/status", "/api/hoeren", "/api/protokoll", "/api/stand", "/api/sterne", "/api/reihen"):
            super().log_message(fmt, *args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", default="", help="Optionaler Name oder Namensbestandteil des PC/SC-Readers")
    parser.add_argument("--bind-card", nargs=2, metavar=("UID", "LERNPFAD"))
    # Simuliert eine aufgelegte Karte für den lokalen Entwicklungstest.
    parser.add_argument("--test-card")
    args = parser.parse_args()
    if args.bind_card:
        uid, path = args.bind_card
        uid = uid.replace(":", "").replace(" ", "").upper()
        if not UID_PATTERN.fullmatch(uid) or len(uid) % 2:
            parser.error("UID in Hexadezimalform eingeben")
        if path not in PATHS:
            parser.error(f"Lernpfad wählen ({', '.join(PATHS)})")
        cards = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
        cards[uid] = path
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        temporary = CONFIG.with_suffix(".tmp")
        temporary.write_text(json.dumps(cards, indent=2) + "\n")
        temporary.replace(CONFIG)
        print(f"{uid} → {path}")
        return
    state = State()
    if args.test_card:
        uid = args.test_card.upper()
        if not UID_PATTERN.fullmatch(uid):
            parser.error("Test-UID in Hexadezimalform eingeben")
        state.scan("ready", uid)
    else:
        threading.Thread(target=watch_reader, args=(state, args.reader), daemon=True).start()
        threading.Thread(target=watch_zweiter_leser, args=(state,), daemon=True).start()
    gpio_buttons = setup_buttons(state)
    if MODELL.is_dir():
        try:
            state.ohr = sprache.Ohr(state.push, sprache.vosk_erkenner(MODELL))
            print("Sprachantworten bereit (offline)", flush=True)
        except Exception as error:
            print(f"Sprache: {error}", flush=True)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Handler, state=state))
    print(f"Lernprojektor läuft auf http://127.0.0.1:{PORT}", flush=True)
    try:
        server.serve_forever()
    finally:
        if gpio_buttons is not None:
            import lgpio
            handle, callbacks = gpio_buttons
            for callback in callbacks:
                callback.cancel()
            lgpio.gpiochip_close(handle)


if __name__ == "__main__":
    main()
