#!/usr/bin/env bash
# launchd wrapper for the FastAPI backend.
# launchd plist invokes this; we load .env then exec uvicorn.
set -e
cd "$(dirname "$0")/.."

if [ ! -f backend/.env ]; then
  echo "❌ backend/.env missing" >&2
  exit 1
fi

set -a
source backend/.env
set +a

cd backend
exec uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
