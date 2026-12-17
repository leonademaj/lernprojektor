#!/bin/bash
# Einmalig am Pi (mit Internet): installiert Piper (falls nötig), lädt die deutschen Stimmen und vertont alle Geschichten.
# Aufruf: bash stimmen-installieren.sh
set -uo pipefail
ziel=/opt/lernprojektor
[[ -d $ziel/public ]] || { echo "Lernprojektor ist nicht installiert ($ziel fehlt)." >&2; exit 1; }
py=$ziel/venv/bin/python
if [[ ! -x $py ]]; then
    sudo apt-get install -y python3-venv >/dev/null && sudo python3 -m venv --system-site-packages "$ziel/venv" || { echo "venv fehlgeschlagen" >&2; exit 1; }
fi
if ! "$py" -c "import piper_tts" 2>/dev/null; then
    echo "Installiere Piper ..."
    sudo "$ziel/venv/bin/pip" install piper-tts || { echo "Piper-Installation fehlgeschlagen (Internet?)" >&2; exit 1; }
fi
sudo install -d -m 755 "$ziel/stimmen"
basis=https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE
fehler=0
for stimme in kerstin/low thorsten_emotional/medium karlsson/low ramona/low thorsten/medium eva_k/x_low; do
    name=${stimme%/*}; q=${stimme#*/}; datei=de_DE-$name-$q
    for endung in onnx onnx.json; do
        [[ -s $ziel/stimmen/$datei.$endung ]] && continue
        tmp=$(mktemp)
        if curl -fL --retry 3 -o "$tmp" "$basis/$name/$q/$datei.$endung?download=true"; then
            sudo install -m 644 "$tmp" "$ziel/stimmen/$datei.$endung"
        else
            echo "FEHLER beim Laden: $datei.$endung" >&2; fehler=1
        fi
        rm -f "$tmp"
    done
    echo "Stimme: $datei"
done
[[ $fehler -eq 0 ]] || { echo "Nicht alle Stimmen geladen. Internet prüfen und das Skript noch einmal starten." >&2; exit 1; }
echo "Vertone alle Geschichten (einige Minuten) ..."
"$ziel/vertonen.sh" && echo "Fertig. Stimmen sind installiert, die Geschichten sprechen jetzt."
