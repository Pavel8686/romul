"""v3.33.2: какие дни остались price<=0 после дозагрузки ЦБ."""
import sqlite3
from pathlib import Path

DB = "data/finance.db"

def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    print("=== MOEX price<=0 (осталось) ===")
    rows = cur.execute(
        "SELECT timestamp, price FROM prices WHERE ticker=? AND source=? AND (price IS NULL OR price <= 0) ORDER BY timestamp",
        ("USD/RUB", "moex"),
    ).fetchall()
    print(f"count: {len(rows)}")
    for r in rows[:10]:
        print(f"  {r[0]}  price={r[1]}")
    if len(rows) > 10:
        print(f"  ... (ещё {len(rows)-10})")

    # диапазон дат
    if rows:
        print(f"\nmin: {rows[0][0]}, max: {rows[-1][0]}")

    # есть ли эти даты в ЦБ?
    print("\n=== есть ли эти даты в cbr? ===")
    for r in rows[:10]:
        ts = r[0]
        cbr = cur.execute(
            "SELECT price FROM prices WHERE ticker=? AND source=? AND timestamp=?",
            ("USD/RUB", "cbr", ts),
        ).fetchone()
        print(f"  {ts}: cbr={cbr[0] if cbr else 'НЕТ'}")

    # сколько всего по источникам (price>0)
    print("\n=== price>0 по источникам ===")
    for src, cnt in cur.execute(
        "SELECT source, COUNT(*) FROM prices WHERE ticker=? AND price > 0 GROUP BY source",
        ("USD/RUB",),
    ):
        print(f"  {src}: {cnt}")

    # итого
    total = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND price > 0",
        ("USD/RUB",),
    ).fetchone()[0]
    print(f"\nвсего USD/RUB price>0: {total}")

    con.close()

if __name__ == "__main__":
    main()