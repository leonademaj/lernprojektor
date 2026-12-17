# Anschlussplan: fünf Tasten und PN532-NFC-Modul

![Anschlussplan](docs/verkabelung.png)

**Vor jedem Umstecken:** Pi herunterfahren (`sudo shutdown now`) und das Netzteil ziehen.

## Material

| Teil | Anzahl |
| --- | ---: |
| Knöpfe 12 × 12 mm (grünes Dreieck, oranges Viereck, roter Kreis, gelber Stern und ein fünfter als „Weiß“, Form der Kappe egal) | 5 |
| Kabel Buchse–Stift (Pi zum Steckbrett: 5 Signale und 1 × GND; Modul-GND zur Schiene) | 7 |
| Kabel Buchse–Buchse (Modul zum Pi: 5V, SDA, SCL) | 3 |
| Kurze Brücken Stift–Stift (Knopf zur GND-Schiene) | 5 |

## 1. Alles abziehen

Zieh alle bisherigen Kabel vom Pi und vom Steckbrett ab. Dann stimmt am Ende sicher jede Verbindung.

## 2. Knöpfe setzen

- Reihenfolge von links nach rechts aus Sicht des Kindes: **grünes Dreieck ▲, oranges Viereck ■, roter Kreis ●, gelber Stern ★, Weiß**. So steht es auch auf der Projektion.
- Jeder Knopf sitzt **quer über der Mittelrille**: zwei Beine oberhalb, zwei unterhalb.
- Zwischen zwei Knöpfen ein paar Spalten frei lassen.

## 3. Eine einzige GND-Leitung

1. Ein schwarzes Kabel von **Pi Pin 39** in die **blaue Schiene (−)** des Steckbretts.
2. Von jedem Knopf eine kurze Brücke von seinem **oberen rechten Bein** (ein Loch in derselben Spalte) in die blaue Schiene.

Ist die blaue Linie auf deinem Brett in der Mitte unterbrochen, überbrücke die Lücke oder setze alle Knöpfe auf eine Hälfte. Die rote Schiene bleibt leer, die Knöpfe brauchen keine Spannung.

## 4. Fünf Signalkabel

Vom **unteren linken Bein** jedes Knopfs (ein Loch in derselben Spalte, auf der anderen Seite der Rille) zum Pi:

| Knopf | Kabelfarbe | Pi Pin | Wo am Pi (von den USB-Buchsen aus gezählt) |
| --- | --- | ---: | --- |
| 1 Dreieck ▲ Grün | grün | 29 | innere Reihe, 6. Pin |
| 2 Viereck ■ Orange | orange | 31 | innere Reihe, 5. Pin |
| 3 Kreis ● Rot | rot | 33 | innere Reihe, 4. Pin |
| 4 Stern ★ Gelb | gelb | 37 | innere Reihe, 2. Pin |
| 5 Weiß | weiß | 36 | **äußere** Reihe (Platinenrand), 3. Pin |
| GND-Schiene | schwarz | 39 | innere Reihe, 1. Pin |

Schräg gegenüberliegende Beine zu verwenden hat einen Grund: So schaltet der Knopf immer erst beim Drücken, egal wie herum er steckt.

**Sind die Tasten anders verkabelt?** Dann muss nichts umgesteckt werden: `bash install.sh --tasten` fragt nacheinander grünes Dreieck, oranges Viereck, roten Kreis, gelben Stern und Weiß ab und merkt sich die benutzten Pins (`/etc/lernprojektor/tasten.json`). Nötig sind nur die gemeinsame GND-Leitung und je Knopf ein Signalkabel an einem freien GPIO-Pin.

## 5b. Zweites NFC-Modul (Story-Figur)

Leser 1 (Fach-Figur) hängt wie unten an Pin 2, 3, 5. Leser 2 (Story-Figur) braucht einen eigenen I2C-Bus, weil beide Module die feste Adresse 0x24 haben:

| Modul 2 | Pi |
| --- | --- |
| 5V | Pin 4 |
| GND | Pin 14 |
| SDA | Pin 15 (GPIO 22) |
| SCL | Pin 16 (GPIO 23) |

