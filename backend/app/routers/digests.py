from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..db import get_session
from ..models import Digest
from ..schemas import DigestOut

router = APIRouter(prefix="/api/digests", tags=["digests"])


@router.get("", response_model=list[DigestOut])
def list_digests(db: Session = Depends(get_session)):
    return db.query(Digest).order_by(desc(Digest.date)).limit(30).all()


@router.get("/{digest_id}", response_model=DigestOut)
def get_digest(digest_id: int, db: Session = Depends(get_session)):
    d = db.get(Digest, digest_id)
    if not d: raise HTTPException(404)
    return d
