"""Pure arb detection engine — no DB imports."""

from itertools import product

from config import BOOKMAKERS

# --- Conversion functions ---


def american_to_decimal(odds: int) -> float:
    if odds > 0:
        return (odds / 100) + 1
    else:
        return (100 / abs(odds)) + 1


def decimal_to_american(dec: float) -> int:
    if dec >= 2.0:
        return round((dec - 1) * 100)
    else:
        return round(-100 / (dec - 1))


def implied_probability(decimal_odds: float) -> float:
    return 1.0 / decimal_odds


# --- Boost application ---


def _apply_boost_decimal(original_american: int, boost_pct: float) -> float:
    dec = american_to_decimal(original_american)
    return dec * (1 + boost_pct / 100)


def apply_boost(original_american: int, boost_pct: float) -> int:
    boosted_dec = _apply_boost_decimal(original_american, boost_pct)
    return decimal_to_american(boosted_dec)


# --- Stake calculation ---


def calculate_stakes(decimal_a: float, decimal_b: float, budget: float) -> dict:
    stake_a = budget * (decimal_b / (decimal_a + decimal_b))
    stake_b = budget * (decimal_a / (decimal_a + decimal_b))
    profit = (stake_a * decimal_a) - budget
    return {
        "stake_a": round(stake_a, 2),
        "stake_b": round(stake_b, 2),
        "profit": round(profit, 2),
    }


# --- Opportunity builder ---

DEFAULT_BUDGET = 100.0


def _build_opportunity(
    arb_type: str,
    game: dict,
    book_a: dict,
    side_a: str,
    original_odds_a: int,
    effective_dec_a: float,
    book_b: dict,
    side_b: str,
    original_odds_b: int,
    effective_dec_b: float,
    total_line: float,
    promo_a: dict | None = None,
    promo_b: dict | None = None,
) -> dict:
    prob_sum = implied_probability(effective_dec_a) + implied_probability(effective_dec_b)
    profit_pct = (1 - prob_sum) * 100

    effective_budget = DEFAULT_BUDGET
    if promo_a and promo_a.get("max_bet"):
        ratio_a = effective_dec_b / (effective_dec_a + effective_dec_b)
        effective_budget = min(effective_budget, promo_a["max_bet"] / ratio_a)
    if promo_b and promo_b.get("max_bet"):
        ratio_b = effective_dec_a / (effective_dec_a + effective_dec_b)
        effective_budget = min(effective_budget, promo_b["max_bet"] / ratio_b)
    stakes = calculate_stakes(effective_dec_a, effective_dec_b, effective_budget)

    return {
        "arb_type": arb_type,
        "sport": game["sport"],
        "event_id": game["event_id"],
        "home_team": game["home_team"],
        "away_team": game["away_team"],
        "commence_time": game["commence_time"],
        "total_line": total_line,
        "book_a": book_a["book_key"],
        "book_a_name": book_a.get("book_name", BOOKMAKERS.get(book_a["book_key"], book_a["book_key"])),
        "side_a": side_a,
        "original_odds_a": original_odds_a,
        "effective_odds_a": decimal_to_american(effective_dec_a),
        "effective_decimal_a": round(effective_dec_a, 4),
        "book_b": book_b["book_key"],
        "book_b_name": book_b.get("book_name", BOOKMAKERS.get(book_b["book_key"], book_b["book_key"])),
        "side_b": side_b,
        "original_odds_b": original_odds_b,
        "effective_odds_b": decimal_to_american(effective_dec_b),
        "effective_decimal_b": round(effective_dec_b, 4),
        "profit_pct": round(profit_pct, 2),
        "stake_a": stakes["stake_a"],
        "stake_b": stakes["stake_b"],
        "profit": stakes["profit"],
        "promo_a": promo_a,
        "promo_b": promo_b,
    }


# --- Promo-boosted arb detection ---


def _promo_matches_sport(promo: dict, sport: str) -> bool:
    restriction = promo.get("sport_restriction")
    if not restriction:
        return True
    return restriction.lower() == sport.lower()


