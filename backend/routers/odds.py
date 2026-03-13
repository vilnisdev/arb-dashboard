from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from config import ODDS_API_KEY
from database import get_db
from services.odds_service import fetch_odds, get_status, OddsServiceError

router = APIRouter(prefix="/api/odds", tags=["odds"])


@router.get("")
async def list_odds(
    sport: str = Query("all", pattern="^(nba|mlb|ncaab|all)$"),
    db: Session = Depends(get_db),
):
    sports = ["nba", "mlb", "ncaab"] if sport == "all" else [sport]
    all_odds = []
    requests_remaining = None
    fetched_at = None

    for s in sports:
        result = await fetch_odds(s, db, force_refresh=False)
        all_odds.extend(result["odds"])
        if result.get("requests_remaining") is not None:
            requests_remaining = result["requests_remaining"]
        if result.get("fetched_at"):
            fetched_at = result["fetched_at"]

    return {"odds": all_odds, "requests_remaining": requests_remaining, "fetched_at": fetched_at}


@router.post("/refresh")
async def refresh_odds(
    sport: str = Query("all", pattern="^(nba|mlb|ncaab|all)$"),
    db: Session = Depends(get_db),
):
    if not ODDS_API_KEY:
        raise HTTPException(status_code=500, detail="ODDS_API_KEY is not configured")

    sports = ["nba", "mlb", "ncaab"] if sport == "all" else [sport]
    all_odds = []
    requests_remaining = None
    fetched_at = None

    try:
        for s in sports:
            result = await fetch_odds(s, db, force_refresh=True)
            all_odds.extend(result["odds"])
            requests_remaining = result["requests_remaining"]
            fetched_at = result["fetched_at"]
    except OddsServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))

    return {"odds": all_odds, "requests_remaining": requests_remaining, "fetched_at": fetched_at}


@router.get("/status")
def odds_status(db: Session = Depends(get_db)):
    return get_status(db)
