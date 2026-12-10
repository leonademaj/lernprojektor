#!/bin/bash
set -euo pipefail

if [[ $EUID -eq 0 ]]; then
    echo "Installation als normaler Desktop-Benutzer starten: bash install.sh" >&2
    exit 1
fi

quelle=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
ziel=/opt/lernprojektor
benutzer=$(id -un)

nfc=false
mac_audio=false
for option in "$@"; do
    case "$option" in
        --nfc) nfc=true ;;
        --mac-audio) mac_audio=true ;;
        *) echo "Aufruf: bash install.sh [--nfc] [--mac-audio]" >&2; exit 1 ;;
    esac
done

gpio=false
if [[ -r /proc/device-tree/model ]] && grep -aq "Raspberry Pi 5" /proc/device-tree/model &&
        ! /usr/bin/python3 -c 'import lgpio' 2>/dev/null; then
    gpio=true
fi
if "$nfc" || "$mac_audio" || "$gpio"; then
    sudo apt-get update
fi
if "$gpio"; then
    sudo apt-get install -y python3-lgpio
fi
if "$nfc"; then
    sudo apt-get install -y pcscd libccid python3-pyscard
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
    sudo apt-get install -y ffmpeg pulseaudio-utils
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
sudo cp -R -- "$quelle/public" "$quelle/server.py" "$quelle/lernpfade.json" "$quelle/kiosk.sh" "$ziel/"
sudo chmod 755 "$ziel/kiosk.sh"

# Stand sichtbar machen: aus dem GitHub-ZIP (VERSION) oder aus einem Git-Checkout.
stand=$(cat "$quelle/VERSION" 2>/dev/null || true)
if [[ ! $stand =~ ^[0-9a-f]{40}$ ]]; then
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
WorkingDirectory=/run/lernprojektor
ExecStart=/usr/bin/python3 /opt/lernprojektor/server.py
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
sudo systemctl restart lernprojektor.service
echo "Installiert (Stand ${stand:0:7}). Jetzt neu starten: sudo reboot"
