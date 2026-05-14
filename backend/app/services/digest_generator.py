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
