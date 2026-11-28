# Automated REST API ETL & Database Ingestion Pipeline

End-to-end batch ETL pipeline built with Python, SQLAlchemy, and MySQL to extract daily cryptocurrency market data from Coinbase and CoinGecko into a normalized 3NF schema.

- **Interactive Architecture & Code Walkthrough:** https://tousif001.github.io/crypto-market-etl/
- **Stack:** Python 3, Requests, SQLAlchemy, MySQL 8, Cron

---

## Architecture & Pipeline Flow

The pipeline executes a 4-step automated batch workflow:

```
┌─────────────────────────┐
│       1. EXTRACT        │ Fetch spot prices & 24h volume from Coinbase & CoinGecko REST APIs
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│  2. CLEAN & VALIDATE    │ Standardize JSON schema, cast to exact Decimal, filter nulls & anomalies
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│     3. LOAD (MySQL)     │ Idempotent upsert into normalized 3NF schema via SQLAlchemy ORM
└───────────┬─────────────┘
            ▼
┌─────────────────────────┐
│      4. DAILY CRON      │ Automated execution at 00:00 UTC with logging & error alerts
└─────────────────────────┘
```

1. **Extract**: Queries Coinbase (`/v2/prices/{symbol}-USD/spot`) and CoinGecko (`/api/v3/simple/price`) for BTC, ETH, and SOL with a 10s timeout and a 3-attempt exponential retry loop.
2. **Clean & Validate**:
   - Maps heterogeneous JSON structures into uniform dictionary objects.
   - Converts strings to exact Python `Decimal` objects (avoiding floating-point drift).
   - Validates that `symbol` exists and `price_usd > 0`.
   - Filters malformed or missing API data.
3. **Load (MySQL)**:
   - Resolves or creates parent records in `assets` and `sources`.
   - Performs pre-insert existence checks and enforces `UNIQUE(asset_id, source_id, recorded_date)`.
   - Guarantees strict idempotency: re-running the job never creates duplicate rows.
4. **Automate (Cron)**:
   - Runs daily at midnight UTC via `run_etl.sh` shell wrapper with isolated virtual environment and output logging.

---

## Database Design (3NF Normalized Schema)

```
┌────────────────┐             ┌────────────────────────┐             ┌────────────────┐
│     assets     │             │      daily_prices      │             │    sources     │
├────────────────┤             ├────────────────────────┤             ├────────────────┤
│ asset_id (PK)  │◄────────────┤ price_id (PK)          │────────────►│ source_id (PK) │
│ symbol (UQ)    │             │ asset_id (FK)          │             │ source_name(UQ)│
│ name           │             │ source_id (FK)         │             │ base_url       │
└────────────────┘             │ price_usd              │             └────────────────┘
                               │ volume_24h             │
                               │ recorded_date          │
                               │ created_at             │
                               │ UQ(asset, source, date)│
                               └────────────────────────┘
```

- **assets**: Lookup table storing each cryptocurrency once (e.g., `BTC` -> `Bitcoin`).
- **sources**: Lookup table storing API provider metadata (e.g., `Coinbase`, `CoinGecko`).
- **daily_prices**: Fact table containing daily price points and 24h trading volume, linked via foreign keys.

---

## Repository Structure

```
crypto-market-etl/
├── README.md           # Project documentation and architecture guide
├── requirements.txt    # Python dependencies
├── models.py           # SQLAlchemy declarative models and constraints
├── etl.py              # Extraction, validation, and ingestion script
├── run_etl.sh          # Cron execution shell wrapper
├── index.html          # Interactive pipeline walkthrough & showcase UI
├── .env.example        # Environment variable template
└── .gitignore          # Ignored files and directories
```

---

## Getting Started

### 1. Prerequisites
- Python 3.10+
- MySQL Server 8.0+

### 2. Clone the Repository
```bash
git clone https://github.com/tousif001/crypto-market-etl.git
cd crypto-market-etl
```

### 3. Set Up Virtual Environment & Dependencies
```bash
python -m venv .venv

# On Linux/macOS:
source .venv/bin/activate

# On Windows:
.venv\Scripts\activate

pip install -r requirements.txt
```

### 4. Configure Database Credentials
Create a `.env` file based on `.env.example`:
```bash
cp .env.example .env
```
Update `.env` with your MySQL connection string:
```ini
DATABASE_URL=mysql+pymysql://<user>:<password>@localhost:3306/<database_name>
```

### 5. Run the ETL Pipeline
```bash
python etl.py
```
Tables will automatically be created on the first run using SQLAlchemy metadata.

---

## Automated Scheduling with Cron

To run the pipeline every day at 00:00 UTC, make `run_etl.sh` executable and add a cron job:

```bash
chmod +x run_etl.sh
crontab -e
```

Add the following entry:
```cron
# Run daily batch ETL at midnight UTC
0 0 * * * /path/to/crypto-market-etl/run_etl.sh >> /var/log/crypto_etl.log 2>&1
```

---

## License

MIT License. Free for open-source and educational use.
