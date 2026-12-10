#!/usr/bin/env python3
"""Testet nur das PN532-Modul, unabhängig vom Rest. Aufruf: sudo python3 nfc_test.py"""
import os
import shutil
import subprocess
import sys
import time

import pn532


def still(*befehl):
    if shutil.which(befehl[0]):
        subprocess.run(befehl, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def verbinde():
    bus = pn532.Bus()
    leser = pn532.PN532(bus)
    return leser, leser.starte()


def main():
    if os.geteuid() != 0:
        sys.exit("Bitte mit sudo starten: sudo python3 nfc_test.py")
    # I2C einschalten und den Dienst anhalten, damit nur dieser Test mit dem Modul spricht.
    still("raspi-config", "nonint", "do_i2c", "0")
    still("modprobe", "i2c-dev")
    still("systemctl", "stop", "lernprojektor.service")
    time.sleep(1)
    if not os.path.exists(pn532.GERAET):
        sys.exit(f"{pn532.GERAET} fehlt. Pi einmal neu starten (sudo reboot) und den Test wiederholen.")
    try:
        leser, version = verbinde()
    except OSError as fehler:
        sys.exit(f"KEIN MODUL GEFUNDEN ({fehler}).\n"
                 "Prüfen: SET0 = H, SET1 = L · SDA an Pin 3, SCL an Pin 5 · 5V an Pin 2 · GND verbunden.\n"
                 "Nach einem Schalterwechsel das Modul kurz stromlos machen.")
    print(f"MODUL GEFUNDEN: {version}\nJetzt Karten auflegen. Ende mit Strg+C.", flush=True)
    karte = None
    while True:
        try:
            neu = leser.uid()
        except OSError as fehler:
            print(f"Lesefehler: {fehler}", flush=True)
            time.sleep(1)
            continue
        if neu and neu != karte:
            print(f"Karte erkannt: {neu}", flush=True)
        karte = neu
        time.sleep(0.25)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nTest beendet.")
