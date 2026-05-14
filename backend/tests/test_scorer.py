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
