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
echo "Fertig. Die Geschichte erscheint beim nächsten Öffnen der Auswahl, ein Neustart ist nicht nötig."
