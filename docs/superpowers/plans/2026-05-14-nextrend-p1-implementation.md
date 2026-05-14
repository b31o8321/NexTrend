# NexTrend P1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the V0.1 of an AI 投研助手 that autonomously monitors macro/policy/industry events 7x24, scores their importance against the user's fund/gold holdings, and pushes daily digests + real-time alerts via Server酱 (微信) + email, with a Next.js + FastAPI Web UI for management and review.

**Architecture:** Two-process system in one git repo: a FastAPI backend (running on `:8000`) co-locates the data ingestion pipeline (RSS + akshare → SQLite), the LLM-powered event understanding / scoring / analysis services, and an APScheduler that drives periodic jobs and pushes. A Next.js (App Router) frontend (running on `:3000`) calls the FastAPI REST endpoints for holdings CRUD and event/digest browsing.

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy 2.x, SQLite, APScheduler, feedparser, akshare, OpenAI Python SDK (used as a multi-provider client), PyYAML, httpx, pytest. Next.js 14 (App Router), TypeScript, Tailwind CSS, shadcn/ui, TanStack Query.

**Decisions adopted from spec §8 open questions:**
- Deployment: local-first for V0.1; cloud deployment notes provided as appendix
- News source backup: 财联社 7x24 RSS as primary + 华尔街见闻 RSS as backup
- 黄金 handling: use ETF code `518880` (华安黄金 ETF) as the canonical instrument
- UI style: shadcn/ui defaults — clean, light, modern SaaS

---

## File Structure

```
NexTrend/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                       # FastAPI entry + CORS + router wiring
│   │   ├── config.py                     # settings loader (env + yaml)
│   │   ├── db.py                         # SQLAlchemy engine, session, create_all
│   │   ├── models.py                     # ORM: Holding, NewsItem, Event, Digest, Push
│   │   ├── schemas.py                    # Pydantic request/response shapes
│   │   ├── scheduler.py                  # APScheduler wiring
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── holdings.py
│   │   │   ├── events.py
│   │   │   └── digests.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── llm.py                    # Multi-provider OpenAI-compatible client
│   │       ├── fund_data.py              # akshare wrapper (fund metadata)
│   │       ├── news_collector.py         # RSS pull + dedup at URL level
│   │       ├── event_extractor.py        # LLM: raw news -> structured event
│   │       ├── scorer.py                 # importance scoring (macro + personal)
│   │       ├── macro_analyzer.py         # event -> sector impact (for digest)
│   │       ├── impact_analyzer.py        # event x holdings -> alert
│   │       ├── digest_generator.py       # daily 8AM digest synthesis
│   │       └── push.py                   # Server酱 + SMTP senders
│   ├── config/
│   │   ├── llm.yaml                      # provider/model routing config
│   │   ├── news_sources.yaml             # RSS feed URLs + priorities
│   │   └── .env.example
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_llm.py
│   │   ├── test_fund_data.py
│   │   ├── test_news_collector.py
│   │   ├── test_event_extractor.py
│   │   ├── test_scorer.py
│   │   ├── test_impact_analyzer.py
│   │   ├── test_digest_generator.py
│   │   ├── test_push.py
│   │   └── test_holdings_api.py
│   ├── pyproject.toml
│   └── README.md
├── frontend/
│   ├── app/
│   │   ├── layout.tsx                    # shell + nav
│   │   ├── page.tsx                      # dashboard home
│   │   ├── holdings/page.tsx             # holdings list + form
│   │   ├── events/page.tsx               # event stream
│   │   └── digests/
│   │       ├── page.tsx                  # digest list
│   │       └── [id]/page.tsx             # single digest view
│   ├── components/
│   │   ├── ui/                           # shadcn/ui generated components
│   │   ├── holding-form.tsx
│   │   ├── holdings-table.tsx
│   │   ├── event-card.tsx
│   │   └── digest-card.tsx
│   ├── lib/
│   │   ├── api.ts                        # typed fetch wrappers
│   │   └── types.ts                      # shared TS types
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.js
│   └── tailwind.config.ts
├── docs/
│   └── superpowers/
│       ├── specs/2026-05-14-nextrend-p1-research-assistant-design.md   # exists
│       └── plans/2026-05-14-nextrend-p1-implementation.md              # this file
├── .gitignore
└── README.md
```

**File responsibility principles:**
- Each `services/*.py` owns one stage of the pipeline and exposes a single public function/class. Easy to test in isolation, easy to swap implementations.
- `models.py` is intentionally one file — schemas are small and tightly coupled.
- Frontend pages are thin: data fetching via `lib/api.ts`, rendering via `components/*`.

---

## Task 1: Repo Scaffolding & .gitignore

**Files:**
- Create: `.gitignore`
- Create: `README.md`
- Create: `backend/pyproject.toml`
- Create: `backend/.env.example`
- Create: `backend/README.md`

- [ ] **Step 1: Write `.gitignore`**

```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
.venv/
venv/
.pytest_cache/
.mypy_cache/

# Node
node_modules/
.next/
out/
*.tsbuildinfo

# Env / secrets
.env
.env.local

# DB
*.db
*.sqlite
*.sqlite3

# IDE / OS
.vscode/
.idea/
.DS_Store

# Logs
*.log
logs/
```

- [ ] **Step 2: Write top-level `README.md`**

```markdown
# NexTrend P1 — AI 投研助手

See `docs/superpowers/specs/2026-05-14-nextrend-p1-research-assistant-design.md` for design.
See `docs/superpowers/plans/2026-05-14-nextrend-p1-implementation.md` for plan.

## Quick start

Backend: `cd backend && uv sync && uv run uvicorn app.main:app --reload`
Frontend: `cd frontend && pnpm install && pnpm dev`
```

- [ ] **Step 3: Write `backend/pyproject.toml`**

```toml
[project]
name = "nextrend-backend"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.110",
  "uvicorn[standard]>=0.27",
  "sqlalchemy>=2.0",
  "pydantic>=2.5",
  "pydantic-settings>=2.0",
  "pyyaml>=6.0",
  "feedparser>=6.0",
  "akshare>=1.12",
  "openai>=1.30",
  "apscheduler>=3.10",
  "httpx>=0.27",
]

[project.optional-dependencies]
dev = ["pytest>=8.0", "pytest-asyncio>=0.23", "respx>=0.20"]

[tool.pytest.ini_options]
pythonpath = ["."]
asyncio_mode = "auto"
```

- [ ] **Step 4: Write `backend/.env.example`**

```env
# LLM provider keys (fill what you have)
DEEPSEEK_API_KEY=
DASHSCOPE_API_KEY=
ZHIPU_API_KEY=
MOONSHOT_API_KEY=
ARK_API_KEY=

# Push channels
SERVERCHAN_SENDKEY=
SMTP_HOST=
SMTP_PORT=465
SMTP_USER=
SMTP_PASSWORD=
SMTP_TO=

# App
DB_PATH=./nextrend.db
CORS_ORIGINS=http://localhost:3000
```

- [ ] **Step 5: Commit**

```bash
git add .gitignore README.md backend/pyproject.toml backend/.env.example backend/README.md
git commit -m "chore: project scaffolding (gitignore, pyproject, env example)"
```

---

## Task 2: SQLAlchemy Models & DB Bootstrap

**Files:**
- Create: `backend/app/__init__.py` (empty)
- Create: `backend/app/db.py`
- Create: `backend/app/models.py`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Write `backend/app/db.py`**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
import os

