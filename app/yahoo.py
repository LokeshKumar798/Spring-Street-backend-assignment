import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import List, Optional


@dataclass(frozen=True)
class PricePoint:
    symbol: str
    price_date: str
    close: float
    currency: str


class YahooFinanceClient:
    """Small Yahoo Finance chart API client using only the standard library."""

    BASE_URL = "https://query1.finance.yahoo.com/v8/finance/chart/"

    def __init__(self, timeout_seconds: int = 20) -> None:
        self.timeout_seconds = timeout_seconds

    def fetch_daily_prices(
        self,
        symbol: str,
        start: Optional[date] = None,
        end: Optional[date] = None,
    ) -> List[PricePoint]:
        end_dt = datetime.combine(end or date.today(), datetime.min.time(), tzinfo=timezone.utc)
        start_dt = datetime.combine(start or date(end_dt.year - 1, end_dt.month, end_dt.day), datetime.min.time(), tzinfo=timezone.utc)
        query = urllib.parse.urlencode(
            {
                "period1": int(start_dt.timestamp()),
                "period2": int(end_dt.timestamp()) + 86_400,
                "interval": "1d",
                "events": "history",
            }
        )
        url = f"{self.BASE_URL}{urllib.parse.quote(symbol)}?{query}"
        request = urllib.request.Request(url, headers={"User-Agent": "spring-street-assignment/1.0"})

        with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))

        result = payload["chart"]["result"][0]
        currency = result.get("meta", {}).get("currency", "USD")
        timestamps = result.get("timestamp") or []
        closes = result.get("indicators", {}).get("quote", [{}])[0].get("close") or []

        prices: List[PricePoint] = []
        for ts, close in zip(timestamps, closes):
            if close is None:
                continue
            prices.append(
                PricePoint(
                    symbol=symbol,
                    price_date=datetime.fromtimestamp(ts, timezone.utc).date().isoformat(),
                    close=float(close),
                    currency=currency,
                )
            )
        time.sleep(0.2)
        return prices
