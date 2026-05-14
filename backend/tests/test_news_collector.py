from unittest.mock import patch, MagicMock
from datetime import datetime
from pathlib import Path
import httpx
from app.services.news_collector import NewsCollector, RawNews
from app.models import NewsItem

YAML = """
sources:
  - name: cls_7x24
    display: 财联社
    url: https://example.com/cls
    type: cls_api
    priority: primary
"""

def _yaml(tmp_path: Path) -> str:
    p = tmp_path / "ns.yaml"; p.write_text(YAML, encoding="utf-8"); return str(p)


def test_persist_dedupes_by_url(db_session, tmp_path):
    c = NewsCollector(_yaml(tmp_path))
    items = [
        RawNews(url="http://x/1", source="cls_7x24", title="t", content="c", published_at=datetime.utcnow()),
        RawNews(url="http://x/1", source="cls_7x24", title="t", content="c", published_at=datetime.utcnow()),
    ]
    assert c.persist(items, db_session) == 1
    assert c.persist(items, db_session) == 0
    assert db_session.query(NewsItem).count() == 1


def test_cls_parses_payload(tmp_path):
    fake_resp = MagicMock(spec=httpx.Response)
    fake_resp.raise_for_status = MagicMock()
    fake_resp.json.return_value = {"data": {"roll_data": [
        {"id": 123, "title": "央行降准", "content": "...", "ctime": 1715000000},
    ]}}
    http = MagicMock(); http.get.return_value = fake_resp
    c = NewsCollector(_yaml(tmp_path), http_client=http)
    items = c.collect()
    assert len(items) == 1
    assert items[0].title == "央行降准"
    assert items[0].url == "https://www.cls.cn/detail/123"
