"""V4.0: проверка данных для RL — сколько дней USD/RUB в finance.db.
Схема: prices(id, ticker, price, source, timestamp)."""
import sqlite3
from pathlib import Path

DB = "data/finance.db"

def main():
    if not Path(DB).exists():
        print(f"FAIL: {DB} не существует")
        return
    con = sqlite3.connect(DB)
    cur = con.cursor()

    tables = [r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )]
    print("Таблицы:", tables)

    cols = [r[1] for r in cur.execute("PRAGMA table_info(prices)")]
    print(f"\n[prices] columns: {cols}")

    # все тикеры — ORDER BY 2 (номер колонки), не по алиасу
    print("\nТикеры в prices:")
    for ticker, cnt in cur.execute(
        "SELECT ticker, COUNT(*) FROM prices GROUP BY ticker ORDER BY 2 DESC"
    ):
        print(f"  {ticker!r}: {cnt}")

    # источники (полезно понять, откуда данные)
    print("\nИсточники (source):")
    for src, cnt in cur.execute(
        "SELECT source, COUNT(*) FROM prices GROUP BY source ORDER BY 2 DESC"
    ):
        print(f"  {src!r}: {cnt}")

    # детально по USD/RUB
    row = cur.execute(
        "SELECT COUNT(*), MIN(timestamp), MAX(timestamp) FROM prices WHERE ticker=?",
        ("USD/RUB",),
    ).fetchone()
    print(f"\n[USD/RUB] count={row[0]}, min={row[1]}, max={row[2]}")

    if row[0] and row[0] > 0:
        first = cur.execute(
            "SELECT timestamp, price FROM prices WHERE ticker=? ORDER BY timestamp LIMIT 3",
            ("USD/RUB",),
        ).fetchall()
        last = cur.execute(
            "SELECT timestamp, price FROM prices WHERE ticker=? ORDER BY timestamp DESC LIMIT 3",
            ("USD/RUB",),
        ).fetchall()
        print("  первые 3:", first)
        print("  последние 3:", last)

        uniq_days = cur.execute(
            "SELECT COUNT(DISTINCT substr(timestamp,1,10)) FROM prices WHERE ticker=?",
            ("USD/RUB",),
        ).fetchone()[0]
        print(f"  уникальных дней: {uniq_days}")

    # prices_daily — если появится после докачки
    if "prices_daily" in tables:
        cols2 = [r[1] for r in cur.execute("PRAGMA table_info(prices_daily)")]
        print(f"\n[prices_daily] columns: {cols2}")
        n = cur.execute("SELECT COUNT(*) FROM prices_daily WHERE ticker=?",
                        ("USD/RUB",)).fetchone()[0]
        print(f"[prices_daily] USD/RUB: {n}")
    else:
        print("\n[prices_daily] — нет таблицы (это нормально, создадим при докачке)")

    con.close()

if __name__ == "__main__":
    main()