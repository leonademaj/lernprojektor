# Drehbuch · Fino und das Rad fürs Werkstattfest (Zählen und Muster, Staffel 1)

Stand 14.12.2026 · Fino ist Hauptfigur, Nora (Biberin) Begleiterin, Ben ihr kleiner Bruder, Opa Biber. Nur Tiere. Stimmen: Erzähler, Fino (kindlich), Nora. 26 Bilder, Prompts im Paket `bildauftrag-werkstattfest.zip`.

Quelle: Projektdokument „Drehbuch Werkstattfest Staffel 1“. `werkzeug/drehbuch_bauen.py` macht daraus die drei Folgen.

| Folge | Ort | Schwerpunkt |
| --- | --- | --- |
| 1 · Das Zahnrad | Scheune, Dachboden | Zweierschritte vor und zurück bis 20, ungerade Zahlen |
| 2 · Der Weg zum Windrad | Werkstatt, Weg, Brücke | Fünferschritte vor und zurück bis 95 |
| 3 · Das Windrad dreht sich | Windrad, Festwiese | Zehnerschritte bis 100, auch von 13 und 25 aus, rückwärts von 100 |

---

## Folge 1 · Das Zahnrad

**Szene 1** 🖼 `z1f1-e1-ankunft`
- Erzähler: Am Fluss liegt das Dorf der Biber. Heute ist dort Werkstattfest.
- Erzähler: Fino wandert über die kleine Holzbrücke.
- Fino: Hier riecht es nach frischem Holz! Und nach Kuchen!

**Szene 2** 🖼 `z1f1-titel`
- Erzähler: Mitten im Hof steht ein großes Windrad. Aber es bewegt sich nicht. Daneben steht Nora, die Biberin.
- Nora: Hallo Fino! Unser Windrad dreht sich nicht. Dabei soll es heute die Lichterketten antreiben!
- Fino: Oh! Was ist denn kaputt?

**Szene 3** 🖼 `z1f1-e2-loch`
- Nora: Schau, hier oben fehlt ein Zahnrad. Ohne Zahnrad dreht sich nichts.
- Nora: Opa Biber hat ein neues gebaut. Es liegt auf dem Dachboden der Scheune.
- Fino: Dann holen wir es! Komm, Nora!

▶ **A1** 4, 6, 8, ? → **10** (falsch: 9, 12, 6) · 🖼 `z1f1-1-treppe` · Die Treppe zum Dachboden ist steil. Fino springt immer zwei Stufen auf einmal.

▶ **A2** 10, 12, 14, ? → **16** (falsch: 15, 18, 24) · 🖼 `z1f1-1-treppe` · Fino springt weiter, immer zwei Stufen auf einmal.

**Szene 4** 🖼 `z1f1-e3-dachboden`
- Erzähler: Oben auf dem Dachboden ist es staubig. Überall stehen Kisten.
- Nora: Opa schreibt auf jede Kiste eine Nummer. Immer in Zweierschritten.
- Fino: Dann finden wir die richtige Kiste bestimmt!

▶ **A3** 20, 18, 16, ? → **14** (falsch: 15, 12, 18) · 🖼 `z1f1-3-kisten` · Die Kisten stehen in einer Reihe. Ihre Nummern werden immer um zwei kleiner.

▶ **A4** 11, 13, 15, ? → **17** (falsch: 16, 19, 13) · 🖼 `z1f1-3-kisten` · In der Ecke stehen Kisten mit anderen Nummern. Elf, dreizehn, fünfzehn.

**Szene 5** 🖼 `z1f1-e4-zahnrad`
- Erzähler: In Kiste siebzehn glänzt etwas Goldenes.
- Fino: Das Zahnrad! Wir haben es!
- Nora: Super! Aber es ist schwer. Wir bringen es mit dem Aufzug nach unten.

▶ **A5** 18, 16, 14, ? → **12** (falsch: 13, 10, 16) · 🖼 `z1f1-5-aufzug` · Das Zahnrad ist schwer. Nora lässt es mit dem Aufzug nach unten.

▶ **A6** 8, 6, 4, ? → **2** (falsch: 3, 0, 6) · 🖼 `z1f1-5-aufzug` · Der Aufzug ruckelt weiter nach unten.

**Szene 6** 🖼 `z1f1-ende`
- Erzähler: Unten in der Scheune liegt das Zahnrad. Nora putzt es blank.
- Nora: Jetzt brauchen wir noch Schrauben und einen Wagen.
- Fino: Und dann ab zum Windrad!
- Erzähler: Wie es weitergeht, erfahrt ihr in der nächsten Folge.

---

## Folge 2 · Der Weg zum Windrad

**Szene 1** 🖼 `z1f1-ende`
- Erzähler: Was bisher geschah: Fino hilft Nora beim Werkstattfest der Biber. Das Zahnrad haben sie gefunden. Jetzt muss es zum Windrad.

**Szene 2** 🖼 `z1f2-titel`
- Erzähler: In der Werkstatt hängen Sägen, Hämmer und Zangen. Ben, Noras kleiner Bruder, sortiert Schrauben.
- Nora: Für das Zahnrad brauchen wir genau zwanzig Schrauben.
- Fino: In jedem Kästchen liegen fünf. Lass uns zählen!

▶ **A1** 5, 10, 15, ? → **20** (falsch: 16, 25, 19) · 🖼 `z1f2-1-schrauben` · In jedem Kästchen liegen fünf Schrauben. Fino zählt die Kästchen zusammen.

▶ **A2** 40, 35, 30, ? → **25** (falsch: 26, 20, 35) · 🖼 `z1f2-1-schrauben` · Ben räumt die übrigen Kästchen ins Regal. Darauf steht vierzig, fünfunddreißig, dreißig.

