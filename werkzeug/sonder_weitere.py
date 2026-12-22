"""Sonderrunden (3. Stern) für Werkstattfest (Zahlenfolgen), Waldmarkt (Geld) und Flaschenpost (Deutsch).

Je Folge zehn Aufgaben ohne Geschichte (szene ""), ruhiger Nachthintergrund. Aufruf: python3 werkzeug/sonder_weitere.py
"""
import json
from pathlib import Path

from sonder_bauen import wort, BILD

ROOT = Path(__file__).resolve().parent.parent / "public" / "inhalte"
ENDE = "Zehn Sonderaufgaben gelöst. Der dritte Stern gehört dir!"


def schreibe(name, aufgaben):
    daten = {"titel": "Sonderaufgaben", "ende_titel": "Sonderrunde geschafft!", "ende": ENDE, "aufgaben": aufgaben}
    (ROOT / name / "sonder.json").write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(aufgaben)


def falsch(c, schritt, nur_positiv=True):
    kand = [c - 1, c + 1, c - abs(schritt), c + abs(schritt) * 2, c + 10, c - 10, c + 2, c - 2, c + 5]
    out = []
    for k in kand:
        if k >= 0 and k != c and k not in out:
            out.append(k)
        if len(out) == 3:
            return out


# ---- Werkstattfest: Zahlenfolgen, je Folge ein Schritt-Thema
FOLGEN = {
    "werkstattfest-s1-f1": [(2, 4), (2, 10), (-2, 20), (2, 11), (-2, 19), (2, 6), (-2, 14), (2, 1), (-2, 18), (2, 13)],
    "werkstattfest-s1-f2": [(5, 5), (-5, 40), (5, 30), (-5, 90), (5, 45), (-5, 70), (5, 15), (-5, 55), (5, 60), (-5, 100)],
    "werkstattfest-s1-f3": [(10, 10), (-10, 100), (10, 40), (-10, 90), (10, 13), (-10, 87), (10, 25), (-10, 60), (10, 5), (-10, 70)],
}


def folge_bauen(name):
    aufgaben = []
    for s, start in FOLGEN[name]:
        f = [start, start + s, start + 2 * s]
        c = f[-1] + s
        plus = s > 0
        n = abs(s)
        aufgaben.append({
            "folge": f, "schritte": [s], "szene": "", "frage": "Welche Zahl kommt als Nächstes?",
            "hinweis": f"Von {f[0]} zu {f[1]} sind es {n} {'mehr' if plus else 'weniger'}. Zähl von {f[-1]} noch {n} {'weiter' if plus else 'zurück'}.",
            "weg": f"{f[-1]} {'plus' if plus else 'minus'} {n} sind {c}.",
            "weitere_antworten": falsch(c, s), "ergebnis": f"Die nächste Zahl ist {c}.", "bild": BILD})
    return aufgaben


# ---- Waldmarkt: Geld (Euro/Cent), Plus und Minus
GELD = {
    "waldmarkt-s1-f1": [("+", 3, 4, "Euro"), ("+", 5, 2, "Euro"), ("+", 10, 5, "Euro"), ("+", 20, 30, "Cent"), ("+", 50, 20, "Cent"),
                        ("+", 12, 6, "Euro"), ("+", 40, 40, "Cent"), ("+", 8, 7, "Euro"), ("+", 60, 30, "Cent"), ("+", 15, 14, "Euro")],
    "waldmarkt-s1-f2": [("+", 6, 7, "Euro"), ("−", 20, 8, "Euro"), ("+", 9, 8, "Euro"), ("−", 30, 12, "Euro"), ("+", 15, 6, "Euro"),
                        ("−", 10, 4, "Euro"), ("+", 7, 9, "Euro"), ("−", 25, 9, "Euro"), ("−", 15, 6, "Euro"), ("+", 18, 5, "Euro")],
    "waldmarkt-s1-f3": [("+", 30, 40, "Cent"), ("−", 90, 40, "Cent"), ("+", 25, 25, "Cent"), ("−", 100, 60, "Cent"), ("+", 35, 20, "Cent"),
                        ("−", 80, 30, "Cent"), ("+", 45, 30, "Cent"), ("−", 100, 25, "Cent"), ("+", 12, 11, "Euro"), ("−", 20, 7, "Euro")],
}


