from datetime import date
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Union
from urllib.parse import parse_qs, urlparse

from app.database import connect, init_db, rows_to_dicts
from app.pipeline import compute_allocations, compute_product_snapshot, run_daily_pipeline
from app.seed import PRODUCT, seed_reference_data


def json_response(handler: BaseHTTPRequestHandler, status: int, payload: Union[dict, list]) -> None:
    body = json.dumps(payload, indent=2).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class ApiHandler(BaseHTTPRequestHandler):
    server_version = "SpringStreetAssignment/1.0"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        conn = connect()
        try:
            init_db(conn)
            seed_reference_data(conn)
            if parsed.path == "/health":
                json_response(self, 200, {"status": "ok"})
            elif parsed.path == "/api/products":
                rows = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
                json_response(self, 200, {"products": rows_to_dicts(rows)})
            elif parsed.path == f"/api/products/{PRODUCT['id']}/factsheet":
                self._factsheet(conn, parsed.query)
            elif parsed.path == f"/api/products/{PRODUCT['id']}/holdings":
                rows = conn.execute(
                    """
                    SELECT symbol, name, weight, country, region, sector, market_cap_bucket, as_of_date
                    FROM holdings
                    WHERE product_id = ? AND as_of_date = (SELECT MAX(as_of_date) FROM holdings WHERE product_id = ?)
                    ORDER BY weight DESC
                    """,
                    (PRODUCT["id"], PRODUCT["id"]),
                ).fetchall()
                json_response(self, 200, {"holdings": rows_to_dicts(rows)})
            elif parsed.path == "/api/pipeline-runs":
                rows = conn.execute("SELECT * FROM pipeline_runs ORDER BY id DESC LIMIT 20").fetchall()
                json_response(self, 200, {"runs": rows_to_dicts(rows)})
            else:
                json_response(self, 404, {"error": "route_not_found"})
        finally:
            conn.close()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        conn = connect()
        try:
            init_db(conn)
            if parsed.path == "/api/pipeline-runs":
                result = run_daily_pipeline(conn)
                json_response(self, 202, result)
            else:
                json_response(self, 404, {"error": "route_not_found"})
        finally:
            conn.close()

    def _factsheet(self, conn, query: str) -> None:
        params = parse_qs(query)
        as_of_date = params.get("as_of", [date.today().isoformat()])[0]
        seed_reference_data(conn, as_of_date)
        compute_allocations(conn, PRODUCT["id"], as_of_date)
        compute_product_snapshot(conn, PRODUCT["id"], as_of_date)

        product = conn.execute("SELECT * FROM products WHERE id = ?", (PRODUCT["id"],)).fetchone()
        snapshot = conn.execute(
            "SELECT * FROM product_snapshots WHERE product_id = ? AND as_of_date = ?",
            (PRODUCT["id"], as_of_date),
        ).fetchone()
        allocations = conn.execute(
            """
            SELECT allocation_type, bucket, weight
            FROM allocation_snapshots
            WHERE product_id = ? AND as_of_date = ?
            ORDER BY allocation_type, weight DESC
            """,
            (PRODUCT["id"], as_of_date),
        ).fetchall()
        holdings = conn.execute(
            """
            SELECT symbol, name, weight, country, sector, market_cap_bucket
            FROM holdings
            WHERE product_id = ? AND as_of_date = ?
            ORDER BY weight DESC LIMIT 10
            """,
            (PRODUCT["id"], as_of_date),
        ).fetchall()
        json_response(
            self,
            200,
            {
                "product": dict(product),
                "snapshot": dict(snapshot),
                "allocations": rows_to_dicts(allocations),
                "top_holdings": rows_to_dicts(holdings),
            },
        )

    def log_message(self, format: str, *args) -> None:
        return


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    with connect() as conn:
        init_db(conn)
        seed_reference_data(conn)
    server = ThreadingHTTPServer((host, port), ApiHandler)
    print(f"Serving Spring Street backend on http://{host}:{port}")
    server.serve_forever()
