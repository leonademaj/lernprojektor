#!/bin/bash
set -euo pipefail

if [[ $EUID -eq 0 ]]; then
    echo "Installation als normaler Desktop-Benutzer starten: bash install.sh" >&2
    exit 1
fi

quelle=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
ziel=/opt/lernprojektor
benutzer=$(id -un)

# Dateien der App, die ein Update ersetzt (Spielstände, Karten und Sprachmodell bleiben unberührt).
teile=(public server.py sprache.py pn532.py tasten.py lernpfade.json kiosk.sh werkzeug paket-einspielen.sh)

if [[ ${1:-} == --zurueck ]]; then
    [[ -d $ziel.vorher ]] || { echo "Es gibt keinen vorherigen Stand." >&2; exit 1; }
    for teil in "${teile[@]}"; do
        sudo rm -rf -- "${ziel:?}/$teil"
        if [[ -e $ziel.vorher/$teil ]]; then sudo cp -a -- "$ziel.vorher/$teil" "$ziel/"; fi
    done
    sudo systemctl restart lernprojektor.service
    echo "Zurück auf Stand $(cat "$ziel/public/version.txt" 2>/dev/null || echo unbekannt). Jetzt neu starten: sudo reboot"
    exit 0
fi

nfc=false
mac_audio=false
sprache=false
tasten=false
fino_piper_weg=false
for option in "$@"; do
    case "$option" in
        --nfc) nfc=true ;;
        --mac-audio) mac_audio=true ;;
        --sprache) sprache=true ;;
        --tasten) tasten=true ;;
        --fino-piper-entfernen) fino_piper_weg=true ;;
        *) echo "Aufruf: bash install.sh [--nfc] [--mac-audio] [--sprache] [--tasten] [--fino-piper-entfernen] | --zurueck" >&2; exit 1 ;;
    esac
done