def geld_bauen(name):
    aufgaben = []
    for op, a, b, e in GELD[name]:
        minus = op == "−"
        c = a - b if minus else a + b
        wa, wb, wc = wort(a), wort(b), wort(c)
        frage = (f"{wa.capitalize()} {e} minus {wb} {e}. Wie viel {e} bleiben?" if minus else f"{wa.capitalize()} {e} plus {wb} {e}. Wie viel {e} sind das?")
        aufgaben.append({
            "a": a, "b": b, "op": op, "einheit": e, "szene": "", "frage": frage,
            "hinweis": (f"Fang bei {wa} an. Nimm {wb} weg." if minus else f"Fang bei {wa} an. Zähl {wb} dazu."),
            "weg": f"{wa.capitalize()} {'minus' if minus else 'plus'} {wb} sind {wc} {e}.",
            "weitere_antworten": falsch(c, 10 if e == "Cent" else 1), "ergebnis": f"Das sind {c} {e}.", "bild": BILD})
    return aufgaben


# ---- Flaschenpost: Deutsch (Silben, Begleiter, Nomen, Mehrzahl, ABC, Satzzeichen)
def silbe(wortt, teile):
    return {"typ": "zahl", "loesung": len(teile), "weitere_antworten": [x for x in (1, 2, 3, 4, 5) if x != len(teile)][:3],
            "anzeige": wortt, "frage": f"Wie viele Silben hat das Wort {wortt}?", "hinweis": "Sprich langsam und klatsch bei jeder Silbe.",
            "weg": f"{', '.join(teile)}. {len(teile)} Silben.", "ergebnis": f"{wort(len(teile)).capitalize()} Silben!", "silben": teile}


def wahl(anzeige, frage, opt, loesung, hinweis, weg):
    return {"typ": "auswahl", "loesung": loesung, "optionen": opt, "anzeige": anzeige, "frage": frage, "hinweis": hinweis,
            "weg": weg, "ergebnis": weg}


