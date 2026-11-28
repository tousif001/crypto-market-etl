from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Numeric, Date, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Asset(Base):
    __tablename__ = "assets"
    asset_id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(10), unique=True, nullable=False)
    name = Column(String(50), nullable=False)


class Source(Base):
    __tablename__ = "sources"
    source_id = Column(Integer, primary_key=True, autoincrement=True)
    source_name = Column(String(30), unique=True, nullable=False)
    base_url = Column(String(200), nullable=False)


class DailyPrice(Base):
    __tablename__ = "daily_prices"
    price_id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("assets.asset_id"), nullable=False)
    source_id = Column(Integer, ForeignKey("sources.source_id"), nullable=False)
    price_usd = Column(Numeric(18, 6), nullable=False)
    volume_24h = Column(Numeric(20, 2), nullable=True)
    recorded_date = Column(Date, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Blocks duplicate rows if the script runs more than once on the same date
    __table_args__ = (
        UniqueConstraint("asset_id", "source_id", "recorded_date", name="uq_asset_source_date"),
    )
