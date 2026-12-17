#!/usr/bin/env python3
"""Baut aus einem Inhaltspaket (Zip oder Ordner mit paket.json und Bildern) eine fertige Geschichte.

Aufruf:
  python3 werkzeug/inhalt_bauen.py paket.zip            baut nach public/inhalte/<id>/ und trägt sie in public/katalog.json ein
  python3 werkzeug/inhalt_bauen.py paket.zip --pruefen  prüft nur, schreibt nichts
  python3 werkzeug/inhalt_bauen.py --liste              zeigt alle Geschichten
  python3 werkzeug/inhalt_bauen.py --entfernen <id>     löscht eine importierte Geschichte
  --ziel <Ordner>  statt public/ (auf dem Pi: /opt/lernprojektor/public)

Nur Python-Standardbibliothek. Bilder werden mit Pillow auf 1920x1080 webp gebracht, wenn Pillow da ist,
sonst unverändert übernommen. Das Format steht in PAKET-FORMAT.md.
"""
import argparse
import html
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fino_episode  # noqa: E402
import staffel_uebernehmen  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent
ID_MUSTER = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
BILD_ENDUNGEN = {".webp", ".png", ".jpg", ".jpeg"}
RESERVIERT = {"mika", "fino", "muster", "test", "einstieg", "mathe", "inhalte", "shared", "assets"}
TYPEN = {"plus": "+", "minus": "−", "mal": "×"}
EINER = ["null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf", "zwölf",
         "dreizehn", "vierzehn", "fünfzehn", "sechzehn", "siebzehn", "achtzehn", "neunzehn"]
ZEHNER = {2: "zwanzig", 3: "dreißig", 4: "vierzig", 5: "fünfzig", 6: "sechzig", 7: "siebzig", 8: "achtzig", 9: "neunzig"}


AUDIO_ENDUNGEN = {".mp3", ".wav", ".ogg"}
AUDIO_FELDER = ("szene", "frage", "hinweis", "weg", "ergebnis")
AUDIO_NAME = re.compile(r"^(start|ende-titel|ende|richtig|richtig-stern|kapitel-(\d+)|aufgabe-(\d+)-(" + "|".join(AUDIO_FELDER) + r"))$")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vertonen import sprechtext  # noqa: E402  (gleiche Umwandlung wie die Wiedergabe im Browser)


def audio_dateien(ordner):
    """Fertig gesprochene Dateien des Pakets: {Name ohne Endung: Pfad}."""
    ergebnis = {}
    for datei in sorted((Path(ordner) / "audio").glob("*")) if (Path(ordner) / "audio").is_dir() else []:
        if datei.is_file() and not datei.name.startswith("."):
            ergebnis[datei.stem] = datei
    return ergebnis


class PaketFehler(Exception):
    pass


def zahlwort(n):
    if n < 20:
        return EINER[n]
    if n == 100:
        return "hundert"
    z, e = divmod(n, 10)
    return ZEHNER[z] if not e else ("ein" if e == 1 else EINER[e]) + "und" + ZEHNER[z]


def kommt_vor(zahl, text):
    t = text.lower()
    return re.search(rf"(?<!\d){zahl}(?!\d)", t) is not None or zahlwort(zahl) in t or (zahl == 1 and "ein" in t)


def entpacke(quelle, arbeitsordner):
    """Zip sicher entpacken (oder den Ordner direkt nehmen). Gibt den Ordner zurück."""
    quelle = Path(quelle)
    if quelle.is_dir():
        return quelle
    if not zipfile.is_zipfile(quelle):
        raise PaketFehler(f"{quelle} ist keine Zip-Datei.")
    ordner = Path(arbeitsordner) / "paket"
    ordner.mkdir(exist_ok=True)
    with zipfile.ZipFile(quelle) as z:
        for eintrag in z.infolist():
            ziel = (ordner / eintrag.filename).resolve()
            if ordner.resolve() not in ziel.parents and ziel != ordner.resolve():
                raise PaketFehler(f"Unerlaubter Pfad im Zip: {eintrag.filename}")
            if eintrag.filename.startswith("__MACOSX") or eintrag.filename.endswith(".DS_Store"):
                continue
            z.extract(eintrag, ordner)
    return ordner


