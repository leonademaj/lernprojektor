#!/usr/bin/env python3
"""Vertont Geschichten offline mit Piper (lokale Sprachsynthese, kein Internet nötig).

Der Projektor spielt nur fertige Audiodateien ab. Dieses Werkzeug sammelt alle Sätze, die eine Geschichte
spricht (Szene, Frage, Hinweis, Lösungsweg, Ergebnis, Auftakt, Ende ...), erzeugt für jeden Satz eine Datei
in <Geschichte>/audio-piper/ und trägt sie in <Geschichte>/narration.json ein. Was schon eine Aufnahme hat,
bleibt unangetastet (Fino und die vorhandenen Mika-Dateien), neue oder geänderte Sätze werden ergänzt.

Aufruf (auf dem Pi, nach der Installation):
  bash /opt/lernprojektor/vertonen.sh                  alle Geschichten
  bash /opt/lernprojektor/vertonen.sh mika             nur eine Geschichte (Ordnername oder Katalog-Id)
  bash /opt/lernprojektor/vertonen.sh --neu            alles mit Piper neu erzeugen
  bash /opt/lernprojektor/vertonen.sh --zeige          nur zeigen, was fehlt

Stimmen je Sprecher stehen in stimmen.json (Modell, Tempo). Gibt es in der Geschichte eine sprechskript.csv
(id;sprecher;text), spricht jeder Sprecher mit seiner Stimme, alle anderen Sätze mit "erzaehlerin".
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
EINER = ["null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf", "zwölf",
         "dreizehn", "vierzehn", "fünfzehn", "sechzehn", "siebzehn", "achtzehn", "neunzehn"]
ZEHNER = {2: "zwanzig", 3: "dreißig", 4: "vierzig", 5: "fünfzig", 6: "sechzig", 7: "siebzig", 8: "achtzig", 9: "neunzig"}
# Diese Sätze setzt die Spiellogik selbst zusammen (public/mika/spiel.mjs und app.mjs).
FESTE_SAETZE = [
    "Richtig!",
    "Genau, das stimmt! Dafür bekommst du einen Stern.",
    "Gib eine ganze Zahl von 0 bis 100 ein.",
    "Probier’s mal so:",
    "Schauen wir uns den Rechenweg gemeinsam an.",
    "Schauen wir uns das gemeinsam an.",
]
SATZPAUSE = 0.7   # Sekunden Stille zwischen zwei Sätzen
STANDARD_SPRECHER = "erzaehlerin"


def zahlwort(n):
    if n < 20:
        return EINER[n]
    if n == 100:
        return "hundert"
    z, e = divmod(n, 10)
    return ZEHNER[z] if not e else ("ein" if e == 1 else EINER[e]) + "und" + ZEHNER[z]


def sprechtext(text):
    """Gleiche Umwandlung wie narrationText() in public/mika/sprache.mjs; sie bildet den Schlüssel in narration.json."""
    def zahl(m):
        n = int(m.group(0))
        return ("eins" if n == 1 else zahlwort(n)) if n <= 100 else m.group(0)
    text = re.sub(r"\b\d+\b", zahl, text)
    return (text.replace(" + ", " plus ").replace(" − ", " minus ").replace(" × ", " mal ").replace(" = ", " ergibt "))


def lade(pfad, standard):
    try:
        return json.loads(Path(pfad).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return standard


def alle_texte(wert):
    if isinstance(wert, str):
        yield wert
    elif isinstance(wert, list):
        for teil in wert:
            yield from alle_texte(teil)
    elif isinstance(wert, dict):
        for teil in wert.values():
            yield from alle_texte(teil)


def sammle(ordner):
    """Alle Sätze der Geschichte in der Reihenfolge, in der sie vorkommen."""
    aufgaben = lade(ordner / "aufgaben.json", [])
    geschichte = lade(ordner / "geschichte.json", {})
    sonder = lade(ordner / "sonder.json", {})   # Sonderrunde (dritter Stern): wird mitvertont
    anzahl_haupt = len(aufgaben) if isinstance(aufgaben, list) else 0
    aufgaben = (aufgaben if isinstance(aufgaben, list) else []) + (sonder.get("aufgaben", []) if isinstance(sonder, dict) else [])
    saetze = list(FESTE_SAETZE)
    if isinstance(sonder, dict):
        saetze.extend(alle_texte({k: v for k, v in sonder.items() if k != "aufgaben"}))
    kapitel = geschichte.get("kapitel") or [{"ab": 0, "auftakt": geschichte.get("start", "")}]
    for position, aufgabe in enumerate(aufgaben):
        hinweise = [aufgabe.get("hinweis", "")] + [aufgabe.get("extra_hinweis", {}).get("text", "")]
        for hinweis in filter(None, hinweise):
            saetze.append(f"Probier’s mal so: {hinweis}")
            saetze.append(f"Gib eine ganze Zahl von 0 bis 100 ein. {hinweis}")
        # Am Kapitelanfang liest die Wiedergabe Auftakt und Szene als einen Satz (Nora, Pakete).
        auftakt = next((k.get("auftakt", "") for k in kapitel if k.get("ab") == position), "")
        if auftakt:
            saetze.append(f"{auftakt} {aufgabe.get('szene', '')}".strip())
        if aufgabe.get("folge") and position == 0 and kapitel[0].get("auftakt"):
            zahlen = ", ".join(str(z) for z in aufgabe["folge"])
            saetze.append(f"{kapitel[0]['auftakt']} {aufgabe.get('szene', '')} Die Zahlen sind: {zahlen}.")
        if aufgabe.get("weg"):
            # Deutsch spricht „das“ statt „den Rechenweg“ (public/mika/spiel.mjs: deutschFeedback).
            vorspann = "Schauen wir uns das gemeinsam an." if geschichte.get("programm", "mathe2") != "mathe2" else "Schauen wir uns den Rechenweg gemeinsam an."
            saetze.append(f"{vorspann} {aufgabe['weg']}")
        if aufgabe.get("folge"):
            zahlen = ", ".join(str(z) for z in aufgabe["folge"])
            saetze.append(f"{aufgabe.get('szene', '')} Die Zahlen sind: {zahlen}.".replace("  ", " ").strip())
        saetze.extend(alle_texte({k: v for k, v in aufgabe.items() if k not in ("bild", "darstellung", "lehrplan")}))
    saetze.extend(alle_texte({k: v for k, v in geschichte.items() if not k.endswith(("bild", "bilder")) and k != "illustrationen"}))
    saetze.extend(alle_texte(lade(ordner / "narration.json", {}).keys()))
    saetze.extend(gemerkte_luecken(ordner))
    gesehen, ergebnis = set(), []
    for satz in saetze:
        satz = sprechtext(satz.strip())
        # Bild- und Dateipfade, Ids und Einzelwörter ohne Satzcharakter werden nicht gesprochen.
        if len(satz) < 3 or satz in gesehen or re.match(r"^(\./|/|https?:)", satz) or re.search(r"\.(webp|png|jpe?g|mp3|wav)$", satz):
            continue
        if not satz.endswith(("!", ".", "?", ":")) or " " not in satz and len(satz) < 6:
            continue  # Überschriften und Layoutwörter haben kein Satzzeichen am Ende
        gesehen.add(satz)
        ergebnis.append(satz)
    return ergebnis


def gemerkte_luecken(ordner):
    """Sätze, die der Projektor beim Spielen ohne Aufnahme sprechen wollte (Pi: /var/lib/lernprojektor/fehlt.jsonl)."""
    ergebnis = []
    for pfad in (Path(os.environ.get("STATE_DIRECTORY") or "/var/lib/lernprojektor") / "fehlt.jsonl",):
        try:
            for zeile in pfad.read_text(encoding="utf-8").splitlines():
                eintrag = json.loads(zeile)
                if eintrag.get("modul") == ordner.name:
                    ergebnis.append(eintrag["text"])
        except (OSError, ValueError, KeyError):
            continue
    return ergebnis


def lese_skript(ordner):
    """sprechskript.csv: id;sprecher;text -> {sprechtext: (id, sprecher)}"""
    datei = ordner / "sprechskript.csv"
    zuordnung = {}
    if not datei.is_file():
        return zuordnung
    for zeile in datei.read_text(encoding="utf-8-sig").splitlines():
        # id;sprecher;text  oder  id;sprecher;rolle;text
        teile = [t.strip() for t in zeile.split(";", 3)]
        if len(teile) == 4:
            teile = [teile[0], teile[1], teile[3]]
        if len(teile) == 3 and teile[0].lower() != "id" and teile[2]:
            zuordnung[sprechtext(teile[2])] = (re.sub(r"[^a-zA-Z0-9_-]", "", teile[0]) or None, teile[1].lower() or STANDARD_SPRECHER)
    return zuordnung


class Stimmen:
    def __init__(self, konfig, ordner_modelle):
        self.konfig = konfig
        self.ordner = ordner_modelle
        self.geladen = {}
        try:
            import piper_tts as piper
        except ImportError:
            try:
                import piper
            except ImportError:
                raise SystemExit("Piper ist nicht installiert. Auf dem Pi legt die Installation es in /opt/lernprojektor/venv ab "
                                 "(bash install.sh --sprache). Dieses Werkzeug mit /opt/lernprojektor/venv/bin/python starten.")
        self.piper = piper

    def modell(self, name):
        pfad = self.ordner / f"{name}.onnx"
        if not pfad.is_file():
            raise SystemExit(f"Stimme {name} fehlt in {self.ordner}. Einmalig mit Internet: bash vorrat/stimmen-laden.sh "
                             "(Mac oder Pi), dann Installation oder bash vertonen.sh erneut.")
        if name not in self.geladen:
            self.geladen[name] = self.piper.PiperVoice.load(str(pfad))
        return self.geladen[name]

    def einstellung(self, sprecher):
        k = self.konfig.get(sprecher) or self.konfig.get(STANDARD_SPRECHER) or {}
        return k.get("stimme") or k.get("modell") or "de_DE-thorsten-medium", float(k.get("tempo", 1.0))

    def spreche(self, text, sprecher, ziel_wav):
        """Schreibt die Sprache als WAV und gibt die Tonhöhenverschiebung (Halbtöne) des Sprechers zurück."""
        name, tempo = self.einstellung(sprecher)
        if not (self.ordner / f"{name}.onnx").is_file():
            sprecher = STANDARD_SPRECHER
            name, tempo = self.einstellung(sprecher)
        stimme = self.modell(name)
        k = self.konfig.get(sprecher) or {}
        sprecher_id = None
        if k.get("sprecher") is not None:
            karte = getattr(getattr(stimme, "config", None), "speaker_id_map", None) or {}
            sprecher_id = karte.get(k["sprecher"], 0)
        # length_scale > 1 = langsamer. Tempo 1.1 heißt: 10 % schneller.
        # Für Kinder: deutliche Pausen zwischen den Sätzen, etwas ruhigere Betonung (weniger Rauschen in der Stimme).
        config = self.piper.SynthesisConfig(length_scale=1.0 / tempo, speaker_id=sprecher_id, noise_scale=0.55, noise_w_scale=0.7,
                                            sentence_silence=SATZPAUSE)
        with wave.open(str(ziel_wav), "wb") as wav:
            stimme.synthesize_wav(text, wav, syn_config=config)
        return float(k.get("tonhoehe", 0))


def zu_mp3(wav, mp3, tonhoehe=0.0):
    if not shutil.which("ffmpeg"):
        return None
    filt = "loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.35"
    if tonhoehe:
        with wave.open(str(wav)) as w:
            rate = w.getframerate()
        f = 2 ** (tonhoehe / 12)
        filt = f"asetrate={rate * f:.0f},aresample={rate},atempo={1 / f:.5f}," + filt
    ergebnis = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", filt, "-ac", "1", "-ar", "44100",
                               "-codec:a", "libmp3lame", "-q:a", "4", str(mp3)])
    return mp3 if ergebnis.returncode == 0 and mp3.is_file() else None


def status(ordner):
    """-> (gesamt, ohne_aufnahme, eigener_ton). eigener_ton: Die Geschichte kommt mit fertigen Aufnahmen, Piper ergänzt nichts."""
    if lade(ordner / "vertonung.json", {}).get("piper") is False:
        return 0, 0, True
    narration = lade(ordner / "narration.json", {})
    saetze = sammle(ordner)
    saetze += [s for s in lese_skript(ordner) if s not in saetze]
    bezug = ordner.parent if ordner.name == "einstieg" else ordner

    def da(satz):
        wert = narration.get(satz)
        teile = wert if isinstance(wert, list) else [wert]
        return bool(wert) and all((bezug / t).is_file() for t in teile)
    return len(saetze), sum(1 for s in saetze if not da(s)), False


def vertone(ordner, stimmen, neu, nur_zeigen):
    if lade(ordner / "vertonung.json", {}).get("piper") is False:
        print(f"{ordner.name}: eigene Sprache aus dem Paket, Piper wird nicht ergänzt")
        return 0
    narration_pfad = ordner / "narration.json"
    narration = lade(narration_pfad, {})
    skript = lese_skript(ordner)
    ziel = ordner / "audio-piper"
    saetze = sammle(ordner)
    for satz in skript:
        if satz not in saetze:
            saetze.append(satz)
    # Pfade in narration.json gelten von der Seite aus: beim Einstieg ist das der Ordner mika/, sonst die Geschichte selbst.
    bezug = ordner.parent if ordner.name == "einstieg" else ordner
    vorsatz = "./" + (ordner.relative_to(bezug).as_posix() + "/" if bezug != ordner else "")
    def vorhanden_in(satz):
        wert = narration.get(satz)
        teile = wert if isinstance(wert, list) else [wert]
        return bool(wert) and all((bezug / t).is_file() for t in teile)
    benoetigt = [s for s in saetze if neu or not vorhanden_in(s)]
    print(f"{ordner.name}: {len(saetze)} Sätze, {len(benoetigt)} ohne Aufnahme")
    if nur_zeigen or not benoetigt:
        for s in benoetigt if nur_zeigen else []:
            print("   fehlt:", s)
        return 0
    ziel.mkdir(exist_ok=True)
    erzeugt = 0
    try:
        with tempfile.TemporaryDirectory() as tmp:
            for satz in benoetigt:
                kennung, sprecher = skript.get(satz, (None, STANDARD_SPRECHER))
                hash_name = "s-" + hashlib.sha1(f"{sprecher}|{satz}".encode()).hexdigest()[:10]
                name = kennung or hash_name
                # Dateien mit Hash-Namen gehören genau zu diesem Satz und dieser Stimme und werden wiederverwendet.
                vorhanden = [] if neu or kennung else [d for d in (ziel / f"{name}.mp3", ziel / f"{name}.wav") if d.is_file()]
                if vorhanden:
                    datei = vorhanden[0]
                else:
                    wav = Path(tmp) / f"{name}.wav"
                    tonhoehe = stimmen.spreche(satz, sprecher, wav)
                    datei = zu_mp3(wav, ziel / f"{name}.mp3", tonhoehe)
                    if not datei:
                        datei = ziel / f"{name}.wav"
                        shutil.copyfile(wav, datei)
                    erzeugt += 1
                    print(f"   {sprecher}: {satz[:60]}")
                narration[satz] = vorsatz + "audio-piper/" + datei.name
    finally:
        # Auch bei Abbruch bleibt erhalten, was schon fertig ist.
        narration_pfad.write_text(json.dumps(narration, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Dateien in audio-piper, auf die nichts mehr zeigt (Satz wurde geändert), werden aufgeräumt.
    benutzt = {Path(p).name for w in narration.values() for p in (w if isinstance(w, list) else [w]) if "audio-piper/" in p}
    for datei in ziel.iterdir():
        if datei.name not in benutzt:
            datei.unlink()
    return erzeugt


def geschichten(public, auswahl):
    ordner = [public / "mika", public / "mika" / "einstieg", public / "muster"]
    inhalte = public / "inhalte"
    if inhalte.is_dir():
        ordner += sorted(p for p in inhalte.iterdir() if p.is_dir())
    ordner = [o for o in ordner if (o / "aufgaben.json").is_file()]
    if auswahl:
        ordner = [o for o in ordner if o.name == auswahl]
        if not ordner:
            raise SystemExit(f"Geschichte {auswahl} nicht gefunden.")
    return ordner


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("geschichte", nargs="?", help="Ordnername, sonst alle")
    p.add_argument("--neu", action="store_true", help="auch vorhandene Piper-Aufnahmen neu erzeugen")
    p.add_argument("--zeige", action="store_true", help="nur anzeigen, was fehlt")
    p.add_argument("--ziel", default=str(WURZEL / "public"), help="public-Ordner")
    p.add_argument("--stimmen", default=os.environ.get("STIMMEN") or "", help="Ordner mit den .onnx-Stimmen")
    a = p.parse_args()
    public = Path(a.ziel)
    kandidaten = [Path(a.stimmen)] if a.stimmen else [public.parent / "stimmen", WURZEL / "vorrat" / "stimmen"]
    modelle = next((k for k in kandidaten if k.is_dir()), kandidaten[0])
    konfig = lade(WURZEL / "werkzeug" / "stimmen.json", {})
    stimmen = None if a.zeige else Stimmen(konfig, modelle)
    gesamt = sum(vertone(o, stimmen, a.neu, a.zeige) for o in geschichten(public, a.geschichte))
    if not a.zeige:
        print(f"Fertig: {gesamt} Sätze vertont.")


if __name__ == "__main__":
    main()
