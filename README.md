# NexTrend P1 — AI 投研助手

See `docs/superpowers/specs/2026-05-14-nextrend-p1-research-assistant-design.md` for design.
See `docs/superpowers/plans/2026-05-14-nextrend-p1-implementation.md` for plan.

## Quick start

```bash
# 1. 配 env（至少填 DEEPSEEK_API_KEY + SERVERCHAN_SENDKEY）
cp backend/.env.example backend/.env
$EDITOR backend/.env

# 2. 首次安装依赖
make install

# 3. 启动开发模式（backend + frontend，Ctrl-C 一并停）
make dev
```

打开 http://localhost:3000 即可。

## 常用命令

| 命令 | 说明 |
|---|---|
| `make install` | 安装 backend + frontend 依赖 |
| `make dev` | 开发模式，热重载，前后端单终端 |
| `make start` | 后台启动两个服务 |
| `make stop` | 停止后台服务 |
| `make status` | 查看运行状态 |
| `make logs` | tail -f 日志 |
| `make install-daemon` | 装 launchd 自启动（Mac 启动后自动起） |
| `make build` | 构建前端 production bundle |
| `make serve` | 生产模式启动 |
| `make test` | 跑后端 pytest |
| `make clean` | 清理临时文件 |
| `make help` | 帮助 |

## 部署

- 本地长驻：`deployment/local.md`（launchd）
- 云主机：`deployment/cloud.md`（systemd）
