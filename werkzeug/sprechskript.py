"""Sprechskript (sprechskript.csv) einer Folge aus geschichte.json und aufgaben.json erzeugen.

Gleiche Sätze und Ids wie im Content-Chat: Szenenzeilen (aus "ablauf"), je Aufgabe Szene, Frage, Tipp, Lösungsweg und
Ergebnis, dazu Lob und Ende. Der Sprecher steht in der Zeile, alle anderen Texte spricht die Rolle laut Tabelle.
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vertonen import sprechtext as vorlesetext  # noqa: E402

# ---------- Feste Sätze aus mika/spiel.mjs ----------
LOB_FEST = "Genau, das stimmt! Dafür bekommst du einen Stern."
TIPP_VOR = "Probier’s mal so:"
WEG_VOR = "Schauen wir uns den Rechenweg gemeinsam an."
EINGABE = "Gib eine ganze Zahl von 0 bis 100 ein."
WEG_VOR_DEUTSCH = "Schauen wir uns das gemeinsam an."

def saetze(g, aufgaben):
    """Liefert (id, sprecher, rolle, text) in Spielreihenfolge, ohne Doppelte."""
    begleiter = g.get("begleiter", "erzaehler")
    haupt = g.get("hauptfigur", "fino")   # Frage, Tipp und Lösungsweg spricht die Hauptfigur (Mathe: Fino, Deutsch: Pip)
    visuell = bool(g.get("illustrationen"))
    kap = g.get("kapitel", [])
    out = []
    def add(i, s, r, t):
        if t and t.strip():
            out.append((i, s, r, t.strip()))
    for x in g.get("ablauf", []):
        if x.get("typ") == "szene":
            for z, zeile in enumerate(x.get("zeilen", []), 1):
                add(f"{x['id']}_{z}", zeile.get("sprecher", "erzaehler"), "erzaehlung", zeile.get("text"))
    add("start", "erzaehler", "start", g.get("start"))
    for n, k in enumerate(kap, 1):
        add(f"kapitel{n}", "erzaehler", "auftakt", k.get("auftakt"))
    for n, a in enumerate(aufgaben, 1):
        p = f"a{n}"
        auftakt = next((k.get("auftakt", "") for k in kap if k.get("ab") == n - 1), "")
        vorweg = auftakt if n == 1 else ""
        if a.get("folge"):
            zahlen = ", ".join(str(z) for z in a["folge"])
            add(f"{p}_szene", "erzaehler", "szene", f"{' '.join(x for x in (vorweg, a['szene']) if x)} Die Zahlen sind: {zahlen}.")
        else:
            add(f"{p}_szene", "erzaehler", "szene", a.get("szene"))
        weg_vor = WEG_VOR if g.get("programm", "mathe2") == "mathe2" else WEG_VOR_DEUTSCH
        add(f"{p}_frage", haupt, "frage", a.get("frage"))
        add(f"{p}_tipp", haupt, "tipp", a.get("hinweis"))
        add(f"{p}_tipp_lang", haupt, "tipp", f"{TIPP_VOR} {a.get('hinweis','')}")
        add(f"{p}_eingabe", haupt, "tipp", f"{EINGABE} {a.get('hinweis','')}")
        add(f"{p}_weg", haupt, "weg", a.get("weg"))
        add(f"{p}_weg_lang", haupt, "weg", f"{weg_vor} {a.get('weg','')}")
        add(f"{p}_ergebnis", "erzaehler", "ergebnis", a.get("ergebnis"))
        if a.get("extra_hinweis"):
            add(f"{p}_extra", haupt, "tipp", a["extra_hinweis"].get("text"))
        if a.get("uebergang"):
            add(f"{p}_uebergang", "erzaehler", "uebergang", a["uebergang"].get("text"))
    add("richtig", begleiter, "lob", "Richtig!")
    add("lob_fest", begleiter, "lob", LOB_FEST)
    add("eingabe", haupt, "tipp", EINGABE)
    for n, t in enumerate(g.get("lob", []), 1):
        add(f"lob{n}", begleiter, "lob", t)
    add("ende_titel", "erzaehler", "ende", g.get("ende_titel"))
    add("ende", "erzaehler", "ende", g.get("ende"))
    for n, z in enumerate(g.get("abspann", {}).get("zeilen", []), 1):
        add(f"abspann{n}", z.get("sprecher", "erzaehler"), "abspann", z.get("text"))
    gesehen, eindeutig = set(), []
    for i, s, r, t in out:
        key = vorlesetext(t)
        if key in gesehen:
            continue
        gesehen.add(key)
        eindeutig.append((i, s, r, t))
    return eindeutig



def schreibe(ordner):
    import json
    ordner = Path(ordner)
    g = json.loads((ordner / "geschichte.json").read_text(encoding="utf-8"))
    a = json.loads((ordner / "aufgaben.json").read_text(encoding="utf-8"))
    liste = saetze(g, a)
    sonder = ordner / "sonder.json"
    if sonder.is_file():
        d = json.loads(sonder.read_text(encoding="utf-8"))
        ohne = {**g, "ablauf": [], "start": None, "kapitel": [], "lob": [], "ende_titel": None, "ende": None}
        gesehen = {vorlesetext(t) for _, _, _, t in liste}
        for i, s, r, t in saetze(ohne, d.get("aufgaben", [])):
            if i in ("richtig", "lob_fest", "eingabe") or vorlesetext(t) in gesehen:
                continue
            gesehen.add(vorlesetext(t))
            liste.append(("s" + i, s, r, t))
        for i, t in (("sonder_ende_titel", d.get("ende_titel")), ("sonder_ende", d.get("ende"))):
            if t:
                liste.append((i, "erzaehler", "ende", t))
    with open(ordner / "sprechskript.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id", "sprecher", "rolle", "text"])
        for i, s, r, t in liste:
            w.writerow([i, s, r, vorlesetext(t)])
    return len(liste)


if __name__ == "__main__":
    for o in sys.argv[1:]:
        print(o, schreibe(o), "Sätze")
