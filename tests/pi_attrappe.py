"""Der echte Dienst mit nachgebildeten Tasten, Karten und Mikrofon (für Tests ohne Pi).

Spiel: http://127.0.0.1:8765 · Steuerung: http://127.0.0.1:8799/button/1,
/card/AAAAAAA1, /card/ (abnehmen), /sage/vierzehn
"""
import json
import shutil
import sys
import tempfile
import threading
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

REPO = Path(__file__).resolve().parent.parent
ZIEL = Path(tempfile.mkdtemp(prefix="lernprojektor-test-"))
shutil.copytree(REPO / "public", ZIEL / "public")
for datei in ("server.py", "sprache.py", "pn532.py", "lernpfade.json"):
    shutil.copy(REPO / datei, ZIEL / datei)
(ZIEL / "public/version.txt").write_text("testbau")
sys.path.insert(0, str(ZIEL))
sys.dont_write_bytecode = True
import server  # noqa: E402
import sprache  # noqa: E402

server.CONFIG = ZIEL / "cards.json"
server.CONFIG.write_text(json.dumps({"AAAAAAA1": "mika", "AAAAAAA2": "fino", "AAAAAAA3": "muster"}))
gesagt = []


class Erkenner:
    def __init__(self, woerter):
        self.woerter = woerter

    def AcceptWaveform(self, block):
        return bool(gesagt)

    def Result(self):
        wort = gesagt.pop(0)
        return json.dumps({"text": wort if wort in self.woerter else "[unk]"})


STUMM = [sys.executable, "-c",
         "import sys,time\nwhile True:\n sys.stdout.buffer.write(bytes(4000)); sys.stdout.flush(); time.sleep(0.1)"]
state = server.State()
state.reader = state.gpio = "ready"
state.ohr = sprache.Ohr(state.push, Erkenner, aufnahme=STUMM)


class Steuerung(BaseHTTPRequestHandler):
    def do_GET(self):
        _, art, *wert = self.path.split("/")
        if art == "button":
            state.taste_runter(int(wert[0]))
            state.taste_hoch(int(wert[0]))
        elif art == "halten":
            state.taste_runter(int(wert[0]))
        elif art == "loslassen":
            state.taste_hoch(int(wert[0]))
        elif art == "einstellung":
            server.schreibe_json("einstellungen.json", {**server.lese_json(server.DATEN / "einstellungen.json"), wert[0]: wert[1]})
        elif art == "card":
            state.scan("ready", wert[0] if wert and wert[0] else None)
        elif art == "card2":
            state.scan("ready", wert[0] if wert and wert[0] else None, 2)
        elif art == "sage":
            gesagt.append(unquote(wert[0]))
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


class Spiel(server.Handler):
    def log_message(self, *args):
        pass


threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", 8799), Steuerung).serve_forever, daemon=True).start()
try:
    ThreadingHTTPServer(("127.0.0.1", 8765), partial(Spiel, state=state)).serve_forever()
finally:
    shutil.rmtree(ZIEL, ignore_errors=True)