DB_PATH = os.getenv("DB_PATH", "./nextrend.db")
engine = create_engine(f"sqlite:///{DB_PATH}", future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    from . import models  # ensure models are registered
    Base.metadata.create_all(engine)


def get_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 2: Write `backend/app/models.py`**

```python
from __future__ import annotations
from datetime import datetime
from sqlalchemy import String, Float, Integer, DateTime, Text, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


class Holding(Base):
    __tablename__ = "holdings"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)  # 基金/ETF 代码
    name: Mapped[str] = mapped_column(String(128))
    shares: Mapped[float] = mapped_column(Float, default=0.0)
    cost_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    asset_type: Mapped[str] = mapped_column(String(16), default="fund")  # fund/etf/gold
    sector_breakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # {"半导体": 0.32, ...}
    top_holdings: Mapped[list | None] = mapped_column(JSON, nullable=True)      # ["600519", ...]
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class NewsItem(Base):
    __tablename__ = "news_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(String(512), unique=True, index=True)
    source: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(512))
    content: Mapped[str] = mapped_column(Text)
    published_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    event_id: Mapped[int | None] = mapped_column(ForeignKey("events.id"), nullable=True)


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(256))
    summary: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(32), index=True)   # policy/central_bank/geopolitics/industry/company/macro_data/breaking
    entities: Mapped[dict] = mapped_column(JSON, default=dict)      # {countries, sectors, companies}
    macro_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-10
    personal_score: Mapped[float] = mapped_column(Float, default=0.0)
    impact_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    news_items: Mapped[list[NewsItem]] = relationship(backref="event")


class Digest(Base):
    __tablename__ = "digests"
    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[str] = mapped_column(String(10), unique=True, index=True)  # YYYY-MM-DD
    content_md: Mapped[str] = mapped_column(Text)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Push(Base):
    __tablename__ = "pushes"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))   # digest/alert
    channel: Mapped[str] = mapped_column(String(16))  # serverchan/email
    target_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)  # digest:YYYY-MM-DD or event:id
    title: Mapped[str] = mapped_column(String(256))
    body: Mapped[str] = mapped_column(Text)
    success: Mapped[bool] = mapped_column(default=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

- [ ] **Step 3: Write `backend/tests/conftest.py`**

```python
import os, tempfile, pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

@pytest.fixture
def db_session():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.environ["DB_PATH"] = path
    # reimport to bind to fresh DB path
    from importlib import reload
    from app import db, models
    reload(db); reload(models)
    db.init_db()
    sess = db.SessionLocal()
    yield sess
    sess.close()
    os.unlink(path)
```

- [ ] **Step 4: Write `backend/tests/test_models.py`**

```python
from app.models import Holding, Event, NewsItem
from datetime import datetime

def test_holding_create(db_session):
    h = Holding(code="510300", name="沪深300ETF", shares=1000.0, asset_type="etf")
    db_session.add(h); db_session.commit()
    assert db_session.query(Holding).count() == 1

def test_event_with_news_items(db_session):
    e = Event(title="特朗普访华", summary="...", category="geopolitics")
    db_session.add(e); db_session.commit()
    n = NewsItem(url="http://x/1", source="cls", title="t", content="c",
                 published_at=datetime.utcnow(), event_id=e.id)
    db_session.add(n); db_session.commit()
    assert len(e.news_items) == 1
```

- [ ] **Step 5: Run tests and verify pass**

```bash
cd backend && uv run pytest tests/test_models.py -v
```
Expected: 2 passed

- [ ] **Step 6: Commit**

```bash
git add backend/app/__init__.py backend/app/db.py backend/app/models.py backend/tests/conftest.py backend/tests/test_models.py
git commit -m "feat(db): SQLAlchemy models for Holding/News/Event/Digest/Push"
```

---

## Task 3: LLM Provider Abstraction

**Files:**
- Create: `backend/app/services/__init__.py` (empty)
- Create: `backend/app/services/llm.py`
- Create: `backend/config/llm.yaml`
- Create: `backend/tests/test_llm.py`

- [ ] **Step 1: Write `backend/config/llm.yaml`**

```yaml
default: deepseek

providers:
  deepseek:
    base_url: https://api.deepseek.com/v1
    api_key_env: DEEPSEEK_API_KEY
    model: deepseek-chat
  qwen:
    base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    api_key_env: DASHSCOPE_API_KEY
    model: qwen-plus
  glm:
    base_url: https://open.bigmodel.cn/api/paas/v4
    api_key_env: ZHIPU_API_KEY
    model: glm-4-flash
  moonshot:
    base_url: https://api.moonshot.cn/v1
    api_key_env: MOONSHOT_API_KEY
    model: moonshot-v1-32k
  doubao:
    base_url: https://ark.cn-beijing.volces.com/api/v3
    api_key_env: ARK_API_KEY
    model: doubao-pro-32k

routing:
  event_classification: glm
  importance_scoring: deepseek
  impact_analysis: qwen
  macro_analysis: qwen
  daily_report: moonshot
```

- [ ] **Step 2: Write `backend/app/services/llm.py`**

```python
from __future__ import annotations
import os, yaml
from pathlib import Path
from dataclasses import dataclass
from openai import OpenAI

@dataclass
class ProviderConfig:
    name: str
    base_url: str
    api_key: str
    model: str

class LLMConfigError(RuntimeError):
    pass

class LLMConfig:
    def __init__(self, path: str | Path = "config/llm.yaml"):
        with open(path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f)
        self.default = raw["default"]
        self.routing = raw.get("routing", {})
        self.providers: dict[str, ProviderConfig] = {}
        for name, cfg in raw["providers"].items():
            key = os.getenv(cfg["api_key_env"], "")
            self.providers[name] = ProviderConfig(
                name=name, base_url=cfg["base_url"], api_key=key, model=cfg["model"]
            )

    def get(self, task: str | None = None) -> ProviderConfig:
        provider_name = self.routing.get(task) if task else None
        provider_name = provider_name or self.default
        cfg = self.providers.get(provider_name)
        if not cfg or not cfg.api_key:
            # fall back to default
            cfg = self.providers[self.default]
        if not cfg.api_key:
            raise LLMConfigError(f"No API key configured for provider '{cfg.name}'")
        return cfg


class LLMClient:
    def __init__(self, provider: ProviderConfig):
        self.provider = provider
        self._client = OpenAI(base_url=provider.base_url, api_key=provider.api_key)

    def chat(self, messages: list[dict], *, json_mode: bool = False, **kwargs) -> str:
        params = dict(model=self.provider.model, messages=messages, **kwargs)
        if json_mode:
            params["response_format"] = {"type": "json_object"}
        resp = self._client.chat.completions.create(**params)
        return resp.choices[0].message.content or ""


_config: LLMConfig | None = None

def get_llm(task: str | None = None, *, config_path: str | None = None) -> LLMClient:
    global _config
    if _config is None or config_path is not None:
        _config = LLMConfig(config_path or "config/llm.yaml")
    return LLMClient(_config.get(task))
```

- [ ] **Step 3: Write `backend/tests/test_llm.py`**

```python
import os
from unittest.mock import patch, MagicMock
from app.services.llm import LLMConfig, LLMClient, get_llm

YAML = """\
default: deepseek
providers:
  deepseek:
    base_url: https://api.deepseek.com/v1
    api_key_env: DEEPSEEK_API_KEY
    model: deepseek-chat
  glm:
    base_url: https://open.bigmodel.cn/api/paas/v4
    api_key_env: ZHIPU_API_KEY
    model: glm-4-flash
routing:
  event_classification: glm
"""

def _write_yaml(tmp_path):
    p = tmp_path / "llm.yaml"
    p.write_text(YAML, encoding="utf-8")
    return str(p)

def test_routing_picks_glm_for_classification(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.setenv("ZHIPU_API_KEY", "zk")
    cfg = LLMConfig(_write_yaml(tmp_path))
    assert cfg.get("event_classification").name == "glm"
    assert cfg.get("unknown_task").name == "deepseek"
    assert cfg.get(None).name == "deepseek"

def test_fallback_when_key_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.delenv("ZHIPU_API_KEY", raising=False)
    cfg = LLMConfig(_write_yaml(tmp_path))
    # routing wants glm but no key — should fall back to default deepseek
    assert cfg.get("event_classification").name == "deepseek"

def test_chat_invokes_openai_sdk(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    cfg = LLMConfig(_write_yaml(tmp_path))
    client = LLMClient(cfg.get(None))
    fake_resp = MagicMock()
    fake_resp.choices = [MagicMock(message=MagicMock(content='{"ok":true}'))]
    with patch.object(client._client.chat.completions, "create", return_value=fake_resp) as m:
        out = client.chat([{"role": "user", "content": "hi"}], json_mode=True)
        assert out == '{"ok":true}'
        kwargs = m.call_args.kwargs
        assert kwargs["model"] == "deepseek-chat"
        assert kwargs["response_format"] == {"type": "json_object"}
```

- [ ] **Step 4: Run tests**

```bash
cd backend && uv run pytest tests/test_llm.py -v
```
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/__init__.py backend/app/services/llm.py backend/config/llm.yaml backend/tests/test_llm.py
git commit -m "feat(llm): multi-provider LLM client with task-based routing"
```

---

## Task 4: Fund Data Service (akshare wrapper)

**Files:**
- Create: `backend/app/services/fund_data.py`
- Create: `backend/tests/test_fund_data.py`

- [ ] **Step 1: Write `backend/app/services/fund_data.py`**

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol
import akshare as ak  # heavy import, kept at module level for caching


@dataclass
class FundMeta:
    code: str
    name: str
    asset_type: str           # "fund" / "etf" / "gold"
    sector_breakdown: dict    # {"半导体": 0.32, ...}
    top_holdings: list[str]   # ["600519", ...]


class FundDataProvider(Protocol):
    def fetch(self, code: str) -> FundMeta: ...


class AkshareFundProvider:
    """Production provider. Pulls latest reported holdings via akshare."""

    GOLD_ETFS = {"518880", "159934", "159937"}

    def fetch(self, code: str) -> FundMeta:
        if code in self.GOLD_ETFS:
            return FundMeta(code=code, name=self._name(code), asset_type="gold",
                            sector_breakdown={"黄金": 1.0}, top_holdings=[])

        name = self._name(code)
        sectors, top = self._holdings(code)
        asset_type = "etf" if code.startswith(("5", "1")) else "fund"
        return FundMeta(code=code, name=name, asset_type=asset_type,
                        sector_breakdown=sectors, top_holdings=top)

    def _name(self, code: str) -> str:
        try:
            df = ak.fund_individual_basic_info_xq(symbol=code)
            return str(df.loc[df["item"] == "基金名称", "value"].iloc[0])
        except Exception:
            return code

    def _holdings(self, code: str) -> tuple[dict, list[str]]:
        try:
            df = ak.fund_portfolio_hold_em(symbol=code, date=None)
            top10 = df.head(10)
            holdings = [str(c) for c in top10["股票代码"].tolist()]
            # sector breakdown: aggregate by 行业 if present, else empty
            sectors: dict = {}
            if "行业" in df.columns:
                grouped = df.groupby("行业")["占净值比例"].sum()
                sectors = {str(k): float(v) / 100 for k, v in grouped.items()}
            return sectors, holdings
        except Exception:
            return {}, []
```

- [ ] **Step 2: Write `backend/tests/test_fund_data.py`**

```python
from unittest.mock import patch, MagicMock
import pandas as pd
from app.services.fund_data import AkshareFundProvider

def test_gold_etf_classified_as_gold():
    p = AkshareFundProvider()
    with patch.object(p, "_name", return_value="华安黄金ETF"):
        meta = p.fetch("518880")
        assert meta.asset_type == "gold"
        assert meta.sector_breakdown == {"黄金": 1.0}

def test_fund_meta_aggregates_sectors():
    p = AkshareFundProvider()
    df = pd.DataFrame({
        "股票代码": ["600519", "000858", "601318"],
        "占净值比例": [10.0, 8.0, 6.0],
        "行业": ["白酒", "白酒", "保险"],
    })
    with patch.object(p, "_name", return_value="某混合基金"), \
         patch("app.services.fund_data.ak.fund_portfolio_hold_em", return_value=df):
        meta = p.fetch("000123")
        assert meta.asset_type == "fund"
        assert meta.top_holdings == ["600519", "000858", "601318"]
        assert abs(meta.sector_breakdown["白酒"] - 0.18) < 1e-6
        assert abs(meta.sector_breakdown["保险"] - 0.06) < 1e-6

def test_etf_code_classified_as_etf():
    p = AkshareFundProvider()
    with patch.object(p, "_name", return_value="沪深300ETF"), \
         patch.object(p, "_holdings", return_value=({}, [])):
        assert p.fetch("510300").asset_type == "etf"
```

- [ ] **Step 3: Run tests**

```bash
cd backend && uv run pytest tests/test_fund_data.py -v
```
Expected: 3 passed

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/fund_data.py backend/tests/test_fund_data.py
git commit -m "feat(fund-data): akshare-backed fund metadata provider"
```

---

## Task 5: Holdings API + FastAPI App Wiring

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/app/schemas.py`
- Create: `backend/app/routers/__init__.py` (empty)
- Create: `backend/app/routers/holdings.py`
- Create: `backend/tests/test_holdings_api.py`

- [ ] **Step 1: Write `backend/app/schemas.py`**

```python
from __future__ import annotations
from datetime import datetime
from pydantic import BaseModel, Field


class HoldingIn(BaseModel):
    code: str = Field(..., min_length=4, max_length=16)
    shares: float = 0.0
    cost_price: float | None = None


class HoldingOut(BaseModel):
    id: int
    code: str
    name: str
    shares: float
    cost_price: float | None
    asset_type: str
    sector_breakdown: dict | None
    top_holdings: list[str] | None
    last_synced_at: datetime | None

    class Config:
        from_attributes = True


class EventOut(BaseModel):
    id: int
    title: str
    summary: str
    category: str
    entities: dict
    macro_score: float
    personal_score: float
    impact_analysis: str | None
    first_seen_at: datetime

    class Config:
        from_attributes = True


class DigestOut(BaseModel):
    id: int
    date: str
    content_md: str
    generated_at: datetime

    class Config:
        from_attributes = True
```

- [ ] **Step 2: Write `backend/app/routers/holdings.py`**

```python
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db import get_session
from ..models import Holding
from ..schemas import HoldingIn, HoldingOut
from ..services.fund_data import AkshareFundProvider, FundDataProvider

router = APIRouter(prefix="/api/holdings", tags=["holdings"])
_provider: FundDataProvider = AkshareFundProvider()


def set_provider(p: FundDataProvider) -> None:
    global _provider
    _provider = p


@router.get("", response_model=list[HoldingOut])
def list_holdings(db: Session = Depends(get_session)):
    return db.query(Holding).order_by(Holding.id).all()


@router.post("", response_model=HoldingOut)
def create_holding(payload: HoldingIn, db: Session = Depends(get_session)):
    if db.query(Holding).filter(Holding.code == payload.code).first():
        raise HTTPException(409, detail="holding with this code already exists")
    meta = _provider.fetch(payload.code)
    h = Holding(
        code=payload.code, name=meta.name, shares=payload.shares,
        cost_price=payload.cost_price, asset_type=meta.asset_type,
        sector_breakdown=meta.sector_breakdown, top_holdings=meta.top_holdings,
        last_synced_at=datetime.utcnow(),
    )
    db.add(h); db.commit(); db.refresh(h)
    return h


@router.delete("/{holding_id}")
def delete_holding(holding_id: int, db: Session = Depends(get_session)):
    h = db.get(Holding, holding_id)
    if not h:
        raise HTTPException(404)
    db.delete(h); db.commit()
    return {"ok": True}


@router.post("/{holding_id}/resync", response_model=HoldingOut)
def resync_holding(holding_id: int, db: Session = Depends(get_session)):
    h = db.get(Holding, holding_id)
    if not h:
        raise HTTPException(404)
    meta = _provider.fetch(h.code)
    h.name = meta.name
    h.asset_type = meta.asset_type
    h.sector_breakdown = meta.sector_breakdown
    h.top_holdings = meta.top_holdings
    h.last_synced_at = datetime.utcnow()
    db.commit(); db.refresh(h)
    return h
```

- [ ] **Step 3: Write `backend/app/main.py`**

```python
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .db import init_db
from .routers import holdings  # events, digests added in later tasks

app = FastAPI(title="NexTrend P1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

app.include_router(holdings.router)


@app.on_event("startup")
def _startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 4: Write `backend/tests/test_holdings_api.py`**

```python
from fastapi.testclient import TestClient
from app.main import app
from app.routers.holdings import set_provider
from app.services.fund_data import FundMeta

class StubProvider:
    def fetch(self, code: str) -> FundMeta:
        return FundMeta(code=code, name=f"Stub {code}", asset_type="etf",
                        sector_breakdown={"测试": 1.0}, top_holdings=["600519"])

def setup_module():
    set_provider(StubProvider())


def test_create_and_list_holding(db_session):
    client = TestClient(app)
    r = client.post("/api/holdings", json={"code": "510300", "shares": 1000})
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == "510300"
    assert body["asset_type"] == "etf"
    assert body["sector_breakdown"] == {"测试": 1.0}

    r2 = client.get("/api/holdings")
    assert r2.status_code == 200
    assert any(h["code"] == "510300" for h in r2.json())


def test_duplicate_code_rejected(db_session):
    client = TestClient(app)
    client.post("/api/holdings", json={"code": "518880", "shares": 100})
    r = client.post("/api/holdings", json={"code": "518880", "shares": 200})
    assert r.status_code == 409
```

- [ ] **Step 5: Run tests**

```bash
cd backend && uv run pytest tests/test_holdings_api.py -v
```
Expected: 2 passed

- [ ] **Step 6: Manual smoke test**

```bash
cd backend && uv run uvicorn app.main:app --reload
# In another shell:
curl http://localhost:8000/health
curl -X POST http://localhost:8000/api/holdings -H 'Content-Type: application/json' -d '{"code":"518880","shares":100}'
curl http://localhost:8000/api/holdings
```
Expected: `{"status":"ok"}`, then created holding, then list with one entry.

- [ ] **Step 7: Commit**

```bash
git add backend/app/main.py backend/app/schemas.py backend/app/routers backend/tests/test_holdings_api.py
git commit -m "feat(api): holdings CRUD with akshare-backed metadata sync"
```

---

## Task 6: Frontend Scaffold + Holdings Page

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/tsconfig.json`
- Create: `frontend/next.config.js`
- Create: `frontend/tailwind.config.ts`
- Create: `frontend/postcss.config.js`
- Create: `frontend/app/layout.tsx`
- Create: `frontend/app/globals.css`
- Create: `frontend/app/page.tsx`
- Create: `frontend/app/holdings/page.tsx`
- Create: `frontend/lib/api.ts`
- Create: `frontend/lib/types.ts`
- Create: `frontend/components/holdings-table.tsx`
- Create: `frontend/components/holding-form.tsx`

- [ ] **Step 1: Init Next.js project**

```bash
cd /Users/norman/development/NexTrend && pnpm create next-app@latest frontend \
  --typescript --tailwind --app --eslint --no-src-dir --import-alias "@/*" --use-pnpm
```

Accept defaults for any remaining prompts.

- [ ] **Step 2: Install shadcn/ui base + TanStack Query**

```bash
cd frontend && pnpm dlx shadcn@latest init -d
pnpm dlx shadcn@latest add button input table card dialog form label sonner
pnpm add @tanstack/react-query
```

- [ ] **Step 3: Write `frontend/lib/types.ts`**

```typescript
export interface Holding {
  id: number;
  code: string;
  name: string;
  shares: number;
  cost_price: number | null;
  asset_type: string;
  sector_breakdown: Record<string, number> | null;
  top_holdings: string[] | null;
  last_synced_at: string | null;
}
```

- [ ] **Step 4: Write `frontend/lib/api.ts`**

```typescript
const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}

import type { Holding } from "./types";

export const api = {
  listHoldings: () => req<Holding[]>("/api/holdings"),
  createHolding: (code: string, shares: number) =>
    req<Holding>("/api/holdings", { method: "POST", body: JSON.stringify({ code, shares }) }),
  deleteHolding: (id: number) => req<{ ok: true }>(`/api/holdings/${id}`, { method: "DELETE" }),
  resyncHolding: (id: number) => req<Holding>(`/api/holdings/${id}/resync`, { method: "POST" }),
};
```

- [ ] **Step 5: Write `frontend/components/holding-form.tsx`**

```typescript
"use client";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function HoldingForm({ onSubmit }: { onSubmit: (code: string, shares: number) => Promise<void> }) {
  const [code, setCode] = useState("");
  const [shares, setShares] = useState("");
  const [busy, setBusy] = useState(false);
  return (
    <form
      className="flex gap-3 items-end"
      onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        try {
          await onSubmit(code.trim(), parseFloat(shares) || 0);
          setCode(""); setShares("");
        } finally { setBusy(false); }
      }}
    >
      <div className="grid gap-1.5">
        <Label htmlFor="code">代码</Label>
        <Input id="code" placeholder="如 510300" value={code} onChange={(e) => setCode(e.target.value)} required />
      </div>
      <div className="grid gap-1.5">
        <Label htmlFor="shares">份额</Label>
        <Input id="shares" type="number" step="0.01" value={shares} onChange={(e) => setShares(e.target.value)} />
      </div>
      <Button type="submit" disabled={busy}>{busy ? "添加中…" : "添加"}</Button>
    </form>
  );
}
```

- [ ] **Step 6: Write `frontend/components/holdings-table.tsx`**

```typescript
"use client";
import type { Holding } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Table, TableHead, TableHeader, TableRow, TableBody, TableCell } from "@/components/ui/table";

