"""Sonderrunde (3. Stern) für Plus-und-Minus-Folgen erzeugen: <ordner>/sonder.json mit 10 Aufgaben.

Gleiche Felder wie aufgaben.json. Bild, Feld und Darstellung kommen von einer Aufgabe der Folge mit gleicher Darstellung,
Zahlen und Texte sind neu. Aufruf: python3 werkzeug/sonder_bauen.py public/inhalte/leuchtturm-s1-f1 ...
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


# darstellung: (Szene, Frage, Tipp, Weg, Ergebnis); a, b, c als Zahlen, A, B, C als Wörter
VORLAGEN = {
    "steine-dazu": ("Im Korb sind {a} Lichtsteine. Fino findet {b} dazu.", "Wie viele Lichtsteine sind jetzt im Korb?",
                    "Fang bei {A} an. Zähl {B} weiter.", "{A} plus {B} sind {C}.", "Jetzt sind {c} Lichtsteine im Korb."),
    "steine-weg": ("Im Korb sind {a} Lichtsteine. {b} rollen heraus.", "Wie viele Lichtsteine sind noch im Korb?",
                   "Fang bei {A} an. Geh {B} zurück.", "{A} minus {B} sind {C}.", "Noch {c} Lichtsteine im Korb."),
    "seil-dazu": ("Das Seil ist {a} Meter lang. Fino knotet {b} Meter an.", "Wie lang ist das Seil jetzt?",
                  "Fang bei {A} an. Zähl {B} weiter.", "{A} plus {B} sind {C}.", "Das Seil ist {c} Meter lang."),
    "seil-weg": ("Das Seil ist {a} Meter lang. Mika schneidet {b} Meter ab.", "Wie lang ist das Seil noch?",
                 "Fang bei {A} an. Geh {B} zurück.", "{A} minus {B} sind {C}.", "Das Seil ist noch {c} Meter lang."),
    "meter-dazu": ("Die Truhe hängt bei {a} Metern. Mika zieht sie {b} Meter höher.", "Wie hoch hängt die Truhe jetzt?",
                   "Fang bei {A} an. Zähl {B} weiter.", "{A} plus {B} sind {C}.", "Die Truhe hängt bei {c} Metern."),
    "meter-ergaenzen": ("Die Truhe soll auf {a} Meter. Sie hängt erst bei {b} Metern.", "Wie viele Meter fehlen noch?",
                        "Zähl von {B} bis {A} weiter.", "{B} plus {C} sind {A}. Es fehlen {C} Meter.", "Es fehlen noch {c} Meter."),
    "stufen-ergaenzen": ("Der Turm hat {a} Stufen. {b} Stufen sind schon geschafft.", "Wie viele Stufen fehlen noch?",
                         "Zähl von {B} bis {A} weiter.", "{B} plus {C} sind {A}. Es fehlen {C} Stufen.", "Es fehlen noch {c} Stufen."),
    "reihen-dazu": ("In der Lampe sind {a} Lichtsteine. Fino legt {b} dazu.", "Wie viele Lichtsteine sind in der Lampe?",
                    "Fang bei {A} an. Zähl {B} weiter.", "{A} plus {B} sind {C}.", "Jetzt sind {c} Lichtsteine in der Lampe."),
    "reihen-weg": ("In der Lampe sind {a} Lichtsteine. Mika nimmt {b} heraus.", "Wie viele Lichtsteine bleiben in der Lampe?",
                   "Fang bei {A} an. Geh {B} zurück.", "{A} minus {B} sind {C}.", "Noch {c} Lichtsteine in der Lampe."),
    "boote-dazu": ("Im Hafen liegen {a} Boote. {b} Boote kommen dazu.", "Wie viele Boote liegen jetzt im Hafen?",
                   "Fang bei {A} an. Zähl {B} weiter.", "{A} plus {B} sind {C}.", "Jetzt liegen {c} Boote im Hafen."),
    "boote-weg": ("Im Hafen liegen {a} Boote. {b} Boote fahren hinaus.", "Wie viele Boote liegen noch im Hafen?",
                  "Fang bei {A} an. Geh {B} zurück.", "{A} minus {B} sind {C}.", "Noch {c} Boote im Hafen."),
}

# je Folge: (Darstellung, a, b), 10 Stück; bei "-ergaenzen" ist a das Ziel und b der Stand
PLAN = {
    "s1-f1": [("steine-dazu", 14, 5), ("steine-weg", 17, 5), ("steine-dazu", 9, 8), ("steine-weg", 19, 7), ("steine-dazu", 13, 6),
              ("steine-weg", 16, 9), ("steine-dazu", 8, 7), ("steine-weg", 20, 8), ("steine-dazu", 11, 9), ("steine-weg", 18, 12)],
    "s1-f2": [("seil-dazu", 18, 6), ("seil-weg", 25, 8), ("meter-dazu", 9, 8), ("meter-ergaenzen", 20, 13), ("steine-dazu", 25, 4),
              ("stufen-ergaenzen", 30, 22), ("seil-dazu", 15, 9), ("meter-ergaenzen", 25, 17), ("seil-weg", 28, 9), ("steine-dazu", 19, 8)],
    "s1-f3": [("reihen-weg", 30, 10), ("reihen-dazu", 4, 6), ("boote-dazu", 8, 5), ("reihen-weg", 25, 10), ("boote-weg", 14, 8),
              ("reihen-dazu", 20, 5), ("boote-dazu", 7, 6), ("boote-weg", 15, 7), ("reihen-weg", 28, 10), ("reihen-dazu", 12, 8)],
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
    basis = json.loads((ordner / "aufgaben.json").read_text(encoding="utf-8"))
    aufgaben = []
    for darst, a, b in plan:
        minus = darst.endswith(("-weg", "-ergaenzen"))
        c = a - b if minus else a + b
        vorlage = VORLAGEN[darst]
        werte = dict(a=a, b=b, c=c, A=wort(a), B=wort(b), C=wort(c))
        quelle = next((t for t in basis if t.get("darstellung") == darst), None)
        if quelle is None:   # gleiche Folge hat die Darstellung nicht: dieselbe Art (-dazu/-weg) nehmen
            quelle = next(t for t in basis if t.get("darstellung", "").split("-")[-1] == darst.split("-")[-1])
        szene, frage, tipp, weg, erg = (t.format(**werte) for t in vorlage)
        eintrag = {"a": a, "b": b, "op": "−" if minus else "+", "szene": szene, "frage": frage, "hinweis": tipp, "weg": weg,
                   "weitere_antworten": falsche(a, b, c, minus), "bild": quelle["bild"], "ergebnis": erg,
                   "darstellung": quelle["darstellung"]}
        for feld in ("einheit", "feld", "karte"):
            if feld in quelle:
                eintrag[feld] = quelle[feld]
        aufgaben.append(eintrag)
    daten = {"titel": "Sonderaufgaben", "ende_titel": "Sonderrunde geschafft!",
             "ende": "Zehn Sonderaufgaben gelöst. Der dritte Stern gehört dir!", "aufgaben": aufgaben}
    (ordner / "sonder.json").write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(aufgaben)


if __name__ == "__main__":
    for o in sys.argv[1:]:
        print(o, bauen(o), "Sonderaufgaben")
