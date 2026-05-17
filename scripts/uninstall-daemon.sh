#!/usr/bin/env bash
for svc in backend frontend; do
  plist=~/Library/LaunchAgents/com.nextrend.${svc}.plist
  if [ -f "$plist" ]; then
    launchctl unload "$plist" 2>/dev/null || true
    rm -f "$plist"
    echo "✓ $svc daemon 已卸载"
  fi
done
