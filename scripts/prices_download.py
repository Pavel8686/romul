"""V4.0: докачка daily close USD/RUB с MOEX ISS в finance.db.prices.
Схема: prices(id, ticker, price, source, timestamp).
Идемпотентно: повторный запуск не дублирует (INSERT OR REPLACE по UNIQUE-индексу).
"""
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

MOEX_ISS = (
    "https://iss.moex.com/iss/history/engines/currency/markets/selt/"
    "boards/CETS/securities/USD000UTSTOM.json"
)
DB = "data/finance.db"

def fetch_moex(start, end):
    """Возвращает DataFrame [timestamp, price] — daily close USD/RUB."""
    rows, start_i = [], 0
    while True:
        params = {
            "from": start.strftime("%Y-%m-%d"),
            "till": end.strftime("%Y-%m-%d"),
            "start": start_i,
            "iss.meta": "off",
        }
        r = requests.get(MOEX_ISS, params=params, timeout=30)
        r.raise_for_status()
        data = r.json().get("history", {})
        cols, raw = data.get("columns", []), data.get("data", [])
        if not raw:
            break
        rows.append(pd.DataFrame(raw, columns=cols))
        start_i += len(raw)
        if len(raw) < 100:
            break
    if not rows:
        return pd.DataFrame(columns=["timestamp", "price"])
    df = pd.concat(rows, ignore_index=True)
    # MOEX history: TRADEDATE='YYYY-MM-DD', CLOSE=<float>
    df = df[["TRADEDATE", "CLOSE"]].dropna()
    df["timestamp"] = df["TRADEDATE"] + "T00:00:00"
    df["price"] = df["CLOSE"].astype(float)
    df = df[["timestamp", "price"]].drop_duplicates("timestamp").sort_values("timestamp")
    return df.reset_index(drop=True)

def ensure_schema(con):
    cur = con.cursor()
    # UNIQUE(ticker, timestamp) для INSERT OR REPLACE
    cur.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS ux_prices_ticker_ts
        ON prices(ticker, timestamp)
    """)
    con.commit()

def main(years=5):
    end = datetime.utcnow()
    start = end - timedelta(days=365 * years)
    print(f"MOEX ISS: {start.date()} → {end.date()} (5 лет)")
    df = fetch_moex(start, end)
    print(f"Получено с MOEX: {len(df)} строк")
    if df.empty:
        print("FAIL: пустой ответ MOEX (проверь сеть/URL)")
        return 1
    print(df.head(3).to_string(index=False))
    print(df.tail(3).to_string(index=False))

    con = sqlite3.connect(DB)
    ensure_schema(con)
    cur = con.cursor()
    inserted = 0
    for _, r in df.iterrows():
        cur.execute(
            "INSERT OR REPLACE INTO prices(ticker, price, source, timestamp) "
            "VALUES (?, ?, ?, ?)",
            ("USD/RUB", float(r["price"]), "moex", r["timestamp"]),
        )
        inserted += 1
    con.commit()

    row = cur.execute(
        "SELECT COUNT(*), MIN(timestamp), MAX(timestamp) FROM prices WHERE ticker=?",
        ("USD/RUB",),
    ).fetchone()
    uniq = cur.execute(
        "SELECT COUNT(DISTINCT substr(timestamp,1,10)) FROM prices WHERE ticker=?",
        ("USD/RUB",),
    ).fetchone()[0]
    con.close()

    print(f"\nВ prices USD/RUB: count={row[0]}, min={row[1]}, max={row[2]}, uniq_days={uniq}")
    if row[0] >= 1000:
        print("OK: >= 1000 дней — хватает для честного RL")
        return 0
    print(f"WARN: {row[0]} дней < 1000. MOEX мог отдать не всё за 5 лет.")
    return 0

if __name__ == "__main__":
    years = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    sys.exit(main(years))