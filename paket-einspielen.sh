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
ausgabe=$(sudo python3 "$bauer" "$@" --ziel "$ziel/public") || { echo "$ausgabe"; exit 1; }
echo "$ausgabe" | grep -v '^VERTONEN:' || true
# Sprache nur für neu eingespielte Geschichten ohne eigene Aufnahmen (Piper, offline). Alles andere bleibt, wie es ist.
neue=$(echo "$ausgabe" | sed -n 's/^VERTONEN: *//p')
if [[ ${1:-} != --entfernen && -n ${neue// /} && -x $ziel/vertonen.sh ]]; then
    if ls "$ziel"/stimmen/*.onnx >/dev/null 2>&1; then
        for id in $neue; do "$ziel/vertonen.sh" "$id" || echo "Hinweis: Vertonung von $id unvollständig, später: bash $ziel/vertonen.sh $id" >&2; done
    else echo "Hinweis: Keine Piper-Stimmen installiert, die Geschichte läuft ohne Ton (siehe PAKET-FORMAT.md)." >&2; fi
elif [[ ${1:-} != --entfernen ]]; then
    echo "Ton: kommt mit dem Paket, es wird nichts vertont."
fi
echo "Fertig. Die Geschichte erscheint beim nächsten Öffnen der Auswahl, ein Neustart ist nicht nötig. Tasten und Einstellungen bleiben unverändert."
