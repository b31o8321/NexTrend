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
        noise_event = None  # lazy sentinel — avoids re-processing noise on next run
        for n in pending:
            extracted = self.extract(n.title, n.content)
            if not extracted:
                # Link to a sentinel noise event so event_id.is_(None) filter won't pick it up again
                if noise_event is None:
                    noise_event = (db.query(Event)
                                   .filter(Event.category == 'noise', Event.title == '__noise__')
                                   .first())
                    if not noise_event:
                        noise_event = Event(title='__noise__', summary='', category='noise',
                                            first_seen_at=datetime.utcnow())
                        db.add(noise_event); db.flush()
                n.event_id = noise_event.id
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