def lies_pakete(quelle, arbeitsordner):
    quelle = Path(quelle)
    if quelle.is_dir():
        ordner = quelle
    else:
        if not zipfile.is_zipfile(quelle):
            raise PaketFehler(f"{quelle} ist keine Zip-Datei.")
        ordner = Path(arbeitsordner) / "paket"
        ordner.mkdir()
        with zipfile.ZipFile(quelle) as z:
            for eintrag in z.infolist():
                ziel = (ordner / eintrag.filename).resolve()
                if ordner.resolve() not in ziel.parents and ziel != ordner.resolve():
                    raise PaketFehler(f"Unerlaubter Pfad im Zip: {eintrag.filename}")
                if eintrag.filename.startswith("__MACOSX") or eintrag.filename.endswith(".DS_Store"):
                    continue
                z.extract(eintrag, ordner)
    treffer = sorted(p for p in ordner.rglob("paket.json") if "__MACOSX" not in p.parts)
    episoden = fino_episode.finde(ordner)
    if not treffer and not episoden:
        raise PaketFehler("Im Paket muss mindestens eine paket.json (Geschichte) oder fino/episode_NN.json (Fino-Episode) liegen.")
    ergebnis = []
    for datei in episoden:
        try:
            ergebnis.append((datei.parent, fino_episode.lies(datei)))
        except ValueError as fehler:
            raise PaketFehler(f"{datei.name} ist kein gültiges JSON: {fehler}")
    for datei in treffer:
        try:
            ergebnis.append((datei.parent, json.loads(datei.read_text(encoding="utf-8"))))
        except ValueError as fehler:
            raise PaketFehler(f"{datei.relative_to(ordner)} ist kein gültiges JSON: {fehler}")
    ids = [d.get("id") for _, d in ergebnis]
    if len(set(ids)) != len(ids):
        raise PaketFehler("Zwei Geschichten im Paket haben dieselbe id.")
    return ergebnis


def text(feld, wo, fehler, pflicht=True):
    wert = feld
    if wert is None or (isinstance(wert, str) and not wert.strip()):
        if pflicht:
            fehler.append(f"{wo}: fehlt")
        return ""
    if not isinstance(wert, str):
        fehler.append(f"{wo}: muss Text sein")
        return ""
    return wert.strip()


def ganzzahl(wert, wo, fehler):
    if isinstance(wert, bool) or not isinstance(wert, int) or not 0 <= wert <= 100:
        fehler.append(f"{wo}: ganze Zahl von 0 bis 100 erwartet, ist {wert!r}")
        return None
    return wert


def bild_pruefen(ordner, name, wo, fehler):
    if not isinstance(name, str) or not name.strip():
        fehler.append(f"{wo}: Bild fehlt")
        return None
    datei = (ordner / name).resolve()
    if ordner.resolve() not in datei.parents:
        fehler.append(f"{wo}: Bildpfad außerhalb des Pakets")
        return None
    if datei.suffix.lower() not in BILD_ENDUNGEN or not datei.is_file():
        fehler.append(f"{wo}: Bild {name!r} nicht gefunden (erlaubt: webp, png, jpg)")
        return None
    return datei


