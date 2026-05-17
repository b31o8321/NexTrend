#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."

REPO=$(pwd)
UV_BIN=$(which uv)
PNPM_BIN=$(which pnpm)

if [ ! -f backend/.env ]; then
  echo "❌ backend/.env 不存在。先 cp backend/.env.example backend/.env"
  exit 1
fi

mkdir -p logs

# 先停掉手动启动的（如有）
./scripts/stop.sh 2>/dev/null || true

mkdir -p ~/Library/LaunchAgents

cat > ~/Library/LaunchAgents/com.nextrend.backend.plist <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple Computer//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.nextrend.backend</string>
  <key>WorkingDirectory</key><string>${REPO}/backend</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
  </dict>
  <key>ProgramArguments</key>
  <array>
    <string>${UV_BIN}</string>
    <string>run</string>
    <string>uvicorn</string>
    <string>app.main:app</string>
    <string>--host</string>
    <string>127.0.0.1</string>
    <string>--port</string>
    <string>8000</string>
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>${REPO}/logs/backend.daemon.log</string>
  <key>StandardErrorPath</key><string>${REPO}/logs/backend.daemon.err.log</string>
</dict>
</plist>
EOF

cat > ~/Library/LaunchAgents/com.nextrend.frontend.plist <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple Computer//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.nextrend.frontend</string>
  <key>WorkingDirectory</key><string>${REPO}/frontend</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
  </dict>
  <key>ProgramArguments</key>
  <array>
    <string>${PNPM_BIN}</string>
    <string>dev</string>
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>${REPO}/logs/frontend.daemon.log</string>
  <key>StandardErrorPath</key><string>${REPO}/logs/frontend.daemon.err.log</string>
</dict>
</plist>
EOF

launchctl unload ~/Library/LaunchAgents/com.nextrend.backend.plist 2>/dev/null || true
launchctl unload ~/Library/LaunchAgents/com.nextrend.frontend.plist 2>/dev/null || true
launchctl load ~/Library/LaunchAgents/com.nextrend.backend.plist
launchctl load ~/Library/LaunchAgents/com.nextrend.frontend.plist

echo "✓ launchd agents 已安装 (开机自启)"
echo "  Backend  → http://localhost:8000"
echo "  Frontend → http://localhost:3000"
echo "  日志:     logs/{backend,frontend}.daemon.log"
echo "  卸载:     make uninstall-daemon"
