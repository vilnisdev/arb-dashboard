from datetime import datetime
from sqlalchemy import Integer, String, Float, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class OddsCache(Base):
    __tablename__ = "odds_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sport: Mapped[str] = mapped_column(String, nullable=False)
    market: Mapped[str] = mapped_column(String, nullable=False)
    raw_json: Mapped[str] = mapped_column(Text, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    requests_remaining: Mapped[int | None] = mapped_column(Integer, nullable=True)


class Promo(Base):
    __tablename__ = "promos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_name: Mapped[str | None] = mapped_column(String, nullable=True)
    book: Mapped[str] = mapped_column(String, nullable=False)
    promo_type: Mapped[str] = mapped_column(String, nullable=False)  # boost_pct | free_bet
    boost_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    free_bet_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    sport_restriction: Mapped[str | None] = mapped_column(String, nullable=True)
    market_restriction: Mapped[str | None] = mapped_column(String, nullable=True)
    max_bet: Mapped[float | None] = mapped_column(Float, nullable=True)
    expiry_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class ArbLog(Base):
    __tablename__ = "arb_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    arb_type: Mapped[str] = mapped_column(String, nullable=False)  # pure | promo_boost
    sport: Mapped[str] = mapped_column(String, nullable=False)
    event: Mapped[str] = mapped_column(String, nullable=False)
    market: Mapped[str] = mapped_column(String, nullable=False)
    book_a: Mapped[str] = mapped_column(String, nullable=False)
    book_b: Mapped[str] = mapped_column(String, nullable=False)
    side_a: Mapped[str] = mapped_column(String, nullable=False)
    side_b: Mapped[str] = mapped_column(String, nullable=False)
    original_odds_a: Mapped[float] = mapped_column(Float, nullable=False)
    original_odds_b: Mapped[float] = mapped_column(Float, nullable=False)
    effective_odds_a: Mapped[float] = mapped_column(Float, nullable=False)
    effective_odds_b: Mapped[float] = mapped_column(Float, nullable=False)
    profit_pct: Mapped[float] = mapped_column(Float, nullable=False)
    recommended_stake_a: Mapped[float | None] = mapped_column(Float, nullable=True)
    recommended_stake_b: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_budget: Mapped[float | None] = mapped_column(Float, nullable=True)


class TakenOpportunity(Base):
    __tablename__ = "taken_opportunities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    taken_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Opportunity snapshot
    arb_type: Mapped[str] = mapped_column(String, nullable=False)
    sport: Mapped[str] = mapped_column(String, nullable=False)
    event: Mapped[str] = mapped_column(String, nullable=False)
    commence_time: Mapped[str | None] = mapped_column(String, nullable=True)
    market: Mapped[str | None] = mapped_column(String, nullable=True)
    book_a: Mapped[str] = mapped_column(String, nullable=False)
    book_a_name: Mapped[str] = mapped_column(String, nullable=False)
    book_b: Mapped[str] = mapped_column(String, nullable=False)
    book_b_name: Mapped[str] = mapped_column(String, nullable=False)
    side_a: Mapped[str] = mapped_column(String, nullable=False)
    side_b: Mapped[str] = mapped_column(String, nullable=False)
    original_odds_a: Mapped[int] = mapped_column(Integer, nullable=False)
    original_odds_b: Mapped[int] = mapped_column(Integer, nullable=False)
    effective_odds_a: Mapped[int] = mapped_column(Integer, nullable=False)
    effective_odds_b: Mapped[int] = mapped_column(Integer, nullable=False)
    profit_pct: Mapped[float] = mapped_column(Float, nullable=False)

    # Stakes
    stake_a: Mapped[float] = mapped_column(Float, nullable=False)
    stake_b: Mapped[float] = mapped_column(Float, nullable=False)
    total_budget: Mapped[float] = mapped_column(Float, nullable=False)
    expected_profit: Mapped[float] = mapped_column(Float, nullable=False)

    # Promo references (no FK — just stored IDs)
    promo_a_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    promo_b_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Settlement
    settled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    actual_profit: Mapped[float | None] = mapped_column(Float, nullable=True)
