# Spring Street Backend Assignment

Backend system for a Prisma-style product factsheet. It models product metadata, holdings, market data, allocation snapshots, daily factsheet snapshots, and pipeline runs.

The implementation uses Python standard-library components only:

- REST API with `http.server`
- SQLite for local SQL persistence
- Yahoo Finance chart API client for daily market prices
- Daily ETL command for refreshing factsheet data
- Offline unit test for the pipeline

## Quick Start

```powershell
python -m app.main init-db
python -m app.main run-pipeline
python -m app.main serve
```

API server runs at:

```text
http://127.0.0.1:8000
```

## API Endpoints

```text
GET  /health
GET  /api/products
GET  /api/products/global-growth-prisma/factsheet
GET  /api/products/global-growth-prisma/factsheet?as_of=2026-05-26
GET  /api/products/global-growth-prisma/holdings
GET  /api/pipeline-runs
POST /api/pipeline-runs
```

The factsheet response returns:

- Product metadata
- Latest product snapshot
- Country, region, sector, and market-cap allocations
- Top holdings
- Data quality status

## Running Tests

```powershell
python -m unittest discover -s tests
```

## Data Pipeline

The daily pipeline does five things:

1. Seeds the Prisma product and reference holdings.
2. Fetches recent daily prices from Yahoo Finance for holdings and benchmark.
3. Upserts market prices into SQLite.
4. Computes allocation snapshots.
5. Computes a product factsheet snapshot and records the pipeline run status.

For Windows Task Scheduler or a cron-equivalent, run:

```powershell
.\scripts\run_daily_pipeline.ps1
```

## Repository Layout

```text
app/
  api.py          REST API handlers
  database.py     SQLite connection and schema
  main.py         CLI entry point
  pipeline.py     Daily refresh workflow
  seed.py         Prisma seed/reference data
  yahoo.py        Yahoo Finance client
docs/
  architecture.md System design notes
scripts/
  run_daily_pipeline.ps1
tests/
  test_pipeline.py
```

## Notes

The seeded holdings are a representative Prisma-style global growth basket for the assignment. In production, holdings and exposure data would come from licensed fund/ETF holdings files, issuer feeds, index factsheets, or an internal portfolio management system.

