.PHONY: help install dev serve build test clean

help:
	@echo "NexTrend — common commands"
	@echo ""
	@echo "  make install   首次安装依赖（backend uv sync + frontend pnpm install）"
	@echo "  make dev       开发模式启动（backend hot reload + frontend dev server）"
	@echo "  make serve     生产模式启动（构建前端 + uvicorn）"
	@echo "  make build     仅构建前端 production bundle"
	@echo "  make test      跑后端测试（pytest）"
	@echo "  make clean     清理临时文件 / 进程 pid"
	@echo ""
	@echo "首次使用：cp backend/.env.example backend/.env, 填好 LLM key, 然后 make dev"

install:
	@cd backend && uv sync --extra dev
	@cd frontend && pnpm install

dev:
	@./scripts/dev.sh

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