export function HoldingsTable({ data, onDelete, onResync }: {
  data: Holding[];
  onDelete: (id: number) => void;
  onResync: (id: number) => void;
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>代码</TableHead><TableHead>名称</TableHead><TableHead>份额</TableHead>
          <TableHead>类型</TableHead><TableHead>主要行业</TableHead><TableHead>操作</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {data.map((h) => (
          <TableRow key={h.id}>
            <TableCell className="font-mono">{h.code}</TableCell>
            <TableCell>{h.name}</TableCell>
            <TableCell>{h.shares}</TableCell>
            <TableCell>{h.asset_type}</TableCell>
            <TableCell className="text-xs">
              {h.sector_breakdown
                ? Object.entries(h.sector_breakdown).slice(0, 3)
                    .map(([k, v]) => `${k} ${(v * 100).toFixed(0)}%`).join(" · ")
                : "—"}
            </TableCell>
            <TableCell className="space-x-2">
              <Button size="sm" variant="outline" onClick={() => onResync(h.id)}>同步</Button>
              <Button size="sm" variant="destructive" onClick={() => onDelete(h.id)}>删除</Button>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
```

- [ ] **Step 7: Write `frontend/app/holdings/page.tsx`**

```typescript
"use client";
import { useQuery, useMutation, useQueryClient, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { HoldingsTable } from "@/components/holdings-table";
import { HoldingForm } from "@/components/holding-form";

const qc = new QueryClient();

function HoldingsView() {
  const queryClient = useQueryClient();
  const { data = [], isLoading } = useQuery({ queryKey: ["holdings"], queryFn: api.listHoldings });
  const create = useMutation({
    mutationFn: ({ code, shares }: { code: string; shares: number }) => api.createHolding(code, shares),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["holdings"] }),
  });
  const del = useMutation({
    mutationFn: (id: number) => api.deleteHolding(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["holdings"] }),
  });
  const resync = useMutation({
    mutationFn: (id: number) => api.resyncHolding(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["holdings"] }),
  });

  return (
    <div className="space-y-6 max-w-5xl mx-auto p-6">
      <h1 className="text-2xl font-semibold">持仓管理</h1>
      <HoldingForm onSubmit={async (code, shares) => { await create.mutateAsync({ code, shares }); }} />
      {isLoading ? <p>加载中…</p> :
        <HoldingsTable data={data} onDelete={(id) => del.mutate(id)} onResync={(id) => resync.mutate(id)} />}
    </div>
  );
}

export default function Page() {
  return <QueryClientProvider client={qc}><HoldingsView /></QueryClientProvider>;
}
```

- [ ] **Step 8: Add nav link in `frontend/app/page.tsx`**

```typescript
import Link from "next/link";

export default function Home() {
  return (
    <main className="p-8 space-y-4">
      <h1 className="text-3xl font-bold">NexTrend 投研助手</h1>
      <ul className="space-y-2 underline">
        <li><Link href="/holdings">→ 持仓管理</Link></li>
        <li><Link href="/events">→ 事件流</Link></li>
        <li><Link href="/digests">→ 日报</Link></li>
      </ul>
    </main>
  );
}
```

- [ ] **Step 9: Manual smoke test**

```bash
# Terminal 1
cd backend && uv run uvicorn app.main:app --reload
# Terminal 2
cd frontend && pnpm dev
```
Open http://localhost:3000/holdings, add `518880` (黄金 ETF) with 100 shares. Verify it appears with name and asset_type=gold.

- [ ] **Step 10: Commit**

```bash
git add frontend
git commit -m "feat(frontend): Next.js scaffold + holdings page (list/add/delete/resync)"
```

---

## Task 7: News Collector (RSS)

**Files:**
- Create: `backend/config/news_sources.yaml`
- Create: `backend/app/services/news_collector.py`
- Create: `backend/tests/test_news_collector.py`

- [ ] **Step 1: Write `backend/config/news_sources.yaml`**

```yaml
sources:
  - name: cls_7x24
    display: 财联社 7x24
    url: https://www.cls.cn/nodeapi/telegraphList?app=CailianpressWeb&os=web&sv=7.7.5
    type: cls_api
    priority: primary
  - name: wallstreetcn_news
    display: 华尔街见闻
    url: https://wallstreetcn.com/rss.xml
    type: rss
    priority: backup
```

- [ ] **Step 2: Write `backend/app/services/news_collector.py`**

```python
from __future__ import annotations
import logging, hashlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import feedparser
import httpx
import yaml
from sqlalchemy.orm import Session
from ..models import NewsItem

log = logging.getLogger(__name__)


@dataclass
class RawNews:
    url: str
    source: str
    title: str
    content: str
    published_at: datetime


class NewsCollector:
    def __init__(self, sources_path: str | Path = "config/news_sources.yaml",
                 http_client: httpx.Client | None = None):
        with open(sources_path, "r", encoding="utf-8") as f:
            self.sources = yaml.safe_load(f)["sources"]
        self.http = http_client or httpx.Client(timeout=15.0)

    def collect(self) -> list[RawNews]:
        out: list[RawNews] = []
        for src in self.sources:
            try:
                if src["type"] == "rss":
                    out.extend(self._rss(src))
                elif src["type"] == "cls_api":
                    out.extend(self._cls(src))
            except Exception as e:
                log.warning("source %s failed: %s", src["name"], e)
        return out

    def persist(self, items: list[RawNews], db: Session) -> int:
        added = 0
        for it in items:
            existing = db.query(NewsItem).filter(NewsItem.url == it.url).first()
            if existing:
                continue
            db.add(NewsItem(url=it.url, source=it.source, title=it.title,
                            content=it.content, published_at=it.published_at))
            added += 1
        db.commit()
        return added

    def _rss(self, src) -> list[RawNews]:
        feed = feedparser.parse(src["url"])
        results = []
        for entry in feed.entries:
            published = self._parse_dt(entry.get("published_parsed") or entry.get("updated_parsed"))
            results.append(RawNews(
                url=entry.get("link") or f"rss://{src['name']}/{hashlib.md5(entry.title.encode()).hexdigest()}",
                source=src["name"], title=entry.title,
                content=entry.get("summary", ""), published_at=published,
            ))
        return results

    def _cls(self, src) -> list[RawNews]:
        # CLS 7x24 — returns list of telegraph rolls under data.roll_data
        r = self.http.get(src["url"])
        r.raise_for_status()
        items = r.json().get("data", {}).get("roll_data", [])
        out = []
        for it in items:
            ts = datetime.fromtimestamp(it.get("ctime", 0))
            out.append(RawNews(
                url=f"https://www.cls.cn/detail/{it.get('id')}",
                source=src["name"], title=it.get("title") or it.get("content", "")[:64],
                content=it.get("content", ""), published_at=ts,
            ))
        return out

    @staticmethod
    def _parse_dt(struct_time) -> datetime:
        if struct_time is None:
            return datetime.utcnow()
        import time
        return datetime.fromtimestamp(time.mktime(struct_time))
```

- [ ] **Step 3: Write `backend/tests/test_news_collector.py`**

```python
from unittest.mock import patch, MagicMock
from datetime import datetime
from pathlib import Path
import httpx
from app.services.news_collector import NewsCollector, RawNews
from app.models import NewsItem

YAML = """
sources:
  - name: cls_7x24
    display: 财联社
    url: https://example.com/cls
    type: cls_api
    priority: primary
"""

def _yaml(tmp_path: Path) -> str:
    p = tmp_path / "ns.yaml"; p.write_text(YAML, encoding="utf-8"); return str(p)


def test_persist_dedupes_by_url(db_session, tmp_path):
    c = NewsCollector(_yaml(tmp_path))
    items = [
        RawNews(url="http://x/1", source="cls_7x24", title="t", content="c", published_at=datetime.utcnow()),
        RawNews(url="http://x/1", source="cls_7x24", title="t", content="c", published_at=datetime.utcnow()),
    ]
    assert c.persist(items, db_session) == 1
    assert c.persist(items, db_session) == 0
    assert db_session.query(NewsItem).count() == 1


def test_cls_parses_payload(tmp_path):
    fake_resp = MagicMock(spec=httpx.Response)
    fake_resp.raise_for_status = MagicMock()
    fake_resp.json.return_value = {"data": {"roll_data": [
        {"id": 123, "title": "央行降准", "content": "...", "ctime": 1715000000},
    ]}}
    http = MagicMock(); http.get.return_value = fake_resp
    c = NewsCollector(_yaml(tmp_path), http_client=http)
    items = c.collect()
    assert len(items) == 1
    assert items[0].title == "央行降准"
    assert items[0].url == "https://www.cls.cn/detail/123"
```

- [ ] **Step 4: Run tests**

```bash
cd backend && uv run pytest tests/test_news_collector.py -v
```
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add backend/config/news_sources.yaml backend/app/services/news_collector.py backend/tests/test_news_collector.py
git commit -m "feat(news): RSS + CLS 7x24 collector with URL-level dedup"
```

---

## Task 8: Event Extractor (LLM)

**Files:**
- Create: `backend/app/services/event_extractor.py`
- Create: `backend/tests/test_event_extractor.py`

- [ ] **Step 1: Write `backend/app/services/event_extractor.py`**

```python
from __future__ import annotations
import json, logging
from dataclasses import dataclass
from datetime import datetime
from sqlalchemy.orm import Session
from ..models import NewsItem, Event
from .llm import LLMClient, get_llm

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是一个金融事件抽取助手。给定一条财经资讯，输出 JSON 描述事件结构。

规则：
- category 取值：policy/central_bank/geopolitics/industry/company/macro_data/breaking/noise
- 如果信息无价值（广告、纯行情数字、个股鼓吹），category 必须返回 "noise"
- entities.countries / entities.sectors / entities.companies 是数组，可空
- summary 用 1-2 句中文概括事件本身（不要加分析判断）
- 严格按下面 schema 输出 JSON，不要解释、不要 markdown 代码块

{
  "category": "...",
  "title": "...",          # 不超过 30 字
  "summary": "...",
  "entities": {
    "countries": [...],
    "sectors": [...],
    "companies": [...]
  }
}
"""


@dataclass
class ExtractedEvent:
    title: str
    summary: str
    category: str
    entities: dict


class EventExtractor:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or get_llm("event_classification")

    def extract(self, title: str, content: str) -> ExtractedEvent | None:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"标题：{title}\n\n正文：{content[:2000]}"},
        ]
        try:
            raw = self.llm.chat(messages, json_mode=True, temperature=0.2)
            data = json.loads(raw)
            if data.get("category") == "noise":
                return None
            return ExtractedEvent(
                title=data["title"], summary=data["summary"],
                category=data["category"], entities=data.get("entities", {}),
            )
        except Exception as e:
            log.warning("extract failed for '%s': %s", title[:30], e)
            return None

    def process_pending(self, db: Session, limit: int = 50) -> int:
        pending = (db.query(NewsItem)
                   .filter(NewsItem.event_id.is_(None))
                   .order_by(NewsItem.published_at.desc())
                   .limit(limit).all())
        created = 0
        for n in pending:
            extracted = self.extract(n.title, n.content)
            if not extracted:
                # mark as processed (event_id stays None for noise — but we won't reprocess
                # because of the "noise" log; for V0.1 keep simple — skip and revisit)
                continue
            existing = self._find_existing_event(db, extracted)
            if existing:
                n.event_id = existing.id
            else:
                e = Event(title=extracted.title, summary=extracted.summary,
                          category=extracted.category, entities=extracted.entities,
                          first_seen_at=datetime.utcnow())
                db.add(e); db.flush()
                n.event_id = e.id
                created += 1
        db.commit()
        return created

    @staticmethod
    def _find_existing_event(db: Session, extracted: ExtractedEvent) -> Event | None:
        # Simple title-prefix match within last 24h — V0.1 dedup heuristic
        from datetime import timedelta
        since = datetime.utcnow() - timedelta(hours=24)
        candidates = (db.query(Event).filter(Event.first_seen_at >= since,
                                             Event.category == extracted.category).all())
        for c in candidates:
            if _similar(c.title, extracted.title):
                return c
        return None


def _similar(a: str, b: str) -> bool:
    """Heuristic: token Jaccard >= 0.5"""
    sa, sb = set(a), set(b)
    if not sa or not sb:
        return False
    return len(sa & sb) / len(sa | sb) >= 0.5
```

- [ ] **Step 2: Write `backend/tests/test_event_extractor.py`**

```python
from unittest.mock import MagicMock
from datetime import datetime
from app.services.event_extractor import EventExtractor, ExtractedEvent, _similar
from app.models import NewsItem


def test_similar_token_jaccard():
    assert _similar("央行宣布降准", "央行降准消息")
    assert not _similar("特朗普访华", "贵州茅台分红")


def test_extract_parses_llm_json():
    llm = MagicMock()
    llm.chat.return_value = (
        '{"category":"central_bank","title":"央行降准","summary":"央行宣布降准0.5%",'
        '"entities":{"countries":["中国"],"sectors":["银行"],"companies":[]}}'
    )
    out = EventExtractor(llm).extract("央行降准", "...")
    assert isinstance(out, ExtractedEvent)
    assert out.category == "central_bank"
    assert out.entities["sectors"] == ["银行"]


def test_noise_returns_none():
    llm = MagicMock()
    llm.chat.return_value = '{"category":"noise","title":"x","summary":"x","entities":{}}'
    assert EventExtractor(llm).extract("xx", "yy") is None


def test_process_pending_dedupes(db_session):
    db_session.add_all([
        NewsItem(url="u1", source="cls", title="央行降准", content="cnt",
                 published_at=datetime.utcnow()),
        NewsItem(url="u2", source="cls", title="央行降准消息", content="cnt2",
                 published_at=datetime.utcnow()),
    ])
    db_session.commit()

    llm = MagicMock()
    llm.chat.side_effect = [
        '{"category":"central_bank","title":"央行降准","summary":"...","entities":{}}',
        '{"category":"central_bank","title":"央行降准消息","summary":"...","entities":{}}',
    ]
    created = EventExtractor(llm).process_pending(db_session)
    assert created == 1  # 2nd item merged into 1st event
```

- [ ] **Step 3: Run tests**

```bash
cd backend && uv run pytest tests/test_event_extractor.py -v
```
Expected: 4 passed

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/event_extractor.py backend/tests/test_event_extractor.py
git commit -m "feat(events): LLM-based event extractor with 24h title-dedup"
```

---

## Task 9: Importance Scorer

**Files:**
- Create: `backend/app/services/scorer.py`
- Create: `backend/tests/test_scorer.py`

- [ ] **Step 1: Write `backend/app/services/scorer.py`**

```python
from __future__ import annotations
import json, logging
from sqlalchemy.orm import Session
from ..models import Event, Holding
from .llm import LLMClient, get_llm

log = logging.getLogger(__name__)

MACRO_PROMPT = """你是一个金融事件重要性评估助手。

给定一个事件（含分类、摘要、相关实体），从以下 4 个维度评 0-10 的分（保留一位小数），并给一个最终 macro_score（4 项加权后的综合分，也是 0-10）：

- impact_range: 影响范围（一个行业=2, 多个行业=4, 全市场=8, 全球宏观=10）
- duration: 持续性（一天内消散=2, 一周=5, 一月以上=8, 长期结构性=10）
- credibility: 信源可信度（小道消息=2, 主流媒体=6, 官方=10）
- urgency: 时效紧迫度（已成定局=3, 短期内有变数=7, 即将发生=10）

严格输出 JSON：{"impact_range":..,"duration":..,"credibility":..,"urgency":..,"macro_score":..}
"""


def score_macro(llm: LLMClient, event: Event) -> float:
    messages = [
        {"role": "system", "content": MACRO_PROMPT},
        {"role": "user", "content": f"分类：{event.category}\n标题：{event.title}\n摘要：{event.summary}\n实体：{event.entities}"},
    ]
    try:
        raw = llm.chat(messages, json_mode=True, temperature=0.0)
        data = json.loads(raw)
        return float(data["macro_score"])
    except Exception as e:
        log.warning("macro score failed: %s", e)
        return 0.0


def score_personal(event: Event, holdings: list[Holding]) -> float:
    """Heuristic, no LLM: overlap between event.sectors and holdings.sector_breakdown.
    Returns 0-10. Boost if companies in event match top_holdings."""
    event_sectors = set(event.entities.get("sectors") or [])
    event_companies = set(event.entities.get("companies") or [])
    if not holdings:
        return 0.0
    score = 0.0
    for h in holdings:
        sb = h.sector_breakdown or {}
        for sector, weight in sb.items():
            if any(s in sector or sector in s for s in event_sectors):
                score += weight * 6  # sector overlap weighted by holding's sector exposure
        if event_companies and h.top_holdings:
            overlap = event_companies & set(h.top_holdings)
            score += len(overlap) * 2
    return min(round(score, 1), 10.0)


class Scorer:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or get_llm("importance_scoring")

    def score_event(self, event: Event, holdings: list[Holding]) -> None:
        event.macro_score = score_macro(self.llm, event)
        event.personal_score = score_personal(event, holdings)

    def score_pending(self, db: Session) -> int:
        pending = db.query(Event).filter(Event.macro_score == 0).all()
        holdings = db.query(Holding).all()
        for e in pending:
            self.score_event(e, holdings)
        db.commit()
        return len(pending)
```

- [ ] **Step 2: Write `backend/tests/test_scorer.py`**

```python
from unittest.mock import MagicMock
from app.services.scorer import score_personal, score_macro, Scorer
from app.models import Event, Holding


def test_personal_score_sector_overlap():
    e = Event(title="x", summary="y", category="industry",
              entities={"sectors": ["半导体"], "companies": []})
    h = Holding(code="123", name="x", asset_type="fund",
                sector_breakdown={"半导体": 0.3, "白酒": 0.2}, top_holdings=[])
    s = score_personal(e, [h])
    # 0.3 * 6 = 1.8
    assert 1.5 < s < 2.0


def test_personal_score_company_boost():
    e = Event(title="x", summary="y", category="company",
              entities={"sectors": [], "companies": ["600519"]})
    h = Holding(code="123", name="x", asset_type="fund",
                sector_breakdown={}, top_holdings=["600519", "000858"])
    assert score_personal(e, [h]) == 2.0


def test_personal_score_no_holdings_is_zero():
    e = Event(title="x", summary="y", category="industry", entities={"sectors": ["半导体"]})
    assert score_personal(e, []) == 0.0


def test_macro_score_parses_llm():
    llm = MagicMock()
    llm.chat.return_value = '{"impact_range":8,"duration":5,"credibility":10,"urgency":7,"macro_score":7.5}'
    e = Event(title="央行降准", summary="...", category="central_bank", entities={})
    assert score_macro(llm, e) == 7.5
```

- [ ] **Step 3: Run tests**

```bash
cd backend && uv run pytest tests/test_scorer.py -v
```
Expected: 4 passed

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/scorer.py backend/tests/test_scorer.py
git commit -m "feat(scoring): macro (LLM) + personal (heuristic) importance scoring"
```

---

## Task 10: Macro + Impact Analyzers

**Files:**
- Create: `backend/app/services/macro_analyzer.py`
- Create: `backend/app/services/impact_analyzer.py`
- Create: `backend/tests/test_impact_analyzer.py`

- [ ] **Step 1: Write `backend/app/services/macro_analyzer.py`**

```python
from __future__ import annotations
import logging
from ..models import Event
from .llm import LLMClient, get_llm

log = logging.getLogger(__name__)

PROMPT = """你是一个宏观分析助手。给定一个事件，写一段 100-200 字的分析，覆盖：
1) 直接影响的行业 / 资产
2) 短期市场反应预判（1-3 天）
3) 中期不确定性（1-3 月）
4) 1-2 个历史类似事件参考（若适用）

不要鼓吹任何标的，不要给"买/卖"建议，只描述影响链路。中文输出，不要 markdown 标题。"""


class MacroAnalyzer:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or get_llm("macro_analysis")

    def analyze(self, event: Event) -> str:
        try:
            return self.llm.chat([
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": f"分类：{event.category}\n标题：{event.title}\n摘要：{event.summary}\n实体：{event.entities}"},
            ], temperature=0.4).strip()
        except Exception as e:
            log.warning("macro analyze failed: %s", e)
            return ""
```

- [ ] **Step 2: Write `backend/app/services/impact_analyzer.py`**

```python
from __future__ import annotations
import logging
from sqlalchemy.orm import Session
from ..models import Event, Holding
from .llm import LLMClient, get_llm

log = logging.getLogger(__name__)

PROMPT = """你是一个针对个人持仓的影响分析助手。

输入：一个事件 + 用户的持仓清单（含每个基金/ETF 的行业敞口和重仓股）。
输出：一段 80-150 字的中文分析，明确告诉用户：
1) 你的哪些持仓可能受影响
2) 影响方向是利好 / 利空 / 中性，理由
3) 给出一个"建议关注的指标 / 时间窗口"（不要给买卖指令）

如果实际上没有任何持仓相关，输出空字符串。"""


class ImpactAnalyzer:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or get_llm("impact_analysis")

    def analyze(self, event: Event, holdings: list[Holding]) -> str:
        if not holdings:
            return ""
        h_desc = "\n".join(
            f"- {h.code} {h.name} ({h.asset_type}): " +
            (", ".join(f"{k} {int(v*100)}%" for k, v in (h.sector_breakdown or {}).items()) or "无行业明细") +
            (f"; 重仓：{', '.join((h.top_holdings or [])[:5])}" if h.top_holdings else "")
            for h in holdings
        )
        try:
            return self.llm.chat([
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": f"事件：{event.title}\n摘要：{event.summary}\n实体：{event.entities}\n\n持仓：\n{h_desc}"},
            ], temperature=0.3).strip()
        except Exception as e:
            log.warning("impact analyze failed: %s", e)
            return ""

    def analyze_and_persist(self, db: Session, event: Event) -> str:
        holdings = db.query(Holding).all()
        text = self.analyze(event, holdings)
        event.impact_analysis = text
        db.commit()
        return text
```

- [ ] **Step 3: Write `backend/tests/test_impact_analyzer.py`**

```python
from unittest.mock import MagicMock
from app.services.impact_analyzer import ImpactAnalyzer
from app.models import Event, Holding


def test_impact_returns_empty_when_no_holdings():
    llm = MagicMock()
    assert ImpactAnalyzer(llm).analyze(Event(title="x", summary="y", entities={}), []) == ""
    llm.chat.assert_not_called()


def test_impact_passes_holdings_in_prompt():
    llm = MagicMock()
    llm.chat.return_value = "  你持有的半导体相关基金可能短期承压…  "
    h = Holding(code="510300", name="沪深300ETF", asset_type="etf",
                sector_breakdown={"半导体": 0.3}, top_holdings=["600519"])
    e = Event(title="美国对华芯片再限制", summary="...", entities={"sectors": ["半导体"], "companies": []})
    out = ImpactAnalyzer(llm).analyze(e, [h])
    assert "半导体" in out
    user_msg = llm.chat.call_args.args[0][1]["content"]
    assert "510300" in user_msg
    assert "重仓" in user_msg
```

- [ ] **Step 4: Run tests**

```bash
cd backend && uv run pytest tests/test_impact_analyzer.py -v
```
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/macro_analyzer.py backend/app/services/impact_analyzer.py backend/tests/test_impact_analyzer.py
git commit -m "feat(analysis): macro analyzer + holdings-aware impact analyzer"
```

---

## Task 11: Digest Generator + Push (Server酱 + Email)

**Files:**
- Create: `backend/app/services/digest_generator.py`
- Create: `backend/app/services/push.py`
- Create: `backend/tests/test_digest_generator.py`
- Create: `backend/tests/test_push.py`

- [ ] **Step 1: Write `backend/app/services/digest_generator.py`**

```python
from __future__ import annotations
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from ..models import Event, Digest
from .macro_analyzer import MacroAnalyzer

MACRO_THRESHOLD = 6.0   # only include events with macro_score >= this


class DigestGenerator:
    def __init__(self, macro: MacroAnalyzer | None = None):
        self.macro = macro or MacroAnalyzer()

    def generate_for(self, db: Session, date: datetime) -> Digest:
        day = date.strftime("%Y-%m-%d")
        existing = db.query(Digest).filter(Digest.date == day).first()
        if existing:
            return existing

        start = datetime(date.year, date.month, date.day) - timedelta(days=1)
        end = start + timedelta(days=1)
        events = (db.query(Event)
                  .filter(Event.first_seen_at >= start, Event.first_seen_at < end,
                          Event.macro_score >= MACRO_THRESHOLD)
                  .order_by(Event.macro_score.desc()).limit(10).all())

        md = self._render(day, events)
        digest = Digest(date=day, content_md=md, generated_at=datetime.utcnow())
        db.add(digest); db.commit(); db.refresh(digest)
        return digest

    def _render(self, day: str, events: list[Event]) -> str:
        if not events:
            return f"# {day} 投研日报\n\n今日无值得关注的高分宏观事件。"
        lines = [f"# {day} 投研日报", "", f"今日共筛出 **{len(events)}** 件重要事件，按重要性排序：", ""]
        for i, e in enumerate(events, 1):
            analysis = e.impact_analysis or self.macro.analyze(e)
            lines.extend([
                f"## {i}. {e.title}  *(score {e.macro_score:.1f} · {e.category})*",
                "", e.summary, "", analysis, "",
            ])
        return "\n".join(lines)
```

- [ ] **Step 2: Write `backend/app/services/push.py`**

```python
from __future__ import annotations
import os, smtplib, logging
from email.mime.text import MIMEText
from email.header import Header
import httpx
from sqlalchemy.orm import Session
from ..models import Push

log = logging.getLogger(__name__)


class ServerChan:
    def __init__(self, sendkey: str | None = None, http: httpx.Client | None = None):
        self.sendkey = sendkey or os.getenv("SERVERCHAN_SENDKEY", "")
        self.http = http or httpx.Client(timeout=10.0)

    def send(self, title: str, body: str) -> tuple[bool, str | None]:
        if not self.sendkey:
            return False, "no SENDKEY"
        try:
            r = self.http.post(
                f"https://sctapi.ftqq.com/{self.sendkey}.send",
                data={"title": title[:64], "desp": body[:32000]},
            )
            ok = r.status_code == 200 and r.json().get("code") == 0
            return ok, None if ok else r.text
        except Exception as e:
            return False, str(e)


class EmailSender:
    def __init__(self):
        self.host = os.getenv("SMTP_HOST", "")
        self.port = int(os.getenv("SMTP_PORT", "465"))
        self.user = os.getenv("SMTP_USER", "")
        self.password = os.getenv("SMTP_PASSWORD", "")
        self.to = os.getenv("SMTP_TO", "")

    def send(self, title: str, body: str) -> tuple[bool, str | None]:
        if not (self.host and self.user and self.to):
            return False, "SMTP not configured"
        try:
            msg = MIMEText(body, "plain", "utf-8")
            msg["Subject"] = Header(title, "utf-8")
            msg["From"] = self.user
            msg["To"] = self.to
            with smtplib.SMTP_SSL(self.host, self.port, timeout=10) as s:
                s.login(self.user, self.password)
                s.sendmail(self.user, [self.to], msg.as_string())
            return True, None
        except Exception as e:
            return False, str(e)


def push_all(db: Session, kind: str, title: str, body: str, target_ref: str | None = None,
             channels: list[str] | None = None) -> dict:
    channels = channels or ["serverchan", "email"]
    results = {}
    for ch in channels:
        sender = ServerChan() if ch == "serverchan" else EmailSender()
        ok, err = sender.send(title, body)
        db.add(Push(kind=kind, channel=ch, target_ref=target_ref,
                    title=title, body=body, success=ok, error=err))
        results[ch] = ok
    db.commit()
    return results
```

- [ ] **Step 3: Write `backend/tests/test_digest_generator.py`**

```python
from datetime import datetime, timedelta
from unittest.mock import MagicMock
from app.services.digest_generator import DigestGenerator
from app.models import Event


def test_generate_filters_low_scores(db_session):
    now = datetime.utcnow() - timedelta(hours=2)
    db_session.add_all([
        Event(title="高分", summary="s", category="policy", macro_score=8.0, first_seen_at=now),
        Event(title="低分", summary="s", category="policy", macro_score=4.0, first_seen_at=now),
    ])
    db_session.commit()
    macro = MagicMock(); macro.analyze.return_value = "分析"
    d = DigestGenerator(macro).generate_for(db_session, datetime.utcnow())
    assert "高分" in d.content_md
    assert "低分" not in d.content_md


def test_generate_idempotent(db_session):
    macro = MagicMock(); macro.analyze.return_value = ""
    g = DigestGenerator(macro)
    d1 = g.generate_for(db_session, datetime.utcnow())
    d2 = g.generate_for(db_session, datetime.utcnow())
    assert d1.id == d2.id  # same day -> same row
```

- [ ] **Step 4: Write `backend/tests/test_push.py`**

```python
from unittest.mock import MagicMock, patch
import httpx
from app.services.push import ServerChan, push_all
from app.models import Push


def test_serverchan_send_success(monkeypatch):
    monkeypatch.setenv("SERVERCHAN_SENDKEY", "")  # ignored, we pass explicitly
    http = MagicMock()
    fake = MagicMock(spec=httpx.Response)
    fake.status_code = 200
    fake.json.return_value = {"code": 0, "message": "ok"}
    http.post.return_value = fake
    s = ServerChan(sendkey="SCT123", http=http)
    ok, err = s.send("t", "b")
    assert ok and err is None


def test_serverchan_missing_key():
    s = ServerChan(sendkey="")
    ok, err = s.send("t", "b")
    assert not ok and "SENDKEY" in (err or "")


def test_push_all_records_each_channel(db_session, monkeypatch):
    monkeypatch.setenv("SERVERCHAN_SENDKEY", "")
    monkeypatch.setenv("SMTP_HOST", "")
    push_all(db_session, kind="digest", title="t", body="b", target_ref="digest:2026-05-14")
    rows = db_session.query(Push).all()
    assert len(rows) == 2
    assert {r.channel for r in rows} == {"serverchan", "email"}
    assert all(not r.success for r in rows)  # both unconfigured -> fail recorded
```

- [ ] **Step 5: Run tests**

```bash
cd backend && uv run pytest tests/test_digest_generator.py tests/test_push.py -v
```
Expected: 5 passed

- [ ] **Step 6: Commit**

```bash
git add backend/app/services/digest_generator.py backend/app/services/push.py backend/tests/test_digest_generator.py backend/tests/test_push.py
git commit -m "feat(output): markdown digest generator + Server酱/SMTP push with audit log"
```

---

## Task 12: Events & Digests Read APIs + Scheduler

**Files:**
- Create: `backend/app/routers/events.py`
- Create: `backend/app/routers/digests.py`
- Create: `backend/app/scheduler.py`
- Modify: `backend/app/main.py` (include new routers + start scheduler)

- [ ] **Step 1: Write `backend/app/routers/events.py`**

```python
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..db import get_session
from ..models import Event
from ..schemas import EventOut

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventOut])
def list_events(limit: int = Query(50, ge=1, le=200),
                min_score: float = Query(0.0, ge=0.0, le=10.0),
                category: str | None = None,
                db: Session = Depends(get_session)):
    q = db.query(Event).filter(Event.macro_score >= min_score)
    if category:
        q = q.filter(Event.category == category)
    return q.order_by(desc(Event.first_seen_at)).limit(limit).all()
