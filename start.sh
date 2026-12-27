#!/usr/bin/env bash

set -e

PORT="${PORT:-8001}"

export TWIGGY_MCP_URL="http://127.0.0.1:${PORT}/mcp"

exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "$PORT" \
    --workers 1
