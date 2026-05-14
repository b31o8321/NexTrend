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
