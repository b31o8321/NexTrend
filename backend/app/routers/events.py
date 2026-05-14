from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..db import get_session
from ..models import Event
from ..schemas import EventOut

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventOut])
def list_events(limit: int = Query(50, ge=1, le=200),
                min_score: float = Query(0.0, ge=0.0, le=10.0),
                category: str | None = None,
                db: Session = Depends(get_session)):
    q = db.query(Event).filter(Event.macro_score >= min_score)
    if category:
        q = q.filter(Event.category == category)
    return q.order_by(desc(Event.first_seen_at)).limit(limit).all()
