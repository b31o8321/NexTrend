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
