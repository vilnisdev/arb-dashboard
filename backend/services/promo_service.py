from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from config import BOOKMAKERS
from models import Promo

VALID_PROMO_TYPES = {"boost_pct", "free_bet"}


def list_promos(db: Session, user: str | None = None, book: str | None = None) -> list[Promo]:
    q = db.query(Promo)
    if user:
        q = q.filter(Promo.user_name == user)
    if book:
        q = q.filter(Promo.book == book)
    return q.order_by(Promo.created_at.desc()).all()


def list_active_promos(db: Session) -> list[Promo]:
    now = datetime.utcnow()
    return (
        db.query(Promo)
        .filter(Promo.boost_pct.isnot(None))
        .filter((Promo.expiry_date.is_(None)) | (Promo.expiry_date > now))
        .filter(Promo.used_at.is_(None))
        .order_by(Promo.created_at.desc())
        .all()
    )


def create_promo(db: Session, data: dict) -> Promo:
    user_name = (data.get("user_name") or "").strip() or None

    book = (data.get("book") or "").strip()
    if book not in BOOKMAKERS:
        raise HTTPException(status_code=400, detail=f"book must be one of: {', '.join(BOOKMAKERS.keys())}")

    promo_type = (data.get("promo_type") or "").strip()
    if promo_type not in VALID_PROMO_TYPES:
        raise HTTPException(status_code=400, detail=f"promo_type must be one of: {', '.join(VALID_PROMO_TYPES)}")

    boost_pct = None
    free_bet_amount = None

    if promo_type == "boost_pct":
        boost_pct = data.get("boost_pct")
        if not boost_pct or float(boost_pct) <= 0:
            raise HTTPException(status_code=400, detail="boost_pct must be > 0 for boost_pct type")
        boost_pct = float(boost_pct)
    else:
        free_bet_amount = data.get("free_bet_amount")
        if not free_bet_amount or float(free_bet_amount) <= 0:
            raise HTTPException(status_code=400, detail="free_bet_amount must be > 0 for free_bet type")
        free_bet_amount = float(free_bet_amount)

    expiry_date = None
    if data.get("expiry_date"):
        try:
            expiry_date = datetime.fromisoformat(data["expiry_date"])
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="expiry_date must be a valid ISO date string")

    max_bet = float(data["max_bet"]) if data.get("max_bet") else None

    promo = Promo(
        user_name=user_name,
        book=book,
        promo_type=promo_type,
        boost_pct=boost_pct,
        free_bet_amount=free_bet_amount,
        sport_restriction=data.get("sport_restriction") or None,
        market_restriction=data.get("market_restriction") or None,
        max_bet=max_bet,
        expiry_date=expiry_date,
        notes=data.get("notes") or None,
    )
    db.add(promo)
    db.commit()
    db.refresh(promo)
    return promo


def delete_promo(db: Session, promo_id: int) -> None:
    promo = db.query(Promo).filter(Promo.id == promo_id).first()
    if not promo:
        raise HTTPException(status_code=404, detail="Promo not found")
    db.delete(promo)
    db.commit()


def promo_to_dict(promo: Promo) -> dict:
    return {
        "id": promo.id,
        "user_name": promo.user_name,
        "book": promo.book,
        "promo_type": promo.promo_type,
        "boost_pct": promo.boost_pct,
        "free_bet_amount": promo.free_bet_amount,
        "sport_restriction": promo.sport_restriction,
        "market_restriction": promo.market_restriction,
        "max_bet": promo.max_bet,
        "expiry_date": promo.expiry_date.isoformat() if promo.expiry_date else None,
        "created_at": promo.created_at.isoformat() if promo.created_at else None,
        "notes": promo.notes,
        "used_at": promo.used_at.isoformat() if promo.used_at else None,
    }
