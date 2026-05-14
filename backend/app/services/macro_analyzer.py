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
