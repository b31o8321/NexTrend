#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."

if [ ! -f backend/.env ]; then
  echo "❌ backend/.env 不存在。运行: cp backend/.env.example backend/.env"
  exit 1
fi

# 加载 .env 到子进程环境（否则 LLM/push key 拿不到，scheduler 全部 No API key 报错）
set -a
source backend/.env
set +a

mkdir -p logs

# 已经在跑?
if [ -f .nextrend.backend.pid ] && kill -0 "$(cat .nextrend.backend.pid)" 2>/dev/null; then
  echo "⚠️  Backend 已在运行 (PID $(cat .nextrend.backend.pid))。先 make stop。"
  exit 1
fi

# Backend
cd backend
nohup uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 > ../logs/backend.log 2>&1 &
echo $! > ../.nextrend.backend.pid
cd ..

# Frontend
cd frontend
nohup pnpm dev > ../logs/frontend.log 2>&1 &
echo $! > ../.nextrend.frontend.pid
cd ..

sleep 3
echo "✓ Backend  PID $(cat .nextrend.backend.pid) → http://localhost:8000"
echo "✓ Frontend PID $(cat .nextrend.frontend.pid) → http://localhost:3000"
echo ""
echo "stop:    make stop"
echo "status:  make status"
echo "logs:    make logs"
