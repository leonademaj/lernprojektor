#!/usr/bin/env bash
# Kompletter Durchlauf auf dem nachgebildeten Pi. Braucht Node, Playwright und Chromium.
set -e
cd "$(dirname "$0")"
python3 -B pi_attrappe.py &
attrappe=$!
trap 'kill $attrappe' EXIT
node durchlauf.js "$@"
