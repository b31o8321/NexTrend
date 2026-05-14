from app.models import Holding, Event, NewsItem
from datetime import datetime

def test_holding_create(db_session):
    h = Holding(code="510300", name="沪深300ETF", shares=1000.0, asset_type="etf")
    db_session.add(h); db_session.commit()
    assert db_session.query(Holding).count() == 1

def test_event_with_news_items(db_session):
    e = Event(title="特朗普访华", summary="...", category="geopolitics")
    db_session.add(e); db_session.commit()
    n = NewsItem(url="http://x/1", source="cls", title="t", content="c",
                 published_at=datetime.utcnow(), event_id=e.id)
    db_session.add(n); db_session.commit()
    assert len(e.news_items) == 1
