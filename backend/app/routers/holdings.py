from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db import get_session
from ..models import Holding
from ..schemas import HoldingIn, HoldingOut
from ..services.fund_data import AkshareFundProvider, FundDataProvider

router = APIRouter(prefix="/api/holdings", tags=["holdings"])
_provider: FundDataProvider = AkshareFundProvider()


def set_provider(p: FundDataProvider) -> None:
    global _provider
    _provider = p


@router.get("", response_model=list[HoldingOut])
def list_holdings(db: Session = Depends(get_session)):
    return db.query(Holding).order_by(Holding.id).all()


@router.post("", response_model=HoldingOut)
def create_holding(payload: HoldingIn, db: Session = Depends(get_session)):
    if db.query(Holding).filter(Holding.code == payload.code).first():
        raise HTTPException(409, detail="holding with this code already exists")
    meta = _provider.fetch(payload.code)
    h = Holding(
        code=payload.code, name=meta.name, shares=payload.shares,
        cost_price=payload.cost_price, asset_type=meta.asset_type,
        sector_breakdown=meta.sector_breakdown, top_holdings=meta.top_holdings,
        last_synced_at=datetime.utcnow(),
    )
    db.add(h); db.commit(); db.refresh(h)
    return h


@router.delete("/{holding_id}")
def delete_holding(holding_id: int, db: Session = Depends(get_session)):
    h = db.get(Holding, holding_id)
    if not h:
        raise HTTPException(404)
    db.delete(h); db.commit()
    return {"ok": True}


@router.post("/{holding_id}/resync", response_model=HoldingOut)
def resync_holding(holding_id: int, db: Session = Depends(get_session)):
    h = db.get(Holding, holding_id)
    if not h:
        raise HTTPException(404)
    meta = _provider.fetch(h.code)
    h.name = meta.name
    h.asset_type = meta.asset_type
    h.sector_breakdown = meta.sector_breakdown
    h.top_holdings = meta.top_holdings
    h.last_synced_at = datetime.utcnow()
    db.commit(); db.refresh(h)
    return h
