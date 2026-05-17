#!/usr/bin/env bash
cd "$(dirname "$0")/.."

check() {
  local svc=$1 port=$2
  local pidfile=".nextrend.${svc}.pid"
  if [ -f "$pidfile" ] && kill -0 "$(cat $pidfile)" 2>/dev/null; then
    echo "✓ $svc running (PID $(cat $pidfile), :$port)"
  else
    echo "✗ $svc not running"
  fi
}

check backend 8000
check frontend 3000

# 健康检查
if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
  echo "✓ Backend /health 响应正常"
fi