def detect_promo_arb(games: list, active_promos: list) -> list:
    promos_by_book: dict[str, list] = {}
    for p in active_promos:
        promos_by_book.setdefault(p["book"], []).append(p)

    opportunities = []

    for game in games:
        bookmakers = game.get("bookmakers", [])
        if not bookmakers:
            continue

        for bm_a, bm_b in product(bookmakers, repeat=2):
            if bm_a["book_key"] == bm_b["book_key"]:
                continue
            if bm_a["total_line"] != bm_b["total_line"]:
                continue

            promos_a = [p for p in promos_by_book.get(bm_a["book_key"], [])
                        if _promo_matches_sport(p, game["sport"])]
            promos_b = [p for p in promos_by_book.get(bm_b["book_key"], [])
                        if _promo_matches_sport(p, game["sport"])]

            if not promos_a or not promos_b:
                continue

            for pa, pb in product(promos_a, promos_b):
                # Direction 1: A=Over boosted, B=Under boosted
                eff_dec_a = _apply_boost_decimal(bm_a["over_odds"], pa["boost_pct"])
                eff_dec_b = _apply_boost_decimal(bm_b["under_odds"], pb["boost_pct"])
                prob_sum = implied_probability(eff_dec_a) + implied_probability(eff_dec_b)

                if prob_sum < 1.0:
                    opportunities.append(_build_opportunity(
                        arb_type="promo_boost",
                        game=game,
                        book_a=bm_a, side_a="Over",
                        original_odds_a=bm_a["over_odds"],
                        effective_dec_a=eff_dec_a,
                        book_b=bm_b, side_b="Under",
                        original_odds_b=bm_b["under_odds"],
                        effective_dec_b=eff_dec_b,
                        total_line=bm_a["total_line"],
                        promo_a={"id": pa["id"], "user_name": pa["user_name"], "boost_pct": pa["boost_pct"], "max_bet": pa.get("max_bet")},
                        promo_b={"id": pb["id"], "user_name": pb["user_name"], "boost_pct": pb["boost_pct"], "max_bet": pb.get("max_bet")},
                    ))

                # Direction 2: A=Under boosted, B=Over boosted
                eff_dec_a = _apply_boost_decimal(bm_a["under_odds"], pa["boost_pct"])
                eff_dec_b = _apply_boost_decimal(bm_b["over_odds"], pb["boost_pct"])
                prob_sum = implied_probability(eff_dec_a) + implied_probability(eff_dec_b)

                if prob_sum < 1.0:
                    opportunities.append(_build_opportunity(
                        arb_type="promo_boost",
                        game=game,
                        book_a=bm_a, side_a="Under",
                        original_odds_a=bm_a["under_odds"],
                        effective_dec_a=eff_dec_a,
                        book_b=bm_b, side_b="Over",
                        original_odds_b=bm_b["over_odds"],
                        effective_dec_b=eff_dec_b,
                        total_line=bm_a["total_line"],
                        promo_a={"id": pa["id"], "user_name": pa["user_name"], "boost_pct": pa["boost_pct"], "max_bet": pa.get("max_bet")},
                        promo_b={"id": pb["id"], "user_name": pb["user_name"], "boost_pct": pb["boost_pct"], "max_bet": pb.get("max_bet")},
                    ))

    opportunities.sort(key=lambda x: x["profit_pct"], reverse=True)
    return opportunities


# --- Pure odds arb detection ---


def detect_pure_arb(games: list) -> list:
    opportunities = []

    for game in games:
        bookmakers = game.get("bookmakers", [])
        if not bookmakers:
            continue

        # Group bookmakers by total_line
        by_line: dict[float, list] = {}
        for bm in bookmakers:
            by_line.setdefault(bm["total_line"], []).append(bm)

        for total_line, bms in by_line.items():
            if len(bms) < 2:
                continue

            best_over_bm = max(bms, key=lambda b: american_to_decimal(b["over_odds"]))
            best_under_bm = max(bms, key=lambda b: american_to_decimal(b["under_odds"]))

            if best_over_bm["book_key"] == best_under_bm["book_key"]:
                # Still check — same book can have best on both sides
                pass

            dec_over = american_to_decimal(best_over_bm["over_odds"])
            dec_under = american_to_decimal(best_under_bm["under_odds"])
            prob_sum = implied_probability(dec_over) + implied_probability(dec_under)

            if prob_sum < 1.0:
                opportunities.append(_build_opportunity(
                    arb_type="pure",
                    game=game,
                    book_a=best_over_bm, side_a="Over",
                    original_odds_a=best_over_bm["over_odds"],
                    effective_dec_a=dec_over,
                    book_b=best_under_bm, side_b="Under",
                    original_odds_b=best_under_bm["under_odds"],
                    effective_dec_b=dec_under,
                    total_line=total_line,
                ))

    opportunities.sort(key=lambda x: x["profit_pct"], reverse=True)
    return opportunities
