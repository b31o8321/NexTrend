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

**严格约束**：
- 你的分析**只能引用「持仓」段落里出现过的代码和名称**，禁止提及其他标的或编造名字
- 如果事件实际与持仓清单中任何标的都无关，输出空字符串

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
