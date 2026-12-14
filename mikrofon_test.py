#!/usr/bin/env python3
"""Mikrofontest für den Lernprojektor: sudo python3 mikrofon_test.py (oder ohne sudo)

Zeigt die Aufnahmegeräte, den Pegel (zuerst Stille, dann sprechen) und erkennt
10 Sekunden lang Zahlen. Nichts wird gespeichert."""
import array
import json
import subprocess
import sys
import time
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import sprache  # noqa: E402

print("=== Aufnahmegeräte (arecord -l) ===")
liste = subprocess.run(["arecord", "-l"], capture_output=True, text=True).stdout
print(liste.strip() or "KEIN Aufnahmegerät gefunden. USB-Mikrofon einstecken, 5 Sekunden warten, nochmal starten.")
geraet = sprache.usb_mikrofon(liste)
print(f"Verwendet wird: {geraet or 'Standardgerät (kein USB-Mikrofon erkannt)'}")
befehl = sprache.aufnahme_mit_mikrofon()
print("Befehl:", " ".join(befehl))


def pegel(sekunden, text):
    print(f"\n{text}")
    prozess = subprocess.Popen(befehl, stdout=subprocess.PIPE)
    ende, hoechst = time.monotonic() + sekunden, 0
    try:
        while time.monotonic() < ende:
            block = prozess.stdout.read(3200)
            if not block:
                print("FEHLER: Das Mikrofon liefert keinen Ton (falsches Gerät? belegt?)")
                return None
            werte = array.array("h", block[: len(block) // 2 * 2])
            spitze = max(abs(w) for w in werte) if werte else 0
            hoechst = max(hoechst, spitze)
            print("\r  " + "#" * min(60, spitze // 400) + " " * 60, end="", flush=True)
    finally:
        prozess.kill()
        prozess.wait()
    print(f"\n  höchster Pegel: {hoechst} von 32767")
    return hoechst


pegel(3, "1) Bitte 3 Sekunden still sein ...")
laut = pegel(4, "2) Jetzt laut und deutlich sprechen (z. B. \"zwölf\") ...")
if laut is not None and laut < 1500:
    print("  Pegel sehr niedrig: Mikrofon näher ran oder  alsamixer  (F4, Mic hoch).")

modell = HIER / "modell-de"
if not modell.is_dir():
    modell = Path("/opt/lernprojektor/modell-de")
if not modell.is_dir():
    print("\nKein Sprachmodell gefunden (bash install.sh --sprache). Pegeltest ist trotzdem fertig.")
    sys.exit(0)
print("\n3) Erkennung: 10 Sekunden lang Zahlen sagen (zwölf, vierzehn, sechs ...) ...")
erkenner = sprache.vosk_erkenner(modell)([sprache.zahlwort(z) for z in range(0, 101)])
prozess = subprocess.Popen(befehl, stdout=subprocess.PIPE)
ende = time.monotonic() + 10
try:
    while time.monotonic() < ende:
        block = prozess.stdout.read(4000)
        if not block:
            break
        if erkenner.AcceptWaveform(block):
            text = json.loads(erkenner.Result()).get("text", "")
            if text and text != "[unk]":
                print("  verstanden:", text, flush=True)
finally:
    prozess.kill()
    prozess.wait()
print("Fertig.")
