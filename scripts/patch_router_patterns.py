"""V4.3.1: Router — coding-паттерны (singleton, factory, observer).
Идемпотентно. Бэкап: scripts/router.py.bak.v431
"""
import shutil
from pathlib import Path

R = Path("scripts/router.py")
BAK = Path("scripts/router.py.bak.v431")

ANCHOR = '    "напиши функцию", "напиши код", "напиши класс", "функция python",'
NEW = ANCHOR + '\n    # V4.3.1: паттерны\n    "паттерн", "singleton", "factory", "observer", "decorator", "strategy", "adapter", "builder", "prototype",'


def main():
    if not R.exists():
        print(f"FAIL: {R} не найден")
        return 1
    src = R.read_text(encoding="utf-8")
    if "V4.3.1: паттерны" in src:
        print("OK: V4.3.1 уже применён")
        return 0
    if ANCHOR not in src:
        print("FAIL: не нашёл anchor 'напиши функцию...'")
        print("Пришли: Select-String -Path .\\scripts\\router.py -Pattern 'напиши функцию' -Context 0,3")
        return 2
    if not BAK.exists():
        shutil.copy2(R, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(ANCHOR, NEW, 1)
    R.write_text(src, encoding="utf-8")
    print(f"OK: {R} обновлён (+9 паттернов)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())