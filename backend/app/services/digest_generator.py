from __future__ import annotations
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from sqlalchemy import asc
from ..models import Event, Digest, Holding, NewsItem
from .macro_analyzer import MacroAnalyzer
from .llm import LLMClient, get_llm

SHANGHAI = ZoneInfo("Asia/Shanghai")
UTC = ZoneInfo("UTC")

log = logging.getLogger(__name__)

MACRO_THRESHOLD = 6.0      # 单个事件入选阈值（重要性）
HIGH_PERSONAL = 5.0        # 标记为"持仓告警"的相关性阈值
TOP_N = 10                 # 日报包含的事件数上限

CATEGORY_LABEL = {
    "policy": "政策", "central_bank": "央行", "geopolitics": "地缘",
    "industry": "行业", "company": "公司", "macro_data": "宏观数据",
    "breaking": "突发",
}

SUMMARY_PROMPT = """你是一名投研助手。给定今日筛出的重要事件列表 + 用户持仓清单，写一段 100-180 字的「今日总结」。

要求：
- 1-2 句话概括今日市场主线（地缘？政策？行业突发？）
- 重点指出"对用户持仓"的整体方向判断（哪几个板块需要关注、利好还是利空、避险还是进攻）
- 不要逐条复述事件，只挑 2-3 件最关键的串成叙事
- 中文输出，不要 markdown，不要"以下是今日总结"这种废话开头

直接输出总结正文。"""


class DigestGenerator:
    def __init__(self, macro: MacroAnalyzer | None = None,
                 summary_llm: LLMClient | None = None):
        self.macro = macro or MacroAnalyzer()
        self._summary_llm = summary_llm  # lazy — only fetched when actually summarizing

    @property
    def summary_llm(self) -> LLMClient:
        if self._summary_llm is None:
            self._summary_llm = get_llm("daily_report")
        return self._summary_llm

    def generate_for(self, db: Session, date: datetime) -> Digest:
        # Convert to Shanghai timezone to get the correct calendar day
        if date.tzinfo is None:
            date_sh = date.replace(tzinfo=UTC).astimezone(SHANGHAI)
        else:
            date_sh = date.astimezone(SHANGHAI)
        day = date_sh.strftime("%Y-%m-%d")

        existing = db.query(Digest).filter(Digest.date == day).first()
        if existing:
            return existing

        # Compute Shanghai calendar yesterday [00:00, 24:00) → naive UTC for DB query
        today_start_sh = date_sh.replace(hour=0, minute=0, second=0, microsecond=0)
        yesterday_start_sh = today_start_sh - timedelta(days=1)
        start_utc = yesterday_start_sh.astimezone(UTC).replace(tzinfo=None)
        end_utc = today_start_sh.astimezone(UTC).replace(tzinfo=None)

        # 入选：宏观重要 OR 持仓告警（避免漏掉高 personal_score 的关键事件），排除 noise
        events = (db.query(Event)
                  .filter(Event.first_seen_at >= start_utc, Event.first_seen_at < end_utc,
                          (Event.macro_score >= MACRO_THRESHOLD) | (Event.personal_score >= HIGH_PERSONAL),
                          Event.category != 'noise')
                  .order_by(Event.personal_score.desc(), Event.macro_score.desc())
                  .limit(TOP_N).all())

        holdings = db.query(Holding).all()
        summary = self._synthesize_summary(events, holdings) if events else ""
        md = self._render(day, summary, events, holdings)
        digest = Digest(date=day, content_md=md, generated_at=datetime.utcnow())
        db.add(digest); db.commit(); db.refresh(digest)
        return digest

    def _synthesize_summary(self, events: list[Event], holdings: list[Holding]) -> str:
        events_brief = "\n".join(
            f"- [{CATEGORY_LABEL.get(e.category, e.category)}] {e.title} (重要性 {e.macro_score:.1f}, 持仓相关 {e.personal_score:.1f})"
            for e in events
        )
        holdings_brief = "、".join(f"{h.name}({h.code})" for h in holdings) or "（暂无持仓）"
        try:
            return self.summary_llm.chat([
                {"role": "system", "content": SUMMARY_PROMPT},
                {"role": "user", "content": f"用户持仓：{holdings_brief}\n\n今日事件：\n{events_brief}"},
            ], temperature=0.4).strip()
        except Exception as e:
            log.warning("summary synthesis failed: %s", e)
            return ""

    @staticmethod
    def _source_url(db_or_event, event: Event | None = None) -> str | None:
        """Return the canonical source URL for an event (first linked NewsItem by published_at)."""
        if event is None:
            event = db_or_event
            news = event.news_items if hasattr(event, "news_items") else []
        else:
            news = (db_or_event.query(NewsItem)
                    .filter(NewsItem.event_id == event.id)
                    .order_by(asc(NewsItem.published_at)).all())
        if not news:
            return None
        return news[0].url

    def _render(self, day: str, summary: str, events: list[Event],
                holdings: list[Holding]) -> str:
        if not events:
            return f"# {day} 投研日报\n\n今日无值得关注的高分宏观事件。"

        # 头部 + 总结
        lines = [f"# {day} 投研日报", ""]
        if summary:
            lines += ["## 今日总结", "", summary, ""]

        # 持仓告警（personal_score 高的事件单独提出来）
        alerts = [e for e in events if e.personal_score >= HIGH_PERSONAL]
        if alerts:
            lines += ["## 🔴 持仓告警", ""]
            for e in alerts:
                src = self._source_url(e)
                lines += [f"**{e.title}** （持仓相关 {e.personal_score:.1f}）", "",
                          e.impact_analysis or e.summary, ""]
                if src:
                    lines += [f"🔗 [来源]({src})", ""]

        # 重要事件 (按 macro_score 排序，含 impact_analysis)
        non_alerts = [e for e in events if e.personal_score < HIGH_PERSONAL]
        if non_alerts:
            lines += ["## 📋 今日重要事件", ""]
            for i, e in enumerate(non_alerts, 1):
                cat = CATEGORY_LABEL.get(e.category, e.category)
                lines += [
                    f"### {i}. {e.title}",
                    f"_重要性 {e.macro_score:.1f} · 持仓相关 {e.personal_score:.1f} · {cat}_",
                    "",
                    f"**摘要**：{e.summary}",
                    "",
                ]
                impact = e.impact_analysis or self.macro.analyze(e)
                if impact:
                    lines += [f"**影响**：{impact}", ""]
                src = self._source_url(e)
                if src:
                    lines += [f"🔗 [来源]({src})", ""]
        return "\n".join(lines).rstrip() + "\n"