**Szene 3** 🖼 `z1f2-e1-wagen`
- Erzähler: Das Zahnrad ist schwer. Nora holt den alten Bollerwagen.
- Nora: Ups, die Räder wackeln!
- Fino: Kein Problem. Wir ziehen ihn ganz vorsichtig.

▶ **A3** 30, 25, 20, ? → **15** (falsch: 16, 10, 25) · 🖼 `z1f2-3-wegsteine` · Auf dem Weg stehen Steine. Sie zeigen, wie viele Schritte es noch bis zur Brücke sind.

**Szene 4** 🖼 `z1f2-4-bruecke`
- Erzähler: Am Weg fließt ein kleiner Bach. Die Brücke hat lose Bretter.
- Nora: Wir dürfen nur auf die richtigen Bretter treten!
- Fino: Die richtigen Bretter haben Zahlen in Fünferschritten.

▶ **A4** 25, 30, 35, ? → **40** (falsch: 36, 45, 30) · 🖼 `z1f2-4-bruecke` · Auf den richtigen Brettern stehen Zahlen in Fünferschritten.

▶ **A5** 45, 50, 55, ? → **60** (falsch: 56, 65, 50) · 🖼 `z1f2-4-bruecke` · Fino ist schon in der Mitte der Brücke.

**Szene 5** 🖼 `z1f2-6-lichterkette`
- Erzähler: Endlich sind sie am Windrad. Überall hängen Lichterketten für das Fest.
- Nora: Opa hat an jede Lichterkette ein Schild gehängt.

▶ **A6** 80, 85, 90, ? → **95** (falsch: 96, 100, 91) · 🖼 `z1f2-6-lichterkette` · An jeder Lichterkette hängt ein Schild. Achtzig, fünfundachtzig, neunzig.

**Szene 6** 🖼 `z1f2-ende`
- Erzähler: Fino schaut am Windrad hinauf. Die Achse ist ganz weit oben.
- Fino: Wie kommen wir da hinauf?
- Nora: Mit Opas langer Leiter!
- Erzähler: Ob Fino das Zahnrad einbauen kann, erfahrt ihr in der nächsten Folge.

---

## Folge 3 · Das Windrad dreht sich

**Szene 1** 🖼 `z1f2-ende`
- Erzähler: Was bisher geschah: Fino und Nora haben das Zahnrad, die Schrauben und den Wagen zum Windrad gebracht. Jetzt muss das Zahnrad ganz nach oben.

**Szene 2** 🖼 `z1f3-titel`
- Nora: Das ist Opas lange Leiter. An jeder zehnten Sprosse hängt ein Schild.
- Fino: Ich klettere hinauf. Halt du die Leiter fest!

▶ **A1** 10, 20, 30, ? → **40** (falsch: 31, 50, 41) · 🖼 `z1f3-1-leiter` · An jeder zehnten Sprosse hängt ein Schild. Zehn, zwanzig, dreißig.

▶ **A2** 40, 50, 60, ? → **70** (falsch: 61, 80, 71) · 🖼 `z1f3-1-leiter` · Fino klettert immer höher. Vierzig, fünfzig, sechzig.

**Szene 3** 🖼 `z1f3-e1-oben`
- Erzähler: Fino ist ganz oben. Der Wind pfeift um seine Ohren.
- Fino: Nora, ich sehe das ganze Dorf!
- Nora: Schnell, setz das Zahnrad ein!

▶ **A3** 13, 23, 33, ? → **43** (falsch: 34, 44, 53) · 🖼 `z1f3-3-baenke` · Von oben sieht Fino die Festbänke. Ihre Nummern sind dreizehn, dreiundzwanzig, dreiunddreißig.

**Szene 4** 🖼 `z1f3-e2-hinunter`
- Erzähler: Das Zahnrad sitzt fest. Fino klettert vorsichtig hinunter.
- Nora: Jetzt fehlt nur noch der Start! Alle Gäste zählen mit.

▶ **A4** 100, 90, 80, ? → **70** (falsch: 79, 60, 71) · 🖼 `z1f3-4-countdown` · Alle Gäste zählen den Start in Zehnerschritten rückwärts. Hundert, neunzig, achtzig.

▶ **A5** 50, 40, 30, ? → **20** (falsch: 29, 10, 21) · 🖼 `z1f3-4-countdown` · Es ist gleich so weit. Fünfzig, vierzig, dreißig.

**Szene 5** 🖼 `z1f3-5-dreht`
- Erzähler: Nora zieht den Hebel. Das Zahnrad greift, und das Windrad dreht sich!
- Fino: Es dreht sich! Schau, die Lichterketten leuchten!

▶ **A6** 25, 35, 45, ? → **55** (falsch: 56, 46, 65) · 🖼 `z1f3-6-lampions` · An der Lichterkette leuchten Lampions mit Zahlen. Fünfundzwanzig, fünfunddreißig, fünfundvierzig.

**Szene 6** 🖼 `z1f3-ende`
- Erzähler: Das Werkstattfest beginnt. Es gibt Musik, Kuchen und Tanz unter dem Windrad.
- Nora: Danke, Fino! Ohne dich hätte sich heute nichts gedreht.
- Fino: Das haben wir zusammen geschafft. Und du hast mitgezählt!

**Szene 7** 🖼 `z1f3-e3-abend`
- Erzähler: Am Abend sitzen Fino und Nora am Fluss. Die Lichter des Windrads spiegeln sich im Wasser.
- Nora: Fino, morgen bauen wir etwas ganz Neues. Kommst du wieder?
- Erzähler: Aber das ist eine neue Geschichte.
