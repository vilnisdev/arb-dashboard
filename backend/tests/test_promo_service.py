from datetime import datetime, timedelta

from models import Promo
from services.promo_service import list_active_promos


def _make_promo(db, book="fanduel", boost_pct=50.0, used_at=None, expiry_date=None):
    promo = Promo(
        book=book,
        promo_type="boost_pct",
        boost_pct=boost_pct,
        user_name="alice",
        used_at=used_at,
        expiry_date=expiry_date,
    )
    db.add(promo)
    db.commit()
    db.refresh(promo)
    return promo


class TestListActivePromos:
    def test_excludes_used(self, db):
        _make_promo(db, used_at=datetime.utcnow())
        result = list_active_promos(db)
        assert len(result) == 0

    def test_includes_unused(self, db):
        _make_promo(db)
        result = list_active_promos(db)
        assert len(result) == 1

    def test_excludes_expired(self, db):
        _make_promo(db, expiry_date=datetime.utcnow() - timedelta(days=1))
        result = list_active_promos(db)
        assert len(result) == 0

    def test_includes_future_expiry(self, db):
        _make_promo(db, expiry_date=datetime.utcnow() + timedelta(days=1))
        result = list_active_promos(db)
        assert len(result) == 1

    def test_mixed(self, db):
        _make_promo(db)  # active
        _make_promo(db, used_at=datetime.utcnow())  # used
        _make_promo(db, expiry_date=datetime.utcnow() - timedelta(days=1))  # expired
        result = list_active_promos(db)
        assert len(result) == 1
