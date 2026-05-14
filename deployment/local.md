# Local 24x7 Deployment

## Mac (launchd)

Create `~/Library/LaunchAgents/com.nextrend.backend.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple Computer//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.nextrend.backend</string>
  <key>WorkingDirectory</key><string>/Users/YOURNAME/development/NexTrend/backend</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/YOURNAME/.local/bin/uv</string>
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
  <key>StandardOutPath</key><string>/tmp/nextrend.out.log</string>
  <key>StandardErrorPath</key><string>/tmp/nextrend.err.log</string>
</dict></plist>
```

Then: `launchctl load ~/Library/LaunchAgents/com.nextrend.backend.plist`

Frontend: build static and serve via `pnpm build && pnpm start`, or run with the same launchd pattern.

## Verifying

- `curl http://127.0.0.1:8000/health` returns `{"status":"ok"}`
- `tail -f /tmp/nextrend.out.log` shows APScheduler logs every 30 min
- 8:00 Asia/Shanghai → digest fires, check 微信
