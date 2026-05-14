# Cloud Deployment (2C2G VPS)

Tested on Ubuntu 22.04, Aliyun ¥60/month tier.

```bash
sudo apt update && sudo apt install -y python3.11 python3.11-venv git nodejs npm
sudo npm i -g pnpm

# Clone
git clone <your-repo> /opt/nextrend
cd /opt/nextrend

# Backend
cd backend
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env  # edit

# systemd unit
sudo tee /etc/systemd/system/nextrend-backend.service <<'EOF'
[Unit]
Description=NexTrend backend
After=network.target

[Service]
WorkingDirectory=/opt/nextrend/backend
ExecStart=/opt/nextrend/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload && sudo systemctl enable --now nextrend-backend

# Frontend
cd ../frontend
pnpm install && pnpm build
# Serve via nginx or `pnpm start` under systemd similarly.
```

Set firewall to expose only ports 80/443 + a basic-auth-protected reverse proxy.
