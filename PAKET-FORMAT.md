# Inhaltspaket: neue Geschichte in drei Schritten

Ein Paket ist ein Zip (oder Ordner) mit einer `paket.json` und den Bildern. Daraus baut der Importer die fertige
Geschichte, trägt sie in die Auswahl ein und prüft vorher alles. Fehlt etwas, wird **nichts** gebaut und die Meldung
nennt Aufgabe und Feld.

```
mein-paket.zip
├── paket.json
└── bilder/
    ├── start.webp      (png, jpg, webp; ideal 16:9, mindestens 1920 × 1080)
    ├── aufgabe-1.webp
    └── ende.webp
```

## Add-on: mehrere Geschichten, Kategorien, Überschreiben

Das Gerät (Basis, Tasten, Menü) bleibt, Geschichten kommen als Add-on dazu. Ein Zip darf **mehrere Geschichten**
enthalten, jede in einem eigenen Ordner mit eigener `paket.json`:

```
addon-herbst.zip
├── hanna-nuesse/   paket.json, bilder/, sprechskript.csv (optional)
└── fino-mal-tiere/ paket.json, bilder/
```

- **Kategorie:** das Feld `thema` in der `paket.json` (`zahlen`, `plusminus`, `einmaleins`, `groessen`, `form`, `daten`).
  So landet die Geschichte im richtigen Themengebiet des Mathe-Menüs.
- **Überschreiben:** gleiche `id` ersetzt die Geschichte vollständig, andere Geschichten bleiben.
- **Ganz oder gar nicht:** ein Fehler in einer Geschichte stoppt das ganze Add-on, es wird nichts halb eingespielt.
- Tastenbelegung, NFC-Karten und Einstellungen werden nie angefasst. `neuinstallation.sh` ist nur für die erste Einrichtung nötig.

## Sprache (Piper, offline)

Der Projektor spielt nur fertige Audiodateien. `bash /opt/lernprojektor/vertonen.sh` (läuft beim Einspielen automatisch)
sammelt alle gesprochenen Sätze, erzeugt sie mit Piper und trägt sie in `narration.json` ein. Nur neue oder geänderte
Sätze werden gesprochen. Einmalig mit Internet: `bash vorrat/stimmen-laden.sh` (lädt die Stimmen), danach alles offline.
Stimmen je Sprecher: `werkzeug/stimmen.json`. Optional `sprechskript.csv` im Geschichten-Ordner (`id;sprecher;text`,
Sprecher `erzaehlerin`, `fino`, `mika`, `nora`): jeder Sprecher bekommt seine Stimme, die Datei heißt wie die `id`.

## Einspielen

| Wo | Befehl |
| --- | --- |
| Entwicklung (hier) | `python3 werkzeug/inhalt_bauen.py mein-paket.zip` |
| Prüfen ohne zu bauen | `python3 werkzeug/inhalt_bauen.py mein-paket.zip --pruefen` |
| Auf dem Pi, ohne Internet | `bash /opt/lernprojektor/paket-einspielen.sh mein-paket.zip` |
| Alle Geschichten zeigen | `python3 werkzeug/inhalt_bauen.py --liste` |
| Importierte Geschichte löschen | `python3 werkzeug/inhalt_bauen.py --entfernen <id>` |