`install.sh --nfc` trägt `dtoverlay=i2c3-pi5,pins_22_23` in `/boot/firmware/config.txt` ein (nach dem Neustart gültig). Beide Module vorher auf I2C-Modus stellen (SET0 = H, SET1 = L) und prüfen, dass SDA und SCL auf 3,3 V liegen.
Prüfen mit `sudo python3 nfc_test.py`: Es meldet beide Leser. Die Pins stammen aus dem Gehäuse-Chat (Gehäuse und Controller Konzept).

Bedienung: Fach-Figur auf Leser 1 öffnet das Fach, zusammen mit der Story-Figur auf Leser 2 startet die nächste Folge der Reihe (die erste Folge ohne drei Sterne). Passt die Story nicht zum Fach, bleibt es beim Fach.

## 5. PN532-NFC-Modul

**Schalter zuerst:** `SET0` auf **H**, `SET1` auf **L** (nach dem Aufdruck am Modul). Das wählt I2C.

| Pin am Modul | Kabelfarbe | Ziel | Wo am Pi (vom SD-Karten-Ende aus gezählt) |
| --- | --- | --- | --- |
| 5V oder VCC | orange | Pi Pin 2 | äußere Reihe, 1. Pin |
| GND | grau oder schwarz | blaue Schiene | |
| SDA | lila | Pi Pin 3 | innere Reihe, 2. Pin |
| SCL | grau | Pi Pin 5 | innere Reihe, 3. Pin |

Die Modulpins nach ihrer **Beschriftung** wählen. Die Löcher `SVDD`, `SIGIN`, `SINOUT`, `SSCK`, `INT0`, `INT1`, `P30`, `P31`, `P35` bleiben frei.

Hast du ein Multimeter: Schließe zuerst nur 5V und GND an und miss zwischen SDA und GND. Erwartet sind etwa 3,3 V. Zeigt es 5 V, verbinde SDA und SCL **nicht** mit dem Pi.

## 6. Software und Prüfung

```bash
curl -L -o Lernprojektor.zip https://github.com/leonademaj/lernprojektor/archive/refs/heads/vercel-pi-test.zip
rm -rf ~/lp-neu && python3 -m zipfile -e Lernprojektor.zip ~/lp-neu
cd ~/lp-neu/lernprojektor-* && bash install.sh --nfc && sudo reboot
```

Nach dem Neustart in einem Terminal auf dem Pi:

```bash
python3 ~/lp-neu/lernprojektor-*/pruefe_hardware.py
```

Erwartet: `Tasten: ready · Kartenleser: ready PN532 (I2C)`. Dann zeigt jede Taste ihre Nummer und Farbe, und eine aufgelegte Karte ihre Kennung.

| Meldung | Prüfen |
| --- | --- |
| Kartenleser `waiting` | Schalter, SDA/SCL vertauscht, 5V und GND. `i2cdetect -y 1` muss `24` zeigen. |
| Taste meldet nichts | Pin am Pi, Brücke zur blauen Schiene, und ob Brücke und Signal an schräg gegenüberliegenden Beinen sitzen |
| Taste meldet falsche Farbe | Signalkabel am Pi vertauscht |

Hilft das nicht: `bash diagnose.sh` ausführen und die `diagnose.txt` weitergeben.

## 7. Karten zuordnen

Auf die Karten wird **nichts programmiert**. Jede Karte hat ab Werk eine eigene Kennung, der Pi merkt sich nur, welches Abenteuer dazu gehört.

1. Startbildschirm zeigen.
2. Neue Karte auflegen und liegen lassen. Es erscheint **Neue Lernkarte**.
3. **grünes Dreieck** = Mika, **roter Kreis** = Fino, **gelber Stern** = Nora drücken.
4. Karte abnehmen. Beim nächsten Auflegen startet das Abenteuer.

**Ändern:** Liegt eine zugeordnete Karte auf dem Startbildschirm (zum Beispiel nach der Rückkehr aus dem Spiel), öffnet **Weiß** die Auswahl erneut, **Rot** entfernt die Zuordnung. Alternativ geht alles auf der [Erwachsenenseite](RASPBERRY-PI.md).

Es funktionieren **13,56-MHz-Karten** (MIFARE/NTAG, meist liegen eine weiße Karte und ein Anhänger beim Modul). 125-kHz-Karten werden nicht gelesen. Handys und Bankkarten eignen sich nicht, weil viele bei jedem Auflegen eine andere Kennung senden.