def pruefe(ordner, p, katalog):
    """Gibt (Fehler, Warnungen) zurück und ergänzt p um geprüfte Werte."""
    fehler, warnung = [], []
    pid = p.get("id")
    if not isinstance(pid, str) or not ID_MUSTER.match(pid):
        fehler.append("id: nur a-z, 0-9 und Bindestrich, 2 bis 41 Zeichen")
    elif pid in RESERVIERT:
        fehler.append(f"id: {pid!r} ist reserviert")
    for feld in ("titel", "untertitel", "figur", "start", "ende_titel", "ende"):
        text(p.get(feld), feld, fehler)
    programm = next((x for x in katalog["programme"] if x["id"] == p.get("programm", "mathe2")), None)
    if not programm:
        fehler.append(f"programm: unbekannt ({p.get('programm')!r})")
    else:
        themen = [t["id"] for t in programm["themengebiete"]]
        if p.get("thema") not in themen:
            fehler.append(f"thema: {p.get('thema')!r} unbekannt. Möglich: {', '.join(themen)}")
    bild_pruefen(ordner, p.get("bild_start"), "bild_start", fehler)
    bild_pruefen(ordner, p.get("bild_ende"), "bild_ende", fehler)
    anzahl = len(p["aufgaben"]) if isinstance(p.get("aufgaben"), list) else 0
    anzahl_kapitel = len(p["kapitel"]) if isinstance(p.get("kapitel"), list) and p["kapitel"] else 1
    for name, datei in audio_dateien(ordner).items():
        treffer = AUDIO_NAME.match(name)
        if datei.suffix.lower() not in AUDIO_ENDUNGEN:
            fehler.append(f"audio/{datei.name}: nur mp3, wav oder ogg")
        elif datei.stat().st_size > 25_000_000:
            fehler.append(f"audio/{datei.name}: größer als 25 MB")
        elif not treffer:
            fehler.append(f"audio/{datei.name}: Name unbekannt. Erlaubt: start, ende-titel, ende, richtig, richtig-stern, "
                          f"kapitel-N, aufgabe-N-(szene|frage|hinweis|weg|ergebnis)")
        elif treffer.group(3) and not 1 <= int(treffer.group(3)) <= anzahl:
            fehler.append(f"audio/{datei.name}: Aufgabe {treffer.group(3)} gibt es nicht ({anzahl} Aufgaben)")
        elif treffer.group(2) and not 1 <= int(treffer.group(2)) <= anzahl_kapitel:
            fehler.append(f"audio/{datei.name}: Kapitel {treffer.group(2)} gibt es nicht ({anzahl_kapitel} Kapitel)")

    aufgaben = p.get("aufgaben")
    if not isinstance(aufgaben, list) or not aufgaben:
        fehler.append("aufgaben: mindestens eine Aufgabe nötig")
        return fehler, warnung
    for i, a in enumerate(aufgaben, 1):
        wo = f"Aufgabe {i}"
        if not isinstance(a, dict):
            fehler.append(f"{wo}: muss ein Objekt sein")
            continue
        typ = a.get("typ")
        loesung = None
        if typ in TYPEN:
            x, y = ganzzahl(a.get("a"), wo + " a", fehler), ganzzahl(a.get("b"), wo + " b", fehler)
            if x is not None and y is not None:
                loesung = {"plus": x + y, "minus": x - y, "mal": x * y}[typ]
                if typ == "minus" and x < y:
                    fehler.append(f"{wo}: a muss bei minus mindestens so groß sein wie b")
        elif typ == "folge":
            folge, schritt = a.get("folge"), a.get("schritt")
            if (not isinstance(folge, list) or len(folge) < 3 or not all(isinstance(n, int) and not isinstance(n, bool) for n in folge)
                    or not isinstance(schritt, int) or isinstance(schritt, bool) or schritt == 0):
                fehler.append(f"{wo}: folge braucht mindestens 3 ganze Zahlen und einen Schritt")
            elif any(b - c != schritt for c, b in zip(folge, folge[1:])):
                fehler.append(f"{wo}: Zahlen der Folge passen nicht zum Schritt {schritt}")
            else:
                loesung = folge[-1] + schritt
        else:
            fehler.append(f"{wo}: typ muss plus, minus, mal oder folge sein")
        if loesung is not None and not 0 <= loesung <= 100:
            fehler.append(f"{wo}: Ergebnis {loesung} liegt nicht zwischen 0 und 100")
            loesung = None
        for feld in ("szene", "frage", "hinweis", "weg", "ergebnis"):
            text(a.get(feld), f"{wo} {feld}", fehler)
        text(a.get("lehrplan"), f"{wo} lehrplan (Bezug zum LehrplanPLUS)", fehler)
        falsch = a.get("falsch")
        if not isinstance(falsch, list) or len(falsch) != 3:
            fehler.append(f"{wo}: falsch braucht genau drei plausible falsche Werte")
        else:
            werte = [ganzzahl(w, f"{wo} falsch", fehler) for w in falsch]
            if None not in werte:
                if len(set(werte)) != 3:
                    fehler.append(f"{wo}: falsche Werte müssen verschieden sein")
                if loesung in werte:
                    fehler.append(f"{wo}: falsche Werte enthalten die richtige Lösung {loesung}")
        bild_pruefen(ordner, a.get("bild"), f"{wo} bild", fehler)
        if typ in TYPEN and isinstance(a.get("a"), int) and isinstance(a.get("b"), int):
            kontext = " ".join(str(a.get(f, "")) for f in ("szene", "frage"))
            for zahl in (a["a"], a["b"]):
                if not kommt_vor(zahl, kontext):
                    warnung.append(f"{wo}: die Zahl {zahl} kommt in Szene/Frage nicht vor (Bild, Text und Rechnung sollen dasselbe nennen)")
    kapitel = p.get("kapitel")
    if kapitel is not None:
        if not isinstance(kapitel, list) or not kapitel:
            fehler.append("kapitel: Liste mit mindestens einem Kapitel oder weglassen")
        else:
            letzte = -1
            for i, k in enumerate(kapitel, 1):
                if not isinstance(k, dict):
                    fehler.append(f"Kapitel {i}: muss ein Objekt sein")
                    continue
                text(k.get("titel"), f"Kapitel {i} titel", fehler)
                text(k.get("auftakt"), f"Kapitel {i} auftakt", fehler)
                bild_pruefen(ordner, k.get("bild"), f"Kapitel {i} bild", fehler)
                ab = k.get("ab")
                if not isinstance(ab, int) or isinstance(ab, bool) or ab <= letzte or ab >= len(aufgaben):
                    fehler.append(f"Kapitel {i}: ab muss die Nummer der ersten Aufgabe sein (ab 0, aufsteigend)")
                else:
                    letzte = ab
            if isinstance(kapitel[0], dict) and kapitel[0].get("ab") != 0:
                fehler.append("Kapitel 1: ab muss 0 sein")
    return fehler, warnung


