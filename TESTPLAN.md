# Testplan für den Pi zu Hause

Klappt etwas nicht: `bash diagnose.sh` ausführen und die `diagnose.txt` weitergeben.

## Vorher

- [ ] `bash install.sh --nfc` (mit Mikrofon zusätzlich `--sprache`), dann `sudo reboot`
- [ ] Unten auf dem Startbildschirm steht derselbe **Stand** wie in der Vorschau
- [ ] Erwachsenenseite am Mac öffnen (siehe RASPBERRY-PI.md) und altes Protokoll löschen

## Gerät

- [ ] Pi startet ohne WLAN von selbst bis zum Startbildschirm
- [ ] Alle fünf Tasten wirken, die Farben stimmen mit dem Bild überein
- [ ] Ton kommt aus dem gewünschten Ausgang, jede Stimme ist verständlich (besonders die Übergänge bei Nora)
- [ ] Beamerbild vollständig sichtbar, Zahlen und Punktefelder vom Kinderplatz aus lesbar
- [ ] `python3 pruefe_hardware.py` meldet jede Taste mit der richtigen Farbe und jede Karte
- [ ] Jede Karte zuordnen (auflegen, Farbtaste drücken), danach startet Auflegen das richtige Abenteuer
- [ ] Lautstärke so einstellen, dass die Stimme am Kinderplatz gut zu hören ist
- [ ] Mitten im Spiel Strom trennen, neu starten: „weiterspielen“ erscheint und führt zur richtigen Aufgabe
- [ ] Mit Mikrofon: jedes Abenteuer per Namen starten, fünf Zahlen sprechen, „Hauptmenü“ sagen, zweimal etwas Unsinniges sagen, einmal währenddessen eine Taste drücken

## Mit einem Kind

Die Einwilligung der Eltern vorher klären und nur das Nötige notieren: keine Namen, keine Aufnahmen.

Das Gerät zählt selbst: beantwortete Aufgaben, Tipps, Lösungswege, Wiederholungen, Übersprungenes, Antwortzeit. Von Hand notieren, was es nicht sieht:

| Beobachtung | Mika | Fino | Nora |
| --- | --- | --- | --- |
| Hat ohne Erklärung die richtige Taste gefunden? | | | |
| An welcher Stelle kam eine Frage an die Erwachsenen? | | | |
| Zählt das Kind an den Bildern oder rät es? | | | |
| Hört es die Geschichte bis zum Ende? | | | |
| Möchte es weiterspielen? | | | |

Danach auf der Erwachsenenseite **Als CSV speichern**.
