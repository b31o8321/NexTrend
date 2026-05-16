from datetime import datetime, timedelta
from unittest.mock import MagicMock
from app.services.digest_generator import DigestGenerator
from app.models import Event


def _stub_summary_llm():
    m = MagicMock()
    m.chat.return_value = "今日地缘紧张，建议关注黄金。"
    return m


def test_generate_filters_low_scores(db_session):
    now = datetime.utcnow() - timedelta(hours=2)
    db_session.add_all([
        Event(title="高分事件", summary="s", category="policy", macro_score=8.0, first_seen_at=now),
        Event(title="低分事件", summary="s", category="policy", macro_score=4.0, first_seen_at=now),
    ])
    db_session.commit()
    macro = MagicMock(); macro.analyze.return_value = "分析"
    d = DigestGenerator(macro, summary_llm=_stub_summary_llm()).generate_for(db_session, datetime.utcnow())
    assert "低分事件" not in d.content_md


def test_generate_idempotent(db_session):
    macro = MagicMock(); macro.analyze.return_value = ""
    g = DigestGenerator(macro, summary_llm=_stub_summary_llm())
    d1 = g.generate_for(db_session, datetime.utcnow())
    d2 = g.generate_for(db_session, datetime.utcnow())
    assert d1.id == d2.id
