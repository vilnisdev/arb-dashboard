import logging
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database import get_db
from models import ArbLog
from services.odds_service import fetch_odds, OddsServiceError
from services.promo_service import list_active_promos, promo_to_dict
from services.arb_calculator import detect_promo_arb, detect_pure_arb

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/arb", tags=["arb"])


@router.get("/opportunities")
async def list_opportunities(
    sport: str = Query("all", pattern="^(nba|mlb|ncaab|all)$"),
    arb_type: str = Query("both", pattern="^(promo_boost|pure|both)$"),
    min_profit: float = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    sports = ["nba", "mlb", "ncaab"] if sport == "all" else [sport]

    all_games = []
    for s in sports:
        try:
            result = await fetch_odds(s, db, force_refresh=False)
            all_games.extend(result["odds"])
        except OddsServiceError:
            continue

    active_promos = list_active_promos(db)
    promos_dicts = [promo_to_dict(p) for p in active_promos]
    has_promos = len(promos_dicts) > 0

    max_bets = [p["max_bet"] for p in promos_dicts if p.get("max_bet")]
    max_budget = sum(max_bets) if max_bets and len(max_bets) == len(promos_dicts) else None

    opportunities = []

    if arb_type in ("promo_boost", "both") and has_promos:
        opportunities.extend(detect_promo_arb(all_games, promos_dicts))

    if arb_type in ("pure", "both"):
        opportunities.extend(detect_pure_arb(all_games))

    if min_profit > 0:
        opportunities = [o for o in opportunities if o["profit_pct"] >= min_profit]

    opportunities.sort(key=lambda x: x["profit_pct"], reverse=True)

    if opportunities:
        try:
            for opp in opportunities:
                db.add(ArbLog(
                    arb_type=opp["arb_type"],
                    sport=opp["sport"],
                    event=f"{opp['away_team']} @ {opp['home_team']}",
                    market=f"Total {opp['total_line']}",
                    book_a=opp["book_a"],
                    book_b=opp["book_b"],
                    side_a=opp["side_a"],
                    side_b=opp["side_b"],
                    original_odds_a=opp["original_odds_a"],
                    original_odds_b=opp["original_odds_b"],
                    effective_odds_a=opp["effective_odds_a"],
                    effective_odds_b=opp["effective_odds_b"],
                    profit_pct=opp["profit_pct"],
                    recommended_stake_a=opp.get("stake_a"),
                    recommended_stake_b=opp.get("stake_b"),
                    total_budget=100.0,
                ))
            db.commit()
        except Exception:
            logger.exception("Failed to write arb_log entries")
            db.rollback()

    return {"opportunities": opportunities, "has_promos": has_promos, "max_budget": max_budget}
