from __future__ import annotations
from datetime import datetime
from sqlalchemy import String, Float, Integer, DateTime, Text, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


class Holding(Base):
    __tablename__ = "holdings"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)  # 基金/ETF 代码
    name: Mapped[str] = mapped_column(String(128))
    shares: Mapped[float] = mapped_column(Float, default=0.0)
    cost_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    asset_type: Mapped[str] = mapped_column(String(16), default="fund")  # fund/etf/gold
    sector_breakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # {"半导体": 0.32, ...}
    top_holdings: Mapped[list | None] = mapped_column(JSON, nullable=True)      # ["600519", ...]
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class NewsItem(Base):
    __tablename__ = "news_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(String(512), unique=True, index=True)
    source: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(512))
    content: Mapped[str] = mapped_column(Text)
    published_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    event_id: Mapped[int | None] = mapped_column(ForeignKey("events.id"), nullable=True)


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(256))
    summary: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(32), index=True)   # policy/central_bank/geopolitics/industry/company/macro_data/breaking
    entities: Mapped[dict] = mapped_column(JSON, default=dict)      # {countries, sectors, companies}
    macro_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-10
    personal_score: Mapped[float] = mapped_column(Float, default=0.0)
    impact_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    news_items: Mapped[list[NewsItem]] = relationship(backref="event")


class Digest(Base):
    __tablename__ = "digests"
    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[str] = mapped_column(String(10), unique=True, index=True)  # YYYY-MM-DD
    content_md: Mapped[str] = mapped_column(Text)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Push(Base):
    __tablename__ = "pushes"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))   # digest/alert
    channel: Mapped[str] = mapped_column(String(16))  # serverchan/email
    target_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)  # digest:YYYY-MM-DD or event:id
    title: Mapped[str] = mapped_column(String(256))
    body: Mapped[str] = mapped_column(Text)
    success: Mapped[bool] = mapped_column(default=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
