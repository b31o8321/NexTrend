from unittest.mock import MagicMock
from datetime import datetime
from app.services.event_extractor import EventExtractor, ExtractedEvent, _similar
from app.models import NewsItem


def test_similar_token_jaccard():
    assert _similar("央行宣布降准", "央行降准消息")
    assert not _similar("特朗普访华", "贵州茅台分红")


def test_extract_parses_llm_json():
    llm = MagicMock()
    llm.chat.return_value = (
        '{"category":"central_bank","title":"央行降准","summary":"央行宣布降准0.5%",'
        '"entities":{"countries":["中国"],"sectors":["银行"],"companies":[]}}'
    )
    out = EventExtractor(llm).extract("央行降准", "...")
    assert isinstance(out, ExtractedEvent)
    assert out.category == "central_bank"
    assert out.entities["sectors"] == ["银行"]


def test_noise_returns_none():
    llm = MagicMock()
    llm.chat.return_value = '{"category":"noise","title":"x","summary":"x","entities":{}}'
    assert EventExtractor(llm).extract("xx", "yy") is None


def test_process_pending_dedupes(db_session):
    db_session.add_all([
        NewsItem(url="u1", source="cls", title="央行降准", content="cnt",
                 published_at=datetime.utcnow()),
        NewsItem(url="u2", source="cls", title="央行降准消息", content="cnt2",
                 published_at=datetime.utcnow()),
    ])
    db_session.commit()

    llm = MagicMock()
    llm.chat.side_effect = [
        '{"category":"central_bank","title":"央行降准","summary":"...","entities":{}}',
        '{"category":"central_bank","title":"央行降准消息","summary":"...","entities":{}}',
    ]
    created = EventExtractor(llm).process_pending(db_session)
    assert created == 1  # 2nd item merged into 1st event
