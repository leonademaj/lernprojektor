"""Offline-Sprachantworten auf dem Pi: Mikrofon über arecord, Erkennung mit Vosk.

Gehört wird nur auf dem Startbildschirm (Namen oder Farben der Abenteuer) und
während eine Aufgabe auf die Antwort wartet (die sichtbaren Zahlen,
"wiederholen", "hauptmenü"). Alles andere ändert nichts. Es wird nichts
gespeichert und nichts ins Netz übertragen.
"""
import json
import os
import re
import subprocess
import threading
import time

AUFNAHME = ["arecord", "-q", "-t", "raw", "-f", "S16_LE", "-r", "16000", "-c", "1"]


def usb_mikrofon(ausgabe=None):
    """ALSA-Gerät des USB-Mikrofons (z. B. "plughw:2,0") oder None.

    Das Mikrofon ist nicht immer die Standardkarte des Pi. Mit LERNPROJEKTOR_MIKROFON
    lässt sich ein Gerät fest vorgeben. Karten, die nur ausgeben (HDMI), zählt arecord -l nicht.
    """
    fest = os.environ.get("LERNPROJEKTOR_MIKROFON")
    if fest:
        return fest
    try:
        if ausgabe is None:
            ausgabe = subprocess.run(["arecord", "-l"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    karten = re.findall(r"^(?:Karte|card) (\d+): (.*)$", ausgabe, re.M)
    for nummer, beschreibung in karten:
        if "usb" in beschreibung.lower():
            return f"plughw:{nummer},0"
    return None


def aufnahme_mit_mikrofon():
    geraet = usb_mikrofon()
    return [*AUFNAHME[:1], "-D", geraet, *AUFNAHME[1:]] if geraet else AUFNAHME
# Wort -> Befehl an die Spielseite
START = {"mathe": "mathe", "mika": "mathe", "fino": "mathe", "nora": "mathe", "los": "mathe", "start": "mathe",
         "grün": "mathe", "dreieck": "mathe"}
SONSTIGE = {"wiederholen": "repeat", "noch mal": "repeat", "noch einmal": "repeat", "hauptmenü": "home", "menü": "button:5"}
EINER = ("null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn "
         "vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn").split()
ZEHNER = "zwanzig dreißig vierzig fünfzig sechzig siebzig achtzig neunzig".split()


def zahlwort(zahl):
    if zahl == 100:
        return "hundert"
    if zahl < 20:
        return EINER[zahl]
    zehn, eins = divmod(zahl, 10)
    if not eins:
        return ZEHNER[zehn - 2]
    return ("ein" if eins == 1 else EINER[eins]) + "und" + ZEHNER[zehn - 2]


ALLE_ZAHLEN = {**{zahlwort(zahl): f"sprache:{zahl}" for zahl in range(101)}, "einhundert": "sprache:100"}


def aufgabe(zahlen):
    """Befehle, solange eine Aufgabe offen ist: alle Zahlen von 0 bis 100, nicht nur die angebotenen.

    Das Kind darf irgendeine Zahl sagen. Ob sie stimmt, entscheidet die Spielseite.
    Die gemeldeten Antwortzahlen zeigen nur, dass gerade eine Aufgabe wartet.
    """
    if not zahlen:
        return {}
    return {**ALLE_ZAHLEN, **SONSTIGE}


TASTENNAMEN = (("dreieck", "grün"), ("viereck", "orange"), ("kreis", "rot"), ("stern", "gelb"))
WORT_MUSTER = re.compile(r"^[a-zäöüß ]{1,40}$")


def auswahl(karten):
    """Befehle für Wort-Aufgaben (Deutsch): jede Aussprache einer Karte meldet deren Nummer 1 bis 4.

    karten: [(nummer, [formen])]. Dazu zählen die Tastennamen (Dreieck, Viereck, Kreis, Stern) und die Farben.
    Zwei Karten mit gleicher Aussprache gelten nicht (uneindeutig).
    """
    befehle, doppelt = {}, set()
    for nummer, formen in karten:
        for form in formen:
            if form in befehle and befehle[form] != f"sprache:{nummer}":
                doppelt.add(form)
            befehle[form] = f"sprache:{nummer}"
    for form in doppelt:
        befehle.pop(form, None)
    for nummer, namen in enumerate(TASTENNAMEN[:len(karten)], 1):
        for name in namen:
            befehle.setdefault(name, f"sprache:{nummer}")
    return {**befehle, **SONSTIGE}


def anzeige(wort, befehl):
    return befehl.removeprefix("sprache:") if befehl.startswith("sprache:") else wort.capitalize()


def vosk_erkenner(modell_pfad):
    from vosk import KaldiRecognizer, Model, SetLogLevel
    SetLogLevel(-1)
    modell = Model(str(modell_pfad))
    return lambda woerter: KaldiRecognizer(modell, 16000, json.dumps([*woerter, "[unk]"], ensure_ascii=False))


class Ohr:
    def __init__(self, melde, erkenner, aufnahme=aufnahme_mit_mikrofon, dauer=8):
        self.melde, self.erkenner, self.aufnahme, self.dauer = melde, erkenner, aufnahme, dauer
        self.lock = threading.Lock()
        self.durchgang = 0
        self.hoert = False
        self.befehle, self.ende = {}, 0
        self.gestoert_bis = 0  # nach einem Mikrofonfehler kurz Ruhe geben
        self.verstanden = None  # (Nummer, Anzeigetext, Zeitpunkt)
        self.final = False      # Sprechtaste losgelassen: Rest der Aufnahme noch auswerten

    def hoere(self, befehle, bis=None):
        """Zuhören beginnen oder verlängern; ohne Befehle endet es.

        Die Spielseite meldet sich alle paar Sekunden. Bleibt sie stumm (Seite weg,
        Absturz), endet das Zuhören nach kurzer Zeit von selbst.
        """
        with self.lock:
            if befehle and time.monotonic() < self.gestoert_bis:
                return
            if befehle:
                self.final = False
            self.ende = bis if bis else time.monotonic() + self.dauer
            if befehle and self.hoert and befehle == self.befehle:
                return
            self.befehle = befehle
            self.durchgang += 1
            nummer, self.hoert = self.durchgang, bool(befehle)
        if befehle:
            threading.Thread(target=self._lauf, args=(nummer, befehle), daemon=True).start()

    def stopp(self):
        self.hoere({})

    def loslassen(self):
        """Sprechtaste losgelassen: noch kurz zuhören, dann das Gesagte auswerten."""
        with self.lock:
            if self.hoert:
                self.ende = time.monotonic() + 1.2
                self.final = True

    def _lauf(self, nummer, befehle):
        prozess = None
        try:
            erkenner = self.erkenner(list(befehle))
            prozess = subprocess.Popen(self.aufnahme() if callable(self.aufnahme) else self.aufnahme, stdout=subprocess.PIPE)
            def pruefe(wort):
                befehl = befehle.get(wort)
                if not befehl:
                    return False
                with self.lock:
                    # Eine Taste oder ein neuer Durchgang war schneller: verwerfen.
                    if nummer == self.durchgang:
                        self.durchgang += 1
                        self.hoert = False
                        self.verstanden = (self.durchgang, anzeige(wort, befehl), time.monotonic())
                        self.melde(befehl)
                return True

            erledigt = False
            while nummer == self.durchgang and time.monotonic() < self.ende:
                block = prozess.stdout.read(4000)
                if not block:
                    raise OSError("Das Mikrofon liefert keinen Ton")
                self.gestoert_bis = 0
                if erkenner.AcceptWaveform(block):
                    erledigt = pruefe(json.loads(erkenner.Result()).get("text", ""))
                    if erledigt:
                        break
            abschluss = getattr(erkenner, "FinalResult", None)
            if not erledigt and nummer == self.durchgang and self.final and abschluss:
                pruefe(json.loads(abschluss()).get("text", ""))
        except Exception as fehler:
            if nummer == self.durchgang:
                self.gestoert_bis = time.monotonic() + 30
                print(f"Sprache: {fehler}", flush=True)
        finally:
            if prozess is not None:
                prozess.kill()
                prozess.wait()
                prozess.stdout.close()
            with self.lock:
                if nummer == self.durchgang:
                    self.hoert = False
