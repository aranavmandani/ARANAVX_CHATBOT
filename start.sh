#!/bin/bash

set -e

export PORT="${PORT:-8080}"

echo "Starting ARANAVX Chatbot..."

# Start FastAPI
python -m uvicorn backend.auth_api:app \
    --host 127.0.0.1 \
    --port 8000 &

API_PID=$!

# Start Streamlit
python -m streamlit run frontend/app.py \
    --server.address 127.0.0.1 \
    --server.port 8501 \
    --server.headless true &

STREAMLIT_PID=$!

# Start Caddy reverse proxy
caddy run \
    --config /app/Caddyfile.production \
    --adapter caddyfile &

CADDY_PID=$!

# Stop all services when the container stops
cleanup() {
    kill "$API_PID" "$STREAMLIT_PID" "$CADDY_PID" \
        2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 0' SIGTERM SIGINT

# Exit if any service stops
wait -n "$API_PID" "$STREAMLIT_PID" "$CADDY_PID"

exit 1
