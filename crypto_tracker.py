#!/usr/bin/env python3
"""
crypto_tracker.py
API-based Cryptocurrency Price Tracker using CoinGecko

Usage:
  python crypto_tracker.py            # run once
  python crypto_tracker.py --loop     # run continuously (default interval 300 seconds)
  python crypto_tracker.py --loop --interval 60  # run every 60 seconds
"""

import argparse
import time
import requests
import pandas as pd
from datetime import datetime
from pathlib import Path

# -------------------- Configurable defaults --------------------
DEFAULT_TOP_COINS = 10
DEFAULT_CSV = "crypto_prices.csv"
DEFAULT_INTERVAL_SEC = 300  # 5 minutes

# -------------------- Helper functions --------------------
def fetch_top_coins(top_n=DEFAULT_TOP_COINS):
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": top_n,
        "page": 1,
        "sparkline": False
    }
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Error fetching API: {e}")
        return None

def parse_coins_json(data):
    rows = []
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for c in data:
        rows.append({
            "Timestamp": ts,
            "Rank": c.get("market_cap_rank"),
            "Symbol": (c.get("symbol") or "").upper(),
            "Name": c.get("name"),
            "Price (USD)": c.get("current_price"),
            "24h Change (%)": c.get("price_change_percentage_24h"),
            "Market Cap (USD)": c.get("market_cap")
        })
    return rows

def append_to_csv(rows, csv_path):
    df = pd.DataFrame(rows)
    csv_file = Path(csv_path)
    if csv_file.exists():
        # read existing and append
        try:
            existing = pd.read_csv(csv_file)
            combined = pd.concat([existing, df], ignore_index=True)
            combined.to_csv(csv_file, index=False)
        except Exception as e:
            print(f"Error appending to existing CSV: {e}")
            # fallback: write only new
            df.to_csv(csv_file, index=False)
    else:
        df.to_csv(csv_file, index=False)

# -------------------- Main run function --------------------
def run_once(top_n, csv_file):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Fetching top {top_n} coins...")
    data = fetch_top_coins(top_n)
    if data is None:
        print("Fetch failed. No data saved.")
        return False

    rows = parse_coins_json(data)
    append_to_csv(rows, csv_file)
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Saved {len(rows)} rows to '{csv_file}'")
    # Print a brief terminal table for immediate feedback
    try:
        preview = pd.DataFrame(rows).drop(columns=["Timestamp"]).set_index("Rank")
        print(preview.head(10).to_string(float_format='{:,.4f}'.format))
    except Exception:
        pass
    return True

def main():
    parser = argparse.ArgumentParser(description="API-based Cryptocurrency Price Tracker (CoinGecko)")
    parser.add_argument("--top", type=int, default=DEFAULT_TOP_COINS, help="Number of top coins to fetch")
    parser.add_argument("--csv", type=str, default=DEFAULT_CSV, help="CSV filename to append data to")
    parser.add_argument("--loop", action="store_true", help="Run continuously")
    parser.add_argument("--interval", type=int, default=DEFAULT_INTERVAL_SEC, help="Interval in seconds when running in loop")
    args = parser.parse_args()

    csv_file = args.csv

    if args.loop:
        print(f"Running in continuous mode. Refresh interval: {args.interval} seconds.")
        try:
            while True:
                run_once(args.top, csv_file)
                time.sleep(max(5, args.interval))
        except KeyboardInterrupt:
            print("\nStopped by user (KeyboardInterrupt). Exiting.")
    else:
        run_once(args.top, csv_file)

if __name__ == "__main__":
    main()
