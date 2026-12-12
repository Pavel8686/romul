"""v3.33.2: проверка timestamp в prices — есть ли микросекунды."""
import sqlite3

DB = "data/finance.db"

def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    # сколько записей с микросекундами (timestamp содержит '.')
    n_micro = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND timestamp LIKE '%.%'",
        ("USD/RUB",),
    ).fetchone()[0]
    print(f"timestamp с микросекундами: {n_micro}")

    # примеры
    for row in cur.execute(
        "SELECT timestamp, price, source FROM prices WHERE ticker=? AND timestamp LIKE '%.%' LIMIT 10",
        ("USD/RUB",),
    ):
        print(f"  {row[0]}  price={row[1]}  source={row[2]}")

    # сколько без микросекунд
    n_clean = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND timestamp NOT LIKE '%.%'",
        ("USD/RUB",),
    ).fetchone()[0]
    print(f"\ntimestamp без микросекунд: {n_clean}")

    # уникальные форматы (длина timestamp)
    print("\nдлины timestamp:")
    for length, cnt in cur.execute(
        "SELECT LENGTH(timestamp), COUNT(*) FROM prices WHERE ticker=? GROUP BY LENGTH(timestamp)",
        ("USD/RUB",),
    ):
        print(f"  len={length}: {cnt}")

    con.close()

if __name__ == "__main__":
    main()