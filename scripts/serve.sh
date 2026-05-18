#!/usr/bin/env bash
# NexTrend production launcher — builds frontend, serves both from a single uvicorn process.
# Used for: real deployment / launchd / systemd / cloud VPS.

set -e
cd "$(dirname "$0")/.."

if [ ! -f backend/.env ]; then
  echo "❌ backend/.env not found. Run: cp backend/.env.example backend/.env"
  exit 1
fi

set -a
source backend/.env
set +a

echo "📦 Building frontend..."
(cd frontend && pnpm install --frozen-lockfile && pnpm build)

echo "📦 Syncing backend deps..."
(cd backend && uv sync)

echo ""
echo "🚀 Starting NexTrend service..."
echo "   Frontend dev server: cd frontend && pnpm start  (separate terminal)"
echo "   Backend API:         http://localhost:8000"
echo ""

cd backend
exec uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
