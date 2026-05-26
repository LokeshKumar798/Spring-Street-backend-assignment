from collections import defaultdict
from datetime import date, timedelta
import sqlite3
from typing import Dict, Iterable, List, Optional, Tuple

from app.seed import PRODUCT, seed_reference_data
from app.yahoo import PricePoint, YahooFinanceClient


def upsert_prices(conn: sqlite3.Connection, prices: Iterable[PricePoint]) -> int:
    records = [(p.symbol, p.price_date, p.close, p.currency, "yahoo-finance") for p in prices]
    conn.executemany(
        """
        INSERT INTO market_prices(symbol, price_date, close, currency, source)
        VALUES(?, ?, ?, ?, ?)
        ON CONFLICT(symbol, price_date) DO UPDATE SET
            close = excluded.close,
            currency = excluded.currency,
            source = excluded.source,
            fetched_at = CURRENT_TIMESTAMP
        """,
        records,
    )
    return len(records)


def latest_holdings(conn: sqlite3.Connection, product_id: str) -> List[sqlite3.Row]:
    return conn.execute(
        """
        SELECT *
        FROM holdings
        WHERE product_id = ?
          AND as_of_date = (SELECT MAX(as_of_date) FROM holdings WHERE product_id = ?)
        ORDER BY weight DESC
        """,
        (product_id, product_id),
    ).fetchall()


def compute_allocations(conn: sqlite3.Connection, product_id: str, as_of_date: str) -> None:
    holdings = latest_holdings(conn, product_id)
    buckets: Dict[Tuple[str, str], float] = defaultdict(float)
    for holding in holdings:
        buckets[("sector", holding["sector"])] += holding["weight"]
        buckets[("country", holding["country"])] += holding["weight"]
        buckets[("region", holding["region"])] += holding["weight"]
        buckets[("market_cap", holding["market_cap_bucket"])] += holding["weight"]

    conn.execute("DELETE FROM allocation_snapshots WHERE product_id = ? AND as_of_date = ?", (product_id, as_of_date))
    conn.executemany(
        """
        INSERT INTO allocation_snapshots(product_id, as_of_date, allocation_type, bucket, weight)
        VALUES(?, ?, ?, ?, ?)
        """,
        [(product_id, as_of_date, allocation_type, bucket, round(weight, 6)) for (allocation_type, bucket), weight in buckets.items()],
    )


def compute_product_snapshot(conn: sqlite3.Connection, product_id: str, as_of_date: str) -> None:
    holdings = latest_holdings(conn, product_id)
    nav = 0.0
    stale_symbols: List[str] = []
    for holding in holdings:
        if holding["symbol"] == "CASH":
            nav += holding["weight"] * 100
            continue
        price = conn.execute(
            """
            SELECT close
            FROM market_prices
            WHERE symbol = ? AND price_date <= ?
            ORDER BY price_date DESC
            LIMIT 1
            """,
            (holding["symbol"], as_of_date),
        ).fetchone()
        if price is None:
            stale_symbols.append(holding["symbol"])
            nav += holding["weight"] * 100
        else:
            nav += holding["weight"] * float(price["close"])

    previous = conn.execute(
        """
        SELECT nav FROM product_snapshots
        WHERE product_id = ? AND as_of_date < ?
        ORDER BY as_of_date DESC LIMIT 1
        """,
        (product_id, as_of_date),
    ).fetchone()
    one_day_return = None if previous is None else (nav / previous["nav"]) - 1
    benchmark = conn.execute(
        """
        SELECT close FROM market_prices
        WHERE symbol = ? AND price_date <= ?
        ORDER BY price_date DESC LIMIT 1
        """,
        (PRODUCT["benchmark_symbol"], as_of_date),
    ).fetchone()

    quality = "complete" if not stale_symbols else f"missing_prices:{','.join(stale_symbols)}"
    conn.execute(
        """
        INSERT INTO product_snapshots(product_id, as_of_date, nav, one_day_return, benchmark_close, data_quality)
        VALUES(?, ?, ?, ?, ?, ?)
        ON CONFLICT(product_id, as_of_date) DO UPDATE SET
            nav = excluded.nav,
            one_day_return = excluded.one_day_return,
            benchmark_close = excluded.benchmark_close,
            data_quality = excluded.data_quality,
            generated_at = CURRENT_TIMESTAMP
        """,
        (product_id, as_of_date, round(nav, 4), one_day_return, benchmark["close"] if benchmark else None, quality),
    )


def run_daily_pipeline(conn: sqlite3.Connection, client: Optional[YahooFinanceClient] = None, run_date: Optional[date] = None) -> dict:
    run_day = run_date or date.today()
    run_id = conn.execute(
        "INSERT INTO pipeline_runs(run_date, status, message) VALUES(?, ?, ?)",
        (run_day.isoformat(), "running", "Pipeline started"),
    ).lastrowid
    conn.commit()

    try:
        seed_reference_data(conn, run_day.isoformat())
        holdings = latest_holdings(conn, PRODUCT["id"])
        symbols = sorted({row["symbol"] for row in holdings if row["symbol"] != "CASH"} | {PRODUCT["benchmark_symbol"]})
        yahoo = client or YahooFinanceClient()
        price_count = 0
        for symbol in symbols:
            prices = yahoo.fetch_daily_prices(symbol, start=run_day - timedelta(days=10), end=run_day)
            price_count += upsert_prices(conn, prices)

        compute_allocations(conn, PRODUCT["id"], run_day.isoformat())
        compute_product_snapshot(conn, PRODUCT["id"], run_day.isoformat())
        conn.execute(
            "UPDATE pipeline_runs SET status = ?, message = ?, finished_at = CURRENT_TIMESTAMP WHERE id = ?",
            ("success", f"Fetched {price_count} price rows for {len(symbols)} symbols", run_id),
        )
        conn.commit()
        return {"status": "success", "price_rows": price_count, "symbols": symbols}
    except Exception as exc:
        conn.execute(
            "UPDATE pipeline_runs SET status = ?, message = ?, finished_at = CURRENT_TIMESTAMP WHERE id = ?",
            ("failed", str(exc), run_id),
        )
        conn.commit()
        raise
