import pytest
from datetime import datetime

from models import Promo, TakenOpportunity
from services.taken_service import take_opportunity, list_taken, settle_opportunity, taken_to_dict


def _make_promo(db, book="fanduel", boost_pct=50.0, user_name="alice"):
    promo = Promo(
        book=book,
        promo_type="boost_pct",
        boost_pct=boost_pct,
        user_name=user_name,
    )
    db.add(promo)
    db.commit()
    db.refresh(promo)
    return promo


def _opp_data(promo_a_id=None, promo_b_id=None):
    return {
        "arb_type": "promo_boost",
        "sport": "nba",
        "event": "Team A vs Team B",
        "commence_time": "2026-03-12T00:00:00Z",
        "market": "totals",
        "book_a": "fanduel",
        "book_a_name": "FanDuel",
        "book_b": "draftkings",
        "book_b_name": "DraftKings",
        "side_a": "Over",
        "side_b": "Under",
        "original_odds_a": -110,
        "original_odds_b": -110,
        "effective_odds_a": 186,
        "effective_odds_b": 186,
        "profit_pct": 30.0,
        "stake_a": 50.0,
        "stake_b": 50.0,
        "total_budget": 100.0,
        "expected_profit": 30.0,
        "promo_a_id": promo_a_id,
        "promo_b_id": promo_b_id,
    }


# --- Take opportunity ---

class TestTakeOpportunity:
    def test_creates_record(self, db):
        pa = _make_promo(db, "fanduel")
        pb = _make_promo(db, "draftkings", user_name="bob")
        taken = take_opportunity(db, _opp_data(pa.id, pb.id))
        assert taken.id is not None
        assert taken.arb_type == "promo_boost"
        assert taken.stake_a == 50.0

    def test_marks_promos_used(self, db):
        pa = _make_promo(db, "fanduel")
        pb = _make_promo(db, "draftkings", user_name="bob")
        take_opportunity(db, _opp_data(pa.id, pb.id))
        db.refresh(pa)
        db.refresh(pb)
        assert pa.used_at is not None
        assert pb.used_at is not None

    def test_rejects_already_used_promo(self, db):
        pa = _make_promo(db, "fanduel")
        pb = _make_promo(db, "draftkings", user_name="bob")
        pa.used_at = datetime.utcnow()
        db.commit()
        with pytest.raises(Exception) as exc_info:
            take_opportunity(db, _opp_data(pa.id, pb.id))
        assert "already used" in str(exc_info.value.detail)

    def test_rejects_nonexistent_promo(self, db):
        with pytest.raises(Exception) as exc_info:
            take_opportunity(db, _opp_data(promo_a_id=999, promo_b_id=998))
        assert "not found" in str(exc_info.value.detail)

    def test_pure_arb_no_promos(self, db):
        data = _opp_data()
        data["arb_type"] = "pure"
        taken = take_opportunity(db, data)
        assert taken.id is not None
        assert taken.promo_a_id is None
        assert taken.promo_b_id is None


# --- List taken ---

class TestListTaken:
    def test_returns_all(self, db):
        pa = _make_promo(db, "fanduel")
        pb = _make_promo(db, "draftkings", user_name="bob")
        take_opportunity(db, _opp_data(pa.id, pb.id))
        take_opportunity(db, _opp_data())  # pure arb
        assert len(list_taken(db)) == 2

    def test_filters_live(self, db):
        take_opportunity(db, _opp_data())
        taken2 = take_opportunity(db, _opp_data())
        settle_opportunity(db, taken2.id, 25.0)
        live = list_taken(db, "live")
        assert len(live) == 1
        assert live[0].settled_at is None

    def test_filters_settled(self, db):
        taken1 = take_opportunity(db, _opp_data())
        take_opportunity(db, _opp_data())
        settle_opportunity(db, taken1.id, 25.0)
        settled = list_taken(db, "settled")
        assert len(settled) == 1
        assert settled[0].settled_at is not None

    def test_ordered_newest_first(self, db):
        t1 = take_opportunity(db, _opp_data())
        t2 = take_opportunity(db, _opp_data())
        results = list_taken(db)
        assert results[0].id == t2.id
        assert results[1].id == t1.id


# --- Settle ---

class TestSettleOpportunity:
    def test_settle_sets_fields(self, db):
        taken = take_opportunity(db, _opp_data())
        settled = settle_opportunity(db, taken.id, 25.50)
        assert settled.settled_at is not None
        assert settled.actual_profit == 25.50

    def test_rejects_nonexistent(self, db):
        with pytest.raises(Exception) as exc_info:
            settle_opportunity(db, 999, 10.0)
        assert "not found" in str(exc_info.value.detail)

    def test_rejects_already_settled(self, db):
        taken = take_opportunity(db, _opp_data())
        settle_opportunity(db, taken.id, 10.0)
        with pytest.raises(Exception) as exc_info:
            settle_opportunity(db, taken.id, 20.0)
        assert "Already settled" in str(exc_info.value.detail)


# --- Serialization ---

class TestTakenToDict:
    def test_includes_status(self, db):
        taken = take_opportunity(db, _opp_data())
        d = taken_to_dict(taken)
        assert d["status"] == "live"
        settle_opportunity(db, taken.id, 5.0)
        db.refresh(taken)
        d2 = taken_to_dict(taken)
        assert d2["status"] == "settled"
        assert d2["actual_profit"] == 5.0
