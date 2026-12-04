"""Fetch an extended daily-close dataset from Yahoo Finance's chart endpoint.

The output is kept separate from the NSE archive sample. Verify the provider's
current terms before redistributing the downloaded data.
"""

import argparse
from datetime import date, datetime, time, timedelta, timezone
import csv
from pathlib import Path
import time as sleep_time

import requests


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "data" / "extended"
SYMBOLS = {
    "TCS": "TCS.NS",
    "INFY": "INFY.NS",
    "WIPRO": "WIPRO.NS",
    "HCLTECH": "HCLTECH.NS",
    "RELIANCE": "RELIANCE.NS",
    "HDFCBANK": "HDFCBANK.NS",
    "ICICIBANK": "ICICIBANK.NS",
    "AXISBANK": "AXISBANK.NS",
    # Yahoo Finance now serves Tata Motors' historical series under TMPV.NS.
    "TATAMOTORS": "TMPV.NS",
    "M&M": "M&M.NS",
}
ENDPOINT = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"


def fetch_symbol(session: requests.Session, provider_symbol: str, start: date, end: date):
    start_ts = int(datetime.combine(start, time.min, tzinfo=timezone.utc).timestamp())
    end_ts = int(datetime.combine(end + timedelta(days=1), time.min, tzinfo=timezone.utc).timestamp())
    response = session.get(
        ENDPOINT.format(symbol=provider_symbol),
        params={"period1": start_ts, "period2": end_ts, "interval": "1d", "events": "history"},
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()["chart"]
    if not payload.get("result"):
        error = payload.get("error") or {}
        raise ValueError(f"No chart data for {provider_symbol}: {error.get('description', 'unknown provider error')}")
    result = payload["result"][0]
    timestamps = result.get("timestamp", [])
    closes = result.get("indicators", {}).get("quote", [{}])[0].get("close", [])
    rows = []
    for stamp, close in zip(timestamps, closes):
        if close is None:
            continue
        trading_date = datetime.fromtimestamp(stamp, timezone.utc).date()
        if start <= trading_date <= end:
            rows.append((trading_date.isoformat(), float(close)))
    if len(rows) < 2:
        raise ValueError(f"Provider returned only {len(rows)} usable rows for {provider_symbol}.")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="start", type=date.fromisoformat, default=date(2022, 1, 1), help="Start date in YYYY-MM-DD format")
    parser.add_argument("--to", dest="end", type=date.fromisoformat, default=date.today(), help="End date in YYYY-MM-DD format; defaults to today")
    parser.add_argument("--symbols", nargs="+", choices=SYMBOLS, default=list(SYMBOLS), help="MarketMesh symbols to download")
    args = parser.parse_args()
    if args.start > args.end:
        parser.error("--from must be on or before --to")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with requests.Session() as session:
        for index, symbol in enumerate(args.symbols):
            rows = fetch_symbol(session, SYMBOLS[symbol], args.start, args.end)
            destination = OUTPUT_DIR / f"{symbol}.csv"
            with destination.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["Date", "Close"])
                writer.writerows(rows)
            print(f"{symbol} ({SYMBOLS[symbol]}): saved {len(rows)} rows to {destination.relative_to(ROOT)}")
            if index + 1 < len(args.symbols):
                sleep_time.sleep(0.25)


if __name__ == "__main__":
    main()
