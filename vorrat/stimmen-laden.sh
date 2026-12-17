#!/usr/bin/env bash
# Einmalig mit Internet (am Mac oder direkt am Pi) ausführen: lädt die deutschen Piper-Stimmen (je rund 20-60 MB).
#   bash vorrat/stimmen-laden.sh
# Danach arbeitet die Vertonung komplett offline. Welche Stimme wer bekommt, steht in werkzeug/stimmen.json.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p stimmen
basis=https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE
for stimme in kerstin/low thorsten_emotional/medium karlsson/low ramona/low thorsten/medium eva_k/x_low; do
    name=${stimme%/*}; qualitaet=${stimme#*/}; datei=de_DE-$name-$qualitaet
    for endung in onnx onnx.json; do
        [[ -s stimmen/$datei.$endung ]] || curl -fL --retry 3 -o "stimmen/$datei.$endung" "$basis/$name/$qualitaet/$datei.$endung?download=true"
    done
    echo "ok: $datei"
done
