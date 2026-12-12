"""V4.7b: self_learning.py — _is_learnable trials=10 -> 3.
+ откат дубля knowledge_added++ (V4.7 добавил, но _is_learnable=True уже ++).
Идемпотентно. Бэкап: scripts/self_learning.py.bak.v47b
"""
import shutil
from pathlib import Path

SL = Path("scripts/self_learning.py")
BAK = Path("scripts/self_learning.py.bak.v47b")

# 1. _is_learnable: trials=10 -> 3
OLD_TRIALS = '''    def _is_learnable(self, task, trials=10):'''
NEW_TRIALS = '''    def _is_learnable(self, task, trials=3):  # V4.7b: 10->3 (быстрее)'''

# 2. Убрать дубль knowledge_added++ (V4.7 добавил, но _is_learnable=True уже ++)
OLD_DUP = '''                print("  ⏭ Пропущено (too easy — Romul уже решает стабильно)")
                self.stats_data["knowledge_added"] += 1  # V4.7: прогресс'''
NEW_DUP = '''                print("  ⏭ Пропущено (too easy — Romul уже решает стабильно)")'''

def main():
    if not SL.exists():
        print(f"FAIL: {SL} не найден")
        return 1
    src = SL.read_text(encoding="utf-8")

    if "V4.7b: 10->3" in src:
        print("OK: V4.7b уже применён")
        return 0

    if OLD_TRIALS not in src:
        print("FAIL: не нашёл 'def _is_learnable(self, task, trials=10):'")
        print("Пришли: Get-Content .\\scripts\\self_learning.py | Select-Object -Skip 253 -First 5")
        return 2

    if not BAK.exists():
        shutil.copy2(SL, BAK)
        print(f"Бэкап: {BAK}")

    src = src.replace(OLD_TRIALS, NEW_TRIALS, 1)
    print("  1. _is_learnable: trials=3")

    # Убрать дубль (если V4.7 добавил)
    if OLD_DUP in src:
        src = src.replace(OLD_DUP, NEW_DUP, 1)
        print("  2. откат дубля knowledge_added++")
    else:
        print("  2. дубль не найден (V4.7 не применялся)")

    SL.write_text(src, encoding="utf-8")
    print(f"\nOK: {SL} обновлён (V4.7b)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())