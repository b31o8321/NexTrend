#!/usr/bin/env bash
# NexTrend dev launcher — runs backend (FastAPI) + frontend (Next.js) in one terminal.
# Ctrl-C stops both.

set -e
cd "$(dirname "$0")/.."

# ---------- pre-flight ----------
if [ ! -f backend/.env ]; then
  echo "❌ backend/.env not found."
  echo "   Run: cp backend/.env.example backend/.env"
  echo "   Then fill in at least one LLM API key (e.g. DEEPSEEK_API_KEY)."
  exit 1
fi

# 加载 .env 到子进程环境（否则 LLM/push key 拿不到，scheduler 会全部报 No API key）
set -a
source backend/.env
set +a

if [ ! -d backend/.venv ]; then
  echo "📦 First run — installing backend deps (uv sync)..."
  (cd backend && uv sync --extra dev)
fi

if [ ! -d frontend/node_modules ]; then
  echo "📦 First run — installing frontend deps (pnpm install)..."
  (cd frontend && pnpm install)
fi

# ---------- launch ----------
echo ""
echo "🚀 NexTrend dev stack starting..."
echo "   Backend  → http://localhost:8000"
echo "   Frontend → http://localhost:3000"
echo "   Health   → http://localhost:8000/health"
echo ""
echo "   Press Ctrl-C to stop both services."
echo "----"

# Kill all child processes on exit
cleanup() {
  echo ""
  echo "🛑 Stopping..."
  kill 0 2>/dev/null || true
  exit 0
}
trap cleanup INT TERM

# Backend in background, output prefixed
(cd backend && uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 2>&1 \
  | sed -u 's/^/[backend ] /') &

# Frontend in background, output prefixed
(cd frontend && pnpm dev 2>&1 | sed -u 's/^/[frontend] /') &

# Wait for either to exit
wait
