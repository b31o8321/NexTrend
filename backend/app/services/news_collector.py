from __future__ import annotations
import logging, hashlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import feedparser
import httpx
import yaml
from sqlalchemy.orm import Session
from ..models import NewsItem

log = logging.getLogger(__name__)


@dataclass
class RawNews:
    url: str
    source: str
    title: str
    content: str
    published_at: datetime


class NewsCollector:
    def __init__(self, sources_path: str | Path = "config/news_sources.yaml",
                 http_client: httpx.Client | None = None):
        with open(sources_path, "r", encoding="utf-8") as f:
            self.sources = yaml.safe_load(f)["sources"]
        self.http = http_client or httpx.Client(timeout=15.0)

    def collect(self) -> list[RawNews]:
        out: list[RawNews] = []
        for src in self.sources:
            try:
                if src["type"] == "rss":
                    out.extend(self._rss(src))
                elif src["type"] == "cls_api":
                    out.extend(self._cls(src))
            except Exception as e:
                log.warning("source %s failed: %s", src["name"], e)
        return out

    def persist(self, items: list[RawNews], db: Session) -> int:
        added = 0
        seen: set[str] = set()
        for it in items:
            if it.url in seen:
                continue
            existing = db.query(NewsItem).filter(NewsItem.url == it.url).first()
            if existing:
                continue
            seen.add(it.url)
            db.add(NewsItem(url=it.url, source=it.source, title=it.title,
                            content=it.content, published_at=it.published_at))
            added += 1
        db.commit()
        return added

    def _rss(self, src) -> list[RawNews]:
        feed = feedparser.parse(src["url"])
        results = []
        for entry in feed.entries:
            published = self._parse_dt(entry.get("published_parsed") or entry.get("updated_parsed"))
            results.append(RawNews(
                url=entry.get("link") or f"rss://{src['name']}/{hashlib.md5(entry.title.encode()).hexdigest()}",
                source=src["name"], title=entry.title,
                content=entry.get("summary", ""), published_at=published,
            ))
        return results

    def _cls(self, src) -> list[RawNews]:
        # CLS 7x24 — returns list of telegraph rolls under data.roll_data
        r = self.http.get(src["url"])
        r.raise_for_status()
        items = r.json().get("data", {}).get("roll_data", [])
        out = []
        for it in items:
            ts = datetime.fromtimestamp(it.get("ctime", 0))
            out.append(RawNews(
                url=f"https://www.cls.cn/detail/{it.get('id')}",
                source=src["name"], title=it.get("title") or it.get("content", "")[:64],
                content=it.get("content", ""), published_at=ts,
            ))
        return out

    @staticmethod
    def _parse_dt(struct_time) -> datetime:
        if struct_time is None:
            return datetime.utcnow()
        import time
        return datetime.fromtimestamp(time.mktime(struct_time))
