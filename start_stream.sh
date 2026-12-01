#!/usr/bin/env bash
# Start the Open-LLM-VTuber server, Twitch bridge and caffeinate together.
# Ctrl+C stops everything cleanly.

set -u

cd "$(dirname "$0")" || exit 1

export PATH="$HOME/.local/bin:$PATH"
export AI_ONLY_STREAM=1
export PYTHONUNBUFFERED=1

# Load TTS/provider settings (.env) for server and bridge.
if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

mkdir -p logs

if ! command -v uv >/dev/null 2>&1; then
  echo "Fehler: 'uv' wurde nicht gefunden."
  exit 1
fi

if lsof -nP -iTCP:12393 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Fehler: Port 12393 ist bereits belegt."
  exit 1
fi

CAFFEINATE_PID=""
SERVER_PID=""
BRIDGE_PID=""
KOKORO_PID=""
CLEANED=0

stop_process() {
  local pid="$1"
  [ -z "$pid" ] && return
  if kill -0 "$pid" 2>/dev/null; then
    pkill -TERM -P "$pid" 2>/dev/null || true
    kill -TERM "$pid" 2>/dev/null || true
    local i=0
    while [ "$i" -lt 20 ] && kill -0 "$pid" 2>/dev/null; do
      sleep 0.25
      i=$((i + 1))
    done
    kill -KILL "$pid" 2>/dev/null || true
  fi
}

cleanup() {
  if [ "$CLEANED" -eq 1 ]; then
    return
  fi
  CLEANED=1
  trap - INT TERM EXIT
  echo ""
  echo "Beende Stream-Setup ..."
  stop_process "$BRIDGE_PID"
  stop_process "$SERVER_PID"
  stop_process "$KOKORO_PID"
  stop_process "$CAFFEINATE_PID"
  echo "Alles gestoppt."
  exit 0
}

trap cleanup INT TERM EXIT

echo "Starte caffeinate (verhindert Ruhezustand) ..."
caffeinate -d >/dev/null 2>&1 &
CAFFEINATE_PID=$!

echo "Starte Kokoro TTS Service (100% offline) ..."
.venv-kokoro/bin/python tools/kokoro_service.py >> logs/kokoro.log 2>&1 &
KOKORO_PID=$!

for i in $(seq 1 60); do
  if curl -sf http://127.0.0.1:12394/health >/dev/null 2>&1; then
    break
  fi
  if ! kill -0 "$KOKORO_PID" 2>/dev/null; then
    echo "Fehler: Kokoro TTS Service konnte nicht starten. Siehe logs/kokoro.log."
    exit 1
  fi
  sleep 1
done

echo "Starte Open-LLM-VTuber Server ..."
uv run run_server.py >> logs/server.log 2>&1 &
SERVER_PID=$!

# wait for server
for i in $(seq 1 30); do
  if curl -s -o /dev/null http://127.0.0.1:12393/ 2>/dev/null; then
    break
  fi
  sleep 1
done

if ! kill -0 "$SERVER_PID" 2>/dev/null; then
  echo "Fehler: Der Server konnte nicht gestartet werden. Siehe logs/server.log."
  exit 1
fi

echo "Starte Twitch-Bridge ..."
uv run twitch_bridge.py >> logs/bridge.log 2>&1 &
BRIDGE_PID=$!

while kill -0 "$SERVER_PID" 2>/dev/null && kill -0 "$BRIDGE_PID" 2>/dev/null; do
  sleep 2
done

echo "Ein Prozess wurde beendet; fahre das Setup herunter."
