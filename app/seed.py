from datetime import date
import sqlite3
from typing import Optional


PRODUCT = {
    "id": "global-growth-prisma",
    "name": "Global Growth Prisma",
    "objective": "A globally diversified growth portfolio for Indian investors.",
    "benchmark_symbol": "ACWI",
    "base_currency": "USD",
}


HOLDINGS = [
    ("NVDA", "NVIDIA Corp", 0.110, "United States", "North America", "Information Technology", "Mega Cap"),
    ("MSFT", "Microsoft Corp", 0.105, "United States", "North America", "Information Technology", "Mega Cap"),
    ("AAPL", "Apple Inc", 0.085, "United States", "North America", "Information Technology", "Mega Cap"),
    ("AMZN", "Amazon.com Inc", 0.070, "United States", "North America", "Consumer Discretionary", "Mega Cap"),
    ("GOOGL", "Alphabet Inc", 0.065, "United States", "North America", "Communication Services", "Mega Cap"),
    ("META", "Meta Platforms Inc", 0.055, "United States", "North America", "Communication Services", "Mega Cap"),
    ("TSM", "Taiwan Semiconductor Manufacturing", 0.055, "Taiwan", "Asia Pacific", "Information Technology", "Mega Cap"),
    ("ASML", "ASML Holding NV", 0.050, "Netherlands", "Europe", "Information Technology", "Large Cap"),
    ("LLY", "Eli Lilly and Co", 0.045, "United States", "North America", "Health Care", "Mega Cap"),
    ("V", "Visa Inc", 0.040, "United States", "North America", "Financials", "Mega Cap"),
    ("SAP", "SAP SE", 0.035, "Germany", "Europe", "Information Technology", "Large Cap"),
    ("NVO", "Novo Nordisk A/S", 0.035, "Denmark", "Europe", "Health Care", "Large Cap"),
    ("SHOP", "Shopify Inc", 0.030, "Canada", "North America", "Information Technology", "Large Cap"),
    ("MELI", "MercadoLibre Inc", 0.030, "Uruguay", "Latin America", "Consumer Discretionary", "Large Cap"),
    ("SE", "Sea Ltd", 0.025, "Singapore", "Asia Pacific", "Communication Services", "Large Cap"),
    ("CASH", "Cash / Treasury Bills", 0.265, "United States", "North America", "Cash", "Cash"),
]


def seed_reference_data(conn: sqlite3.Connection, as_of_date: Optional[str] = None) -> None:
    snapshot_date = as_of_date or date.today().isoformat()
    conn.execute(
        """
        INSERT INTO products(id, name, objective, benchmark_symbol, base_currency)
        VALUES(:id, :name, :objective, :benchmark_symbol, :base_currency)
        ON CONFLICT(id) DO UPDATE SET
            name = excluded.name,
            objective = excluded.objective,
            benchmark_symbol = excluded.benchmark_symbol,
            base_currency = excluded.base_currency
        """,
        PRODUCT,
    )
    conn.executemany(
        """
        INSERT INTO holdings(product_id, symbol, name, weight, country, region, sector, market_cap_bucket, source, as_of_date)
        VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(product_id, symbol, as_of_date) DO UPDATE SET
            name = excluded.name,
            weight = excluded.weight,
            country = excluded.country,
            region = excluded.region,
            sector = excluded.sector,
            market_cap_bucket = excluded.market_cap_bucket,
            source = excluded.source
        """,
        [
            (PRODUCT["id"], symbol, name, weight, country, region, sector, cap, "seeded-public-company-reference", snapshot_date)
            for symbol, name, weight, country, region, sector, cap in HOLDINGS
        ],
    )
    conn.commit()