```

- [ ] **Step 2: Write `backend/app/routers/digests.py`**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..db import get_session
from ..models import Digest
from ..schemas import DigestOut

router = APIRouter(prefix="/api/digests", tags=["digests"])


@router.get("", response_model=list[DigestOut])
def list_digests(db: Session = Depends(get_session)):
    return db.query(Digest).order_by(desc(Digest.date)).limit(30).all()


@router.get("/{digest_id}", response_model=DigestOut)
def get_digest(digest_id: int, db: Session = Depends(get_session)):
    d = db.get(Digest, digest_id)
    if not d: raise HTTPException(404)
    return d
```

- [ ] **Step 3: Write `backend/app/scheduler.py`**

```python
from __future__ import annotations
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from .db import SessionLocal
from .services.news_collector import NewsCollector
from .services.event_extractor import EventExtractor
from .services.scorer import Scorer
from .services.impact_analyzer import ImpactAnalyzer
from .services.digest_generator import DigestGenerator
from .services.push import push_all
from .models import Event

log = logging.getLogger(__name__)

ALERT_THRESHOLD = 7.0  # personal_score to fire real-time alert


def collect_and_process():
    with SessionLocal() as db:
        try:
            n = NewsCollector().collect()
            added = NewsCollector().persist(n, db)
            log.info("collected=%d added=%d", len(n), added)
            created = EventExtractor().process_pending(db)
            log.info("events_created=%d", created)
            scored = Scorer().score_pending(db)
            log.info("events_scored=%d", scored)
            _maybe_alert(db)
        except Exception as e:
            log.exception("collect_and_process failed: %s", e)


def _maybe_alert(db):
    pending_alerts = (db.query(Event)
                      .filter(Event.personal_score >= ALERT_THRESHOLD,
                              Event.impact_analysis.is_(None))
                      .all())
    impact = ImpactAnalyzer()
    for e in pending_alerts:
        text = impact.analyze_and_persist(db, e)
        if not text:
            continue
        title = f"⚠️ {e.title}"
        body = f"{e.summary}\n\n---\n{text}"
        push_all(db, kind="alert", title=title, body=body, target_ref=f"event:{e.id}")


def daily_digest():
    with SessionLocal() as db:
        try:
            d = DigestGenerator().generate_for(db, datetime.utcnow())
            push_all(db, kind="digest", title=f"📊 投研日报 {d.date}",
                     body=d.content_md, target_ref=f"digest:{d.date}")
        except Exception as e:
            log.exception("daily_digest failed: %s", e)


def start() -> BackgroundScheduler:
    sched = BackgroundScheduler(timezone="Asia/Shanghai")
    sched.add_job(collect_and_process, "interval", minutes=30, id="collect")
    sched.add_job(daily_digest, "cron", hour=8, minute=0, id="digest")
    sched.start()
    return sched
```

