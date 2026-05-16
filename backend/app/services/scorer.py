from __future__ import annotations
import json, logging
from datetime import datetime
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
        from datetime import timedelta
        cutoff = datetime.utcnow() - timedelta(days=2)
        pending = (db.query(Event)
                   .filter(Event.macro_score == 0,
                           Event.first_seen_at >= cutoff,
                           Event.category != 'noise')
                   .all())
        holdings = db.query(Holding).all()
        for e in pending:
            self.score_event(e, holdings)
        db.commit()
        return len(pending)
