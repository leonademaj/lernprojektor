#!/usr/bin/env python3
"""Zeigt im Terminal, welche Taste ankommt und welche Karte aufliegt. Beenden mit Strg+C."""
import json
import time
from urllib.request import urlopen

NAMEN = {1: "Grün ▲ Dreieck", 2: "Orange ■ Viereck", 3: "Rot ● Kreis", 4: "Gelb ★ Stern", 5: "Weiß"}
URL = "http://127.0.0.1:8765/api/status"


def main():
    alt = nummer = None
    karte = ""
    print("Drücke nacheinander alle Tasten. Ein NFC-Modul ist dafür nicht nötig. Ende mit Strg+C.")
    while True:
        try:
            with urlopen(URL, timeout=2) as antwort:
                s = json.load(antwort)
        except OSError:
            print("Der Dienst antwortet nicht: systemctl status lernprojektor.service")
            time.sleep(3)
            continue
        zustand = (s["gpio"], s["reader"], s.get("leser"))
        if zustand != alt:
            print(f"Tasten: {s['gpio']} · Kartenleser: {s['reader']} {s.get('leser') or ''}")
            alt = zustand
        if nummer is not None:
            for folge, befehl in s["commands"]:
                if folge > nummer and befehl.startswith("button:"):
                    taste = int(befehl[-1])
                    print(f"Taste {taste} · {NAMEN[taste]}")
        nummer = s["commandId"]
        uid = (s["card"] or {}).get("uid", "")
        if uid != karte:
            print(f"Karte {uid}" if uid else "Karte weg")
            karte = uid
        time.sleep(0.2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
