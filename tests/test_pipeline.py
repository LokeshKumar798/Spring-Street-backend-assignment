from datetime import date
import tempfile
import unittest

from app.database import connect, init_db
from app.pipeline import run_daily_pipeline
from app.yahoo import PricePoint


class FakeYahooClient:
    def fetch_daily_prices(self, symbol, start=None, end=None):
        return [
            PricePoint(symbol=symbol, price_date="2026-05-25", close=100.0, currency="USD"),
            PricePoint(symbol=symbol, price_date="2026-05-26", close=110.0, currency="USD"),
        ]


class PipelineTest(unittest.TestCase):
    def test_pipeline_creates_factsheet_snapshot_and_allocations(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = connect(db_path=__import__("pathlib").Path(tmp) / "test.db")
            init_db(conn)

            result = run_daily_pipeline(conn, client=FakeYahooClient(), run_date=date(2026, 5, 26))

            self.assertEqual(result["status"], "success")
            snapshot = conn.execute("SELECT * FROM product_snapshots WHERE product_id = ?", ("global-growth-prisma",)).fetchone()
            self.assertIsNotNone(snapshot)
            self.assertEqual(snapshot["data_quality"], "complete")

            allocations = conn.execute("SELECT COUNT(*) AS count FROM allocation_snapshots").fetchone()
            self.assertGreater(allocations["count"], 0)

            run = conn.execute("SELECT status FROM pipeline_runs ORDER BY id DESC LIMIT 1").fetchone()
            self.assertEqual(run["status"], "success")
            conn.close()


if __name__ == "__main__":
    unittest.main()

