#!/bin/bash
# Komplette Neuinstallation: findet ältere Installationen und Autostarts, räumt sie
# in einen Sicherungsordner (nichts wird gelöscht) und installiert danach frisch.
# Tastenbelegung und im Terminal angelegte Karten (/etc/lernprojektor) bleiben.
# Aufruf: bash neuinstallation.sh              (mit NFC, Sprache und Tasten anlernen)
#         bash neuinstallation.sh --nfc --sprache --tasten (zusätzlich Tasten neu anlernen)
set -uo pipefail
[[ $EUID -ne 0 ]] || { echo "Bitte ohne sudo starten: bash neuinstallation.sh" >&2; exit 1; }

quelle=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
W=${WURZEL:-}   # nur für Tests
alt="$HOME/lernprojektor-alt-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$alt"
optionen=("$@"); [[ $# -gt 0 ]] || optionen=(--nfc --sprache --tasten)

muster='lernprojektor|lernspiel|lernbox|projektor|fino|mika|chromium[^#]*(--kiosk|--app=|localhost|127\.0\.0\.1|file://)'
melde() { echo "$*" | tee -a "$alt/bericht.txt"; }
sichere() { sudo cp -a --parents -- "$1" "$alt/"; }

melde "=== Vorher läuft ==="
pgrep -af chromium | grep -oE '(https?|file)://[^ ]+' | sort -u | while read -r url; do melde "Browser zeigt: $url"; done

# 1. Dienste (systemweit und je Benutzer)
for einheit in "$W"/etc/systemd/system/*.service "$HOME"/.config/systemd/user/*.service; do
    [[ -f $einheit && ! -L $einheit ]] || continue
    name=$(basename "$einheit")
    { echo "$name"; grep -E '^(ExecStart|WorkingDirectory)=' "$einheit"; } | grep -qiE "$muster" || continue
    melde "GEFUNDEN Dienst: $einheit"
    sichere "$einheit"
    if [[ $einheit == "$HOME"/* ]]; then systemctl --user disable --now "$name" 2>/dev/null
    else sudo systemctl disable --now "$name" 2>/dev/null; fi
    sudo rm -f -- "$einheit"
done

# 2. Autostart-Dateien: nur die passenden Zeilen entfernen
for datei in "$W"/etc/xdg/labwc/autostart "$HOME"/.config/labwc/autostart "$HOME"/.config/wayfire.ini \
             "$W"/etc/xdg/lxsession/*/autostart "$HOME"/.config/lxsession/*/autostart "$W"/etc/rc.local; do
    [[ -f $datei ]] && grep -qiE "$muster" "$datei" || continue
    grep -iE "$muster" "$datei" | while read -r zeile; do melde "GEFUNDEN in $datei: $zeile"; done
    sichere "$datei"
    neu=$(mktemp); grep -viE "$muster" "$datei" >"$neu"
    sudo cp -- "$neu" "$datei"; rm -f "$neu"
done

# 3. Desktop-Autostarts
for datei in "$HOME"/.config/autostart/*.desktop "$W"/etc/xdg/autostart/*.desktop; do
    [[ -f $datei ]] || continue
    { basename "$datei"; grep '^Exec=' "$datei"; } | grep -qiE "$muster" || continue
    melde "GEFUNDEN Autostart: $datei"
    sichere "$datei"; sudo rm -f -- "$datei"
done

# 4. Zeitgesteuerte Starts
if crontab -l 2>/dev/null | grep -qiE "$muster"; then
    crontab -l >"$alt/crontab"
    melde "GEFUNDEN in crontab: $(crontab -l | grep -iE "$muster")"
    grep -viE "$muster" "$alt/crontab" | crontab -
fi

# Die geladenen Piper-Stimmen (rund 300 MB) bleiben erhalten, damit kein erneuter Download nötig ist.
behalten=$(mktemp -d)
[[ -d $W/opt/lernprojektor/stimmen ]] && sudo cp -a "$W/opt/lernprojektor/stimmen" "$behalten/"
# Am Gerät zugeordnete Karten, Einstellungen und Spielstände bleiben ebenfalls (sonst ist die Figur plötzlich unbekannt).
# Eingespielte Geschichten und schon erzeugte Sprache ebenfalls (nichts wird neu vertont oder neu importiert).
[[ -d $W/opt/lernprojektor/public ]] && sudo cp -a "$W/opt/lernprojektor/public" "$behalten/public-alt"
mkdir -p "$behalten/zustand"
for datei in karten.json einstellungen.json stand.json; do
    [[ -f $W/var/lib/lernprojektor/$datei ]] && sudo cp -a "$W/var/lib/lernprojektor/$datei" "$behalten/zustand/"
done

# 5. Laufende Anzeige beenden und alte Programmordner wegräumen
pkill -x chromium 2>/dev/null; pkill -x chromium-browser 2>/dev/null
for ordner in "$W"/opt/*[Ll]ern* "$W"/opt/*[Pp]rojektor* "$W"/var/lib/lernprojektor \
              "$HOME"/.local/share/lernprojektor; do
    [[ -e $ordner ]] || continue
    melde "GEFUNDEN Ordner: $ordner"
    ablage="$alt/$(echo "${ordner#"$W"}" | tr '/' '_')"
    sudo mv -- "$ordner" "$ablage"
done
sudo systemctl daemon-reload

if [[ -d $behalten/stimmen ]]; then
    sudo install -d -m 755 "$W/opt/lernprojektor" && sudo cp -a "$behalten/stimmen" "$W/opt/lernprojektor/"
    melde "Piper-Stimmen übernommen."
fi
if compgen -G "$behalten/zustand/*" >/dev/null; then
    sudo install -d -m 755 -o "$(id -un)" "$W/var/lib/lernprojektor" && sudo cp -a "$behalten"/zustand/. "$W/var/lib/lernprojektor/" &&
        sudo chown -R "$(id -un)" "$W/var/lib/lernprojektor"
    melde "Karten-Zuordnung, Einstellungen und Spielstände übernommen."
fi

melde "=== Frische Installation ==="
ALT_PUBLIC="$behalten/public-alt" bash "$quelle/install.sh" "${optionen[@]}" || { melde "Installation abgebrochen, siehe Meldungen oben."; sudo rm -rf "$behalten"; exit 1; }
sudo rm -rf "$behalten"

melde "=== Prüfung ==="
melde "Dienst liefert Stand: $(curl -s --retry 10 --retry-delay 1 --retry-connrefused http://127.0.0.1:8765/version.txt)"
grep -v '^#' "$HOME/.config/labwc/autostart" | grep -iE "$muster" | while read -r zeile; do melde "Autostart jetzt: $zeile"; done
melde "Sicherung und Bericht: $alt"
echo "Jetzt neu starten: sudo reboot"
