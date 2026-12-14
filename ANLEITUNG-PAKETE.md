# Anleitung: Geschichten-Pakete für den Lernprojektor bauen

Diese Anleitung ist für Claude (oder Menschen), die Geschichten für den Lernprojektor vorbereiten. Ergebnis ist **eine
Zip-Datei**, die auf dem Raspberry Pi mit einem Befehl eingespielt wird. Danach erscheint die Geschichte automatisch im
Mathe-Menü im richtigen Themengebiet. Der Rest des Geräts (Programm, Tasten, NFC-Karten) wird nie angefasst.

## Worum es geht

Der Lernprojektor ist ein Raspberry Pi 5 mit Beamer für Kinder der 2. Klasse (LehrplanPLUS Bayern, Mathematik). Die Kinder
stellen eine Figur auf das Lesegerät, wählen mit fünf Farbtasten ein Themengebiet und eine Geschichte und lösen darin
Rechenaufgaben. Bedient wird nur mit den Tasten, gelesen wird kaum: Bild, gesprochener Text und Rechnung müssen dasselbe
zeigen.

## Ergebnis: Zip-Struktur

Eine Geschichte:

```
hanna-nuesse.zip
├── paket.json
├── bilder/
│   ├── start.webp   (png, jpg, webp; 16:9, mindestens 1920 × 1080)
│   ├── aufgabe-1.webp
│   └── ende.webp
└── audio/           (nur wenn schon vertont, sonst weglassen)
    ├── start.mp3
    └── aufgabe-1-szene.mp3 ...
```

Mehrere Geschichten in einem Zip: je Geschichte ein Ordner mit eigener `paket.json`, `bilder/` und ggf. `audio/`. Das
Zip wird **ganz oder gar nicht** eingespielt, ein Fehler stoppt alles.

## paket.json

```json
{
  "id": "hanna-nuesse",
  "titel": "Hanna und die Nusswette",
  "untertitel": "Plus und Minus bis 100",
  "figur": "Hanna",
  "thema": "plusminus",
  "start": "Hanna sammelt Nüsse für den Winter. Hilfst du ihr beim Zählen?",
  "bild_start": "bilder/start.webp",
  "ende_titel": "Der Vorrat reicht!",
  "ende": "Hanna hat genug Nüsse für den Winter.",
  "bild_ende": "bilder/ende.webp",
  "weiter_letzte": "Abschließen",
  "kapitel": [
    { "ab": 0, "titel": "Im Wald", "auftakt": "Zuerst sammelt Hanna Nüsse im Wald.", "bild": "bilder/wald.webp" }
  ],
  "aufgaben": [
    {
      "typ": "plus", "a": 12, "b": 5,
      "szene": "Hanna hat 12 Nüsse. Sie findet 5 dazu.",
      "frage": "Wie viele Nüsse hat Hanna jetzt?",
      "hinweis": "Zähl von zwölf aus fünf weiter: dreizehn, vierzehn, fünfzehn, sechzehn, siebzehn.",
      "weg": "Zwölf plus fünf sind siebzehn.",
      "ergebnis": "Siebzehn Nüsse liegen im Korb.",
      "falsch": [16, 18, 7],
      "bild": "bilder/aufgabe-1.webp",
      "lehrplan": "1 Zahlen und Operationen · Addition im Zahlenraum bis 20"
    }
  ]
}
```

Felder:

- `id`: a–z, 0–9, Bindestrich, 2–41 Zeichen; Ordnername auf dem Pi. **Gleiche id ersetzt die Geschichte.** Nicht erlaubt:
  `mika`, `fino`, `muster`, `test`, `einstieg`, `mathe`, `inhalte`, `shared`, `assets`.
- `thema` (Kategorie im Menü), genau eines von:
  `zahlen` (Zählen und Zahlenfolgen), `plusminus` (Plus und Minus), `einmaleins` (Einmaleins),
  `groessen` (Größen und Messen), `form` (Raum und Form), `daten` (Daten und Zufall).
- `kapitel` optional. `ab` ist die Nummer der ersten Aufgabe des Kapitels (0-basiert, aufsteigend, beginnt bei 0), `bild` wechselt
  das Bild ab dieser Aufgabe. Ohne `kapitel` gibt es eines mit `start` als Einleitung.
- `weiter_letzte` optional.
- `piper_ergaenzen` optional (siehe Ton).

Aufgabentypen (alle Ergebnisse ganze Zahlen von 0 bis 100):

```json
{ "typ": "plus",  "a": 12, "b": 5 }
{ "typ": "minus", "a": 14, "b": 2 }
{ "typ": "mal",   "a": 5,  "b": 3 }
{ "typ": "folge", "folge": [10, 20, 30], "schritt": 10 }
```

Jede Aufgabe braucht: `szene` (nennt die Zahlen der Rechnung), `frage`, `hinweis` (nach dem ersten Fehler, Rechenweg
andeuten), `weg` (nach dem zweiten Fehler, vollständiger Rechenweg), `ergebnis` (Satz bei richtiger Lösung), `falsch`
(**genau drei verschiedene**, plausible falsche Werte, nie die Lösung; typische Fehler wie ±1, vergessener Zehner),
`bild`, `lehrplan` (Bezug zum LehrplanPLUS, z. B. `1 Zahlen und Operationen · Addition im Zahlenraum bis 20`), optional
`einheit` (z. B. `m`).

