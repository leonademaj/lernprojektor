#!/bin/bash
set -euo pipefail

browser=$(command -v chromium || command -v chromium-browser)
until curl -fsS http://127.0.0.1:8765/api/status >/dev/null 2>&1; do
    sleep 1
done

# Der Monitor enthält den Ton des Kiosk-Browsers. Die lokale Ausgabe bleibt
# über die Weiterleitung an das Standard-Ausgabegerät hörbar.
if [[ -f /opt/lernprojektor/mac-audio ]]; then
    for ((attempt=0; attempt<12; attempt++)); do
        if pactl info >/dev/null 2>&1; then
            if pactl list short sinks | cut -f2 | grep -Fxq lernprojektor; then
                export PULSE_SINK=lernprojektor
            elif sink=$(pactl get-default-sink) && [[ -n $sink ]] &&
                module=$(pactl load-module module-null-sink sink_name=lernprojektor sink_properties=device.description=Lernprojektor); then
                if pactl set-default-sink "$sink" &&
                    pactl load-module module-loopback source=lernprojektor.monitor sink="$sink" latency_msec=60 >/dev/null; then
                    export PULSE_SINK=lernprojektor
                else
                    pactl unload-module "$module" || true
                fi
            fi
            break
        fi
        sleep .5
    done
fi

exec "$browser" --kiosk --password-store=basic --no-first-run --noerrdialogs \
    --disable-background-networking --disable-component-update \
    --autoplay-policy=no-user-gesture-required \
    --user-data-dir="$HOME/.local/share/lernprojektor/chromium" \
    http://127.0.0.1:8765/
