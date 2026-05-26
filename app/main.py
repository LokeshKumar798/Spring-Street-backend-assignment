import argparse
from datetime import date

from app.api import serve
from app.database import connect, init_db
from app.pipeline import run_daily_pipeline
from app.seed import seed_reference_data


def main() -> None:
    parser = argparse.ArgumentParser(description="Spring Street backend assignment")
    subcommands = parser.add_subparsers(dest="command", required=True)

    subcommands.add_parser("init-db", help="Create database tables and seed reference data")
    subcommands.add_parser("serve", help="Start the REST API server")
    pipeline = subcommands.add_parser("run-pipeline", help="Fetch market data and refresh factsheet snapshots")
    pipeline.add_argument("--date", help="Run date in YYYY-MM-DD format")

    args = parser.parse_args()
    if args.command == "serve":
        serve()
        return

    with connect() as conn:
        init_db(conn)
        if args.command == "init-db":
            seed_reference_data(conn)
            print("Database initialized and Prisma reference data seeded.")
        elif args.command == "run-pipeline":
            run_day = date.fromisoformat(args.date) if args.date else None
            result = run_daily_pipeline(conn, run_date=run_day)
            print(result)


if __name__ == "__main__":
    main()

