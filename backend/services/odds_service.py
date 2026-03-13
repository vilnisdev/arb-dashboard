import json
from datetime import datetime

import httpx
from sqlalchemy import desc
from sqlalchemy.orm import Session

from config import ODDS_API_KEY, ODDS_API_BASE_URL, BOOKMAKERS
from models import OddsCache

SPORT_KEYS = {"nba": "basketball_nba", "mlb": "baseball_mlb", "ncaab": "basketball_ncaab"}


class OddsServiceError(Exception):
    pass


def normalize_odds(raw_events: list, sport: str) -> list:
    results = []
    for event in raw_events:
        bookmakers = []
        for bm in event.get("bookmakers", []):
            totals_market = next(
                (m for m in bm.get("markets", []) if m["key"] == "totals"), None
            )
            if not totals_market:
                continue
            outcomes = totals_market.get("outcomes", [])
            over = next((o for o in outcomes if o["name"] == "Over"), None)
            under = next((o for o in outcomes if o["name"] == "Under"), None)
            if not over or not under:
                continue
            bookmakers.append({
                "book_key": bm["key"],
                "book_name": BOOKMAKERS.get(bm["key"], bm["key"]),
                "over_odds": over["price"],
                "under_odds": under["price"],
                "total_line": over["point"],
            })
        results.append({
            "event_id": event["id"],
            "sport": sport,
            "home_team": event["home_team"],
            "away_team": event["away_team"],
            "commence_time": event["commence_time"],
            "bookmakers": bookmakers,
        })
    return results


async def fetch_odds(sport: str, db: Session, force_refresh: bool = False) -> dict:
    if sport not in SPORT_KEYS:
        raise OddsServiceError(f"Invalid sport: {sport}. Must be one of {list(SPORT_KEYS.keys())}")

    if not force_refresh:
        cached = (
            db.query(OddsCache)
            .filter(OddsCache.sport == sport, OddsCache.market == "totals")
            .order_by(desc(OddsCache.fetched_at))
            .first()
        )
        if cached:
            return {
                "odds": normalize_odds(json.loads(cached.raw_json), sport),
                "requests_remaining": cached.requests_remaining,
                "fetched_at": cached.fetched_at.isoformat(),
            }
        # No cache — fall through to API call

    if not ODDS_API_KEY:
        raise OddsServiceError("ODDS_API_KEY is not configured")

    api_sport_key = SPORT_KEYS[sport]
    url = f"{ODDS_API_BASE_URL}/sports/{api_sport_key}/odds"
    params = {
        "apiKey": ODDS_API_KEY,
        "regions": "us",
        "markets": "totals",
        "bookmakers": "fanduel,draftkings,fanatics,caesars,bet365,thescore_bet",
        "oddsFormat": "american",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
    except httpx.HTTPStatusError as e:
        raise OddsServiceError(f"Odds API returned {e.response.status_code}: {e.response.text}")
    except httpx.RequestError as e:
        raise OddsServiceError(f"Failed to reach Odds API: {e}")

    raw_events = resp.json()
    requests_remaining = int(resp.headers.get("x-requests-remaining", -1))
    now = datetime.utcnow()

    cache_row = OddsCache(
        sport=sport,
        market="totals",
        raw_json=json.dumps(raw_events),
        fetched_at=now,
        requests_remaining=requests_remaining,
    )
    db.add(cache_row)
    db.commit()

    return {
        "odds": normalize_odds(raw_events, sport),
        "requests_remaining": requests_remaining,
        "fetched_at": now.isoformat(),
    }


def get_status(db: Session) -> dict:
    status = {}
    for sport in SPORT_KEYS:
        row = (
            db.query(OddsCache)
            .filter(OddsCache.sport == sport, OddsCache.market == "totals")
            .order_by(desc(OddsCache.fetched_at))
            .first()
        )
        if row:
            status[sport] = {
                "fetched_at": row.fetched_at.isoformat(),
                "requests_remaining": row.requests_remaining,
            }
        else:
            status[sport] = None
    return status
