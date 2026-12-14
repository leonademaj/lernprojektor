# Digitaler Lernprojektor für Raspberry Pi 5 · Standalone

Die App, Bilder, MP3-Dateien, Aufgaben und Lösungen liegen nach der Installation auf der microSD des Pi. Die Wiedergabe und die Prüfung der Zahlen laufen lokal. Der interne Webserver ist ausschließlich über die Loopback-Adresse des Pi erreichbar.

| Starttaste | Lernpfad | Rundenspiel |
| --- | --- | --- |
| ▲ Grün (Dreieck) | Mika und der Sternenleuchtturm | Sechs Aufgaben mit Lichtsteinen und Seillängen am Hafen, auf der Insel und im Leuchtturm |
| ● Rot (Kreis) | Fino und Pip · Pip will nach Hause | Zehn Sachaufgaben zur Zweier-, Fünfer- und Zehnerreihe, mit Finos Originalbildern und Ton |
| ★ Gelb (Stern) | Nora und das Rad fürs Werkstattfest | Sechs Aufgaben zu steigenden und fallenden Zahlenfolgen in Zweier-, Fünfer- und Zehnerschritten |

Die Auswahl ist für Klasse 2 gedacht. Mika und Nora haben je einen bebilderten Auftakt, drei Orte mit je zwei Aufgaben und ein Finale. Grün startet die erste Aufgabe auch während der Einführung, und am Ende bringt Grün zurück ins Hauptmenü. Die Bilder, Aufgaben und deutschen Sprachdateien sind im Installationspaket. Beim Spielen ist weder ein Hotspot noch Internet nötig. Die deutschen Stimmen für Mika und Nora wurden mit Piper und dem Modell Thorsten vertont. [Modellkarte Thorsten](https://huggingface.co/rhasspy/piper-voices/blob/main/de/de_DE/thorsten/medium/MODEL_CARD)

## 1. Vom Mac installieren

Du brauchst Raspberry Pi OS **mit Desktop, labwc und Chromium**, einen Beamer oder Monitor am Micro-HDMI-Ausgang und SSH für die Ersteinrichtung ohne Tastatur oder Maus. Mac und Pi müssen für den Zugriff im selben lokalen Netzwerk erreichbar sein.

Lade das Raspberry-Pi-Paket als ZIP herunter ([getesteter Vorschauzweig](https://github.com/leonademaj/lernprojektor/archive/refs/heads/vercel-pi-test.zip)) und speichere ihn als `Lernprojektor.zip` in deinen Downloads. Ersetze `BENUTZER` und `HOSTNAME` durch die Werte aus Raspberry Pi Imager. Wähle für eine neue Installation einen frischen Ordner.

```bash
scp ~/Downloads/Lernprojektor.zip BENUTZER@HOSTNAME.local:~/
ssh BENUTZER@HOSTNAME.local
mkdir -p ~/lernprojektor-freigabe
python3 -m zipfile -e ~/Lernprojektor.zip ~/lernprojektor-freigabe
cd ~/lernprojektor-freigabe/lernprojektor-*
bash install.sh
```

Auf einem Pi 5 installiert der Installer `python3-lgpio`, falls es fehlt. Dafür braucht der Pi einmalig Internetzugang. Beim Spielen reichen Browser, lokale Dateien und der lokale Dienst.

Für den automatischen Start beim Einschalten wähle in `sudo raspi-config` unter **System Options** den Start zum Desktop und aktiviere **Desktop Auto Login** für denselben Benutzer. Starte dann mit `sudo reboot` neu.

Wenn du die ZIP per microSD überträgst, kopiere sie auf `bootfs`. Kopiere sie auf dem Pi von `/boot/firmware/Lernprojektor.zip` in dein Benutzerverzeichnis und führe anschließend die Schritte ab `mkdir` aus.

Unten auf dem Startbildschirm steht **Stand** mit sieben Zeichen. Dieselbe Kennung zeigt die Vercel-Vorschau. Stimmen beide überein, laufen auf Pi und Vorschau dieselben Dateien.

### Alle drei Lernpfade mit dem Taster-Board steuern

Am Startbildschirm startet das **grüne Dreieck Mika**, der **rote Kreis Fino** und der **gelbe Stern Nora**. Im Spiel entsprechen die vier sichtbaren Antwortfelder den vier Tasterfarben. Alle drei Lernpfade folgen denselben Regeln: Erzählt wird nur mit Bild und Stimme. Richtige Antworten führen automatisch weiter. Nach dem ersten Fehler kommt ein Tipp, währenddessen zählt kein Tastendruck als Antwort. Nach dem zweiten erklärt die Stimme den Rechenweg, weiter geht es mit Gelb.

Mit **Weiß** öffnest du das Menü **Zurück & Menü**. Weiß schließt es wieder. Im Menü gelten diese Funktionen:

| Taste | Funktion im Spielmenü |
| --- | --- |
| ▲ Grün | Zur vorherigen Szene oder Aufgabe im Rückblick |
| ■ Orange | Hauptmenü wählen, mit einem zweiten Druck bestätigen |
| ● Rot | Aktuelle Frage oder Ansage wiederholen |
| ★ Gelb | Im Rückblick vorblättern. Im aktiven Spiel zur nächsten Aufgabe oder Ansage gehen. Eine übersprungene Aufgabe zählt nicht als richtig. |

Der Rückblick zeigt bereits besuchte Szenen und Aufgaben. Die laufende Runde behält ihren Stand. Mit einer angeschlossenen Tastatur kannst du das Board mit **1 bis 5** nachbilden.

| Taster | BCM-GPIO | Physischer Signalpin | Funktion |
| --- | ---: | ---: | --- |
| 1 · ▲ Grün (Dreieck) | 5 | 29 | Grünes Dreieck wählen |
| 2 · ■ Orange (Viereck) | 6 | 31 | Oranges Viereck wählen |
| 3 · ● Rot (Kreis) | 13 | 33 | Roten Kreis wählen |
| 4 · ★ Gelb (Stern) | 26 | 37 | Gelben Stern wählen |
| 5 · Weiß | 16 | 36 | Spielmenü öffnen oder zurück ins Spiel |

Die Belegung folgt dem [geteilten Hardware-Chat](https://claude.ai/share/fb6f5baa-e7bc-4c03-bb2a-2f11af839b71). Der Dienst richtet die Tasten beim Start des Pi 5 ein.

Mit `curl -fsS http://127.0.0.1:8765/api/status` siehst du am Pi den Zustand `"gpio": "ready"` und unter `lastButton` die Nummer der zuletzt gedrückten Board-Taste. Falls dort `"gpio": "error"` steht, zeigt `journalctl -u lernprojektor.service -n 25 --no-pager` den Grund. Wenn der Eintrag `No module named 'lgpio'` lautet, installiere auf dem Pi einmal `sudo apt install python3-lgpio` und starte den Dienst mit `sudo systemctl restart lernprojektor.service` neu. Die GPIO-Steuerung braucht danach kein Internet.

## 2. Lernprojektor vom Mac bedienen

Öffne nach dem Neustart auf dem Mac ein Terminal und lasse diese Verbindung geöffnet:

```bash
ssh -N -L 127.0.0.1:9876:127.0.0.1:8765 BENUTZER@HOSTNAME.local
```

Rufe auf dem **Mac** [http://127.0.0.1:9876/steuerung.html](http://127.0.0.1:9876/steuerung.html) auf. Wähle **Fino starten**, **Mika starten** oder **Musterwerkstatt starten**, wenn der Beamer den Startbildschirm zeigt. Gib die Zahl ein und bestätige mit **OK**, sobald die Aufgabe auf die Antwort wartet. Die Zifferntasten, Enter und Rücktaste des Macs funktionieren ebenfalls. Eine falsche Antwort gibt einen Hinweis. Nach einem zweiten Fehler zeigt die App den Lösungsweg. Mit **OK** geht es nach dem angezeigten Lösungsweg zur nächsten Aufgabe.

Der Mac-Zugriff funktioniert im lokalen Netz ohne Internet. Für den eigenständigen Betrieb reichen das Taster-Board und der Bildschirm. Die Mac-Steuerung ist optional.

Die Tonspur läuft über den am Pi gewählten Audioausgang. Für den Standalone-Test schalte den Beamer ein, starte den Pi ohne Hotspot, öffne Mika mit Grün, Fino mit Blau und Nora mit Gelb. Prüfe bei jedem Spiel eine Ansage, eine richtige und eine falsche Antwort sowie die Rückkehr zum Hauptmenü per Weiß und zweimal Rot.

### Steuerung aus einem anderen Netzwerk

1. Installiere Tailscale auf dem Mac und auf dem Pi. Melde beide Geräte im selben privaten Tailscale-Netz an. Lass den normalen SSH-Dienst des Pi eingeschaltet. [Tailscale für macOS](https://tailscale.com/download/mac) · [Tailscale für Raspberry Pi OS](https://tailscale.com/docs/install/linux)
2. Lies auf dem Pi die Adresse mit `tailscale ip -4` aus. Beide Geräte brauchen Internetzugang, wenn sie in verschiedenen Netzen stehen.
3. Öffne am Mac das Terminal. Ersetze `BENUTZER` durch deinen Pi-Login und `TAILSCALE_IP` durch die Adresse des Pi.

```bash
ssh -o ExitOnForwardFailure=yes -N -L 127.0.0.1:9876:127.0.0.1:8765 BENUTZER@TAILSCALE_IP
```

Lass das Terminal offen und öffne das [Bedienfeld am Mac](http://127.0.0.1:9876/steuerung.html). Die Verbindung läuft durch den SSH-Tunnel. Eine Portfreigabe am Router ist dafür nicht nötig. Im gleichen WLAN kannst du weiterhin den Hostnamen mit `.local` verwenden.

### Mac-Mikrofon und Mac-Lautsprecher

**Mikrofon.** Öffne das Bedienfeld in Google Chrome. Klicke **Antwort sprechen**, erlaube den Mikrofonzugriff und sage die Zahl. Chrome zeigt die erkannte Zahl an. Erst die Schaltfläche **[Zahl] senden** schickt sie zur Prüfung an den Pi. Chrome kann die Sprache an seinen Erkennungsdienst übertragen. Der Pi erhält nur die bestätigte Zahl. Die Tastatur bleibt als Alternative verfügbar.

**Lautsprecher.** Aktiviere die Audioübertragung einmal auf dem Pi und starte ihn neu.

```bash
cd ~/lernprojektor-freigabe/lernprojektor-*
bash install.sh --mac-audio
sudo reboot
```

Öffne nach dem Neustart den SSH-Tunnel und klicke im Bedienfeld **Ton am Mac einschalten**. Der Mac spielt den Ton des Kiosk-Browsers über den gewählten macOS-Audioausgang ab. Der Ton bleibt auch auf dem lokalen Pi-Audioausgang verfügbar. Für die Demo kannst du den Beamer bei Bedarf am Gerät stummschalten. Ist `--mac-audio` aktiv, muss der Pi am Desktop angemeldet sein, damit sein Audiodienst läuft.

## Fortsetzen nach dem Ausschalten

Wird ein Abenteuer verlassen oder der Pi ausgeschaltet, bietet derselbe Lernpfad innerhalb von 24 Stunden **Grün: weiterspielen** und **Gelb: von vorn** an. Gespeichert wird die offene Aufgabe, nicht die Antwort. Nach dem Finale beginnt das Abenteuer wieder vorn. Mit gespeichertem Stand startet auch eine Karte nicht sofort, sondern zeigt diese Wahl.

## Für Erwachsene: Gerät und Beobachtungen

Öffne am Mac über den SSH-Tunnel aus Abschnitt 2 [http://127.0.0.1:9876/erwachsene.html](http://127.0.0.1:9876/erwachsene.html). Dort stellst du auch die **Lautstärke** der Ansagen ein und ordnest Lernkarten zu. Die Seite zeigt Stand, Tasten, Kartenleser und Sprache sowie je Runde: beantwortete Aufgaben, sofort richtige Antworten, Tipps, Lösungswege, Wiederholungen, Übersprungenes und die mittlere Antwortzeit. **Als CSV speichern** liefert alle Einzelereignisse. Es werden keine Namen und keine Tonaufnahmen gespeichert, die Daten liegen nur auf dem Pi unter `/var/lib/lernprojektor/`.

## Antworten sprechen (optional, ohne Internet)

Diese Funktion ist noch nicht mit einem echten Mikrofon am Pi erprobt. Sie braucht ein USB-Mikrofon und das 64-Bit-Raspberry-Pi-OS. Prüfe zuerst die Aufnahme:

```bash
arecord -d 3 -f S16_LE -r 16000 -c 1 probe.wav && aplay probe.wav
```

Installiere dann einmalig mit Internetzugang die Erkennung [Vosk](https://alphacephei.com/vosk/) samt kleinem deutschen Modell:

```bash
bash install.sh --sprache
sudo reboot
```

Sobald der Pi zuhört, erscheint **🎤 Ich höre zu**, nach einem erkannten Wort **✓ Verstanden**.

| Wo | Das Kind sagt |
| --- | --- |
| Startbildschirm | „Mika“, „Fino“, „Nora“ oder „Dreieck“, „Kreis“, „Stern“ |
| Offene Aufgabe | eine der vier sichtbaren Zahlen, „wiederholen“ oder „Hauptmenü“ |

Alles andere ändert nichts. Während erzählt wird, im Spielmenü und im Finale hört der Pi nicht zu. Ein Tastendruck beendet das Zuhören, so wird nichts doppelt gewertet. Die Tasten funktionieren immer. Ob das kleine Modell jeden Namen kennt, zeigt erst der Test am Gerät; die Farbwörter sind die Ausweichmöglichkeit. Meldungen zu unbekannten Wörtern stehen in `journalctl -u lernprojektor.service`.

Zum Abschalten: `sudo rm -r /opt/lernprojektor/modell-de && sudo systemctl restart lernprojektor.service`

### NFC-Hardware

Verkabelung, Schalter und Kartenzuordnung stehen in [ANSCHLUSS.md](ANSCHLUSS.md). Unterstützt werden das **PN532-Modul über I2C** (Adresse `0x24`) und als Alternative ein USB-PC/SC-Leser mit dem UID-Befehl `FF CA 00 00 00`, zum Beispiel der ACS ACR122U. Beide richtet `bash install.sh --nfc` ein, danach einmal `sudo reboot`. Dafür braucht der Pi einmalig Internet.

Karten lassen sich am Gerät, auf der Erwachsenenseite oder im Terminal zuordnen:

```bash
sudo python3 /opt/lernprojektor/server.py --bind-card KARTENKENNUNG fino
```

Eine Zuordnung vom Gerät oder von der Erwachsenenseite hat Vorrang vor der im Terminal angelegten. Eine während des Spiels aufgelegte Karte unterbricht das Abenteuer nicht. Auf die Karte wird nichts geschrieben, die Software liest nur ihre werksseitige Kennung, und die Zuordnung liegt auf dem Pi.

Ohne Leser lässt sich der Direktstart in der Vercel-Vorschau über `/?nfc-test` ausprobieren. Dort startet das Abenteuer nach der Karte noch mit Grün, weil Browser Ton erst nach einer Eingabe auf der Seite erlauben.

Für weitere Lernpfade liegen die Mediendateien im Ordner `public/`. Eine neue Episode braucht dort eine eigene Startseite und einen Eintrag in `lernpfade.json`. Ein Lernpfad kann mehreren Karten zugeordnet werden. Fino übt drei der Kernaufgabenreihen aus **LehrplanPLUS Grundschule Mathematik 1/2, M1/2 1.2**. [Fachlehrplan Mathematik 1/2](https://www.lehrplanplus.bayern.de/fachlehrplan/grundschule/1_2/mathematik)

## Aktualisieren und zurückkehren

Ein Update ist dieselbe Installation mit der neuen ZIP in einem frischen Ordner. Spielstände, Protokoll, Kartenzuordnungen und das Sprachmodell bleiben erhalten. Der bisherige Stand wird dabei gesichert. Läuft der neue nicht wie erwartet:

```bash
bash install.sh --zurueck
sudo reboot
```

Das stellt genau den Stand vor dem letzten Update wieder her.

## Status prüfen

Bei Problemen sammelt ein Befehl alles Nötige in `diagnose.txt`, ohne etwas zu ändern:

```bash
bash diagnose.sh
```

Die Datei enthält Gerätedaten, Dienstmeldungen, angeschlossene USB-Geräte und Kartenkennungen, aber keine Passwörter. Einzeln:

```bash
systemctl status lernprojektor.service
curl -fsS http://127.0.0.1:8765/api/status
journalctl -u lernprojektor.service -n 25 --no-pager
```

- [Raspberry Pi · Chromium im Kioskmodus](https://www.raspberrypi.com/tutorials/how-to-use-a-raspberry-pi-in-kiosk-mode/)
- [ACS · ACR122U API, Abschnitt 4.1 Get Data](https://www.epsys.no/downloads/pdf/API_ACR122U_v1.4.pdf)

## Komplette Neuinstallation und NFC-Einzeltest

`sudo python3 nfc_test.py` prüft nur das PN532-Modul. `bash neuinstallation.sh` räumt ältere Installationen und Autostarts in `~/lernprojektor-alt-…` (nichts wird gelöscht) und installiert frisch mit NFC und Spracherkennung (dafür braucht der Pi dabei einmal Internet). Die Tastenbelegung bleibt erhalten.

**USB-Mikrofon.** Der Dienst nimmt automatisch das USB-Mikrofon, sobald eine Aufgabe offen ist (oben links steht „Ich höre zu“). Test: `/opt/lernprojektor/venv/bin/python mikrofon_test.py` im Paketordner zeigt die Geräte, den Pegel und erkennte Zahlen. Ein anderes Gerät erzwingt `LERNPROJEKTOR_MIKROFON=plughw:2,0` in der Dienstdatei.

## Spielmodus, Mikrofon und Schnelltest

- **Antwortmodus:** Auf dem Startbildschirm wechselt die rote Taste zwischen *Tasten* und *Mikrofon*. Dasselbe lässt sich auf der Erwachsenenseite einstellen (`/erwachsene.html`, Abschnitt Spielmodus). Die Wahl bleibt gespeichert.
- **Mikrofon mit Sprechtaste:** Im Modus *Mikrofon* startet ein Druck auf die weiße Taste das Zuhören für 15 Sekunden. Sobald eine Antwort erkannt ist, schaltet das Mikrofon ab. Ein neuer Druck startet es wieder. Das Spielmenü öffnet man in diesem Modus mit dem Wort „Menü“. Alternativ „immer offen“ auf der Erwachsenenseite: dann hört das Mikrofon bei jeder offenen Aufgabe zu und Weiß bleibt das Menü.
- **Schnelltest:** Auf dem Startbildschirm unten der Link „Schnelltest“ (`/test/`). Eine einzige Aufgabe zum Prüfen von Tasten, Mikrofon und Anzeige.
- **Ton der neuen Nora-Texte:** Für die überarbeiteten Nora-Texte gibt es noch keine Sprachaufnahmen. Das Bild bleibt beim Auftakt stehen, damit man lesen kann.

## Ohne Internet

Im Betrieb braucht der Lernprojektor kein Internet: alle Bilder, Texte, Töne und die Spracherkennung liegen auf dem Pi. Auch die Einrichtung geht offline, wenn
1. die nötigen Systempakete schon installiert sind (das ist nach der ersten Einrichtung der Fall) und
2. im Paket der Ordner `vorrat/` mit dem Spracherkennungsmodell liegt. Die Python-Pakete (`vorrat/wheels`) sind schon enthalten. Das Modell einmalig mit Internet laden: `bash vorrat/modell-laden.sh` (rund 45 MB). Ohne das Modell versucht `install.sh --sprache` den Download und überspringt die Spracherkennung, wenn er scheitert.

## Tastenform und Anlernen

Die vier Antworttasten tragen Formen: **grünes Dreieck (1), oranges Viereck (2), roter Kreis (3), gelber Stern (4)**, daneben der **weiße Knopf (5)** zum Sprechen und für das Menü. Die Anzeige im Spiel zeigt dieselben Formen und Farben. `bash neuinstallation.sh` lernt die Tasten am Ende der Installation neu an: Der Pi nennt nacheinander „das GRÜNE DREIECK“, „das ORANGE VIERECK“, „den ROTEN KREIS“, „den GELBEN STERN“ und „den WEISSEN KNOPF“, jeweils einmal drücken. Ohne neues Anlernen: `bash neuinstallation.sh --nfc --sprache`.

## Struktur: Figur, Fach, Themengebiet, Geschichte

Die Figur auf dem Lesegerät öffnet das Programm *Mathe · 2. Klasse* (`/mathe/`). Dort wählt das Kind mit den vier
Formtasten das Themengebiet nach Lehrplan und danach die Geschichte. Weiß geht jeweils einen Schritt zurück.
Alte Kartenzuordnungen (Mika, Fino, Nora) führen ebenfalls ins Menü. Der Katalog liegt in `public/katalog.json`.

## Neue Inhalte einspielen (ohne Internet)

1. Zip mit `paket.json` und Bildern auf den Pi kopieren (`scp paket.zip leon@lernprojektor.local:~`).
2. `bash /opt/lernprojektor/paket-einspielen.sh paket.zip` (prüft zuerst, baut erst bei fehlerfreiem Paket).
3. Die Geschichte erscheint sofort im passenden Themengebiet, ein Neustart ist nicht nötig.

`bash /opt/lernprojektor/paket-einspielen.sh --liste` zeigt alle Geschichten, `--entfernen <id>` löscht eine
importierte. Eingespielte Geschichten bleiben bei App-Updates erhalten. Format: `PAKET-FORMAT.md`.
