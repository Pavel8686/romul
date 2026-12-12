"""v3.33.2: trading_env.load_prices — без фильтра source (MOEX + CBR).
Идемпотентно. Бэкап: scripts/trading_env.py.bak.v332
"""
import shutil
from pathlib import Path

TE = Path("scripts/trading_env.py")
BAK = Path("scripts/trading_env.py.bak.v332")

OLD = '''        df = pd.read_sql_query(
            "SELECT timestamp, price FROM prices WHERE ticker = ? AND source = ? "
            "ORDER BY timestamp ASC LIMIT ?",
            conn, params=(ticker, source, limit),
        )
'''

NEW = '''        df = pd.read_sql_query(
            # v3.33.2: без фильтра source — MOEX + CBR (ЦБ), только price > 0
            "SELECT timestamp, price FROM prices WHERE ticker = ? AND price > 0 "
            "ORDER BY timestamp ASC LIMIT ?",
            conn, params=(ticker, limit),
        )
'''

def main():
    if not TE.exists():
        print(f"FAIL: {TE} не найден")
        return 1
    src = TE.read_text(encoding="utf-8")

    if "v3.33.2" in src:
        print("OK: патч v3.33.2 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл блок 'df = pd.read_sql_query(...AND source = ?...)'")
        print("Пришли: Select-String -Path .\\scripts\\trading_env.py -Pattern 'SELECT timestamp, price FROM prices' -Context 1,4")
        return 2

    if not BAK.exists():
        shutil.copy2(TE, BAK)
        print(f"Бэкап: {BAK}")

    src = src.replace(OLD, NEW, 1)
    TE.write_text(src, encoding="utf-8")
    print(f"OK: {TE} обновлён (v3.33.2: без source, price>0)")
    print("\nПроверка: python -m py_compile .\\scripts\\trading_env.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())