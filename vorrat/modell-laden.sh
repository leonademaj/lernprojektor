#!/usr/bin/env bash
# Einmalig mit Internet (zum Beispiel am Mac) ausführen, damit die Einrichtung des Pi ohne Internet gelingt:
#   bash vorrat/modell-laden.sh
# Lädt das deutsche Spracherkennungsmodell (rund 45 MB) in diesen Ordner. install.sh nimmt es von hier.
set -euo pipefail
cd "$(dirname "$0")"
curl -fL -o vosk-model-small-de-0.15.zip https://alphacephei.com/vosk/models/vosk-model-small-de-0.15.zip
echo "Fertig: $(ls -la vosk-model-small-de-0.15.zip)"
