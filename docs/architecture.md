# Architecture

## Goal

Power a Prisma product/factsheet experience with daily market data, product metadata, holdings, exposure breakdowns, and observable refresh jobs.

## Components

### API Layer

The REST API exposes product metadata, holdings, factsheet snapshots, and pipeline run history. The current implementation uses Python's standard-library HTTP server to keep setup simple for reviewers. In production, this layer can move to FastAPI, Go `net/http`, or an internal service framework without changing the data contracts.

### Storage Layer

SQLite is used for a local assignment-friendly SQL database. The schema is intentionally portable to Postgres:

- `products`: product master data
- `holdings`: dated holdings and exposure attributes
- `market_prices`: daily security prices from Yahoo Finance
- `product_snapshots`: derived factsheet metrics
- `allocation_snapshots`: sector, country, region, and market-cap aggregations
- `pipeline_runs`: ETL observability and audit history

### ETL Layer

The pipeline is designed as an idempotent daily job:

1. Load product and holdings reference data.
2. Pull recent daily prices from Yahoo Finance.
3. Upsert market prices by `(symbol, price_date)`.
4. Aggregate exposures from holdings.
5. Generate a product snapshot.
6. Persist job status for monitoring.

Because writes are upserts, rerunning the same date is safe.

## Data Model Choices

Holdings are stored as dated records because funds and model portfolios change over time. Allocation snapshots are stored separately so the factsheet can be served quickly without recomputing every request. Raw prices remain normalized by symbol and date, which supports later performance calculations and backfills.

The `data_quality` field on `product_snapshots` makes missing prices visible instead of silently hiding gaps. This is important for financial infrastructure because stale data should be observable at the API layer.

## Freshness Strategy

A daily scheduler should run the pipeline after US market close and after Yahoo Finance daily bars are expected to be available. The API exposes `/api/pipeline-runs` so operations can inspect the latest refresh status. In a production system, this would be paired with alerts when:

- the latest run failed,
- price coverage is incomplete,
- holdings are stale,
- derived snapshot generation is delayed.

## Public Dataset Strategy

Yahoo Finance can cover market prices. For exposure enrichment, practical public or semi-public sources include:

- fund holdings CSV files published by ETF issuers,
- index provider factsheets,
- company profile datasets with sector and country metadata,
- exchange/security master datasets,
- SEC 13F filings for institutional holdings where relevant.

For a production wealth platform, these should be normalized into a security master so holdings, prices, corporate actions, currency, country, sector, and market-cap classifications are not duplicated across products.

## Scaling Path

For production:

- move SQLite to Postgres,
- run ETL jobs in Airflow, Dagster, Temporal, or a cloud scheduler,
- store raw vendor payloads in object storage for replayability,
- add Redis/CDN caching for factsheet reads,
- add API authentication and role-based access,
- split product, security-master, market-data, and portfolio-calculation ownership once traffic and team size justify it.

## Reliability Considerations

The core financial-data concerns are idempotency, auditability, and freshness. The current implementation addresses these at assignment scale through primary keys, upserts, pipeline run logs, and visible data-quality status. A larger system should add retries, dead-letter queues, freshness SLAs, lineage tracking, and vendor reconciliation.

