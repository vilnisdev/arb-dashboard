import pytest

from services.arb_calculator import (
    american_to_decimal,
    apply_boost,
    calculate_stakes,
    decimal_to_american,
    detect_promo_arb,
    detect_pure_arb,
    implied_probability,
)


# --- Helpers ---

def _make_game(sport="nba", bookmakers=None):
    return {
        "event_id": "evt1",
        "sport": sport,
        "home_team": "Team A",
        "away_team": "Team B",
        "commence_time": "2026-03-12T00:00:00Z",
        "bookmakers": bookmakers or [],
    }


def _make_bookmaker(book_key, over_odds, under_odds, total_line=224.5):
    return {
        "book_key": book_key,
        "book_name": book_key.title(),
        "over_odds": over_odds,
        "under_odds": under_odds,
        "total_line": total_line,
    }


def _make_promo(book, boost_pct=50, user_name="alice", sport_restriction=None, max_bet=None, id=1):
    return {
        "id": id,
        "book": book,
        "boost_pct": boost_pct,
        "user_name": user_name,
        "sport_restriction": sport_restriction,
        "max_bet": max_bet,
    }


# --- Conversion tests ---

class TestAmericanToDecimal:
    def test_positive(self):
        assert american_to_decimal(150) == 2.5

    def test_negative(self):
        assert american_to_decimal(-110) == pytest.approx(1.9091, abs=0.001)

    def test_even_negative(self):
        assert american_to_decimal(-100) == 2.0

    def test_even_positive(self):
        assert american_to_decimal(100) == 2.0


class TestDecimalToAmerican:
    def test_positive(self):
        assert decimal_to_american(2.5) == 150

    def test_negative(self):
        assert decimal_to_american(1.5) == -200


class TestRoundtrip:
    @pytest.mark.parametrize("odds", [150, -110, 200, -200, 100, -150, 250])
    def test_roundtrip(self, odds):
        assert decimal_to_american(american_to_decimal(odds)) == odds


# --- Boost tests ---

class TestApplyBoost:
    def test_basic_boost(self):
        # -110 → dec 1.9091 → boosted dec = 1.9091 * 1.5 = 2.8636 → american ≈ 186
        result = apply_boost(-110, 50)
        assert result == 186


# --- Stake tests ---

class TestCalculateStakes:
    def test_equal_odds(self):
        result = calculate_stakes(2.0, 2.0, 100)
        assert result["stake_a"] == 50.0
        assert result["stake_b"] == 50.0
        assert result["profit"] == 0.0

    def test_unequal_odds(self):
        result = calculate_stakes(2.5, 2.0, 100)
        # stake_a = 100 * (2.0 / 4.5) = 44.44
        # stake_b = 100 * (2.5 / 4.5) = 55.56
        # profit = 44.44 * 2.5 - 100 = 11.11
        assert result["stake_a"] == pytest.approx(44.44, abs=0.01)
        assert result["stake_b"] == pytest.approx(55.56, abs=0.01)
        assert result["profit"] == pytest.approx(11.11, abs=0.01)


# --- Promo arb detection tests ---

class TestDetectPromoArb:
    def test_finds_opportunity(self):
        """Two books at -110 with 50% boosts → big arb."""
        game = _make_game(bookmakers=[
            _make_bookmaker("fanduel", -110, -110),
            _make_bookmaker("draftkings", -110, -110),
        ])
        promos = [
            _make_promo("fanduel", 50, "alice"),
            _make_promo("draftkings", 50, "bob"),
        ]
        results = detect_promo_arb([game], promos)
        assert len(results) > 0
        assert results[0]["profit_pct"] > 25  # ~30% profit expected

    def test_no_arb_with_tiny_boost(self):
        """1% boosts on -110 lines → no arb."""
        game = _make_game(bookmakers=[
            _make_bookmaker("fanduel", -110, -110),
            _make_bookmaker("draftkings", -110, -110),
        ])
        promos = [
            _make_promo("fanduel", 1),
            _make_promo("draftkings", 1),
        ]
        results = detect_promo_arb([game], promos)
        assert len(results) == 0

    def test_sport_restriction(self):
        """MLB promo should not apply to NBA game."""
        game = _make_game(sport="nba", bookmakers=[
            _make_bookmaker("fanduel", -110, -110),
            _make_bookmaker("draftkings", -110, -110),
        ])
        promos = [
            _make_promo("fanduel", 50, sport_restriction="mlb"),
            _make_promo("draftkings", 50, sport_restriction="mlb"),
        ]
        results = detect_promo_arb([game], promos)
        assert len(results) == 0

    def test_both_directions(self):
        """Should check both Over/Under and Under/Over pairings."""
        game = _make_game(bookmakers=[
            _make_bookmaker("fanduel", -110, -110),
            _make_bookmaker("draftkings", -110, -110),
        ])
        promos = [
            _make_promo("fanduel", 50, "alice"),
            _make_promo("draftkings", 50, "bob"),
        ]
        results = detect_promo_arb([game], promos)
        sides = {(r["side_a"], r["side_b"]) for r in results}
        assert ("Over", "Under") in sides
        assert ("Under", "Over") in sides

    def test_no_promos(self):
        game = _make_game(bookmakers=[
            _make_bookmaker("fanduel", -110, -110),
            _make_bookmaker("draftkings", -110, -110),
        ])
        results = detect_promo_arb([game], [])
        assert len(results) == 0

    def test_no_bookmakers(self):
        game = _make_game(bookmakers=[])
        promos = [_make_promo("fanduel", 50)]
        results = detect_promo_arb([game], promos)
        assert len(results) == 0

    def test_mismatched_total_lines(self):
        """Books with different total_line values should NOT be paired."""
        game = _make_game(bookmakers=[
            _make_bookmaker("fanduel", -110, -110, total_line=224.5),
            _make_bookmaker("draftkings", -110, -110, total_line=225.0),
        ])
        promos = [
            _make_promo("fanduel", 50),
            _make_promo("draftkings", 50),
        ]
        results = detect_promo_arb([game], promos)
        assert len(results) == 0


# --- Pure arb detection tests ---

class TestDetectPureArb:
    def test_finds_pure_arb(self):
        """Two books with +105 each side → implied sum < 1.0."""
        game = _make_game(bookmakers=[
            _make_bookmaker("fanduel", 105, -130),
            _make_bookmaker("draftkings", -130, 105),
        ])
        results = detect_pure_arb([game])
        assert len(results) == 1
        assert results[0]["arb_type"] == "pure"
        assert results[0]["profit_pct"] > 0

    def test_no_pure_arb(self):
        """Standard -110/-110 → no arb."""
        game = _make_game(bookmakers=[
            _make_bookmaker("fanduel", -110, -110),
            _make_bookmaker("draftkings", -110, -110),
        ])
        results = detect_pure_arb([game])
        assert len(results) == 0

    def test_no_bookmakers(self):
        game = _make_game(bookmakers=[])
        results = detect_pure_arb([game])
        assert len(results) == 0

    def test_mismatched_lines_no_arb(self):
        """Different total lines should not be paired for pure arb."""
        game = _make_game(bookmakers=[
            _make_bookmaker("fanduel", 105, -130, total_line=224.5),
            _make_bookmaker("draftkings", -130, 105, total_line=225.0),
        ])
        results = detect_pure_arb([game])
        assert len(results) == 0
