.PHONY: help install dev start stop status logs serve build test clean install-daemon uninstall-daemon

help:
	@echo "NexTrend — 常用命令"
	@echo ""
	@echo "  make install            首次安装依赖"
	@echo "  make dev                前台启动（双服务 + 热重载，Ctrl-C 停）"
	@echo ""
	@echo "  ── 后台运行 ──"
	@echo "  make start              后台启动（写 pid 文件）"
	@echo "  make stop               停止后台服务"
	@echo "  make status             查看状态"
	@echo "  make logs               tail -f 日志"
	@echo ""
	@echo "  ── 开机自启（launchd）──"
	@echo "  make install-daemon     装 launchd plist（Mac 启动后自动起）"
	@echo "  make uninstall-daemon   卸载 launchd plist"
	@echo ""
	@echo "  make build              构建前端"
	@echo "  make serve              生产模式"
	@echo "  make test               跑后端测试"
	@echo "  make clean              清理"
	@echo ""
	@echo "首次使用：cp backend/.env.example backend/.env, 填好 LLM key, 然后 make dev"

install:
	@cd backend && uv sync --extra dev
	@cd frontend && pnpm install

dev:
	@./scripts/dev.sh

start:
	@./scripts/start.sh

stop:
	@./scripts/stop.sh

status:
	@./scripts/status.sh

logs:
	@tail -f logs/backend.log logs/frontend.log 2>/dev/null || tail -f logs/backend.daemon.log logs/frontend.daemon.log

install-daemon:
	@./scripts/install-daemon.sh

uninstall-daemon:
	@./scripts/uninstall-daemon.sh

serve:
	@./scripts/serve.sh

build:
	@cd frontend && pnpm build

test:
	@cd backend && uv run pytest -v

clean:
	@rm -f .nextrend.*.pid
	@rm -rf frontend/.next
	@find backend -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@echo "✓ cleaned"
