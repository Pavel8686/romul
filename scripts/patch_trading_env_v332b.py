"""v3.33.2b: trading_env.load_prices — pd.to_datetime(format='ISO8601').
Парсит timestamp с микросекундами и без (на будущее).
Идемпотентно. Бэкап: scripts/trading_env.py.bak.v332b
"""
import shutil
from pathlib import Path

TE = Path("scripts/trading_env.py")
BAK = Path("scripts/trading_env.py.bak.v332b")

OLD = '''    df["timestamp"] = pd.to_datetime(df["timestamp"])
'''

NEW = '''    # v3.33.2b: ISO8601 — парсит и с микросекундами, и без
    df["timestamp"] = pd.to_datetime(df["timestamp"], format="ISO8601", errors="coerce")
    df = df.dropna(subset=["timestamp"]).reset_index(drop=True)
'''

def main():
    if not TE.exists():
        print(f"FAIL: {TE} не найден")
        return 1
    src = TE.read_text(encoding="utf-8")

    if "v3.33.2b" in src:
        print("OK: патч v3.33.2b уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'df[\"timestamp\"] = pd.to_datetime(df[\"timestamp\"])'")
        return 2

    if not BAK.exists():
        shutil.copy2(TE, BAK)
        print(f"Бэкап: {BAK}")

    src = src.replace(OLD, NEW, 1)
    TE.write_text(src, encoding="utf-8")
    print(f"OK: {TE} обновлён (v3.33.2b: ISO8601)")
    print("\nПроверка: python -m py_compile .\\scripts\\trading_env.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())