#!/usr/bin/env bash
# tools/run_probe.sh — Jalankan probe status di VPS (punya Google Chrome),
# lalu tulis status.json. Skrip ini HANYA membaca; tidak menyentuh DB produksi.
#
# Pemakaian di VPS:
#   cd /opt/saung-hadis && bash tools/run_probe.sh
#
# Hasil: /opt/saung-hadis/status.json  (salin balik ke repo lokal, commit, push)
set -euo pipefail

cd "$(dirname "$0")/.."

export CHROME_PATH="${CHROME_PATH:-/usr/bin/google-chrome}"
export BASE_URL="${BASE_URL:-https://saunghadis.web.id}"
export OUT_FILE="${OUT_FILE:-$(pwd)/status.json}"

echo "[probe] CHROME_PATH=$CHROME_PATH"
echo "[probe] BASE_URL=$BASE_URL"
echo "[probe] OUT_FILE=$OUT_FILE"

node tools/probe_status.js

echo "[probe] selesai. Isi status.json:"
cat "$OUT_FILE"
