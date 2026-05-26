import sqlite3
from pathlib import Path
from typing import List

from app.config import DATABASE_PATH


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    objective TEXT NOT NULL,
    benchmark_symbol TEXT NOT NULL,
    base_currency TEXT NOT NULL DEFAULT 'USD',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS holdings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    name TEXT NOT NULL,
    weight REAL NOT NULL CHECK (weight >= 0),
    country TEXT NOT NULL,
    region TEXT NOT NULL,
    sector TEXT NOT NULL,
    market_cap_bucket TEXT NOT NULL,
    source TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    UNIQUE(product_id, symbol, as_of_date),
    FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS market_prices (
    symbol TEXT NOT NULL,
    price_date TEXT NOT NULL,
    close REAL NOT NULL,
    currency TEXT NOT NULL DEFAULT 'USD',
    source TEXT NOT NULL,
    fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(symbol, price_date)
);

CREATE TABLE IF NOT EXISTS product_snapshots (
    product_id TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    nav REAL NOT NULL,
    one_day_return REAL,
    benchmark_close REAL,
    data_quality TEXT NOT NULL,
    generated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(product_id, as_of_date),
    FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS allocation_snapshots (
    product_id TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    allocation_type TEXT NOT NULL,
    bucket TEXT NOT NULL,
    weight REAL NOT NULL,
    PRIMARY KEY(product_id, as_of_date, allocation_type, bucket),
    FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_date TEXT NOT NULL,
    status TEXT NOT NULL,
    message TEXT,
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at TEXT
);
"""


def connect(db_path: Path = DATABASE_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def rows_to_dicts(rows: List[sqlite3.Row]) -> List[dict]:
    return [dict(row) for row in rows]