def bild_ablegen(datei, ziel):
    """Kopiert ein Bild und bringt es wenn möglich auf webp, höchstens 1920 Pixel breit."""
    try:
        from PIL import Image
    except ImportError:
        shutil.copyfile(datei, ziel.with_suffix(datei.suffix.lower()))
        return ziel.with_suffix(datei.suffix.lower()).name
    ziel = ziel.with_suffix(".webp")
    with Image.open(datei) as bild:
        bild = bild.convert("RGB")
        if bild.width > 1920:
            bild = bild.resize((1920, round(bild.height * 1920 / bild.width)))
        bild.save(ziel, "WEBP", quality=88)
    return ziel.name


def heim_url(programm):
    return "/mathe/" if programm == "mathe2" else f"/mathe/?programm={programm}"


def seite(p, bilder):
    e = html.escape
    return f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f8f4eb">
  <title>{e(p['titel'])}</title>
  <link rel="stylesheet" href="/mika/style.css">
  <link rel="stylesheet" href="/shared/taster.css">
  <link rel="stylesheet" href="/shared/spielansicht.css">
  <script defer src="/projektor-modus.js"></script>
  <script defer src="/bedienung.js"></script>
  <script defer src="/shared/taster.js"></script>
  <script defer src="/shared/speicher.js"></script>
  <script type="module" src="/mika/app.mjs"></script>
