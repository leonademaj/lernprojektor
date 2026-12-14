#!/bin/bash
# Spielt ein Inhaltspaket (Zip mit paket.json und Bildern) auf dem Pi ein. Funktioniert ohne Internet.
# Aufruf: bash paket-einspielen.sh paket.zip            einspielen
#         bash paket-einspielen.sh paket.zip --pruefen  nur prüfen
#         bash paket-einspielen.sh --liste              alle Geschichten zeigen
#         bash paket-einspielen.sh --entfernen <id>     importierte Geschichte löschen
set -euo pipefail
hier=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
ziel=${ZIEL:-/opt/lernprojektor}
bauer="$hier/werkzeug/inhalt_bauen.py"
[[ -f $bauer ]] || bauer="$ziel/werkzeug/inhalt_bauen.py"
[[ $# -gt 0 ]] || { sed -n 2,6p "${BASH_SOURCE[0]}" | sed 's/^# \?//'; exit 1; }
if [[ ${1:-} == --liste || ${2:-} == --pruefen ]]; then
    exec python3 "$bauer" "$@" --ziel "$ziel/public"
fi
python3 "$bauer" "$@" --pruefen --ziel "$ziel/public" >/dev/null 2>&1 || [[ ${1:-} == --entfernen ]] || { python3 "$bauer" "$@" --pruefen --ziel "$ziel/public"; exit 1; }
sudo python3 "$bauer" "$@" --ziel "$ziel/public"
# Sprache für neue oder geänderte Sätze erzeugen (Piper, offline). Ohne Stimmen bleibt die Geschichte lesbar, aber stumm.
if [[ ${1:-} != --entfernen && -x $ziel/vertonen.sh ]]; then
    if ls "$ziel"/stimmen/*.onnx >/dev/null 2>&1; then "$ziel/vertonen.sh" || echo "Hinweis: Vertonung unvollständig, später: bash $ziel/vertonen.sh" >&2
    else echo "Hinweis: Keine Piper-Stimmen installiert, die Geschichte läuft ohne Ton (siehe PAKET-FORMAT.md)." >&2; fi
fi
echo "Fertig. Die Geschichte erscheint beim nächsten Öffnen der Auswahl, ein Neustart ist nicht nötig. Tasten und Einstellungen bleiben unverändert."
