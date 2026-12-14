# Digitaler Lernprojektor

Matheabenteuer für Klasse 2, aufgebaut nach dem LehrplanPLUS. Der Raspberry Pi 5 läuft ohne Internet; Vercel ist
vorerst außen vor.

**Ablauf am Gerät:** Projektor starten → Figur auf das Lesegerät stellen (oder 1 · ▲ Grün) → *Mathe · 2. Klasse* →
Themengebiet wählen (Tasten 1 bis 4, Weiß = zurück) → Geschichte mit ihren Aufgaben. Mehr als vier Einträge
blättert die vierte Taste weiter.

| Themengebiet (Lehrplan) | Geschichte |
| --- | --- |
| Zählen und Zahlenfolgen | Nora und das Rad fürs Werkstattfest |
| Plus und Minus | Mika und der Sternenleuchtturm |
| Einmaleins | Fino und Pip |
| Größen und Messen · Raum und Form · Daten und Zufall | werden angezeigt, sobald es eine Geschichte dafür gibt |

**Neue Geschichten:** Zip mit `paket.json` und Bildern, der Importer prüft und baut alles Weitere. Siehe
[PAKET-FORMAT.md](PAKET-FORMAT.md). Auf dem Pi: `bash /opt/lernprojektor/paket-einspielen.sh paket.zip`.

## Zuerst auf Vercel testen

`vercel.json` liefert `public/` als statische Website aus. Öffne die Preview im Vercel-Projekt `lernprojektor`. Wähle eine Geschichte und starte sie auf der nächsten Seite. Der gesonderte Klick erlaubt dem Browser, den Ton abzuspielen.

Die Farbtasten lassen sich anklicken oder mit **1–4** auslösen. **5** öffnet das Spielmenü. Richtige Antworten führen automatisch weiter. Bei zwei falschen Antworten zeigt die Geschichte den Rechenweg. Mit Gelb geht es danach weiter. Fino bietet unter `/fino/?team=1` ein Bedienfeld für begleitete Tests.

In Browsern mit Spracherkennung kannst du **Antwort sprechen** wählen oder **Sprachsteuerung an** aktivieren. Dann öffnet das Mikrofon nach der Ansage. Der Browser kann die Aufnahme an seinen Erkennungsdienst übertragen. Die Farbtasten stehen in jedem Fall zur Verfügung.

Lokal lässt sich die Vercel-Variante aus demselben Stand simulieren:

```sh
python3 -m http.server 9875 --bind 127.0.0.1 --directory public
```

Öffne [http://127.0.0.1:9875](http://127.0.0.1:9875).

Ein verlassenes Abenteuer lässt sich fortsetzen. Unter `/erwachsene.html` stehen Lautstärke und die anonymen Beobachtungen je Runde (in der Vorschau nur im eigenen Browser), auf dem Pi zusätzlich Gerätestatus und Kartenzuordnung. Die Zuordnung zum Lehrplan steht in [LEHRPLAN.md](LEHRPLAN.md), der Ablauf für den Test zu Hause in [TESTPLAN.md](TESTPLAN.md).

## Automatische Prüfungen

```sh
python3 -m unittest discover tests   # Dienst, Sprachlogik, Inhalte
tests/durchlauf.sh                   # alle Abenteuer auf einem nachgebildeten Pi (Node + Playwright, ca. 8 Minuten)
```

## Danach auf den Raspberry Pi

Lade den geprüften GitHub-Stand als ZIP herunter und entpacke ihn auf dem Pi. Der enthaltene Installer richtet den lokalen Dienst und Chromium im Kioskmodus ein. Bilder, Audios und Aufgaben werden direkt aus `public/` übernommen. Beim Spielen braucht der Pi kein Internet. Physische Taster, NFC und die Steuerung per SSH-Tunnel hängen am lokalen Dienst. Verkabelung der Tasten und des NFC-Moduls steht in [ANSCHLUSS.md](ANSCHLUSS.md), Installation und Hardwareprüfung in [RASPBERRY-PI.md](RASPBERRY-PI.md).

Für einen Test ohne Hardware startet `python3 server.py` den Pi-Modus unter [http://127.0.0.1:8765](http://127.0.0.1:8765).
