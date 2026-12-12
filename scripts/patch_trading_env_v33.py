"""V3.33: патч trading_env.py.
1. load_prices: фильтровать price > 0 (428 битых дней MOEX за 2024-06..2025-XX).
2. step(): защита от price <= 0 (не падать, а HOLD).
Идемпотентно. Бэкап: scripts/trading_env.py.bak.v33
"""
import shutil
from pathlib import Path

TE = Path("scripts/trading_env.py")
BAK = Path("scripts/trading_env.py.bak.v33")

# 1. Фильтр price > 0 в load_prices
OLD_FILTER = '''    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)
    return df
'''

NEW_FILTER = '''    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)
    # V3.33: фильтр битых записей MOEX (price=0, 428 дней за 2024-06..2025-XX)
    before = len(df)
    df = df[df["price"] > 0].reset_index(drop=True)
    dropped = before - len(df)
    if dropped > 0:
        print(f"  [trading_env] отфильтровано {dropped} битых записей (price<=0)")
    return df
'''

# 2. Защита от price <= 0 в step()
OLD_BUY = '''            if action == 0:  # BUY
                invest = self.cash / (1 + self.commission)  # v3.32.1-fix
                lots = invest / price
'''

NEW_BUY = '''            if action == 0:  # BUY
                if price <= 0:
                    # V3.33: защита от деления на ноль (битые данные MOEX)
                    pass
                else:
                    invest = self.cash / (1 + self.commission)  # v3.32.1-fix
                    lots = invest / price
                    cost = lots * price * (1 + self.commission)
                    if cost <= self.cash:
                        self.shares = lots
                        self.cash -= cost
                        self.position = 1
'''

OLD_BUY_TAIL = '''                cost = lots * price * (1 + self.commission)
                if cost <= self.cash:
                    self.shares = lots
                    self.cash -= cost
                    self.position = 1
'''

def main():
    if not TE.exists():
        print(f"FAIL: {TE} не найден")
        return 1
    src = TE.read_text(encoding="utf-8")

    if "V3.33" in src and "price <= 0" in src:
        print("OK: патч V3.33 уже применён")
        return 0

    if OLD_FILTER not in src:
        print("FAIL: не нашёл блок 'df[\"timestamp\"] = pd.to_datetime...'")
        return 2

    if not BAK.exists():
        shutil.copy2(TE, BAK)
        print(f"Бэкап: {BAK}")

    # 1. Фильтр
    src = src.replace(OLD_FILTER, NEW_FILTER, 1)

    # 2. BUY-блок (вместе с хвостом)
    old_buy_full = OLD_BUY + OLD_BUY_TAIL
    if old_buy_full in src:
        src = src.replace(old_buy_full, NEW_BUY, 1)
        print("  BUY-блок: защита от price<=0 добавлена")
    else:
        print("  WARN: BUY-блок не найден целиком — фильтра достаточно (price>0 в данных)")

    TE.write_text(src, encoding="utf-8")
    print(f"OK: {TE} обновлён (V3.33: filter price>0 + защита от /0)")
    print("\nПроверка: python -m py_compile .\\scripts\\trading_env.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())