"""Service layer for taking and settling arb opportunities."""

from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from models import Promo, TakenOpportunity


def take_opportunity(db: Session, data: dict) -> TakenOpportunity:
    """Create a TakenOpportunity record and mark associated promos as used.

    ``data`` is the full opportunity dict from the frontend plus budget/stake info.
    """
    promo_a_id = data.get("promo_a_id")
    promo_b_id = data.get("promo_b_id")

    # Validate and mark promos
    for pid in [promo_a_id, promo_b_id]:
        if pid is not None:
            promo = db.query(Promo).filter(Promo.id == pid).first()
            if not promo:
                raise HTTPException(status_code=404, detail=f"Promo {pid} not found")
            if promo.used_at is not None:
                raise HTTPException(status_code=400, detail=f"Promo {pid} is already used")
            promo.used_at = datetime.utcnow()

    taken = TakenOpportunity(
        arb_type=data["arb_type"],
        sport=data["sport"],
        event=data["event"],
        commence_time=data.get("commence_time"),
        market=data.get("market"),
        book_a=data["book_a"],
        book_a_name=data["book_a_name"],
        book_b=data["book_b"],
        book_b_name=data["book_b_name"],
        side_a=data["side_a"],
        side_b=data["side_b"],
        original_odds_a=data["original_odds_a"],
        original_odds_b=data["original_odds_b"],
        effective_odds_a=data["effective_odds_a"],
        effective_odds_b=data["effective_odds_b"],
        profit_pct=data["profit_pct"],
        stake_a=data["stake_a"],
        stake_b=data["stake_b"],
        total_budget=data["total_budget"],
        expected_profit=data["expected_profit"],
        promo_a_id=promo_a_id,
        promo_b_id=promo_b_id,
    )
    db.add(taken)
    db.commit()
    db.refresh(taken)
    return taken


def list_taken(db: Session, status: str | None = None) -> list[TakenOpportunity]:
    q = db.query(TakenOpportunity)
    if status == "live":
        q = q.filter(TakenOpportunity.settled_at.is_(None))
    elif status == "settled":
        q = q.filter(TakenOpportunity.settled_at.isnot(None))
    return q.order_by(TakenOpportunity.taken_at.desc()).all()


def settle_opportunity(db: Session, taken_id: int, actual_profit: float) -> TakenOpportunity:
    taken = db.query(TakenOpportunity).filter(TakenOpportunity.id == taken_id).first()
    if not taken:
        raise HTTPException(status_code=404, detail="Taken opportunity not found")
    if taken.settled_at is not None:
        raise HTTPException(status_code=400, detail="Already settled")
    taken.settled_at = datetime.utcnow()
    taken.actual_profit = actual_profit
    db.commit()
    db.refresh(taken)
    return taken


def taken_to_dict(taken: TakenOpportunity) -> dict:
    return {
        "id": taken.id,
        "taken_at": taken.taken_at.isoformat() if taken.taken_at else None,
        "arb_type": taken.arb_type,
        "sport": taken.sport,
        "event": taken.event,
        "commence_time": taken.commence_time,
        "market": taken.market,
        "book_a": taken.book_a,
        "book_a_name": taken.book_a_name,
        "book_b": taken.book_b,
        "book_b_name": taken.book_b_name,
        "side_a": taken.side_a,
        "side_b": taken.side_b,
        "original_odds_a": taken.original_odds_a,
        "original_odds_b": taken.original_odds_b,
        "effective_odds_a": taken.effective_odds_a,
        "effective_odds_b": taken.effective_odds_b,
        "profit_pct": taken.profit_pct,
        "stake_a": taken.stake_a,
        "stake_b": taken.stake_b,
        "total_budget": taken.total_budget,
        "expected_profit": taken.expected_profit,
        "promo_a_id": taken.promo_a_id,
        "promo_b_id": taken.promo_b_id,
        "settled_at": taken.settled_at.isoformat() if taken.settled_at else None,
        "actual_profit": taken.actual_profit,
        "status": "settled" if taken.settled_at else "live",
    }