</head>
<body class="spielansicht" data-heim="{heim_url(p.get('programm', 'mathe2'))}">
  <div class="site spiel-breite">
    <header class="top spiel-kopf">
      <a class="brand back-link spiel-zurueck" href="/mathe/"><span class="brand-icon spiel-zurueck-icon" aria-hidden="true">←</span><span>Zurück</span></a>
      <div class="audio-controls spiel-aktionen">
        <button class="weisse-taste" id="spielmenue" type="button">5 · Weiß · Zurück &amp; Menü</button>
        <button class="sound spiel-ton" id="replay-audio" type="button" hidden>🔊 Nochmal vorlesen</button>
        <button class="sound spiel-ton" id="sound" type="button" aria-pressed="false">🔇 Ton aus</button>
      </div>
    </header>
    <main>
      <section class="hero" id="intro" aria-labelledby="intro-title">
        <div class="hero-copy">
          <p class="eyebrow" id="intro-level">{e(p['untertitel'])}</p>
          <h1 id="intro-title">{e(p['titel'])}</h1>
          <p class="intro-text" id="intro-text">{e(p['start'])}</p>
          <button type="button" class="main-button" id="start" disabled>1 · ▲ Grün · Abenteuer starten</button>
          <button type="button" class="main-button" id="von-vorn" hidden>4 · ★ Gelb · Von vorn</button>
          <p class="load-note" id="load-note" role="status"></p>
        </div>
        <div class="hero-art">
          <img src="./bilder/{bilder['start']}" alt="" width="1920" height="1080" fetchpriority="high">
        </div>
      </section>

      <section id="game" class="hero play spielkarte" aria-labelledby="chapter" hidden>
        <div class="hero-art play-art spielbild">
          <img id="game-fallback-img" src="./bilder/{bilder['start']}" alt="" width="1920" height="1080">
          <video id="chapter-video" muted loop playsinline preload="auto" hidden></video>
          <div class="art-label"><span aria-hidden="true">✦</span> <span id="stars">0 Sterne</span></div>
        </div>
        <div class="hero-copy play-copy spielseite">
          <p class="eyebrow spiel-fortschritt" id="question-number"></p>
          <h1 class="spiel-titel" id="chapter" tabindex="-1"></h1>
          <p class="scene" id="scene"></p>
          <p class="question spiel-frage" id="question"></p>
          <p class="equation spiel-rechnung" id="equation"></p>
          <div id="punktebild" class="punktebild" hidden></div>
          <p class="feedback" id="feedback" role="status" aria-atomic="true"></p>
          <div id="answer-choices" class="answer-choices spiel-antworten" role="group" aria-label="Wähle die richtige Antwort">
            <button type="button" class="choice green"><span>1 · ▲ Grün</span><strong></strong></button>
            <button type="button" class="choice orange"><span>2 · ■ Orange</span><strong></strong></button>
            <button type="button" class="choice red"><span>3 · ● Rot</span><strong></strong></button>
            <button type="button" class="choice yellow"><span>4 · ★ Gelb</span><strong></strong></button>
          </div>
          <button type="button" class="main-button spiel-weiter" id="continue" hidden>Weiter</button>
        </div>
      </section>

      <section id="finish" class="hero" aria-labelledby="finish-title" hidden>
        <div class="hero-copy">
          <p class="eyebrow" id="final-stars"></p>
          <h1 id="finish-title" tabindex="-1">{e(p['ende_titel'])}</h1>
          <p class="intro-text" id="ending"></p>
          <button type="button" class="main-button" id="restart">1 · ▲ Grün · Weiter <span aria-hidden="true">↗</span></button>
        </div>
        <div class="hero-art">
          <img id="finish-fallback-img" src="./bilder/{bilder['ende']}" alt="" width="1920" height="1080">
          <video id="finish-video" muted loop playsinline preload="auto" hidden></video>
        </div>
      </section>

      <section class="route" aria-label="Deine Route" hidden>
        <p id="route-summary"></p>
        <ol class="stops"><li><span class="stop-icon"></span><div><strong></strong><p></p></div></li></ol>
      </section>
    </main>
    <footer><span id="lernziel">{e(p['untertitel'])}</span> <span aria-hidden="true">·</span> Ein Lernprojekt der OTH Regensburg</footer>
  </div>
