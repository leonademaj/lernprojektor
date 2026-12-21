"""Sonderrunde (3. Stern) für Plus-und-Minus-Folgen erzeugen: <ordner>/sonder.json mit 10 Aufgaben.

Gleiche Felder wie aufgaben.json, aber ohne Geschichte: ruhiger Nachthintergrund, Lichtsteine, nur die Rechnung. Aufruf: python3 werkzeug/sonder_bauen.py public/inhalte/leuchtturm-s1-f1 ...
"""
import json
import sys
from pathlib import Path

E = ["null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf", "zwölf",
     "dreizehn", "vierzehn", "fünfzehn", "sechzehn", "siebzehn", "achtzehn", "neunzehn"]
Z = {2: "zwanzig", 3: "dreißig", 4: "vierzig", 5: "fünfzig", 6: "sechzig", 7: "siebzig", 8: "achtzig", 9: "neunzig"}


def wort(n):
    if n < 20:
        return "null" if n == 0 else E[n]
    if n == 100:
        return "hundert"
    z, e = divmod(n, 10)
    return Z[z] if e == 0 else ("einund" if e == 1 else E[e] + "und") + Z[z]


# Sonderaufgaben haben keine Geschichte: nur Rechnung, Lichtsteine auf ruhigem Nachthintergrund, Köpfe von Fino und Mika.
BILD = "/mika/assets/sonder-hintergrund.webp"
FELD = [0.03, 0.05, 0.62, 0.32]
PLUS = ("{A} plus {B}. Wie viel ist das?", "Fang bei {A} an. Zähl {B} weiter.", "{A} plus {B} sind {C}.")
MINUS = ("{A} minus {B}. Wie viel ist das?", "Fang bei {A} an. Geh {B} zurück.", "{A} minus {B} sind {C}.")

# je Folge 10 Rechnungen: (Rechenart, a, b)
PLAN = {
    "s1-f1": [("+", 14, 5), ("−", 17, 5), ("+", 9, 8), ("−", 19, 7), ("+", 13, 6), ("−", 16, 9), ("+", 8, 7), ("−", 20, 8), ("+", 11, 9), ("−", 18, 12)],
    "s1-f2": [("+", 18, 6), ("−", 25, 8), ("+", 9, 8), ("−", 20, 13), ("+", 25, 4), ("−", 30, 22), ("+", 15, 9), ("−", 25, 17), ("−", 28, 9), ("+", 19, 8)],
    "s1-f3": [("−", 30, 10), ("+", 4, 6), ("+", 8, 5), ("−", 25, 10), ("−", 14, 8), ("+", 20, 5), ("+", 7, 6), ("−", 15, 7), ("−", 28, 10), ("+", 12, 8)],
}


def falsche(a, b, c, minus):
    kandidaten = [c - 1, c + 1, a + b if minus else abs(a - b), c + 10, c - 10, c + 2, c - 2]
    ergebnis = []
    for k in kandidaten:
        if k >= 0 and k != c and k not in ergebnis:
            ergebnis.append(k)
        if len(ergebnis) == 3:
            break
    return ergebnis


def bauen(ordner):
    ordner = Path(ordner)
    plan = PLAN[ordner.name.split("leuchtturm-")[-1]]
    aufgaben = []
    for op, a, b in plan:
        minus = op == "−"
        c = a - b if minus else a + b
        frage, tipp, weg = (t.format(A=wort(a), B=wort(b), C=wort(c)) for t in (MINUS if minus else PLUS))
        aufgaben.append({"a": a, "b": b, "op": op, "szene": "", "frage": frage, "hinweis": tipp, "weg": weg,
                         "weitere_antworten": falsche(a, b, c, minus), "bild": BILD,
                         "ergebnis": weg, "darstellung": "steine-weg" if minus else "steine-dazu", "feld": FELD})
    daten = {"titel": "Sonderaufgaben", "ende_titel": "Sonderrunde geschafft!",
             "ende": "Zehn Sonderaufgaben gelöst. Der dritte Stern gehört dir!", "aufgaben": aufgaben}
    (ordner / "sonder.json").write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(aufgaben)


if __name__ == "__main__":
    for o in sys.argv[1:]:
        print(o, bauen(o), "Sonderaufgaben")
