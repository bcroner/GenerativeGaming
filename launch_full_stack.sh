#!/usr/bin/env bash
set -e

CINEMA_DIR="$HOME/Documents/GitHub/GenerativeCinema"
GAMING_DIR="$HOME/Documents/GitHub/GenerativeGaming"
ENGINE_DIR="$HOME/Documents/GitHub/BriansGameEngine"

echo "[1/4] Freeing ports 8080 and 8081..."
lsof -ti :8080 | xargs kill -9 2>/dev/null || true
lsof -ti :8081 | xargs kill -9 2>/dev/null || true

cleanup() {
    echo ""
    echo "[Shutdown] Stopping GenerativeCinema (:8080) and GenerativeGaming (:8081)..."
    kill $CINEMA_PID $GAMING_PID 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "[2/4] Starting GenerativeCinema server on :8080..."
cd "$CINEMA_DIR"
if [ -f "server/cinema_server.py" ]; then
    python3 server/cinema_server.py --serve 8080 &
elif [ -f "cinema_server.py" ]; then
    python3 cinema_server.py --serve 8080 &
else
    echo "Warning: cinema_server.py not found in $CINEMA_DIR"
fi
CINEMA_PID=$!
sleep 1

echo "[3/4] Starting GenerativeGaming narrative bridge on :8081..."
cd "$GAMING_DIR"
source .venv/bin/activate
python3 gameplay_bridge_server.py &
GAMING_PID=$!
sleep 1

echo "[4/4] Launching BriansGameEditor..."
cd "$ENGINE_DIR"
./build/BriansGameEditor
