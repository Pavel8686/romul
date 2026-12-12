# tests/router_v331_smoke.py
# V3.31.1 smoke-тест: проверяем finance-ключевики после патча
import sys
from pathlib import Path

# Добавляем корень проекта (D:\Romul) в sys.path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.router import Router  # noqa: E402

FINANCE_QUERIES = [
    "форекс",
    "forex",
    "bollinger bands",
    "bollinger",
    "atr индикатор",
    "atr",
    "ema",
    "sma",
    "adx",
    "cci",
    "obv",
    "трейдинг стратегия",
    "дивиденд",
    "волатильность",
    "ставка ЦБ",
    "курс рубля",
    "что такое форекс",
]

CODING_QUERIES = [
    "python как работает",
    "как объявить функцию",
]


def main():
    r = Router()
    ok = 0
    fail = 0

    print("=== finance ожидаются finance ===")
    for q in FINANCE_QUERIES:
        res = r.classify(q)
        cat = res["category"]
        conf = res["confidence"]
        mark = "OK  " if cat == "finance" else "FAIL"
        if cat == "finance":
            ok += 1
        else:
            fail += 1
        print(f"[{mark}] {q!r:30} -> {cat:8} conf={conf}")

    print("\n=== coding ожидаются coding ===")
    for q in CODING_QUERIES:
        res = r.classify(q)
        cat = res["category"]
        conf = res["confidence"]
        mark = "OK  " if cat == "coding" else "FAIL"
        if cat == "coding":
            ok += 1
        else:
            fail += 1
        print(f"[{mark}] {q!r:30} -> {cat:8} conf={conf}")

    print(f"\nИТОГО: OK={ok}, FAIL={fail}")
    raise SystemExit(0 if fail == 0 else 1)


if __name__ == "__main__":
    main()