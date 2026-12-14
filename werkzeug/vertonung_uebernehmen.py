#!/usr/bin/env python3
"""Übernimmt bei Updates die schon erzeugte Piper-Sprache in die neue Programmversion.

Aufruf: python3 vertonung_uebernehmen.py <alter-public-ordner> <neuer-public-ordner>

Für jede Geschichte, die es in beiden Ordnern gibt: Die Dateien aus audio-piper/ wandern (ohne etwas zu überschreiben) in den neuen
Ordner, und die Einträge in narration.json, die auf sie zeigen, werden ergänzt. Danach muss vertonen.py nur noch neue oder geänderte
Sätze erzeugen. Aufnahmen, die mit der Geschichte selbst kommen (fertig vertonte Pakete, Fino), bleiben unberührt.
"""
import json
import shutil
import sys
from pathlib import Path


def uebernehmen(alt, neu):
    alt, neu = Path(alt), Path(neu)
    dateien = ordner = 0
    for narr in sorted(alt.rglob("narration.json")):
        rel = narr.parent.relative_to(alt)
        ziel = neu / rel
        if not ziel.is_dir() or "audio-piper" in rel.parts:
            continue
        quelle = narr.parent / "audio-piper"
        if quelle.is_dir():
            (ziel / "audio-piper").mkdir(exist_ok=True)
            for d in quelle.iterdir():
                if d.is_file() and not (ziel / "audio-piper" / d.name).exists():
                    shutil.copy2(d, ziel / "audio-piper" / d.name)
                    dateien += 1
        try:
            alt_eintraege = json.loads(narr.read_text(encoding="utf-8"))
            ziel_datei = ziel / "narration.json"
            neu_eintraege = json.loads(ziel_datei.read_text(encoding="utf-8")) if ziel_datei.is_file() else {}
        except ValueError:
            continue
        ergaenzt = 0
        for satz, wert in alt_eintraege.items():
            teile = wert if isinstance(wert, list) else [wert]
            if satz in neu_eintraege or not all(isinstance(t, str) and "audio-piper/" in t for t in teile):
                continue
            if all((ziel / "audio-piper" / Path(t).name).is_file() for t in teile):
                neu_eintraege[satz] = wert
                ergaenzt += 1
        if ergaenzt:
            ziel_datei.write_text(json.dumps(neu_eintraege, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            ordner += 1
    print(f"Vertonung übernommen: {dateien} Dateien, {ordner} Geschichten ergänzt.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    uebernehmen(*sys.argv[1:])