Gleiche `id` noch einmal einspielen ersetzt die Geschichte. Importierte Geschichten bleiben bei App-Updates auf dem Pi
erhalten.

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
  "aufgaben": [ ... ]
}
```

| Feld | Bedeutung |
| --- | --- |
| `id` | a–z, 0–9, Bindestrich; wird zum Ordnernamen. Nicht `mika`, `fino`, `muster`, `test` u. a. |
| `thema` | Themengebiet im Menü: `zahlen`, `plusminus`, `einmaleins`, `groessen`, `form`, `daten` |
| `programm` | optional, Standard `mathe2` (Mathe · 2. Klasse) |
| `kapitel` | optional. `ab` ist die Nummer der ersten Aufgabe des Kapitels (0 beginnt). Ohne Kapitel gibt es eines |
| `weiter_letzte` | optional, Text der Taste nach der letzten Aufgabe |

## Aufgaben

Es gibt vier Aufgabentypen. Alle Antworten sind ganze Zahlen von 0 bis 100.

```json
{ "typ": "plus",  "a": 12, "b": 5 }
{ "typ": "minus", "a": 14, "b": 2 }
{ "typ": "mal",   "a": 5,  "b": 3 }
{ "typ": "folge", "folge": [10, 20, 30], "schritt": 10 }
```

Jede Aufgabe braucht außerdem:

| Feld | Inhalt |
| --- | --- |
| `szene` | Ausgangslage, nennt die Zahlen („12 Lichtsteine, 5 kommen dazu“) |
| `frage` | die Frage an das Kind |
| `falsch` | genau drei plausible falsche Werte (typische Fehler, z. B. ±1, vergessene Zehner) |
| `hinweis` | nach dem ersten Fehler: kurze Hilfe zum Rechenweg, nur gesprochen |
| `weg` | nach dem zweiten Fehler: der Rechenweg |
| `ergebnis` | Satz bei richtiger Lösung |
| `bild` | Bild zur Aufgabe |
| `lehrplan` | Bezug zum LehrplanPLUS, z. B. `1 Zahlen und Operationen · Addition im Zahlenraum bis 20` |
| `einheit` | optional, z. B. `m` |

Der Importer legt daraus `LEHRPLAN.md` in der Geschichte an.

## Was geprüft wird

- Pflichtfelder, `id`, `thema`, Bilder vorhanden
- Lösung zwischen 0 und 100, bei `minus` ist `a` mindestens `b`, Folge passt zum Schritt
- drei **verschiedene** falsche Werte, die nicht die Lösung sind
- jede Aufgabe hat einen Lehrplanbezug
- Hinweis (keine Sperre): Kommen die Zahlen der Rechnung in `szene` oder `frage` vor? Bild, Text und Rechnung sollen
  dasselbe nennen.

## Ton: fertig vertonte Geschichten

Liegt im Paket ein Ordner `audio/`, nimmt der Pi diese Sprache und vertont **nichts** mit Piper dazu. Der Dateiname
(ohne Endung mp3, wav oder ogg, je Datei höchstens 25 MB) sagt, welcher Text gesprochen wird:

| Datei | spricht |
| --- | --- |
| `start` | `start` (Einleitung vor der ersten Aufgabe) |
| `kapitel-N` | `auftakt` des N-ten Kapitels (Zählung ab 1, ohne `kapitel` gibt es genau eines) |
| `aufgabe-N-szene`, `-frage`, `-hinweis`, `-weg`, `-ergebnis` | das jeweilige Feld der N-ten Aufgabe (Zählung ab 1) |
| `ende-titel`, `ende` | `ende_titel`, `ende` |
| `richtig` (optional) | „Richtig!“ |
| `richtig-stern` (optional) | „Genau, das stimmt! Dafür bekommst du einen Stern.“ |

Jede Datei spricht **genau den Text** ihres Feldes, nicht mehr und nicht weniger. Szene am Kapitelanfang: der Pi spielt
`kapitel-N` und danach `aufgabe-N-szene` nacheinander. Bei `folge`-Aufgaben muss `szene` die Zahlen der Folge selbst
nennen oder die Datei muss sie mitsprechen, die Zahlenreihe wird sonst nicht vorgelesen. Fehlt eine Datei, ist an
dieser Stelle Stille. Soll Piper die fehlenden Sätze ergänzen, in `paket.json` `"piper_ergaenzen": true` setzen.
Ohne `audio/`-Ordner vertont Piper automatisch alles (siehe oben, `vertonen.sh`).

Ein falscher Dateiname stoppt das Einspielen mit einer Meldung, die den Namen und die erlaubten Namen nennt.

## Fino-Episoden (Einmaleins mit Fino und Pip)

Eine Episode kommt als Zip genau so, wie der Content-Chat sie liefert, ohne `paket.json`:

```
fino/episode_NN.json       Episodendaten (abschnitte, zeilen, aufgabe)
fino/bilder/epNN_b1.jpg …  ein Szenenbild je Abschnitt (.jpg, .png oder .webp), optional zaehl_<tier>.png
fino/audio/epNN_*.mp3      fertige Aufnahmen (nur .mp3)
```

Einspielen wie jedes Paket: `bash paket-einspielen.sh fino_epNN.zip`. Die Episode landet in `inhalte/fino-epNN/`, steht im Menü unter
Einmaleins und überlebt Updates. Fehlende Clips sind kein Fehler (Text wird gezeigt), der Importer sagt, wie viele fehlen. Eine zweite Zip
mit derselben Episode ergänzt Dateien (z. B. nachgelieferte Zählbilder oder Clips); vorhandene bleiben liegen. Mit `episode_NN.json`
neben den neuen Dateien liefern, sonst wird die Zip nicht als Episode erkannt.

Unterstützt: `gemischt` mit `varianten` (z. B. rot/grün, nie dreimal dieselbe), `bonus` von -2 bis +2, Platzhalter `{anzahl} {Anzahl} {reihe}
{Reihe} {ergebnis} {halb} {Halb}`. Zählbilder ohne PNG werden als einfache Platzhalter-Zeichnung gezeigt.

## Ton und Updates: nichts wird doppelt gemacht

- **Mit Aufnahmen im Paket** (`audio/` bei Geschichten, `fino/audio/` bei Fino-Episoden): Der Pi spielt sie ab und vertont nichts (`vertonung.json` mit `piper: false`).
- **Ohne Aufnahmen**: Piper vertont beim Einspielen genau diese eine Geschichte, offline.
- **Bei einem Update** (`install.sh`) bleiben alle eingespielten Geschichten und die schon erzeugte Piper-Sprache erhalten. Vertont wird nur, was neu oder geändert ist.
  Dasselbe gilt für `neuinstallation.sh`.
- Überblick, woher der Ton jeder Geschichte kommt: `bash paket-einspielen.sh --liste` (Spalte „Ton“).

## Mikrofon-Modus

Bei offener Aufgabe versteht der Pi jede Zahl von 0 bis 100, nicht nur die angebotenen Antworten. Eine Zahl, die keine der Antworten ist, zählt als falsche Antwort.

Ist am Gerät „Mikrofon“ als Antwort eingestellt, zeigen alle Spielseiten keine Farbkarten und keinen Fragetext. Zu sehen sind nur der Rechenschritt und
die Hilfe der Geschichte (Zählfeld mit Steinen, Seil, Boote usw. oder das Zählbild). Das braucht kein besonderes Paketformat.

## Erzählszenen und Staffeln (Pi-Basis)

Folgen einer Staffel liegen unter `public/inhalte/<kurzname>-s<N>-f<M>/` und werden mit `werkzeug/staffel_uebernehmen.py` aus einem Staffel-Paket
(`inhalte/<kategorie>/s<N>/folge<M>/`) übernommen. Das Feld `ablauf` in `geschichte.json` legt die Reihenfolge fest:

- `{"typ": "szene", "id": "szene1", "bild": "./bilder/x.webp", "zeilen": [{"sprecher": "erzaehler", "text": "…"}]}` zeigt das Bild im Vollbild,
  liest die Zeilen nacheinander vor und blendet die gesprochene Zeile als Untertitel ein. Weiter geht es automatisch, mit Grün oder Gelb überspringt man eine Zeile.
- `{"typ": "aufgabe", "nr": 3}` ist die dritte Aufgabe aus `aufgaben.json`. Szenen vor einer Aufgabe laufen vor ihr, Szenen nach der letzten Aufgabe vor dem Endbildschirm.
- Jeder Sprecher braucht einen Eintrag in `stimmen`. Die Texte müssen mit `.`, `!` oder `?` enden, sonst werden sie nicht vertont.
- Die nächste Folge derselben Staffel trägt `staffel_uebernehmen.py` als `naechste` ein: Am Ende der Folge bietet Grün „Nächste Folge“ an, bei der letzten Folge geht es zur Auswahl.
- Das Sternenbuch (bis zu drei Sterne je Folge) wird nach jedem Durchlauf gespeichert, auch bei Staffelfolgen.

**Einzeln einspielen (auf dem Pi):** Eine Folge als Zip, darin `inhalte/<kategorie>/s<N>/folge<M>/` (so liefert es der Content-Chat), geht wie jedes Paket:
`bash /opt/lernprojektor/paket-einspielen.sh folge.zip`. Geprüft wird vorher (Felder, alle Bilder), bei einem Fehler wird nichts gebaut. Die Folge erscheint im Themengebiet
(`kategorie`), steht als `[Paket]` in der Liste und lässt sich mit `--entfernen <id>` löschen. Wird dieselbe Folge erneut eingespielt, bleiben Ton (`narration.json`, `audio-piper/`) und
Sterne erhalten, nur neue oder geänderte Sätze werden vertont. Die nächste Folge wird automatisch verknüpft, auch wenn sie schon früher eingespielt wurde.

Zahlenfolgen („Zählen und Muster“) haben je Aufgabe `folge` (die gezeigten Zahlen) und `schritte`. `werkzeug/drehbuch_bauen.py` erzeugt solche Folgen aus einem
Drehbuch in Markdown (`docs/drehbuch-werkstattfest-s1.md`): Frage, Tipp und Lösungsweg entstehen aus der Folge, Bilder werden auf 1920 × 1080 webp gebracht.


## Programme (Mathe, Deutsch) und Hauptfiguren

`public/katalog.json` kennt je Programm eine Hauptfigur und die Themengebiete: `mathe2` (Hauptfigur Fino: `zahlen`, `plusminus`, `einmaleins`, `groessen`, `form`, `daten`) und
`deutsch2` (Hauptfigur Pip: `sprechen`, `lesen`, `schreiben`, `sprache`; die Themen sind vorläufig, sie werden mit dem Content-Chat abgestimmt).
Am Gerät wählt die **Story-Figur auf Leser 2** das Programm, die **Themen-Figur auf Leser 1** das Themengebiet darin.

Eine Folge oder Geschichte gehört zu einem Programm über das Feld `programm` (in `paket.json` oder `geschichte.json`; fehlt es, gilt `mathe2`). `thema` (Paket) beziehungsweise
`kategorie` (Staffel-Folge) muss ein Themengebiet dieses Programms sein, sonst bricht der Import ab. Der Zurück-Weg der Folge führt ins Menü des eigenen Programms.
Ein Programm ohne Geschichten zeigt „Hier gibt es noch keine Geschichten“. Neue Programme oder Themengebiete kommen in `katalog.json` unter `programme`.
### Wort-Aufgaben (Deutsch)

Zusätzliche Felder in `aufgaben.json`:

| Feld | Bedeutung |
| --- | --- |
| `typ` | `"zahl"` (Antwort ist eine Zahl, mit `loesung` und `weitere_antworten`) oder `"auswahl"` (Wörter auf den Tasten) |
| `optionen` | bei `auswahl`: 2 bis 4 verschiedene Wörter, feste Reihenfolge auf Grün, Orange, Rot, Gelb (wird nicht gemischt) |
| `loesung` | bei `auswahl` eines der Wörter, bei `zahl` eine ganze Zahl 0 bis 100 |
| `anzeige`, `feld` | Text, der im Bild steht (`_` = Lücke, `·` trennt Listenpunkte), und seine Fläche `[x, y, Breite, Höhe]` in Bildanteilen |
| `karte` | Lage der Antwortkarte (`oben links` …), wie bei Mathe |
| `lehrplan` | Bezug zum LehrplanPLUS, ersetzt die abgeleitete Zeile |

Per Mikrofon gilt das gesprochene Wort, der Buchstabenname, der Name des Satzzeichens oder der Tastenname. Umlaute zählen („Körbe“ ist nicht „Korbe“).

### Geld und Größen

Aufgaben mit `einheit: "Euro"` oder `"Cent"` zeigen die Einheit an Antwort und Ergebnis. Dazu legt das Spiel automatisch Münzen und Scheine über das Bild (zerlegt in möglichst wenige Stücke; 100 Cent = 1 Euro, bei Subtraktion sind die weggenommenen Stücke gestrichelt). Bei `einheit: "m"` erscheint ein Maßband mit Skala. Beispiel: Staffel „Fino und der Waldmarkt“ (Themengebiet `groessen`). Die Bilder der Geschichte bleiben unverändert.

### Stimmen für Kinder

`werkzeug/stimmen.json`: ruhiges Tempo (0,88 bis 0,95), 0,7 Sekunden Pause zwischen Sätzen, am Ende 0,35 Sekunden Stille. Geändertes Tempo gilt nur für neu gesprochene Sätze; alles neu sprechen: `bash vertonen.sh --neu`.

### Figuren und Leser

Dieselbe Figur kann an Leser 1 (Themengebiet) und Leser 2 (Programm) etwas Verschiedenes starten, zum Beispiel Pip: Leser 1 = Einmaleins, Leser 2 = Deutsch 2. Klasse. Gespeichert wird Leser 2 unter `2:<UID>`.


## Mehrere Pakete auf einmal einspielen

Alle Zips in einen Ordner legen (zum Beispiel `~/pakete`) und einmal starten:

```
bash /opt/lernprojektor/paket-einspielen.sh --alle ~/pakete
```

Jedes Paket wird einzeln geprüft und eingespielt. Ein fehlerhaftes Paket stoppt die anderen nicht, am Ende steht, wie viele geklappt haben. Neu eingespielte Geschichten ohne eigenen Ton werden danach automatisch vertont. Bereits vorhandene Geschichten, Tasten, Sterne und Einstellungen bleiben unverändert. Dieselbe Geschichte noch einmal einzuspielen ersetzt sie.

## Sonderrunde (dritter Stern)

Liegt in einer Folge eine `sonder.json`, gilt dort das Sternesystem mit Sonderrunde: Durchspielen gibt zwei Sterne, zehn Sonderaufgaben geben den dritten. Am Folgenende startet Gelb die Sonderrunde (`?sonder=1`).

```json
{"titel": "Sonderaufgaben", "ende_titel": "Sonderrunde geschafft!", "ende": "…", "aufgaben": [ …10 Aufgaben wie in aufgaben.json… ]}
```

Die Aufgaben haben dieselben Felder wie in `aufgaben.json` (Bild und Darstellung von einer Aufgabe der Folge). Für Plus und Minus erzeugt `python3 werkzeug/sonder_bauen.py <Folgenordner>` die zehn Aufgaben. Die Sätze werden beim Vertonen mitgesprochen. Folgen ohne `sonder.json` behalten die Sterne nach Genauigkeit.

## Untertitel und Mikrofon

Einstellungen am Gerät: **Untertitel** aus (Standard) oder an. Aus heißt: Erzähl- und Rückmeldetexte stehen nicht im Bild, sondern sind nur zu hören. Fehlt der Ton oder eine Aufnahme, bleibt der Text sichtbar. Im Mikrofon-Modus gibt es kein „Gelb · Weiter“: Lösungswege laufen von selbst weiter, statt eines Lobtextes erscheint eine Jubel-Animation.