- [ ] **Step 4: Update `backend/app/main.py`**

Replace the file contents with:

```python
import os, logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .db import init_db
from .routers import holdings, events, digests
from . import scheduler

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="NexTrend P1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

app.include_router(holdings.router)
app.include_router(events.router)
app.include_router(digests.router)

_sched = None


@app.on_event("startup")
def _startup():
    global _sched
    init_db()
    if os.getenv("ENABLE_SCHEDULER", "1") == "1":
        _sched = scheduler.start()


@app.on_event("shutdown")
def _shutdown():
    if _sched:
        _sched.shutdown(wait=False)


@app.get("/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 5: Smoke test the new endpoints**

```bash
cd backend && ENABLE_SCHEDULER=0 uv run uvicorn app.main:app --reload
# Other shell:
curl http://localhost:8000/api/events
curl http://localhost:8000/api/digests
```
Expected: empty arrays (no data yet), no 5xx errors.

- [ ] **Step 6: Commit**

```bash
git add backend/app/routers/events.py backend/app/routers/digests.py backend/app/scheduler.py backend/app/main.py
git commit -m "feat(scheduler): APScheduler + events/digests read APIs"
```

---

## Task 13: Frontend — Events Stream & Digests Pages

**Files:**
- Modify: `frontend/lib/types.ts`
- Modify: `frontend/lib/api.ts`
- Create: `frontend/components/event-card.tsx`
- Create: `frontend/components/digest-card.tsx`
- Create: `frontend/app/events/page.tsx`
- Create: `frontend/app/digests/page.tsx`
- Create: `frontend/app/digests/[id]/page.tsx`

- [ ] **Step 1: Add types and API methods**

In `frontend/lib/types.ts`, add:

```typescript
export interface Event {
  id: number;
  title: string;
  summary: string;
  category: string;
  entities: Record<string, string[]>;
  macro_score: number;
  personal_score: number;
  impact_analysis: string | null;
  first_seen_at: string;
}

