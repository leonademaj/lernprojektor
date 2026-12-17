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
    """Beide Leser: Leser 1 am Standardbus, Leser 2 an einem weiteren Bus (Pi 5: i2c3-pi5, GPIO 22/23)."""
    leser = []
    eins = pn532.oeffne()
    if eins:
        leser.append((1, pn532.GERAET, eins))
    zwei = pn532.oeffne_zweiten()
    if zwei:
        leser.append((2, zwei[1], zwei[0]))
    return leser


def main():
    if os.geteuid() != 0:
        sys.exit("Bitte mit sudo starten: sudo python3 nfc_test.py")
    # I2C einschalten und den Dienst anhalten, damit nur dieser Test mit den Modulen spricht.
    still("raspi-config", "nonint", "do_i2c", "0")
    still("modprobe", "i2c-dev")
    still("systemctl", "stop", "lernprojektor.service")
    time.sleep(1)
    if not os.path.exists(pn532.GERAET):
        sys.exit(f"{pn532.GERAET} fehlt. Pi einmal neu starten (sudo reboot) und den Test wiederholen.")
    leser = verbinde()
    if not leser:
        sys.exit("KEIN MODUL GEFUNDEN.\n"
                 "Prüfen: SET0 = H, SET1 = L · Leser 1: SDA Pin 3, SCL Pin 5, 5V Pin 2 · GND verbunden.\n"
                 "Nach einem Schalterwechsel das Modul kurz stromlos machen.")
    gefunden = {platz for platz, _, _ in leser}
    for platz, geraet, _ in leser:
        print(f"LESER {platz} GEFUNDEN an {geraet}", flush=True)
    if 2 not in gefunden:
        print("Leser 2 nicht gefunden. Prüfen: SDA Pin 15, SCL Pin 16, 5V Pin 4, GND Pin 14, "
              "in /boot/firmware/config.txt steht dtoverlay=i2c3-pi5,pins_22_23 (danach Neustart).", flush=True)
    print("Jetzt Figuren auflegen. Ende mit Strg+C.", flush=True)
    karte = {1: None, 2: None}
    while True:
        for platz, _, modul in leser:
            try:
                neu = modul.uid()
            except OSError as fehler:
                print(f"Lesefehler Leser {platz}: {fehler}", flush=True)
                time.sleep(1)
                continue
            if neu and neu != karte[platz]:
                print(f"Leser {platz} ({'Fach-Figur' if platz == 1 else 'Story-Figur'}): Karte {neu}", flush=True)
            karte[platz] = neu
        time.sleep(0.25)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nTest beendet.")
