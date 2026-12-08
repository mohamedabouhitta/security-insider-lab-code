#!/usr/bin/env bash
# Live test of the trained models on this Mac's loopback interface (127.0.0.1 only).
# Usage: ./live_demo.sh [PORT]   (default 8080; ports below 1024 need root to bind)
# sudo is needed for tcpdump, and to bind a port below 1024; the server drops root right after binding,
# the traffic and the detector run as the normal user.
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
PORT="${1:-8080}"
FILTER="tcp port $PORT"
OUT="results/live_$PORT"
mkdir -p results

echo "tcpdump needs root to capture on lo0, so sudo asks for your password once."
sudo -v

if [ "$PORT" -lt 1024 ]; then
  sudo "$PY" traffic.py serve --port "$PORT" &
else
  "$PY" traffic.py serve --port "$PORT" &
fi
SERVER=$!
trap 'sudo kill $SERVER 2>/dev/null || kill $SERVER 2>/dev/null || true' EXIT
sleep 1

sudo tcpdump -i lo0 -n -s 128 -U -w - "$FILTER" 2>"${OUT}_tcpdump.log" \
  | "$PY" task4_realtime.py live --pcap - --summary --out "${OUT}_flows.csv" &
DETECTOR=$!
sleep 2

"$PY" traffic.py run --port "$PORT" --out "${OUT}_phases.json"

sudo pkill -INT -f "tcpdump -i lo0 -n -s 128 -U -w - $FILTER" || true
wait $DETECTOR || true
"$PY" task4_realtime.py live-report "${OUT}_flows.csv" "${OUT}_phases.json" \
  --server-port "$PORT" --out "results/task4_live_$PORT.json"
echo
cat "${OUT}_tcpdump.log"