</body>
</html>
"""


def audio_zuordnen(ordner, ziel, p, aufgaben, kapitel):
    """Kopiert mitgelieferte Sprachdateien und baut narration.json: gesprochener Text -> Datei oder Liste von Dateien."""
    dateien = audio_dateien(ordner)
    if not dateien:
        return {}, False
    (ziel / "audio").mkdir()
    pfad = {}
    for name, datei in dateien.items():
        shutil.copyfile(datei, ziel / "audio" / (name + datei.suffix.lower()))
        pfad[name] = "./audio/" + name + datei.suffix.lower()
    narration = {}

    def setze(text, *namen):
        quellen = [pfad[n] for n in namen if n in pfad]
        if quellen and len(quellen) == len(namen) and text and text.strip():
            narration[sprechtext(text.strip())] = quellen[0] if len(quellen) == 1 else quellen

    setze(p["start"], "start")
    setze(p["ende_titel"], "ende-titel")
    setze(p["ende"], "ende")
    setze("Richtig!", "richtig")
    setze("Genau, das stimmt! Dafür bekommst du einen Stern.", "richtig-stern")
    for k, kap in enumerate(kapitel, 1):
        setze(kap["auftakt"], f"kapitel-{k}")
    for i, a in enumerate(p["aufgaben"], 1):
        for feld in AUDIO_FELDER:
            setze(a[feld], f"aufgabe-{i}-{feld}")
        setze("Probier’s mal so: " + a["hinweis"].strip(), f"aufgabe-{i}-hinweis")
        setze("Schauen wir uns den Rechenweg gemeinsam an. " + a["weg"].strip(), f"aufgabe-{i}-weg")
        # Szene am Kapitelanfang: Auftakt und Szene laufen nacheinander (wie in der Wiedergabe).
        pos = i - 1
        k = max((n for n, kap in enumerate(kapitel, 1) if kap["ab"] <= pos), default=1)
        kap = kapitel[k - 1]
        auftakt = kap["auftakt"] if pos == kap["ab"] else ""
        if a["typ"] == "folge":
            vorweg = kapitel[0]["auftakt"] if pos == 0 else ""
            zahlen = ", ".join(str(z) for z in a["folge"])
            text = f"{' '.join(t for t in (vorweg, a['szene'].strip()) if t)} Die Zahlen sind: {zahlen}."
            setze(text, *([f"kapitel-{k}"] if vorweg else []), f"aufgabe-{i}-szene")
        elif auftakt:
            setze(f"{auftakt} {a['szene'].strip()}", f"kapitel-{k}", f"aufgabe-{i}-szene")
    return narration, True


def baue(ordner, p, ziel_public, katalog):
    ziel = ziel_public / "inhalte" / p["id"]
    # Gleiche id = Geschichte wird ersetzt. Schon erzeugte Sprachdateien bleiben liegen und werden wiederverwendet.
    behalten = None
    if (ziel / "audio-piper").is_dir():
        behalten = ziel.parent / f".{p['id']}-audio"
        shutil.rmtree(behalten, ignore_errors=True)
        shutil.move(str(ziel / "audio-piper"), str(behalten))
    if ziel.exists():
        shutil.rmtree(ziel)
    (ziel / "bilder").mkdir(parents=True)
    if behalten:
        shutil.move(str(behalten), str(ziel / "audio-piper"))
    if (ordner / "sprechskript.csv").is_file():
        shutil.copyfile(ordner / "sprechskript.csv", ziel / "sprechskript.csv")
    abgelegt = {}

    def ablegen(name, stamm):
        if name not in abgelegt:
            abgelegt[name] = bild_ablegen((ordner / name).resolve(), ziel / "bilder" / f"{stamm}-{len(abgelegt) + 1:02d}")
        return "./bilder/" + abgelegt[name]

    start = ablegen(p["bild_start"], "bild")
    ende = ablegen(p["bild_ende"], "bild")
    aufgaben, lehrplan = [], []
    for i, a in enumerate(p["aufgaben"], 1):
        t = {"szene": a["szene"].strip(), "frage": a["frage"].strip(), "hinweis": a["hinweis"].strip(),
             "weg": a["weg"].strip(), "ergebnis": a["ergebnis"].strip(), "weitere_antworten": a["falsch"],
             "bild": ablegen(a["bild"], "bild")}
        if a["typ"] == "folge":
            t.update({"folge": a["folge"], "schritte": [a["schritt"]]})
        else:
            t.update({"a": a["a"], "b": a["b"], "op": TYPEN[a["typ"]]})
            if a.get("einheit"):
                t["einheit"] = a["einheit"]
        aufgaben.append(t)
        lehrplan.append((i, a["lehrplan"].strip()))
    kapitel = p.get("kapitel") or [{"ab": 0, "titel": p["titel"], "auftakt": p["start"], "bild": p["aufgaben"][0]["bild"]}]
    geschichte = {
        "titel": p["titel"], "start": p["start"], "bild_intro": start, "ende_titel": p["ende_titel"], "ende": p["ende"],
        "finale_bild": ende, "weiter_letzte": p.get("weiter_letzte", "Abschließen"),
        "kapitel": [{"ab": k["ab"], "titel": k["titel"].strip(), "auftakt": k["auftakt"].strip(), "bild": ablegen(k["bild"], "bild")}
                    for k in kapitel],
    }
    schreibe = lambda name, inhalt: (ziel / name).write_text(json.dumps(inhalt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    schreibe("aufgaben.json", aufgaben)
    schreibe("geschichte.json", geschichte)
    narration, hat_audio = audio_zuordnen(ordner, ziel, p, aufgaben, geschichte["kapitel"])
    schreibe("narration.json", narration)
    # Mitgelieferte Sprache wird nicht mit Piper vermischt, außer das Paket verlangt es ("piper_ergaenzen": true).
    schreibe("vertonung.json", {"piper": bool(p.get("piper_ergaenzen", not hat_audio))})
    (ziel / "index.html").write_text(seite(p, {"start": start[len("./bilder/"):], "ende": ende[len("./bilder/"):]}), encoding="utf-8")
    thema = next(t for pr in katalog["programme"] if pr["id"] == p.get("programm", "mathe2") for t in pr["themengebiete"] if t["id"] == p["thema"])
    (ziel / "LEHRPLAN.md").write_text(
        f"# {p['titel']}\n\nThemengebiet: {thema['titel']} ({thema['lehrplan']})\n\n| Aufgabe | Bezug zum LehrplanPLUS |\n| --- | --- |\n" +
        "".join(f"| {i} | {t} |\n" for i, t in lehrplan), encoding="utf-8")
    eintrag = {"id": p["id"], "programm": p.get("programm", "mathe2"), "thema": p["thema"], "titel": p["titel"],
               "untertitel": p["untertitel"], "figur": p["figur"], "pfad": f"/inhalte/{p['id']}/?start=1",
               "bild": f"/inhalte/{p['id']}/bilder/{start[len('./bilder/'):]}", "aufgaben": len(aufgaben), "quelle": "paket"}
    katalog["geschichten"] = [g for g in katalog["geschichten"] if g["id"] != p["id"]] + [eintrag]
    return eintrag


def ton_status(public, g):
    """Woher kommt der Ton einer Geschichte? Eigene Aufnahmen (mitgeliefert) oder Piper (wird hier erzeugt)."""
    ordner = next((o for o in (public / "inhalte" / g["id"], public / g["id"]) if o.is_dir()), None)
    if ordner is None:
        return "?"
    if (ordner / "episode.json").is_file():
        d = json.loads((ordner / "episode.json").read_text(encoding="utf-8"))
        clips = {p.stem for p in (ordner / "audio").glob("*.mp3")}
        erwartet = fino_episode.erwartete_clips(d)
        return f"eigene Aufnahmen, {sum(1 for c in erwartet if c in clips)} von {len(erwartet)} Clips"
    if g["id"] == "fino":
        return "eigene Aufnahmen (Basis)"
    try:
        import vertonen
        gesamt, fehlt, eigen = vertonen.status(ordner)
    except Exception as fehler:  # noqa: BLE001
        return f"unbekannt ({fehler})"
    if eigen:
        return "eigene Aufnahmen (Paket), Piper ergänzt nichts"
    if fehlt:
        return f"Piper, {fehlt} von {gesamt} Sätzen noch ohne Ton -> vertonen.sh"
    return f"Piper, alle {gesamt} Sätze vertont"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paket", nargs="?")
    ap.add_argument("--pruefen", action="store_true")
    ap.add_argument("--liste", action="store_true")
    ap.add_argument("--entfernen")
    ap.add_argument("--fino-piper-entfernen", action="store_true",
                    help="einmalig: importierte Fino-Geschichten im Geschichtenformat (von Piper vertont) entfernen; Fino-Episoden bleiben")
    ap.add_argument("--uebernehmen", metavar="ALTER_KATALOG", help="importierte Geschichten aus einem älteren Katalog übernehmen (bei Updates)")
    ap.add_argument("--ziel", default=str(WURZEL / "public"))
    a = ap.parse_args()
    public = Path(a.ziel)
    katalog_datei = public / "katalog.json"
    katalog = json.loads(katalog_datei.read_text(encoding="utf-8"))

    if a.liste:
        for g in katalog["geschichten"]:
            print(f"{g['id']:24} {g['thema']:12} {g['aufgaben']:3} Aufgaben  {g['titel']:28} Ton: {ton_status(public, g)}" + ("  [Paket]" if g.get("quelle") == "paket" else ""))
        return 0
    if a.uebernehmen:
        alt = json.loads(Path(a.uebernehmen).read_text(encoding="utf-8"))
        vorhanden = {g["id"] for g in katalog["geschichten"]}
        neu = [g for g in alt["geschichten"] if g.get("quelle") == "paket" and g["id"] not in vorhanden and (public / "inhalte" / g["id"]).is_dir()]
        katalog["geschichten"] += neu
        katalog_datei.write_text(json.dumps(katalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("Übernommen:", ", ".join(g["id"] for g in neu) or "nichts")
        return 0
    if a.fino_piper_entfernen:
        weg = [g for g in katalog["geschichten"] if g.get("quelle") == "paket" and g.get("figur") == "Fino"
               and (public / "inhalte" / g["id"] / "aufgaben.json").is_file() and not (public / "inhalte" / g["id"] / "episode.json").is_file()]
        for g in weg:
            shutil.rmtree(public / "inhalte" / g["id"], ignore_errors=True)
            print(f"Entfernt: {g['id']} ({g['titel']}), Fino-Geschichte im Piper-Format")
        katalog["geschichten"] = [g for g in katalog["geschichten"] if g not in weg]
        katalog_datei.write_text(json.dumps(katalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        if not weg:
            print("Keine Fino-Geschichte im Piper-Format gefunden.")
        return 0
    if a.entfernen:
        g = next((g for g in katalog["geschichten"] if g["id"] == a.entfernen), None)
        if not g or g.get("quelle") != "paket":
            print("Nur importierte Geschichten lassen sich entfernen.", file=sys.stderr)
            return 1
        shutil.rmtree(public / "inhalte" / a.entfernen, ignore_errors=True)
        katalog["geschichten"] = [x for x in katalog["geschichten"] if x["id"] != a.entfernen]
        katalog_datei.write_text(json.dumps(katalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("Entfernt:", a.entfernen)
        return 0
    if not a.paket:
        ap.error("Paket (Zip oder Ordner) angeben")
    with tempfile.TemporaryDirectory() as tmp:
        # Fertige Staffel-Folgen (geschichte.json + aufgaben.json + bilder) aus dem Content-Chat, einzeln oder mehrere.
        try:
            entpackt = entpacke(a.paket, tmp)
        except PaketFehler as fehler:
            print("FEHLER:", fehler, file=sys.stderr)
            return 1
        if staffel_uebernehmen.finde(entpackt) and not list(entpackt.rglob("paket.json")):
            fehler = staffel_uebernehmen.pruefe(entpackt, public)
            if fehler:
                print(f"{len(fehler)} Fehler, nichts gebaut:", file=sys.stderr)
                for f in fehler:
                    print("  -", f, file=sys.stderr)
                return 1
            folgen = staffel_uebernehmen.finde(entpackt)
            if a.pruefen:
                print(f"OK: {len(folgen)} Folge(n) bereit zum Einspielen")
                return 0
            ids = staffel_uebernehmen.uebernimm(entpackt, public, quelle="paket")
            print("VERTONEN: " + " ".join(ids))
            return 0
        try:
            pakete = lies_pakete(entpackt, tmp)
        except PaketFehler as fehler:
            print("FEHLER:", fehler, file=sys.stderr)
            return 1
        # Erst alles prüfen: Ein Add-on wird ganz oder gar nicht eingespielt.
        probleme = 0
        for ordner, p in pakete:
            fehler, warnung = (fino_episode.pruefe if p.get("typ") == "fino-episode" else pruefe)(ordner, p, katalog)
            for w in warnung:
                print(f"Hinweis ({p.get('id')}):", w)
            if fehler:
                probleme += len(fehler)
                print(f"{p.get('id')}: {len(fehler)} Fehler, nichts gebaut:", file=sys.stderr)
                for f in fehler:
                    print("  -", f, file=sys.stderr)
        if probleme:
            return 1
        zu_vertonen = []
        for ordner, p in pakete:
            if a.pruefen:
                print(f"OK: {p['titel']} ist baubar.")
                continue
            ersetzt = (public / "inhalte" / p["id"]).exists()
            eintrag = (fino_episode.baue if p.get("typ") == "fino-episode" else baue)(ordner, p, public, katalog)
            print(f"{'Ersetzt' if ersetzt else 'Neu'}: {eintrag['titel']} ({eintrag['aufgaben']} Aufgaben) in {eintrag['thema']} → {eintrag['pfad']}")
            if p.get("typ") != "fino-episode":
                vj = public / "inhalte" / p["id"] / "vertonung.json"
                if not vj.is_file() or json.loads(vj.read_text(encoding="utf-8")).get("piper", True):
                    zu_vertonen.append(p["id"])
        if not a.pruefen:
            katalog_datei.write_text(json.dumps(katalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            # Nur diese Geschichten braucht vertonen.sh; alle anderen haben eigenen Ton oder sind schon vertont.
            print("VERTONEN:", " ".join(zu_vertonen))
        return 0


if __name__ == "__main__":
    sys.exit(main())