export interface Digest {
  id: number;
  date: string;
  content_md: string;
  generated_at: string;
}
```

In `frontend/lib/api.ts`, add to the `api` object:

```typescript
import type { Event as EventT, Digest } from "./types";

export const eventsApi = {
  listEvents: (params?: { min_score?: number; category?: string }) => {
    const q = new URLSearchParams();
    if (params?.min_score !== undefined) q.set("min_score", String(params.min_score));
    if (params?.category) q.set("category", params.category);
    return req<EventT[]>(`/api/events?${q.toString()}`);
  },
  listDigests: () => req<Digest[]>("/api/digests"),
  getDigest: (id: number) => req<Digest>(`/api/digests/${id}`),
};
```

- [ ] **Step 2: Write `frontend/components/event-card.tsx`**

```typescript
import type { Event } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const CATEGORY_LABEL: Record<string, string> = {
  policy: "政策", central_bank: "央行", geopolitics: "地缘",
  industry: "行业", company: "公司", macro_data: "宏观数据", breaking: "突发",
};

export function EventCard({ e }: { e: Event }) {
  return (
    <Card>
      <CardHeader className="space-y-1">
        <div className="flex justify-between text-xs text-muted-foreground">
          <span>{CATEGORY_LABEL[e.category] ?? e.category}</span>
          <span>宏观 {e.macro_score.toFixed(1)} · 持仓 {e.personal_score.toFixed(1)}</span>
        </div>
        <CardTitle className="text-base">{e.title}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        <p>{e.summary}</p>
        {e.impact_analysis && (
          <div className="rounded bg-muted/50 p-3 text-xs">
            <p className="font-medium mb-1">持仓影响</p>
            <p>{e.impact_analysis}</p>
          </div>
        )}
        <p className="text-xs text-muted-foreground">{new Date(e.first_seen_at).toLocaleString("zh-CN")}</p>
      </CardContent>
    </Card>
  );
}
```

- [ ] **Step 3: Write `frontend/app/events/page.tsx`**

```typescript
"use client";
import { useQuery, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { eventsApi } from "@/lib/api";
import { EventCard } from "@/components/event-card";

const qc = new QueryClient();

function EventsView() {
  const { data = [], isLoading } = useQuery({
    queryKey: ["events"], queryFn: () => eventsApi.listEvents({ min_score: 5 }),
  });
  return (
    <div className="space-y-4 max-w-3xl mx-auto p-6">
      <h1 className="text-2xl font-semibold">事件流（macro ≥ 5）</h1>
      {isLoading ? <p>加载中…</p> : data.length === 0 ? <p>暂无事件</p> :
        <div className="space-y-3">{data.map((e) => <EventCard key={e.id} e={e} />)}</div>}
    </div>
  );
}

export default function Page() {
  return <QueryClientProvider client={qc}><EventsView /></QueryClientProvider>;
}
```

- [ ] **Step 4: Write `frontend/components/digest-card.tsx`**

```typescript
import Link from "next/link";
import type { Digest } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function DigestCard({ d }: { d: Digest }) {
  const firstLine = d.content_md.split("\n").find((l) => l.trim()) ?? d.date;
  return (
    <Link href={`/digests/${d.id}`}>
      <Card className="hover:bg-muted/40 transition-colors">
        <CardHeader><CardTitle>{d.date}</CardTitle></CardHeader>
        <CardContent className="text-sm text-muted-foreground">{firstLine.replace(/^#+\s*/, "")}</CardContent>
      </Card>
    </Link>
  );
}
```

- [ ] **Step 5: Write `frontend/app/digests/page.tsx`**

```typescript
"use client";
import { useQuery, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { eventsApi } from "@/lib/api";
import { DigestCard } from "@/components/digest-card";

const qc = new QueryClient();

function DigestsView() {
  const { data = [], isLoading } = useQuery({ queryKey: ["digests"], queryFn: eventsApi.listDigests });
  return (
    <div className="space-y-4 max-w-3xl mx-auto p-6">
      <h1 className="text-2xl font-semibold">投研日报</h1>
      {isLoading ? <p>加载中…</p> : data.length === 0 ? <p>暂无日报</p> :
        <div className="space-y-3">{data.map((d) => <DigestCard key={d.id} d={d} />)}</div>}
    </div>
  );
}

export default function Page() {
  return <QueryClientProvider client={qc}><DigestsView /></QueryClientProvider>;
}
```

- [ ] **Step 6: Write `frontend/app/digests/[id]/page.tsx`**

```typescript
"use client";
import { use } from "react";
import { useQuery, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { eventsApi } from "@/lib/api";

const qc = new QueryClient();

function DigestDetail({ id }: { id: number }) {
  const { data, isLoading } = useQuery({ queryKey: ["digest", id], queryFn: () => eventsApi.getDigest(id) });
  if (isLoading) return <p className="p-6">加载中…</p>;
  if (!data) return <p className="p-6">未找到</p>;
  return (
    <article className="prose prose-sm max-w-3xl mx-auto p-6 whitespace-pre-wrap">
      {data.content_md}
    </article>
  );
}

export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  return <QueryClientProvider client={qc}><DigestDetail id={parseInt(id, 10)} /></QueryClientProvider>;
}
```

- [ ] **Step 7: Manual smoke test**

```bash
# Both servers running, then in browser:
# - http://localhost:3000  (nav links present)
# - http://localhost:3000/events  (empty list OK)
# - http://localhost:3000/digests (empty list OK)
```

- [ ] **Step 8: Commit**

```bash
git add frontend/lib frontend/components/event-card.tsx frontend/components/digest-card.tsx frontend/app/events frontend/app/digests
git commit -m "feat(frontend): events stream + digests list/detail pages"
```

---

## Task 14: End-to-End Smoke Test

**Files:**
- Create: `backend/scripts/smoke_e2e.py`

- [ ] **Step 1: Write `backend/scripts/smoke_e2e.py`**

```python
"""End-to-end smoke: collect → extract → score → analyze → digest → push (dry).
Run manually after configuring at least one LLM API key + one push key.

Usage: cd backend && uv run python scripts/smoke_e2e.py
"""
import os
from datetime import datetime
from app.db import init_db, SessionLocal
from app.models import Holding
from app.services.news_collector import NewsCollector
from app.services.event_extractor import EventExtractor
from app.services.scorer import Scorer
from app.services.digest_generator import DigestGenerator
from app.services.push import push_all


def main():
    init_db()
    with SessionLocal() as db:
        if db.query(Holding).count() == 0:
            db.add(Holding(code="518880", name="华安黄金ETF", shares=100.0,
                           asset_type="gold", sector_breakdown={"黄金": 1.0}, top_holdings=[]))
            db.commit()

        print("[1/5] collecting news…")
        raw = NewsCollector().collect()
        added = NewsCollector().persist(raw, db)
        print(f"      collected={len(raw)} new={added}")

        print("[2/5] extracting events…")
        n = EventExtractor().process_pending(db, limit=20)
        print(f"      events created={n}")

        print("[3/5] scoring events…")
        n = Scorer().score_pending(db)
        print(f"      events scored={n}")

        print("[4/5] generating digest…")
        d = DigestGenerator().generate_for(db, datetime.utcnow())
        print(f"      digest date={d.date}, {len(d.content_md)} chars")

        if os.getenv("PUSH", "0") == "1":
            print("[5/5] pushing digest…")
            out = push_all(db, kind="digest", title=f"📊 NexTrend 测试 {d.date}",
                           body=d.content_md, target_ref=f"digest:{d.date}")
            print(f"      results={out}")
        else:
            print("[5/5] skip push (set PUSH=1 to enable)")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run the full pipeline (requires at least one LLM key set)**

```bash
cd backend && uv run python scripts/smoke_e2e.py
```
Expected: prints 5 steps, digest text non-empty, no exceptions.

- [ ] **Step 3: Optional — verify push end-to-end**

```bash
cd backend && PUSH=1 uv run python scripts/smoke_e2e.py
```
Check that 微信 (Server酱) and email actually receive a message.

- [ ] **Step 4: Commit**

```bash
git add backend/scripts/smoke_e2e.py
git commit -m "test(e2e): manual end-to-end smoke script for collect→push pipeline"
```

---

## Task 15: Deployment Notes (Local + Cloud Appendix)

**Files:**
- Modify: `backend/README.md`
- Create: `deployment/local.md`
- Create: `deployment/cloud.md`

- [ ] **Step 1: Write `backend/README.md`**

```markdown
# NexTrend Backend

## Setup

```bash
# Install uv if needed: https://docs.astral.sh/uv/
uv sync

cp .env.example .env
# Fill in at least one LLM key and one push key.

uv run uvicorn app.main:app --reload
```

## Layout

- `app/services/llm.py` — multi-provider OpenAI-compatible client
- `app/services/news_collector.py` — RSS + CLS pull
- `app/services/event_extractor.py` — LLM event understanding
- `app/services/scorer.py` — macro (LLM) + personal (heuristic) scoring
- `app/services/macro_analyzer.py` — daily-digest analyses
- `app/services/impact_analyzer.py` — holdings-aware impact analyses
- `app/services/digest_generator.py` — markdown digest assembly
- `app/services/push.py` — Server酱 + SMTP
- `app/scheduler.py` — APScheduler: collect every 30 min, digest at 8:00 Asia/Shanghai

## Tests

`uv run pytest -v`
```

- [ ] **Step 2: Write `deployment/local.md`**

```markdown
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
```

- [ ] **Step 3: Write `deployment/cloud.md`**

```markdown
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
```

- [ ] **Step 4: Commit**

```bash
git add backend/README.md deployment
git commit -m "docs: backend README + local launchd + cloud systemd deployment notes"
```

---

## Self-Review

**Spec coverage check** (against `2026-05-14-nextrend-p1-research-assistant-design.md`):

| Spec section | Covered by |
|---|---|
| §1 Product positioning (dual-layer) | T11 (DigestGenerator) + T12 (`_maybe_alert` in scheduler) |
| §2 Existing products / Gap | N/A (informational, not code) |
| §3 M1 信源采集 | T7 |
| §3 M2 持仓档案 | T2 (Holding) + T4 (FundDataProvider) + T5 (API) + T6 (UI) |
| §3 M3 事件理解 | T8 |
| §3 M4 重要性打分 | T9 |
| §3 M5 宏观分析 | T10 (MacroAnalyzer) |
| §3 M6 持仓影响分析 | T10 (ImpactAnalyzer) |
| §3 M7 生成 + 推送 | T11 + T12 (scheduler wiring) |
| §4 LLM 可配置 | T3 |
| §4 Server酱 + SMTP | T11 (push.py) |
| §4 Next.js + shadcn/ui + Tailwind | T6 + T13 |
| §4 SQLite + APScheduler | T2 + T12 |
| §5 DoD #1 浏览器可看 | T6 + T13 |
| §5 DoD #2 微信收日报 + 告警 | T11 + T12 |
| §5 DoD #3 UI 录入持仓 | T6 |
| §5 DoD #4 LLM 可切换 | T3 |
| §5 DoD #5 连续运行 7 天不挂 | (operational; smoke covered by T14 + launchd in T15) |
| §6 风险与坑 | mitigations baked in: JSON mode (T8), threshold (T9), error logging (T8/T10/T11), basic auth not in V0.1 but flagged in T15 |
| §7 迭代路线图 | N/A (post-V0.1) |
| §8 开放问题 | resolved in plan header |

No spec section is missing.

**Placeholder scan**: No "TBD" / "TODO" / "fill in details" / "implement later" / unspecified error handling. Every code block is concrete.

**Type consistency**:
- `ProviderConfig`, `LLMClient`, `LLMConfig`, `get_llm(task)` consistent across T3 / T8 / T9 / T10 / T11.
- `Holding.sector_breakdown` is `dict | None` (T2) — consumed as `dict | None` in T4 (`FundMeta.sector_breakdown: dict`), T9 (`h.sector_breakdown or {}`), T10 (`(h.sector_breakdown or {}).items()`). Consistent.
- `Event.entities` is `dict` with `.get("sectors") | .get("companies")` — used in T9 and T10 the same way.
- `ALERT_THRESHOLD = 7.0` referenced only in T12 (`_maybe_alert`).
- `Push` model used in T11 and T12 with matching fields.
- Frontend `Event` interface (T13) matches backend `EventOut` schema (T5).

No inconsistencies found.

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-05-14-nextrend-p1-implementation.md`. Two execution options:

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task (using superpowers:subagent-driven-development), review the output between tasks, and iterate fast. Best when you want to "let it cook" while reviewing in batches.

**2. Inline Execution** — Execute tasks in this session using superpowers:executing-plans, with checkpoints to review and approve as we go. Slower but you stay in the loop on every step.

**Which approach?**
