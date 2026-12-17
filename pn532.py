"""Kleiner Treiber für das PN532-NFC-Modul am I2C-Bus des Raspberry Pi.

Liest ausschließlich die Kennung (UID) einer aufgelegten Karte. Auf die Karte wird
nichts geschrieben. Braucht keine Zusatzpakete. Protokoll: NXP PN532 User Manual.
"""
import fcntl
import glob
import os
import time

GERAET = "/dev/i2c-1"
ADRESSE = 0x24
I2C_SLAVE = 0x0703
QUITTUNG = b"\x00\x00\xff\x00\xff\x00"


class Bus:
    def __init__(self, geraet=GERAET, adresse=ADRESSE):
        self.fd = os.open(geraet, os.O_RDWR)
        try:
            fcntl.ioctl(self.fd, I2C_SLAVE, adresse)
        except OSError:
            os.close(self.fd)
            raise

    def write(self, daten):
        os.write(self.fd, daten)

    def read(self, anzahl):
        return os.read(self.fd, anzahl)

    def close(self):
        os.close(self.fd)


def rahmen(daten):
    laenge = len(daten)
    return bytes([0, 0, 0xFF, laenge, -laenge & 0xFF, *daten, -sum(daten) & 0xFF, 0])


class PN532:
    def __init__(self, bus):
        self.bus = bus

    def _warte(self, dauer):
        ende = time.monotonic() + dauer
        while time.monotonic() < ende:
            try:
                if self.bus.read(1) == b"\x01":
                    return
            except OSError:
                pass
            time.sleep(0.01)
        raise OSError("PN532 antwortet nicht")

    def _lies(self, anzahl):
        self._warte(1)
        return self.bus.read(anzahl + 1)[1:]  # erstes Byte ist die Bereit-Meldung

    def befehl(self, code, parameter=()):
        self.bus.write(rahmen([0xD4, code, *parameter]))
        if self._lies(len(QUITTUNG)) != QUITTUNG:
            raise OSError("PN532 hat den Befehl nicht bestätigt")
        antwort = self._lies(40)
        start = antwort.find(b"\x00\xff")
        if start < 0 or len(antwort) < start + 4:
            raise OSError("PN532: unlesbare Antwort")
        laenge = antwort[start + 2]
        daten = antwort[start + 4:start + 4 + laenge]
        if ((laenge + antwort[start + 3]) & 0xFF or len(daten) != laenge
                or sum(antwort[start + 4:start + 5 + laenge]) & 0xFF
                or daten[:2] != bytes([0xD5, code + 1])):
            raise OSError("PN532: beschädigte Antwort")
        return daten[2:]

    def starte(self):
        # Nach dem Einschalten schläft der Chip: der erste Befehl weckt ihn nur.
        try:
            self.befehl(0x14, (0x01, 0x14, 0x01))
        except OSError:
            time.sleep(0.05)
            self.befehl(0x14, (0x01, 0x14, 0x01))
        version = self.befehl(0x02)
        # Nur kurz nach einer Karte suchen, damit auch "keine Karte" schnell gemeldet wird.
        self.befehl(0x32, (0x05, 0xFF, 0x01, 0x02))
        return f"PN5{version[0]:02X} {version[1]}.{version[2]}"

    def uid(self):
        """Kennung der aufliegenden Karte als Hex-Text, sonst None."""
        antwort = self.befehl(0x4A, (0x01, 0x00))
        uid = None
        if antwort and antwort[0]:
            uid = antwort[6:6 + antwort[5]].hex().upper()
        # Funkfeld aus, damit eine liegende Karte beim nächsten Mal wieder antwortet.
        self.befehl(0x32, (0x01, 0x00))
        return uid


def oeffne(geraet=GERAET):
    """Startbereites Modul oder None, wenn keines am Bus hängt."""
    try:
        bus = Bus(geraet)
    except OSError:
        return None
    try:
        leser = PN532(bus)
        leser.starte()
        return leser
    except OSError:
        bus.close()
        return None


def weitere_geraete():
    """I2C-Busse, an denen der zweite Leser hängen kann (Pi 5: dtoverlay=i2c3-pi5,pins_22_23).

    Der erste Leser hängt am Standardbus (/dev/i2c-1). Beide Module haben die feste Adresse 0x24, deshalb
    braucht der zweite einen eigenen Bus. Bildschirm-Busse (HDMI) werden übersprungen.
    """
    gefunden = []
    for pfad in glob.glob("/sys/class/i2c-dev/i2c-*"):
        nummer = int(pfad.rsplit("-", 1)[1])
        try:
            with open(pfad + "/name", encoding="utf-8") as datei:
                name = datei.read().lower()
        except OSError:
            name = ""
        if nummer != 1 and not any(wort in name for wort in ("hdmi", "ddc", "vc4", "drm", "dpi")):
            gefunden.append(nummer)
    gefunden.sort(key=lambda n: (n != 3, n))   # /dev/i2c-3 zuerst
    return [f"/dev/i2c-{n}" for n in gefunden]


def oeffne_zweiten():
    """(Modul, Gerät) des zweiten Lesers oder None."""
    for geraet in weitere_geraete():
        leser = oeffne(geraet)
        if leser is not None:
            return leser, geraet
    return None
