#!/usr/bin/env bash
cd "$(dirname "$0")/.."

stopped=0
for svc in backend frontend; do
  pidfile=".nextrend.${svc}.pid"
  if [ -f "$pidfile" ]; then
    pid=$(cat "$pidfile")
    if kill -0 "$pid" 2>/dev/null; then
      # 杀子进程（pnpm/node 经常有 worker）
      pkill -P "$pid" 2>/dev/null || true
      kill "$pid" 2>/dev/null || true
      echo "✓ Stopped $svc (PID $pid)"
      stopped=$((stopped+1))
    fi
    rm -f "$pidfile"
  fi
done

# 收尾：杀端口残留
for port in 8000 3000; do
  pid=$(lsof -ti:$port 2>/dev/null)
  if [ -n "$pid" ]; then
    kill "$pid" 2>/dev/null && echo "✓ Killed orphan on :$port (PID $pid)"
  fi
done

[ "$stopped" -eq 0 ] && echo "Nothing was running."
exit 0