DEUTSCH = {
    "flaschenpost-s1-f1": [silbe("Eisscholle", ["Eis", "schol", "le"]), silbe("Pinguin", ["Pin", "gu", "in"]), silbe("Fisch", ["Fisch"]),
                           silbe("Robbe", ["Rob", "be"]), silbe("Schneemann", ["Schnee", "mann"]), silbe("Flaschenpost", ["Fla", "schen", "post"]),
                           silbe("Walross", ["Wal", "ross"]), silbe("Schlittschuh", ["Schlitt", "schuh"]), silbe("Eisbär", ["Eis", "bär"]),
                           silbe("Iglu", ["Ig", "lu"])],
    "flaschenpost-s1-f2": [wahl("Fisch", "Welcher Begleiter passt zu Fisch?", ["der", "die", "das"], "der", "Sag es laut: der Fisch, die Fisch, das Fisch.", "Der Fisch."),
                           wahl("Muschel", "Welcher Begleiter passt zu Muschel?", ["der", "die", "das"], "die", "Probier alle drei aus.", "Die Muschel."),
                           wahl("Wasser", "Welcher Begleiter passt zu Wasser?", ["der", "die", "das"], "das", "Sag es laut: das Wasser.", "Das Wasser."),
                           wahl("rennen · Hund · schnell · und", "Welches Wort ist ein Nomen?", ["rennen", "Hund", "schnell", "und"], "Hund", "Vor ein Nomen kannst du der, die oder das sagen.", "Der Hund. Hund ist ein Nomen."),
                           wahl("ein Fisch · zwei …", "Ein Fisch, zwei … Wie heißt die Mehrzahl?", ["Fisch", "Fischs", "Fische", "Fischen"], "Fische", "Sag es laut: ein Fisch, zwei …", "Ein Fisch, zwei Fische."),
                           wahl("ein Korb · zwei …", "Ein Korb, zwei … Wie heißt die Mehrzahl?", ["Korbe", "Körben", "Korbs", "Körbe"], "Körbe", "Aus o wird oft ö.", "Ein Korb, zwei Körbe."),
                           wahl("ein Ball · zwei …", "Ein Ball, zwei … Wie heißt die Mehrzahl?", ["Balle", "Bälle", "Balls", "Bällen"], "Bälle", "Aus a wird oft ä.", "Ein Ball, zwei Bälle."),
                           wahl("Eis · schwimmen · kalt · und", "Welches Wort ist ein Nomen?", ["Eis", "schwimmen", "kalt", "und"], "Eis", "Das Eis. Sag der, die oder das davor.", "Das Eis."),
                           wahl("Katze", "Welcher Begleiter passt zu Katze?", ["der", "die", "das"], "die", "Sag es laut: die Katze.", "Die Katze."),
                           wahl("ein Baum · zwei …", "Ein Baum, zwei … Wie heißt die Mehrzahl?", ["Baume", "Bäume", "Baums", "Bäumen"], "Bäume", "Aus au wird äu.", "Ein Baum, zwei Bäume.")],
    "flaschenpost-s1-f3": [wahl("A B C … L M ?", "Welcher Buchstabe kommt nach M?", ["L", "O", "N", "P"], "N", "Sag das ABC ab K.", "Nach M kommt N."),
                           wahl("Robbe · Fisch · Eis · Schnee", "Welches Wort steht im ABC ganz vorne?", ["Robbe", "Fisch", "Eis", "Schnee"], "Eis", "Schau nur auf den ersten Buchstaben.", "Eis. E kommt vor F, R und S."),
                           wahl("Wo bist du", "Welches Zeichen gehört ans Ende?", [".", "!", "?"], "?", "Ist der Satz eine Frage?", "Das ist eine Frage. Ein Fragezeichen."),
                           wahl("rutschen · Eis · glatt · der", "Welches Wort ist ein Verb, ein Tuwort?", ["glatt", "rutschen", "Eis", "der"], "rutschen", "Ein Verb sagt, was man tut.", "Rutschen ist ein Verb."),
                           wahl("Pip ___ über das Eis.", "Welches Wort passt?", ["rutscht", "rutschen", "rutsche", "rutschst"], "rutscht", "Sag den ganzen Satz.", "Pip rutscht über das Eis."),
                           wahl("Ich ___ einen Fisch.", "Welches Wort passt?", ["esse", "isst", "essen", "esst"], "esse", "Ich esse. Wer sagt ich?", "Ich esse einen Fisch."),
                           wahl("Wie geht es dir", "Welches Zeichen gehört ans Ende?", [".", "!", "?"], "?", "Ist der Satz eine Frage?", "Das ist eine Frage. Ein Fragezeichen."),
                           wahl("K L M N ? P", "Welcher Buchstabe fehlt im ABC?", ["O", "Q", "A", "R"], "O", "Sag das ABC: K, L, M, N …", "Nach N kommt O."),
                           wahl("laufen · Haus · Baum · Tisch", "Welches Wort ist ein Verb?", ["Haus", "laufen", "Baum", "Tisch"], "laufen", "Was kann man tun?", "Laufen ist ein Verb."),
                           wahl("Hilf mir", "Welches Zeichen gehört ans Ende?", [".", "!", "?"], "!", "Das ist ein Ruf.", "Ein Ausrufezeichen.")],
}
# Anzeigefläche (Anteile des Hintergrundbilds), groß und mittig
FELD = [0.04, 0.06, 0.58, 0.3]


def deutsch_bauen(name):
    out = []
    for t in DEUTSCH[name]:
        t = dict(t, szene="", bild=BILD, feld=FELD)
        if t["typ"] == "auswahl":
            t["weitere_antworten"] = []
            t["optionen_vorlesen"] = True
        out.append(t)
    return out


if __name__ == "__main__":
    for n in FOLGEN:
        print(n, schreibe(n, folge_bauen(n)))
    for n in GELD:
        print(n, schreibe(n, geld_bauen(n)))
    for n in DEUTSCH:
        print(n, schreibe(n, deutsch_bauen(n)))
