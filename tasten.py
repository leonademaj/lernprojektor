#!/usr/bin/env python3
"""Lernt die Verkabelung der fünf Tasten: nacheinander drücken, fertig.

Aufruf über `bash install.sh --tasten`. Hinweise gehen an die Fehlerausgabe,
die gelernte Zuordnung als JSON an die Standardausgabe.
"""
import json
import queue
import sys
import time

import server

NAMEN = {1: "das GRÜNE DREIECK ▲", 2: "das ORANGE VIERECK ■", 3: "den ROTEN KREIS ●", 4: "den GELBEN STERN ★", 5: "den WEISSEN KNOPF"}
# BCM-Nummer → Pin an der Leiste. 2 und 3 bleiben für das NFC-Modul frei.
PIN = {4: 7, 5: 29, 6: 31, 7: 26, 8: 24, 9: 21, 10: 19, 11: 23, 12: 32, 13: 33, 14: 8, 15: 10,
       16: 36, 17: 11, 18: 12, 19: 35, 20: 38, 21: 40, 22: 15, 23: 16, 24: 18, 25: 22, 26: 37, 27: 13}


def melde(text):
    print(text, file=sys.stderr, flush=True)


def lerne(druecke, wartezeit=45, ruhe=0.8):
    """druecke ist eine Warteschlange, in die jeder Tastendruck seine BCM-Nummer legt."""
    belegt = {}
    for nummer, name in NAMEN.items():
        time.sleep(ruhe)  # Prellen und langes Drücken der vorigen Taste verstreichen lassen
        while not druecke.empty():
            druecke.get_nowait()
        melde(f"\nDrücke jetzt {name} …")
        ende = time.monotonic() + wartezeit
        while True:
            try:
                gpio = druecke.get(timeout=max(0, ende - time.monotonic()))
            except queue.Empty:
                melde(f"  Nichts angekommen. {name} bleibt vorerst unverändert.")
                break
            if gpio in belegt.values():
                melde("  Diese Taste ist schon vergeben. Bitte " + name + " drücken.")
                continue
            belegt[nummer] = gpio
            melde(f"  ✓ {name} erkannt an Pin {PIN.get(gpio, '?')}")
            break
    return belegt


def main():
    import lgpio

    handle = server.open_rp1(lgpio)
    druecke = queue.Queue()
    callbacks = []
    try:
        for gpio in PIN:
            try:
                lgpio.gpio_claim_alert(handle, gpio, lgpio.FALLING_EDGE, lgpio.SET_PULL_UP)
                lgpio.gpio_set_debounce_micros(handle, gpio, 50_000)
            except lgpio.error:
                continue  # vom System belegt
            callbacks.append(lgpio.callback(handle, gpio, lgpio.FALLING_EDGE,
                                            lambda _c, g, level, _t: level == 0 and druecke.put(g)))
        time.sleep(0.2)
        for gpio in PIN:
            try:
                dauerhaft = lgpio.gpio_read(handle, gpio) == 0
            except lgpio.error:
                continue
            if dauerhaft:
                melde(f"Achtung: Pin {PIN[gpio]} liegt dauerhaft auf GND. Steckt dort eine Taste, "
                      "sind ihre zwei Kabel nicht schräg gegenüber.")
        belegt = lerne(druecke)
    finally:
        for callback in callbacks:
            callback.cancel()
        lgpio.gpiochip_close(handle)
    fehlt = [NAMEN[n] for n in NAMEN if n not in belegt]
    melde("\nAlle fünf Tasten erkannt." if not fehlt else "\nNicht erkannt: " + ", ".join(fehlt))
    if not belegt:
        sys.exit(1)
    print(json.dumps(belegt))


if __name__ == "__main__":
    main()
