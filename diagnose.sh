#!/bin/bash
# Sammelt den Zustand des Pi in diagnose.txt, zum Weitergeben bei Problemen.
# Ändert nichts. Enthält Gerätenamen und Kartenkennungen, aber keine Passwörter.
ziel=/opt/lernprojektor
abschnitt() { printf '\n=== %s ===\n' "$1"; }
{
    abschnitt "Gerät"
    tr -d '\0' < /proc/device-tree/model 2>/dev/null; echo
    grep PRETTY_NAME /etc/os-release; uname -m
    abschnitt "Stand und Dienst"
    cat "$ziel/public/version.txt" 2>/dev/null || echo "nicht installiert"
    systemctl is-enabled lernprojektor.service; systemctl is-active lernprojektor.service
    abschnitt "Status"
    curl -fsS --max-time 3 http://127.0.0.1:8765/api/status; echo
    abschnitt "Letzte Meldungen"
    journalctl -u lernprojektor.service -n 40 --no-pager 2>&1
    abschnitt "USB"
    lsusb 2>&1
    abschnitt "I2C (PN532 erscheint als 24)"
    ls /dev/i2c-* 2>&1; id -nG
    for bus in /dev/i2c-*; do echo "--- $bus ($(cat /sys/class/i2c-dev/${bus#/dev/}/name 2>/dev/null))"; i2cdetect -y "${bus##*-}" 2>&1 | head -12; done
    grep -n "i2c" /boot/firmware/config.txt 2>/dev/null
    abschnitt "Kartenleser (USB, PC/SC)"
    systemctl is-active pcscd.socket
    /usr/bin/python3 -c 'from smartcard.System import readers; print(readers())' 2>&1
    abschnitt "Ton und Mikrofon"
    wpctl status 2>&1 | sed -n '/^Audio/,/^Video/p'
    arecord -l 2>&1
    abschnitt "Speicher"
    df -h / | tail -1; free -h | sed -n 2p
} 2>&1 | tee diagnose.txt
echo
echo "Gespeichert in $(pwd)/diagnose.txt"
