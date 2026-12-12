"""v3.33.2b: обрезать timestamp до 'YYYY-MM-DDT00:00:00' + удалить дубликаты.
3 записи cbr с микросекундами (2026-10-18) — RealMacroLoader писал datetime.now().
Бэкап: data/finance.db.bak.v332b
"""
import shutil
import sqlite3
from pathlib import Path

DB = Path("data/finance.db")
BAK = Path("data/finance.db.bak.v332b")

def main():
    if not DB.exists():
        print(f"FAIL: {DB} не существует")
        return 1
    con = sqlite3.connect(str(DB))
    cur = con.cursor()

    # 1. до
    n_micro = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND timestamp LIKE '%.%'",
        ("USD/RUB",),
    ).fetchone()[0]
    print(f"до: timestamp с микросекундами = {n_micro}")

    if n_micro == 0:
        print("OK: нечего чистить (микросекунд нет)")
        # но проверим дубликаты
    else:
        if not BAK.exists():
            shutil.copy2(DB, BAK)
            print(f"Бэкап: {BAK}")

        # 2. обрезать микросекунды
        # ВАЖНО: если после обрезки будут дубликаты (UNIQUE-индекс) —
        # сначала удалим дубликаты по (ticker, substr(timestamp,1,10)),
        # оставив МАКСИМАЛЬНЫЙ id (последняя запись).
        cur.execute("""
            DELETE FROM prices
            WHERE ticker = ? AND timestamp LIKE '%.%'
              AND id NOT IN (
                SELECT MAX(id) FROM prices
                WHERE ticker = ? AND timestamp LIKE '%.%'
                GROUP BY substr(timestamp, 1, 10)
              )
        """, ("USD/RUB", "USD/RUB"))
        deleted_dups = cur.rowcount
        print(f"  удалено дубликатов (с микросекундами): {deleted_dups}")

        # 3. обрезать оставшиеся микросекунды
        cur.execute("""
            UPDATE prices
            SET timestamp = substr(timestamp, 1, 10) || 'T00:00:00'
            WHERE ticker = ? AND timestamp LIKE '%.%'
        """, ("USD/RUB",))
        updated = cur.rowcount
        print(f"  обрезано микросекунд: {updated}")

        con.commit()

    # 4. после
    n_micro_after = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND timestamp LIKE '%.%'",
        ("USD/RUB",),
    ).fetchone()[0]
    print(f"после: timestamp с микросекундами = {n_micro_after}")

    # 5. общие дубликаты (ticker, timestamp)
    n_dups = cur.execute("""
        SELECT COUNT(*) FROM (
            SELECT ticker, timestamp, COUNT(*) AS c
            FROM prices
            GROUP BY ticker, timestamp
            HAVING c > 1
        )
    """).fetchone()[0]
    print(f"после: дубликатов (ticker, timestamp) = {n_dups}")

    # 6. итог
    total = cur.execute(
        "SELECT COUNT(*) FROM prices WHERE ticker=? AND price > 0",
        ("USD/RUB",),
    ).fetchone()[0]
    by_src = cur.execute(
        "SELECT source, COUNT(*) FROM prices WHERE ticker=? AND price > 0 GROUP BY source",
        ("USD/RUB",),
    ).fetchall()
    con.close()

    print(f"\nитого USD/RUB price>0: {total}")
    for src, cnt in by_src:
        print(f"  {src}: {cnt}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())