"""V3.33: проверка prices на price<=0 (битые записи MOEX)."""
import sqlite3
from pathlib import Path

DB = "data/finance.db"

def main():
    if not Path(DB).exists():
        print(f"FAIL: {DB} не существует")
        return
    con = sqlite3.connect(DB)
    cur = con.cursor()

    # всего
    total = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND source=?",
        ("USD/RUB", "moex"),
    ).fetchone()[0]
    print(f"USD/RUB (moex) всего: {total}")

    # price <= 0
    bad = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND source=? AND (price IS NULL OR price <= 0)",
        ("USD/RUB", "moex"),
    ).fetchone()[0]
    print(f"price<=0 (или NULL): {bad}")

    # price > 0
    good = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND source=? AND price > 0",
        ("USD/RUB", "moex"),
    ).fetchone()[0]
    print(f"price>0: {good}")

    # первые 10 битых
    print("\nпервые 10 битых:")
    for row in cur.execute(
        "SELECT timestamp, price FROM prices WHERE ticker=? AND source=? AND (price IS NULL OR price <= 0) ORDER BY timestamp LIMIT 10",
        ("USD/RUB", "moex"),
    ):
        print(f"  {row[0]}  price={row[1]}")

    # диапазон цен
    row = cur.execute(
        "SELECT MIN(price), MAX(price) FROM prices WHERE ticker=? AND source=? AND price > 0",
        ("USD/RUB", "moex"),
    ).fetchone()
    print(f"\nprice>0: min={row[0]}, max={row[1]}")

    con.close()

if __name__ == "__main__":
    main()