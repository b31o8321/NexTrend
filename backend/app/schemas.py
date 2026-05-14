from __future__ import annotations
from datetime import datetime
from pydantic import BaseModel, Field


class HoldingIn(BaseModel):
    code: str = Field(..., min_length=4, max_length=16)
    shares: float = 0.0
    cost_price: float | None = None


class HoldingOut(BaseModel):
    id: int
    code: str
    name: str
    shares: float
    cost_price: float | None
    asset_type: str
    sector_breakdown: dict | None
    top_holdings: list[str] | None
    last_synced_at: datetime | None

    class Config:
        from_attributes = True


class EventOut(BaseModel):
    id: int
    title: str
    summary: str
    category: str
    entities: dict
    macro_score: float
    personal_score: float
    impact_analysis: str | None
    first_seen_at: datetime

    class Config:
        from_attributes = True


class DigestOut(BaseModel):
    id: int
    date: str
    content_md: str
    generated_at: datetime

    class Config:
        from_attributes = True
