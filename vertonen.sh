#!/bin/bash
# Vertont alle Geschichten mit Piper (offline). Siehe werkzeug/vertonen.py.
hier=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
py="$hier/venv/bin/python"; [[ -x $py ]] || py=python3
[[ -w $hier/public/mika ]] && exec "$py" "$hier/werkzeug/vertonen.py" --ziel "$hier/public" "$@"
exec sudo "$py" "$hier/werkzeug/vertonen.py" --ziel "$hier/public" "$@"