# Pakete nur nachinstallieren, wenn sie fehlen. So klappt eine Neuinstallation auch ohne Internet.
paket() {
    local fehlt=()
    for p in "$@"; do dpkg -s "$p" >/dev/null 2>&1 || fehlt+=("$p"); done
    [[ ${#fehlt[@]} -eq 0 ]] || sudo apt-get install -y "${fehlt[@]}"
}
gpio=false
if [[ -r /proc/device-tree/model ]] && grep -aq "Raspberry Pi 5" /proc/device-tree/model &&
        ! /usr/bin/python3 -c 'import lgpio' 2>/dev/null; then
    gpio=true
fi
if "$nfc" || "$mac_audio" || "$gpio" || "$sprache"; then
    sudo apt-get update || echo "Kein Internet: es werden nur bereits installierte Pakete genutzt."
fi
if "$gpio"; then
    paket python3-lgpio
fi
if "$nfc"; then
    # PN532-Modul an den GPIO-Pins: I2C einschalten und dem Dienst-Benutzer erlauben.
    paket i2c-tools
    if command -v raspi-config >/dev/null; then sudo raspi-config nonint do_i2c 0; fi
    echo i2c-dev | sudo tee /etc/modules-load.d/lernprojektor-i2c.conf >/dev/null
    sudo usermod -aG i2c "$benutzer"
    # Zweiter Leser (Story-Figur): eigener I2C-Bus auf GPIO 22/23 (Pin 15 SDA, Pin 16 SCL), denn beide Module haben die Adresse 0x24.
    konfig=/boot/firmware/config.txt
    [[ -f $konfig ]] || konfig=/boot/config.txt
    if [[ -f $konfig ]] && ! grep -q '^dtoverlay=i2c3-pi5,pins_22_23' "$konfig"; then
        echo 'dtoverlay=i2c3-pi5,pins_22_23' | sudo tee -a "$konfig" >/dev/null
        echo "I2C für den zweiten Leser eingetragen ($konfig). Nach dem Neustart gilt er."
    fi
    # Alternativ ein USB-Leser (PC/SC).
    paket pcscd libccid python3-pyscard
    sudo systemctl enable --now pcscd.socket
    # Der Dienst läuft ohne Desktop-Sitzung. Ohne diese Regel verweigert pcscd den Zugriff.
    sudo install -d /etc/polkit-1/rules.d
    sudo tee /etc/polkit-1/rules.d/49-lernprojektor.rules >/dev/null <<RULE
polkit.addRule(function(action, subject) {
    if ((action.id == "org.debian.pcsc-lite.access_pcsc" ||
         action.id == "org.debian.pcsc-lite.access_card") && subject.user == "$benutzer") {
        return polkit.Result.YES;
    }
});
RULE
    # Die Kernel-NFC-Treiber belegen Leser wie den ACR122U, bevor pcscd ihn nutzen kann.
    printf 'blacklist pn533_usb\nblacklist pn533\nblacklist nfc\n' |
        sudo tee /etc/modprobe.d/lernprojektor-nfc.conf >/dev/null
fi
if "$mac_audio"; then
    paket ffmpeg pulseaudio-utils
fi

if ! command -v chromium >/dev/null && ! command -v chromium-browser >/dev/null; then
    echo "Chromium fehlt. Bitte Raspberry Pi OS mit Desktop und Chromium verwenden." >&2
    exit 1
fi
command -v curl >/dev/null
command -v labwc >/dev/null || {
    echo "Diese Installation erwartet Raspberry Pi OS Desktop mit labwc." >&2
    exit 1
}

sudo install -d -m 755 "$ziel"
# Den laufenden Stand sichern, damit "bash install.sh --zurueck" ihn wiederherstellen kann.
if [[ -f $ziel/server.py ]]; then
    sudo rm -rf -- "${ziel:?}.vorher"
    sudo install -d -m 755 "$ziel.vorher"
    for teil in "${teile[@]}"; do
        if [[ -e $ziel/$teil ]]; then sudo cp -a -- "$ziel/$teil" "$ziel.vorher/"; fi
    done
fi
sudo cp -R -- "$quelle/public" "$quelle/server.py" "$quelle/lernpfade.json" "$quelle/sprache.py" "$quelle/pn532.py" "$quelle/tasten.py" "$quelle/kiosk.sh" "$quelle/werkzeug" "$quelle/paket-einspielen.sh" "$quelle/vertonen.sh" "$quelle/stimmen-installieren.sh" "$quelle/diagnose.sh" "$ziel/"
sudo chmod 755 "$ziel/kiosk.sh" "$ziel/paket-einspielen.sh" "$ziel/vertonen.sh" "$ziel/stimmen-installieren.sh" "$ziel/diagnose.sh"
# Auf dem Pi eingespielte Geschichten (Inhaltspakete) überstehen jedes Update, ebenso alle schon erzeugte Sprache.
# (Bei der Neuinstallation liegt der alte Stand in ALT_PUBLIC.)
alt_public=${ALT_PUBLIC:-$ziel.vorher/public}
if [[ -d $alt_public/inhalte ]]; then
    sudo install -d -m 755 "$ziel/public/inhalte"
    sudo cp -a -n -- "$alt_public/inhalte/." "$ziel/public/inhalte/"
    sudo python3 "$ziel/werkzeug/inhalt_bauen.py" --uebernehmen "$alt_public/katalog.json" --ziel "$ziel/public" || true
fi
if "$fino_piper_weg"; then
    sudo python3 "$ziel/werkzeug/inhalt_bauen.py" --fino-piper-entfernen --ziel "$ziel/public" || true
fi
if [[ -d $alt_public ]]; then
    sudo python3 "$ziel/werkzeug/vertonung_uebernehmen.py" "$alt_public" "$ziel/public" || true
fi

# Offline-Spracherkennung: einmalig Internet bei der Einrichtung, danach nicht mehr.
# Scheitert sie, wird der Rest trotzdem fertig installiert.
sprache_einrichten() {
    paket alsa-utils python3-venv unzip &&
    { [[ -x $ziel/venv/bin/python ]] || sudo python3 -m venv --system-site-packages "$ziel/venv"; } &&
    if [[ -d $quelle/vorrat/wheels ]]; then
        sudo "$ziel/venv/bin/pip" install --no-index --find-links "$quelle/vorrat/wheels" vosk==0.3.45
    else
        sudo "$ziel/venv/bin/pip" install vosk==0.3.45
    fi &&
    { # Piper (Sprachausgabe) kommt aus demselben Vorrat; die Stimmen liegen in vorrat/stimmen.
      if [[ -d $quelle/vorrat/wheels ]]; then
          sudo "$ziel/venv/bin/pip" install --no-index --find-links "$quelle/vorrat/wheels" piper-tts || echo "Hinweis: Piper nicht installiert, Geschichten bleiben ohne neue Vertonung."
      fi
      if [[ -d $quelle/vorrat/stimmen ]]; then
          sudo install -d -m 755 "$ziel/stimmen" && sudo cp -a -n -- "$quelle/vorrat/stimmen/." "$ziel/stimmen/"
      fi
      true
    } &&
    { [[ -d $ziel/modell-de ]] || {
        tmp=$(mktemp -d) &&
        if [[ -f $quelle/vorrat/vosk-model-small-de-0.15.zip ]]; then
            cp "$quelle/vorrat/vosk-model-small-de-0.15.zip" "$tmp/modell.zip"
        else
            curl -fL -o "$tmp/modell.zip" https://alphacephei.com/vosk/models/vosk-model-small-de-0.15.zip
        fi &&
        unzip -q "$tmp/modell.zip" -d "$tmp" &&
        sudo chmod -R a+rX "$tmp/vosk-model-small-de-0.15" &&
        sudo cp -R "$tmp/vosk-model-small-de-0.15" "$ziel/modell-de" &&
        rm -rf "$tmp"
    }; }
}
sprache_fehlt=false
if "$sprache" && ! sprache_einrichten; then
    sprache_fehlt=true
fi
python=/usr/bin/python3
[[ -x $ziel/venv/bin/python ]] && python=$ziel/venv/bin/python

# Stand sichtbar machen: aus dem GitHub-ZIP (VERSION) oder aus einem Git-Checkout.
stand=$(cat "$quelle/VERSION" 2>/dev/null || true)
if [[ ! $stand =~ ^[0-9a-f]{7,40}$ ]]; then
    stand=$(git -C "$quelle" rev-parse HEAD 2>/dev/null || echo unbekannt)
fi
echo "${stand:0:7}" | sudo tee "$ziel/public/version.txt" >/dev/null
if "$mac_audio"; then
    sudo touch "$ziel/mac-audio"
fi

sudo tee /etc/systemd/system/lernprojektor.service >/dev/null <<UNIT
[Unit]
Description=Digitaler Lernprojektor
After=local-fs.target

[Service]
Type=simple
User=$benutzer
RuntimeDirectory=lernprojektor
RuntimeDirectoryMode=0700
StateDirectory=lernprojektor
Environment=XDG_RUNTIME_DIR=/run/user/$(id -u)
WorkingDirectory=/run/lernprojektor
ExecStart=$python /opt/lernprojektor/server.py
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
UNIT

mkdir -p "$HOME/.config/labwc"
autostart="$HOME/.config/labwc/autostart"
if [[ ! -e $autostart ]] && [[ -f /etc/xdg/labwc/autostart ]]; then
    cp /etc/xdg/labwc/autostart "$autostart"
fi
touch "$autostart"
if ! grep -Fxq '/opt/lernprojektor/kiosk.sh &' "$autostart"; then
    printf '\n/opt/lernprojektor/kiosk.sh &\n' >> "$autostart"
fi

sudo systemctl daemon-reload
sudo systemctl enable lernprojektor.service
# Verkabelung lernen. Der Dienst darf die Pins dabei nicht belegen.
if "$tasten"; then
    sudo systemctl stop lernprojektor.service
    gelernt=$(mktemp)
    if (cd /tmp && PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3 "$ziel/tasten.py") >"$gelernt"; then
        sudo install -D -m 644 "$gelernt" /etc/lernprojektor/tasten.json
    else
        echo "ACHTUNG: Keine Taste erkannt, die Belegung bleibt unverändert." >&2
    fi
    rm -f "$gelernt"
fi
# Sprachausgabe: fehlende Sätze mit Piper vertonen (offline). Scheitert das, läuft alles weiter, nur ohne Ton.
if [[ -x $ziel/venv/bin/python ]] && ls "$ziel"/stimmen/*.onnx >/dev/null 2>&1; then
    echo "Vertone die Geschichten (einige Minuten, nur beim ersten Mal)..."
    "$ziel/vertonen.sh" || echo "Hinweis: Vertonung unvollständig. Später erneut: bash /opt/lernprojektor/vertonen.sh" >&2
else
    echo "Hinweis: Keine Piper-Stimmen gefunden. Mit Internet: bash vorrat/stimmen-laden.sh, danach bash install.sh oder bash /opt/lernprojektor/vertonen.sh" >&2
fi
sudo systemctl restart lernprojektor.service
if "$sprache_fehlt"; then
    echo "ACHTUNG: Die Spracherkennung wurde nicht eingerichtet (siehe Meldungen oben). Alles andere läuft mit den Tasten." >&2
fi
echo "Installiert (Stand ${stand:0:7}). Jetzt neu starten: sudo reboot"
