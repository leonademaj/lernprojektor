"""Erzeugt docs/verkabelung.png (Anschlussplan). Braucht Python-Playwright."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ZIEL = Path(__file__).with_name("verkabelung.png")
TASTEN = [("1 Grün", "#1f8a4c", 29), ("2 Rot", "#c0263c", 31), ("3 Blau", "#2563b0", 33),
          ("4 Gelb", "#e3b100", 37), ("5 Weiß", "#9aa0a6", 36)]
PINS = {29: ("#1f8a4c", "Grün"), 31: ("#c0263c", "Rot"), 33: ("#2563b0", "Blau"), 37: ("#e3b100", "Gelb"),
        36: ("#cfd3d8", "Weiß"), 39: ("#111", "GND"), 2: ("#e8730c", "NFC 5V"),
        3: ("#7b3f98", "NFC SDA"), 5: ("#6b7280", "NFC SCL")}


def text(x, y, inhalt, groesse=22, farbe="#17252a", anker="start", fett=400):
    return (f'<text x="{x}" y="{y}" font-size="{groesse}" fill="{farbe}" text-anchor="{anker}" '
            f'font-weight="{fett}">{inhalt}</text>')


def kasten(x, y, b, h, farbe, rand="none", r=8):
    return f'<rect x="{x}" y="{y}" width="{b}" height="{h}" rx="{r}" fill="{farbe}" stroke="{rand}" stroke-width="2"/>'


def linie(punkte, farbe, dicke=7):
    return f'<polyline points="{punkte}" fill="none" stroke="{farbe}" stroke-width="{dicke}" stroke-linecap="round" stroke-linejoin="round"/>'


s = [kasten(0, 0, 1400, 1580, "#ffffff", r=0)]
# 1 Steckbrett
s.append(text(40, 50, "1 · Steckbrett: alle Knöpfe teilen sich eine GND-Schiene", 30, fett=700))
s.append(kasten(40, 75, 1320, 470, "#f4f4f1", "#c9c9c2"))
s.append(linie("70,120 1330,120", "#2563b0", 5) + text(70, 108, "blaue Schiene (−) = GND", 20, "#2563b0", fett=700))
s.append(kasten(60, 298, 1280, 24, "#dcdcd5", r=3) + text(1325, 292, "Mittelrille", 18, "#777", "end"))
for i, (name, farbe, pin) in enumerate(TASTEN):
    x = 190 + i * 245
    s.append(kasten(x - 65, 245, 130, 130, "#222"))
    s.append(f'<circle cx="{x}" cy="310" r="52" fill="{farbe if i < 4 else "#f2f2f2"}" stroke="#555" stroke-width="2"/>')
    for dx in (-48, 48):
        for y in (236, 384):
            s.append(f'<circle cx="{x + dx}" cy="{y}" r="7" fill="#bbb" stroke="#555"/>')
    s.append(linie(f"{x + 48},236 {x + 48},122", "#111"))
    draht = farbe if i < 4 else "#b9bec4"
    s.append(linie(f"{x - 48},384 {x - 48},455", draht))
    s.append(kasten(x - 105, 455, 130, 40, draht) +
             text(x - 40, 483, f"Pin {pin}", 22, "#111" if i >= 3 else "#fff", "middle", 700))
    s.append(text(x, 528, name, 24, anker="middle", fett=700))
s.append(linie("1330,120 1342,120 1342,170", "#111") + kasten(1224, 165, 128, 40, "#111") +
         text(1288, 193, "Pin 39", 22, "#fff", "middle", 700))
s.append(text(40, 585, "Je Knopf zwei Beine, die sich schräg gegenüberliegen: unten links zum Pi-Pin, oben rechts zur blauen Schiene.", 22))

# 2 Pi-Pinleiste
s.append(text(40, 660, "2 · Pinleiste am Pi (Pins oben, USB-Buchsen rechts)", 30, fett=700))
s.append(kasten(40, 800, 1320, 150, "#1d6b45"))
s.append(text(40, 1030, "← SD-Karte", 22, fett=700) + text(1360, 1030, "USB-Buchsen →", 22, anker="end", fett=700))
for spalte in range(20):
    x = 85 + spalte * 65
    for pin, y in ((spalte * 2 + 2, 840), (spalte * 2 + 1, 910)):
        farbe, name = PINS.get(pin, ("#8f9a94", ""))
        s.append(f'<circle cx="{x}" cy="{y}" r="24" fill="{farbe}" stroke="#fff" stroke-width="2"/>')
        s.append(text(x, y + 7, str(pin), 19, "#111" if pin in (36, 37) or not name else "#fff", "middle", 700))
        if name:
            oben = y == 840
            ende = 765 if oben else 985
            versatz = {31: 22, 36: -4, 39: 22, 3: 22}.get(pin, 0)
            s.append(linie(f"{x},{y - 26 if oben else y + 26} {x},{ende + (8 if oben else -24) + versatz}", farbe, 3))
            s.append(text(x, ende + versatz, name, 19, anker="middle", fett=700))
s.append(text(40, 1075, "Obere Reihe (Platinenrand): gerade Zahlen. Untere Reihe: ungerade Zahlen. Pin 1 ist links unten.", 22))

# 3 NFC-Modul
s.append(text(40, 1150, "3 · PN532-NFC-Modul: Schalter und vier Kabel", 30, fett=700))
s.append(kasten(40, 1175, 560, 370, "#123c7a"))
for x, name, an in ((90, "SET0", "H"), (330, "SET1", "L")):
    s.append(text(x + 90, 1220, name, 26, "#fff", "middle", 700))
    s.append(kasten(x, 1240, 180, 70, "#d8dce2", r=10))
    s.append(kasten(x + (8 if an == "H" else 92), 1248, 80, 54, "#111"))
    s.append(text(x + 45, 1345, "H", 30, "#fff", "middle", 700) + text(x + 135, 1345, "L", 30, "#fff", "middle", 700))
s.append(text(320, 1420, "I2C:  SET0 auf H  ·  SET1 auf L", 28, "#fff", "middle", 700))
s.append(text(320, 1465, "Richtung nach dem Aufdruck H / L am Modul,", 20, "#cfe0ff", "middle"))
s.append(text(320, 1495, "nicht nach der Lage auf diesem Bild.", 20, "#cfe0ff", "middle"))
for i, (an_modul, ziel, farbe) in enumerate((
        ("5V (VCC)", "Pi Pin 2", "#e8730c"), ("GND", "blaue Schiene", "#111"),
        ("SDA", "Pi Pin 3", "#7b3f98"), ("SCL", "Pi Pin 5", "#6b7280"))):
    y = 1195 + i * 90
    s.append(kasten(640, y, 220, 64, "#123c7a") + text(750, y + 42, an_modul, 28, "#fff", "middle", 700))
    s.append(linie(f"860,{y + 32} 1090,{y + 32}", farbe, 9))
    s.append(kasten(1090, y, 270, 64, farbe) + text(1225, y + 42, ziel, 28, "#fff", "middle", 700))
s.append(text(640, 1565, "Am Modul zählt die Beschriftung der Pins.", 21, fett=700))

svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="1580" '
       'font-family="DejaVu Sans, sans-serif">' + "".join(s) + "</svg>")
with sync_playwright() as p:
    browser = p.chromium.launch()
    seite = browser.new_page(viewport={"width": 1400, "height": 1580}, device_scale_factor=1.5)
    seite.set_content(f"<body style='margin:0'>{svg}</body>")
    seite.screenshot(path=str(ZIEL))
    browser.close()