## Regeln für gute Geschichten

- **Genau eine Lösung** je Aufgabe, drei plausible falsche Werte.
- **Bild, Text und Rechnung nennen dieselben Dinge** und dieselben Zahlen. Wenn im Bild 12 Nüsse liegen, sagt die Szene 12 Nüsse.
- Zahlen in `szene`, `hinweis`, `weg`, `ergebnis` für die Vorlesestimme am besten **als Wörter** schreiben („zwölf“), im
  Feld `a`/`b` stehen die Ziffern. Rechenzeichen im Text als Wörter („plus“, „minus“, „mal“).
- Kurze Sätze. Zweite Klasse: höchstens zwei Sätze pro Feld, kein Fachbegriff ohne Erklärung.
- Hinweis und Rechenweg **nur über die Stimme**, nichts, was das Kind lesen muss.
- Zahlenraum und Operation passen zum `lehrplan`-Eintrag.
- Keine Passwörter, Schlüssel oder persönliche Daten in Texten und Bildern.

## Fertig vertonte Geschichten (audio/)

Wenn die Geschichte bereits gesprochen ist, liegen die Dateien in `audio/`. Der Pi nimmt dann **diese** Sprache und
vertont nichts mit seiner eigenen Piper-Stimme. Der Dateiname (mp3, wav oder ogg, je höchstens 25 MB) bestimmt den Text:

| Datei | spricht |
| --- | --- |
| `start` | Feld `start` |
| `kapitel-N` | `auftakt` des N-ten Kapitels (ab 1; ohne `kapitel` gibt es eines) |
| `aufgabe-N-szene` / `-frage` / `-hinweis` / `-weg` / `-ergebnis` | das Feld der N-ten Aufgabe (ab 1) |
| `ende-titel`, `ende` | `ende_titel`, `ende` |
| `richtig` (optional) | „Richtig!“ |
| `richtig-stern` (optional) | „Genau, das stimmt! Dafür bekommst du einen Stern.“ |

Jede Datei spricht **genau den Wortlaut des Feldes**. Am Kapitelanfang spielt der Pi `kapitel-N` und dann
`aufgabe-N-szene` nacheinander. Bei `folge`-Aufgaben muss die Sprache die Zahlenfolge selbst nennen (die Szene-Datei
spricht sie mit oder die Szene nennt sie), sonst wird sie nicht vorgelesen. Fehlt eine Datei, ist an der Stelle Stille.
Soll der Pi fehlende Sätze mit seiner eigenen Stimme ergänzen: `"piper_ergaenzen": true`. Ohne `audio/`-Ordner vertont der
Pi alles selbst. Falsche Dateinamen stoppen das Einspielen mit einer klaren Meldung.

## Fino-Episoden (Einmaleins)

Fino-Episoden liefert ihr weiter in eurem Format (`fino/episode_NN.json`, `fino/bilder/`, `fino/audio/`), ohne `paket.json`. Dieselbe Zip lässt
sich direkt mit `bash paket-einspielen.sh <zip>` einspielen (Details und Regeln: PAKET-FORMAT.md, Abschnitt Fino-Episoden). Wichtig: Clip-Namen
exakt wie in Episode 2 (`epNN_h3_frage_rot_07` usw.), `episode_NN.json` immer mitschicken, auch bei Nachlieferungen von Zählbildern oder Clips.

## Einspielen auf dem Pi (Terminal)

Voraussetzung: Der Pi läuft mit dem Lernprojektor-Paket Stand 21d834b oder neuer (Ältere Stände kennen `audio/` nicht). Zip vom eigenen Rechner kopieren und einspielen:

```
scp hanna-nuesse.zip leon@lernprojektor.local:~
ssh -t leon@lernprojektor.local "bash /opt/lernprojektor/paket-einspielen.sh ~/hanna-nuesse.zip"
```

Nur prüfen, ohne zu bauen: dieselbe Zeile mit `--pruefen` hinter dem Zip. Weitere Befehle:
`bash /opt/lernprojektor/paket-einspielen.sh --liste` (alle Geschichten),
`bash /opt/lernprojektor/paket-einspielen.sh --entfernen <id>` (importierte Geschichte löschen).

Das Einspielen prüft alles, meldet Fehler mit Aufgabe und Feld, baut die Geschichte, trägt sie ins Menü ein und
vertont sie bei Bedarf. Ein Neustart ist nicht nötig. Die Geschichte erscheint beim nächsten Öffnen des Mathe-Menüs.

## Checkliste vor der Übergabe

1. Zip enthält `paket.json` (oder mehrere in Ordnern) und alle genannten Bilder.
2. `thema` stammt aus der Liste, `id` ist neu oder bewusst gleich (ersetzt).
3. Jede Aufgabe: Lösung 0–100, drei verschiedene falsche Werte, `lehrplan` gesetzt, `a` ≥ `b` bei `minus`.
4. Zahlen in Szene und Bild stimmen mit der Rechnung überein.
5. Wenn vertont: nur erlaubte Dateinamen, jede Datei mit dem Wortlaut ihres Feldes.
6. `--pruefen` auf dem Pi ohne Fehler.
