from datetime import datetime, timedelta
from unittest.mock import MagicMock
from app.services.digest_generator import DigestGenerator
from app.models import Event


def test_generate_filters_low_scores(db_session):
    now = datetime.utcnow() - timedelta(hours=2)
    db_session.add_all([
        Event(title="高分", summary="s", category="policy", macro_score=8.0, first_seen_at=now),
        Event(title="低分", summary="s", category="policy", macro_score=4.0, first_seen_at=now),
    ])
    db_session.commit()
    macro = MagicMock(); macro.analyze.return_value = "分析"
    d = DigestGenerator(macro).generate_for(db_session, datetime.utcnow())
    assert "高分" in d.content_md
    assert "低分" not in d.content_md


def test_generate_idempotent(db_session):
    macro = MagicMock(); macro.analyze.return_value = ""
    g = DigestGenerator(macro)
    d1 = g.generate_for(db_session, datetime.utcnow())
    d2 = g.generate_for(db_session, datetime.utcnow())
    assert d1.id == d2.id  # same day -> same row
