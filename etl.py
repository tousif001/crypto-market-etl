import os
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, Asset, Source, DailyPrice

load_dotenv()

COINS = {
    "BTC": ("Bitcoin", "bitcoin"),
    "ETH": ("Ethereum", "ethereum"),
    "SOL": ("Solana", "solana")
}


def fetch_json(url, params=None, retries=3):
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, timeout=10)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(2)


def extract():
    rows = []
    # 1. Coinbase spot prices
    for symbol in COINS:
        data = fetch_json(f"https://api.coinbase.com/v2/prices/{symbol}-USD/spot")
        rows.append({
            "symbol": symbol,
            "source": "Coinbase",
            "url": "https://api.coinbase.com",
            "price": data.get("data", {}).get("amount"),
            "volume": None
        })

    # 2. CoinGecko prices + 24h volume
    ids = ",".join(v[1] for v in COINS.values())
    cg = fetch_json(
        "https://api.coingecko.com/api/v3/simple/price",
        params={"ids": ids, "vs_currencies": "usd", "include_24hr_vol": "true"}
    )
    for symbol, (_, cg_id) in COINS.items():
        info = cg.get(cg_id, {})
        rows.append({
            "symbol": symbol,
            "source": "CoinGecko",
            "url": "https://api.coingecko.com",
            "price": info.get("usd"),
            "volume": info.get("usd_24h_vol")
        })
    return rows


def clean_and_validate(raw_rows):
    cleaned = []
    today = datetime.now(timezone.utc).date()
    for r in raw_rows:
        try:
            price = Decimal(str(r["price"])).quantize(Decimal("0.000001"))
            if price <= 0 or r["symbol"] not in COINS:
                continue
            vol = Decimal(str(r["volume"])).quantize(Decimal("0.01")) if r["volume"] else None
            cleaned.append({
                **r,
                "name": COINS[r["symbol"]][0],
                "price": price,
                "volume": vol,
                "date": today
            })
        except (InvalidOperation, TypeError):
            continue
    return cleaned


def load(records):
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL environment variable is not set. Please configure it in .env")

    engine = create_engine(db_url)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    with Session() as session:
        inserted = 0
        for rec in records:
            asset = session.query(Asset).filter_by(symbol=rec["symbol"]).first()
            if not asset:
                asset = Asset(symbol=rec["symbol"], name=rec["name"])
                session.add(asset)
                session.flush()

            source = session.query(Source).filter_by(source_name=rec["source"]).first()
            if not source:
                source = Source(source_name=rec["source"], base_url=rec["url"])
                session.add(source)
                session.flush()

            exists = session.query(DailyPrice).filter_by(
                asset_id=asset.asset_id,
                source_id=source.source_id,
                recorded_date=rec["date"]
            ).first()

            if not exists:
                session.add(DailyPrice(
                    asset_id=asset.asset_id,
                    source_id=source.source_id,
                    price_usd=rec["price"],
                    volume_24h=rec["volume"],
                    recorded_date=rec["date"]
                ))
                inserted += 1
        session.commit()
    return inserted


if __name__ == "__main__":
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now_str}] Starting crypto ETL job...")
    raw = extract()
    valid = clean_and_validate(raw)
    count = load(valid)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now_str}] Validated {len(valid)} records. Committed {count} new rows to MySQL.")
