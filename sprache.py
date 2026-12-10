"""Offline-Sprachantworten auf dem Pi: Mikrofon über arecord, Erkennung mit Vosk.

Gehört wird nur, während eine Aufgabe auf die Antwort wartet, und nur auf die
gerade sichtbaren Zahlen. Alles andere lässt die Aufgabe offen. Es wird nichts
gespeichert und nichts ins Netz übertragen.
"""
import json
import subprocess
import threading
import time

AUFNAHME = ["arecord", "-q", "-t", "raw", "-f", "S16_LE", "-r", "16000", "-c", "1"]
WIEDERHOLEN = ("wiederholen", "noch mal", "noch einmal")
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


def vosk_erkenner(modell_pfad):
    from vosk import KaldiRecognizer, Model, SetLogLevel
    SetLogLevel(-1)
    modell = Model(str(modell_pfad))
    return lambda woerter: KaldiRecognizer(modell, 16000, json.dumps([*woerter, "[unk]"], ensure_ascii=False))


class Ohr:
    def __init__(self, melde, erkenner, aufnahme=AUFNAHME, dauer=8):
        self.melde, self.erkenner, self.aufnahme, self.dauer = melde, erkenner, aufnahme, dauer
        self.lock = threading.Lock()
        self.durchgang = 0
        self.hoert = False
        self.zahlen, self.ende = [], 0
        self.gestoert_bis = 0  # nach einem Mikrofonfehler kurz Ruhe geben

    def hoere(self, zahlen):
        """Zuhören beginnen oder verlängern; eine leere Liste beendet es.

        Die Spielseite meldet sich alle paar Sekunden. Bleibt sie stumm (Seite weg,
        Absturz), endet das Zuhören nach kurzer Zeit von selbst.
        """
        with self.lock:
            if zahlen and time.monotonic() < self.gestoert_bis:
                return
            self.ende = time.monotonic() + self.dauer
            if zahlen and self.hoert and zahlen == self.zahlen:
                return
            self.zahlen = zahlen
            self.durchgang += 1
            nummer, self.hoert = self.durchgang, bool(zahlen)
        if zahlen:
            threading.Thread(target=self._lauf, args=(nummer, zahlen), daemon=True).start()

    def stopp(self):
        self.hoere([])

    def _lauf(self, nummer, zahlen):
        befehle = {zahlwort(zahl): f"sprache:{zahl}" for zahl in zahlen}
        befehle.update(dict.fromkeys(WIEDERHOLEN, "repeat"))
        prozess = None
        try:
            erkenner = self.erkenner(list(befehle))
            prozess = subprocess.Popen(self.aufnahme, stdout=subprocess.PIPE)
            while nummer == self.durchgang and time.monotonic() < self.ende:
                block = prozess.stdout.read(4000)
                if not block:
                    raise OSError("Das Mikrofon liefert keinen Ton")
                self.gestoert_bis = 0
                if erkenner.AcceptWaveform(block):
                    befehl = befehle.get(json.loads(erkenner.Result()).get("text", ""))
                    if befehl:
                        with self.lock:
                            # Eine Taste oder ein neuer Durchgang war schneller: verwerfen.
                            if nummer == self.durchgang:
                                self.durchgang += 1
                                self.hoert = False
                                self.melde(befehl)
                        break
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
