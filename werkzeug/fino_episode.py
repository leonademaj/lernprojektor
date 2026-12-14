"""Fino-Episoden (Einmaleins-Reihen) importieren.

Eine Episode kommt als Zip in diesem Aufbau, genau wie sie aus dem Content-Chat kommt:

    fino/episode_NN.json        Episodendaten (abschnitte, zeilen, aufgabe)
    fino/bilder/epNN_b1.jpg …   ein Szenenbild je Abschnitt (auch .png/.webp, wird zu .jpg), optional zaehl_<tier>.png
    fino/audio/epNN_*.mp3       fertige Aufnahmen (Clip-Namen siehe LIESMICH der Episode)

Die Episode landet in public/inhalte/fino-epNN/ (überlebt Updates wie jede importierte Geschichte) und erscheint im Menü
unter Einmaleins. Fehlende Clips sind kein Fehler: Die Seite zeigt dann den Text und wartet kurz. Eine zweite Zip mit
derselben Episode ergänzt/ersetzt Dateien, vorhandene Aufnahmen und Zählbilder bleiben liegen.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

ID_EPISODE = re.compile(r"^ep\d{2}$")
PLATZHALTER = {"anzahl", "Anzahl", "reihe", "Reihe", "ergebnis", "halb", "Halb"}
BILD_EXT = (".jpg", ".jpeg", ".png", ".webp")
MAX_DATEI = 25 * 1024 * 1024
ANZAHLEN = range(2, 11)


def finde(ordner):
    """Alle episode_NN.json unterhalb des Ordners."""
    return sorted(p for p in Path(ordner).rglob("episode_*.json") if "__MACOSX" not in p.parts)


def lies(datei):
    daten = json.loads(Path(datei).read_text(encoding="utf-8"))
    return {"typ": "fino-episode", "id": f"fino-{daten.get('id')}", "titel": daten.get("titel"), "daten": daten}


def _platzhalter(text, wo, fehler):
    for name in re.findall(r"\{(\w+)\}", text):
        if name not in PLATZHALTER:
            fehler.append(f"{wo}: unbekannter Platzhalter {{{name}}}")


def _bild_datei(ordner, name):
    for ext in BILD_EXT:
        d = ordner / "bilder" / f"{name}{ext}"
        if d.is_file():
            return d
    return None


def erwartete_clips(daten):
    """Alle Clip-Namen, die die Episode abspielen kann."""
    ep = daten["id"]
    ids = []
    for ab in daten["abschnitte"]:
        ids += [z["id"] for z in ab.get("zeilen", [])]
        a = ab.get("aufgabe")
        if not a:
            continue
        hid = ab["id"]
        ids += [f"{ep}_{hid}_lob_{k}" for k in range(1, len(a["lob"]) + 1)]
        if a.get("gemischt"):
            for v in a["varianten"]:
                ids.append(f"{ep}_{hid}_tipp_{v}")
                ids += [f"{ep}_{hid}_frage_{v}_{n:02d}" for n in ANZAHLEN]
                ids += [f"{ep}_{hid}_loesung_{v}_{n:02d}" for n in ANZAHLEN]
        else:
            ids.append(f"{ep}_{hid}_tipp")
            ids += [f"{ep}_{hid}_frage_{v}_{n:02d}" for v in a["fragen"] for n in ANZAHLEN]
            ids += [f"{ep}_{hid}_loesung_{n:02d}" for n in ANZAHLEN]
    return ids


def pruefe(ordner, e, katalog):
    """-> (fehler, hinweise). Ordner ist der Ordner, in dem episode_NN.json liegt."""
    d, fehler, hinweise = e["daten"], [], []
    if not isinstance(d.get("id"), str) or not ID_EPISODE.match(d["id"]):
        fehler.append("id: muss wie ep02 aussehen")
        return fehler, hinweise
    if not isinstance(d.get("titel"), str) or not d["titel"].strip():
        fehler.append("titel fehlt")
    if not isinstance(d.get("abschnitte"), list) or not d["abschnitte"]:
        fehler.append("abschnitte fehlen")
        return fehler, hinweise
    ids = set()
    bilder = set()
    for ab in d["abschnitte"]:
        wo = f"Abschnitt {ab.get('id')}"
        if not isinstance(ab.get("id"), str) or not re.match(r"^[a-z0-9]+$", ab["id"]) or ab["id"] in ids:
            fehler.append(f"{wo}: id fehlt oder doppelt")
            continue
        ids.add(ab["id"])
        if ab.get("typ") not in ("story", "hindernis"):
            fehler.append(f"{wo}: typ muss story oder hindernis sein")
        if not isinstance(ab.get("bild"), str):
            fehler.append(f"{wo}: bild fehlt")
        else:
            bilder.add(ab["bild"])
        for b in ab.get("bildwechsel", []):
            bilder.add(b.get("bild"))
        if not isinstance(ab.get("zeilen"), list):
            fehler.append(f"{wo}: zeilen fehlen")
        else:
            for z in ab["zeilen"]:
                if not (isinstance(z.get("id"), str) and isinstance(z.get("sprecher"), str) and isinstance(z.get("text"), str) and z["text"].strip()):
                    fehler.append(f"{wo}: Zeile ohne id, sprecher oder text")
        if ab.get("typ") != "hindernis":
            continue
        a = ab.get("aufgabe")
        if not isinstance(a, dict):
            fehler.append(f"{wo}: aufgabe fehlt")
            continue
        if not (isinstance(a.get("anzahl"), int) and 1 <= a["anzahl"] <= 10):
            fehler.append(f"{wo}: aufgabe.anzahl muss 1 bis 10 sein")
        if not isinstance(a.get("bonus", 0), int) or not -2 <= a.get("bonus", 0) <= 2:
            fehler.append(f"{wo}: aufgabe.bonus muss -2 bis 2 sein")
        if not (isinstance(a.get("lob"), list) and a["lob"] and all(isinstance(t, str) and t.strip() for t in a["lob"])):
            fehler.append(f"{wo}: aufgabe.lob braucht mindestens einen Satz")
        if not isinstance(a.get("lobSprecher"), str):
            fehler.append(f"{wo}: aufgabe.lobSprecher fehlt")
        if a.get("gemischt"):
            varianten = a.get("varianten")
            if not (isinstance(varianten, dict) and len(varianten) >= 2):
                fehler.append(f"{wo}: gemischt braucht varianten mit mindestens zwei Einträgen")
                continue
            teile = [(f"{wo}/{n}", v, ("frage",)) for n, v in varianten.items()]
            for n in varianten:
                if not re.match(r"^[a-z]+$", n):
                    fehler.append(f"{wo}: Variantenname {n} nur aus Kleinbuchstaben")
        else:
            teile = [(wo, a, ())]
            f = a.get("fragen")
            if not (isinstance(f, dict) and set(f) >= {"A", "B"}):
                fehler.append(f"{wo}: aufgabe.fragen braucht A und B")
            else:
                for t in f.values():
                    _platzhalter(t, wo, fehler)
        for name, t, _ in teile:
            if not (isinstance(t.get("faktor"), int) and 2 <= t["faktor"] <= 10):
                fehler.append(f"{name}: faktor muss 2 bis 10 sein")
            for feld in ("tipp", "loesung", "loesungSprecher", "tier"):
                if not isinstance(t.get(feld), str) or not t[feld].strip():
                    fehler.append(f"{name}: {feld} fehlt")
                elif feld in ("tipp", "loesung"):
                    _platzhalter(t[feld], name, fehler)
            if a.get("gemischt"):
                if not isinstance(t.get("frage"), str) or not t["frage"].strip():
                    fehler.append(f"{name}: frage fehlt")
                else:
                    _platzhalter(t["frage"], name, fehler)
            if isinstance(t.get("tier"), str) and not re.match(r"^[a-z0-9_]+$", t["tier"]):
                fehler.append(f"{name}: tier nur aus a-z, 0-9 und _")
    for b in sorted(x for x in bilder if x):
        if _bild_datei(ordner, b) is None:
            fehler.append(f"Bild fehlt: bilder/{b}.jpg")
    audio = ordner / "audio"
    vorhanden = {p.stem for p in audio.glob("*.mp3")} if audio.is_dir() else set()
    fremd = [p.name for p in audio.glob("*") if p.is_file() and p.suffix.lower() != ".mp3"] if audio.is_dir() else []
    if fremd:
        hinweise.append(f"audio: nur .mp3 wird abgespielt, ignoriert: {', '.join(sorted(fremd)[:5])}")
    if not fehler:
        erwartet = erwartete_clips(d)
        fehlt = [c for c in erwartet if c not in vorhanden]
        if fehlt:
            hinweise.append(f"{len(fehlt)} von {len(erwartet)} Clips fehlen (dort wird der Text gezeigt), z. B. {', '.join(fehlt[:4])}")
        else:
            hinweise.append(f"alle {len(erwartet)} Clips vorhanden")
    for p in (ordner / "bilder").glob("*") if (ordner / "bilder").is_dir() else []:
        if p.is_file() and p.stat().st_size > MAX_DATEI:
            fehler.append(f"{p.name} ist größer als 25 MB")
    for p in audio.glob("*.mp3") if audio.is_dir() else []:
        if p.stat().st_size > MAX_DATEI:
            fehler.append(f"{p.name} ist größer als 25 MB")
    return fehler, hinweise


def _als_jpg(quelle, ziel):
    if quelle.suffix.lower() in (".jpg", ".jpeg"):
        shutil.copyfile(quelle, ziel)
        return
    try:
        from PIL import Image
        Image.open(quelle).convert("RGB").save(ziel, "JPEG", quality=90)
        return
    except ImportError:
        pass
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(quelle), "-q:v", "3", str(ziel)], capture_output=True)
    if r.returncode:
        raise SystemExit(f"{quelle.name} konnte nicht in JPG umgewandelt werden (weder Pillow noch ffmpeg).")


def baue(ordner, e, ziel_public, katalog):
    d = e["daten"]
    ziel = ziel_public / "inhalte" / e["id"]
    (ziel / "bilder").mkdir(parents=True, exist_ok=True)
    (ziel / "audio").mkdir(exist_ok=True)
    (ziel / "episode.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    bilder = {ab["bild"] for ab in d["abschnitte"]} | {b["bild"] for ab in d["abschnitte"] for b in ab.get("bildwechsel", [])}
    for name in bilder:
        _als_jpg(_bild_datei(ordner, name), ziel / "bilder" / f"{name}.jpg")
    for p in (ordner / "bilder").glob("zaehl_*.png"):
        shutil.copyfile(p, ziel / "bilder" / p.name)
    for p in (ordner / "audio").glob("*.mp3") if (ordner / "audio").is_dir() else []:
        shutil.copyfile(p, ziel / "audio" / p.name)
    faktoren = sorted({t["faktor"] for ab in d["abschnitte"] if "aufgabe" in ab
                       for t in ([ab["aufgabe"]] + list(ab["aufgabe"].get("varianten", {}).values())) if "faktor" in t})
    namen = " und ".join([", ".join(map(str, faktoren[:-1])), str(faktoren[-1])]) if len(faktoren) > 1 else "".join(map(str, faktoren))
    aufgaben = sum(ab["aufgabe"]["anzahl"] for ab in d["abschnitte"] if "aufgabe" in ab)
    erstes = d["abschnitte"][0]["bild"]
    eintrag = {"id": e["id"], "programm": "mathe2", "thema": "einmaleins", "titel": d["titel"],
               "untertitel": d.get("untertitel") or f"Fino und Pip · Einmaleins mit {namen}",
               "figur": "Fino", "pfad": f"/fino/?ep={e['id']}&start=1",
               "bild": f"/inhalte/{e['id']}/bilder/{erstes}.jpg", "aufgaben": aufgaben, "quelle": "paket"}
    katalog["geschichten"] = [g for g in katalog["geschichten"] if g["id"] != e["id"]] + [eintrag]
    return eintrag
